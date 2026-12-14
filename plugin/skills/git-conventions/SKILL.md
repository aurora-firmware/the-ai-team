---
name: git-conventions
description: Branch model, planning commits, what binds before approval, commit message format, per-role commit rules, workspace hygiene, and hard git rules for the AI team. Use whenever any role commits, merges, creates or deletes a branch, or finds a dirty working tree.
allowed-tools: Read, Bash
---

# Git Conventions

Project-specific commit scopes and any overrides are in the project's root `AGENTS.md`.

## Branch Model

| Branch | Holds | Created / merged / deleted | Who commits |
|---|---|---|---|
| `AI_TEAM_RELEASE_BRANCH` | Releases: one merge from `AI_TEAM_INTEGRATION_BRANCH` and one release tag per Gate 5 sign-off | — | Product owner only. No automated role ever commits, merges or tags here |
| `AI_TEAM_INTEGRATION_BRANCH` | Integrated work, and the planning record | — | Merge commits of reviewed plan, task and bug branches; planning commits from the Planner and the Architect (specs, spec amendments, ADRs, architecture documents); hygiene `.gitignore` commits. Never direct source code |
| `feature/<plan-id>-<slug>` | All the tasks of one plan (one spec or change-request), built one after another, and the bugs found in them | Created from `AI_TEAM_INTEGRATION_BRANCH` when the loop claims a task of a plan that has no branch. Integrated once, when every task of the plan is `completed` or `cancelled` and every bug naming one of them is `resolved`, then deleted with `git branch -d` | Developer only: source, tests, and project artifacts; the Architect also commits ADRs here |
| `task/T-NNN-<slug>` | One task that belongs to no plan | Created when the loop claims the task, from `AI_TEAM_INTEGRATION_BRANCH`. Deleted with `git branch -d` after it integrates | Developer only: source, tests, and project artifacts; the Architect also commits ADRs here |
| `bug/B-NNN-<slug>` | One bug's diagnosis and fix, unless the bug is in work still on an open plan branch: that bug is fixed on the plan branch | Created when the loop claims the bug, from `AI_TEAM_INTEGRATION_BRANCH`. Deleted with `git branch -d` after it integrates | Developer only: source, tests, and project artifacts; the Architect also commits ADRs here |

Tasks, bugs and change-requests live in the local tracker (`ai-team tracker path`), outside version control and outside every branch.
Their state is the frontmatter `status` field.
Recording state, Work Logs, Diagnosis Logs or Review Verdicts never creates a commit and never needs a branch switch.

`ai-team task start` and `ai-team bug start` pick the branch and check it out; no role names or creates a work branch by hand.
On a plan branch an item's change is the commits from its recorded `base-commit` to the head at handoff, and the item is `completed` or `resolved` when its review passes. A `blocked` task holds its plan: `ai-team next` offers no further task of that plan until it is unblocked, and a task that depends on another plan waits until that plan is done.

The Architect commits an ADR that belongs to planning on `AI_TEAM_INTEGRATION_BRANCH`, and one decided during an escalation on the work item branch that is checked out. It never commits on `AI_TEAM_RELEASE_BRANCH`: when `AI_TEAM_RELEASE_BRANCH` is checked out it commits nothing and returns `BLOCKED`.

## Planning

No branch holds lifecycle state. Planning has no branch of its own: specs, spec amendments, ADRs and architecture-document updates are committed on `AI_TEAM_INTEGRATION_BRANCH` as they are written. What binds is decided by status, never by the branch a file is on.

### What Binds

`AI_TEAM_INTEGRATION_BRANCH` may hold planning work the product owner has not approved yet. Nothing reads it as scope:

| Artifact | Does not bind | Binds |
|---|---|---|
| Spec | `draft`, `review`, `withdrawn` | `approved` |
| Amendment to an approved spec | While the spec's frontmatter says `amendment: pending` and its Amendment Log row starts with `Pending:` | Once approved: the field and the word are removed |
| Task | `planned` | `pending`, after Gate 2 |

Plan no task from, and hold no work in review to, anything in the middle column.
An ADR or architecture-document section the Architect writes for work that is not approved yet names that work's ID and decides only how that work is built; it changes nothing for other work.
While an amendment is pending, the requirements its `Pending:` row names bind as they read at the spec's previous `version` (`git log -p -- <spec path>` shows it).

