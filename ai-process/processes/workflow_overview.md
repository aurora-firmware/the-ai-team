# AI Team Workflow Overview

The workflow runs in increments: each one takes a few small specs, spec amendments and change-requests to a running product the product owner sees at Gate 5, and its feedback feeds the next increment.
The project's phase — MVP before the `1.0.0` release, Evolution after it — changes some rules along the way; [`product_phases.md`](product_phases.md) owns them.

This document says who does what, with which input and output, and what must always hold. It does not say how: the step-by-step procedure of each stage is in the skill the stage names, and a rule another document owns is linked, not repeated.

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
│  WORK LOOP (product owner starts; autonomous)        │
│                                                      │
│  ┌───────────────────────────────────────────────┐   │
│  │  ONE WORK ITEM AT A TIME (task or bug)        │   │
│  │                                               │   │
│  │  ┌─────────────┐                              │   │
│  │  │  DEVELOPER  │  ← test-driven development   │   │
│  │  │ (one item)  │                              │   │
│  │  └──────┬──────┘                              │   │
│  │         ↓  (max 2 retries)                    │   │
│  │  ┌─────────────┐  FAIL ──────────────┐        │   │
│  │  │  REVIEWER   │  ← two-stage review │        │   │
│  │  └──────┬──────┘                     │        │   │
│  │         │ PASS                       │        │   │
│  │         ↓                            ↑        │   │
│  │  Integration → test + merge + done   │        │   │
│  │  Repeat for next item ───────────────┘        │   │
│  └───────────────────────────────────────────────┘   │
│                                                      │
│  Ends when no item can run; blocked items wait       │
└─────────┬────────────────────────────────────────────┘
          ↓
   ★ GATE 5: Release Sign-off (product owner) ★
          ↓
   Release tagged (0.x.y in the MVP phase)
          ↓
   Feedback → next increment (new specs, filled
   deferred requirements, change-requests, bugs)
