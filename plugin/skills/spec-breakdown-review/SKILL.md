---
name: spec-breakdown-review
description: Validate a planned task plan before development starts (Gate 2). Use when the Planner has decomposed an approved spec or change-request into planned tasks, and the plan's coverage, dependencies, file conflicts, architecture consistency, atomicity and readiness must be confirmed.
allowed-tools: Read, Grep, Glob, Write, Edit
effort: high
---

# Spec Breakdown Review

**Ownership boundary:** this skill owns Gate 2, the technical readiness of a task plan: coverage, dependencies, file conflicts, consistency with the architecture, atomicity and verifiability. It does not reopen product or spec questions settled at Gate 1 or by the product owner's approval of a change-request. Plan content is `spec-breakdown`'s and `new-task`'s.

The main session runs this skill when the Planner returns the planned tasks of a breakdown, and acts on the result: it activates the plan on `PASS` and gives a `FAIL` to the Planner.

## Input Requirements

- **Approved work** — the path of the approved spec or approved change-request the plan implements.
- **Planned task files** — the absolute path of every planned task file. The tracker is outside the repository, so do not search for task files under `AI_TEAM_PROJECT_DIR/`.
- **Decision records** — the ADRs in `AI_TEAM_PROJECT_DIR/decisions/`; `accepted` ones are binding.
- **Architecture documents** — the documents the project guidance names for architecture and technology.
- **Project structure** — the current files, to verify paths and conflict risk.

Return `BLOCKED` when the approved work or the task paths are missing.

## Procedure

### Step 1: Read the Planning Context

Read the approved spec or change-request, every task file, the ADRs and the architecture documents.
Note each task's dependencies, files to touch, acceptance criteria and verification method.
A task may cite the spec's acceptance criteria instead of restating them (`new-task`, Cited or written): its criteria and their methods are then the spec's, and that is not a finding.

**A plan of one task.** The checks that compare the tasks of the plan with each other have nothing to check: Step 4, and in Steps 3 and 6 everything but the command of Step 3, a dependency on a task of another plan, the names the task consumes from one, and the last bullet of Step 6. Steps 2, 5 and 7 apply in full.

### Step 2: Check Coverage

- **Feature spec** — every REQ and AC that is not deferred is covered by some task's Source Requirements and Verification; flag missing coverage and behaviour no requirement asks for. A deferred requirement (heading ending in ` (deferred)`) has no task; a task that implements one is a finding.
- **Change-request** — every requested change is covered, and no task contradicts the approved change-request's intent.
- **The bootstrap spec** — like a feature spec, with one difference: a requirement that is already true in the repository needs no task. The Planner states for each such requirement the evidence that it holds; check that evidence. A plan for S-000 is a defect: S-000 has no task plan.

- **Running product** — when every task is complete, the product runs and each journey the specified requirements serve can be demonstrated on `AI_TEAM_INTEGRATION_BRANCH`, by its acceptance tests or a demonstration task. A plan built as one component layer after another, with nothing that runs until the last task, is a finding.

### Step 3: Check Dependencies

Run `ai-team validate --plan <spec-or-cr-id> --json` first. It reports the mechanical faults of the plan: a `depends-on` field that is missing, names no real task or forms a cycle; two tasks that touch the same file with no dependency between them; placeholder text; and a task with no verification. Every `error` it returns is a finding of this review; a `warning` names a task that lists no file, which is allowed (`new-task`, Files only where needed): Step 4 then checks by reading that no other task changes the same files.
Steps 3, 4 and 7 do not repeat those checks: they judge what a command cannot.

Flag a missing dependency wherever a task reads, modifies or relies on files or behaviour another task creates, and every circular dependency.

### Step 4: Check File Conflicts

Every pair of tasks that creates or modifies the same file is ordered by a dependency.

### Step 5: Check Architecture Consistency

- A task that contradicts an accepted ADR, the architecture documents, the approved spec or the change-request intent is a plan defect.
- A task that relies on what sits behind a seam the architecture documents record, other than the tasks that build that side of the seam, is a plan defect. So is a task that relies on a decision the architecture documents record as deferred.
- A task that relies on a technology or design that no architecture document or ADR decides is an architecture gap: the Architect decides it with `feature-architecture`, and the Planner revises the task to follow the decision.
- For a change-request, each spec amendment the Planner wrote states only what the approved change-request states. An amendment that adds, drops or alters behaviour beyond it is a plan defect the Planner corrects.

