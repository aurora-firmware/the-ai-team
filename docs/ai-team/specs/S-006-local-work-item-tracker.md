---
title: Local Work-Item Tracker
version: '0.17'
status: approved  # draft | review | approved | superseded
created: '2026-10-15'
author: planner
id: S-006
---

# Local Work-Item Tracker

## Purpose

This spec covers the work-item tracking of the S-000 **CLI** component. Task and bug
lifecycle state lived inside the project repository: each state was a folder, every
state change a file move, and every move, Work Log and Review Verdict a commit on
`dev-agent`, so one task cost about four lifecycle commits and six to eight branch
switches on top of the work, and task-regression bugs needed their content relayed by
hand. Tasks, bugs and change-requests now live in a local tracker folder outside
version control, configured in `.ai-team.toml`, with the frontmatter `status` field as
the only lifecycle state, while specs and ADRs stay in the repository. Recording any
lifecycle change produces no commit, and only claiming an item checks out a branch, so
the only commits a task produces are its implementation commits and the merge commit of
its branch. Because `new`, `list`
and `show` are shared by every artifact kind, this spec also owns the `--json` object
shape of those commands for every kind, specs and ADRs included (REQ-017).

This is phase 1 of moving task tracking out of the repository. Phase 2 (an external
GitHub backend) is excluded below and depends on the CLI seam this spec creates.

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| Development and bug loops (agents) | Claim, log, review and complete work items without lifecycle commits; only the claim checks out a branch | P1 | Every state change is an `ai-team` command; Work Logs and verdicts are appended to the tracker file from any branch | REQ-003, REQ-004, REQ-007, REQ-008, REQ-017 |
| Planner | Create a task plan that the development loop cannot pick up before Gate 2 | P1 | Planned tasks stay out of the `pending` queue until set to `pending`, and the plan selects every task its breakdown introduced, whatever spec the task implements | REQ-005, REQ-014, REQ-016 |
| Planner taking a small change | Record it as a change-request instead of a full spec | P1 | `ai-team change-request new` creates a pending change-request in the tracker from the bundled template | REQ-015 |
| Developer or Reviewer in a separate worktree | See the same work items as the loop in the main checkout | P1 | Every worktree resolves the same tracker folder | REQ-001, REQ-002 |
| Product owner setting up a project | Get a working tracker from the folder they chose | P1 | `/ai-team:setup` records `[tracker] dir` and its ignore rule (S-011), and the first write creates the folder | REQ-001 |
| Product owner checking progress | See the state of the work | P2 | `list`, `show`, `status`, `report` and `validate` read state from the tracker | REQ-007, REQ-010 |

## Exclusions

- **GitHub or any other remote tracker backend.** Deferred to phase 2. This spec provides the `ai-team` commands through which the skills reach tracker data, so that a later backend changes only the CLI.
- **Moving specs, ADRs, or docs.** They are design documents that belong next to the code and stay in the project directory under version control. Spec amendments and ADRs raised by a change-request are committed on the integration branch.
- **Sharing the tracker across machines or collaborators.** The tracker is local to one working copy. Making the tracker folder its own repository, or syncing it, is left to the product owner.
- **History of task, bug, and change-request files.** Git history no longer records them or their lifecycle changes. The Work Log and Review Verdict entries inside each file remain the record.
- **Changing the Work Log, Diagnosis Log, or Review Verdict formats.** Only where they are written changes, not what they contain.
- **Shared ID allocation for specs and ADRs.** Task, bug, and change-request IDs come from the single tracker folder and stop colliding across planning branches; spec and ADR IDs keep today's allocation from the files on the current branch.
- **Migrating legacy work items.** Work items a project kept in its project directory before this spec are not migrated: there is no migration command, no migration procedure and no legacy warning. The framework carries no backward compatibility before 1.0.0.

## Alternatives Considered

- **Keeping lifecycle folders in the repository.** Rejected: every state change is a
  file move and a commit on `dev-agent`, which costs about four lifecycle commits and
  six to eight branch switches per task (Purpose).
- **Resolving a relative tracker path against the git top level.** Rejected in the
  PR #32 review: a project in a repository subfolder would lose its tracker from beside
  its configuration. Relative paths resolve against the `.ai-team.toml` folder in the
  main working tree instead.
- **A migration command, or a documented migration procedure with a legacy
  warning.** Rejected: the framework carries no backward compatibility before 1.0.0,
  so legacy work-item folders are neither migrated nor reported (see Exclusions).

## Interfaces

**Exposed — tracker folder layout (REQ-003).** **Contract:**

| Path under the tracker | Holds | Allowed `status` values |
|---|---|---|
| `tasks/T-NNN-<slug>.md` | Tasks | `planned`, `pending`, `in-progress`, `blocked`, `completed`, `cancelled` |
| `bugs/B-NNN-<slug>.md` | Bugs | `open`, `in-progress`, `blocked`, `resolved` |
| `change-requests/CR-NNN-<slug>.md` | Change-requests | `pending`, `approved`, `rejected` |
| `review-packages/<id>.md` | Loop scratch files, not work items | — |

**Exposed — commands (REQ-002, REQ-004, REQ-007).**
- `ai-team tracker path` prints the resolved absolute tracker folder.
- `ai-team task set-status` and
  `ai-team change-request set-status <id> <status>` set any allowed status; for tasks,
  `--reason` records why. A bug changes status through its named transitions only. The
  named transitions are `task start`, `block`,
  `unblock`, `complete` and `bug start`, `block`, `unblock`, `resolve`. `task start`
  and `bug start` claim the item: they also check out its branch (REQ-018) and need
  `[git] integration_branch`. For tasks and
  bugs alike, `block <id> --reason <text>` sets `blocked` from any status, records
  the reason in the Work Log and records the previous status in a `blocked_from`
  frontmatter field; `unblock <id>` sets a `blocked` item back to that status (to
  `in-progress` when none is recorded) and removes the field, and succeeds without
  change on an item that is not `blocked`.
- `ai-team list tasks|bugs|change-requests --state <s>` filters on the `status` field.
  `list tasks` also filters by `--plan <id>` (REQ-016).
- `ai-team task new --plan <id>` records the spec or change-request whose breakdown
  introduced the task (REQ-016), and `--tier <cheap|standard|top>` records the model
  tier of the task (REQ-018).
- `ai-team show <id>` finds a work item in the tracker.
- A command that cannot find an ID reports the tracker folder it searched and exits
  non-zero.

**Exposed — JSON objects (REQ-017).** **Contract:** with `--json`, `list
tasks|bugs|change-requests|specs` prints a JSON array of objects, and `show <id>`
and `task|bug|change-request|spec|adr new` each print one object. An object is flat:
every frontmatter field of the artifact at the top level under its frontmatter key
(the lifecycle state under `status`), plus `path`, the artifact's absolute file path.
`show` adds `body`, the file text after the frontmatter. No object holds a `state` or
`frontmatter` key.

