---
name: status-report
description: Generate a project status report on demand for the Gate 5 release sign-off by scanning specs, tasks, bugs and decisions, and running the test suite on the integration branch. Use when the product owner asks for project status or release sign-off context.
allowed-tools: Read, Glob, Grep, Write, Bash, Skill(git-conventions)
---

# Status Report

The development and bug-fix loops never invoke this skill; they end with a short run summary.

## Input Requirements

- **The `ai-team` CLI:** `ai-team status` and `ai-team report`.
- **Project state:** specs in `{{project_dir}}/specs/`, ADRs in `{{project_dir}}/decisions/`; tasks, bugs and change-requests in the local tracker.

## Procedure

### Step 1: Print the Summary

Run `ai-team status` from the repository root.
Its output is the inline summary: counts of specs, tasks by status, bugs by status (including `Blocked bugs`) and ADRs; the in-progress tasks; the blocked tasks and bugs with their reasons; and the critical and high unresolved bugs.
Use it as printed. `ai-team status --json` gives the same data (`blocked_tasks`, `blocked_bugs`, …) when you need to reason over it.

If the command cannot run, collect the same data and present it in the CLI's format:

- tasks and bugs by status from `ai-team list tasks --json` and `ai-team list bugs --json`: tasks `planned`, `pending`, `in-progress`, `completed`, `blocked`, `cancelled`; bugs `open`, `in-progress`, `blocked`, `resolved`;
- specs and ADRs counted from their folders, excluding templates and `.gitkeep`;
- the blocking reason of each blocked task or bug from its Work Log.

```markdown
## Status Report

### Summary
- Active specs: N
- Planned tasks: N
- Pending tasks: N
- In progress: N
- Completed: N
- Blocked: N
- Cancelled tasks: N
- Open bugs: N
- Bugs in progress: N
- Blocked bugs: N
- Resolved bugs: N
- ADRs: N

### In Progress
[ID — title (assigned role), or "none"]

### Blocked
[blocked tasks and bugs: ID — title: blocking reason, or "none"]

### Unresolved Critical/High Bugs
[unresolved bugs: ID — title (severity), or "none"]
```

### Step 1a: State the Release, Phase and Deferred Requirements

Read the latest release tag reachable from `{{release_branch}}` (`git describe --tags --abbrev=0 {{release_branch}}`, in the tag format the project guidance names, default `vX.Y.Z`). Append `Release: <tag, or "none"> — <MVP | Evolution> phase` after the summary: no tag or `0.x.y` is the MVP phase, `1.0.0` or later the Evolution phase (`ai-process/processes/product_phases.md`).
Then list the open deferred requirements: every requirement heading ending in ` (deferred)` in an approved spec, as `<spec ID> <REQ ID> — <intent>`, or `Open deferred requirements: none`.

### Step 2: Run the Integration Tests

Gate 5 needs the test suite green on `{{integration_branch}}` as it stands now.
Find the project's baseline command with the Discovery Order of the `integrate` skill, check out `{{integration_branch}}` (Workspace Hygiene of `git-conventions` first), run the command from the repository root, and return to the branch you started on.
Append `Integration tests: <command> on <short sha> — <passed | failed: failing tests>` after the summary. When no command is documented, write `Integration tests: no automated command documented`.

### Step 3: Check Completion Reconciliation

When no task is `pending`, `in-progress` or `blocked` (cancelled tasks are allowed), check that the Architect's completion reconciliation (`architecture-consistency-review` in completion mode) has run for each approved spec the work touched, S-000 excluded.
Read the dated `spec-truth reconciliation` line in the spec's Amendment Log, or in the change-request file for change-request work.
Gate 5 needs a `PASS`, or every routed correction done: an applied spec amendment, or a follow-up task completed and re-reviewed.
Append the reconciliation state after the summary.

### Step 3a: Check the MVP Exit (1.0.0 Only)

When the product owner says the next release is `1.0.0`, check each MVP exit criterion in `ai-process/processes/quality_gates.md` (MVP Exit Criteria) and append each with its state and evidence: the `MVP` use cases of S-000 and which journeys the product owner still has to see; the open deferred requirements of components the MVP needs; every ADR that still has a `**Provisional:**` line; reconciliation of every approved spec; the seams and deferred decisions in the architecture documents; and known shortcuts not yet filed.

### Step 4: Recommend Actions

When there are blocked tasks or bugs, critical or high unresolved bugs, failing integration tests, a reconciliation that has not passed, or an unmet MVP exit criterion, append a `Recommended Actions` section with the next step for each.

### Step 5: Write the Report File (Only When Asked)

Only when the product owner asks for a file, run `ai-team report`.
It writes `{{project_dir}}/docs/reports/progress-report-<today>.md`, which the scaffolded `.gitignore` ignores. Fill its Release, Open Deferred Requirements and, for `1.0.0`, MVP Exit Criteria sections from Steps 1a and 3a; delete the MVP Exit Criteria section otherwise.
Tell the product owner the path, and commit the file only if they ask.

## Output Format

- **Inline summary:** the `ai-team status` output, then the release and phase line, the open deferred requirements, the integration test line, the reconciliation state, the MVP exit state for `1.0.0`, and any `Recommended Actions`.
- **Report file:** only when the product owner asked for one.

## Quality Criteria

- Critical and high unresolved bugs are listed, and every blocked task and bug has its reason when one is recorded.
- The sign-off integration test run is stated, or marked as not documented.
- When the queue is drained, the reconciliation state is stated.
- The open deferred requirements are listed.
- The report gives the product owner enough context for the Gate 5 release sign-off, a status sign-off rather than a code review. After sign-off the product owner, not this skill, merges `{{integration_branch}}` into `{{release_branch}}` and tags the release (`git-conventions`, Release Tags).
