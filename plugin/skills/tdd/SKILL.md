---
name: tdd
description: Implements assigned tasks using their planned verification method, a test-driven cycle for test tasks or a recorded inspection or demonstration for the others. Applies the test-driven cycle to bug fixes after a Diagnosis Log exists.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, Skill(debug), Skill(receive-code-review), Skill(git-conventions)
---

# Test-Driven Development (TDD)

## Input Requirements

- **Task or bug file** — with acceptance criteria, or with Fix Verification steps and a recorded Diagnosis Log.
- **Project test setup** — test framework, directory structure and how to run the tests, including the full suite when the project documents one. An inspection task also needs the references its Verification section lists.
- **Target-project coding guidance** — the project `AGENTS.md`, the coding guidelines and architecture documents the project guidance names, README, build configuration, and any product-owner instructions. The framework standards are the `coding-standards` skill.

Task and bug files live in the local tracker, outside version control; the active loop passes their path.
Read them, but never edit them: return new log content as a handoff.

## Procedure

### Step 0: Read the Work Log

Before anything else, read every existing Work Log entry.
If the latest Review Verdict lists `Open` findings, answer them with `receive-code-review` before new work.

For a bug fix, also read the Diagnosis Log. It must hold a complete fix contract, as the `debug` skill defines it.
If it has none, or the latest one is incomplete, return `BLOCKED` naming what is missing: diagnosis is a separate, recorded cycle and never runs inline here.
The fix contract is the implementation target.

**Base state.** Before the first change on the work item, know whether the full suite is green on the base, so a later failure is clearly yours or clearly pre-existing:

- A bug fix: the Diagnosis Log records the base state; cite it and do not run the suite before starting. This takes precedence over the bullets below.
- A task whose active loop states the base is green: trust it and do not run the suite before starting. Cite the statement under Verification (Step 9).
- Any other task (no loop, or the loop says nothing about the base): run the full suite before your first change and list the run under Verification.

A test that fails on the base is pre-existing: name it in the Work Log and leave it alone unless the work item covers it.
On a later session of the same work item (after a review), the base state is already recorded: do not establish it again.

### Step 1: Read the Acceptance Criteria or Fix Verification

