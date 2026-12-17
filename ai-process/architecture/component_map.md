# Component Map

This document maps the ai-process roles, procedures, processes, and gates to their implementation files where applicable.
Implementation paths below are relative to the Claude Code plugin, `plugin/` in this repository (`agents/…`, `skills/…`); Claude Code loads those files from the plugin and the pi extension reads the same ones; both offer them as `ai-team:<name>`.
Project artifact paths start at the project directory, `[project] dir` in `.ai-team.toml`, which the product owner chooses (it has no default).

## Roles

| Role | Purpose | Procedures Used | Receives From | Hands Off To | Implementation |
|---|---|---|---|---|---|
| Planner | Creates specifications with the product owner, then decomposes approved specifications into executable tasks; reads S-000 (the system overview) at session start | New System Overview; Brainstorm; Change Request; Spec Breakdown | Product Owner | Product Owner (approval), Local tracker (`planned` → `pending` tasks), Architect, through the main session (Feature Architecture; Gate 2; Architecture Consistency Review for created/changed specs and change-requests) | `agents/planner.md` |
| Architect | Owns the architecture and structural review: feature architecture, Gate 2 preflight, architectural consistency, escalation analysis, and ADR decisions; reads S-000 (the system overview) at session start, checking specs against it | Feature Architecture; Spec Breakdown Review; Architecture Consistency Review; Escalation Review; New ADR | Planner, through the main session (one pass before Gate 1: Architecture Consistency Review, then Feature Architecture; Gate 2), Any blocked role | Planner (architecture result, revision requests, consistency findings), Requesting role (directives), Product Owner (escalation), Decision Log, Architecture Documents | `agents/architect.md` |
| Developer | Implements tasks and fixes bugs; diagnoses bugs before changing production code; merges `dev-agent` into its branch when integration finds it moved, and resolves conflicts | TDD; Debug; Receive Code Review; Merge Conflicts; Coding Standards | Development Loop or Bug-Fix Loop | Reviewer | `agents/developer.md` |
| Reviewer | Reviews task acceptance, bug diagnosis, targeted fixes, verification evidence, and code quality | Code Review; Coding Standards | Developer (via Development Loop or Bug-Fix Loop) | Development Loop or Bug-Fix Loop (verdict in task or bug file) | `agents/reviewer.md` |

## Procedures

