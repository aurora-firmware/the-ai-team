# AI Team System Overview

## What This Defines

This document describes the architecture of an AI team — how roles are organized, how work flows between them, and how quality is maintained. It is not about a specific software product; it is the operating model that any AI-developed project can adopt.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                           AI TEAM                           │
│                                                             │
│  ┌──────────┐  ┌──────────────┐                             │
│  │ PLANNER  │  │  ARCHITECT   │                             │
│  │ creative │  │ structural   │                             │
│  │ + struct │  │ + gate eval  │                             │
│  └────┬─────┘  └──────┬───────┘                             │
│       │               │ (on demand)                         │
│       ↓               ↓                                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  LOOP: one work item at a time                       │   │
│  │                                                      │   │
│  │  DEVELOPER (TDD; syncs integration branch)           │   │
│  │      ↓              ↑ FAIL                           │   │
│  │  REVIEWER ──────────┘                                │   │
│  │      ↓ PASS                                          │   │
│  │  INTEGRATE (tests, merges to integration branch)     │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                             │
│  ★ GATES: spec, task plan, review, integration, release     │
└─────────────────────────────────────────────────────────────┘
```

## Layers

### Planning Layer

**Roles:** Planner, Architect.
**Purpose:** Transform a feature request into an approved specification and a set of executable tasks.
**Key principle:** Separate creative exploration (brainstorming) from structured decomposition (task breakdown).

### Process Layer

**Processes:** the Work Loop over tasks and bugs (run for tasks alone it is the Development Loop, for bugs alone the Bug-Fix Loop), and the Orchestration that chains it with planning and reconciliation.
**Purpose:** Drive the full Developer → Reviewer loop autonomously across pending tasks and open bugs.
**Key principle:** The product owner starts the loop when the queue is ready: after Gate 2 passes, or when open bugs need resolution.
The loop runs until no work item can run. A work item that needs the product owner is blocked and waits; the loop goes on with the items that do not depend on it. It stops at once only when it cannot go on safely: a failing baseline, a failed git operation, or a role that returns no handoff.
No product owner input is required between work items.
The product owner may instead start the orchestration, which runs task breakdown, the work loop, spec-truth reconciliation and the status report in turn, and stops only for a product owner decision.

### Execution Layer

**Roles:** Developer, Reviewer.
**Purpose:** Produce working, tested, reviewed code for each task.
**Key principle:** Tasks are atomic and independent. The Developer writes both tests and production code using the test-driven implementation procedure. The Reviewer evaluates spec compliance and code quality. Both are assigned and sequenced by the Work Loop.
For bug fixes, the Developer follows a diagnosis-first debugging procedure before changing production code, and the Reviewer checks the diagnostic evidence as part of review.

### Integration Layer

**Procedure:** Integrate, run by the loop itself.
**Purpose:** Merge completed work into the integration branch configured by `[git] integration_branch` in `.ai-team.toml` once its tests pass.
**Key principle:** A branch is merged only when it contains the configured integration branch, so the merge reproduces a tree that was reviewed and tested; when the integration branch moved, the Developer brings it into the branch and resolves the conflicts. A failure merges nothing and goes back to the Developer.

### Oversight Layer

**Role:** Product Owner.
**Purpose:** Approve high-impact decisions at product-owner-controlled gates.
**Key principle:** The product owner stays in the loop without becoming a bottleneck. Gate 1 and Gate 5 are mandatory product owner gates.

## Information Flow

> Note: the Development Loop is a process, not a role. The table tracks control/data flow between roles and procedures.

| From | To | What |
|---|---|---|
| Product Owner | Planner | Feature request or problem description |
| Planner | Product Owner | Specification or change-request for approval (Gate 1), after the Architect's pass |
| Planner | Local tracker | Tasks created as `planned`, set to `pending` after Gate 2; follow-up tasks from spec-truth reconciliation are created `pending` (ADR-002) |
| Architect | Planner | Feature architecture result: decisions recorded in ADRs and the architecture documents, and any spec statement that makes a technology choice |
| Planner | Architect | Gate 2 evaluation request |
| Planner | Architect | TODO-free spec or change-request for the Architect's pass before Gate 1: Architecture Consistency Review, then Feature Architecture |
| Architect | Planner | Consistency findings, and spec findings from the feature architecture, to fix before Gate 1 |
| Architect | Development Loop | Validated task plan — ready to run |
| Product Owner | Development Loop | Start signal after Gate 2 passes |
| Development Loop | Developer | Task assignment |
| Developer | Development Loop | Completion signal; Work Log entry in task file |
| Development Loop | Reviewer | Review request |
| Reviewer | Development Loop | Verdict in task file (`PASS`/`FAIL`/`ESCALATE`) |
| Development Loop | Developer | Feedback routing (on `FAIL`) |
| Development Loop | Integrate | Merge request (on `PASS`) |
| Integrate | Local tracker | State transitions (`in-progress` → `completed`) |
| Development Loop | Local tracker | State transitions (`in-progress` → `blocked`) |
| Development Loop | Product Owner | Run summary: what was completed, and every blocked work item with its escalation report |
| Any role | Architect | Escalation request |
| Architect | Requesting role | Advisory guidance |
| Architect | Product Owner | Escalation (if architect cannot resolve) |
| Product Owner | configured release branch | Merge from the configured integration branch and release tag after Gate 5 sign-off |

## Design Decisions

1. **File-based task tracking** — roles read and write Markdown files natively. No external databases or issue trackers required.
2. **Lifecycle state machines** — task, bug, and gate state transitions are defined in the workflow overview and referenced by the rest of the process.
3. **Separation of roles and procedures** — roles define who acts; procedures define how repeatable work is performed. Procedures can be composed and reused across roles. Each document type is authoritative for a distinct domain; see "Content Boundaries" below.
4. **Five gates** — Gate 1 (spec approval), Gate 2 (task plan preflight), Gate 3 (code review), Gate 4 (integration tests), and Gate 5 (release sign-off, once per increment). Gate 1 and Gate 5 are product owner gates; Gate 2 through Gate 4 are automated role or procedure gates.
5. **Process-driven orchestration** — the Developer → Reviewer loop is driven by the Development Loop process. A process is the right primitive when control flow is deterministic and product-owner-started.
6. **Increments and product phases** — work reaches the product owner in increments that each end with the product running and a release, so feedback shapes what comes next. The project's phase comes from its version: before `1.0.0` the team builds the MVP S-000 scopes and designs what is likely to change behind seams; from `1.0.0` it reworks, fixes and steers. See `ai-process/processes/product_phases.md`.
7. **Spec layer vs. delivery layer** — `ai-process/` is the specification layer for the rules the AI team follows. It is not shipped to adopting projects. The agents and skills live once, in `plugin/agents/` and `plugin/skills/`, and name no agent tool (ADR-006). Claude Code loads them through the plugin and pi through the extension in `extension/`, which reads the same files; both offer them as `ai-team:<name>`. Nothing is copied into a project, and nothing is shipped for other agent tools. The setup skill (`/ai-team:setup`) records the project settings in `.ai-team.toml` and writes the project skeleton and, on request, the root `AGENTS.md`. The CLI package ships only the artifact templates its commands use (`cli/src/ai_team/templates/`). The `.claude/` folder in this meta-repository is local configuration; it is not a source of the agents and skills.

## Content Boundaries

Four document types in the AI team framework each have a distinct authority domain. Each type is the source of truth for its domain; placing information in the wrong type causes redundancy and drift.

### Process rules (`ai-process/processes/`, `ai-process/guidelines/`)

Authoritative for **what must hold**, whatever tool runs the process: each role's authority, the artifacts and their states, the gates with their criteria and evaluator, and the invariants (who may write where, what may happen when).

**Must not contain** step-by-step procedure: the order of commands, the wording of a hand-off, what a skill does on each verdict. A rule is stated once, in the document that owns it, and linked from the others.

### Component map (`ai-process/architecture/component_map.md`)

Authoritative for **structure**: which roles, processes, procedures, and gates exist; their purpose; lifecycle ownership; and the high-level data flow between them.
When a component is added, removed, or reassigned, the component map is updated first.

### Role implementation files (`plugin/agents/`, loaded as `ai-team:<role>`)

Authoritative for **identity and constraints**: who the role is, which procedures it has access to, what it can decide alone, when it must stop and escalate, and what "done" looks like for its output.

**Must not contain** step-by-step procedures, numbered workflows, or conditional branching logic — those belong in a procedure implementation.

A role implementation file may include an "Interaction Pattern" section describing its upstream and downstream neighbours; this should stay consistent with the component map and the procedure implementation files that define the actual routing logic.

### Procedure implementation files (`plugin/skills/*/SKILL.md`, loaded as `ai-team:<name>`)

Authoritative for **procedures**: the exact steps of repeatable work, the input/output contract at each step, which role is assigned when, and what happens on `PASS`/`FAIL`/`ESCALATE` verdicts.

**Must not contain** role identity, decision authority, scope boundaries, or structural mapping — those belong in the role implementation file or component map.

### Keeping them consistent

The four document types cover different domains and should not conflict. When they do conflict, it means one was not updated when a change was made. Resolve by identifying which is correct for its own domain and bringing the others into alignment.
