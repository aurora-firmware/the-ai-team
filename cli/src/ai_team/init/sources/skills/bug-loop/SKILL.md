---
name: bug-loop
description: Fully autonomous bug-fix loop. Resumes in-progress bugs, then picks open bugs one at a time, creates a dedicated branch from the integration branch, and drives each through diagnosis-first Developer → Reviewer cycles to integration. Goes on past a bug that is blocked for the product owner, and stops when no bug can run. Use only when the product owner asks to run the bug-fix loop.
argument-hint: "[green] [bug-id ...] — optional `green` when the integration branch is known green, and optional space-separated bug IDs (e.g., green B-001 B-003). If no bug is given, processes the full queue."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(review-cycle), Skill(integrate), Skill(new-bug), Skill(git-conventions)
---

# Bug Loop

Processes the bug queue without product owner intervention: it resumes `in-progress` bugs first, then works `open` bugs one at a time.
Each bug is diagnosed before it is fixed, and gets its own branch.
The fix, review and integration run through the `review-cycle` skill.

## Input Requirements

Argument: `$ARGUMENTS`

- **Optional:** one or more bug IDs (`B-001 B-003`). The loop then processes only those bugs.
- Without bug IDs, the loop processes the whole queue.
- **Optional:** the word `green`, or a statement in the request that `{{integration_branch}}` is green. The caller vouches that the suite passes on it; the loop passes that on to each diagnosis (Step 5) as the `review-cycle` Green Base rule describes.

Bugs live in the local tracker, outside version control; their state is the frontmatter `status`.
The loop reads and changes it only through the `ai-team` CLI:

- `ai-team next bugs --json`: the bug to work on next
- `ai-team show <bug-id> --json`: the file `path` and the frontmatter fields (`status`, `severity`, `created`, ...) at the top level
- `ai-team bug start <bug-id> --branch`; `review-cycle` runs `ai-team bug resolve` and `ai-team bug block`

## Procedure

### Step 1: Start

Invoke the `review-cycle` skill.
Its Workspace Hygiene, Green Base, Dispatch Discipline and Reading a Role's Result rules apply to the whole run.
Run the startup hygiene check.

### Step 2: Select the Next Bug

With bug IDs, each listed bug must be `open` or `in-progress`; otherwise stop with "Bug <id> is not an open or in-progress bug. Verify the ID and status."
Select only among the listed bugs.

Without bug IDs, run `ai-team next bugs --json` and act on its `action`:

- `resume` — `item` is an `in-progress` bug. Go to Step 3.
- `claim` — `item` is the `open` bug to start: the highest `severity`, then the oldest. Go to Step 4.
- `null` — nothing is left. Go to Step 7.

Keep `invalid` (files the CLI could not read) for the run summary; an unreadable file never stops the run.
With bug IDs, apply the same order to the listed bugs yourself: an `in-progress` one first, then the `open` one with the highest `severity`, then the oldest `created`.

The loop never picks a `blocked` bug. A bug stopped by escalation stays `blocked`, also when the product owner defers it, until the product owner runs `ai-team bug unblock`; the next run then resumes it.

### Step 3: Resume the Bug

Run `review-cycle` from its Step 1.
A `DIAGNOSE` outcome goes to Step 5; every other outcome goes to Step 6.

### Step 4: Claim the Bug

Run the Workspace Hygiene check, then `ai-team bug start B-NNN --branch`, and read the bug file.
The command sets the bug `in-progress`, creates and checks out `bug/B-NNN-<slug>` from `{{integration_branch}}`, and records `branch` and `base-commit` in the bug's frontmatter. When git refuses, nothing is changed: stop and report the git error (Step 7).

### Step 5: Diagnosis

**Spawn the Developer subagent** (tier: standard) with this prompt:

> "Diagnose the bug in the bug file `<bug-path>` with the debug skill. You are on branch `bug/B-NNN-<slug>`.
> The bug file is in the local tracker, outside version control: do not edit it, and never add it to a commit.
> Return the fix contract (debug) as your Diagnosis Log handoff entry; the loop appends it to the bug file.
> If the bug cannot be reproduced and no evidence-backed fault hypothesis can be formed, return ESCALATE: do not guess.
> <base line>
> Populate every field of the Output Format block, including `Obstacles Encountered`."

The `<base line>` follows the `review-cycle` Green Base rule:

- known green: "The base `<BASE>` is green: <the caller's statement | the integration of <ID>>. Do not run the full suite to establish the base state."
- not known green: "The base `<BASE>` is not known green: run the full suite on it before any diagnostic edit and record the result."

Read the result (`review-cycle`, Reading a Role's Result):

- `ESCALATE` or `BLOCKED`: run `review-cycle` from its Step 7 with the Developer's escalation block, as a diagnosis escalation. A `DIAGNOSE` outcome repeats this step; every other outcome goes to Step 6.
- No Diagnosis Log handoff entry: stop, and report the missing handoff (Step 7).
- Otherwise: append the entry with `ai-team log <bug-id> diagnosis` (the entry text on stdin, or `--file`). It is the fix contract. Run `review-cycle` from its Step 2, then go to Step 6.

### Step 6: Act on the Outcome

| Outcome | Next |
|---|---|
| `DONE` | Step 2 |
| `ESCALATED` | The bug is `blocked` and its file holds the report. Note it for the run summary, then Step 2 |
| `STOPPED` | Step 7, with the cause |

### Step 7: Loop Complete

1. Run the after-point Workspace Hygiene check and restore any changes this run parked.
2. Return a short run summary in the chat, a few lines and no report file:
   - bugs resolved this run, with their merge commits;
   - every `blocked` bug (`ai-team list bugs --state blocked`), whether this run or an earlier one blocked it, with its one-line reason and the question its escalation report asks the product owner; and the bug that stopped the run, with the cause;
   - changes parked or restored and `.gitignore` patterns added by the hygiene check;
   - the next action: for a blocked bug, the product owner's decision and `ai-team bug unblock`; when no bug is open, in-progress or blocked and no task is pending, in-progress or blocked, say that the queue is drained: the main session runs completion reconciliation with the Architect for the specs this work touched, then the product owner runs `/status-report` for Gate 5.

Do not invoke `status-report`: the product owner runs it on demand.

## Commit Conventions

All commits follow the `git-conventions` skill.
The Developer commits on the bug branch.
The loop session commits the hygiene check's `.gitignore` patterns and, running `integrate`, the merge commits.
Bug state, Diagnosis Logs, Work Logs and Review Verdicts live in the tracker and are never committed.

## Hard Stops (Do Not Continue)

Every stop goes through Step 7.

- `review-cycle` returns `STOPPED`.
- The Developer returns no Diagnosis Log handoff entry.

An `ESCALATED` outcome is not a stop: the bug waits `blocked` for the product owner and the loop selects the next bug.

## What This Skill Does NOT Do

- Does not touch `{{release_branch}}`, which is product-owner-only.
- Does not modify specifications or task files, or touch implementation and test files itself.
- Does not mix bugs on one branch.
- Does not patch a bug it cannot reproduce or explain: that bug is escalated.
