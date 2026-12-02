# AI Team Workflow Overview

The workflow runs in increments: each one takes a few small specs, spec amendments and change-requests to a running product the product owner sees at Gate 5, and its feedback feeds the next increment.
The project's phase — MVP before the `1.0.0` release, Evolution after it — changes some rules along the way; [`product_phases.md`](product_phases.md) owns them.

## End-to-End Flow

```
Feature Request (product owner)          Change Request (product owner)
    ↓                                      │
┌──────────────────────────┐               │  lighter intake —
│  PLANNER: Brainstorm     │  ← interactive│  no full brainstorm;
│  Explore ideas           │   exploration │  its approval is Gate 1
│  Produce the spec        │               │
└─────────┬────────────────┘               │
          ↓                                │
┌──────────────────────────┐               │
│  ARCHITECT: one pass     │◄──────────────┘
│  Consistency review      │  ← does it contradict anything?
│  Feature architecture    │  ← how it is built
│  ADRs, architecture docs │
└─────────┬────────────────┘
          ↓
  ★ GATE 1: Approval (product owner) ★
          ↓
┌──────────────────────────┐
│  PLANNER: Task Breakdown │
│  Atomic tasks            │  ← structured decomposition
│  Dependencies mapped     │
│  Verification defined    │
└─────────┬────────────────┘
          ↓
┌──────────────────────────┐
│  GATE 2: Task Plan       │  ← Architect evaluates
│  Preflight               │
│  Validate decomposition  │
│  Catch conflicts early   │
└─────────┬────────────────┘
          ↓
┌──────────────────────────────────────────────────────┐
│  DEVELOPMENT LOOP (product owner starts; autonomous) │
│                                                      │
│  ┌───────────────────────────────────────────────┐   │
│  │  SEQUENTIAL EXECUTION (per task)              │   │
│  │                                               │   │
│  │  ┌─────────────┐                              │   │
│  │  │  DEVELOPER  │  ← test-driven development   │   │
│  │  │ (one task)  │                              │   │
│  │  └──────┬──────┘                              │   │
│  │         ↓  (max 2 retries)                    │   │
│  │  ┌─────────────┐  FAIL ──────────────┐        │   │
│  │  │  REVIEWER   │  ← two-stage review │        │   │
│  │  └──────┬──────┘                     │        │   │
│  │         │ PASS                       │        │   │
│  │         ↓                            ↑        │   │
│  │  Integration → test + merge + done   │        │   │
│  │  Repeat for next task ───────────────┘        │   │
│  └───────────────────────────────────────────────┘   │
│                                                      │
│  Ends when no task can run; blocked tasks wait       │
└─────────┬────────────────────────────────────────────┘
          ↓
   ★ GATE 5: Release Sign-off (product owner) ★
          ↓
   Release tagged (0.x.y in the MVP phase)
          ↓
   Feedback → next increment (new specs, filled
   deferred requirements, change-requests, bugs)
```

## Phase Details

### 0. System Overview (S-000)

**Role:** Planner.
**Procedure:** `new-system-overview`.
**Input:** What the project is for and how it divides into components, as described by the product owner; for an existing project, also its approved specs, accepted ADRs, documentation, and code.
**Output:** The system overview specification, S-000, in `ai-team/specs/`, including the MVP scope.

For a new project the Planner proposes `new-system-overview` before brainstorming the first feature, so every later spec is written against a shared description of the system.
The step is optional for projects that already have specs; the product owner may add S-000 at any time.
It is also the entry point for brownfield adoption: a project with existing code uses S-000 to record what the project is for and how it divides, not how it is built today, before new features are specified.

