---
name: spec-breakdown
description: Decompose an approved specification into atomic, independent tasks. Use when a spec needs to be broken into executable work units.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, Skill(new-task), Skill(git-conventions)
effort: high
---

# Spec Breakdown

**Ownership boundary:** spec-breakdown owns plan coverage (the full set of tasks covers every requirement of the spec that is not deferred), dependency ordering between tasks, and task boundary decisions (splitting or merging units of work).
Per-task shape rules are owned by the `new-task` skill.
Gate 2 technical readiness is owned by the `spec-breakdown-review` skill.

## Input Requirements

- **Approved work** — the path and ID of the approved specification (Gate 1 passed) or approved change-request.
- **Project structure** — the existing codebase layout to determine file paths.
- **Existing tasks** — current tasks from `ai-team list tasks --json`, to avoid conflicts or duplication.
- **Architecture documents** — the documents the project guidance names for architecture and technology, with the feature architecture of this work.

Every input is a feature spec, the bootstrap spec or a change-request. S-000 is never an input.

## Procedure

This skill ends when the tasks are written. Gate 2 and the activation of the plan follow it, and its caller runs them (`using-ai-team`). The Planner starts no other role.

### Step 0: Check the Input

**S-000.** S-000 is a reference and has no task plan. If the request asks to plan from S-000, refuse: name the feature specs and the bootstrap spec (listed by `ai-team list specs`) as the input, and for a project with no bootstrap spec point to `new-system-overview`, After Gate 1.

**The bootstrap spec.** It is decomposed like any spec, with these additions:
- Check each requirement against the repository first, and plan no task for one that is already true; state the evidence in the final response, for Gate 2. In a project with existing code this usually leaves only what is missing.
- The technology answers are already recorded: the Architect wrote them to the technology and architecture documents in the decision round. No task decides a technology.
- The tasks produce the environment record and the remote access check, the build and the baseline test command (recorded as `[test] baseline` in `.ai-team.toml`), the coding guidelines (by default `docs/development/coding_guidelines.md`), the documents still missing, the project guidance with the common rules and the build, test, lint and run commands, and the README description written from S-000. When the project's rules say where such documents go, those rules win, and a task records the location in the project guidance.
- In the MVP phase, leave out the infrastructure components S-000 marks `In MVP: no`.

**Status and branch.** The input must bind (**What Binds** in `git-conventions`): a spec with `status: approved` and no `amendment: pending`, or a change-request with `status: approved`. Refuse anything else and name what is missing.
Run the before-point Workspace Hygiene check from `git-conventions` and `git checkout AI_TEAM_INTEGRATION_BRANCH`: spec amendments are committed there, and the tasks go to the tracker. A project that still has a `plan/<id>-…` branch from an earlier version works on that branch instead, and the branch is merged once Gate 2 passes (**Planning Branches from an Earlier Version** in `git-conventions`).

**Change-request amendments.** For a change-request, apply each amendment its Possible Spec Amendments section proposes: edit the spec, bump its minor `version`, add an Amendment Log row that names the change-request, quotes its approved statement of the change (the change-request file is in the tracker, outside version control, so the row is the versioned record of what the product owner approved), and lists the REQ/AC identifiers added, changed or retired, and commit (`docs(specs): amend <spec-id> for <cr-id>`). The product owner's approval covered the proposed amendments, not the wording you wrote: write nothing the change-request does not state. Gate 2 (Step 6) checks the written amendments against it, so no separate review follows.

### Step 0a: Check the Feature Architecture

The Architect decided the feature architecture in its pass before Gate 1: the architecture documents name how this spec or change-request is built.
When they do, continue to Step 1.

When they do not (work approved before that pass existed), stop and return `Result: BLOCKED` with `Next Owner: Architect`, naming the spec or change-request that has no feature architecture.

### Step 1: Identify Components

Read the specification and the architecture documents, and list the units of work: each produces one outcome that can be verified on its own. You decide their size (`new-task`, Sized): the whole spec or change-request as one unit, one unit per vertical slice, or smaller units where a reason to split holds. Start from one unit and split only for such a reason.
A deferred requirement (heading ending in ` (deferred)`) gets no unit of work.

**Vertical slices.** Plan working paths through the components, not one component layer after another: each unit, or a short chain of dependent units, ends with behaviour a user or a test can exercise end to end. When the plan's tasks are complete, the product runs and every journey the spec's specified requirements serve can be demonstrated on `AI_TEAM_INTEGRATION_BRANCH`, by its tests or a demonstration task.
In the MVP phase, when nothing runs yet, the first slice is the walking skeleton: the thinnest path through the MVP components that completes one MVP use case.
A task that builds one side of a seam the architecture documents record keeps to that seam's interface; no other task relies on what sits behind it, and no task relies on a deferred decision.
Tasks follow the architecture documents and the ADRs. A task never chooses a technology or a design the architecture has not decided; a gap found while planning goes back to the Architect through Step 0a.

