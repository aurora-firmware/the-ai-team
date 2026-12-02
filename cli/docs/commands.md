<!-- GENERATED FILE — do not edit by hand.
     Regenerate with: bash cli/scripts/gen_docs.sh -->

# `ai-team`

Manage AI-team artifacts: specs, tasks, bugs, and ADRs.

**Usage**:

```console
$ ai-team [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `-V, --version`: Print the ai-team version and exit.
* `--help`: Show this message and exit.

**Commands**:

* `adr`: Create and manage ADR artifacts.
* `bug`: Create and manage bug artifacts.
* `change-request`: Create and manage change-request artifacts.
* `check-layout`: Check the repository layout and report...
* `init`: Scaffold an AI-team repository.
* `list`: List tasks, bugs, specs, ADRs, and change...
* `log`: Append a dated entry to a task or bug file.
* `next`: Pick the next work item a loop works on.
* `plan`: Work on the task plan of a spec or...
* `report`: Write a Gate 5 progress report.
* `review-package`: Write the review package of a task or bug...
* `show`: Show an artifact by identifier.
* `spec`: Create and manage specification artifacts.
* `stage`: Read or record the review-cycle stage of a...
* `status`: Show a Gate 5 status summary.
* `task`: Create and manage task artifacts.
* `tracker`: Inspect the local work-item tracker.
* `validate`: Validate artifact metadata,...

## `ai-team adr`

Create and manage ADR artifacts.

**Usage**:

```console
$ ai-team adr [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `new`: Create a new ADR artifact from the bundled...

### `ai-team adr new`

Create a new ADR artifact from the bundled template.

**Usage**:

```console
$ ai-team adr new [OPTIONS] TITLE
```

**Arguments**:

* `TITLE`: [required]

**Options**:

* `--status [proposed|accepted|superseded]`: Initial status; pass &#x27;proposed&#x27; when the decision awaits the product owner.  [default: accepted]
* `--supersedes TEXT`
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team bug`

Create and manage bug artifacts.

**Usage**:

```console
$ ai-team bug [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `new`: Create a new open bug in the tracker from...
* `start`: Set an open bug to in-progress.
* `resolve`: Set an in-progress bug to resolved.
* `unblock`: Set a blocked bug back to the status it...
* `block`: Set a bug to blocked and record the...
* `set-status`: Set a bug to any allowed status.

### `ai-team bug new`

Create a new open bug in the tracker from the bundled template.

**Usage**:

```console
$ ai-team bug new [OPTIONS] TITLE
```

**Arguments**:

* `TITLE`: [required]

**Options**:

* `--severity [critical|high|medium|low]`: [default: medium]
* `--task TEXT`
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team bug start`

Set an open bug to in-progress.

**Usage**:

```console
$ ai-team bug start [OPTIONS] BUG_ID
```

**Arguments**:

* `BUG_ID`: [required]

**Options**:

* `--branch`: Also create and check out the bug branch from the integration branch, and record it with its base commit.
* `--help`: Show this message and exit.

### `ai-team bug resolve`

Set an in-progress bug to resolved.

**Usage**:

```console
$ ai-team bug resolve [OPTIONS] BUG_ID
```

**Arguments**:

* `BUG_ID`: [required]

**Options**:

* `--help`: Show this message and exit.

### `ai-team bug unblock`

Set a blocked bug back to the status it had before it was blocked.

**Usage**:

```console
$ ai-team bug unblock [OPTIONS] BUG_ID
```

**Arguments**:

* `BUG_ID`: [required]

**Options**:

* `--help`: Show this message and exit.

### `ai-team bug block`

Set a bug to blocked and record the blocking reason in its Work Log.

**Usage**:

```console
$ ai-team bug block [OPTIONS] BUG_ID
```

**Arguments**:

* `BUG_ID`: [required]

**Options**:

* `--reason TEXT`: [required]
* `--help`: Show this message and exit.

### `ai-team bug set-status`

Set a bug to any allowed status.

**Usage**:

```console
$ ai-team bug set-status [OPTIONS] BUG_ID STATUS:{open|in-progress|blocked|resolved}
```

**Arguments**:

* `BUG_ID`: [required]
* `STATUS:{open|in-progress|blocked|resolved}`: One of: open, in-progress, blocked, resolved  [required]

**Options**:

* `--reason TEXT`: Recorded as a Work Log entry.
* `--help`: Show this message and exit.

## `ai-team change-request`

Create and manage change-request artifacts.

**Usage**:

```console
$ ai-team change-request [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `new`: Create a new change-request in the tracker...
* `set-status`: Set a change-request to pending, approved,...

### `ai-team change-request new`

Create a new change-request in the tracker from the bundled template.

**Usage**:

```console
$ ai-team change-request new [OPTIONS] TITLE
```

**Arguments**:

* `TITLE`: [required]

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team change-request set-status`

Set a change-request to pending, approved, or rejected.

**Usage**:

```console
$ ai-team change-request set-status [OPTIONS] CR_ID STATUS:{pending|approved|rejected}
```

**Arguments**:

* `CR_ID`: [required]
* `STATUS:{pending|approved|rejected}`: One of: pending, approved, rejected  [required]

**Options**:

* `--help`: Show this message and exit.

## `ai-team check-layout`

Check the repository layout and report actionable findings.

**Usage**:

```console
$ ai-team check-layout [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

## `ai-team init`

Scaffold an AI-team repository.

**Usage**:

```console
$ ai-team init [OPTIONS] [PATH] COMMAND [ARGS]...
```

**Arguments**:

* `[PATH]`: [default: .]

**Options**:

* `--force`
* `--dry-run`
* `--no-interactive`
* `--create-root-guidance`
* `--update-docs`: On an upgrade, update the ai-team docs without asking.
* `--update-skills`: On an upgrade, update the agents and skills without asking.
* `--project-dir TEXT`: Artifact folder, at any depth (default: the configured one, else &#x27;ai-team&#x27;).
* `--integration-branch TEXT`: Branch work integrates into (default: the configured one, else &#x27;dev-agent&#x27;).
* `--release-branch TEXT`: Branch the integration branch merges into after Gate 5 sign-off (default: the configured one, else &#x27;main&#x27;).
* `--help`: Show this message and exit.

## `ai-team list`

List tasks, bugs, specs, ADRs, and change requests.

**Usage**:

```console
$ ai-team list [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `tasks`: List tasks from the tracker.
* `bugs`: List bugs from the tracker.
* `specs`: List specs from the project specs folder.
* `adrs`: List ADRs from the project decisions folder.
* `change-requests`: List change requests from the tracker.

### `ai-team list tasks`

List tasks from the tracker.

**Usage**:

```console
$ ai-team list tasks [OPTIONS]
```

**Options**:

* `--state TEXT`: Filter by task status.
* `--spec TEXT`: Filter by source spec or change-request ID.
* `--plan TEXT`: Filter by the plan (spec or change-request ID).
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team list bugs`

List bugs from the tracker.

**Usage**:

```console
$ ai-team list bugs [OPTIONS]
```

**Options**:

* `--state TEXT`: Filter by bug status.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team list specs`

List specs from the project specs folder.

**Usage**:

```console
$ ai-team list specs [OPTIONS]
```

**Options**:

* `--state TEXT`: Filter by spec status.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team list adrs`

List ADRs from the project decisions folder.

**Usage**:

```console
$ ai-team list adrs [OPTIONS]
```

**Options**:

* `--state TEXT`: Filter by ADR status.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team list change-requests`

List change requests from the tracker.

**Usage**:

```console
$ ai-team list change-requests [OPTIONS]
```

**Options**:

* `--state TEXT`: Filter by change-request status.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team log`

Append a dated entry to a task or bug file.

**Usage**:

```console
$ ai-team log [OPTIONS] ITEM_ID ENTRY COMMAND [ARGS]...
```

**Arguments**:

* `ITEM_ID`: Task or bug ID.  [required]
* `ENTRY`: One of: session, diagnosis, guidance, amendment, spec-amendment, deviation, escalation, note  [required]

**Options**:

* `--file PATH`: Read the entry text from this file instead of stdin.
* `--text TEXT`: The entry text.
* `--re-review`: Mark a guidance entry as needing a new review.
* `--stage TEXT`: Stage to record instead of the entry&#x27;s own.
* `--help`: Show this message and exit.

## `ai-team next`

Pick the next work item a loop works on.

**Usage**:

```console
$ ai-team next [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `items`: Pick the next work item across tasks and...
* `tasks`: Pick the next task: an in-progress one to...
* `bugs`: Pick the next bug: an in-progress one to...

### `ai-team next items`

Pick the next work item across tasks and bugs: an in-progress one to
resume, else the one with the highest priority or severity, a bug before a
task of the same rank, then the oldest.

**Usage**:

```console
$ ai-team next items [OPTIONS]
```

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team next tasks`

Pick the next task: an in-progress one to resume, else the pending task
with the highest priority, then the oldest, whose depends-on tasks are completed.

**Usage**:

```console
$ ai-team next tasks [OPTIONS]
```

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team next bugs`

Pick the next bug: an in-progress one to resume, else the open bug with
the highest severity, then the oldest.

**Usage**:

```console
$ ai-team next bugs [OPTIONS]
```

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team plan`

Work on the task plan of a spec or change-request.

**Usage**:

```console
$ ai-team plan [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `activate`: Set every planned task of a plan to...

### `ai-team plan activate`

Set every planned task of a plan to pending, and print their IDs.

**Usage**:

```console
$ ai-team plan activate [OPTIONS] PLAN_ID
```

**Arguments**:

* `PLAN_ID`: Spec or change-request ID of the plan.  [required]

**Options**:

* `--help`: Show this message and exit.

## `ai-team report`

Write a Gate 5 progress report.

**Usage**:

```console
$ ai-team report [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--out PATH`: Override destination path.
* `--help`: Show this message and exit.

## `ai-team review-package`

Write the review package of a task or bug branch.

**Usage**:

```console
$ ai-team review-package [OPTIONS] ITEM_ID COMMAND [ARGS]...
```

**Arguments**:

* `ITEM_ID`: Task or bug ID.  [required]

**Options**:

* `--help`: Show this message and exit.

## `ai-team show`

Show an artifact by identifier.

**Usage**:

```console
$ ai-team show [OPTIONS] IDENTIFIER COMMAND [ARGS]...
```

**Arguments**:

* `IDENTIFIER`: [required]

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team spec`

Create and manage specification artifacts.

**Usage**:

```console
$ ai-team spec [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `new`: Create a new specification artifact from...

### `ai-team spec new`

Create a new specification artifact from the bundled template.

**Usage**:

```console
$ ai-team spec new [OPTIONS] [TITLE]
```

**Arguments**:

* `[TITLE]`: Spec title. Optional with --overview or --bootstrap.

**Options**:

* `--author TEXT`: [default: planner]
* `--status [draft|review|approved|superseded|withdrawn]`: [default: draft]
* `--overview`: Create the S-000 system overview from the system-overview template.
* `--bootstrap`: Create the project bootstrap spec from the bootstrap template.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team stage`

Read or record the review-cycle stage of a task or bug.

**Usage**:

```console
$ ai-team stage [OPTIONS] ITEM_ID [STAGE] COMMAND [ARGS]...
```

**Arguments**:

* `ITEM_ID`: Task or bug ID.  [required]
* `[STAGE]`: Stage to record, one of: diagnose, implement, review, verdict, integrate

**Options**:

* `--help`: Show this message and exit.

## `ai-team status`

Show a Gate 5 status summary.

**Usage**:

```console
$ ai-team status [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team task`

Create and manage task artifacts.

**Usage**:

```console
$ ai-team task [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `new`: Create a new task in the tracker from the...
* `start`: Set a pending task to in-progress.
* `complete`: Set an in-progress task to completed.
* `unblock`: Set a blocked task back to the status it...
* `block`: Set a task to blocked and record the...
* `set-status`: Set a task to any allowed status.

### `ai-team task new`

Create a new task in the tracker from the bundled template.

**Usage**:

```console
$ ai-team task new [OPTIONS] TITLE
```

**Arguments**:

* `TITLE`: [required]

**Options**:

* `--priority [critical|high|medium|low]`: [default: medium]
* `--assigned-role TEXT`: [default: unassigned]
* `--spec TEXT`: Source spec or change-request ID.
* `--plan TEXT`: Spec or change-request ID of the plan that introduces the task.
* `--status [planned|pending]`: &#x27;planned&#x27; keeps the task out of /dev-loop until its plan passes Gate 2.  [default: pending]
* `--depends-on TEXT`: ID of a task that must be completed first; repeat for several.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

### `ai-team task start`

Set a pending task to in-progress.

**Usage**:

```console
$ ai-team task start [OPTIONS] TASK_ID
```

**Arguments**:

* `TASK_ID`: [required]

**Options**:

* `--branch`: Also create and check out the task branch from the integration branch, and record it with its base commit.
* `--help`: Show this message and exit.

### `ai-team task complete`

Set an in-progress task to completed.

**Usage**:

```console
$ ai-team task complete [OPTIONS] TASK_ID
```

**Arguments**:

* `TASK_ID`: [required]

**Options**:

* `--help`: Show this message and exit.

### `ai-team task unblock`

Set a blocked task back to the status it had before it was blocked.

**Usage**:

```console
$ ai-team task unblock [OPTIONS] TASK_ID
```

**Arguments**:

* `TASK_ID`: [required]

**Options**:

* `--help`: Show this message and exit.

### `ai-team task block`

Set a task to blocked and record the blocking reason in its Work Log.

**Usage**:

```console
$ ai-team task block [OPTIONS] TASK_ID
```

**Arguments**:

* `TASK_ID`: [required]

**Options**:

* `--reason TEXT`: [required]
* `--help`: Show this message and exit.

### `ai-team task set-status`

Set a task to any allowed status.

**Usage**:

```console
$ ai-team task set-status [OPTIONS] TASK_ID STATUS:{planned|pending|in-progress|blocked|completed|cancelled}
```

**Arguments**:

* `TASK_ID`: [required]
* `STATUS:{planned|pending|in-progress|blocked|completed|cancelled}`: One of: planned, pending, in-progress, blocked, completed, cancelled  [required]

**Options**:

* `--reason TEXT`: Recorded as a Work Log entry.
* `--help`: Show this message and exit.

## `ai-team tracker`

Inspect the local work-item tracker.

**Usage**:

```console
$ ai-team tracker [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--help`: Show this message and exit.

**Commands**:

* `path`: Print the absolute tracker folder shared...

### `ai-team tracker path`

Print the absolute tracker folder shared by every worktree of this repository.

**Usage**:

```console
$ ai-team tracker path [OPTIONS]
```

**Options**:

* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

## `ai-team validate`

Validate artifact metadata, cross-references, and feature-spec structure.

**Usage**:

```console
$ ai-team validate [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--all`: Validate all artifact types.
* `--tasks`: Validate tasks only.
* `--bugs`: Validate bugs only.
* `--specs`: Validate specs only.
* `--adrs`: Validate ADRs only.
* `--change-requests`: Validate change requests only.
* `--plan TEXT`: Check the task plan of this spec or change-request instead: dependencies, shared files, placeholder text and verification methods.
* `--json`: Emit JSON output.
* `--help`: Show this message and exit.

