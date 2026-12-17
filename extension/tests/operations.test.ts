import assert from "node:assert/strict";
import { test } from "node:test";
import { readRole } from "../plugin.ts";
import {
  type Answer,
  conversation,
  type ModelRequest,
  type StandInModel,
  startModel,
} from "./support/model.ts";
import { type PiEvent, type PiSession, runs, sessionFile, startPi } from "./support/pi.ts";
import { type PiScreen, startPiScreen } from "./support/terminal.ts";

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

test("a resumed Reviewer knows its first brief and answer and the new brief (AC-007.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(
    ask("fresh", "Review the heron.", "reviewer"),
    { text: "The heron limps." },
    returnReport("The heron is not fine."),
  );
  model.hold()();
  model.hold()();
  const giveReport = model.hold();
  await runs(pi, 2, "Have the heron reviewed.");
  const reviewer = await sessionFile(pi);
  // The Reviewer gave no report, so the extension asks for it, and the Reviewer returns it.
  const from = pi.events.length;
  giveReport();
  await pi.waitForRunEnd(pi.events.indexOf(await pi.waitForRunEnd(from), from) + 1);
  model.answer(ask("fresh", "Heal the heron.", "developer"), returnReport("The heron is healed."));
  await runs(pi, 3, "Have the heron healed.");
  model.answer(ask("resume", "Review the heron again.", "reviewer"));

  await runs(pi, 2, "Have it reviewed again.");

  const [brief, answer, request, call, result, ...rest] = conversation(model.requests.at(-1));
  assert.deepEqual([brief, answer], [
    { role: "user", text: "Review the heron." },
    { role: "assistant", text: "The heron limps." },
  ]);
  assert.equal(request?.role, "user");
  assert.deepEqual([call?.role, result?.role], ["assistant", "tool"]);
  assert.deepEqual(rest, [{ role: "user", text: "Review the heron again." }]);
  assert.equal(await sessionFile(pi), reviewer);
  assertNoError(pi);
});

test("`resume` takes the newest conversation this one started, on the model it ran on (REQ-007)", async () => {
  const model = await startModel();
  const pi = await startPi({ model, models: ["main", "second"] });
  const main = await sessionFile(pi);
  model.answer(ask("fresh", "Review the heron.", "reviewer"));
  await runs(pi, 2, "Have the heron reviewed.");
  const heron = await sessionFile(pi);
  await pi.send({ type: "switch_session", sessionPath: main });
  model.answer(ask("fresh", "Review the pond.", "reviewer"));
  await runs(pi, 2, "Have the pond reviewed.");
  const pond = await sessionFile(pi);
  await pi.send({ type: "new_session" });
  model.answer(ask("fresh", "Review the reeds.", "reviewer"));
  await runs(pi, 2, "Another conversation: have the reeds reviewed.");
  // The oldest conversation is now the last one used.
  await pi.send({ type: "switch_session", sessionPath: heron });
  await pi.run("Is it well?");
  await pi.send({ type: "switch_session", sessionPath: main });
  await pi.send({ type: "set_model", provider: "stand-in", modelId: "second" });
  model.answer(ask("resume", "Review it again.", "reviewer"));

  await runs(pi, 2, "Have it reviewed again.");

  assert.equal(await sessionFile(pi), pond);
  assert.deepEqual(model.requests.slice(-2).map((request) => request.model), ["second", "main"]);
  assertNoError(pi);
});

test("a compacted conversation goes on with a summary, without the product owner (AC-008.1)", async (t) => {
  const model = await startModel();
  const pi = await startLongConversation(model);
  const main = await sessionFile(pi);
  model.answer(ask("compact", "Keep the word."), { text: "SUMMARY: a word was given." });

  await runs(pi, 2, "Save some room.");

  const [, , asking, summarising, goingOn, ...more] = model.requests;

  await t.test("the next request of the conversation", async () => {
    assertSummarised(asking, goingOn, conversation(goingOn).at(-1)?.text ?? "");
    assert.deepEqual(more, []);
    assert.equal(await sessionFile(pi), main);
    assertNoError(pi);
  });

  await t.test("the summary is made with the given focus (REQ-008)", () => {
    assert.match(conversation(summarising).at(-1)?.text ?? "", /Keep the word\./);
  });
});

test("`compact` in a role's conversation too short to summarise goes on with it as it is (REQ-008)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Plan the pond.", "planner"), ask("compact", "Keep the pond."));

  await runs(pi, 3, "Have the pond planned.");

  const [, planning, goingOn, ...more] = model.requests;
  const [call, result, message, ...rest] = added(planning, goingOn);
  assert.deepEqual([call?.role, result?.role, message?.role], ["assistant", "tool", "user"]);
  assert.deepEqual([...rest, ...more], []);
  assertNoError(pi);
});

