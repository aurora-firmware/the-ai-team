import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { rm } from "node:fs/promises";
import { join } from "node:path";
import { test } from "node:test";
import { fillArguments, PLUGIN_DIR, readSkills, skillText } from "../plugin.ts";
import { type Answer, conversation, isRecord, type ModelRequest, startModel } from "./support/model.ts";
import { type PiSession, runs, sessionFile, startPi } from "./support/pi.ts";

const ROLES = ["planner", "architect", "developer", "reviewer"];

const fresh = (role: string, text: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation: "fresh", role, tier: "standard", text },
});

const returnReport = (text: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation: "return", text },
});

function instructions(request: ModelRequest | undefined): string {
  assert.ok(request);
  return request.messages
    .filter((message) => message.role === "system")
    .map((message) => message.text)
    .join("\n");
}

function roleFile(role: string): { preloaded: string[]; body: string } {
  const text = readFileSync(join(PLUGIN_DIR, "agents", `${role}.md`), "utf8");
  const [, frontmatter = "", ...body] = text.split(/^---$/m);
  const skills = /^skills: (.*)$/m.exec(frontmatter)?.[1] ?? "";
  return {
    preloaded: skills.split(" ").map((name) => name.replace("ai-team:", "")),
    body: body.join("---").trim(),
  };
}

/** The roles and skills whose whole text the model was given. */
function textsGiven(request: ModelRequest | undefined): { roles: string[]; skills: string[] } {
  const system = instructions(request);
  return {
    roles: ROLES.filter((role) => system.includes(roleFile(role).body)),
    skills: readSkills()
      .filter((skill) => system.includes(fillArguments(skillText(skill), "").trim()))
      .map((skill) => skill.name),
  };
}

/** The status shown when each run started, oldest first. */
function statusOfRuns(pi: PiSession): unknown[] {
  let shown: unknown;
  const statuses: unknown[] = [];
  for (const event of pi.events) {
    if (event.method === "setStatus" && event.statusKey === "ai-team") shown = event.statusText;
    if (event.type === "agent_start") statuses.push(shown);
  }
  return statuses;
}

test("a Reviewer is started from the main conversation and returns", async (t) => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer({ text: "The word is walrus." });
  await pi.run("Remember the word walrus.");
  const main = await sessionFile(pi);
  model.answer(
    fresh("reviewer", "Review the heron."),
    { tool: "bash", arguments: { command: "echo seen-by-the-reviewer" } },
    returnReport("The heron is fine."),
    { text: "Noted." },
  );
  await runs(pi, 3, "Have the heron reviewed.");

  const [before, asking, started, working, after] = model.requests;
  assert.equal(model.requests.length, 5);

  await t.test("the role receives the brief and nothing of the main conversation (AC-005.1)", () => {
    assert.deepEqual(conversation(started), [{ role: "user", text: "Review the heron." }]);
  });

  await t.test("the role has its own instructions and preloaded skills only (AC-004.1)", () => {
    const expected = { roles: ["reviewer"], skills: roleFile("reviewer").preloaded.sort() };
    for (const request of [started, working]) {
      const given = textsGiven(request);
      assert.deepEqual({ ...given, skills: given.skills.sort() }, expected);
    }
  });

  await t.test("the main conversation has no role's instructions before or after (AC-004.1)", () => {
    for (const request of [before, asking, after]) {
      assert.deepEqual(textsGiven(request), { roles: [], skills: [] });
      assert.ok(!instructions(request).includes("ai-team-role"));
    }
  });

  await t.test("the status names the role while it works (AC-004.2)", () => {
    assert.deepEqual(statusOfRuns(pi), ["main", "main", "reviewer", "main"]);
  });

  await t.test("the main conversation goes on with the report alone (AC-006.1)", async () => {
    assert.equal(await sessionFile(pi), main);
    const earlier = conversation(asking);
    const messages = conversation(after);
    assert.deepEqual(messages.slice(0, earlier.length), earlier);
    // The call that started the role, its result, and the report.
    const [call, result, report, ...rest] = messages.slice(earlier.length);
    assert.deepEqual([call?.role, result?.role, report?.role], ["assistant", "tool", "user"]);
    assert.match(report?.text ?? "", /^.*reviewer.*\n\nThe heron is fine\.$/i);
    assert.deepEqual(rest, []);
    assert.ok(!JSON.stringify(messages).includes("seen-by-the-reviewer"));
  });

  await t.test("pi reports no error", () => {
    assert.deepEqual(pi.events.filter((event) => event.type === "extension_error"), []);
  });
});

