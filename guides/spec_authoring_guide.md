# Spec Authoring Guide

A practical playbook for writing a specification that passes Gate 1 and gives the Planner enough information to decompose it into atomic tasks.

This guide is for the **author** of a spec — usually the Planner working interactively with the product owner during `/brainstorm`. Read it once before writing your first spec; refer back to the section recipes while writing.

## Before you write

A specification is a **contract**, not an implementation. Its readers are:

- The Planner, who must derive tasks from it.
- The Developer, who must satisfy every requirement.
- The Reviewer, who must verify the work matches the spec's intent.

Write so all three can do their job from the spec alone, without guessing what you meant.

## The content boundary

> A specification describes what the product does: requirements, interface contracts, and verifiable criteria in prose. It does not say how the product is built.

The spec owns the *what*. The project's architecture documents and ADRs own the *how*: technology, protocol stacks, and implementation design. The coding guidelines own how code is written with that stack. The Architect decides the how for a spec in Feature Architecture, in its pass before Gate 1; the spec never decides it, even when an ADR has already done so.

**Belongs in the spec:** the problem, the outcome, the constraints, the interface contracts of the component or feature it covers (the decomposition into components lives in S-000), the settings users configure, the success criteria, the exclusions.

**Does not belong in the spec:**

- **Technology choices** — languages, frameworks, libraries, storage engines, internal protocols and formats, hosting and services. State the requirement the technology must meet instead: "settings survive a restart", not "settings are stored in SQLite".
- **Implementation design** — internal components and their responsibilities, system diagrams of internals, data models, rejected implementation approaches.
- **Implementation artefacts** — function signatures, class layouts, full YAML/TOML/JSON config files, complete CI manifests, executable code that *is* the implementation, file-by-file task lists.

**Contract material:** a code, schema, or config block is allowed when it defines an external contract — a public API schema or field definition, a wire-protocol fragment, an externally fixed configuration key. Label it **Contract**, not **Example**, and size it to the contract's ambiguity and risk. A technology or format is part of an interface only when users or external systems see it: the format of a configuration file users edit, or a protocol an external system already speaks. A protocol or format the team picks for its own parts is a technology choice. Internal implementation is never contract material.

If you find yourself pasting a near-complete file, you are writing the implementation. Stop. Describe what the file must guarantee instead.

## Feature specification contract

Feature specifications follow the section and requirement rules below.
S-000 is the system overview and follows its own seven-section contract.

Every observable obligation has a stable `REQ-NNN` identifier and one behavior, with normative SHALL or MUST wording.
Keep rationale separate from the obligation.
Use the same identifier space for behavioral and quality requirements; never renumber or reuse identifiers after approval.
Record removed requirements and affected identifiers in the Amendment Log.
Each requirement has one or more acceptance headings `#### AC-NNN.M — Scenario title`, where NNN matches its requirement and M is a positive scenario number.
Each scenario states concrete conditions and expected results, normally Given/When/Then, and includes `**Verification:**` naming one of the verification methods below and the observation that establishes the result.
Numbering identifies obligations; it does not make vague prose precise.