**Exposed — `ai-team change-request new <title>` (REQ-015).** Creates
`<tracker>/change-requests/CR-NNN-<slug>.md` from the bundled change-request template
with status `pending` and today's date, prints the absolute path (or, with `--json`,
the change-request's JSON object, REQ-017), and refuses to overwrite an existing file.

**Consumed.**
- `.ai-team.toml`: `[tracker] dir` and `[project] dir`.
- git, to find the main working tree or bare repository of a worktree.

## Workflow

1. `/ai-team:setup` records `[tracker] dir` with the folder the product owner gives and makes git ignore it (S-011 REQ-006, REQ-009); the first command that writes a work item creates the folder (REQ-001).
2. `/change-request` creates the change-request in the tracker with status `pending`; product owner approval sets it to `approved`, rejection to `rejected` (REQ-004). The spec amendments and ADRs it drives are committed on the integration branch.
3. `spec-breakdown` creates tasks with status `planned`, and sets each task's `plan` to the spec or change-request being broken down; the tasks exist immediately but stay invisible to `/dev-loop` (REQ-005, REQ-016).
4. After Gate 2, `ai-team plan activate` selects that plan's tasks by their `plan` field and sets them to `pending`. If a spec or change-request is abandoned, its planned tasks, those whose `plan` names it, become `cancelled` (REQ-004, REQ-005, REQ-016).
5. `/dev-loop` takes the next task (`next`) and claims it (`task start`): the task becomes `in-progress` on its plan's branch, created when the plan has none, or on a branch of its own when it has no plan. No commit (REQ-008, REQ-018).
6. The loop appends the Developer's Work Log and the Reviewer appends the Review Verdict to the task file, from whatever branch is checked out. No commit, no switch (REQ-008).
7. A task on a plan branch is set to `completed` when its review passes, and `integrate` merges the plan's branch once, after its last task. For a task on a branch of its own, `integrate` merges and on success sets the task to `completed`. The merge commit is the only commit on `dev-agent` (REQ-008).
8. The bug loop follows the same pattern: the bug file is outside every branch, so no bug content is relayed between branches.
9. ★ The product owner runs `/status-report` on demand; it reads state from the tracker (REQ-007).

Failure and boundary paths: an unknown status or an unexpected source status is
rejected without changing the file; a command run again on an item already in the
destination status succeeds without change (REQ-004). An unknown ID names the
searched tracker folder (REQ-007). A missing tracker folder reads as empty and is
created on the first write; a missing `[tracker] dir` fails the commands that need it
(REQ-001). Commands read work items only from the
tracker; they neither read nor report `tasks/`, `bugs/`, `change-requests/` or
`archive/` folders in the project directory.

## Behavioral Requirements

### REQ-001 — Tracker location

The CLI SHALL locate the tracker from the `dir` setting of the `[tracker]` section of
`.ai-team.toml`, with no default: when the section or key is absent, empty or invalid, a
command that needs the tracker SHALL fail naming the key (S-011 REQ-013). A
relative path SHALL resolve against the folder holding `.ai-team.toml`, taken in the
main working tree of the repository (or in the bare repository folder, for the
worktrees of a bare repository); an absolute or `~` path SHALL be used as given.
Reading commands SHALL treat a missing tracker folder as empty, and creating a work
item SHALL create it.

#### AC-001.1 — Default and configured paths

- **Given:** a marker with a relative, absolute or `~` `dir`
- **When:** the tracker path is resolved
- **Then:** it is the relative path beside the marker, or the absolute or home path as
  given; a marker with no `[tracker]` section fails as S-011 AC-013.2 states

**Verification:** Test: `test_tracker_dir_honours_relative_absolute_and_home_paths` in
`cli/tests/test_tracker.py`.

#### AC-001.2 — Project in a subfolder

- **Given:** a project whose `.ai-team.toml` lives in a repository subfolder
- **When:** the tracker path is resolved
- **Then:** the tracker lies beside that marker, not at the repository top level

**Verification:** Test:
`test_project_in_a_repository_subfolder_keeps_its_tracker_beside_it` in
`cli/tests/test_tracker.py`.

### REQ-002 — One tracker per repository

Every worktree of a repository SHALL resolve the same tracker folder, and
`ai-team tracker path` SHALL print that folder as an absolute path.

#### AC-002.1 — Worktrees agree

- **Given:** a repository with a second worktree
- **When:** `ai-team tracker path` runs in each
- **Then:** both print the same absolute path

**Verification:** Test: `test_every_worktree_resolves_the_same_tracker` in
`cli/tests/test_tracker.py`.

#### AC-002.2 — Bare repositories

- **Given:** worktrees of one bare repository, and a second, sibling bare repository
- **When:** each resolves its tracker
- **Then:** the worktrees of one bare repository share a tracker inside it, and the
  sibling keeps its own

**Verification:** Tests: `test_bare_repository_worktrees_share_one_tracker` and
`test_sibling_bare_repositories_keep_separate_trackers` in `cli/tests/test_tracker.py`.

### REQ-003 — Field-based store

Tasks, bugs and change-requests SHALL be stored in the flat per-kind tracker folders
from Interfaces, with lifecycle state held only in the frontmatter `status` field; a
state change SHALL rewrite `status` in place and SHALL NOT move the file. Specs and
ADRs SHALL stay in the project directory.

#### AC-003.1 — Transition in place

- **Given:** an in-progress task
- **When:** `ai-team task complete` runs on it
- **Then:** its `status` becomes `completed` and the file keeps its path

**Verification:** Tests: `test_transition_updates_status_in_place` in
`cli/tests/test_task_lifecycle.py` and `test_bug_transition_updates_status_in_place` in
`cli/tests/test_bug_lifecycle.py`.

### REQ-004 — Status transitions

The CLI SHALL let any allowed status of a task or a change-request from Interfaces be
set through the kind's `set-status` command, recording a given `--reason` for tasks, and
SHALL reject a status outside the allowed values. A bug's status SHALL change through
its named transitions only. A named transition command SHALL reject an unexpected source status
and SHALL succeed without change when the item is already in the destination status.
`unblock` SHALL restore the status the item had before it was blocked, and SHALL
succeed without change on an item that is not blocked.
Bugs SHALL have `block` and `unblock` transitions that behave as the task ones do.

#### AC-004.1 — Allowed and unknown statuses

- **Given:** a task
- **When:** `task set-status` runs with each allowed status, and then with `done`
- **Then:** each allowed status is written; `done` is rejected and the file is
  unchanged

**Verification:** Tests: `test_set_status_accepts_every_allowed_status` and
`test_set_status_rejects_unknown_status` in `cli/tests/test_task_lifecycle.py`.

#### AC-004.2 — Reason recorded

- **Given:** a task
- **When:** `task set-status` runs with `--reason "duplicate of T-002"`
- **Then:** the reason is recorded in the file

**Verification:** Test: `test_set_status_records_reason_in_work_log` in
`cli/tests/test_task_lifecycle.py`.

#### AC-004.3 — Idempotent and guarded transitions

- **Given:** a project with `[git] integration_branch` set, a task already
  `in-progress`, and a `completed` task
