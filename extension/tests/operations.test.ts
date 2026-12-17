import assert from "node:assert/strict";
import { test } from "node:test";
import {
  type Answer,
  conversation,
  type ModelRequest,
  type StandInModel,
  startModel,
} from "./support/model.ts";
import { type PiSession, runs, sessionFile, startPi } from "./support/pi.ts";

/** Keeps the latest exchanges: the message of `LONG_MESSAGE` is the first one kept. */
const SETTINGS = { compaction: { keepRecentTokens: 500 } };
const LONG_MESSAGE = "The pond is wide. ".repeat(200);

const ask = (operation: string, text: string, role?: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation, text, role },
});

/** Two exchanges in the main conversation: one a compaction summarises and one it keeps. */
async function startLongConversation(model: StandInModel): Promise<PiSession> {
  const pi = await startPi({ model, models: ["main", "second"], settings: SETTINGS });
  // Chosen for this conversation only: pi's default is `main`.
  await pi.send({ type: "set_model", provider: "stand-in", modelId: "second" });
  model.answer({ text: "The word is walrus." });
  await pi.run("Remember the word walrus.");
  await pi.run(LONG_MESSAGE);
  return pi;
}

/** The messages after those of `earlier`, which the request must repeat unchanged. */
function added(earlier: ModelRequest | undefined, request: ModelRequest | undefined): ModelRequest["messages"] {
  const before = conversation(earlier);
  const messages = conversation(request);
  assert.deepEqual(messages.slice(0, before.length), before);
  return messages.slice(before.length);
}

function assertNoError(pi: PiSession): void {
  assert.deepEqual(pi.events.filter((event) => event.type === "extension_error"), []);
}

test("a role started with `branch` knows every earlier message and the brief (AC-005.1)", async () => {
  const model = await startModel();
  const pi = await startLongConversation(model);
  const main = await sessionFile(pi);
  model.answer(ask("branch", "Plan the pond.", "planner"), { text: "How deep is it?" });

  await runs(pi, 2, "Have the pond planned.");

  const [, , asking, started, ...more] = model.requests;
  const [call, result, ...rest] = added(asking, started);
  assert.deepEqual([call?.role, result?.role], ["assistant", "tool"]);
  assert.deepEqual(rest, [{ role: "user", text: "Plan the pond." }]);
  assert.deepEqual(more, []);
  assert.notEqual(await sessionFile(pi), main);
  assertNoError(pi);
});
