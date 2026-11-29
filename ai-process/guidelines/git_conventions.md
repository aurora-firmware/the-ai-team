# Git Conventions

These rules apply to all AI roles working within any project that uses this framework.
Project-specific commit scopes and any overrides belong in the project's own `AGENTS.md`.

## Branch Model

`dev-agent` is the default integration branch. A project can use another name with `[git] integration_branch` in `.ai-team.toml` (or `ai-team init --integration-branch`); the generated skills and agents then name that branch wherever this document says `dev-agent`. Likewise `main` is the default release branch, the target of the Gate 5 merge; `[git] release_branch` (or `ai-team init --release-branch`) names another.

| Branch | Purpose | Who touches it |
|---|---|---|
| `main` | Releases: the product owner merges `dev-agent` here and tags the release at each Gate 5 ([product phases](../processes/product_phases.md#how-the-phase-is-known)) | Product owner only — never automated roles |
| `dev-agent` | Integration target | The integration procedure merges task and bug branches here; the Planner merges planning branches here after Gate 2, or at the exceptions listed below; the Architect commits ADRs here |
| `plan/S-NNN-short-description` or `plan/CR-NNN-short-description` | Planning branch for one spec or change-request: the spec, spec amendments, and the architecture-document updates from its feature architecture. Also the [amendment planning branch](#amendment-planning-branch) for an approved spec amended after Gate 2 | Planner and Architect only — no source code |
| `task/T-NNN-short-description` | Single task implementation branch | Developer only for source, tests, and project artifacts; the Architect also commits ADRs here |
| `bug/B-NNN-short-description` | Single bug diagnosis and fix branch | Developer only for source, tests, and project artifacts; the Architect also commits ADRs here |

**Rules:**
- No automated role ever commits to `main`.
- `dev-agent` receives merge commits from the integration procedure and planning-branch merges, ADR commits from the Architect, and `chore(gitignore)` commits from the workspace hygiene check (no direct source code).
- The Architect commits an ADR on the branch that is checked out, never on `main`: when `main` is checked out it commits nothing and returns `BLOCKED`. ADR IDs are allocated from the files on the current branch, so ADRs created on two open branches can share an ID. No procedure checks for this; the review of the merge catches it, and the Architect renumbers the later ADR.
- Developer always works on a task or bug branch, never on `dev-agent`.
- Before handing a branch off for review, the Developer merges `dev-agent` into it when `dev-agent` is not already an ancestor (`git merge --no-ff dev-agent`, never a rebase) and resolves any conflict on the branch. The Reviewer then reviews the merged result, and the integration merge reproduces that tree.
- Task branches are created when the development loop picks up a task and deleted after successful integration into `dev-agent`.
- Bug branches are created from `dev-agent` when the bug-fix loop picks up a bug, and deleted after successful integration.
- Planning branches are created from `dev-agent` when a spec or change-request is created. Every planning artifact for that work is committed there, never directly on `dev-agent`.
  The Planner merges the planning branch into `dev-agent` with `--no-ff` only after Gate 2 passes, then deletes it with `git branch -d`. There are two exceptions:
  - S-000, whose own planning branch does not wait for Gate 2 (only its bootstrap task plan does): its planning branch merges into dev-agent with `--no-ff` after Gate 1, once S-000 is `approved`.
  - An [amendment planning branch](#amendment-planning-branch) that creates no tasks merges once the Architect's consistency review passes (and the product owner's Gate 1 approval, when it retires a deferred requirement), or once its row is committed when it carries only a reconciliation record.
  `dev-agent` therefore never carries a spec amendment without the task plan that implements it (cross-spec amendments follow the [Gate 1 rule](../processes/quality_gates.md#cross-spec-amendments)), except for those two exceptions. Abandoning a spec or change-request means the product owner deletes its planning branch.
- Tasks, bugs, and change-requests live in the local tracker (`ai-team tracker path`), outside version control and outside every branch.
  Their lifecycle state is the frontmatter `status` field. Recording state, Work Logs, Diagnosis Logs, or Review Verdicts never creates a commit and never requires a branch switch.

### Opening a Planning Branch

The skill that creates a spec or change-request opens its planning branch:

1. Run the before-point Workspace Hygiene check, then `git checkout dev-agent`.
2. Run `git branch --list 'plan/*'`. Spec IDs are allocated from the files on the current branch, so two open planning branches can allocate the same spec ID.
   Task and change-request IDs come from the shared tracker and never collide.
   If another planning branch is open and this one will create a spec, stop and ask the product owner whether to merge or abandon the other branch first, or to continue and renumber at merge time.
3. Run the CLI command that allocates the artifact ID.
4. Run `git checkout -b plan/<id>-<slug>`. A new spec file is untracked and carries over; commit it there. A change-request is created in the tracker and is never committed.

When an approved spec already on `dev-agent` needs a breakdown and has no planning branch, open one the same way and skip step 3.

### Amendment Planning Branch

An approved spec amended after its planning branch merged gets a new planning branch. This covers a spec that completion-mode spec-truth reconciliation finds stale, the product owner's "Revise the spec" escalation decision, spec drift found during development, and filling or retiring a [deferred requirement](../processes/product_phases.md#deferred-requirements). Follow-up tasks routed by reconciliation never need one: they go straight into the tracker as `pending`, exempt from Gate 2.

1. The Planner opens `plan/S-NNN-<slug>` for the amended spec, or `plan/CR-NNN-<slug>` when an approved change-request drives the amendment, as in [Opening a Planning Branch](#opening-a-planning-branch), skipping step 3.
2. The Planner amends the spec, bumps its `version`, records the change in its Amendment Log, adds the `Reconciliation record:` row when reconciliation drives the amendment (that row bumps no `version`), and commits on the branch.
3. The Architect runs the architecture consistency review on the amended spec.
   An amendment that fills or retires a deferred requirement then goes to the product owner for Gate 1 approval, as any spec does.
4. On PASS (and Gate 1 approval when step 3 requires it), the Planner merges the branch into `dev-agent` with `--no-ff` and deletes it with `git branch -d`, never waiting for follow-up tasks or a reconciliation re-run. If the amendment creates tasks, they are created `planned` and the merge waits for Gate 2, as for any planning branch.

A `Reconciliation record:` with no spec change goes in the spec's Amendment Log on its own amendment planning branch, which the Planner merges as soon as the row is committed.

### Cross-Spec Amendments on a Planning Branch

When a planning branch amends an approved spec other than its own, the Planner bumps that spec's `version`, adds its Amendment Log entry on the branch, and lists the amendment (spec, changed requirements, new `version`) for the product owner to approve with the branch's own spec at Gate 1 ([Cross-spec amendments](../processes/quality_gates.md#cross-spec-amendments)). The amendment reaches `dev-agent` only with the branch's merge.

### Merging a Planning Branch

The Planner merges with `git checkout dev-agent`, `git merge --no-ff plan/<id>-<slug>` (message `chore(plan): merge <id> <short description>`), then `git branch -d plan/<id>-<slug>`, at the points the [Branch Model](#branch-model) rules name.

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
chore(plan): merge S-004 billing export
```

## When Each Role Commits

| Role | Commits when | Branch |
|---|---|---|
| **Planner** | Each spec or spec amendment is finalized | `plan/…` |
| **Planner** | One merge commit per planning branch after Gate 2 passes (or at the exceptions in [Branch Model](#branch-model): S-000 and amendment planning branches that create no tasks) | `dev-agent` |
| **Developer** | After each implementation cycle for source, tests, and project artifacts, for the failing test alone in a `tdd` Step 7 recovery, and one merge commit when it merges `dev-agent` into its branch | `task/T-NNN-…` or `bug/B-NNN-…` |
| **Architect** | After producing or amending an ADR | The branch that is checked out, never `main` |
| **Architect** | After updating the architecture documents in feature architecture | `plan/…` |
| **The loop running `integrate`** | One merge commit per task or bug branch merged into `dev-agent` | `dev-agent` |

## Workspace Hygiene

A dirty working tree must never block a procedure, and no procedure may leave one behind.
Every procedure that switches branches or merges (among them `dev-loop`, `bug-loop`, `integrate`, `spec-breakdown`, and every skill that opens a planning branch) runs the hygiene check:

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
The tag format is `vX.Y.Z` unless the project guidance names another; the latest release tag gives the product version, and the version gives the project's phase ([product phases](../processes/product_phases.md#how-the-phase-is-known)).
No automated role creates, moves, or deletes a release tag.

## Hard Rules

- No `--no-verify`. Fix the hook failure instead.
- No `--force` or `--force-with-lease` on shared branches (`dev-agent`, `main`).
- No amending commits that have already been pushed.
- Never commit secrets, `.env` files, or credentials.
- Never commit or merge lifecycle files — tasks, bugs, and change-requests — from an implementation branch or any other branch: they live in the local tracker, outside version control.
- Never discard or delete work the current step did not create — park it as described in Workspace Hygiene.
- No routine forced branch deletion (`git branch -D`) during integration. Use safe deletion (`git branch -d`) only. If `-d` is refused, stop and report instead of forcing deletion.
