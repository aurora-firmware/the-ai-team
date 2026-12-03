---
name: bug-loop
description: Fully autonomous bug-fix loop. Resumes in-progress bugs, then picks open bugs one at a time, creates a dedicated branch from the integration branch, and drives each through diagnosis-first Developer → Reviewer cycles to integration. Goes on past a bug that is blocked for the product owner, and stops when no bug can run. Use only when the product owner asks to run the bug-fix loop.
argument-hint: "[green] [bug-id ...] — optional `green` when the integration branch is known green, and optional space-separated bug IDs (e.g., green B-001 B-003). If no bug is given, processes the full bug queue."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, Skill(work-loop), Skill(review-cycle), Skill(integrate), Skill(new-bug), Skill(git-conventions)
---

# Bug Loop

The bug-fix loop is the work loop limited to bugs.

Argument: `$ARGUMENTS`

Invoke the `work-loop` skill with `bugs`, followed by the argument unchanged (`green` and any bug IDs), and follow it to its run summary.

Everything else — selection by severity, claiming, the diagnosis before any fix, the review cycle, the stops and the summary — is `work-loop`'s and is not restated here.
