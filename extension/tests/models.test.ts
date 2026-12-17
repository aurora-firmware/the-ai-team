import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { readdir } from "node:fs/promises";
import { join } from "node:path";
import { test } from "node:test";
import { chooseModel, type RoleModel, type Tier, type Tiers } from "../models.ts";
import { readRole, ROLES } from "../plugin.ts";
import { type Answer, isRecord, startModel } from "./support/model.ts";
import { type PiSession, runs, setUpPi, startPi } from "./support/pi.ts";

const MODELS = ["main", "second", "third"];

const fresh = (role: string, tier: Tier): Answer => ({
  tool: "ai_team_session",
  arguments: { operation: "fresh", role, tier, text: `Work as the ${role}.` },
});

const returnReport: Answer = { tool: "ai_team_session", arguments: { operation: "return", text: "Done." } };

const standIn = (id: string, thinkingLevel: RoleModel["thinkingLevel"] = "off"): RoleModel => ({
  provider: "stand-in",
  id,
  thinkingLevel,
});

/** Answers the next selection dialog with the option `pick` finds, and resolves with its options. */
async function answerSelect(
  pi: PiSession,
  from: number,
  pick: (options: string[]) => string | undefined,
): Promise<{ options: string[]; next: number }> {
  const dialog = await pi.waitForEvent((event) => event.method === "select", from);
  const options = Array.isArray(dialog.options) ? dialog.options.map(String) : [];
  const value = pick(options);
  pi.answerDialog(dialog, value === undefined ? { cancelled: true } : { value });
  return { options, next: pi.events.indexOf(dialog) + 1 };
}

/** Chooses the model and thinking level of a tier with `/ai-models`, as the product owner does. */
async function chooseFor(pi: PiSession, tier: Tier, model: string, level: string): Promise<void> {
  const from = pi.events.length;
  const command = pi.prompt("/ai-models");
  const first = await answerSelect(pi, from, (options) => options.find((option) => option.startsWith(tier)));
  const second = await answerSelect(pi, first.next, (options) => options.find((option) => option.endsWith(`/${model}`)));
  await answerSelect(pi, second.next, (options) => options.find((option) => option === level));
  await command;
}

test("a tier chosen in one project is shown in another, and no project file changes (AC-016.1)", async () => {
  const model = await startModel();
  const first = await startPi({ model, models: MODELS });
  await chooseFor(first, "cheap", "second", "high");
  await first.stop();

  const second = await startPi({ model, models: MODELS, personalDir: first.personalDir });
  const from = second.events.length;
  const command = second.prompt("/ai-models");
  const { options } = await answerSelect(second, from, () => undefined);
  await command;

  const [cheap, standard, top] = options;
  assert.equal(options.length, 3);
  assert.ok(cheap?.startsWith("cheap") && cheap.includes("stand-in/second") && cheap.includes("high"), cheap);
  assert.ok(standard?.startsWith("standard"), standard);
  assert.ok(top?.startsWith("top"), top);
  assert.ok(existsSync(join(first.personalDir, "ai-team.json")));
  assert.deepEqual(await readdir(first.project), []);
  assert.deepEqual(await readdir(second.project), []);
});

test("roles run on the model of their tier, or on the main one, and the main one returns (AC-017.1)", async () => {
  const model = await startModel();
  const setUp = await setUpPi({ model, models: MODELS });
  const choosing = await startPi({ model, models: MODELS, personalDir: setUp.personalDir });
  await chooseFor(choosing, "cheap", "second", "high");
  await chooseFor(choosing, "top", "third", "low");
  await choosing.stop();
  // The model of `top` is no longer offered.
  const pi = await startPi({ model, models: ["main", "second"], personalDir: setUp.personalDir });

  const requested = model.requests.length;
  model.answer(fresh("developer", "cheap"), returnReport);
  model.hold()();
  const release = model.hold();
  const building = runs(pi, 3, "Have the pond built.");
  await model.waitForRequest(() => true, requested + 1);
  const state = await pi.send({ type: "get_state" });
  release();
  await building;
  model.answer(fresh("reviewer", "standard"), returnReport);
  await runs(pi, 3, "Have the pond reviewed.");
  model.answer(fresh("architect", "top"), returnReport);
  await runs(pi, 3, "Have the pond checked.");

  assert.deepEqual(
    model.requests.slice(requested).map((request) => request.model),
    ["main", "second", "main", "main", "main", "main", "main", "main", "main"],
  );
  const notices = pi.events.filter((event) => event.method === "notify" && String(event.message).includes("top"));
  assert.equal(notices.length, 1);
  assert.match(String(notices[0]?.message), /stand-in\/third/);
  assert.ok(isRecord(state));
  assert.equal(state.thinkingLevel, "high");
});

test("a role started with no tier runs on the tier of its definition's model (REQ-017)", async () => {
  const model = await startModel();
  const setUp = await setUpPi({ model, models: MODELS });
  const choosing = await startPi({ model, models: MODELS, personalDir: setUp.personalDir });
  await chooseFor(choosing, "standard", "second", "off");
  await choosing.stop();
  const pi = await startPi({ model, models: MODELS, personalDir: setUp.personalDir });

  model.answer({ tool: "ai_team_session", arguments: { operation: "fresh", role: "developer", text: "Build." } });
  await runs(pi, 2, "Have the pond built.");

  assert.equal(readRole("developer").model, "sonnet");
  assert.deepEqual(model.requests.map((request) => request.model), ["main", "second"]);
});

test("chooseModel picks the tier of the definition's model when no tier is given (AC-3)", () => {
  const tiers: Tiers = { cheap: standIn("c"), standard: standIn("s"), top: standIn("t") };
  const wanted = { tiers, available: [standIn("c"), standIn("s"), standIn("t")], main: standIn("main") };
  const expected: Record<string, string> = { haiku: "c", sonnet: "s", opus: "t" };

  for (const [field, id] of Object.entries(expected)) {
    assert.equal(chooseModel({ ...wanted, definitionModel: field }).model.id, id);
  }
  for (const role of ROLES) {
    const field = readRole(role).model;
    assert.equal(chooseModel({ ...wanted, definitionModel: field }).model.id, expected[field]);
  }
  assert.equal(chooseModel({ ...wanted, tier: "top", definitionModel: "haiku" }).model.id, "t");
  assert.equal(chooseModel({ ...wanted, definitionModel: "something-else" }).model.id, "main");
});

test("chooseModel falls back to the main model and says which tier lost its model (AC-017.1)", () => {
  const wanted = { definitionModel: "sonnet", main: standIn("main", "medium") };

  assert.deepEqual(chooseModel({ ...wanted, tier: "top", tiers: {}, available: [] }), { model: wanted.main });
  const lost = chooseModel({ ...wanted, tier: "top", tiers: { top: standIn("t") }, available: [standIn("main")] });
  assert.deepEqual(lost, { model: wanted.main, unavailable: { tier: "top", model: standIn("t") } });
});
