---
name: work-loop
description: Fully autonomous loop over the work queue, tasks and bugs together. Resumes in-progress items, then claims the next one by priority or severity on its branch, runs a diagnosis first for a bug, and drives it through Developer and Reviewer cycles to integration. Goes on past an item that is blocked for the product owner, and stops when nothing can run. Use only when the product owner asks to run the loop, or when dev-loop, bug-loop or orchestrate runs it at their request.
argument-hint: "[green] [tasks | bugs] [ID ...] — optional `green` when the integration branch is known green; `tasks` or `bugs` to work one kind only; optional task or bug IDs to work only those (e.g., green T-012, or bugs B-001 B-003). With nothing, processes the whole queue."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(review-cycle), Skill(integrate), Skill(new-bug), Skill(git-conventions)
---

# Work Loop

Processes the work queue without product owner intervention, one work item at a time, through the `review-cycle` skill.
A task and a bug are both work items. They differ in one step: a bug is diagnosed before it is fixed.

## Input Requirements

Argument: `$ARGUMENTS`

- **Optional:** `tasks` or `bugs`. The loop then works only that kind. Without it, the loop works both, and a bug it files during the run is picked up in the same run.
- **Optional:** one or more task or bug IDs, or a work branch (`T-012`, `B-003`, `task/T-012-my-feature`). The loop then processes only those items and stops after them.
- **Optional:** the word `green`, or a statement in the request that `AI_TEAM_INTEGRATION_BRANCH` is green. The caller vouches that the suite passes on it, and the loop skips the baseline run (Step 1). Use it when nothing has changed `AI_TEAM_INTEGRATION_BRANCH` since a run that verified it, such as the previous loop run.

Work items live in the local tracker, outside version control; their state is the frontmatter `status`.
The loop reads and changes it only through the `ai-team` CLI:

- `ai-team next items --json` (or `next tasks`, `next bugs`): the item to work on next
- `ai-team show <id> --json`: the file `path` and the frontmatter fields at the top level
- `ai-team task start <id>` and `ai-team bug start <id>`; `review-cycle` runs the `block` and `resolve` commands

## Procedure

### Step 1: Start

1. Invoke the `review-cycle` skill. Its Workspace Hygiene, Green Base, Dispatch Discipline and Reading a Role's Result rules apply to the whole run. Run the startup hygiene check.
2. **Baseline test guard**, once per run. When the caller stated that `AI_TEAM_INTEGRATION_BRANCH` is green, skip the guard, note in the run summary that the caller vouched for it, and continue: the base is known green (`review-cycle`, Green Base). Otherwise find the project's baseline test command with the Discovery Order of the `integrate` skill, and run it from the repository root:
   - **None documented**, or the documentation says no automated tests exist: stop with `BLOCKED: no automated baseline test command is documented. Provide the command to run, or confirm that this project has no automated baseline test.` If the product owner confirms there is none, record that in the run summary and continue without a baseline run.
   - **Several plausible commands**, none named the baseline: stop with `BLOCKED: multiple plausible baseline test commands are documented. Confirm which command the loop should run before claiming work.`
   - **Fails:** stop with `BLOCKED: baseline test command failed before any work item was claimed. Failing command: <command>. Output summary: <last 20 lines of combined stdout/stderr>.`
   - **Passes:** continue.