### Planning Commits

The skill that creates or changes a planning artifact commits it on `AI_TEAM_INTEGRATION_BRANCH`:

1. Run the before-point Hygiene Check, then `git checkout AI_TEAM_INTEGRATION_BRANCH`.
2. Run the CLI command that allocates the artifact ID, when one is created.
3. Write the artifact and commit it. A change-request is created in the tracker and never committed.

Planning commits hold no source code. Do not make one while a loop run has a task or bug branch checked out: finish or stop the run first.

### Amending an Approved Spec

For a spec that spec-truth reconciliation found stale, the product owner's "Revise the spec" escalation decision, drift found during development, filling or retiring a deferred requirement, the amendments of an approved change-request, and an amendment to another approved spec that a new spec needs (a cross-spec amendment). Follow-up tasks routed by reconciliation go straight into the tracker as `pending`, exempt from Gate 2.

1. The Planner amends the spec on `AI_TEAM_INTEGRATION_BRANCH`, bumps its `version` and records the change in its Amendment Log, adding the `Reconciliation record:` row when reconciliation drives the amendment (that row bumps no `version`).
2. Mark the amendment pending when it changes approved scope and the product owner has not approved it yet: add `amendment: pending` to the spec's frontmatter and start its Amendment Log row with `Pending:`. This applies to filling or retiring a deferred requirement, and to a cross-spec amendment until the Gate 1 of the spec that needs it. An amendment the product owner already approved (an approved change-request, an escalation decision) and one that changes no scope (a stale spec brought in line with what was built) carry no marker.
3. The Architect's pass runs on the amended spec. A pending amendment then goes to the product owner at Gate 1. On approval the Planner removes the field and the word and commits `docs(specs): approve <id> amendment`; on rejection the Planner reverts the amendment with a new commit (`git revert`, never a history rewrite).
4. Tasks the amendment needs are created `planned` and become `pending` after Gate 2.

A `Reconciliation record:` with no spec change is one commit on `AI_TEAM_INTEGRATION_BRANCH`.

### Abandoning Planned Work

Abandoning is a status change, never a branch deletion. On the product owner's decision the Planner sets the spec to `withdrawn` (or the change-request to `rejected`), cancels its `planned` tasks (`ai-team task set-status <task-id> cancelled`), and commits: `docs(specs): withdraw <id>`. It then returns `Next Owner: Architect` to remove the architecture-document sections written for that work and to supersede or delete its ADRs.

### Planning Branches from an Earlier Version

Earlier versions kept planning artifacts on `plan/…` branches until Gate 2. If `git branch --list 'plan/*'` shows one, finish it as it was started: merge it into `AI_TEAM_INTEGRATION_BRANCH` with `git merge --no-ff` once its plan passes Gate 2, then `git branch -d` it; or the product owner abandons it by deleting it. Open no new planning branch.

## Commit Message Format

```text
<type>(<component>): <description>
```

- **type** — `feat`, `fix`, `test`, `docs`, `chore`
- **component** — the architecture area (project-specific; see the root `AGENTS.md`)
- **description** — imperative, lowercase, no period, ≤ 72 characters for the whole line

Do not repeat the task or bug ID: the branch name carries it.

```text
feat(db): add conversations table migration
fix(ui): correct sidebar active state color
test(api): cover SSE disconnection edge case
docs(specs): add phase2 boardroom role selection
docs(specs): approve S-004
```

## Syncing a Work Branch

A work branch is synced only when it needs it. One loop works on one item at a time, so `AI_TEAM_INTEGRATION_BRANCH` rarely moves under a work item: only when a planning commit or another integration lands while the item is open. `integrate` detects that and returns the item with a finding. The Developer then brings `AI_TEAM_INTEGRATION_BRANCH` into the branch, so the next review covers the merged result and the integration merge reproduces that tree:

1. When `git merge-base --is-ancestor AI_TEAM_INTEGRATION_BRANCH HEAD` exits 0, the branch is already in sync: do nothing.
2. Otherwise run `git merge --no-ff AI_TEAM_INTEGRATION_BRANCH -m "chore(<kind>): merge AI_TEAM_INTEGRATION_BRANCH into <work-item-id>"`, with `<kind>` `tasks` or `bugs`. Never rebase a work branch.
3. On a conflict, invoke the `merge-conflicts` skill. It concludes the merge or aborts it and returns `ESCALATE`, which the Developer returns as its own escalation.
4. Run the tests of the code the merge touched together with the work item's own Verification commands; the full suite runs at integration.