- **When:** `task start` runs on each
- **Then:** the first succeeds without change; the second is rejected; neither checks
  out a branch

**Verification:** Tests:
`test_lifecycle_command_is_idempotent_when_already_in_destination_status` and
`test_lifecycle_command_rejects_unexpected_source_status` in
`cli/tests/test_task_lifecycle.py`, and their bug equivalents in
`cli/tests/test_bug_lifecycle.py`.

#### AC-004.4 — Change-request decisions

- **Given:** a pending change-request
- **When:** `change-request set-status <id> rejected` runs
- **Then:** its `status` is `rejected`, and `show` and `list --state rejected` report it

**Verification:** Test: `test_change_request_set_status_and_show` in
`cli/tests/test_tracker.py`.

#### AC-004.5 — Blocking and unblocking a bug

- **Given:** an `open` bug, an `in-progress` bug, and an `open` bug that was never
  blocked
- **When:** `bug block` runs on the first two with `--reason "deferred by the product
  owner"`, then `bug unblock` runs on them, and `bug unblock` runs on the third
- **Then:** the first two become `blocked` with the reason in a new Work Log entry,
  then return to `open` and `in-progress` respectively with no `blocked_from` field
  left; the third is unchanged

**Verification:** Tests: `test_bug_block_sets_blocked_and_appends_reason`,
`test_bug_unblock_restores_the_status_held_before_block` and
`test_bug_unblock_leaves_a_bug_that_is_not_blocked_unchanged` in
`cli/tests/test_bug_lifecycle.py`.

### REQ-005 — Planned tasks

Tasks created with status `planned` SHALL NOT appear in the `pending` queue until set
to `pending`.

#### AC-005.1 — Activation

- **Given:** two planned tasks and one pending task
- **When:** `list tasks --state pending` runs, then one planned task is set to
  `pending`, then the list runs again
- **Then:** the first list holds only the pending task; the second also holds the
  activated one

**Verification:** Test: `test_planned_tasks_stay_out_of_the_pending_queue_until_activated`
in `cli/tests/test_tracker.py`.

### REQ-006 — ID allocation

The next task, bug or change-request ID SHALL be one above the highest number of its
kind found in the tracker.

#### AC-006.1 — Tracker counts

- **Given:** `T-007` and `T-012` in the tracker
- **When:** the next task ID is allocated
- **Then:** it is `T-013`

**Verification:** Tests: `test_next_task_id_uses_highest_number_in_the_tracker`
and `test_next_bug_id_scans_the_tracker_and_ignores_non_matching` in
`cli/tests/test_ids.py`.

### REQ-007 — Commands read the tracker

`task`, `bug`, `change-request`, `list`, `show`, `status`, `report` and `validate`
SHALL read and write work items in the tracker. State filters SHALL match the
`status` field, and a command that cannot find an ID SHALL name the tracker folder it
searched. `status` and `report` SHALL count and list blocked bugs beside blocked
tasks. The JSON shape of their output is REQ-017.

#### AC-007.1 — State filter

- **Given:** tasks in several statuses
- **When:** `list tasks --state <s> --json` runs
- **Then:** it returns exactly the tasks whose `status` is `<s>`, each row with
  `status` equal to `<s>`

**Verification:** Tests: `test_planned_tasks_stay_out_of_the_pending_queue_until_activated`
in `cli/tests/test_tracker.py` and
`test_list_tasks_state_filter_only_includes_matching_folder` in `cli/tests/test_list.py`.

#### AC-007.2 — Not found

- **Given:** a project with `[git] integration_branch` set and no task `T-999`
- **When:** `task start T-999` runs
- **Then:** it fails and names the tracker folder searched

**Verification:** Tests: `test_lifecycle_command_reports_not_found_and_names_tracker_folder`
in `cli/tests/test_task_lifecycle.py` and
`test_bug_lifecycle_command_reports_not_found_and_names_tracker_folder` in
`cli/tests/test_bug_lifecycle.py`.

#### AC-007.4 — Blocked bugs

- **Given:** a `blocked` bug with a reason in its Work Log
- **When:** `status`, `status --json` or `report --out <file>` runs
- **Then:** the output counts it under `Blocked bugs` and lists it with its reason;
  the JSON carries it under `blocked_bugs`

**Verification:** Tests: `test_status_counts_and_lists_blocked_bugs` in
`cli/tests/test_status.py` and
`test_report_out_writes_populated_report_with_status_summary_fields` in
`cli/tests/test_report.py`.

### REQ-008 — No lifecycle commits

Creating a task, bug or change-request, moving it through every status and appending
text to it SHALL create no commit and SHALL leave the repository's working tree
unchanged. The one exception is the claim: `task start` and `bug start` check out the
item's branch (REQ-018), and still create no commit.

#### AC-008.1 — Clean working tree

- **Given:** an initialised git repository with a clean working tree
- **When:** a task, a bug and a change-request are created, the task and the
  change-request are moved through their statuses with `set-status`, the task and the
  bug through their named transitions other than `start`, and a Review Verdict is
  appended to the task file
- **Then:** `git status --porcelain` prints nothing

**Verification:** Test: `test_full_lifecycle_leaves_the_working_tree_clean` in
`cli/tests/test_tracker.py`.

### REQ-010 — Validation of status

`ai-team validate` SHALL report any task, bug or change-request whose `status` is not
an allowed value for its kind, and SHALL NOT compare folders with `status`.

#### AC-010.1 — Invalid status

- **Given:** a task with `status: done`
- **When:** `validate` runs
- **Then:** it reports a `status-invalid` error for that file and exits non-zero

**Verification:** Test: `test_validate_emits_error_when_status_is_not_an_allowed_value`
in `cli/tests/test_validate.py`.

### REQ-014 — Change-request as task source

A task's `spec` field MAY name a change-request ID, and `validate` SHALL accept it as
it accepts a spec reference.

#### AC-014.1 — Task citing a change-request

- **Given:** a task created with `--spec CR-002`
- **When:** `list tasks --json` and `validate` run
- **Then:** the task's object has `spec` `CR-002`, and `validate` gives no finding for it

**Verification:** Test: `test_tasks_may_cite_a_change_request_as_their_spec` in
`cli/tests/test_tracker.py`.

### REQ-015 — Creating a change-request

`ai-team change-request new <title>` SHALL create a change-request in the tracker's
`change-requests/` folder from the bundled change-request template, with the next
`CR-NNN` ID, the given title, status `pending` and today's date, and SHALL refuse to
overwrite an existing file.

#### AC-015.1 — Creation

- **Given:** a project with no change-requests
- **When:** `ai-team change-request new "Add dark mode"` runs
- **Then:** `CR-001-add-dark-mode.md` exists in the tracker with title `Add dark mode`,
  status `pending` and today's date, and its absolute path is printed

**Verification:** Tests: `test_change_request_new_creates_file_and_prints_absolute_path`
and `test_change_request_new_writes_metadata_into_frontmatter` in
`cli/tests/test_change_request_new.py`.

