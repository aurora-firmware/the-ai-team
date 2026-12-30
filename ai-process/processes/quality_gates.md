# Quality Gates

Gates are checkpoints where work must meet defined criteria before proceeding. They prevent defects from propagating downstream where they become more expensive to fix.

| Gate | Controls transition | Evaluator | Output |
|---|---|---|---|
| Gate 1: Specification Approval | Feature request → TODO-free approved spec | Product Owner | Approved specification |
| Gate 2: Task Plan Preflight | Task plan draft (from approved spec **or** approved change-request) → implementation-ready task queue; tasks created outside a breakdown, and follow-up tasks from spec-truth reconciliation (ADR-002), are exempt | Architect | Approved task queue or correction request |
| Gate 3: Code Review | Developer-complete task → integration-ready branch | Reviewer | PASS, FAIL, or ESCALATE |
| Gate 4: Integration Tests | Reviewed branch → completed task or bug | Integration procedure | Merged and completed, or a finding back to the Developer |
| Gate 5: Release Sign-off | Completed increment → release | Product Owner | Approval to merge `dev-agent` to `main` and tag the release |

Four more checkpoints stop work in the same way and have no number:

| Checkpoint | When it runs | Evaluator | On failure |
|---|---|---|---|
| [Architecture Consistency Review](#architecture-consistency-review) | A spec, ADR or change-request is created or changed, before its approval takes effect | Architect | Corrections routed to the Planner or the Architect, or escalation |
| Spec-truth reconciliation ([completion mode](#architecture-consistency-review) of the same review) | The task queue drains, before Gate 5 | Architect | A spec amendment or follow-up tasks; Gate 5 waits for them |
| [Baseline guard](#development-loop-baseline-guard) | Before the work loop claims its first item | Work loop | The loop does not start |
| [MVP exit criteria](#mvp-exit-criteria) | The sign-off of the release tagged `1.0.0` | Product Owner | The release is not tagged `1.0.0` |

## Gate 1: Specification Approval

### One approval rule

The product owner approves every change to approved scope, and that approval is Gate 1 whatever carries the change. The vehicles differ in how much is written, never in who approves:

| Vehicle | What the product owner approves at Gate 1 | Consistency review |
|---|---|---|
| New feature spec, or S-000 | The TODO-free spec | Before the approval |
| Amendment that fills or retires a deferred requirement | The amended requirements | Before the approval |
| Cross-spec amendment | The list of pending amendments, with the spec that needs them | With that spec |
| Change-request | The TODO-free change-request: the requirements it adds, changes or retires, and its impact | Before the approval |
| "Revise the spec" after an escalation | The revision the product owner decided | Before the amendment is relied on |

Nothing else changes approved scope. A spec-truth reconciliation amendment records what was built against the approved intent and changes none of it; a task or a bug works inside approved scope.
The approved text is always versioned: a spec is in the repository, and the statement of change of an approved change-request is copied into the Amendment Log of each spec it amends.

**When:** After the Planner produces a spec — a feature spec from interactive brainstorming (`new-spec`), S-000 from `new-system-overview`, an amendment that fills or retires a [deferred requirement](product_phases.md#deferred-requirements), or a change-request — resolves every product-owner-answerable `[TODO]` marker (S-000 keeps none at all), and the [Architect's pass](#architecture-consistency-review) on it is done: the Architecture Consistency Review passes and, for everything but S-000, Feature Architecture has recorded how it is built. The product owner approves work that is already consistent and has a recorded how.
**Evaluator:** Product Owner.
**Pass criteria:**
- The problem is clearly defined.
- The proposed solution addresses the stated problem.
- Behaviour and interfaces are described with enough detail to design the architecture and derive tasks, for every requirement that is not deferred.
- Each deferred requirement states its intent in one line and has no acceptance criteria, and no specified requirement depends on the behaviour of a deferred one ([deferred requirements](product_phases.md#deferred-requirements)).
- In the MVP phase, the spec covers MVP use cases of S-000 only ([product phases](product_phases.md#s-000-decides-the-mvp-scope)).
- The spec makes no technology choice and records no implementation design; those are decided in Feature Architecture, in the Architect's pass before Gate 1 (see `ai-process/processes/workflow_overview.md`).
- Exclusions are explicitly stated.
- No unresolved open questions that affect behavior, contracts, acceptance, or feasibility. Deferred internal investigations follow the `new-spec` Open Questions rule.
- No remaining product-owner-answerable `[TODO]` markers.
- Every pending amendment to another approved spec that this spec needs is listed for approval (see [Cross-spec amendments](#cross-spec-amendments)); a spec with an unlisted one fails.

**Feature-spec pass criteria:** a feature spec also passes the `new-spec` skill's pre-submission checklist, which implements `guides/spec_authoring_guide.md`.

**S-000 pass criteria:** S-000 (the system overview) follows the content contract in `ai-process/guidelines/system_overview_spec.md`, and these replace the criterion that behaviour and interfaces are detailed enough to design the architecture and derive tasks:
- The content is in plain language.
- There is no technology or interfaces.
- Every use case is tied to a pain point.
- Every component has a boundary and a responsibility.
- Components are placed in the solution and development-infrastructure groups.
- Every development-infrastructure component has a Decisions needed field.
- In the MVP phase, every use case is marked `MVP` or `Later`, at least one is `MVP`, and every component has an In MVP field that agrees with the `MVP` use cases ([MVP scope](../guidelines/system_overview_spec.md)). An S-000 written in the Evolution phase carries no MVP marks; one marked in the MVP phase keeps them as the record of what the MVP contained.
- There is no unresolved `[TODO]`.

**On failure:** Return to Planner with feedback for revision.

### Cross-spec amendments

An amendment to an approved spec that a new spec or change-request needs (for example when the consistency review of a new spec finds that another approved spec must change) is a **cross-spec amendment**. An **in-flight amendment** is one made to the spec under review, or one a change-request under review proposes. Anything else that changes an approved spec escalates to the product owner per the [escalation procedure](escalation_procedure.md).

- **Approval:** the new spec's Gate 1 approves its cross-spec amendments. The Planner lists each one at Gate 1 (the amended spec, the changed requirements and the new `version`), and the product owner approves the list with the spec.
- **Version and Amendment Log:** the Planner bumps each amended spec's `version` and adds its Amendment Log entry when it makes the amendment, marked `Pending:` ([Amending an Approved Spec](../guidelines/git_conventions.md#amending-an-approved-spec)).
- **Binding:** a pending amendment binds nothing. It binds once the Gate 1 that lists it passes and the Planner removes the marker; if that spec is withdrawn, the Planner reverts the amendment.

## Gate 2: Task Plan Preflight

**When:** After the Planner writes the task plan from either an approved specification or an approved change-request, before the development loop starts. Follow-up tasks routed by spec-truth reconciliation are exempt: they are created `pending`, and the reconciliation re-run checks them (ADR-002). Tasks created outside a task breakdown are exempt too: the product owner or any role may create one at any time with `ai-team task new` (a chore, a test issue found while developing, an idea to do later). It is created `pending`, Gate 3 reviews it like any task, and the product owner may later split it or turn it into a change-request.
**Evaluator:** Architect.
**Scope:** Gate 2 focuses on **technical task-plan readiness**. The Architect evaluates dependencies, file conflicts, architectural consistency with the architecture documents and existing decisions, atomicity, and verifiability. Gate 2 does not reopen product or spec approval questions that were already settled at Gate 1 or by product owner approval of a TODO-free change-request. If the Architect finds a product-scope concern that does not block technical readiness, it is noted as follow-up feedback rather than a Gate 2 failure. Only a contradiction against the approved spec, the approved change-request intent, or existing ADRs, or a task that relies on a technology or design no architecture document or ADR decides, causes a Gate 2 failure or escalation. The same consistency principle applies whenever a spec, ADR, or change-request itself changes — see [Architecture Consistency Review](#architecture-consistency-review) below.
**Pass criteria:**
- Task plan covers every requirement in the approved specification that is not deferred (spec-coverage verification); a deferred requirement has no task, and neither has a criterion verified by [the project's own tests](../guidelines/verification_methods.md#the-projects-own-tests): neither is uncovered. S-000 has no task plan.
- When the plan's tasks are completed, the product runs: every user journey the plan's specified requirements serve can be demonstrated on `dev-agent`, by its tests or a demonstration task. The plan builds working paths through the components (vertical slices), not one component layer after another ([increments](product_phases.md#increments)).
- No task relies on what sits behind a seam the architecture documents record, other than the tasks that build that side of the seam, and no task relies on a deferred decision ([the Architect designs for change](product_phases.md#the-architect-designs-for-change)).
- Task dependencies are correct and complete.
- File conflict risks are identified and resolved through dependencies or task changes.
- Interfaces are consistent across tasks: every type, function, or file a task consumes is produced by a task it depends on (or already exists), under the same name and signature.
- Task plan is architecturally consistent with the architecture documents and existing decisions, and Feature Architecture recorded every technology or design decision the plan relies on.
- Tasks are atomic (one outcome each), independently verifiable, and ready for implementation. Task size is not a pass criterion: the Planner decides it ([task size](workflow_overview.md#task-size)), and the Architect notes a remark on size or tier as non-blocking feedback. Each task's Verification records, for every criterion, the method its source criterion names (test, inspection, or demonstration, as defined in `ai-process/guidelines/verification_methods.md`), and the full test suite, when the project documents one, runs as a regression check. No task plans a test the Verification methods (`ai-process/guidelines/verification_methods.md`) rule out.
- An approved criterion that cannot be planned as a loop test, an inspection or a demonstration ([a criterion that can be verified](../guidelines/verification_methods.md#a-criterion-that-can-be-verified)) is not planned around: the plan can be made ready only by changing the approved spec, so Gate 2 escalates it to the product owner, who decides on a spec amendment or a change-request.
- No task contains placeholder text (`TBD`, `TODO`, "implement later", "add appropriate error handling", "similar to Task N", or a reference to something no task defines).

**A plan of one task.** The criteria that compare the tasks of the plan with each other (dependencies, file conflicts, interfaces) have nothing to check. A dependency on a task of another plan, and a name the task consumes from one, are checked as for any task. Coverage holds when the task cites every requirement that is not deferred and not verified by the project's own tests; the other criteria apply as written.

**On failure:** Architect returns a correction request to the Planner. The Planner revises the task plan and resubmits it to Gate 2. For an architecture gap, the Planner first runs Feature Architecture again, then revises the task to follow its decision. The one exception: the Architect may fix an obvious missing dependency, file ordering, or naming mismatch directly in the planned task files, as the `spec-breakdown-review` skill allows.

## Architecture Consistency Review

**When:** Whenever a specification, an ADR, or a change-request is created, accepted, amended, or superseded: at ADR authoring time (`new-adr`), and once a draft spec, an amended spec or a change-request is TODO-free, before the product owner approves it. This is a standing duty, not a numbered gate.
**One Architect pass before Gate 1.** For a feature spec, an amendment or a change-request, the Architect runs the consistency review and Feature Architecture in the same pass, one after the other. Spec findings from either are fixed by the Planner before the approval, so nothing is reviewed again after it. The written wording of a change-request's spec amendments is checked at Gate 2, with the task plan, not by a further review.
**On completion (spec-truth reconciliation).** After the task queue drains and before Gate 5 sign-off, the Architect checks that each approved spec the work touched is still true. It reads what can have moved the work away from the spec after the plan was approved: the recorded deviations, Architect guidance, and task and spec amendments in the completed work items, and the ADRs created or changed during the increment. A spec with none of these is confirmed on that basis. Each drift is routed to the Planner: an amendment when the spec is stale, or follow-up tasks when the spec is right and the work falls short. Before the `1.0.0` release the check is complete instead: every approved spec is read against the work that implemented it ([MVP exit criteria](#mvp-exit-criteria)).
**Evaluator:** Architect.
**Executable procedure:** the `architecture-consistency-review` skill owns the check, finding routing, and escalation behaviour; `feature-architecture` owns the second half of the pass. The Architect runs the review directly when authoring an ADR; otherwise the Planner hands the artifact to the Architect (Next Owner: Architect), who returns findings — the same Planner↔Architect handoff pattern as Gate 2.
**ADR status:** The Architect creates the ADRs it decides itself (in Feature Architecture, a consistency review, or an escalation) as `accepted`. An ADR is created `proposed` only when its decision needs the product owner; the product owner's decision sets it to `accepted`, and the Architect commits the change. When a new ADR supersedes an old one, the old ADR is set to `superseded` in the same commit.
**Why:** Approved specs and accepted ADRs are both binding sources of truth (see Gate 2). A new or changed decision can silently contradict something an existing spec or ADR already records, leaving two authoritative artifacts that disagree until someone notices by hand.
**Check:** The Architect reads the changed artifact against every other approved spec and accepted ADR and confirms they remain mutually consistent. For a new or amended spec, it also checks that each criterion is repeatable as worded and that its verification method fits the claim ([verification methods](../guidelines/verification_methods.md)); a criterion that fails goes back to the Planner as a finding. The check starts only once product-owner-answerable `[TODO]` markers are resolved. Gate 2's `spec-breakdown-review` makes the equivalent consistency check on a *task plan* independently; this review covers the *artifact change itself*, regardless of whether any task plan is in flight.
**On drift:** The Architect names every affected artifact and routes the correction — the Planner amends affected specs (recording the change, and the driving ADR ID, in the Amendment Log), and the Architect amends or supersedes affected ADRs. Amendments follow [Amending an Approved Spec](../guidelines/git_conventions.md#amending-an-approved-spec). In completion mode, when the spec is right and the completed work falls short, the Planner creates follow-up tasks instead of amending the spec. A finding on a change-request arrives before its approval, so the Planner revises the request and the product owner approves the revised text. A correction to another approved spec follows the [cross-spec amendment rule](#cross-spec-amendments). When reconciling the drift requires changing an approved specification beyond an in-flight amendment, the Architect escalates to the product owner per the [escalation procedure](escalation_procedure.md).

## Gate 3: Code Review

**When:** After a Developer completes a task or bug fix, and again after each Developer response to a FAIL verdict.
**Evaluator:** Reviewer role (two stages).
**Output:** Review Verdict entry recorded in the task or bug file in the local tracker.

The Reviewer checks the work against what the Developer claims it achieves (the acceptance criteria or fix contract, and the Work Log) and against the project's rules. Each finding states what is not as claimed or required, and why, citing the claim or rule. A finding never proposes a fix: how to resolve it is the Developer's decision, and the Developer may show that the finding does not hold. The criteria below are what the Reviewer checks; any one not met is a finding.

### Stage 1: Spec Compliance
**Pass criteria:**
- All acceptance criteria from the task are met. For criteria the task cites from the spec, the Reviewer checks the work against the spec's text.
- No functionality is missing.
- No unspecified behavior was added.

### Stage 2: Code Quality
**Pass criteria:**
- Code outside a seam the architecture documents record depends only on the seam's interface.
- Code follows the coding standards: `ai-process/guidelines/coding_standards.md` (general) and the project's coding guidelines, as `ai-process/guidelines/coding_standards.md` locates them (project-specific tech-stack rules, if present).
- Relevant tests exist for the changed product behavior, and every test is one the Verification methods (`ai-process/guidelines/verification_methods.md`) allow.
- The Developer's Work Log records local test evidence or explains why a local test run was not possible.
- For criteria verified by inspection or demonstration, the Work Log records the inspection (criteria and references checked, each conflict found and fixed, and the result) or the demonstration (steps run and the observed outcome), and the Reviewer checks the planning choice.
- No security vulnerabilities introduced.
- No performance regressions.
- Code is readable and maintainable.

### Bug Fix Criteria
For bug fixes, the Reviewer also verifies:
- The complete diagnosis→fix evidence chain is present: the recorded Diagnosis Log entry (the fix contract) records reproduction status, captured evidence, isolated fault, root cause or fault hypothesis, and planned verification; the fix addresses that isolated cause; and the Fix Verification steps from the bug report confirm the defect is resolved.
- The Diagnosis Log records reproduction status, captured evidence, isolated fault, root cause or fault hypothesis, and planned verification.
- The fix targets the isolated cause rather than masking the symptom downstream.
- A regression test exists when the defect can be tested automatically, or the Work Log explains why only manual verification is possible.
- The Fix Verification steps from the bug report were run or a clear reason is recorded.

**Review loop:** Gate 3 is an agreement between Reviewer and Developer, not a one-way verdict. The verdict is FAIL while any finding is open. The Developer answers every finding on the task or bug branch: it changes the code, docs, or claim when the Reviewer is right, or it shows with evidence that the finding does not hold (a misinterpretation, out of the work item's scope, or required by the task, spec, or an ADR). The next review checks each answer, and confirms a fix (status `Fixed (confirmed)`), accepts a justification (status `Accepted`), or keeps the finding open with what the answer does not address. The verdict is PASS only when every finding is confirmed fixed or accepted and the review raised no new one. The Reviewer carries no finding past the work item: there are no non-blocking findings and no later roll-up. Only the Architect, after the third failed review, may park a finding the two cannot settle, as a filed bug or a recorded deviation ([escalation procedure](escalation_procedure.md)).

**On failure:** The active loop returns the work item to the Developer, who answers the open findings. After the third failed review or any `ESCALATE` verdict, the active loop consults the Architect, who settles findings still in dispute. If the Architect cannot resolve it, the work item is blocked for the product owner and the loop goes on with the next one.

## Gate 4: Integration Tests

**When:** During integration by the active loop, once per branch ([plan branches](../guidelines/git_conventions.md#plan-branches)): for a plan branch, after the last task of the plan passes code review (Gate 3); for the branch of a bug or of a task that belongs to no plan, after that item passes it.
**Evaluator:** The integration procedure: its pre-merge checks and the automated test suite.
**Entry condition:** Every work item on the branch passed Gate 3. The active loop confirms the latest PASS verdict before it starts integration; the integration procedure does not check it again.
**Pass criteria:**
- The destination is an ancestor of the source branch, so the merge reproduces the source branch's tree.
- All unit and integration tests pass on the source branch, including the project's full baseline command. Because the merge reproduces that tree, nothing runs after the merge.
- In a manual integration, or when the branch changed after its latest Review Verdict, the `integrate` diff check (gap check) finds every acceptance criterion or the bug's isolated fault addressed in the diff; it can turn a Reviewer PASS into a finding. A loop that integrates a branch reviewed through its HEAD does not run it: Gate 3 Stage 1 already checked the same diff.
- An empty diff with a PASS verdict whose record shows the criteria are met on the destination (an inspection-only task, or a bug already fixed there) skips the merge and the tests: the task is completed or the bug resolved, and the branch is deleted with `git branch -d`.

**On failure:** Nothing is merged, and the work item goes back to the Developer as a review finding: a failing test, a gap, or a destination that moved since the branch was created or last synced, which the Developer then merges into the branch. A failure on a plan branch is filed as a bug and fixed on that branch. The destination therefore only ever receives trees that already passed, and integration has no revert path.

## Development Loop Baseline Guard

Before the work loop claims its first item, a task or a bug, it discovers the documented baseline test command from project-specific guidance. It starts with the root guidance file `AGENTS.md`, then follows clear references to project-local docs, README files, build configuration, or other documented test instructions. If no automated baseline command is documented, or the available guidance is ambiguous, the loop asks the product owner for the intended command or for explicit confirmation that no automated baseline test is available. If a command is present but fails, the loop stops and reports the output; it does not re-run a failing check, and a flaky test is the project's to fix as a bug. When whoever starts the loop states that the integration branch is green, the loop trusts that statement and skips the baseline run. This is an operational startup check, not a numbered quality gate — it is distinct from Gate 4 (integration test suite), which runs before each work item merge.

## Gate 5: Release Sign-off

**When:** After the task queue is empty and all tasks are `completed`: the end of an increment ([increments](product_phases.md#increments)).
**Evaluator:** Product Owner.
**Input:** The status report the product owner requests on demand with `/status-report`. The loops do not produce it automatically.
**Pass criteria:**
- Integration tests are green: the status report runs the project's baseline command on `dev-agent` as it stands at sign-off.
- The product runs: the product owner has seen the user journeys the increment built work on `dev-agent`.
- No unresolved bugs (any status but `resolved`) with severity `critical` or `high`.
- The status report matches the approved specifications.
- The latest spec-truth reconciliation returned `PASS`, or every correction it routed is done: each spec amendment applied, and each follow-up task completed with a re-run that returns `PASS` (see [Architecture Consistency Review](#architecture-consistency-review)).
- The status report lists completed tasks, unresolved bugs by severity, open deferred requirements, and the sign-off integration-test run.

**Before sign-off:** The Architect runs spec-truth reconciliation (ADR-002) — `architecture-consistency-review` in completion mode — for every approved spec the completed work touched. This completion review does not include S-000: it is a reference that no task implements. The bootstrap spec is reconciled like any other. The Architect returns each completion-mode verdict as a dated Amendment Log row, which the Planner records in the reconciled spec's Amendment Log (or in the change-request file for change-request work), as defined in the `architecture-consistency-review` skill. A stale spec is amended on `dev-agent` in the commit that also carries the row ([Amending an Approved Spec](../guidelines/git_conventions.md#amending-an-approved-spec)); a row with no spec change is one commit. Nothing waits for follow-up tasks or for the re-run.

**Release:** On sign-off the product owner merges `dev-agent` into `main` and tags the release on `main`.
The version follows [semantic versioning](https://semver.org/):

- **MVP phase:** an increment that adds or changes behaviour raises the minor version (`0.3.0` → `0.4.0`); an increment of fixes only raises the patch version (`0.4.0` → `0.4.1`). `0.x.y` releases promise no compatibility.
- **Evolution phase:** semantic versioning as usual; a change that breaks an interface users rely on raises the major version.
- **`1.0.0`:** the product owner tags `1.0.0` only when the [MVP exit criteria](#mvp-exit-criteria) also pass. The release ends the MVP phase ([product phases](product_phases.md)).

**On failure:** The product owner provides feedback. New tasks are created to address issues.

**Feedback:** Whether or not the increment passes, what the product owner learns from seeing the product run becomes the next increment's input: amendments that fill deferred requirements, new specs, change-requests, bugs, and tasks.

> This is a sign-off, not a code review. The product owner checks the running product and the status report and confirms the outcome matches the spec intent — not individual diffs. Detailed code quality was already verified at Gates 3 and 4.

### MVP Exit Criteria

The sign-off of the release tagged `1.0.0` also checks that the MVP is ready:

- Every `MVP` use case in S-000 works end to end, and the product owner has seen it work.
- Every deferred requirement of a component the MVP needs has been filled, retired, or confirmed by the product owner as work for after the MVP.
- Every provisional ADR has been confirmed, its provisional mark removed, or superseded.
- Spec-truth reconciliation has run for every approved spec, not only the ones the last increment touched, and returned `PASS` or had every correction done.
- Every seam and deferred decision in the architecture documents is still justified, or planned to be removed as a task.
- Known shortcuts taken during the MVP are filed as tasks or bugs.