3. **Leftover plan branches.** A run that stopped between the review of a plan's last task and the merge leaves a plan branch that is done but not merged, and `ai-team next` treats such a plan as integrated. Before selecting anything, run `git branch --list 'feature/*'`. For each branch, the plan is the leading `S-NNN` or `CR-NNN` of its name after `feature/`: apply the plan-done test of `review-cycle` Step 6 to it, and when the plan is done, integrate the branch as that step does. Leave every other plan branch alone: a plan with a task still to do, or with an unresolved bug, continues through the queue.

### Step 2: Select the Next Item

**With IDs:** run `ai-team show <id> --json` for each. A task must be `pending` or `in-progress`, a bug `open` or `in-progress`; anything else stops the loop with "<id> is not a work item that can run. Check the ID and its current status."
Among the listed items take an `in-progress` one first (Step 3), then the one with the highest `priority` or `severity`, then the oldest `created` (Step 4).

**Without IDs:** run `ai-team next items --json` (`next tasks --json` or `next bugs --json` when the run is limited to one kind) and act on its `action`:

- `resume` — `item` is an `in-progress` work item. Go to Step 3.
- `claim` — `item` is the work item to start: the highest `priority` or `severity`, a bug before a task of the same rank, then the oldest; a task only when it waits for nothing: its `depends-on` tasks are all `completed`, its plan has no `blocked` task, and none of its dependencies is in another plan that is still open. Go to Step 4.
- `null` — nothing can run. Go to Step 7.

`item` holds the item's frontmatter fields and its file `path`; `kind` says whether it is a task or a bug.
For the run summary keep `waiting` (the pending tasks held back, each with the tasks it waits for; a task that depends on a `blocked` task waits with it) and `invalid` (files the CLI could not read, each with its path and the reason).
An unreadable file never stops the run: it is skipped, and it goes to the product owner in the summary like a blocked item.
A `pending` task with no `depends-on` field was created before the field existed: before claiming it, read the task IDs under `## Dependencies` in its file and claim it only when they are all `completed`.

The loop never picks a `blocked` item. It stays `blocked`, also when the product owner defers it, until the product owner runs `ai-team task unblock` or `ai-team bug unblock`; the next run then resumes it.

### Step 3: Resume the Item

Run `review-cycle` from its Step 1.
A `DIAGNOSE` outcome goes to Step 5; every other outcome goes to Step 6.

### Step 4: Claim the Item

Run `ai-team task start <id>` or `ai-team bug start <id>`.
The command sets the item `in-progress`, checks out its branch, and records `branch` and `base-commit` in the item's frontmatter. It picks the branch (`git-conventions`, Branch Model): a task with a plan goes on the plan's `feature/<plan-id>-<slug>`, created from `AI_TEAM_INTEGRATION_BRANCH` when the plan has none; a bug whose task is on a plan branch that still exists goes on that branch; any other item gets `task/<id>-<slug>` or `bug/<id>-<slug>` from `AI_TEAM_INTEGRATION_BRANCH`. Read the branch from the command's result with `ai-team show <id> --json`; never work it out yourself. When git refuses, nothing is changed: stop and report the git error (Step 7).

For a task, run `review-cycle` from its Step 2, then go to Step 6.
For a bug, read the bug file and go to Step 5.

### Step 5: Diagnosis (bugs only)

**Start a fresh Developer** (tier: standard) with this prompt:

> "Diagnose the bug in the bug file `<bug-path>` with the debug skill. You are on branch `<branch>`.
> The bug file is in the local tracker, outside version control: do not edit it, and never add it to a commit.
> Return the fix contract (debug) as your Diagnosis Log handoff entry; the loop appends it to the bug file.
> If the bug cannot be reproduced and no evidence-backed fault hypothesis can be formed, return ESCALATE: do not guess.
> <base line>
> Populate every field of the Output Format block, including `Obstacles Encountered`."

The `<base line>` follows the `review-cycle` Green Base rule:

> "The base `<BASE>` is green: <the caller's statement | the baseline run | the integration of <ID>>. Do not run the full suite to establish the base state."

In a project with no baseline test command: "The project documents no baseline test command: there is no suite to run to establish the base state."

Read the result (`review-cycle`, Reading a Role's Result):

- `ESCALATE` or `BLOCKED`: run `review-cycle` from its Step 7 with the Developer's escalation block, as a diagnosis escalation. A `DIAGNOSE` outcome repeats this step; every other outcome goes to Step 6.
- No Diagnosis Log handoff entry: stop, and report the missing handoff (Step 7).
- Otherwise: append the entry with `ai-team log <bug-id> diagnosis` (the entry text on stdin, or `--file`). It is the fix contract. Run `review-cycle` from its Step 2, then go to Step 6.

### Step 6: Act on the Outcome

| Outcome | Next |
|---|---|
| `DONE` | Step 2 |
| `ESCALATED` | The item is `blocked` and its file holds the report. Note it for the run summary, then Step 2 |
| `STOPPED` | Step 7, with the cause |

After `DONE` or `ESCALATED`, compact this conversation (`using-ai-team`, Roles and Conversations) before Step 2. Keep the run's arguments, why the base is green, the items done, blocked and filed with their merge commits, the `waiting` and `invalid` lists, any parked changes, and that this loop continues at Step 2.

With IDs, go to Step 7 once every listed item has an outcome.

### Step 7: Loop Complete

1. Run the after-point Workspace Hygiene check and restore any changes this run parked.
2. Return a short run summary in the chat, a few lines and no report file:
   - tasks completed and bugs resolved this run, with their merge commits; for an item on a plan branch that is still open, the branch and the tasks it still waits for instead;
   - every `blocked` task and bug (`ai-team list tasks --state blocked`, `ai-team list bugs --state blocked`), whether this run or an earlier one blocked it, with its one-line reason and the question its escalation report asks the product owner; and the item that stopped the run, with the cause;
   - bugs filed this run;
   - files the CLI could not read (`invalid`), each with its path and the reason, and pending tasks still waiting, each with the tasks it waits for;
   - changes parked or restored and `.gitignore` patterns added by the hygiene check;
   - the next action: for a blocked item, the product owner's decision and `ai-team task unblock` or `ai-team bug unblock`; for work of the kind this run left out, the loop for it; when no task is pending, in-progress or blocked and no bug is open, in-progress or blocked, say that the queue is drained: the main session runs completion reconciliation with the Architect for the specs this work touched, then the product owner runs `/ai-team:status-report` for Gate 5.

Do not invoke `status-report`: the product owner runs it on demand, or `orchestrate` does when it started this loop.

## Commit Conventions

All commits follow the `git-conventions` skill.
The Developer commits on the work item branch.
The loop session commits the hygiene check's `.gitignore` patterns and, running `integrate`, the merge commits.
Work item state, Diagnosis Logs, Work Logs and Review Verdicts live in the tracker and are never committed.

## Hard Stops (Do Not Continue)

Every stop goes through Step 7.

- The baseline test guard stops `BLOCKED`.
- `review-cycle` returns `STOPPED`.
- The Developer returns no Diagnosis Log handoff entry.
- Nothing is left that can run.

An `ESCALATED` outcome is not a stop: the item waits `blocked` for the product owner and the loop selects the next one.

## What This Skill Does NOT Do

- Does not touch `AI_TEAM_RELEASE_BRANCH`, which is product-owner-only.
- Does not modify specifications, decisions or task files, or touch implementation and test files itself.
- Does not put work items on one branch, other than the tasks of one plan and the bugs in them, which share the plan's branch one after another.
- Does not patch a bug it cannot reproduce or explain: that bug is escalated.
- Does not run two loop runs at once in one repository.