### Step 6: Check Interfaces

For each task's `Interfaces` block:

- Every **Consumes** entry is produced by a task listed under its `Dependencies`, or already exists in the repository.
- The consumed name and signature match the producing task's **Produces** entry exactly, including spelling, argument order and types.
- No two tasks **Produce** the same name with different signatures.
- No task body refers to a type, function or file that no task produces and the repository does not contain.

### Step 7: Check Atomicity and Verification

Flag a task that:

- has two outcomes that have nothing to do with each other; a task as large as the whole spec has one;
- has no Verification in a form `new-task`'s Verification Methods define (a test command, an `Inspection:` list, or a `Demonstration:` with steps and expected observation), or omits the project's full-suite command when the project documents one;
- verifies a criterion by a method other than the one its source acceptance criterion names (for a change-request, the one `new-task`'s rule for choosing the method gives); a criterion whose Verification names the project's own tests has no task, and is not uncovered;
- plans a test `new-task`'s Verification Methods rule out: that needs an inspection;
- plans a test without its scope, or a test that is not a loop test (a fixed sleep, an assertion on measured time or load);
- is an inspection of prose whose reference list is empty or omits the source spec;
- contains placeholder text: `TBD`, `TODO`, "implement later", "add appropriate error handling", "similar to Task N", or an undefined reference.

### Step 8: Correct and Decide

Fix these directly in the planned task files and list each under `Corrections made`: an obvious missing dependency, a file-ordering dependency, an obvious naming mismatch. Write a dependency in the task's `depends-on` frontmatter field (for example `depends-on: [T-012]`), and in its Dependencies section too: the loop orders tasks by the field alone. Run `ai-team validate --plan <id>` again afterwards. Every other finding is a correction request to the Planner, naming the task IDs and what must change; never rewrite a task's intent.

A product-scope concern is noted as non-blocking feedback, not a finding.
Task size and tier are the Planner's decision (`new-task`, Sized) and are never a finding: a remark on either is noted as non-blocking feedback too.
An approved criterion that cannot be verified by a loop test, an inspection or a demonstration (it is not repeatable, as `new-task`'s Verification Methods describe) is not planned around: the plan can be made ready only by changing the approved spec, so the result is `ESCALATE`, naming the criterion and the repeatable forms the product owner may choose between, as a spec amendment or a change-request.

| Result | When | Next Owner |
|---|---|---|
| `PASS` | No finding is left, including when every finding was fixed under `Corrections made` | `Development Loop`: the main session activates the plan (`ai-team plan activate <id>`) |
| `FAIL` | Any correction request remains, including an architecture gap | `Planner`, who revises; Gate 2 then runs again |
| `BLOCKED` | An input is missing | `Planner` |
| `ESCALATE` | The plan can be made ready only by changing the approved spec or the approved change-request intent | `Product Owner` |

## Escalation

The Architect is the escalation target, so this escalation goes to the product owner.
Return `ESCALATE` only when the approved spec or the approved change-request intent must change; every other problem is a `FAIL` back to the Planner.
Append the Escalation Request block (`role-report`) and the Product Owner Escalation Report in the format `escalation-review` owns.

Fill the escalation request's four fields (`role-report`) for this trigger: **Problem** — the requirement or intent the plan cannot be made consistent with; **Attempted** — the checks run and the corrections made or requested; **Failed because** — why the approved spec or change-request must change; **Question** — the decision the product owner must make.

## Output Format

The verdict goes in `Result:`.

```text
Work reviewed: <path of the approved spec or change-request>
Tasks reviewed: <count>

Findings:
- <task ID or area>: <finding and the change required>

Corrections made:
- <task ID>: <edit made>

Non-blocking feedback:
- <product-scope concern or remark on task size, or "none">
```

## Quality Criteria

- Every planned task was checked against every step.
- Every finding names the task and the exact change required.
