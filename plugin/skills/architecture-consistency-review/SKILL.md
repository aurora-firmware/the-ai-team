---
name: architecture-consistency-review
description: Check that a created or changed spec, ADR or change-request stays consistent with every approved spec and accepted ADR, and, in completion mode, that each approved spec the finished work touched is still true of what was built. Use when an ADR is created or accepted, a TODO-free spec is created or amended, a change-request is TODO-free and waits for approval, or the task queue drains before the Gate 5 release sign-off.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, Skill(new-adr), Skill(git-conventions)
effort: high
---

# Architecture Consistency Review

**Ownership boundary:** this skill checks a created or changed artifact — an ADR, a spec or a change-request — against the binding set: every `accepted` ADR and every `approved` spec. Task plans are Gate 2's (`spec-breakdown-review`). The review reports findings and routes corrections; it never edits a spec.

## When This Runs

- **ADR created or accepted** — after `new-adr` records it.
- **Spec created or amended** — once it has no product-owner-answerable `[TODO]` left: a new spec before Gate 1, or an amended approved spec.
- **Change-request written** — once it is TODO-free, before the product owner approves it.
- **One pass before Gate 1** — for a feature spec, an amendment that adds requirements, or a change-request, continue on `PASS` with `feature-architecture` in the same session and return both reports. The Planner fixes the findings of both before the approval.
- **Completion (spec-truth reconciliation)** — the main session runs it when the task queue drains, before the Gate 5 release sign-off; see [Completion Mode](#completion-mode). Before the release tagged `1.0.0` it covers every approved spec, not only the touched ones, as the MVP exit criteria require.

## Input Requirements

- **Changed artifact** — the path of the ADR, spec or change-request and which kind it is; for an amendment or change-request, the decision, section or requirement that changed.
- **Decision records** — all ADRs in `AI_TEAM_PROJECT_DIR/decisions/`.
- **Specifications** — all specs in `AI_TEAM_PROJECT_DIR/specs/`.
- **Branch** — the branch the change is on when it is not `AI_TEAM_INTEGRATION_BRANCH`: a work item branch for an ADR decided in an escalation.
- **Completion mode only** — the paths of the approved specs the work touched (never S-000), or every approved spec except S-000 before the `1.0.0` release, and the tracker paths of the completed tasks and resolved bugs that implemented each. When the paths are not given, list them with `ai-team list tasks` and `ai-team list bugs`.

Return `BLOCKED` when the changed artifact is missing, or a changed spec or change-request still has a product-owner-answerable `[TODO]`.

## Procedure

### Step 1: Isolate What Changed

Identify the decision, requirement or contract the changed artifact now asserts. For an amendment or change-request, isolate the delta, not the whole document.

### Step 2: Read the Binding Set

Read every `accepted` ADR and every `approved` spec. A `proposed` ADR or a `draft` spec does not bind.

### Step 3: Check for Contradiction

For each binding artifact, decide whether the change contradicts it: it asserts a different decision for the same concern, removes a guarantee another artifact relies on, or restates a rule with different content. Two artifacts that describe the same decision with different content are a contradiction even when neither names the other. Record each one with the artifact, the conflicting statements, and which one is intended to be authoritative.

For a feature spec, also check its readiness: requirement completeness, consistent terminology, feasibility, mutually compatible constraints, assumptions, acceptance coverage, resolved behavioural and feasibility questions, and precise public contract references. Apply the `new-spec` authoring contract, including its content-boundary rule: a spec that makes a technology choice or records implementation design has a readiness gap.

For a new or amended spec, check each acceptance scenario's verification too: the criterion is repeatable as worded, and its method fits the claim, as `new-task`'s Verification Methods describe. A duration, a universal, a negative, a fact about the host, what a model decides or a rule about the tests, written as a loop test, is a readiness gap. Record it with the AC identifier, the form it takes, and the repeatable forms the Planner may offer the product owner.

### Step 4: Check Against S-000

When an approved S-000 exists, confirm that a new or changed spec stays within S-000's purpose and respects each component's boundary and responsibility. When a spec needs something S-000 does not cover, report it as either an S-000 amendment or a spec cut back to scope, naming which.

When the changed artifact is S-000 itself, check it for internal consistency and against the `new-system-overview` pre-submission checklist instead of against other specs.

### Step 5: Route Each Finding

Route each finding to the owner of the side that must change:

| The side that must change | Correction |
|---|---|
| A draft spec, before Gate 1 | The Planner revises the draft. No Amendment Log entry |
| The approved spec under review, or the approved spec an open change-request amends | The Planner amends it and records the change, and the driving ADR ID, in its Amendment Log |
| Another approved spec, while the Gate 1 of the spec under review is still ahead | A cross-spec amendment marked `Pending:`, approved at that Gate 1 as **Amending an Approved Spec** in `git-conventions` describes |
| An ADR | The Architect amends it, or supersedes it with `new-adr` |
| A change-request, before its approval | The Planner revises it. The product owner approves the revised text |

When the Architect amends an ADR directly, commit it on the branch that is checked out.

### Step 6: Decide the Verdict

| Result | When | Next Owner |
|---|---|---|
| `PASS` | No contradiction and no readiness gap remains, or every one was an ADR correction the Architect made and committed | `Planner` (in completion mode, to record the reconciliation row), or `none` when no Planner step follows |
| `FAIL` | A finding is routed to the Planner, and every finding has a correction in Step 5 | `Planner` |
| `BLOCKED` | An input is missing (Input Requirements) | `Planner` when the Planner requested the review, otherwise `Product Owner` |
| `ESCALATE` | A condition under [Escalation](#escalation) | `Product Owner` |

After the Planner applies the corrections, run the review again on the corrected artifacts.

## Completion Mode

Completion mode confirms that each touched approved spec is still true of what was built. It uses the same binding set, verdicts and output, with these differences:

- **Step 1** collects the drift sources: what can have moved the work away from a spec after its plan passed Gate 2. Reviewed work that followed its task is already checked against the spec by Gates 2 and 3, so only these are read:
  - every `### Recorded deviation`, `### Architect guidance`, `### Task amendment`, `### Spec amendment` and `### Product owner escalation` entry in the completed tasks and resolved bugs (search the tracker files for these headings);
  - every ADR created or changed since the previous release, or since the work started;
  - every task of the spec that was `cancelled`, and every bug resolved against it.
  List the spec's deferred requirements as open, so the status report can show them.
- **Step 3** checks each drift source against the spec statements it touches: a requirement the work did not deliver, behaviour the work added that the spec does not describe, or an interface that now differs. Record each drift with the spec statement and the evidence. A spec with no drift source is confirmed with the line "no drift source recorded", naming the tasks searched.
- **Before the `1.0.0` release** the check is complete instead: Step 1 isolates what each approved spec asserts (requirements, interfaces, guarantees), and Step 3 checks each assertion against the Work Logs of the tasks and bugs that implemented it.
- **Step 5** first decides which side is authoritative for each drift:
  - **The spec is stale** (the work is right) — the Planner amends the spec (**Amending an Approved Spec** in `git-conventions`); it changes no scope, so it carries no `Pending:` marker.
  - **The work falls short** (the spec is right) — the Planner creates follow-up tasks with `new-task` under the same spec or change-request, each naming the finding and the spec statement it must satisfy. They are created `pending` and skip Gate 2, because the finding and the approved spec fix their scope. Once they are completed, the main session runs completion mode again for that spec. Never amend a spec to match work that fell short.
- **Record** — return the verdict as `Reconciliation record:`, one Amendment Log row `| YYYY-MM-DD | spec-truth reconciliation — PASS or FAIL | <one-line summary> | none |`. The Planner records it in the change-request file for change-request work, otherwise in the reconciled spec's Amendment Log as **Amending an Approved Spec** in `git-conventions` describes. The row changes no scope and does not bump `version`.

## Escalation

The Architect is the escalation target, so this escalation goes to the product owner. Return `ESCALATE` when:

- an approved spec must change and no Step 5 row covers it, such as a cross-spec amendment with no Gate 1 ahead to approve it;
- in completion mode, it is unclear whether the spec or the work is authoritative, both need to change, or a re-run still finds a drift whose follow-up tasks are completed.

Append the Escalation Request block (`role-report`) and the Product Owner Escalation Report in the format `escalation-review` owns.

Fill the escalation request's four fields (`role-report`) for this trigger: **Problem** — the contradiction or drift, with the conflicting statements; **Attempted** — the routing considered and why it does not apply; **Failed because** — why an approved spec or change-request intent must change, or why the authoritative side is unclear; **Question** — the decision the product owner must make.

## Output Format

The verdict goes in `Result:`.

```text
Artifact reviewed: <path of the changed ADR, spec or change-request, or the touched specs in completion mode>
Binding set checked: <count> accepted ADRs, <count> approved specs

Findings:
- <artifact>: <the contradiction and which statement is authoritative>
- <spec>: <AC identifier>: <criterion not repeatable or method not fitting the claim, the form it takes, and the repeatable forms to offer>

Corrections routed:
- <artifact>: <Planner draft revision | Planner approved-spec amendment | Planner follow-up task | Architect ADR amendment or supersession (commit) | escalation>

Reconciliation record:
- <completion mode only: the Amendment Log row>
```

## Quality Criteria

- Every accepted ADR and approved spec was read before the verdict.
- Each finding names the exact conflicting statements, not a vague "may conflict".
- In completion mode, each drift states which side is authoritative before it is routed.
