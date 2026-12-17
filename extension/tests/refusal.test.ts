import assert from "node:assert/strict";
import { test } from "node:test";
import { type Conversation, refusal, type SessionRequest } from "../session.ts";

const REQUESTS: SessionRequest[] = [
  { operation: "fresh", role: "reviewer", text: "Review the pond." },
  { operation: "branch", role: "reviewer", text: "Review the pond." },
  { operation: "branch_compact", role: "reviewer", text: "Review the pond." },
  { operation: "resume", role: "reviewer", text: "Review the pond again." },
  { operation: "return", text: "The pond is fine." },
  { operation: "compact", text: "Keep the pond." },
];
const MAIN: Conversation = { role: undefined, isSaved: true, hasRequest: false };
const ROLE: Conversation = { ...MAIN, role: "planner" };
const UNSAVED: Conversation = { ...MAIN, isSaved: false };

const ONLY_MAIN_STARTS = /only the main conversation starts a role/i;
const NOT_SAVED = /does not save/i;
const SECOND = /already asked/i;

type Reasons = Partial<Record<SessionRequest["operation"], RegExp>>;

/** Asks for each operation in the conversation: it is refused with the reason given here, or accepted. */
function assertRefused(conversation: Conversation, reasons: Reasons): void {
  for (const request of REQUESTS) {
    const reason = refusal(request, conversation);
    const expected = reasons[request.operation];
    if (expected === undefined) assert.equal(reason, undefined, request.operation);
    else assert.match(reason ?? "accepted", expected, request.operation);
  }
}

test("a role may only return and compact (AC-009.2)", () => {
  assertRefused(ROLE, {
    fresh: ONLY_MAIN_STARTS,
    branch: ONLY_MAIN_STARTS,
    branch_compact: ONLY_MAIN_STARTS,
    resume: ONLY_MAIN_STARTS,
  });
});

test("a main conversation that started no role may not return or resume (AC-009.2)", () => {
  assertRefused(MAIN, {
    resume: /has started no reviewer/i,
    return: /only a role returns a report/i,
  });
});

test("a main conversation resumes only a role it started (AC-009.2)", () => {
  const started: Conversation = { ...MAIN, startedRoles: ["developer"] };
  const resume = (role: "developer" | "reviewer") =>
    refusal({ operation: "resume", role, text: "Go on." }, started);
  assert.equal(resume("developer"), undefined);
  assert.match(resume("reviewer") ?? "accepted", /has started no reviewer/i);
});

test("a conversation pi does not save may only be compacted (AC-009.2)", () => {
  for (const conversation of [UNSAVED, { ...UNSAVED, role: ROLE.role }]) {
    assertRefused(conversation, {
      fresh: NOT_SAVED,
      branch: NOT_SAVED,
      branch_compact: NOT_SAVED,
      resume: NOT_SAVED,
      return: NOT_SAVED,
    });
  }
});

test("a second request in one run is refused, whatever the conversation", () => {
  for (const conversation of [MAIN, ROLE, UNSAVED]) {
    assertRefused(
      { ...conversation, hasRequest: true },
      {
        fresh: SECOND,
        branch: SECOND,
        branch_compact: SECOND,
        resume: SECOND,
        return: SECOND,
        compact: SECOND,
      },
    );
  }
});

test("an operation that needs a role is refused without one", () => {
  for (const operation of ["fresh", "branch", "branch_compact", "resume"] as const) {
    assert.match(refusal({ operation, text: "Review." }, MAIN) ?? "accepted", /name the role/i, operation);
  }
});