## When Each Role Commits

| Role | Commits when | Branch |
|---|---|---|
| **Planner** | Each spec or spec amendment is written, revised or approved | `AI_TEAM_INTEGRATION_BRANCH` |
| **Developer** | After each implementation cycle, for the failing test alone in a `tdd` Step 7 recovery, and one merge commit when it syncs its branch (Syncing a Work Branch) | `feature/<plan-id>-…`, `task/T-NNN-…` or `bug/B-NNN-…` |
| **Architect** | After producing or amending an ADR | `AI_TEAM_INTEGRATION_BRANCH` in planning; the work item branch that is checked out in an escalation; never `AI_TEAM_RELEASE_BRANCH` |
| **Architect** | After updating the architecture documents in feature architecture | `AI_TEAM_INTEGRATION_BRANCH` |
| **The loop running `integrate`** | One merge commit per plan, task or bug branch | `AI_TEAM_INTEGRATION_BRANCH` |

## Workspace Hygiene

A dirty working tree must never block a procedure, and no procedure may leave one behind.
Every procedure that switches branches or merges runs the Hygiene Check — among them `work-loop`, `integrate`, `spec-breakdown`, and every skill that makes a planning commit:

- **Before:** at startup, before a merge, and before leaving a branch whose work is not finished.
- **After:** before reporting the procedure complete or stopped.

A checkout that git refuses because of a dirty tree is not a stop: run the check, then retry the checkout once.

### Hygiene Check

1. Run `git status --porcelain --untracked-files=all`. Empty output means the tree is clean: continue.
2. Act on each entry:

| Entry | Action |
|---|---|
| Generated artifact: test or tool caches, coverage output, build output, logs, generated reports, merge leftovers such as `*.orig` | Add the narrowest matching pattern to the repository `.gitignore` and commit it on the current branch as `chore(gitignore): ignore <pattern>`. Never ignore source, test, spec or decision files |
| Produced by the current step and inside its scope, such as a spec amendment this step wrote | Commit it on the branch its owning rule names |
| Anything else: unknown untracked files, or tracked changes this step did not make | Park it: `git stash push --include-untracked -m "ai-team: <work-item or procedure> parked at <step>"` |

3. Re-run step 1. Continue only on a clean tree.

### Restoring Parked Changes

When the procedure that parked changes ends, on success or on a stop, check out the branch where they were parked; if the procedure deleted it (`integrate` deletes a merged source branch), use the branch it was merged into.

1. Find the entry by its message in `git stash list` and run `git stash pop stash@{n}` for that entry only.
2. If the pop conflicts, stop and report. Git keeps the entry on conflict; leave it for the product owner.
3. List every park and restore in the procedure's final report.

### Never

- Never run `git clean`, delete untracked files, or discard changes the current step did not make (`git restore`, `git checkout -- <path>`).
- Never run `git stash drop` or `git stash clear`.
- Never park changes while a merge, rebase or revert is in progress: finish or abort it first.

## Release Tags

Only the product owner tags a release, on `AI_TEAM_RELEASE_BRANCH`, after the Gate 5 release sign-off. The tag format is `X.Y.Z` or `vX.Y.Z`. The latest release tag reachable from `AI_TEAM_RELEASE_BRANCH` gives the product version, and the version gives the phase: no tag or `0.x.y` is the MVP phase, `1.0.0` or later the Evolution phase. `ai-team status --json` reports both, as `product_version` and `phase`.
No automated role creates, moves or deletes a release tag.

## Hard Rules

- No `--no-verify`. Fix the hook failure instead.
- No `--force` or `--force-with-lease` on shared branches (`AI_TEAM_INTEGRATION_BRANCH`, `AI_TEAM_RELEASE_BRANCH`).
- No amending commits that have already been pushed.
- Never commit secrets, `.env` files, or credentials.
- Never commit or merge lifecycle files — tasks, bugs and change-requests — from any branch: they live in the local tracker, outside version control.
- Never discard or delete work the current step did not create; park it as Workspace Hygiene describes.
- No forced branch deletion (`git branch -D`) during integration. Use `git branch -d`; if it is refused, stop and report.
