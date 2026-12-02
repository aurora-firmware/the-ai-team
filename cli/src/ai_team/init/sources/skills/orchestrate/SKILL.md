---
name: orchestrate
description: Runs an increment from approved work to the Gate 5 release sign-off in one go, chaining task breakdown, Gate 2, the work loop over tasks and bugs, spec-truth reconciliation and the status report, and stopping only where the product owner must decide. Use only when the product owner asks to orchestrate the increment or to run it through to the sign-off.
argument-hint: "[spec or change-request IDs] [tasks only] — approved specs or change-requests to break down first, and `tasks only` to leave open bugs alone. With no ID, the run starts from the work already in the tracker."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(using-ai-team), Skill(work-loop), Skill(status-report)
---

# Orchestrate

Carries the work the product owner approved as far as it can go without them.
This skill owns one rule, **keep going**, and the points where the run stops.
The `using-ai-team` routing table and gate preconditions own what comes next at every point; this skill restates none of it.

## Input Requirements

Argument: `$ARGUMENTS`

- **Optional:** the IDs of approved specs or approved change-requests to break down (`S-012 CR-004`). The run plans them first. S-000 is never planned; the bootstrap spec is planned like any other.
- **Optional:** `tasks only`. The run leaves open bugs alone.
- Without an ID, the run plans nothing and starts from the tasks and bugs in the tracker.

The request to run this skill is the product owner's request for each loop it starts, and for the status report.
It is not an approval: Gate 1, a change-request approval, a blocked item's decision and Gate 5 stay with the product owner.

## Procedure

### Step 1: Start

1. Invoke `using-ai-team`. Its routing table and gate preconditions apply to the whole run.
2. For each ID in the argument, run `ai-team show <id> --json`. Stop if one is not `approved`, naming it and the step that approves it.
3. Read the queues: `ai-team list tasks --json` and `ai-team list bugs --json`.

### Step 2: Plan the Named Work

For each ID, in the order given, follow the routing-table rows for a task breakdown: the Planner runs `spec-breakdown`, the Architect runs the skill each hand-back names, and the Planner is resumed with the Architect's report, until the Planner's final response says the tasks are `pending`.
A `Result: ESCALATE` or `BLOCKED` with `Next Owner: Product Owner` ends the planning of that ID: note it for the summary and go on with the next ID.

### Step 3: Run the Work Loop

When a task is `in-progress` or `pending`, or a bug is `in-progress` or `open`, invoke `work-loop`: with no kind for tasks and bugs together, or with `tasks` when the request said `tasks only`.
One run works both kinds, and picks up the bugs it files itself.

When Step 4 sends the run back here, pass `green`: the loop before it verified the integration branch.
A loop that stops because it cannot go on safely ends the run: go to Step 6 with its cause.
Blocked items do not end the run; the loop has already gone past them.

### Step 4: Reconcile the Specs

Only when no task is `pending`, `in-progress` or `blocked`; otherwise go to Step 6.
Follow the routing-table row for a drained queue: the Architect runs `architecture-consistency-review` in completion mode, and the Planner records the reconciliation row or makes the corrections the Architect routes.
When the corrections create follow-up tasks, go back to Step 3.
On `ESCALATE`, go to Step 6.

### Step 5: Report for Gate 5

Invoke `status-report`.

### Step 6: Hand Over to the Product Owner

Return one summary in the chat, with no report file:

- what was planned, completed and resolved this run;
- **decisions waiting**, each as one question with its options: every `blocked` task and bug with the question its escalation report asks, every planning escalation, and the cause of a loop stop;
- when Step 5 ran: the status report (it is given in the chat; a file is written only when the product owner asks), and that the increment is ready for the Gate 5 sign-off, which the product owner gives by seeing it work and merging `{{integration_branch}}` into `{{release_branch}}`;
- the command that continues the run once the decisions are made (`ai-team task unblock`, then `/orchestrate`).

## Commit Conventions

This skill commits nothing itself.
The skills it invokes and the roles it spawns commit as `git-conventions` says.

## Hard Stops (Do Not Continue)

Every stop goes through Step 6.

- A named spec or change-request is not approved.
- A loop stops because it cannot go on safely.
- Reconciliation escalates.
- Work remains that only a product owner decision can release.

## What This Skill Does NOT Do

- Does not approve anything, sign off Gate 5, merge into `{{release_branch}}` or tag a release.
- Does not start `brainstorm`, a spec, a change-request, the system overview or the bootstrap on its own: those start with the product owner.
- Does not answer an escalation or unblock a work item.
- Does not skip a gate precondition, or do a role's work in the main session.
- Does not run while another loop run is in progress.