#### AC-015.2 — JSON output and no overwrite

- **Given:** a project, and one where the target file already exists
- **When:** `change-request new --json` runs in the first, and `change-request new` in
  the second
- **Then:** the first prints only the change-request's JSON object (REQ-017), with
  its `id`, `status` `pending` and absolute `path`; the second fails and leaves the
  file unchanged

**Verification:** Tests: `test_change_request_new_json_flag_emits_the_change_request_object_without_table`
and `test_change_request_new_refuses_to_overwrite_existing_path` in
`cli/tests/test_change_request_new.py`.

### REQ-016 — Task plan membership

A task's optional `plan` field SHALL name the spec or change-request whose breakdown
introduced the task, which MAY differ from the task's source `spec`.
`ai-team task new --plan <id>` SHALL set it. `list tasks --plan` SHALL match every
form of a spec reference. `validate` SHALL report
`task-plan-missing` when a task's `plan` resolves to no spec or change-request.

Rationale: a planning branch can amend a spec other than its own, and the task that
implements that amendment names the amended spec as its source. Plan membership needs
its own field so that the plan still selects the task.

#### AC-016.1 — Task implementing another spec's amendment

- **Given:** a task created with `--spec S-002 --plan S-003`, beside tasks of other
  plans
- **When:** `list tasks --plan S-003 --json` runs
- **Then:** it lists the task with the other S-003 tasks only, and the task's object
  keeps `spec` `S-002`

**Verification:** Test:
`test_list_plan_filter_includes_a_task_whose_source_spec_is_another_spec` in
`cli/tests/test_tracker.py`.

#### AC-016.2 — Unresolved plan

- **Given:** a task whose `plan` names an existing change-request, and a task whose
  `plan` names no spec or change-request
- **When:** `validate` runs
- **Then:** the first gives no finding; the second gives a `task-plan-missing` finding

**Verification:** Test:
`test_validate_flags_a_task_plan_that_resolves_to_no_spec_or_change_request` in
`cli/tests/test_tracker.py`.

#### AC-016.3 — Plan filter across reference forms

- **Given:** an existing spec file `S-003-<slug>.md` with id `S-003`, a task created
  with `--spec S-002 --plan S-003`, a task created with `--spec S-003 --plan S-003`,
  and a task created with `--spec S-002 --plan S-004`
- **When:** `list tasks --plan S-003-<slug>.md` and `list tasks --plan S-003` run
- **Then:** each lists both S-003 plan tasks and not the S-004 plan task

**Verification:** Test:
`test_list_plan_filter_matches_every_form_of_a_plan_reference`
in `cli/tests/test_tracker.py`.

### REQ-017 — One JSON object per artifact

With `--json`, `list`, `show` and `new` for tasks, bugs, change-requests and specs,
and `show` and `new` for ADRs, SHALL print each artifact as the same flat JSON object: every frontmatter field
at the top level under its frontmatter key, plus `path`, the artifact's absolute file
path. `show` SHALL add `body`, the file text after the frontmatter. No object SHALL
hold a `state` or a `frontmatter` key.

Rationale: skills parse this output. One shape lets a skill take `id`, `status`,
`path`, `spec` or `plan` from whichever command it ran (product owner decision,
B-040).

#### AC-017.1 — Task object from `new`, `list` and `show`

- **Given:** a task created with `task new "Demo" --spec S-001 --plan S-001 --json`
- **When:** `list tasks --json` and `show <id> --json` run
- **Then:** the `new` object, the task's `list` row and the `show` object without
  `body` have the same keys and values, among them `id`, `title`, `status`
  `pending`, `priority`, `assigned-role`, `spec`, `plan` and the absolute `path`, and
  none has a `state` or `frontmatter` key

**Verification:** Test: `test_task_json_object_is_the_same_from_new_list_and_show` in
`cli/tests/test_json_objects.py`.

#### AC-017.2 — Bug and change-request objects

- **Given:** a bug created with `bug new --json` and a change-request created with
  `change-request new --json`
- **When:** `list bugs --json`, `list change-requests --json` and `show <id> --json`
  run for each
- **Then:** for each artifact the `new` object, its `list` row and the `show` object
  without `body` have the same keys and values, including `status` and the absolute
  `path`, and none has a `state` or `frontmatter` key

**Verification:** Tests: `test_bug_json_object_is_the_same_from_new_list_and_show` and
`test_change_request_json_object_is_the_same_from_new_list_and_show` in
`cli/tests/test_json_objects.py`.

#### AC-017.3 — Spec and ADR objects

- **Given:** a spec created with `spec new --json` and an ADR created with
  `adr new --json`
- **When:** `list specs --json` runs, and `show <id> --json` runs for each
- **Then:** the spec's `new` object, its `list` row and its `show` object without
  `body`, and the ADR's `new` object and its `show` object without `body`, have the
  same keys and values, including `id`, `status` and the absolute `path`

**Verification:** Tests: `test_spec_json_object_is_the_same_from_new_list_and_show` and
`test_adr_json_object_is_the_same_from_new_list_and_show` in
`cli/tests/test_json_objects.py`.

#### AC-017.4 — `show` adds the body

- **Given:** a task whose file has text after its frontmatter
- **When:** `show <id> --json` runs
- **Then:** the object's `body` equals that text, beside the flat frontmatter fields
  and `path`

**Verification:** Test: `test_show_json_returns_flat_fields_path_and_body` in
`cli/tests/test_show.py`.

### REQ-018 — Loop bookkeeping commands