### Step 2: Define Dependencies

For each unit, determine what must exist before it can start: if one unit reads a file another creates, it depends on it.
Maximize independence — units that touch different files should not depend on each other. Where two units would create the same file, one creates it and the other modifies it, with a dependency.

### Step 3: Write Task Files

For each unit, invoke `new-task` with every input it lists, filled from the plan:
- `title` (starting with a verb: Implement, Add, Create, Fix), `priority`, `tier` (by `new-task`'s Sized rule), `assigned-role` (the intended owner, or `unassigned`), `description`, `source-requirements`, `acceptance-criteria` and `interfaces`;
- `dependencies` from Step 2, and `files-to-touch` where `new-task`'s Files only where needed rule asks for them;
- `verification`, with each criterion's method chosen by `new-task`'s rule for choosing the method and, for a test, its scope, as the feature architecture confirmed them;
- `spec`: the ID of the spec or change-request whose requirements the task implements. A task that implements an amendment this plan makes to another approved spec carries that other spec's ID;
- `plan`: the ID of the spec or change-request being decomposed, for every task;
- `status`: `planned`.

The plan adds these rules to the inputs:
- **Regeneration** — a task regenerates the generated files its own change affects and lists them in `files-to-touch`. A plan never ends with a separate "regenerate everything" task.
- **Command reference** — a task that changes a command's arguments, options or help text lists the project's generated command reference, named in its guidance, in `files-to-touch`.
- **Criteria, not copies** — a task's acceptance criteria are the spec's criteria it covers. A criterion one task proves is not proven again by the next; a later task that relies on it names the task that proves it.
- **The project's own tests** — a criterion whose Verification names the project's own tests gets no task.
- **Not repeatable** — an approved criterion that cannot be verified by a loop test, an inspection or a demonstration gets no task that works around it (no wall-clock test, no sleep). Name it in the final response; Gate 2 takes it to the product owner.
- **Documentation and tests** — when the spec changes user-facing behavior, commands, templates, guides, or workflow expectations, the documentation and test updates are tasks or acceptance criteria of this plan, not prerequisites. When none are needed, add no placeholder task.

Never invent product behavior during decomposition; unresolved behavior goes back to the product owner.

### Step 4: Validate the Plan

- **Coverage:** map every feature-spec REQ and AC that is not deferred, and not verified by the project's own tests, to at least one task and its verification; use section-based coverage for change-requests. For the bootstrap spec, a requirement that is already true needs no task (Step 0).
- **Running product:** when every task is complete, the journeys the specified requirements serve can be demonstrated.
- **Isolation:** if two tasks modify the same file, list it in both and add a dependency between them, in the `depends-on` frontmatter field (`ai-team task new --depends-on`): the loop reads only that field.
- **Size:** every split has a reason `new-task`'s Sized rule names. Merge tasks that have none, and tasks too small to be worth a review cycle each.

### Step 5: Place Tasks

The tasks are `planned` in the tracker, outside version control: there is nothing to commit, and `/ai-team:dev-loop` ignores them until the plan is activated after Gate 2.

### Step 6: Return the Plan

Run `ai-team list tasks --state planned --plan <spec-or-cr-id> --json` and collect the absolute `path` of each task; the tracker is outside the repository, so Gate 2 needs these paths.
Return them as the final response. The tasks stay `planned`: never run `ai-team plan activate`, which belongs to the caller after Gate 2 returns `PASS`.

## Corrections After Gate 2

When you are called with a Gate 2 report whose `Result` is `FAIL`, make the Planner corrections it lists in the task files. For an architecture gap, revise the task to follow the decision the Architect has recorded since. Then return the plan as in Step 6.
A `BLOCKED` report names a missing input: supply it and return the plan again.

## Escalation

This skill raises no escalation of its own.

## Output Format

- **Final response:** `Result: PASS` with `Next Owner: Architect`, and each planned task as `<task-id>: <absolute path>`, with the ID and path of the approved work. For the bootstrap spec, also the requirements already true and the evidence. Or `Result: BLOCKED` with what is missing.

## Quality Criteria

- Every task passes `new-task`'s Task Quality Rules.
- No two tasks modify the same file without an explicit dependency between them, and each such file is listed in both.
- The full set of tasks covers every requirement of the specification that is not deferred (for the bootstrap spec, every requirement that is not yet true).
- The plan is built from vertical slices, and the product runs when it completes.