S-000 also decides the MVP scope: it marks each use case `MVP` or `Later` and each component as needed by the MVP or not ([system overview spec](../guidelines/system_overview_spec.md)). In the MVP phase, feature specs cover the MVP use cases, and the first increment builds a walking skeleton: the thinnest path through the MVP components that completes one MVP use case end to end ([increments](product_phases.md#increments)).

S-000 describes the system as a whole and is a reference only: it never has a task plan. Solution work comes from feature specs, and the project bootstrap has its own spec; both are checked against S-000.

S-000 has no task plan, so its planning branch does not wait for Gate 2. After Gate 1, the Planner sets S-000 to `approved` and merges its planning branch into `dev-agent` with `--no-ff`.
For a brownfield S-000, the Planner then lists the overlaps, gaps, and disagreements the draft reported as candidate change-request entries; the product owner decides which side of each disagreement changes and whether to start the change request that brings the existing specs in line with S-000's components.

### Project bootstrap

**Role:** Planner, then Architect.
**Procedure:** `ai-team spec new --bootstrap`, then the same steps as any spec.
**Input:** The approved S-000.
**Output:** The bootstrap spec, the technology decisions the product owner settled, and the bootstrap task plan.

The bootstrap is needed before any feature work, and its technology choices can only be made by the product owner or once the project is defined. It is agreed in two parts.

**A fixed contract, the same for every project.** The bootstrap spec is created from the framework's template once S-000 is approved. Its requirements say what must be true afterwards and name no technology: a fresh checkout builds with one documented command; the test command runs and passes and is recorded as the baseline; the project guidance names the build, test, lint and run commands and where the architecture document, the technology document and the coding guidelines are; those documents exist; the environment is reproducible; the README describes the project.
Because every bootstrapped project meets this contract, agents and skills can speak of "the coding guidelines the project guidance names" without guessing a path.

**One decision round, questions first.** In its pass on the bootstrap spec the Architect proposes, for each Decisions needed question of S-000 not marked `Later`, one answer with one alternative and the reason, from S-000's use cases and components. The product owner gets them as one batch and, for each, picks an option, states a constraint, or leaves it to the Architect. The answers are settled together with the approval of the bootstrap spec, as one Gate 1 stop. The Architect then records them in the technology and architecture documents and as ADRs.
No technology is chosen inside a task: a Developer builds on recorded answers.

After that the bootstrap is an ordinary spec: Task Breakdown, Gate 2, the work loop, and spec-truth reconciliation.
In a project with existing code, each requirement of the contract is checked first, and tasks are planned only for what is not yet true.
While no baseline test command exists, the loop runs the bootstrap tasks after the product owner confirms that no automated baseline is available.

### 1. Brainstorm

**Role:** Planner (creative mode).
**Procedure:** Interactive brainstorming.
**Input:** Feature request or problem description from the product owner.
**Output:** Specification document in `ai-team/specs/`, written after the product owner has confirmed the direction.

This phase is **interactive**. The Planner does not produce a finished document for cold review — it works with the product owner through a dialogue:

1. Reads the request and checks for ambiguities.
2. Asks focused clarifying questions (batched, about five per round as a recommendation) if material unknowns exist, covering the six internal brainstorm categories. Runs a second round if coverage requires it. Stops and waits for answers.
3. Generates at least two solution alternatives when the need has real design choices, and presents them briefly. When it has only one sensible shape, says so and why; the spec then records `None`, with that reason, under Alternatives Considered.
4. Proposes, with the alternatives, the slice the coming increment builds and what it defers. Asks the product owner to pick a direction (or provide the deciding constraint) and to correct the slice. Stops and waits.
5. Asks follow-up questions on scope or behaviour if the chosen direction still has gaps. One round maximum.
6. Presents the chosen approach once, in five sections, and takes the product owner's corrections by section. Their confirmation is the go-ahead to write.
7. Writes the specification with `new-spec`, which asks any remaining product-owner-answerable `[TODO]` markers as one batch, sets the spec to `review`, commits it on the planning branch, and stops.
8. The Planner then arranges the Architect's pass: the Architecture Consistency Review and Feature Architecture, one after the other (it hands back to the main session, which spawns the Architect). It revises the spec on the planning branch until the pass has no spec finding left, and presents it to the product owner for Gate 1 as its differences from the summary they confirmed.

The Planner asks before it writes: it never drafts a spec from its own assumptions to have it corrected afterwards.
It stops for the product owner only to gather information or a decision, never to confirm again what was just decided.
What was asked, answered and decided is kept in a brainstorm record in the local tracker. The spec is written from it, and a brainstorm restarted after a rejected direction starts from the record, not from the discarded discussion.

**Ends when:** The product owner approves the specification at Gate 1; `new-spec` then sets it to `approved` and commits on the planning branch.
Because the product owner shaped the spec throughout the dialogue, Gate 1 approval should be quick.

**Lighter path — change-request:** For changes to an existing, already implemented part of the project that do not warrant a full new spec, the product owner starts a change-request (`CR-NNN-<slug>.md` in the local tracker) instead of the full brainstorm flow. Only the product owner starts one: another role that finds approved scope in need of change says so in its report, and the product owner decides. The Planner writes the change-request with the product owner. A change-request records desired changes and possible spec amendments, then produces tasks and amendments as needed. The Planner resolves product-owner-answerable `[TODO]` markers before the product owner approves the change-request. That approval is Gate 1 for the change ([one approval rule](quality_gates.md#gate-1-specification-approval)): the approved change-request states the intended scope, and its statement of change is copied into the Amendment Log of each spec it amends, so the approved scope is versioned. Larger features use the full brainstorm. The CLI command `ai-team change-request new` creates a change-request document from the bundled template.

Feature specs follow the authoring contract in `guides/spec_authoring_guide.md`, implemented by the `new-spec` skill.
A spec states in full only the requirements the coming increment builds; the rest it records as [deferred requirements](product_phases.md#deferred-requirements), each a one-line intent whose detail is TBD.
Filling a deferred requirement later is a spec amendment that passes the Architect's consistency review and Gate 1 like any spec, then Feature Architecture, Task Breakdown and Gate 2.
A spec describes what the product does: its behaviour, requirements and interfaces. It makes no technology choice and records no implementation design; those are decided in Feature Architecture, in the Architect's pass before Gate 1.

### Feature Architecture

**Role:** Architect.
**Procedure:** `feature-architecture`, run by the Architect in the same pass as the Architecture Consistency Review, before Gate 1. The Planner requests the pass once the spec or change-request is TODO-free, and the main session starts it.
**Input:** The TODO-free spec or change-request, the project's architecture documents, accepted ADRs, and the coding guidelines.
**Output:** The architecture documents updated on the spec's or change-request's planning branch, and any ADRs committed on the branch that is checked out, or a record that the existing architecture already covers the work.

The spec says what the product does. The architecture says how it is built: technology, protocol stacks, and implementation design. The coding guidelines say how code is written with that stack.
This step decides the how for one spec or change-request. The Architect checks whether the existing architecture covers the work. Where it does not, the Architect decides the missing technology and design, records each durable decision as an ADR, and updates the architecture documents. What the Architect finds wrong with the spec (a requirement no design can meet, a technology choice written into it) goes back to the Planner as a spec finding and is fixed before Gate 1, so the product owner approves a spec that can be built as written.

In the MVP phase the Architect also designs for change: it rates each need stable or volatile, puts each volatile need behind a seam recorded in the architecture documents, defers the decisions the MVP does not need, and marks the ADRs it accepts provisional ([the Architect designs for change](product_phases.md#the-architect-designs-for-change)).

The project bootstrap writes the first architecture documents (by default `docs/development/architecture.md` and `docs/development/tech_stack.md`; the project guidance names their location). S-000 has no Feature Architecture step: its bootstrap tasks write those documents. Task breakdown, Gate 2, development, and review follow the architecture documents.

### 2. Task Breakdown + Gate 2

**Role:** Planner (structured mode), then Architect (Gate 2 evaluator).
**Procedure:** Structured task decomposition.
**Input:** Approved specification (or approved change-request), and the architecture from Feature Architecture.
**Output:** Set of tasks in the local tracker, created as `planned`, validated by the Architect, and set to `pending` once the planning branch merges.

The Planner does not start the Architect itself. Once during breakdown it stops and hands back to the main session (the product owner's session) with the Architect as next owner: after it writes the task files, for Gate 2. Feature Architecture was decided before Gate 1; the Planner hands back for it at the start of the breakdown only when approved work has none. The main session starts the Architect with the Planner's inputs, then resumes the Planner with the Architect's result.

During breakdown the Planner explicitly considers whether the spec changes require documentation updates or test coverage updates. When they do, those updates are planned as implementation tasks or acceptance criteria — not as prerequisites before task creation. If documentation and test updates are not needed, the Planner omits them without creating placeholder tasks.

The Planner orders the plan as vertical slices, so that when its tasks are completed the product runs and the journeys the spec's specified requirements serve can be demonstrated ([increments](product_phases.md#increments)). Deferred requirements get no tasks.

The Planner also gives each task a verification method: a test, an inspection, or a demonstration, as defined in `ai-process/guidelines/verification_methods.md`. Each task regenerates the generated files its own change affects and lists them in Files to Touch, so a plan has no trailing "regenerate everything" task.

Before task breakdown starts, the input artifact must be ready for execution: an approved spec must already be free of product-owner-answerable `[TODO]` markers, and an approved change-request must already be TODO-free, product-owner-approved, and reconciled against Architect consistency findings that do not change the approved intent. If a consistency finding would alter the approved change-request's intended scope, the process stops for a product owner decision instead of letting the Planner reinterpret the request.

After the Planner writes the task files, the main session hands the task plan to the Architect, who reviews it at Gate 2 without waiting for the product owner. Gate 2 focuses on technical task-plan readiness — dependencies, file conflict risks, architectural consistency with the architecture documents and existing decision records, atomicity, and verifiability. It does not reopen product or spec approval questions already settled at Gate 1.
- Checks dependency correctness and completeness.
- Identifies any two tasks that modify the same file without a declared dependency (merge conflict risk).
- Verifies architectural consistency with the architecture documents and existing decision records.
- Returns a correction request to the Planner if problems are found; product-scope concerns that do not block technical readiness are noted as follow-up items, not Gate 2 failures.

Gate 2 is automated and does not require product owner approval.
When the Architect passes the task plan at Gate 2, the product owner starts the development loop.

### 3 & 4. Implementation + Code Review

After Gate 2 passes, the product owner starts the development loop. From that point the loop runs autonomously, with no product owner intervention, until no task can run. A task that needs the product owner is blocked and waits for their decision; the loop goes on with the tasks that do not depend on it.

#### Work-item state model

Tasks, bugs, and change-requests live in the local tracker (`ai-team tracker path`), outside version control and outside every branch.
Their lifecycle state is the frontmatter `status` field; no folder or branch encodes it.
Every git worktree of the repository resolves the same tracker, so every role reads the same file from any branch.
Whatever a loop decides on (what to work on next, what a task waits for, where to resume) is a frontmatter field the CLI writes; the body of a work item is prose that no decision is read from.
A work item file that cannot be read costs that item, never the run: the loop skips it and reports it to the product owner with the blocked items.

1. Developers return Diagnosis Log and Work Log entries to the active loop as part of their handoff.
2. The active loop appends those entries to the task or bug file in the tracker before review starts.
3. Reviewers append Review Verdict entries to the same file.
4. The active loop and the integration procedure read verdicts from that file.

None of these steps creates a commit or needs a branch switch.

#### What the development loop does

Before claiming the first task, the loop runs the [baseline guard](quality_gates.md#development-loop-baseline-guard).

1. Resumes any `in-progress` task first, without asking the product owner: it checks out the task's existing branch, takes the base commit from the Work Log, and re-enters review, or integration when the latest verdict is PASS. A task is `in-progress` at startup after an interrupted run or after `ai-team task unblock`. Otherwise it picks the next `pending` task (priority → dependency readiness → creation date), using `ai-team list tasks --state pending`.
2. Sets a picked task to `in-progress` with `ai-team task start` and creates the task branch from `dev-agent`.
3. Assigns the task to the **Developer** for test-driven implementation and debugging — waits for completion and a Work Log handoff. Before handing off, the Developer merges `dev-agent` into the task branch when it has moved, and resolves any conflict there.
4. Appends the Developer's Work Log entry to the task file in the tracker.
5. Assigns the completed task to the **Reviewer** for two-stage code review — waits for a recorded verdict.
6. Reads the verdict (`PASS` / `FAIL` / `ESCALATE`) from the task file.
7. On **PASS**: runs the integration procedure, which tests the task branch and merges it into `dev-agent`, and sets the task to `completed`. Picks the next task.
8. On **FAIL** (cycle 1): sends the task back to the same Developer with the reviewer's feedback. On **FAIL** (cycle 2): sends it to a fresh Developer on the most capable model tier, which reads the task file instead of inheriting the failed session.
9. On **FAIL** (cycle 3) or **ESCALATE**: consults the Architect first. If the Architect rules that the task file must change, it blocks the task and the loop has the Planner amend it in the same run; the Planner unblocks it when it can continue, otherwise the task stays `blocked` for the product owner. If the Architect cannot resolve it, sets the task to `blocked` with the reason and the escalation report. Either way the loop then picks the next task that can run.

#### Developer details

**Role:** Developer.
**Procedure:** Test-driven implementation and debugging; for an inspection or demonstration task, a recorded inspection or demonstration. After a FAIL verdict, an answer to each review finding.
**Input:** An `in-progress` task file in the tracker.
**Output:** Working code with passing tests on the task branch, which contains the tip of `dev-agent` (for an inspection or demonstration task, its record in the Work Log in place of new tests), plus a Work Log entry returned to the development loop for the task file. After a FAIL verdict, the Work Log entry also answers every open finding.

**Green before, full suite at integration:** the Developer knows the full suite is green before its first change, so it can tell a failure it introduced from one that was already there. After a change it runs only the tests of the code it changed and the task's targeted Verification commands, never the full suite: the integration procedure runs the full suite once per work item, before the merge (Gate 4), and a failure there returns to the Developer as a review finding. The loop tells it whether the base is known green: the loop's baseline run, the starter's statement that `dev-agent` is green, or the previous work item this run integrated proves it. Within a batch the Developer trusts that statement and does not run the suite before starting. Without it, the Developer runs the full suite before its first change. For a bug, the diagnosis cycle establishes the base state and the fix session relies on its Diagnosis Log.

#### Reviewer details

**Role:** Reviewer.
**Procedure:** Two-stage code review.
**Input:** Completed task with code changes and Developer Work Log entry.
**Output:** Verdict appended to the task file under `### Review Verdict — [date]`.
**Two stages:**
1. Spec compliance — does the work achieve what the task and the Developer's Work Log claim?
2. Code quality — does it respect the project's rules?

Each finding states what is wrong and why, never how to fix it.

**On review failure:**
1. The task stays `in-progress`.
2. Reviewer appends the verdict and its findings under `### Review Verdict — [date]`.
3. The development loop routes the task back to the Developer, who answers every finding on the same branch: a fix, or evidence that the finding does not hold.
4. The next review checks each answer. The task passes only when Reviewer and Developer agree on every finding.
5. Up to two retries (three total review attempts): the first retry keeps the same Developer, the second uses a fresh Developer on the most capable tier. On a third failure, the development loop escalates to Architect. The Architect may park specific findings, each of which becomes a filed bug or a recorded deviation in the work item file.

#### When the development loop stops

A blocked task does not end the run. The loop blocks it, keeps its escalation report in the task file, and picks the next task whose dependencies are completed. A task that depends on a blocked task waits with it. The run ends when no task can run, and its summary lists every blocked task with its report: that list is the product owner's decision queue.

| Condition | Task state | Action required |
|---|---|---|
| Queue empty | All `completed` | The product owner signs off the increment and releases it (Gate 5) |
| Nothing left that can run | Some tasks `blocked`, and the `pending` tasks that depend on them | The product owner decides each blocked task as the escalation procedure describes, unblocks it (`in-progress`), and restarts the development loop, which resumes it |
| The loop cannot go on safely | Unchanged | The baseline guard failed, a git operation failed, or a role returned no handoff. The loop stops at once and reports the cause |

### 5. Release

Integration happens per-task inside the development loop: after each Reviewer PASS, the integration procedure runs the full test suite on the task branch, merges it into `dev-agent`, and sets the task to `completed` (Gate 4).
The task branch already contains the tip of `dev-agent`, so the merge reproduces the tree that was reviewed and tested, and `dev-agent` only ever receives trees that passed.
If the test run fails, or `dev-agent` moved since the Developer last merged it, nothing is merged and the task goes back to the Developer as a review finding through the loop's review cycle.

Once the queue is empty and all tasks are `completed`, the development loop ends with a short run summary in the chat and does not write a report.
Before Gate 5 the Architect runs spec-truth reconciliation (`architecture-consistency-review` in completion mode, ADR-002) for each approved spec the work touched, then the product owner runs `/status-report`, which produces the status report. Reporting is on demand.
The status report lists the approved specification, completed tasks, unresolved bugs by severity, open deferred requirements, and the result of running the integration tests on `dev-agent` at sign-off.
The product owner sees the increment's journeys work, reviews that status report, and approves the merge to `main` (Gate 5).
This is a sign-off — the product owner confirms the outcome matches the spec intent, not individual code diffs.
The release sign-off for `1.0.0` also checks the [MVP exit criteria](quality_gates.md#mvp-exit-criteria).

**Ends when:** The product owner merges `dev-agent` into `main` and tags the release (Gate 5). What the product owner learned feeds the next increment.

### Bug-Fix Flow

The product owner starts the bug-fix loop when `open` bugs need resolution.

From that point the loop runs autonomously — same structure as the development loop but operating on `open` bugs instead of `pending` tasks.
Unlike feature tasks, bug fixes are diagnosis-first.
The Developer must reproduce or otherwise confirm the defect, gather evidence, isolate the fault, and record a root-cause hypothesis before changing production code.

#### Bug intake

Bugs may be filed by the product owner, Reviewers, or Developers.
Before a bug report is filed as `open`, the creator must capture enough diagnostic context for the bug-fix loop to start without guessing:

1. State the observable symptom and impact.
2. Record reproduction status: confirmed, intermittent, or not yet reproduced.
3. Include reproduction steps or the exact command/test that failed.
4. Capture relevant logs, stack traces, error output, screenshots, or failing assertions.
5. Record environment details and branch context.
6. Identify the suspected area if known, or explicitly say "unknown".
7. Define the fix-verification command or manual check.

If the issue cannot be reproduced yet, the bug may still be filed, but the report must say what evidence exists and what diagnostic step should be tried first.

#### What the bug-fix loop does

1. Resumes any `in-progress` bug first, without asking the product owner, the same way the development loop resumes a task: on its existing bug branch, re-entering diagnosis, review, or integration where the bug file shows it stopped. Otherwise it picks the highest-severity open bug (critical → high → medium → low, oldest first on ties). It never picks a `blocked` bug.
2. Sets a picked bug to `in-progress` with `ai-team bug start` and creates the bug branch from `dev-agent`.
3. Assigns the bug to the **Developer** for diagnosis — passes the bug file path and waits for a Diagnosis Log handoff before implementation continues.
4. The Developer reproduces or confirms the defect, gathers logs, isolates the likely fault, and records the root cause or the reason reproduction is impossible.
5. The bug-fix loop appends the Diagnosis Log entry to the bug file in the tracker. That recorded Diagnosis Log entry is the fix contract: the implementation step must address the isolated fault and root cause it records.
6. The Developer fixes the isolated cause with the smallest change that resolves the defect, preferably by first adding or updating a failing regression test.
7. The bug-fix loop appends the Developer's Work Log entry to the bug file.
8. Assigns the completed fix to the **Reviewer** — waits for a verdict recorded in the bug file.
9. On **PASS**: runs the integration procedure to merge the bug branch into `dev-agent`, then sets the bug to `resolved` with `ai-team bug resolve`. As for a task, the Developer merges `dev-agent` into the bug branch before handing off.
10. On **FAIL** (cycle 1): sends the bug back to the same Developer, who answers every finding on the bug branch: a fix, or evidence that the finding does not hold. The next review checks each answer. On **FAIL** (cycle 2): sends it to a fresh Developer on the most capable model tier.
11. On **FAIL** (cycle 3) or **ESCALATE**: consults the Architect first. If the Architect cannot resolve it, sets the bug to `blocked` with `ai-team bug block`, the reason and the escalation report, and picks the next bug, the same as a task. Once the product owner has decided, `ai-team bug unblock` sets it back to `in-progress` and the next run resumes it; a deferred bug stays `blocked`.

#### One work loop

The development loop and the bug-fix loop are one loop over one queue. A task and a bug are both work items; a bug differs only in being diagnosed before it is fixed, and its severity ranks it as a task's priority does.
Run over both kinds, the loop resumes what is in progress, then takes the item with the highest priority or severity, a bug before a task of the same rank, then the oldest. A bug filed during the run is picked up in the same run, with no second start by the product owner.
The product owner may still limit a run to tasks (the development loop) or to bugs (the bug-fix loop). Only one loop run is active in a repository at a time.

### Running an increment in one go

The product owner may ask the main session to orchestrate the increment instead of starting each step.
The orchestration takes the approved specs and change-requests the product owner names, and the work already in the tracker, through every step that needs no product owner decision:

1. Feature Architecture, Task Breakdown and Gate 2 for each named spec or change-request.
2. The work loop over tasks and bugs together. The request to orchestrate is the product owner's request for this loop.
3. Spec-truth reconciliation, once no task is `pending`, `in-progress` or `blocked`. Follow-up tasks it creates go back to step 2.
4. The status report for Gate 5.

It changes no rule of those steps, and it approves nothing.
It stops and hands over one summary of the decisions waiting when only the product owner can release what is left: a blocked work item, an escalation from planning or reconciliation, a loop that cannot go on safely, or the Gate 5 sign-off itself.
After the decisions the product owner starts it again, and it continues from the state of the tracker.
Brainstorming, a new spec, a change-request, the system overview and the project bootstrap always start with the product owner.

## Lifecycle State Machines

In the task and bug tables, a state in backticks is a `status` value in the tracker; a state in plain text (task branch, review pending, …) is a step inside `in-progress`, not a status.

### Task Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `planned` | Planner | Task is created during spec breakdown, on behalf of a planning branch | The planning branch merges after Gate 2 (`pending`) or its spec or change-request is abandoned (`cancelled`) |
| `pending` | Planner, or whoever created the task | The planning branch merged after Gate 2; or the task was created outside a breakdown, or is a follow-up routed by spec-truth reconciliation (ADR-002); both are exempt from Gate 2 | Development loop selects it |
| `in-progress` | Development loop | Task is claimed and a task branch is created, or a `blocked` task is unblocked | Reviewer passes, task is blocked, or task is abandoned. A loop that starts with the task `in-progress` resumes it on its existing branch |
| task branch | Developer | Developer receives assignment | Developer submits for review |
| review pending | Reviewer | Developer reports completion | PASS, FAIL, or ESCALATE verdict |
| integration pending | Integration procedure | Reviewer returns PASS | Integration succeeds or fails |
| `completed` | Integration procedure | Merge and tests pass | Task is included in the Gate 5 status report |
| `blocked` | Development loop, Architect or Escalation procedure | Max retries, escalation, an Architect ruling that the task file must change, or unresolved blocker | The product owner or Planner resolves the blocker and runs `ai-team task unblock` (`in-progress`); the next loop run resumes the task |
| `cancelled` | Planner | Its spec or change-request was abandoned before work started | — |

The development loop owns task state transitions and records Developer Work Log handoffs in the task file.
The Developer owns source, test, and project artifact changes on the task branch, plus the Work Log content handed to the loop.
The Reviewer owns review verdict content and records verdicts in the task file.
The integration procedure owns the pre-merge test run and the merge.

### Bug Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `open` | Bug creator (product owner, Reviewer, or Developer) | Defect is filed | Bug-fix loop selects it |
| `in-progress` | Bug-fix loop | Bug branch is created, or a `blocked` bug is unblocked | Reviewer passes, or bug is blocked. A loop run that stopped without blocking the bug resumes it on its existing branch |
| diagnosis pending | Developer | Developer receives bug assignment | Defect is reproduced or evidence-backed non-reproduction is documented |
| bug branch | Developer | Root cause or fault hypothesis is recorded | Developer submits fix for review |
| review pending | Reviewer | Developer reports completion | PASS, FAIL, or ESCALATE verdict |
| integration pending | Integration procedure | Reviewer returns PASS | Integration succeeds or fails |
| `resolved` | Bug-fix loop | Fix is merged and tests pass | Bug is included in the Gate 5 status report |
| `blocked` | Bug-fix loop, Architect or Escalation procedure | Product owner escalation after the Architect consultation fails, an Architect ruling that the bug file must change, or the product owner defers the bug (`ai-team bug block`) | The product owner or Planner resolves the blocker and runs `ai-team bug unblock` (`in-progress`); the next loop run resumes the bug |

Bug branches start from `dev-agent` and merge back into it.
The bug-fix loop records Developer Diagnosis Log and Work Log handoffs in that file, and the Reviewer records verdicts there before the loop reads them.

### Change-Request Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `pending` | Product Owner, with the Planner writing it | The product owner starts a change-request (`ai-team change-request new`) | The product owner approves the TODO-free request (`approved`) or rejects it (`rejected`) |
| `approved` | Planner | The product owner approved it (`ai-team change-request set-status <id> approved`) | The product owner rejects it later (`rejected`). Otherwise it stays `approved`, and is done when every task its planning branch created is `completed` or `cancelled` |
| `rejected` | Product Owner | The product owner rejected it, before or after approval. Its `planned` tasks are `cancelled`; for tasks already `pending`, started or completed, the product owner decides (cancel, keep, or revert by a new task) | — |

### Spec Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `draft` | Planner | The spec is created on its planning branch (`ai-team spec new`) | It is TODO-free and passes `ai-team validate` (`review`) |
| `review` | Planner and Architect | The Planner set it to `review` | The Architect's consistency review passed and the product owner approved it at Gate 1 (`approved`) |
| `approved` | Planner | Gate 1 passed | A later spec replaces it (`superseded`). Amendments, among them filling or retiring a deferred requirement, keep it `approved` and add an Amendment Log row |
| `superseded` | Planner | A later approved spec replaces it; the Planner may move it to `specs/archive/` | — |

Abandoning a spec before Gate 1 means the product owner deletes its planning branch; its `planned` tasks are `cancelled`.

### Gate Lifecycle

The gate table, with the transition each gate controls, is in `ai-process/processes/quality_gates.md`.

A change-request is a lighter vehicle for the same approval: the product owner approves the TODO-free request at Gate 1, and the Planner then carries forward only the Architect's consistency fixes that keep the approved intent. It then goes through Feature Architecture, Task Breakdown and Gate 2 like a spec.

Each gate's timing, evaluator, pass criteria, and failure handling are defined in `ai-process/processes/quality_gates.md`.

## Git Branching Strategy

Full rules and commit format: `ai-process/guidelines/git_conventions.md`.

**Branches:**
- `main` — product-owner-only, releases: one merge and tag per increment (Gate 5).
- `dev-agent` — integration target. The integration procedure merges task and bug branches here during the loops. The Planner merges planning branches here after Gate 2 (S-000: after Gate 1, see the git conventions).
- `plan/S-NNN-short-description` or `plan/CR-NNN-short-description` — planning branch for one spec or change-request. It carries the spec, spec amendments, and the architecture-document updates from its feature architecture, and is merged into `dev-agent` only after Gate 2 passes (S-000: after Gate 1, see the git conventions); its tasks stay `planned` in the tracker until then. A spec amended after its Gate 2 (a stale spec found by spec-truth reconciliation, the "Revise the spec" escalation decision, drift found during development, or filling or retiring a deferred requirement) gets a new amendment planning branch, which merges once the Architect's consistency review passes (and, for a deferred requirement, the product owner's Gate 1 approval), or after Gate 2 when the amendment creates tasks. A reconciliation record with no spec change gets an amendment planning branch that merges as soon as it is committed; reconciliation follow-up tasks need no planning branch.
- `task/T-NNN-short-description` — implementation branch for a single task, deleted after successful integration.
- `bug/B-NNN-short-description` — implementation branch for a single bug, created by the bug-fix loop from `dev-agent`, deleted after successful integration.

**Key constraints:**
- No automated role ever commits to `main`.
- The Developer never commits to `dev-agent`; it merges `dev-agent` into its own branch and resolves conflicts there.
- The integration procedure is the only path for merging task and bug branches into `dev-agent`.
- Tasks, bugs, and change-requests live in the local tracker, outside version control; no branch holds lifecycle state and no lifecycle change creates a commit.
- Branches blocked at review stay open on their task branch until the blocker is resolved.
- Spec and change-request work never lands on `dev-agent` before its task plan passes Gate 2. There are three exceptions: a follow-up task routed by spec-truth reconciliation, which the reconciliation re-run checks instead (ADR-002); S-000, whose own planning branch merges after Gate 1, while only its bootstrap task plan goes through Gate 2; and an amendment planning branch that creates no tasks, which merges after the Architect's consistency review passes (or, when it carries only a reconciliation record, once that record is committed).
- Every orchestrating procedure applies the Workspace Hygiene check from the git conventions before it starts, before every branch switch, after every merge, and before it ends. No procedure leaves untracked files or uncommitted changes behind.

## Escalation

At any point, if a role cannot complete its work:
1. **Architect consultation** — the Architect reviews the situation and advises (one automatic attempt).
2. **Product owner escalation** — if the Architect cannot resolve it, the issue is surfaced to the product owner.

See `ai-process/processes/escalation_procedure.md` for details.

## Quality Gates

Five gates control the workflow; their table and full criteria are in `ai-process/processes/quality_gates.md`. Gates 1 and 5 are the product owner's touchpoints, design approval and release sign-off; Gates 2 to 4 are automated role and procedure checks.