The CLI SHALL provide the bookkeeping the loops need as commands: `next tasks|bugs`,
`task new --depends-on` and `--tier`, `task start` and `bug start`, `log`, `stage`,
`review-package`, `plan activate` and `validate --plan`. `status --json` SHALL report
`phase`, `product_version`, `baseline_test_command` (the optional `[test] baseline`
setting) and `invalid`. These commands SHALL decide only on frontmatter fields the CLI
writes (`depends-on`, `plan`, the bug's `task`, `branch`, `base-commit`, `stage`,
`reviewed-through`, beside `status`), never on the body of a work item. No command
decides on `tier`, and no field records that a plan's branch is integrated. One git
fact is added to what a command may decide on: `bug start` also reads whether the plan
branch named by its task's `branch` field still exists in git. It is the only git fact
by which a command decides which kind of branch an item goes on. `next`, `list` and
`status` SHALL skip a work item file they cannot parse and report it, instead of
failing. `log` SHALL create a missing section and keep headings inside the appended
text below the entry's own.
[`cli/docs/usage.md`](../../../cli/docs/usage.md#commands-the-loops-use) describes each
command.

#### AC-018.1 — Selection reads frontmatter only

- **Given:** pending tasks with `depends-on` fields; one with a dependency written
  only in its body; one whose plan has a `blocked` task; one that depends on a
  completed task of another plan; and one with no plan that depends on a completed
  task of a plan
- **When:** `next tasks --json` runs
- **Then:** an in-progress task is resumed first; otherwise the task with the highest
  priority, then the oldest, that waits for nothing is claimed. A task waits for a
  dependency that is not completed, for a blocked task of its own plan, and for a
  completed dependency in another plan while a task of that plan is not `completed`
  or `cancelled` or a bug naming one of its tasks is not `resolved`. Held back tasks
  are listed under `waiting`; the body is not read

**Verification:** Test (integration): the `test_next_*` tests in
`cli/tests/test_bookkeeping.py`.

#### AC-018.2 — An unreadable file costs one item

- **Given:** a tracker with one task file that has no valid frontmatter
- **When:** `next tasks --json`, `list tasks --json` and `status --json` run
- **Then:** each exits 0 and returns the readable items; `next` and `status` name the
  file under `invalid`

**Verification:** Tests: `test_next_skips_an_unreadable_file_and_reports_it` and
`test_list_and_status_survive_an_unreadable_file` in `cli/tests/test_bookkeeping.py`.

#### AC-018.3 — Claiming, logging and packaging

- **Given:** a repository with the integration branch; two pending tasks of one plan;
  a pending task with no plan; and a task on a branch of its own that was synced with
  the integration branch
- **When:** `task start`, `log`, `stage` and `review-package` run for them
- **Then:** the first task of the plan creates `feature/<plan>` from the integration
  branch, and the second checks that branch out and records its head as its base
  commit; the task with no plan gets `task/<id>` from the integration branch; each
  claim records the branch with its base commit, or changes nothing when git refuses
  or the plan names no spec or change-request; entries land in their section with no
  heading that ends it; the stage is recorded; the package holds the item's own
  change and records `reviewed-through`: the second task's package leaves out the
  first task's commits, and the synced branch's package leaves out the merged-in
  change

**Verification:** Test (integration), on a fixture git repository: the
`test_task_start_*`, `test_log_*`, `test_stage_*` and `test_review_package_*` tests in
`cli/tests/test_bookkeeping.py`.

#### AC-018.4 — Plan checks and activation

- **Given:** planned tasks of one plan
- **When:** `validate --plan` and `plan activate` run
- **Then:** `validate --plan` reports missing, unrecorded and circular dependencies,
  shared files with no dependency, placeholder text, a missing verification and a
  `tier` outside `cheap`, `standard` and `top`, and a warning for a file list it
  cannot read; `validate` without `--plan` reports such a `tier` too;
  `plan activate` sets only that plan's planned tasks to pending

**Verification:** Test (integration): the `test_validate_plan_*`,
`test_validate_reports_a_tier_*` and `test_plan_activate_*` tests in
`cli/tests/test_bookkeeping.py`.

#### AC-018.5 — Claiming a bug

- **Given:** a repository with the integration branch; a bug whose `task` is on a plan
  branch that exists; a bug whose task's plan branch was merged and deleted; a bug
  with no `task`; and a bug whose `task` names no task
- **When:** `bug start` runs for each
- **Then:** the first is claimed on the plan branch, with that branch's head as its
  base commit; the second and the third get `bug/<id>` from the integration branch;
  the fourth is refused and stays `open`; every claim records the stage `diagnose`

**Verification:** Test (integration), on a fixture git repository: the
`test_bug_start_*` tests in `cli/tests/test_bookkeeping.py`.

#### AC-018.6 — Task tier

- **Given:** a project with a tracker
- **When:** `task new` runs with no `--tier`, with `--tier top`, and with a value
  outside `cheap`, `standard` and `top`
- **Then:** the first task has no `tier` field; the second has `tier: top`, in the
  file and in the `--json` object; the third is rejected and creates no task

**Verification:** Test (integration):
`test_task_new_tier_writes_the_field_and_rejects_another_value` in
`cli/tests/test_bookkeeping.py`.

### REQ-019 — Frontmatter the CLI reads and writes

For tasks, bugs, change-requests, specs and ADRs alike, the CLI SHALL read frontmatter
written in this subset: one `key: value` per line; plain, single-quoted and
double-quoted scalars, the double-quoted ones with the escapes of YAML 1.2; a plain or
quoted value folded over the following lines, as CLI versions before 2026-10-20 wrote
long titles, read as YAML folds it (a line break is one space, a blank line a line
break); lists in block form (`- item`) and flow form (`[a, b]`); and `#` comments,
which start after a space or a tab only. It SHALL read every value as written: an
unquoted number, boolean or timestamp is not reformatted (`0.10` stays `0.10`, `true`
stays `true`, `2026-12-18T10:00:00Z` stays `2026-12-18T10:00:00Z`), and a Unicode
space other than a space or a tab is kept as text. A null or empty list item reads as
the string `None`, as earlier CLI versions read it. A write SHALL change only the
lines of the key it sets and SHALL keep every other line as it is, comments included;
the comment of the changed line is kept, a space apart from the new value. For
frontmatter outside the subset (a nested map, a block scalar, an anchor), and for a
line the CLI would read differently from YAML (an indented `key: value` line after a
plain value, a line that continues a plain value after a comment), `ai-team validate`
SHALL report the `frontmatter-invalid` finding with the file and the line, a command
that needs that one file SHALL fail with an error naming it, and no command SHALL
crash on or rewrite such a file. The CLI SHALL NOT read such a line as another value.
How `check-layout` reports such a file is S-003 REQ-007, and how `next`, `list` and
`status` skip it is REQ-018.

Rationale: the CLI reads and writes frontmatter with code of its own (ADR-007), so the
subset it supports is part of what adopters rely on. Every artifact any CLI version
wrote is inside it; only frontmatter edited by hand can fall outside.

#### AC-019.1 — Each form of the subset is read

- **Given:** frontmatter with a plain, a single-quoted and a double-quoted scalar, a
  block list, a flow list, an empty value, a comment line, a comment after a value, a
  plain and a quoted title continued on indented lines, and the unquoted values
  `0.10`, `true` and `2026-12-18T10:00:00Z`
- **When:** the CLI reads it
- **Then:** each field has the value as written, each continued title is one line
  joined with single spaces, each list is a list of strings, the empty value is null,
  and `0.10`, `true` and `2026-12-18T10:00:00Z` are read as written

**Verification:** Tests (unit) in `cli/tests/test_frontmatter.py`:
`test_each_form_of_the_subset_is_read`, and, for the escapes, the folded values and
the null list items, `test_each_yaml_escape_of_a_double_quoted_value_is_read`,
`test_a_folded_value_is_read_as_yaml_folds_it` and
`test_a_null_list_item_reads_as_earlier_cli_versions_read_it`.

#### AC-019.2 — A write keeps the other lines

- **Given:** a task file whose frontmatter has comments, quoted values and a list
- **When:** its status is changed
- **Then:** the file differs only in the `status` line, which keeps its comment

**Verification:** Tests (unit) in `cli/tests/test_frontmatter.py`:
`test_a_write_keeps_every_other_line`, and, for a comment written with no space
before it, `test_a_kept_comment_is_set_apart_from_the_new_value`.

#### AC-019.3 — A file outside the subset

- **Given:** a project with a task, a bug, a change-request, a spec and an ADR whose
  frontmatter each holds a nested map
- **When:** `validate --json` runs
- **Then:** it reports one `frontmatter-invalid` finding per file, naming the file and
  the line, and every file is byte for byte unchanged

**Verification:** Tests: `test_each_refused_shape_names_its_line` and
`test_what_yaml_reads_differently_is_refused` (unit) in
`cli/tests/test_frontmatter.py` and
`test_validate_reports_frontmatter_outside_the_subset_and_rewrites_nothing`
(integration) in `cli/tests/test_validate.py`.

## Quality Requirements

None. The tracker is a local, single-user folder of Markdown files: no security,
privacy, accessibility or performance target applies, and no guarantee for concurrent
writes was agreed.

## Configuration Requirements

**Tracker folder** (REQ-001)
- **What must exist:** a `dir` setting in a `[tracker]` section of `.ai-team.toml`.
- **Where it lives:** the repository's `.ai-team.toml`, beside the existing `[project]` section.
- **Constraints:** a relative path resolves against the folder that holds `.ai-team.toml`, taken in the main working tree of the repository rather than the current worktree; in a bare repository with worktrees, the bare repository folder itself stands in for the main working tree. An absolute path or a `~` path is used as given. No default value; `/ai-team:setup` records it (S-011).
- **Missing-value behaviour:** when the section or key is absent, empty or invalid, a command that needs the tracker fails naming the key (S-011 REQ-013). When the folder does not exist, creating a work item creates it; reading commands treat it as empty.

**Git ignore** (S-011 REQ-009)
- **What must exist:** an ignore rule covering the tracker folder whenever it lies inside the repository.
- **Where it lives:** the repository's root `.gitignore`.
- **Constraints:** `/ai-team:setup` adds the rule once and never removes existing rules (S-011 REQ-009).
- **Missing-value behaviour:** `check-layout` reports a finding when the tracker folder is inside the repository and not ignored (S-003).

## Assumptions and Dependencies

- **git is installed** and the project is a git repository; the worktree and
  bare-repository resolution of REQ-001 and REQ-002 asks git for the main working
  tree.
- **The tracker folder is writable** from every worktree and dev container that works
  on the repository. A dev container that mounts only one worktree cannot see a
  tracker outside it.
- **One working copy per tracker.** No locking across machines is provided (see
  Exclusions).
- **S-003 `check-layout`** reports an unignored in-repository tracker.
- **The skills that record lifecycle** (`review-cycle`, `dev-loop`, `bug-loop`,
  `integrate`, `code-review`, `spec-breakdown`, `change-request`, `git-conventions`)
  change work-item state only through `ai-team` commands and never commit a
  work-item file. Their text is maintained by direct pull requests (`AGENTS.md`,
  Change Paths); a skill that commits a work-item file would break REQ-008.

## Success Criteria

1. In a project whose `[tracker] dir` names a folder that does not exist yet, creating the first task creates the folder, and reading commands run before it list no work items (REQ-001).
2. Creating a task, bug, or change-request, moving it through every status, and appending text to it leaves `git status --porcelain` empty (REQ-008).
3. `ai-team list tasks --state <s>` returns exactly the tasks whose `status` field is `<s>` (REQ-007).
4. Run from two worktrees of the same repository, `ai-team tracker path` prints the same absolute path (REQ-002).
5. `ai-team validate` reports a finding for any task, bug, or change-request whose `status` is not one of the allowed values, and no longer reports folder/status mismatches (REQ-010).
6. The full CLI test suite passes, including tests updated from folder-based to field-based state (REQ-001–REQ-008, REQ-010 and REQ-014–REQ-019).
7. For one task, bug, change-request and spec each, the `new`, `list` and `show` JSON objects, and for one ADR the `new` and `show` JSON objects only, have the same keys and values apart from `show`'s `body`, and none has a `state` or `frontmatter` key (REQ-017).

## Implementation Order

1. **Tracker core** — configuration, worktree-aware path resolution, field-based store, ID allocation. Observable: the store unit tests pass.
2. **CLI commands** — all commands on the tracker, new status-transition and path commands, `init` and `check-layout` changes. Depends on phase 1. Observable: the success criteria for init, list, validate, and worktrees pass.
3. **Process skills and docs** — skills, agents, git conventions, workflow docs, regenerated scaffolds. Depends on phase 2. Observable: the generated-skill criterion passes.

## Open Questions

None.

## Amendment Log

- **2026-10-16 (PR #32 review):** relative tracker paths resolve against the `.ai-team.toml` folder within the main working tree, not the git top level, so projects in a repository subfolder keep their tracker beside their configuration; the worktrees of a bare repository share one tracker kept inside that bare repository; the legacy `archive/` folder triggers the migration warning; a task's `spec` may name a change-request ID.
- **2026-10-20 (CR-003):** the "Skills never touch tracker paths directly" principle now states that every role running the tracker skills has a shell (Claude `tools:` includes `Bash`; Codex roles take their sandbox from the parent session, which must allow writes for roles that create files or commit: Architect, Planner, Developer, Reviewer, Integrator — the CR-003 §8 role list completed under its own rule, since the Reviewer appends Review Verdicts and files bugs), that a role may read and edit the body of a work-item file whose path an `ai-team` command reported while state changes stay command-only, and that a caller may pass such a path to another role. Driven by CR-003 §1 and §8 (report #3, #21) and Architecture Consistency Review finding F1: the Claude Architect had no shell at Gate 2 and read tracker files directly; the Reviewer was added to the writable-role list by Review 2 finding R2-1.
- **2026-10-22 (consistency review):** the "Skills never touch tracker paths directly" principle now allows loop scratch files that are not work items: review packages under `<tracker>/review-packages/` (written by `dev-loop` and `bug-loop`), located with `ai-team tracker path`; the System Diagram shows the folder. Version bumped to 0.2 under the spec authoring guide's amendment rule. Driven by the loops already writing `<tracker-path>/review-packages/<id>.md`, which the principle forbade.
- **2026-10-25 (CR-007):** the "Skills never touch tracker paths directly" principle drops the Codex sandbox sentence; every agent lists `Bash` in its `tools:`. Version bumped to 0.3. Driven by CR-007 and ADR-003: Claude is the only export target.
- **2026-10-25 (format restructure):** restructured to the spec format from PR #51: added Users and Journeys, Alternatives Considered, Interfaces (tracker layout, allowed statuses, commands, legacy warning), Behavioral Requirements REQ-001–REQ-014 with acceptance scenarios, Quality Requirements, Assumptions and Dependencies and Open Questions; renamed Measurable Success Criteria to Success Criteria and linked each to its requirements; the Components section became requirements; the migration-command exclusion is stated explicitly. Format restructure only, no scope change, so the version is unchanged.
- **2026-10-26 (S-002 superseded):** added REQ-015, creating a change-request with `ai-team change-request new`, moved from the superseded S-002, which introduced the change-request artifact; the command already behaves this way. Version bumped to 0.4.
- **2026-10-26 (CR-008):** removed the `ai-team archive` command and the tracker's `archive/YYYY-MM/` folder. REQ-006 and AC-006.1 (renamed "Tracker counts") allocate IDs from the tracker folders only; REQ-007 drops `archive` from its command list and the archive obligation; AC-007.3 (Archive) is retired and its identifier is not reused; the tracker layout table, `show` interface, System Diagram and work-item store responsibility no longer name the archive. REQ-011's legacy `archive/` folder warning is unchanged. Version bumped to 0.5. Driven by CR-008: no process step used the command, and keeping ID allocation and validation aware of the archive cost more than a shorter `tasks/` folder was worth. Affected tasks: the CR-008 task plan.
- **2026-10-26 (verification methods):** AC-013.1, AC-013.2 and AC-013.3 are verified by inspection instead of tests that pinned skill wording. Tests that assert the wording of skills, process documents, guides or user docs were removed; under the spec authoring guide's Verification methods such criteria are verified by inspection.
- **2026-10-26 (PR #59):** the actor called "the human" is now named the product owner, as S-000 defines it. Wording only.
- **2026-10-27 (product owner decision):** the framework carries no migration or backward compatibility before 1.0.0. REQ-011 (legacy warning) and REQ-012 (migration procedure), with AC-011.1 and AC-012.1, are removed and their identifiers are not reused. Also removed: the "existing project" journey, the "Existing projects migrate explicitly" principle, the Migration responsibility, the legacy-warning interface, the migration step in Workflow, the migration note in the Git ignore configuration, the legacy-folder dependency on S-003, Success Criteria 6 and 7 (the later criteria are renumbered) and the Migration implementation phase. Commands read work items only from the tracker and neither read nor report legacy folders. The Exclusions and Alternatives Considered state the decision. Version bumped to 0.7. Affected work: the CLI still prints the legacy warning and `check-layout` still reports legacy folders; a bug records the deviation.
- **2026-11-01 (B-042, product owner approval):** added REQ-016 (task plan membership) with AC-016.1, AC-016.2 and AC-016.3: a task's optional `plan` field names the spec or change-request whose breakdown introduced it, set by `task new --plan`; `list tasks --plan` matches every form of a spec reference and combines with `--spec`; `validate` reports `task-plan-missing` for an unresolved `plan`. AC-016.3 covers `--plan` matching another form of the plan reference and combining with `--spec` (Architecture Consistency Review finding A1). The Interfaces commands list `--plan`; Workflow step 3 has `spec-breakdown` set each task's `plan` to the spec or change-request being broken down (finding A2); Workflow step 4 selects a plan's tasks by `plan` for activation, and on abandonment cancels the planned tasks whose `plan` names the abandoned spec or change-request (finding A3); and the Planner journey and Success Criterion 7 cover REQ-016. REQ-014 is unchanged: `spec` stays the task's source. Version bumped to 0.8. Driven by B-042: a task implementing an amendment to another spec, made on a plan's branch, named that spec and so missed the plan's Gate 2 preflight and activation. Affected work: B-042 (commits d11b9481 and bb204125 implement the field, the flags, the finding and the `spec-breakdown` selection; B-042 still owes the AC-016.3 test and the `change-request` skill rejection step selecting by `--plan`).
- **2026-11-01 (B-040, product owner decision):** added REQ-017 (one JSON object per artifact) with AC-017.1 to AC-017.4: with `--json`, `list`, `show` and `new` for tasks, bugs, change-requests, specs and ADRs print the same flat object, every frontmatter field at the top level plus the absolute `path`, the status under `status`, never `state`, and `show` adds `body`, with no `frontmatter` key. REQ-007 drops "`list` JSON row shapes SHALL stay unchanged" and AC-007.1 checks `status` instead of the `state` row key; the Interfaces commands list drops the frozen row shape and gains the JSON objects contract; the `change-request new` interface and AC-015.2 print the change-request object (test renamed `test_change_request_new_json_flag_emits_the_change_request_object_without_table`); Success Criterion 3 drops "its JSON shape is unchanged", Criterion 7 covers REQ-017 and Criterion 8 is added; the loops journey links REQ-017; the Purpose states that this spec owns the `--json` object shape of `new`, `list` and `show` for every artifact kind, specs and ADRs included, because those commands are shared across kinds (Architecture Consistency Review finding C2). No backward compatibility (pre-1.0). Version bumped to 0.9. Driven by B-040: the task commands returned three JSON shapes (`new` with `id` and `path` only, `list` rows with `state` and no `path`, `show` nesting the fields under `frontmatter`). Affected work: B-040 implements the shared object and updates the skills that parse this output.
- **2026-11-02 (T-187, 0.19.0 template):** Migrated to the 0.19.0 spec template. Alternatives Considered moves to a top-level section unchanged; the tracker store and path resolution are described in `docs/development/architecture.md`. Architecture (Design Principles, System Diagram, Responsibility Separation) is removed. Each Design Principle was already a requirement or its rationale, so no requirement changes and the version is unchanged. Driven by T-187. The 0.19.0 spec template has no Architecture section and requires a top-level Alternatives Considered: a spec describes what the product does, and the architecture documents and ADRs describe how it is built (#64).
- **2026-11-03 (product owner decision D8):** bugs gain the `blocked` status. The tracker layout table allows `blocked` for bugs; the Interfaces commands list adds `bug block <id> --reason <text>` (any status to `blocked`, reason recorded in the Work Log) and `bug unblock <id>` (`blocked` to `in-progress`), mirroring the task transitions; REQ-004 requires the bug `block` and `unblock` transitions and AC-004.5 covers them. REQ-007 requires `status` and `report` to count and list blocked bugs beside blocked tasks, and AC-007.4 covers them. Version bumped to 0.10. Driven by the product owner's decision that a deferred escalation blocks the stopped item whether it is a task or a bug: a bug had no `blocked` state, so a deferred bug stayed `in-progress` and the bug-fix loop resumed it on its next run. Affected work: the CLI `bug` commands, `status` and `report`, and the bug-fix loop's escalation handling.
- **2026-11-12 (spec-truth reconciliation — PASS):** B-049–B-055 and T-188: list table sizing (B-052) and the integrate empty-diff route (B-050) keep REQ-007, REQ-013 and REQ-017 true; no drift. No correction.
- **2026-11-27 (product owner decision, lean CLI):** `block` records the item's previous status in a `blocked_from` frontmatter field and `unblock` restores it (to `in-progress` when none is recorded), removing the field; `unblock` on an item that is not blocked succeeds without change instead of being rejected. The Interfaces commands list, REQ-004 and AC-004.5 say so; AC-004.5 now blocks and unblocks an `open` bug as well as an `in-progress` one, and its Verification names `test_bug_unblock_restores_the_status_held_before_block` and `test_bug_unblock_leaves_a_bug_that_is_not_blocked_unchanged`. Version bumped to 0.11. Driven by a bug deferred while `open` coming back `in-progress` with no branch, which the bug-fix loop could not resume. Affected work: the CLI `task` and `bug` `block`/`unblock` commands (branch `chore/lean-cli`).
- **2026-11-29 (spec-truth reconciliation, MVP exit):** REQ-013 names `review-cycle` among the skills that own the process rules. AC-013.1 now reads the `review-cycle` handoff, which both loops run, and the loops' Commit Conventions: the loop appends the Work Log or Diagnosis Log to the tracker file with no commit and no branch switch, and no `chore(tasks)` or `chore(bugs)` record commit remains; its Verification inspects the `review-cycle` Input Requirements (the loop writes Work Log and Diagnosis Log entries with no commit and no branch switch) and Step 2 (which appends the Work Log handoff entry), `bug-loop` Step 5 (which appends the Diagnosis Log entry), and the `dev-loop` and `bug-loop` Commit Conventions (Architecture Consistency Review finding). Version bumped to 0.12. Driven by spec-truth reconciliation: since 254a2988 the handoff is `review-cycle`'s, with the same no-commit, no-switch rule. Affected work: none (the skills already behave this way).
- **2026-11-29 (spec-truth reconciliation — FAIL):** MVP exit: REQ-013/AC-013.1 name the dev-loop and bug-loop handoff steps and quote "no switch and no commit"; since 254a2988 review-cycle owns the handoff with the same no-commit, no-switch rule (amend).
- **2026-11-29 (cross-spec amendment from the S-000 0.5 amendment, approved by the product owner):** retired REQ-013 with AC-013.1–AC-013.3 (identifiers not reused): they set requirements on skill and agent text, which is the S-000 Team definition component's own contract and changes through direct pull requests (`AGENTS.md`, Change Paths). The Purpose no longer names the Team definition skills; the Users and Journeys row, the Workflow steps 5–7, the lifecycle-skills assumption and the Success Criteria follow (old criterion 6 removed). The Purpose's phase-2 sentence now names only the CLI seam, and the GitHub-backend exclusion says the spec provides the commands the skills use instead of ensuring how the skills behave. Version bumped to 0.13. Affected work: none; the skills keep their current behaviour.
- **2026-12-02 (product owner decision from the process review, finding C4; a direct change with no change-request):** added REQ-018 with AC-018.1–AC-018.4, the loop bookkeeping commands and the rule that they decide on frontmatter only and skip an unreadable file. All of it is additive: no existing command, flag or JSON field changes, except that a `--json` value that is a list (`depends-on`) is emitted as a list. Version bumped to 0.14. Affected work: none in flight.
- **2026-12-04 (cross-spec amendment for S-011, approved with S-011 at its Gate 1):** REQ-001 and AC-001.1: `[tracker] dir` has no default; when it is absent, empty or invalid, a command that needs the tracker fails naming the key (S-011 REQ-013); `test_tracker_path_defaults_to_repository_root` leaves the Verification. Retired REQ-009 with AC-009.1 and AC-009.2 (identifiers not reused): `ai-team init` no longer exists; `/ai-team:setup` records `[tracker] dir` and the root `.gitignore` rule (S-011 REQ-006, REQ-009), the project skeleton holds no work-item folders (S-011 REQ-008), and the CLI creates the folder on the first write (REQ-001, unchanged). The setup journey, Workflow step 1 and its failure paths, the Tracker folder and Git ignore configuration, and Success Criteria 1 and 6 follow. Version bumped to 0.15. Affected work: the S-011 task plan.
- **2026-12-04 (spec-truth reconciliation — PASS):** no drift source recorded (T-208–T-227 and B-056 searched); B-056 and the whitespace-only `[tracker] dir` handling fit REQ-001 and the Git ignore configuration. No correction.
- **2026-12-14 (CR-013, approved by the product owner: "Plan branches and task tier in the CLI"; released as a new major version):** the tasks of one plan are built on one branch, and whoever creates a task sets its model tier. `task start` and `bug start` always claim on a branch and `--branch` is removed; a task with a plan is claimed on `feature/<plan>`, a bug whose task is on an existing plan branch on that branch, anything else on a branch of its own; `review-package` holds the item's own change; `next` also holds back a task whose plan has a blocked task and a task that depends on another plan that is still open, with no field recording the merge; `task new --tier` writes `tier`, and `validate` reports a value outside `cheap`, `standard` and `top`. Changed: REQ-018, AC-018.1, AC-018.3, AC-018.4, REQ-008, AC-008.1, AC-003.1, AC-004.3, AC-007.2, the Purpose, the loops journey, Interfaces, and Workflow steps 5 and 7. Added: AC-018.5, AC-018.6. Workflow steps 2 to 4 and the first Exclusions bullet no longer describe planning branches, which the rules dropped earlier (no scope change). Version bumped to 0.16.
- **2026-12-18 (CR-017, approved by the product owner: "The CLI on the Python standard library, and unused commands removed"; released as a new major version):** the commands and flags nothing in the framework calls are removed, and the frontmatter the CLI reads and writes is specified. Changed: REQ-004 (a bug's status changes through its named transitions only; `set-status` stays for tasks and change-requests, `--reason` for tasks), AC-004.2 (a task only; `test_bug_set_status_records_reason` leaves its Verification), AC-008.1 (the bug moves through its named transitions, with no `set-status`), REQ-014 (the `list --spec` clause is retired; the requirement states that `validate` accepts such a reference, as it already does), AC-014.1 (checks the task through `list tasks --json` and `validate`; `test_list_spec_filter_matches_every_form_of_a_spec_reference` leaves its Verification), REQ-016 ("SHALL combine with `--spec`" is retired), AC-016.1 and AC-016.3 (`--plan` only; AC-016.3 retitled "Plan filter across reference forms", its test renamed `test_list_plan_filter_matches_every_form_of_a_plan_reference`), REQ-017 (`list` no longer covers ADRs) and AC-017.3 (drops `list adrs --json`). Interfaces: `bug set-status`, `list adrs` and `list tasks --spec` are removed, as is "the two filters combine", and `adrs` leaves the `list` commands of the JSON objects contract. Success Criterion 7 covers, for an ADR, the `new` and `show` JSON objects only, and Success Criterion 6 lists REQ-019. Added: REQ-019 with AC-019.1 to AC-019.3, for all five kinds of artifact: the frontmatter subset the CLI reads, values read as written (an unquoted `0.10` or `true` is no longer reformatted), a write that keeps every other line, and the `frontmatter-invalid` finding with file and line for anything else. After the review of the reader, REQ-019 and its ACs also state: the YAML 1.2 escapes of a double-quoted value; a plain or quoted value folded over lines, read as YAML folds it; a comment only after a space or a tab, any other Unicode space being text; an unquoted timestamp read as written; a null list item read as `None`; the kept comment a space apart from a new value; and a line the CLI would read differently from YAML refused, never read as another value. Version bumped to 0.17. Driven by CR-017 and ADR-007. Affected work: the CLI's commands, its frontmatter reader and writer and their tests, built directly at the product owner's request with no task plan.