```

## Stages

| Stage | Role | Input | Output | Procedure |
|---|---|---|---|---|
| System overview | Planner | What the project is for and how it divides into components; for an existing project, also its specs, ADRs, documentation and code | S-000, approved at Gate 1 | `new-system-overview` |
| Project bootstrap | Planner, Architect | The approved S-000 | The bootstrap spec, the technology decisions the product owner settled, and its tasks | `new-system-overview` (After Gate 1), then as any spec |
| Brainstorm and spec | Planner | A feature request or problem from the product owner | A spec in `review`, written after the product owner chose the direction | `brainstorm`, `new-spec` |
| Change-request | Planner | A change to approved, built scope that the product owner asks for | A TODO-free change-request | `change-request` |
| The Architect's pass | Architect | The TODO-free spec or change-request | Consistency findings, the architecture documents and ADRs for the work | `architecture-consistency-review`, `feature-architecture` |
| Gate 1 | Product owner | The spec or change-request after the pass | Approval | — |
| Task breakdown | Planner | The approved spec or change-request | `planned` tasks | `spec-breakdown` |
| Gate 2 | Architect | The planned tasks | `pending` tasks | `spec-breakdown-review` |
| Work loop | Main session, Developer, Reviewer, Architect | `pending` tasks and `open` bugs | `completed` tasks and `resolved` bugs, merged into `dev-agent` (Gates 3 and 4 per item) | `work-loop`, `review-cycle`, `integrate` |
| Reconciliation | Architect | The specs the completed work touched | A verdict per spec; amendments or follow-up tasks | `architecture-consistency-review` (completion mode) |
| Release | Product owner | The status report | The merge to `main` and the release tag (Gate 5) | `status-report` |

Each gate's timing, evaluator, pass criteria and failure handling are in [`quality_gates.md`](quality_gates.md).

### System overview (S-000)

S-000 describes the system as a whole: what it is for, its use cases, its components, and in the MVP phase the MVP scope ([system overview spec](../guidelines/system_overview_spec.md)).
It is a reference only and never has a task plan. Feature specs and the bootstrap spec are checked against it.
The Planner proposes it before the first feature of a new project. It is optional for a project that already has specs, and it is the entry point for adopting an existing project: it records what the project is for and how it divides, not how it is built today.
For an existing project, the product owner decides which side changes wherever S-000 and an existing spec or ADR disagree.

### Project bootstrap

The bootstrap is needed before any feature work, and its technology choices can only be made by the product owner or once the project is defined. It is agreed in two parts.

**A fixed contract, the same for every project.** The bootstrap spec is created from the framework's template once S-000 is approved. Its requirements say what must be true afterwards and name no technology: a fresh checkout builds with one documented command; the test command runs and passes and is recorded as the baseline; the project guidance names the build, test, lint and run commands and where the architecture document, the technology document and the coding guidelines are; those documents exist; the environment is reproducible; the README describes the project.
Because every bootstrapped project meets this contract, agents and skills can speak of "the coding guidelines the project guidance names" without guessing a path.

**One decision round, questions first.** In its pass on the bootstrap spec the Architect proposes, for each Decisions needed question of S-000 not marked `Later`, one answer with one alternative and the reason. The product owner gets them as one batch and, for each, picks an option, states a constraint, or leaves it to the Architect. The answers are settled together with the approval of the bootstrap spec, as one Gate 1 stop, and the Architect records them in the technology and architecture documents and as ADRs.
No technology is chosen inside a task.

After that the bootstrap is an ordinary spec. In a project with existing code, tasks are planned only for the requirements that are not yet true.

### Brainstorm and spec

- The Planner asks before it writes. It never drafts a spec from its own assumptions to have it corrected afterwards.
- It stops for the product owner only to gather information or a decision, never to confirm again what was just decided.
- Where the need has real design choices, the product owner picks among at least two alternatives, together with the slice the coming increment builds.
- What was asked, answered and decided is kept in a brainstorm record in the local tracker. The spec is written from it, and a brainstorm restarted after a rejected direction starts from the record.
- A spec describes what the product does: behaviour, requirements and interfaces. It makes no technology choice and records no implementation design. Its authoring contract is [`guides/spec_authoring_guide.md`](../../guides/spec_authoring_guide.md).
- A spec states in full only the requirements the coming increment builds; the rest are [deferred requirements](product_phases.md#deferred-requirements). Filling one later is an amendment that goes through the same stages.

### Change-request

A change-request is the lighter intake for a change to an existing, already built part of the project that does not warrant a new spec.
Only the product owner starts one. Another role that finds approved scope must change escalates instead.
It goes through the Architect's pass like a spec, and the product owner's approval of the request as it then reads is its Gate 1 ([one approval rule](quality_gates.md#one-approval-rule)).
The Planner then writes the spec amendments it states, and nothing it does not state; Gate 2 checks them against it.

### The Architect's pass

The spec says what the product does. The architecture says how it is built: technology, protocol stacks and implementation design. The coding guidelines say how code is written with that stack.
The Architect makes one pass on each TODO-free spec, amendment or change-request before Gate 1: the [Architecture Consistency Review](quality_gates.md#architecture-consistency-review), then the feature architecture.
What it finds wrong with the spec goes back to the Planner before the product owner approves, so the product owner approves the spec once, in its final form.
The feature architecture also confirms how each criterion is checked, and records what the product must expose for the check ([choosing the check](../guidelines/verification_methods.md#choosing-the-check)).
Each durable decision is an ADR; the rest is recorded in the architecture documents.
In the MVP phase the Architect also [designs for change](product_phases.md#the-architect-designs-for-change).

### Task breakdown and Gate 2

- The Planner never starts the Architect and never names the next step: its work ends with the planned tasks, and the main session, which owns the order of the steps, starts Gate 2 and activates the plan when it passes.
- Every requirement that is not deferred has a task. Deferred requirements have none, and neither has a criterion verified by the project's own tests ([verification methods](../guidelines/verification_methods.md#the-projects-own-tests)).
- The plan is ordered as vertical slices, so that when its tasks are completed the product runs and the spec's journeys can be demonstrated ([increments](product_phases.md#increments)).
- Each criterion of a task has a verification method ([verification methods](../guidelines/verification_methods.md)), and a task regenerates the generated files its own change affects.
- Documentation and test updates the spec needs are planned as tasks or acceptance criteria.
- Gate 2 is the Architect's and needs no product owner approval. Until it passes, the tasks are `planned` and no loop picks them up.

#### Task size

Whoever creates a task decides how large it is, and the model tier its Developer runs on, together. In a breakdown that is the Planner, by its own judgement.
A task has one outcome, and nothing else limits its size: no count of files, criteria, lines, sessions or review passes.
A plan may be one task for the whole spec or change-request, one task per vertical slice, or smaller tasks.
These are reasons to split, and the Planner weighs them: the parts can be integrated one without the other, the product owner asked for a checkpoint between them, or a part is mechanical work that suits a cheaper tier.
The tier is `cheap` for mechanical, fully specified work, `standard` by default, and `top` for a task that is large or needs design judgement within what the architecture decided. The loop dispatches the Developer on the task's tier.

A task says only what its Developer cannot read elsewhere.
It may cite the spec's requirements and acceptance criteria instead of restating them. Its Verification still records each criterion's method, naming the cited criterion by its identifier.
It lists files and interfaces only where the plan needs them: a file two tasks both change, a file a rule of the plan requires (a generated file to regenerate), a file that is not obvious from the spec and the architecture documents, and a name that crosses a task boundary.
The Developer of a large task decides its own breakdown, records it in its first Work Log entry, and commits slice by slice.

### Work loop

The product owner starts the loop. From then on it runs without the product owner until no work item can run.

- Tasks and bugs are one queue. The loop resumes what is in progress, then takes the item with the highest priority or severity, a bug before a task of the same rank, then the oldest. A task waits until every task it depends on is completed. A bug filed during the run is picked up in the same run. The product owner may limit a run to tasks or to bugs. Only one loop run is active in a repository at a time.
- Before claiming the first item, the loop checks that the test suite passes ([baseline guard](quality_gates.md#development-loop-baseline-guard)).
- The tasks of one plan share one branch from `dev-agent` and are built on it one after another; a bug, and a task that belongs to no plan, has a branch of its own ([plan branches](../guidelines/git_conventions.md#plan-branches)). A branch is synced with `dev-agent` only when integration finds that `dev-agent` moved.
- A bug is diagnosed before it is fixed: the recorded diagnosis is the contract the fix must meet. A bug report states the symptom, the reproduction status, the evidence and how the fix will be verified. A test that fails only sometimes or only under load may show that its criterion cannot be tested as written ([a criterion that can be verified](../guidelines/verification_methods.md#a-criterion-that-can-be-verified)); then the fix is a change-request that rewords the criterion or moves it to the project's own tests, not more test code.
- The Developer knows the suite is green before its first change, and runs only the tests of what it changed; the full suite runs once, at integration.
- A Developer session that ends before its task is done hands over a Work Log entry that says what remains. The loop continues the task with no review in between, and the review covers the finished task. A session that hands over what remains without having committed anything is escalated instead of continued.
- The Reviewer reviews in two stages: does the work achieve what the task and the Work Log claim, and does it respect the project's rules. A finding says what is wrong and why, never how to fix it. The Developer answers every finding with a fix or with evidence that it does not hold, and the item passes only when both agree on every finding (Gate 3).
- A review may fail twice: the first retry keeps the Developer, the second uses a fresh one on the top model tier. A third failure, or an escalation, goes to the Architect and then, if needed, to the product owner ([escalation procedure](escalation_procedure.md)). The Architect may park a finding the two cannot settle: it becomes a filed bug or a recorded deviation, and the item goes on.
- Integration runs the full suite on the branch and merges it only when it passes (Gate 4): once per plan, when its last task is completed, and once per bug or task with a branch of its own. `dev-agent` therefore only ever receives trees that passed.

#### When the loop stops

A blocked item does not end the run. The loop keeps its escalation report in the item's file and goes on with the items that do not depend on it. The run ends when no item can run, and its summary lists every blocked item with its report: that list is the product owner's review queue.

| Condition | State | What happens next |
|---|---|---|
| Queue empty | Every item `completed` or `resolved` | Reconciliation, then the product owner's Gate 5 |
| Nothing left that can run | Some items `blocked`, and the `pending` tasks that depend on them | The product owner decides each blocked item, unblocks it, and starts the loop again, which resumes it |
| The loop cannot go on safely | Unchanged | The baseline guard failed, a git operation failed, or a role returned no handoff. The loop stops at once and reports the cause |

### Release

Once the queue is empty, the Architect runs spec-truth reconciliation for each approved spec the work touched (ADR-002), and the product owner asks for the status report. Reporting is on demand; the loop writes none.
The product owner sees the increment's journeys work, reviews the report, and approves the merge to `main` (Gate 5). This is a sign-off on the outcome, not on code diffs.
The release sign-off for `1.0.0` also checks the [MVP exit criteria](quality_gates.md#mvp-exit-criteria).
What the product owner learned feeds the next increment.

### Running an increment in one go

The product owner may ask the main session to orchestrate the increment instead of starting each stage (`orchestrate`).
It takes the approved specs and change-requests the product owner names, and the work already in the tracker, through every stage that needs no product owner decision: task breakdown and Gate 2, the work loop, reconciliation, and the status report.
It changes no rule of those stages, and it approves nothing.
It stops and hands over one summary of the decisions waiting when only the product owner can release what is left: a blocked work item, an escalation, a loop that cannot go on safely, or the Gate 5 sign-off itself.
Brainstorming, a new spec, a change-request, the system overview and the project bootstrap always start with the product owner.

## Work-Item State Model

Tasks, bugs and change-requests live in the local tracker (`ai-team tracker path`), outside version control and outside every branch.
Their lifecycle state is the frontmatter `status` field; no folder or branch encodes it.
Every git worktree of the repository resolves the same tracker, so every role reads the same file from any branch.
Whatever a loop decides on (what to work on next, what a task waits for, where to resume) is a frontmatter field the CLI writes; the body of a work item is prose that no decision is read from.
A work item file that cannot be read costs that item, never the run: the loop skips it and reports it to the product owner with the blocked items.
The Developer returns its Diagnosis Log and Work Log entries to the loop, which records them in the item's file; the Reviewer records its verdict there. None of this creates a commit or needs a branch switch.

## Lifecycle State Machines

In the task and bug tables, a state in backticks is a `status` value in the tracker; a state in plain text (task branch, review pending, …) is a step inside `in-progress`, not a status.

### Task Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `planned` | Planner | Task is created during spec breakdown | Its plan passes Gate 2 (`pending`) or its spec or change-request is abandoned (`cancelled`) |
| `pending` | Main session, which activates the plan after Gate 2, or whoever created the task | Its plan passed Gate 2; or the task was created outside a breakdown, or is a follow-up routed by spec-truth reconciliation (ADR-002); both are exempt from Gate 2 | The work loop selects it |
| `in-progress` | Work loop | Task is claimed, on its plan's branch or on a task branch of its own, or a `blocked` task is unblocked | Reviewer passes, task is blocked, or task is abandoned. A loop that starts with the task `in-progress` resumes it on its existing branch |
| task branch | Developer | Developer receives assignment | Developer submits for review |
| review pending | Reviewer | Developer reports completion | PASS, FAIL, or ESCALATE verdict |
| integration pending | Integration procedure | Reviewer returns PASS on a task with a branch of its own. A task on a plan branch skips this step: its plan's branch is integrated after its last task | Integration succeeds or fails |
| `completed` | Work loop for a task on a plan branch; otherwise the integration procedure | On a plan branch: the review passes and the task's Verification passes on the branch. Otherwise: merge and tests pass | Task is included in the Gate 5 status report |
| `blocked` | Work loop, Architect or Escalation procedure | Max retries, escalation, an Architect ruling that the task file must change, or unresolved blocker | The product owner or Planner resolves the blocker and runs `ai-team task unblock` (`in-progress`); the next loop run resumes the task |
| `cancelled` | Planner | Its spec or change-request was abandoned before work started | — |

The work loop owns task state transitions and records Developer Work Log handoffs in the task file.
The Developer owns source, test, and project artifact changes on the task branch, plus the Work Log content handed to the loop.
The Reviewer owns review verdict content and records verdicts in the task file.
The integration procedure owns the pre-merge test run and the merge.

### Bug Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `open` | Bug creator (product owner, Reviewer, or Developer) | Defect is filed | The work loop selects it |
| `in-progress` | Work loop | Bug branch is created, or a `blocked` bug is unblocked | Reviewer passes, or bug is blocked. A loop run that stopped without blocking the bug resumes it on its existing branch |
| diagnosis pending | Developer | Developer receives bug assignment | Defect is reproduced or evidence-backed non-reproduction is documented |
| bug branch | Developer | Root cause or fault hypothesis is recorded | Developer submits fix for review |
| review pending | Reviewer | Developer reports completion | PASS, FAIL, or ESCALATE verdict |
| integration pending | Integration procedure | Reviewer returns PASS | Integration succeeds or fails |
| `resolved` | Work loop | Fix is merged and tests pass | Bug is included in the Gate 5 status report |
| `blocked` | Work loop, Architect or Escalation procedure | Product owner escalation after the Architect consultation fails, an Architect ruling that the bug file must change, or the product owner defers the bug (`ai-team bug block`) | The product owner or Planner resolves the blocker and runs `ai-team bug unblock` (`in-progress`); the next loop run resumes the bug |

Bug branches start from `dev-agent` and merge back into it; a bug in work still on an open plan branch is fixed on that branch.
The work loop records Developer Diagnosis Log and Work Log handoffs in that file, and the Reviewer records verdicts there before the loop reads them.

### Change-Request Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `pending` | Product Owner, with the Planner writing it | The product owner starts a change-request (`ai-team change-request new`) | The product owner approves the TODO-free request (`approved`) or rejects it (`rejected`) |
| `approved` | Planner | The product owner approved it (`ai-team change-request set-status <id> approved`) | The product owner rejects it later (`rejected`). Otherwise it stays `approved`, and is done when every task planned from it is `completed` or `cancelled` |
| `rejected` | Product Owner | The product owner rejected it, before or after approval. Its `planned` tasks are `cancelled`; for tasks already `pending`, started or completed, the product owner decides (cancel, keep, or revert by a new task) | — |

### Spec Lifecycle

| State | Owner | Entry condition | Exit condition |
|---|---|---|---|
| `draft` | Planner | The spec is created (`ai-team spec new`) and committed on `dev-agent` | It is TODO-free and passes `ai-team validate` (`review`), or the product owner gives it up (`withdrawn`) |
| `review` | Planner and Architect | The Planner set it to `review` | The Architect's pass has no finding left and the product owner approved it at Gate 1 (`approved`), or the product owner gives it up (`withdrawn`) |
| `approved` | Planner | Gate 1 passed | A later spec replaces it (`superseded`). Amendments, among them filling or retiring a deferred requirement, keep it `approved` and add an Amendment Log row; an amendment that still waits for approval is marked `amendment: pending` and binds nothing until then |
| `superseded` | Planner | A later approved spec replaces it; the Planner may move it to `specs/archive/` | — |
| `withdrawn` | Planner | The product owner gave up a `draft` or `review` spec; the Planner may move it to `specs/archive/` | — |

Only an `approved` spec with no pending amendment binds: tasks are planned from it and work is reviewed against it. The spec's status is the gate, and no branch holds planning work back ([What Binds](../guidelines/git_conventions.md#what-binds)).

## Invariants

Who may write where, and what may happen when. The full rules are in [`git_conventions.md`](../guidelines/git_conventions.md).

- No automated role ever commits to `main`, merges into it, or tags a release.
- The Developer commits only on a plan, task or bug branch, never on `dev-agent`.
- The integration procedure is the only path for a plan, task or bug branch into `dev-agent`.
- Planning (specs, amendments, ADRs, architecture documents) is committed on `dev-agent` and holds no source code. What binds is decided by status, never by a branch ([What Binds](../guidelines/git_conventions.md#what-binds)): only an `approved` spec with no pending amendment is scope.
- Only the product owner approves scope: a spec, an amendment that changes scope, or a change-request ([one approval rule](quality_gates.md#one-approval-rule)).
- No loop picks up a task before its plan passes Gate 2. The one exception is a follow-up task routed by spec-truth reconciliation, which the reconciliation re-run checks instead (ADR-002).
- Tasks, bugs and change-requests live in the local tracker; no lifecycle change creates a commit.
- A role that cannot complete its work escalates: first to the Architect, once, then to the product owner ([escalation procedure](escalation_procedure.md)). It never works around an approved spec.
- Every procedure that switches branches or merges leaves the working tree as it found it ([workspace hygiene](../guidelines/git_conventions.md#workspace-hygiene)).
