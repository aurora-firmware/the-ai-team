# Git Conventions

These rules apply to all AI roles working within any project that uses this framework.
Project-specific commit scopes and any overrides belong in the project's own `AGENTS.md`.

## Branch Model

The integration branch is the branch `[git] integration_branch` in `.ai-team.toml` names, and the release branch, the target of the Gate 5 merge, is the one `[git] release_branch` names.
The product owner chooses both, and `/ai-team:setup` records them; neither has a default.
This document uses `dev-agent` as the example integration branch and `main` as the example release branch.
The agents and skills name the configured branches wherever this document says `dev-agent` or `main`.

| Branch | Purpose | Who touches it |
|---|---|---|
| `main` | Releases: the product owner merges `dev-agent` here and tags the release at each Gate 5 ([product phases](../processes/product_phases.md#how-the-phase-is-known)) | Product owner only — never automated roles |
| `dev-agent` | Integration target, and where planning is recorded | The integration procedure merges task and bug branches here; the Planner commits specs and spec amendments here; the Architect commits ADRs and architecture-document updates here |
| `task/T-NNN-short-description` | Single task implementation branch | Developer only for source, tests, and project artifacts; the Architect also commits ADRs here |
| `bug/B-NNN-short-description` | Single bug diagnosis and fix branch | Developer only for source, tests, and project artifacts; the Architect also commits ADRs here |

**Rules:**
- No automated role ever commits to `main`.
- `dev-agent` receives merge commits from the integration procedure, planning commits from the Planner and the Architect (specs, spec amendments, ADRs, architecture documents), and `chore(gitignore)` commits from the workspace hygiene check. No source code is committed on it directly.
- The Architect commits an ADR on the branch that is checked out, never on `main`: when `main` is checked out it commits nothing and returns `BLOCKED`. An ADR that belongs to planning is committed on `dev-agent`; one decided during an escalation is committed on the work item branch that is checked out.
- Developer always works on a task or bug branch, never on `dev-agent`.
- Before handing a branch off for review, the Developer merges `dev-agent` into it when `dev-agent` is not already an ancestor (`git merge --no-ff dev-agent`, never a rebase) and resolves any conflict on the branch. The Reviewer then reviews the merged result, and the integration merge reproduces that tree.
- Task branches are created when the development loop picks up a task and deleted after successful integration into `dev-agent`.
- Bug branches are created from `dev-agent` when the bug-fix loop picks up a bug, and deleted after successful integration.
- **No branch holds lifecycle state.** Planning has no branch of its own: specs, spec amendments, ADRs and architecture-document updates are committed on `dev-agent` as they are written. What binds is decided by status, never by the branch a file is on ([What Binds](#what-binds)).
- Tasks, bugs, and change-requests live in the local tracker (`ai-team tracker path`), outside version control and outside every branch.
  Their lifecycle state is the frontmatter `status` field. Recording state, Work Logs, Diagnosis Logs, or Review Verdicts never creates a commit and never requires a branch switch.

### What Binds

`dev-agent` may hold planning work the product owner has not approved yet. Nothing reads it as scope:

| Artifact | Does not bind | Binds |
|---|---|---|
| Spec | `draft`, `review`, `withdrawn` | `approved` |
| Amendment to an approved spec | While the spec's frontmatter says `amendment: pending` and its Amendment Log row starts with `Pending:` | Once approved: the field and the word are removed |
| Task | `planned` | `pending`, after Gate 2 |

No task is planned from, and no review holds work to, anything in the left column.
An ADR or architecture-document section the Architect writes for work that is not approved yet names that work's ID and decides only how that work is built; it changes nothing for other work.
While an amendment is pending, the requirements its `Pending:` row names bind as they read at the spec's previous `version`.

Abandoning work is a status, not a branch deletion: the Planner sets a spec to `withdrawn` or a change-request to `rejected`, cancels its `planned` tasks, and hands the ADRs and architecture-document sections written for it to the Architect, who removes or supersedes them.

### Planning Commits

The skill that creates or changes a planning artifact commits it on `dev-agent`:

1. Run the before-point Workspace Hygiene check, then `git checkout dev-agent`.
2. Run the CLI command that allocates the artifact ID, when one is created. All IDs are allocated in one place, so they never collide.
3. Write the artifact and commit it (`docs(specs): add <id> draft`, `docs(architecture): …`). A change-request is created in the tracker and is never committed.

Planning commits hold no source code. They do not run while a loop run is active in the repository.

### Amending an Approved Spec

This covers a spec that completion-mode spec-truth reconciliation finds stale, the product owner's "Revise the spec" escalation decision, spec drift found during development, filling or retiring a [deferred requirement](../processes/product_phases.md#deferred-requirements), the amendments of an approved change-request, and an amendment to another approved spec that a new spec needs (a cross-spec amendment). Follow-up tasks routed by reconciliation go straight into the tracker as `pending`, exempt from Gate 2.

1. The Planner amends the spec on `dev-agent`, bumps its `version` and records the change in its Amendment Log, adding the `Reconciliation record:` row when reconciliation drives the amendment (that row bumps no `version`).
2. An amendment that changes approved scope and does not have the product owner's approval yet is marked pending: `amendment: pending` in the spec's frontmatter, and `Pending:` at the start of its Amendment Log row. This is the case for filling or retiring a deferred requirement, and for a cross-spec amendment until the Gate 1 of the spec that needs it. An amendment the product owner already approved (an approved change-request, an escalation decision) and one that changes no scope (a stale spec brought in line with what was built) carry no marker.
3. The Architect's pass runs on the amended spec. A pending amendment then goes to the product owner at Gate 1; on approval the Planner removes the field and the word and commits `docs(specs): approve <id> amendment`.
4. Tasks the amendment needs are created `planned` and become `pending` after Gate 2, as for any plan.

A `Reconciliation record:` with no spec change is one commit on `dev-agent`.

### Planning Branches from an Earlier Version

Before this rule, planning artifacts sat on `plan/…` branches until Gate 2. A project that still has one finishes it as it was started: the Planner merges it into `dev-agent` with `--no-ff` once its plan passes Gate 2, or the product owner abandons it by deleting it. No new planning branch is opened.

## Commit Message Format

```
<type>(<component>): <description>
```

- **type** — `feat`, `fix`, `test`, `docs`, `chore`
- **component** — architecture area (project-specific; see project `AGENTS.md`)
- **description** — imperative, lowercase, no period, ≤ 72 chars total

The branch name already carries task and role context — do not repeat it in the message.

**Examples:**
```
feat(db): add conversations table migration
fix(ui): correct sidebar active state color
test(api): cover SSE disconnection edge case
docs(specs): add phase2 boardroom role selection
docs(specs): approve S-004
```

## When Each Role Commits

| Role | Commits when | Branch |
|---|---|---|
| **Planner** | Each spec or spec amendment is written, revised or approved | `dev-agent` |
| **Developer** | After each implementation cycle for source, tests, and project artifacts, for the failing test alone in a `tdd` Step 7 recovery, and one merge commit when it merges `dev-agent` into its branch | `task/T-NNN-…` or `bug/B-NNN-…` |
| **Architect** | After producing or amending an ADR | `dev-agent` in planning; the work item branch that is checked out in an escalation; never `main` |
| **Architect** | After updating the architecture documents in feature architecture | `dev-agent` |
| **The loop running `integrate`** | One merge commit per task or bug branch merged into `dev-agent` | `dev-agent` |

## Workspace Hygiene

A dirty working tree must never block a procedure, and no procedure may leave one behind.
Every procedure that switches branches or merges (among them `work-loop`, `integrate`, `spec-breakdown`, and every skill that makes a planning commit) runs the hygiene check:

- **Before** — at startup and before every branch switch.
- **After** — after every merge, and before reporting the procedure complete or stopped.

### Hygiene Check

1. Run `git status --porcelain --untracked-files=all`. Empty output means the tree is clean — continue.
2. Classify each entry and act on it:

| Entry | Action |
|---|---|
| Generated artifact — test or tool caches, coverage output, build output, logs, generated reports, merge leftovers such as `*.orig` | Add the narrowest matching pattern to the repository `.gitignore` and commit it on the current branch: `chore(gitignore): ignore <pattern>`. Never ignore source, test, spec, or decision files. |
| Produced by the current step and inside its scope — for example a spec amendment written by this step | Commit it on the branch the owning rule names. |
| Anything else — unknown untracked files, or tracked changes this step did not make | Park it: `git stash push --include-untracked -m "ai-team: <work-item or procedure> parked at <step>"`. |

3. Re-run step 1. The tree must be clean before continuing.

### Restoring Parked Changes

When the procedure that parked changes ends — on success or on a stop — return to the branch where they were parked and restore them.
If the procedure deleted that branch — `integrate` deletes a merged source branch — restore them on the branch it was merged into, which now contains its history:

1. Find the entry by its message in `git stash list` and run `git stash pop stash@{n}` for that entry only.
2. If the pop conflicts, stop and report. Git keeps the stash entry on conflict; leave it there for the product owner.
3. List every park and restore in the procedure's final report, so the product owner can see what was moved.

### Never

- Never run `git clean`, delete untracked files, or discard changes the current step did not make (`git restore`, `git checkout -- <path>`).
- Never run `git stash drop` or `git stash clear`.
- Never park changes while a merge, rebase, or revert is in progress — finish or abort that operation first.

## Release Tags

Only the product owner tags a release, on `main`, after Gate 5 sign-off.
The tag format is `X.Y.Z` or `vX.Y.Z`; the latest release tag gives the product version, and the version gives the project's phase ([product phases](../processes/product_phases.md#how-the-phase-is-known)).
No automated role creates, moves, or deletes a release tag.

## Hard Rules

- No `--no-verify`. Fix the hook failure instead.
- No `--force` or `--force-with-lease` on shared branches (`dev-agent`, `main`).
- No amending commits that have already been pushed.
- Never commit secrets, `.env` files, or credentials.
- Never commit or merge lifecycle files — tasks, bugs, and change-requests — from an implementation branch or any other branch: they live in the local tracker, outside version control.
- Never discard or delete work the current step did not create — park it as described in Workspace Hygiene.
- No routine forced branch deletion (`git branch -D`) during integration. Use safe deletion (`git branch -d`) only. If `-d` is refused, stop and report instead of forcing deletion.