| Procedure | Purpose | Used By | Implementation |
|---|---|---|---|
| New System Overview | Create the S-000 system overview that later specs are checked against; a reference that never has a task plan | Planner | `skills/new-system-overview/SKILL.md` |
| Project Bootstrap | Create the bootstrap spec from the framework's fixed contract (`ai-team spec new --bootstrap`), settle its technology decisions in one round with the product owner, then plan and build it like any spec | Planner, Architect | `templates/bootstrap.md`, `skills/new-system-overview/SKILL.md` (After Gate 1), `skills/feature-architecture/SKILL.md` (decision round) |
| Brainstorm | Explore the request, alternatives, constraints, and prior decisions before writing a specification | Planner | `skills/brainstorm/SKILL.md` |
| Change Request (intake) | Capture a change to approved, already implemented scope and its spec amendments without the full brainstorm-to-spec flow; started only by the product owner; produces tasks and amendments as needed | Product Owner, with the Planner writing it | `skills/change-request/SKILL.md`, which calls `ai-team change-request new`; template at `cli/src/ai_team/templates/change-request.md`; artifacts stored in the local tracker |
| Feature Architecture | Decide, in the Architect's pass before Gate 1, how a spec or change-request is built: check the architecture documents cover it, decide the missing technology and design, confirm how each criterion is checked and what the product must expose for it, record ADRs, and update the architecture documents; in the MVP phase, also put volatile needs behind seams and defer the decisions the MVP does not need | Architect | `skills/feature-architecture/SKILL.md` |
| Spec Breakdown | Decompose an approved specification into atomic tasks with dependencies, acceptance criteria, and verification, following the project's architecture | Planner | `skills/spec-breakdown/SKILL.md` |
| Spec Breakdown Review | Validate task dependencies, file conflict risk, decision-record consistency, atomicity, and implementation readiness (evaluates Gate 2) | Architect | `skills/spec-breakdown-review/SKILL.md` |
| Architecture Consistency Review | Check a created or changed spec, ADR, or change-request against every approved spec and accepted ADR, and route corrections for any drift (spec amendments, or follow-up tasks when the spec is right and the work falls short) | Architect | `skills/architecture-consistency-review/SKILL.md` |
| Evidence Before Claims | Require a fresh command and its actual output before any completion claim or `Evidence:` entry | All roles | `skills/evidence-before-claims/SKILL.md` |
| Role Report | Own the result every role returns: the report fields, the evidence entry forms, the allowed Result and Next Owner values, and passing on the escalation request a procedure returned | All roles | `skills/role-report/SKILL.md` |
| Git Conventions | Apply the branch model, commit message format, per-role commit rules, workspace hygiene, and hard git rules | All roles | `skills/git-conventions/SKILL.md` |
| Using AI Team | Match the situation to a skill and check gate preconditions before any other action | Main session (user-facing entry point) | `skills/using-ai-team/SKILL.md` |
| TDD | Write a failing test, verify failure, implement the minimal change, verify pass, and refactor; for an inspection or demonstration task, carry it out and record the result | Developer | `skills/tdd/SKILL.md` |
| Debug | Reproduce or confirm a defect, gather evidence, isolate the fault, record a root-cause hypothesis, then permit fixing | Developer | `skills/debug/SKILL.md` |
| Coding Standards | The general coding standards the Developer follows and the Reviewer checks, alongside the project's coding guidelines | Developer, Reviewer | `skills/coding-standards/SKILL.md` |
| Code Review | Carry out the review checklist (`ai-process/guidelines/review_checklist.md`): review tasks and bug fixes against the Developer's claims and the project's rules, and settle the Developer's answers until both agree on every finding | Reviewer | `skills/code-review/SKILL.md` |
| Receive Code Review | Answer each open review finding on the task or bug branch: fix it, or show with evidence that it does not hold | Developer | `skills/receive-code-review/SKILL.md` |
| Review Cycle | Drive one work item through Developer → Reviewer cycles, Architect consultation at the review-cycle cap or on ESCALATE, and integration; resume an `in-progress` item on its existing branch | Work Loop | `skills/review-cycle/SKILL.md` |
| Integrate | Test a reviewed task or bug branch that contains `dev-agent`, merge it, and promote completed work; a failure merges nothing | Work Loop | `skills/integrate/SKILL.md` |
| Merge Conflicts | Resolve git merge conflicts while preserving both sides' intent | Developer | `skills/merge-conflicts/SKILL.md` |
| Escalation Review | Analyse blocked work after role self-recovery and issue guidance or escalate to the product owner | Architect | `skills/escalation-review/SKILL.md` |
| New Specification | Create a specification document from the standard template | Planner | `skills/new-spec/SKILL.md` |
| New Task | Create a task in the local tracker from the standard template | Planner | `skills/new-task/SKILL.md` |
| New Bug | Create an evidence-rich `open` bug report in the local tracker from the standard template | Product Owner, Developer, Reviewer | `skills/new-bug/SKILL.md` |
| New ADR | Create an architecture decision record in `<project dir>/decisions/` from the standard template | Architect | `skills/new-adr/SKILL.md` |
| Status Report | Summarize specifications, tasks, bugs and decisions, and run the integration tests on `dev-agent`, for Gate 5, on demand | Product Owner, or the main session when the product owner asks | `skills/status-report/SKILL.md` |
| Setup | Ask the product owner for the four required settings and record them in `.ai-team.toml`, write the project skeleton and, on request, the root `AGENTS.md`; on a re-run, keep the recorded settings and offer each shipped file that differs | Product Owner | `skills/setup/SKILL.md` |

## Processes

| Process | Purpose | Started By | Implementation |
|---|---|---|---|
| Work Loop | One autonomous loop over tasks and bugs: resumes `in-progress` items, then takes the next by priority or severity; Developer → Reviewer → Integration through Review Cycle, with a diagnosis first for a bug; a blocked item waits for the product owner while the loop continues | Product Owner, or the Orchestration at their request | `skills/work-loop/SKILL.md` |
| Development Loop | The work loop limited to tasks | Product Owner after Gate 2 passes | `skills/dev-loop/SKILL.md` |
| Bug-Fix Loop | The work loop limited to bugs | Product Owner when open bugs need resolution | `skills/bug-loop/SKILL.md` |
| Orchestration | Run an increment from approved work to the Gate 5 sign-off: task breakdown and Gate 2 for the named specs or change-requests, the work loop, spec-truth reconciliation and the status report; stops with one summary where only the product owner can decide | Product Owner | `skills/orchestrate/SKILL.md` |