test("a role that asks for a fresh role is refused and goes on (AC-009.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(
    fresh("planner", "Plan the pond."),
    fresh("architect", "Check the pond."),
    // A Planner that ends with a question is not asked for a report: it waits for the product owner.
    { text: "Shall I go on alone?" },
  );

  await runs(pi, 2, "Have the pond planned.");
  const planner = await sessionFile(pi);
  await pi.run("Go on.");

  const ended = pi.events.filter((event) => event.type === "tool_execution_end");
  assert.deepEqual(ended.map((event) => event.isError), [false, true]);
  const [, , refused, later, ...more] = model.requests;
  assert.match(conversation(refused).at(-1)?.text ?? "", /only the main conversation starts a role/i);
  assert.deepEqual(conversation(later)[0], { role: "user", text: "Plan the pond." });
  assert.deepEqual(conversation(later).at(-1), { role: "user", text: "Go on." });
  assert.deepEqual(more, []);
  assert.equal(await sessionFile(pi), planner);
});

test("a role runs on the model and thinking level of the main conversation (REQ-017)", async () => {
  const model = await startModel();
  const pi = await startPi({ model, models: ["main", "second"] });
  // Chosen for this conversation only: a new one would start on pi's defaults.
  await pi.send({ type: "set_model", provider: "stand-in", modelId: "second" });
  await pi.send({ type: "set_thinking_level", level: "high" });
  model.answer(fresh("developer", "Build the pond."));

  await runs(pi, 2, "Have the pond built.");

  assert.deepEqual(model.requests.map((request) => request.model), ["second", "second"]);
  const state = await pi.send({ type: "get_state" });
  assert.ok(isRecord(state));
  assert.equal(state.thinkingLevel, "high");
});

test("a role's conversation opened again is still the role's (AC-004.1, AC-004.2)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(fresh("planner", "Plan the pond."), { text: "How deep is it?" });
  await runs(pi, 2, "Have the pond planned.");
  const planner = await sessionFile(pi);
  await pi.send({ type: "new_session" });
  await pi.run("Hello.");

  await pi.send({ type: "switch_session", sessionPath: planner });
  const shown = pi.events.findLast((event) => event.method === "setStatus");
  await pi.run("One metre.");

  assert.equal(shown?.statusText, "planner");
  assert.deepEqual(statusOfRuns(pi), ["main", "planner", "main", "planner"]);
  assert.deepEqual(textsGiven(model.requests.at(-2)).roles, []);
  assert.deepEqual(textsGiven(model.requests.at(-1)).roles, ["planner"]);
});

test("a report is refused when the file of the starting conversation is gone (REQ-006)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  const main = await sessionFile(pi);
  model.answer(fresh("planner", "Plan the pond."), { text: "How deep is the pond?" });
  await runs(pi, 2, "Have the pond planned.");
  const planner = await sessionFile(pi);
  await rm(main);
  // The refusal is followed by a question, so the Planner is not asked for a report and waits.
  model.answer(returnReport("The pond is planned."), { text: "Where do I report?" });

  await pi.run("Return your report.");
  await pi.run("Go on.");

  const ended = pi.events.findLast((event) => event.type === "tool_execution_end");
  assert.equal(ended?.isError, true);
  const refused = conversation(model.requests.at(-2)).at(-1);
  assert.equal(refused?.role, "tool");
  assert.ok(refused.text.includes(main), refused.text);
  assert.deepEqual(conversation(model.requests.at(-1)).at(-1), { role: "user", text: "Go on." });
  assert.equal(await sessionFile(pi), planner);
});

test("the internal command does nothing when the agent asked for nothing", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  const main = await sessionFile(pi);

  await pi.prompt("/ai-team-session");
  await pi.run("Hello.");

  assert.deepEqual(model.requests.map((request) => conversation(request).length), [1]);
  assert.equal(await sessionFile(pi), main);
});
