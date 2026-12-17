---
name: dev-loop
description: Fully autonomous implementation loop that drives tasks through Developer and Reviewer cycles to integration, one task at a time, resuming in-progress tasks before pending ones, and going on past a task that is blocked for the product owner. Use when Gate 2 has passed and pending or resumable tasks are ready for development. Use only when the product owner asks to run the development loop.
argument-hint: "[green] [task-id | task-branch] — optional `green` when the integration branch is known green, and an optional single task to process (e.g., green T-012 or task/T-012-my-feature). If no task is given, processes the full task queue."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(work-loop), Skill(review-cycle), Skill(integrate), Skill(new-bug), Skill(git-conventions)
---

# Dev Loop

The development loop is the work loop limited to tasks.

Argument: `$ARGUMENTS`

Invoke the `work-loop` skill with `tasks`, followed by the argument unchanged (`green`, a task ID or a task branch), and follow it to its run summary.
Bugs the run files stay `open`: the summary names `/ai-team:bug-loop` for them, or `/ai-team:work-loop` to work tasks and bugs in one run.

Everything else — selection, claiming, the review cycle, the stops and the summary — is `work-loop`'s and is not restated here.