## Gates

The five gates, their evaluators, criteria and failure handling are in [`quality_gates.md`](../processes/quality_gates.md). The procedures that evaluate them are in the Procedures table above.

## Documents and Directories

| Component | Type | Purpose | Location |
|---|---|---|---|
| Specifications | Directory | Feature and system specs | `<project dir>/specs/` |
| Local Tracker | Directory outside version control | Tasks, bugs, and change-requests; lifecycle state is the frontmatter `status` field; one tracker per repository, shared by all worktrees | `[tracker] dir` in `.ai-team.toml`, which the product owner chooses (it has no default) |
| Decision Log | Directory | Architecture decision records | `<project dir>/decisions/` |
| Architecture Documents | Files | How the project is built: architecture, technology stack, protocol stacks, and implementation design; first written in the bootstrap's decision round and kept current by Feature Architecture | `docs/development/architecture.md` and `docs/development/tech_stack.md` by default; the project guidance names their location |
| Root Guidance Files | Files | Project-level command documentation for autonomous agents; `## Test` section is the canonical home for the baseline test command that `integrate`'s Discovery Order finds for `dev-loop` and `integrate` | `AGENTS.md` at the project root; written on request by `/ai-team:setup` from its template in `skills/setup/assets/root/` |
| Project Guidance Files | Files | Artifact directory orientation for agents; always written by `/ai-team:setup` with the project skeleton | `<project dir>/AGENTS.md`; written from `skills/setup/assets/project/` |
| Templates | CLI package assets | Reusable document formats | `cli/src/ai_team/templates/` |
| Process Docs | Directory | Workflow and procedure definitions (spec layer only — not shipped to projects) | `ai-process/processes/` |
| Guidelines | Directory | Standards and checklists (spec layer only — not shipped to projects) | `ai-process/guidelines/` |
| Architecture Docs | Directory | System design documentation (spec layer only — not shipped to projects) | `ai-process/architecture/` |
| Action Procedures | Directory | Automation for document creation and status reporting | `skills/`; every skill can be invoked by the model and by any agent (ADR-004) |
| Plugin | Claude Code plugin | The only source of the agents and skills (`agents/`, `skills/`), loaded as `ai-team:<name>`, including the plugin's own `board`, `changes` and `setup` skills (ADR-006) | `plugin/` |
| Extension | pi package | Brings the same agents and skills to the pi agent, read from `plugin/`, without `board` and `changes`; nothing is shipped for any other agent tool (ADR-006) | `extension/` |

## CLI Command Mapping

Action skills that create or report on project artifacts invoke `ai-team` CLI commands. The table below maps each action skill to the command(s) it calls.

| Skill | CLI Command(s) | Purpose |
|---|---|---|
| `new-spec` | `ai-team spec new` | Create a new specification document |
| `new-system-overview` | `ai-team spec new --overview` | Create the S-000 system overview specification |
| `new-task` | `ai-team task new` | Create a new task in the local tracker |
| `new-bug` | `ai-team bug new` | Create a new bug report in the local tracker |
| `new-adr` | `ai-team adr new` | Create a new architecture decision record in `<project dir>/decisions/` |
| `status-report` | `ai-team status`, `ai-team report` | Generate inline Gate 5 summary and full progress report |
| `change-request` | `ai-team change-request new`, `ai-team change-request set-status` | Create a change-request in the local tracker and record its approval or rejection |

## Interaction Diagram

```
Product Owner ←──→ Planner ──→ Local Tracker ──→ Work Loop ──→ Developer ──→ Reviewer ──→ Integration ──→ Product Owner
   │                  ↑                              │             ↑             │
   │                  ↓                              │             │             │
   │             Architect ←────── escalation ───────┴─────────────┴─────────────┘
   │                  │
   │                  ↓
   │             Decision Log
   │
   └── files a bug ──→ Local Tracker (the same queue)
```