A requirement may be [deferred](#deferred-requirements) instead: it carries a one-line intent and no acceptance headings.

Run `ai-team validate --specs` once the spec is in `review`; drafts may still contain placeholders.
The CLI usage guide lists what the validator checks.
Those checks are structural only: the author and reviewer still evaluate completeness, feasibility, and correctness.

## Specs grow in increments

A spec states in full only the requirements the coming increment builds, so the product runs and the product owner can see it before the rest is decided.
What is known but not needed yet is recorded as a deferred requirement, and filled later.
In the MVP phase a spec covers MVP use cases of S-000 only.
The increments, the phases and how the phase is known are owned by [`product_phases.md`](../ai-process/processes/product_phases.md).

### Deferred requirements

A deferred requirement is a decided intent whose detail is specified later.
Write it in Behavioral Requirements or Quality Requirements, with ` (deferred)` at the end of the heading and one `**Deferred:**` paragraph that states the intent:

```markdown
### REQ-004 — Export the report as CSV (deferred)

**Deferred:** Users export a report as CSV; the detail is specified when an increment needs it.
```

- It has no SHALL or MUST obligation and no `#### AC-NNN.M` scenarios.
- It is not a `[TODO]`. A `[TODO]` is an open question that blocks review and approval; a deferred requirement is the product owner's decision to specify that part later. Never write `[TBD]` or `TBD:` markers; the word "deferred" is the marker.
- No specified requirement may depend on the behaviour of a deferred one.
- Gate 1 and Gate 2 apply to the specified requirements only. A deferred requirement gets no task.
- **Filling it** is an amendment: the heading loses ` (deferred)`, the paragraph becomes an obligation with acceptance scenarios, and the amendment passes the Architect's consistency review and Gate 1 like any spec. **Retiring it** is an amendment approved the same way. Both bump `version` and add an Amendment Log row.

The status report lists every open deferred requirement, and the `1.0.0` release checks that each one in an MVP component is filled, retired, or confirmed as work for after the MVP.

## Verification methods

Specs, tasks and process documents use three verification methods: test, inspection and demonstration. Their rules are owned by `ai-process/guidelines/verification_methods.md`, and delivered to projects through the `new-task` skill's Verification Methods.
A spec's `**Verification:**` line names one of four answers: a test with its scope (unit, integration or journey), an inspection (including a design inspection of code), a demonstration, or the project's own tests, which the project keeps outside the work loop and which produce no task.

## How to write each section

The spec template follows this structure. The recipes below tell you how to write each section well, with a strong and a weak example for each.

### Purpose

**Recipe:** Three to four sentences, naming the S-000 component the spec covers when an S-000 exists.
1. The problem (what is broken or missing today).
2. Why it matters now (the constraint or trigger that forced the spec).
3. The outcome (what is observably true when the work is done).
4. Optional: the metric that confirms success.

**Strong:**
> CI does not run on pull requests, so broken tests reach `main` and block the next release. After the last release was delayed twice by lint failures discovered post-merge, we need automated checks on every PR. When this spec is satisfied, every PR targeting `main` runs the full test and lint suite before merge is enabled, and a failing check blocks the merge button in GitHub.

**Weak:** "Add CI to the project." (No problem, no outcome, no success metric.)

### Users and Journeys

Identify each relevant actor, including downstream systems, their goal, and the end-to-end journey this feature changes.
Name the priority and independent acceptance outcome of each journey; reference the REQ identifiers that establish that outcome.
S-000 supplies the system context, but this section records the feature-specific experience.

### Exclusions

**Strategy:** record each behavior deliberately outside scope with its reason. Keep rejected alternatives and their rationale distinct from exclusions: choosing one solution does not automatically exclude a user capability.

Almost every spec has at least one exclusion. "No exclusions apply" should be rare, and should follow an explicit confirmation from the product owner.

**Strong:**
> - **Deployment pipelines.** Excluded because this spec covers PR validation only; release pipelines are tracked separately under S-NNN.
> - **Coverage reporting.** Excluded because the team has not decided on a threshold; revisit after one month of PR-validation data.

**Weak:** "No exclusions." (Almost never true; often masks unresolved scope.)

### Alternatives Considered

**Recipe:** list each solution alternative rejected during brainstorm and the reason it was rejected: a different behaviour, interaction, or interface for the same need. Rejected alternatives are rationale; excluded behavior goes in Exclusions. Rejected implementation approaches are not recorded here; the Architect records them in an ADR.
When the design had real choices, at least two alternatives were considered, so at least one is listed. When it had only one sensible shape, write `None` with the reason.

A constraint the solution must meet, such as a time limit or a rejection rule, is a requirement: write it as a Behavioral or Quality Requirement.

**Strong:**
> - **Blocking the merge by a reviewer's manual check.** Rejected because reviewers missed failures on busy days; an automated check blocks every PR the same way.

**Weak:** "Rejected Jenkins in favour of GitHub Actions." (An implementation choice; it belongs in an ADR.)

### Interfaces

**Recipe:** describe the external contracts exposed and consumed by this feature, with detail proportional to ambiguity and risk.
Include relevant inputs, outputs, validation, error outcomes, authorization, and compatibility guarantees; reference the REQ identifiers that own them.
A precise referenced public schema is acceptable when its location and contract version are unambiguous.
Public field definitions and protocol fragments are allowed as **Contract** material; internal function lists, private class layouts, and implementation inventories are not.
There is no fixed line limit.
Do not repeat other components' internals; use S-000 for system-wide context.

### Workflow

**Recipe:** end-to-end flow from trigger to completion. Each step is a sentence or short phrase. Mark product owner gates with ★. Include applicable failure, boundary, empty-input, concurrent-access, and state-dependent paths, referencing their requirement identifiers.

**Strong:**
```
PR opened or updated
  ↓
CI runner triggers test + lint suite
  ↓
Results posted as PR check
  ↓
★ Product owner approves or requests changes
  ↓
Merge enabled / blocked by check status
```

**Weak:** a code-flow walkthrough of one CI runner.

### Behavioral Requirements

Use `### REQ-001 — Short title` headings for one observable behavior each.
State the triggering event or state and the required outcome, using EARS when helpful.
Under each requirement, add concrete `#### AC-001.1 — Scenario title` cases and a `**Verification:**` line for each case that names its method (see Verification methods).
Include the success case and each rejection or recovery a user sees, rather than restating the requirement as its only example. A scenario is a case the product owner approves. The boundary cases of one rule are not scenarios: they are unit tests under the scenario's criterion.
When a requirement needs two methods (named points tested, the mechanism between them inspected), write one scenario per method.
Write each requirement and scenario so its check is repeatable; see [How to write requirements that can be verified](#how-to-write-requirements-that-can-be-verified).
Every approved discovery decision about behavior must appear in a requirement; task decomposition must not invent missing product decisions.

### Quality Requirements

Use the same REQ and AC conventions for applicable security, privacy, accessibility, performance, reliability, compatibility, and recovery guarantees.
Write each one so its check is repeatable (see [How to write requirements that can be verified](#how-to-write-requirements-that-can-be-verified)); never invent targets or copy arbitrary example numbers.
Review each category and document meaningful non-applicability briefly; do not manufacture requirements to fill a template.
If none apply, state that conclusion and its reason instead of leaving placeholder requirements.

### Configuration Requirements

**Recipe:** for each setting, four bullets:

- **What must exist** — the requirement, named.
- **Where it lives** — where the user sets it: env var, config file, CI variable, secret store — described, not pasted.
- **Constraints** — allowed range, format, security class.
- **Missing-value behaviour** — default, error, or refuse-to-start.

Do not paste a real configuration file. The Developer writes the file against the project's conventions; this section tells them what the file must guarantee.

**Strong:**
> - **Test command.** Must be discoverable from the project's `AGENTS.md` or the project's coding guidelines. The CI runner must read it from there, not hard-code it. If not found, the runner must fail with an actionable error rather than guessing.

**Weak:** a 20-line `ci.yml` snippet.

### Assumptions and Dependencies

Record explicit assumptions, their confirmation or validation basis, and external dependencies and their failure implications.
An assumption that determines behavior or feasibility must be confirmed before approval.
State `None` with a reason when there are none; do not silently omit this review.

### Success Criteria

**Recipe:** a numbered list of verifiable overall outcomes linked to the requirements that deliver them. These outcomes complement, rather than replace, per-requirement acceptance scenarios. Each one is repeatable to check; see [How to write requirements that can be verified](#how-to-write-requirements-that-can-be-verified).

### Implementation Order

**Recipe:** coarse phases (typically two to five), each delivering an observable outcome. State each phase's dependency on the previous ones.

A phase is not a task. The `spec-breakdown` skill produces the actual tasks from these phases.

**Strong:**
> | Phase | What | Depends on |
> |---|---|---|
> | 1 | PR-validation pipeline runs and reports its result on every PR. | — |
> | 2 | Merge button is blocked when the pipeline fails. | Phase 1 |
> | 3 | Pipeline results are visible in the project status dashboard. | Phase 1 |

**Weak:** a list of file paths and the functions to edit in each.

### Open Questions

Before review or approval, resolve every question affecting required behavior, external contracts, acceptance, or feasibility, including technical questions the product owner cannot answer directly.
Record only deferred internal design investigations here, each with an owner and resolution condition; they must not change approved behavior.
A question for the Architect, such as a technology the product owner prefers, is recorded here with the Architect as owner and "decided in Feature Architecture" as its resolution condition. It is a preference to weigh, not a choice the spec makes.
Write `None` when no investigations remain.
Product-owner-answerable `[TODO]` markers must be resolved before Architecture Consistency Review; unresolved behavioral questions block it regardless of who can answer them.

### Amendment Log

**Recipe:** leave the table empty when the spec is first written. Add rows only after Gate 1 approval, when scope changes. Each row gives the date, what changed and why, and the affected REQ/AC identifiers and tasks; each scope amendment bumps the spec's minor `version` (for example `0.1` → `0.2`). The one exception is a spec-truth reconciliation row from `architecture-consistency-review`, which records a verdict, changes no scope, and does not bump `version`.
An amendment to an approved spec follows [Amending an Approved Spec](../ai-process/guidelines/git_conventions.md#amending-an-approved-spec), which says when it is marked `Pending:`.

## The system overview spec (S-000)

The S-000 content contract (its seven sections, what a component is, the component groups, the Users scope, the MVP scope in the MVP phase, and the boundary between S-000 and feature specs) is owned by `ai-process/guidelines/system_overview_spec.md`, and delivered to projects through the `new-system-overview` skill and the system-overview template.

## How to write requirements that can be verified

A criterion's check must be **repeatable**: it gives the same answer on every run, whatever the machine, the load and the other tests. A criterion that states a count, an order of events, or a state the product exposes, under conditions the check sets, is repeatable. The rule, the forms that fail it and how to choose the check are owned by [verification methods](../ai-process/guidelines/verification_methods.md#a-criterion-that-can-be-verified). Wording with no threshold ("promptly", "fast", "works well") is not a criterion at all.

When the product owner's wish takes one of these forms, ask which repeatable form they mean; do not choose for them.

| Form | Weak | Strong |
|---|---|---|
| A duration | "A saved change shows in the list within 2 seconds." | "A saved change shows in the list once the next refresh period ends; the period defaults to 2 seconds and is a setting." A test moves the product's clock. The real speed, if the product owner wants it checked, is a separate scenario verified by the project's own tests. |
| A universal | "The store is never corrupted, whenever the process dies." | "After the process stops at each checkpoint named in the architecture, the store opens with the last committed state." Each named point is tested; that every other point is safe because each write is a single atomic replace is a second scenario, verified by design inspection. |
| A negative | "No call is made while the lock is held." | "While the lock is held, the job is parked with no call in flight, and its call count is final once the project has settled." |
| A fact about the host | "The command stops every process on the machine it started." | "The command stops every process in its own session." One integration case runs it against real processes. |
| What a model decides | "The assistant picks the right task." | "The assistant is offered only tasks whose dependencies are completed, and a claim of any other task is refused." |
| A rule about the tests | "No test waits on a fixed delay." | Not a requirement: the rule goes in the project's test guidelines. |

A customer's real time constraint stands: when the customer requires a speed, the spec keeps it as a criterion and names the project's own tests as its verification. It never becomes a loop test.

**Strong** criterion verified by the project's own tests:

```markdown
#### AC-004.3 — Search answers within the published budget

- **Given:** the reference data set of 100,000 records on the reference machine
- **When:** the search load profile runs for ten minutes
- **Then:** the 95th percentile response time is under 300 ms

**Verification:** the project's own tests (performance).
```

**Vague (avoid):** "The CI is fast." "Coverage is high." "Every PR shows a check within five minutes on the standard runner."

## Worked example (compact)

The following is a requirement block, not a complete specification.
The rest of the template still records purpose, journeys, exclusions, contracts, assumptions, and overall outcomes.

```markdown
## Behavioral Requirements

### REQ-001 — Reject unauthorized exports

WHEN an actor requests an export for a workspace they cannot access,
THE SYSTEM SHALL reject the request without returning workspace records.

#### AC-001.1 — Workspace access denied

- **Given:** an actor without access to workspace A
- **When:** the actor requests an export from workspace A
- **Then:** the request is rejected and no workspace records are returned

**Verification:** test: a unit test of the access rule, and the export journey test for the wiring.
```

The identifier lets a journey, task, review, and test refer to the same obligation.
The scenario records an observable outcome without prescribing the implementation.

## Pre-submission checklist

Before declaring the spec ready for Gate 1, the author confirms each of these:

- [ ] **Problem is concrete.** Purpose names the problem, the trigger, and the observable outcome.
- [ ] **At least one exclusion.** Or a product-owner-confirmed "no exclusions apply" statement.
- [ ] **No technology choices or implementation design.** No languages, frameworks, libraries, storage engines, internal protocols or formats, internal components, or rejected implementation approaches. A technology appears only as Contract material, when users or external systems see it.
- [ ] **Alternatives Considered lists the rejected solution alternatives**, each with its reason (at least one when the design had real choices), or `None` with the reason.
- [ ] **No implementation artefacts.** No full config files, no CI manifests, no function-by-function decompositions. Where a literal value is the contract, it is labelled **Contract**.
- [ ] **Every specified requirement is repeatable to check**, as [How to write requirements that can be verified](#how-to-write-requirements-that-can-be-verified) describes. Each has a stable REQ identifier, one obligation, concrete acceptance scenarios, and a verification method.
- [ ] **Deferred requirements are deliberate.** Each states its intent in one `**Deferred:**` paragraph, the product owner agreed to defer it, and no specified requirement depends on it. In the MVP phase the spec covers MVP use cases only.
- [ ] **Discovery decisions are preserved.** Actors, journeys, applicable failure cases, and quality constraints are recorded and linked to requirements.
- [ ] **Assumptions and dependencies are explicit.** Behavior-affecting premises are confirmed; deferred internal investigations have an owner and resolution condition.
- [ ] **No unresolved behavioral questions remain**, regardless of who can answer them.
- [ ] **Structural validation passes.** Run `ai-team validate --specs`; also review completeness, consistent terminology, feasibility, and contradictions semantically.
- [ ] **Interfaces are described for this spec's own component or feature**, with sufficient externally observable contract detail. Public schemas may be named or included as Contract material; internal implementation inventories are excluded.
- [ ] **Success Criteria are listed**, each one repeatable to check.
- [ ] **Implementation Order has coarse phases**, not tasks.
- [ ] **Amendment Log is empty** (until amendments arrive after Gate 1).

If every box is checked and Architect consistency findings are resolved, the spec is ready for product owner Gate 1 approval.

## Implementations of this guide

The recipes above are embedded into the CLI sources that fire when `/new-spec` is invoked or when `/brainstorm` produces a spec. Update them together when this guide changes:

| Implements this guide | File |
|---|---|
| Spec document shape | `cli/src/ai_team/templates/spec.md` |
| Section-by-section authoring instructions used by `/new-spec` | `cli/src/ai_team/init/sources/skills/new-spec/SKILL.md` |
| Spec-writing handoff in interactive brainstorm | `cli/src/ai_team/init/sources/skills/brainstorm/SKILL.md` |
| Planner role's spec quality bar | `cli/src/ai_team/init/sources/agents/planner.md` |
| Structural validation of review-ready feature specs | `cli/src/ai_team/core/spec_content.py` |

The S-000 contract and the verification methods are owned by `ai-process/guidelines/` and implemented by the system-overview template, the `new-system-overview` skill and the `new-task` skill.
After changing this guide, mirror the relevant content into the files above.
