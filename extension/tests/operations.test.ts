import assert from "node:assert/strict";
import { test } from "node:test";
import {
  type Answer,
  conversation,
  type ModelRequest,
  type StandInModel,
  startModel,
} from "./support/model.ts";
import { type PiEvent, type PiSession, runs, sessionFile, startPi } from "./support/pi.ts";

/** Keeps the latest exchanges: the message of `LONG_MESSAGE` is the first one kept. */
const SETTINGS = { compaction: { keepRecentTokens: 500 } };
const LONG_MESSAGE = "The pond is wide. ".repeat(200);

const ask = (operation: string, text: string, role?: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation, text, role },
});

const returnReport = (text: string): Answer => ask("return", text);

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

/**
 * The request holds the summary in place of the first exchange of `earlier`, then what followed
 * that exchange, the call that asked for the operation with its result, and the new message.
 */
function assertSummarised(
  earlier: ModelRequest | undefined,
  request: ModelRequest | undefined,
  newMessage: string,
): void {
  const kept = conversation(earlier).slice(2);
  assert.equal(kept[0]?.text, LONG_MESSAGE);
  const [summary, ...messages] = conversation(request);
  assert.match(summary?.text ?? "", /SUMMARY: a word was given\./);
  assert.ok(!JSON.stringify(messages).includes("walrus"));
  assert.deepEqual(messages.slice(0, kept.length), kept);
  const [call, result, ...rest] = messages.slice(kept.length);
  assert.deepEqual([call?.role, result?.role], ["assistant", "tool"]);
  assert.deepEqual(rest, [{ role: "user", text: newMessage }]);
}

const isCompactionWarning = (event: PiEvent): boolean =>
  event.method === "notify" && /compaction/i.test(String(event.message));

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

test("a role started with `branch_compact` knows a summary, the latest messages and the brief (AC-005.1)", async (t) => {
  const model = await startModel();
  const pi = await startLongConversation(model);
  model.answer(
    ask("branch_compact", "Plan the pond.", "planner"),
    { text: "SUMMARY: a word was given." },
    returnReport("The pond is planned."),
  );

  await runs(pi, 3, "Have the pond planned.");

  const [, , asking, summarising, started, after, ...more] = model.requests;
  assert.deepEqual(more, []);

  await t.test("the role's conversation", () => {
    assertSummarised(asking, started, "Plan the pond.");
    assertNoError(pi);
  });

  await t.test("the summary is made on the main conversation's model", () => {
    assert.match(conversation(summarising).at(-1)?.text ?? "", /walrus/);
    assert.equal(summarising?.model, "second");
  });

  await t.test("the main conversation is not compacted", () => {
    assert.equal(added(asking, after).at(-1)?.role, "user");
  });
});

test("`branch_compact` starts the role with a conversation too short to summarise (AC-008.2)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("branch_compact", "Plan the pond.", "planner"));

  await runs(pi, 2, "Have the pond planned.");

  const [asking, started, ...more] = model.requests;
  assert.deepEqual(conversation(asking), [{ role: "user", text: "Have the pond planned." }]);
  const [call, result, ...rest] = added(asking, started);
  assert.deepEqual([call?.role, result?.role], ["assistant", "tool"]);
  assert.deepEqual(rest, [{ role: "user", text: "Plan the pond." }]);
  assert.deepEqual(more, []);
  assertNoError(pi);
});

test("an interrupted `branch_compact` starts no role and opens the main conversation again (REQ-008)", async () => {
  const model = await startModel();
  const pi = await startLongConversation(model);
  const main = await sessionFile(pi);
  model.answer(ask("branch_compact", "Plan the pond.", "planner"));
  const answerTheCall = model.hold();
  model.hold();
  answerTheCall();

  await pi.prompt("Have the pond planned.");
  const asking = await model.waitForRequest(() => true, 2);
  await model.waitForRequest(() => true, 3);
  await pi.interrupt();
  await pi.waitForEvent(isCompactionWarning);

  assert.equal(await sessionFile(pi), main);
  await pi.run("Go on.");
  assert.equal(model.requests.length, 5);
  assert.deepEqual(added(asking, model.requests[4]).at(-1), { role: "user", text: "Go on." });
  assertNoError(pi);
});