test("a `compact` that fails sends nothing and tells the product owner (REQ-008)", async () => {
  const model = await startModel();
  const pi = await startLongConversation(model);
  const main = await sessionFile(pi);
  // pi takes a summary that calls a tool for a failure, and does not try again.
  model.answer(ask("compact", "Keep the word."), { tool: "bash", arguments: { command: "true" } });

  await pi.prompt("Save some room.");
  await pi.waitForEvent(isCompactionWarning);
  await pi.run("Go on.");

  const [, , asking, , goingOn, ...more] = model.requests;
  const [call, result, ...rest] = added(asking, goingOn);
  assert.deepEqual([call?.role, result?.role], ["assistant", "tool"]);
  assert.deepEqual(rest, [{ role: "user", text: "Go on." }]);
  assert.deepEqual(more, []);
  assert.equal(await sessionFile(pi), main);
  assertNoError(pi);
});

/**
 * On pi's own screen, which takes input while it compacts: a main conversation asks for the
 * operation, and the product owner sends notes before the summary is there.
 */
async function sendDuringCompaction(
  model: StandInModel,
  operation: Answer,
  notes: string[],
  summary: Answer = { text: "SUMMARY" },
  draft = "",
): Promise<PiScreen> {
  const screen = await startPiScreen({ model, settings: SETTINGS });
  model.answer({ text: "The word is walrus." }, { text: "So it is." }, operation, summary, { text: "How deep is it?" });
  await screen.enter("Remember the word walrus.");
  await screen.waitForText("The word is walrus.");
  await screen.enter(LONG_MESSAGE);
  await screen.waitForText("So it is.");
  model.hold()();
  const finishSummary = model.hold();
  await screen.enter("Have the pond planned.");
  await model.waitForRequest(() => true, 3);
  for (const note of notes) await screen.enter(note);
  await screen.waitForText("Queued message for after compaction");
  if (draft !== "") {
    screen.tmux("send-keys", "-t", screen.pane, "-l", draft);
    await screen.waitForText(draft);
  }
  finishSummary();
  return screen;
}

/** The messages sent to the agent since it asked for the operation. */
function sentSince(request: ModelRequest): string[] {
  const messages = conversation(request);
  const result = messages.findLastIndex((message) => message.role === "tool");
  return messages.slice(result + 1).filter((message) => message.role === "user").map((message) => message.text);
}

test("the work goes on after `compact` when the product owner wrote meanwhile (REQ-008)", async () => {
  const model = await startModel();
  await sendDuringCompaction(model, ask("compact", "Keep the word."), ["Mind the reeds."]);

  const goingOn = await model.waitForRequest((request) => sentSince(request).length === 2, 4);

  assert.ok(sentSince(goingOn).includes("Mind the reeds."));
});

test("`branch_compact` starts the role when the product owner wrote meanwhile (REQ-004, REQ-005)", async (t) => {
  const model = await startModel();
  const notes = ["Mind the reeds.", "Mind the frogs."];
  const screen = await sendDuringCompaction(model, ask("branch_compact", "Plan the pond.", "planner"), notes);

  const started = await model.waitForRequest((request) => sentSince(request).includes("Plan the pond."), 4);
  await screen.waitForText("How deep is it?");

  await t.test("every request in the new conversation has the role's instructions", () => {
    assert.ok(model.requests.slice(4).includes(started));
    for (const request of model.requests.slice(4)) {
      const system = request.messages.filter((message) => message.role === "system");
      assert.ok(system.some((message) => message.text.includes(readRole("planner").instructions)));
    }
  });

  await t.test("nothing the product owner wrote is lost", () => {
    for (const note of notes) assert.ok(screen.read().includes(note), note);
  });
});

/** The lines of pi's editor: the text between the last two rules of the screen. */
function editorLines(screen: PiScreen): string[] {
  const lines = screen.visible().split("\n");
  const rules = lines.flatMap((line, index) => (line.startsWith("──") ? [index] : []));
  return lines
    .slice(rules.at(-2)! + 1, rules.at(-1))
    .map((line) => line.trim())
    .filter((line) => line !== "");
}

test("a `branch_compact` that fails gives back what the product owner wrote meanwhile (REQ-008)", async () => {
  const model = await startModel();
  // A note that is part of the draft, and a note written twice, must not be taken for one another.
  const notes = ["no", "Mind the frogs.", "no"];
  const draft = "I know the pond";
  // pi takes a summary that calls a tool for a failure, and does not try again.
  const screen = await sendDuringCompaction(
    model,
    ask("branch_compact", "Plan the pond.", "planner"),
    notes,
    { tool: "bash", arguments: { command: "true" } },
    draft,
  );

  await screen.waitForText("did not finish");

  await screen.waitUntil(() => editorLines(screen).includes("Mind the frogs."));
  assert.deepEqual(editorLines(screen), [...notes, draft]);
  assert.equal(model.requests.length, 4);
});
