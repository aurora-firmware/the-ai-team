import assert from "node:assert/strict";
import { test } from "node:test";
import { settledAction } from "../session.ts";
import { type Answer, conversation, startModel } from "./support/model.ts";
import { type PiEvent, type PiSession, runs, startPi } from "./support/pi.ts";

const ask = (operation: string, text: string, role?: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation, text, role },
});

const isWarning = (event: PiEvent): boolean => event.method === "notify" && event.notifyType === "warning";

function assertNoError(pi: PiSession): void {
  assert.deepEqual(pi.events.filter((event) => event.type === "extension_error"), []);
}

test("a Developer whose runs end without a report is asked once, then the product owner is told (AC-010.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Heal the heron.", "developer"), { text: "It is healed." }, { text: "Truly healed." });

  await runs(pi, 3, "Have the heron healed.");
  const warning = await pi.waitForEvent(isWarning);

  assert.match(String(warning.message), /developer/i);
  await pi.send({ type: "get_state" });
  const [, brief, asked, ...more] = model.requests;
  assert.deepEqual(more, []);
  assert.equal(conversation(brief).at(-1)?.text, "Heal the heron.");
  const [answer, request] = conversation(asked).slice(-2);
  assert.deepEqual(answer, { role: "assistant", text: "It is healed." });
  assert.equal(request?.role, "user");
  assert.match(request?.text ?? "", /report/i);
  assertNoError(pi);
});

test("a Planner whose run ends with a question waits for the product owner's answer (AC-010.2)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Plan the pond.", "planner"), { text: "How deep is it?" });

  await runs(pi, 2, "Have the pond planned.");
  const state = await pi.send({ type: "get_state" });
  await pi.run("Two metres.");

  assert.deepEqual(state && typeof state === "object" && "isStreaming" in state ? state.isStreaming : undefined, false);
  assert.equal(model.requests.length, 3);
  const [question, answer] = conversation(model.requests[2]).slice(-2);
  assert.deepEqual([question, answer], [
    { role: "assistant", text: "How deep is it?" },
    { role: "user", text: "Two metres." },
  ]);
  assert.deepEqual(pi.events.filter(isWarning), []);
  assertNoError(pi);
});

test("a Planner whose run ends with a report as text is asked once, and the report reaches the main conversation (AC-010.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Plan the pond.", "planner"), { text: "The pond is planned." }, ask("return", "The pond is planned."));

  await runs(pi, 4, "Have the pond planned.");
  await pi.send({ type: "get_state" });

  const [, , asked, , ...more] = model.requests;
  assert.deepEqual(more, []);
  assert.match(conversation(asked).at(-1)?.text ?? "", /report/i);
  const last = conversation(model.requests.at(-1)).at(-1);
  assert.deepEqual(last, { role: "user", text: "Report of the planner:\n\nThe pond is planned." });
  assert.deepEqual(pi.events.filter(isWarning), []);
  assertNoError(pi);
});

test("an interrupted run that asks for a fresh Developer keeps the conversation open (AC-011.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Heal the heron.", "developer"));
  model.hold();

  const from = pi.events.length;
  await pi.prompt("Have the heron healed.");
  await model.waitForRequest(() => true);
  await pi.interrupt();
  assert.equal((await pi.waitForRunEnd(from)).aborted, true);
  await pi.run("Wait, the pond first.");

  assert.equal(model.requests.length, 2);
  const [first, second] = model.requests.map((request) => conversation(request).map((message) => message.text));
  assert.deepEqual(first, ["Have the heron healed."]);
  assert.deepEqual(second, ["Have the heron healed.", "Wait, the pond first."]);
  assert.deepEqual(pi.events.filter(isWarning), []);
  assertNoError(pi);
});

test("an interrupt after the request was remembered drops it (AC-011.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  // The second call keeps the run open, so the request is remembered while the run has not ended.
  const waiting = { tool: "bash", arguments: { command: "tail -f /dev/null" } };
  model.answer(
    { tools: [{ tool: "ai_team_session", arguments: { operation: "fresh", text: "Heal the heron.", role: "developer" } }, waiting] },
    ask("fresh", "Heal the reeds.", "developer"),
  );

  const from = pi.events.length;
  await pi.prompt("Have the heron healed.");
  await pi.waitForEvent((event) => event.type === "tool_execution_end" && event.toolName === "ai_team_session", from);
  await pi.interrupt();
  assert.equal((await pi.waitForRunEnd(from)).aborted, true);
  await pi.prompt("Mind the reeds instead.");

  // A request left over would make the tool refuse this one, and start the heron's Developer.
  const started = await model.waitForRequest((request) => /^Heal the /.test(conversation(request).at(-1)?.text ?? ""));
  assert.equal(conversation(started).at(-1)?.text, "Heal the reeds.");
  assertNoError(pi);
});

test("an interrupted Developer run is not asked for a report (AC-011.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(ask("fresh", "Heal the heron.", "developer"));
  model.hold()();
  model.hold();

  const from = pi.events.length;
  await pi.prompt("Have the heron healed.");
  await model.waitForRequest((request) => conversation(request).at(-1)?.text === "Heal the heron.");
  await pi.interrupt();
  const end = await pi.waitForRunEnd(pi.events.indexOf(await pi.waitForRunEnd(from), from) + 1);
  await pi.send({ type: "get_state" });

  assert.equal(end.aborted, true);
  assert.equal(model.requests.length, 2);
  assert.deepEqual(pi.events.filter(isWarning), []);
  assertNoError(pi);
});

test("a run that settles as aborted drops the request, and a missing report is asked for once (AC-010.1, AC-011.1)", () => {
  const state = { aborted: false, hasRequest: false, role: "reviewer", reportsAsked: 0, endedWithQuestion: false } as const;
  assert.equal(settledAction({ ...state, aborted: true, hasRequest: true }), "none");
  assert.equal(settledAction({ ...state, hasRequest: true }), "carry out");
  assert.equal(settledAction(state), "ask for report");
  assert.equal(settledAction({ ...state, reportsAsked: 1 }), "warn");
  assert.equal(settledAction({ ...state, role: "planner" }), "ask for report");
  assert.equal(settledAction({ ...state, role: "planner", endedWithQuestion: true }), "none");
  assert.equal(settledAction({ ...state, role: "planner", reportsAsked: 1 }), "warn");
  assert.equal(settledAction({ ...state, endedWithQuestion: true }), "ask for report");
  assert.equal(settledAction({ ...state, role: undefined }), "none");
});