For each task criterion or Fix Verification step, identify the testable behavior: its input, expected output, and edge cases (boundaries, empty input, error conditions). When the behavior involves time, order or another process, also name what the test controls: the clock it moves, the state or event it waits on.
Before writing a test, look for an existing test that already proves the criterion; if one does, cite it under Scenarios and write no second one. Otherwise choose the smallest scope that can prove it (unit, integration or journey, as `new-task`'s Verification Methods describe). Proving it at a smaller scope than the task planned needs no escalation: say so in the Work Log.
For a bug fix, the first test reproduces the diagnosed defect when practical.

**Cited criteria.** When the task's Acceptance Criteria cite the spec, read those criteria in the spec: they are the task's criteria, each verified by the method the task's Verification section records for it.

**Your own breakdown.** A task may be as large as a whole spec. When it covers more than one slice, decide the order of the slices yourself, from the spec and the architecture documents, before the first test: each slice ends with behaviour a test can exercise end to end. Work one slice at a time through Steps 2-7, and put the breakdown at the top of your first Work Log entry (Step 9). It needs no approval, and you may change it; say so in the entry.

### Step 2: Write the Test

Write one failing test for the next criterion, following the `coding-standards` testing rules.

### Step 3: Verify the Test Fails

Run it. It must fail, for the reason the criterion describes.
If it passes, it does not test the new behavior: rewrite it.
A test that something does not happen passes before the code exists, so it cannot be seen red here. Once the code is written, show that it can fail by breaking the product on purpose (remove the guard, call the forbidden path), run it, see it fail, restore the code, and record the break and the failure in the Work Log.

### Step 4: Write the Minimal Implementation

Write the simplest code that makes the test pass, with no logic, error handling or features beyond what the test requires.

### Step 5: Verify the Test Passes

Run it. It must pass. If it fails, fix the implementation, not the test (unless the test was wrong).
If Step 4 → Step 5 fails three consecutive times on the same criterion, apply the Escalation section.
If a test fails in a way the cycle does not explain, or code misbehaves, apply the `debug` skill; its fix contract goes in this session's Work Log entry (Step 9).

### Step 6: Refactor

Clean up without changing behavior, then run the tests of the code you changed again.
Do not run the project's full suite after a change: `integrate` runs it once per branch, before the merge (Gate 4). For an item on a branch of its own, a failure there returns to you as a review finding. On a plan branch it runs when the plan's last item is done, and a failure is filed as a bug on the plan.

### Step 7: Commit the Cycle

Commit the red → green → refactor cycle on the assigned branch with the `git-conventions` skill.
When code came before its test, remove the code, commit the failing test on its own, then write the code against it in the next commit; a failing test in a branch's history is acceptable.

### Step 8: Repeat

Return to Step 2 until every criterion has a passing test.

### Step 9: Write the Work Log Handoff

This skill owns the Work Log entry. Write one per session:

```markdown
### Session N — YYYY-MM-DD
<Free prose: what was done, decisions made, what was tried and rejected, what remains,
and anything the Reviewer should look at.>

Verification:
- `<command>` — <decisive output: exit code, pass and fail counts, failing test names>

Scenarios:
- <AC scenario cited in Source Requirements> — <the test or check that verifies it>

Remaining:
- <slice or criterion not done yet>
```

- **Verification** lists every command run as evidence this session: the base state (Step 0), and the task's Verification commands or the bug's Fix Verification. Record the output you saw; a command not run is listed as `not verified: <command> — <reason>`. The project's full-suite command, wherever it is listed, is not run here: list it as `not verified: <command> — runs at integration (Gate 4)`. The Reviewer cites these lines instead of re-running them. Every command is re-runnable from the branch: a script it runs is committed or quoted in full in the entry.
- **Scenarios** appears only when Source Requirements cites AC scenarios.
- **Remaining** appears only when the session ends before the task is done, for example when its context runs short: commit what is done, with its tests passing, and list what is left. The loop then continues the task with no review in between, and escalates a session that hands over a `Remaining` list with no commit of its own. An entry without it claims the whole task.
- Add the inspection or demonstration record, a `debug` fix contract, and the `#### Review answers` block from `receive-code-review` when they apply.
- `N` increments across all sessions on the work item.

When an open finding says the branch no longer contains `AI_TEAM_INTEGRATION_BRANCH`, sync it (`git-conventions`, Syncing a Work Branch) and list the merge commit in the entry. Otherwise do not sync.
Return the entry to the active loop, which appends it under `## Work Log`.

## Inspection and Demonstration Tasks

These apply to the criteria a task's Verification section lists under an `Inspection:` or `Demonstration:` line, anywhere in the section (a template comment may precede it).
For those criteria, work through them in place of Steps 2-6 and write no test; the task's other criteria go through Steps 2-6:

1. Make the change, within Files to Touch when the task lists files.
2. **Inspection:** check each listed acceptance criterion against the changed artifact. For prose, read every listed reference (the source spec, the accepted ADRs, and S-000 when listed, read now rather than at session start) and fix every conflict in the changed text.
   **Demonstration:** run the listed command or steps and compare the outcome with the expected observation.
3. Commit as in Step 7. The Step 9 entry holds the record: for an inspection, each criterion and reference checked, each conflict found and how it was fixed, and the result; for a demonstration, the command or steps run and the observed outcome. The full-suite regression check runs at integration, as for any task.
4. If the change alters product behavior a test should cover, or a conflict can be resolved only by changing a reference document, apply the Escalation section instead of adding an undeclared test.

Steps 0, 7 and 9 still apply.

## Escalation

Return `ESCALATE` on any of these, and do not resume until the Architect responds. The active loop routes the request through `escalation-review`.

- **Retry threshold** — three consecutive Step 4 → Step 5 failures on the same criterion.
- **Boundary violations** (escalate on first detection):
  - The work needs a file outside its scope: for a task that lists files, a file not under `Files to Touch`; for one that lists none, a file that serves none of its criteria; for a bug, code beyond the fix contract's isolated fault and its regression test.
  - It depends on another task not listed under `Dependencies`.
  - The criteria cannot be met without changing the approved specification.
  - The requirements are contradictory, ambiguous or untestable, or a criterion cannot be proven by a repeatable test (it needs real time, the host's processes or ports, or a fixed sleep). Do not build a harness around it.

Fill the escalation request's four fields (`role-report`) for this trigger: **Problem** — the criterion that will not pass, or the boundary hit; **Attempted** — implementations tried and the retry count, or why the boundary cannot be honoured; **Failed because** — test output, scope mismatch, or the contradictory or ambiguous requirement; **Question** — the guidance needed to continue within the approved specification.

## Output Format

- **Commits** — tests and implementation (or the inspected or demonstrated change) on the assigned branch, one per cycle, plus the failing-test commit of a Step 7 recovery.
- **Work Log handoff** — the Step 9 entry.

## Quality Criteria

- Every criterion has a test that was seen failing and then passing, or, for an inspection or demonstration task, a record that covers every listed criterion and reference or step.
- Tests cover success and failure paths, and all of them pass together.
- No code exists that no test requires.
- The Work Log entry lists every verification command with the output actually seen.

## Rationalizations

These thoughts mean stop and return to the test-first cycle.

| Excuse | Reality |
|---|---|
| "It is too simple to need a test first." | Simple code breaks too. The test takes a minute and fixes the behavior in place. |
| "I already wrote the code; deleting it is wasteful." | Rewriting from a failing test gives code you can trust; tests bolted on afterwards do not. |
| "I will add the tests right after." | A test written after the code passes on its first run, so it proves nothing. |
| "I will break the code afterwards to show the test fails." | For a test of new behavior, breaking code after the fact is not a red step; recover as Step 7 says. Only a test that something does not happen is shown to fail that way (Step 3). |
| "I manually checked it, so it works." | A manual check is not repeatable or recorded. The next change breaks it unnoticed. |

## Common Pitfalls

- **Over-refactoring** — refactor only what slows the next cycle, never preemptively.
- **Giant test functions** — a test checks one behavior; split one whose assertions check several. One behavior per test does not mean one run per assertion: several tests may read one finished run.
- **Waiting on time** — a fixed sleep, or an assertion on how long something took, makes the test depend on the machine. Wait on a state or an event through the project's shared wait helper.
