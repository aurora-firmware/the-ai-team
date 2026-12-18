<!-- GENERATED FILE — do not edit by hand.
     Regenerate with: bash cli/scripts/gen_docs.sh -->

# `ai-team`

```text
usage: ai-team [-h] [-V] COMMAND ...

Manage AI-team artifacts: specs, tasks, bugs, and ADRs.

options:
  -h, --help        show this help message and exit
  -V, --version     Print the ai-team version and exit.

commands:
  COMMAND
    adr             Create and manage ADR artifacts.
    bug             Create and manage bug artifacts.
    change-request  Create and manage change-request artifacts.
    check-layout    Check the repository layout and report actionable findings.
    list            List tasks, bugs, specs, and change requests.
    log             Append a dated entry to a task or bug file.
    next            Pick the next work item a loop works on.
    plan            Work on the task plan of a spec or change-request.
    report          Write a Gate 5 progress report.
    review-package  Write the review package of a task or bug branch.
    show            Show an artifact by identifier.
    spec            Create and manage specification artifacts.
    stage           Read or record the review-cycle stage of a task or bug.
    status          Show a Gate 5 status summary.
    task            Create and manage task artifacts.
    tracker         Inspect the local work-item tracker.
    validate        Validate artifact metadata, cross-references, and feature-spec structure.
```

## `ai-team adr`

```text
usage: ai-team adr [-h] COMMAND ...

Create and manage ADR artifacts.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    new       Create a new ADR artifact from the bundled template.
```

## `ai-team adr new`

```text
usage: ai-team adr new [-h] [--status {proposed,accepted,superseded}] [--supersedes SUPERSEDES]
                       [--json]
                       TITLE

Create a new ADR artifact from the bundled template.

positional arguments:
  TITLE

options:
  -h, --help            show this help message and exit
  --status {proposed,accepted,superseded}
                        Initial status; pass 'proposed' when the decision awaits the product
                        owner. (default: accepted)
  --supersedes SUPERSEDES
  --json                Emit JSON output.
```

## `ai-team bug`

```text
usage: ai-team bug [-h] COMMAND ...

Create and manage bug artifacts.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    new       Create a new open bug in the tracker from the bundled template.
    start     Claim an open bug: check out its branch and set it to in-progress.
    resolve   Set an in-progress bug to resolved.
    unblock   Set a blocked bug back to the status it had before it was blocked.
    block     Set a bug to blocked and record the blocking reason in its Work Log.
```

## `ai-team bug new`

```text
usage: ai-team bug new [-h] [--severity {critical,high,medium,low}] [--task TASK] [--json] TITLE

Create a new open bug in the tracker from the bundled template.

positional arguments:
  TITLE

options:
  -h, --help            show this help message and exit
  --severity {critical,high,medium,low}
                        (default: medium)
  --task TASK
  --json                Emit JSON output.
```

## `ai-team bug start`

```text
usage: ai-team bug start [-h] BUG_ID

Claim an open bug: check out its branch and set it to in-progress. A bug whose task is on a plan
branch that still exists is claimed on that branch. Any other bug gets a branch of its own from
the integration branch. The branch and its base commit are recorded.

positional arguments:
  BUG_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team bug resolve`

```text
usage: ai-team bug resolve [-h] BUG_ID

Set an in-progress bug to resolved.

positional arguments:
  BUG_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team bug unblock`

```text
usage: ai-team bug unblock [-h] BUG_ID

Set a blocked bug back to the status it had before it was blocked.

positional arguments:
  BUG_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team bug block`

```text
usage: ai-team bug block [-h] --reason REASON BUG_ID

Set a bug to blocked and record the blocking reason in its Work Log.

positional arguments:
  BUG_ID

options:
  -h, --help       show this help message and exit
  --reason REASON
```

## `ai-team change-request`

```text
usage: ai-team change-request [-h] COMMAND ...

Create and manage change-request artifacts.

options:
  -h, --help    show this help message and exit

commands:
  COMMAND
    new         Create a new change-request in the tracker from the bundled template.
    set-status  Set a change-request to pending, approved, or rejected.
```

## `ai-team change-request new`

```text
usage: ai-team change-request new [-h] [--json] TITLE

Create a new change-request in the tracker from the bundled template.

positional arguments:
  TITLE

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team change-request set-status`

```text
usage: ai-team change-request set-status [-h] CR_ID {pending,approved,rejected}

Set a change-request to pending, approved, or rejected.

positional arguments:
  CR_ID
  {pending,approved,rejected}

options:
  -h, --help            show this help message and exit
```

## `ai-team check-layout`

```text
usage: ai-team check-layout [-h]

Run all repository layout checks without changing the repository, and report actionable findings.

options:
  -h, --help  show this help message and exit
```

## `ai-team list`

```text
usage: ai-team list [-h] COMMAND ...

List tasks, bugs, specs, and change requests.

options:
  -h, --help         show this help message and exit

commands:
  COMMAND
    tasks            List tasks from the tracker.
    bugs             List bugs from the tracker.
    specs            List specs from the project specs folder.
    change-requests  List change requests from the tracker.
```

## `ai-team list tasks`

```text
usage: ai-team list tasks [-h] [--state STATE] [--plan PLAN] [--json]

List tasks from the tracker.

options:
  -h, --help     show this help message and exit
  --state STATE  Filter by task status.
  --plan PLAN    Filter by the plan (spec or change-request ID).
  --json         Emit JSON output.
```

## `ai-team list bugs`

```text
usage: ai-team list bugs [-h] [--state STATE] [--json]

List bugs from the tracker.

options:
  -h, --help     show this help message and exit
  --state STATE  Filter by bug status.
  --json         Emit JSON output.
```

## `ai-team list specs`

```text
usage: ai-team list specs [-h] [--state STATE] [--json]

List specs from the project specs folder.

options:
  -h, --help     show this help message and exit
  --state STATE  Filter by spec status.
  --json         Emit JSON output.
```

## `ai-team list change-requests`

```text
usage: ai-team list change-requests [-h] [--state STATE] [--json]

List change requests from the tracker.

options:
  -h, --help     show this help message and exit
  --state STATE  Filter by change-request status.
  --json         Emit JSON output.
```

## `ai-team log`

```text
usage: ai-team log [-h] [--file PATH] [--re-review] ITEM_ID ENTRY

Append the text under the entry's heading and record the stage it leads to. The text is read from
stdin, or from --file. A missing section is created. Headings inside the text are pushed below the
entry's own, so the text cannot end the section it is appended to.

positional arguments:
  ITEM_ID      Task or bug ID.
  ENTRY        One of: session, diagnosis, guidance, amendment, spec-amendment, deviation,
               escalation, note

options:
  -h, --help   show this help message and exit
  --file PATH  Read the entry text from this file instead of stdin.
  --re-review  Mark a guidance entry as needing a new review.
```

## `ai-team next`

```text
usage: ai-team next [-h] COMMAND ...

Pick the next work item a loop works on.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    items     Pick the next work item across tasks and bugs.
    tasks     Pick the next task.
    bugs      Pick the next bug.
```

## `ai-team next items`

```text
usage: ai-team next items [-h] [--json]

Pick the next work item across tasks and bugs: an in-progress one to resume, else the one with the
highest priority or severity, a bug before a task of the same rank, then the oldest.

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team next tasks`

```text
usage: ai-team next tasks [-h] [--json]

Pick the next task: an in-progress one to resume, else the pending task with the highest priority,
then the oldest, that waits for nothing: its depends-on tasks are completed, its plan has no
blocked task, and no dependency is in another plan that is still open.

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team next bugs`

```text
usage: ai-team next bugs [-h] [--json]

Pick the next bug: an in-progress one to resume, else the open bug with the highest severity, then
the oldest.

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team plan`

```text
usage: ai-team plan [-h] COMMAND ...

Work on the task plan of a spec or change-request.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    activate  Set every planned task of a plan to pending, and print their IDs.
```

## `ai-team plan activate`

```text
usage: ai-team plan activate [-h] PLAN_ID

Set every planned task of a plan to pending, and print their IDs.

positional arguments:
  PLAN_ID     Spec or change-request ID of the plan.

options:
  -h, --help  show this help message and exit
```

## `ai-team report`

```text
usage: ai-team report [-h] [--out PATH]

Write a Gate 5 progress report from the bundled template, and print its path.

options:
  -h, --help  show this help message and exit
  --out PATH  Override destination path.
```

## `ai-team review-package`

```text
usage: ai-team review-package [-h] ITEM_ID

Write the review package for the checked-out work item branch and print its path. The package
holds the commits, the changed files and the diff of the item's own change, plus the diff since
the previous package when there was one. On a plan branch the change starts at the item's base
commit, so the earlier tasks of the plan are left out; on a branch of its own it is the diff
against the integration branch. It lives in the tracker and is never committed.

positional arguments:
  ITEM_ID     Task or bug ID.

options:
  -h, --help  show this help message and exit
```

## `ai-team show`

```text
usage: ai-team show [-h] [--json] IDENTIFIER

Show an artifact file by ID or slug fragment.

positional arguments:
  IDENTIFIER

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team spec`

```text
usage: ai-team spec [-h] COMMAND ...

Create and manage specification artifacts.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    new       Create a new specification artifact from the bundled template.
```

## `ai-team spec new`

```text
usage: ai-team spec new [-h] [--author AUTHOR]
                        [--status {draft,review,approved,superseded,withdrawn}] [--overview]
                        [--bootstrap] [--json]
                        [TITLE]

Create a new specification artifact from the bundled template.

positional arguments:
  TITLE                 Spec title. Optional with --overview or --bootstrap.

options:
  -h, --help            show this help message and exit
  --author AUTHOR       (default: planner)
  --status {draft,review,approved,superseded,withdrawn}
                        (default: draft)
  --overview            Create the S-000 system overview from the system-overview template.
  --bootstrap           Create the project bootstrap spec from the bootstrap template.
  --json                Emit JSON output.
```

## `ai-team stage`

```text
usage: ai-team stage [-h] ITEM_ID [STAGE]

Print the stage of a work item, or record a new one. The stage is where a loop re-enters the cycle
when it resumes the item.

positional arguments:
  ITEM_ID     Task or bug ID.
  STAGE       Stage to record, one of: diagnose, implement, review, verdict, integrate

options:
  -h, --help  show this help message and exit
```

## `ai-team status`

```text
usage: ai-team status [-h] [--json]

Show a Gate 5 status summary.

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team task`

```text
usage: ai-team task [-h] COMMAND ...

Create and manage task artifacts.

options:
  -h, --help    show this help message and exit

commands:
  COMMAND
    new         Create a new task in the tracker from the bundled template.
    start       Claim a pending task: check out its branch and set it to in-progress.
    complete    Set an in-progress task to completed.
    unblock     Set a blocked task back to the status it had before it was blocked.
    block       Set a task to blocked and record the blocking reason in its Work Log.
    set-status  Set a task to any allowed status.
```

## `ai-team task new`

```text
usage: ai-team task new [-h] [--priority {critical,high,medium,low}]
                        [--assigned-role ASSIGNED_ROLE] [--spec SPEC] [--plan PLAN]
                        [--status {planned,pending}] [--depends-on DEPENDS_ON]
                        [--tier {cheap,standard,top}] [--json]
                        TITLE

Create a new task in the tracker from the bundled template.

positional arguments:
  TITLE

options:
  -h, --help            show this help message and exit
  --priority {critical,high,medium,low}
                        (default: medium)
  --assigned-role ASSIGNED_ROLE
                        (default: unassigned)
  --spec SPEC           Source spec or change-request ID.
  --plan PLAN           Spec or change-request ID of the plan that introduces the task.
  --status {planned,pending}
                        'planned' keeps the task out of /dev-loop until its plan passes Gate 2.
                        (default: pending)
  --depends-on DEPENDS_ON
                        ID of a task that must be completed first; repeat for several.
  --tier {cheap,standard,top}
                        Model tier the Developer runs on. A task with none runs on 'standard'.
  --json                Emit JSON output.
```

## `ai-team task start`

```text
usage: ai-team task start [-h] TASK_ID

Claim a pending task: check out its branch and set it to in-progress. A task with a plan is
claimed on its plan's branch, feature/<plan>, which is created from the integration branch when
the plan has none. Any other task gets a branch of its own. The branch and its base commit are
recorded.

positional arguments:
  TASK_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team task complete`

```text
usage: ai-team task complete [-h] TASK_ID

Set an in-progress task to completed.

positional arguments:
  TASK_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team task unblock`

```text
usage: ai-team task unblock [-h] TASK_ID

Set a blocked task back to the status it had before it was blocked.

positional arguments:
  TASK_ID

options:
  -h, --help  show this help message and exit
```

## `ai-team task block`

```text
usage: ai-team task block [-h] --reason REASON TASK_ID

Set a task to blocked and record the blocking reason in its Work Log.

positional arguments:
  TASK_ID

options:
  -h, --help       show this help message and exit
  --reason REASON
```

## `ai-team task set-status`

```text
usage: ai-team task set-status [-h] [--reason REASON]
                               TASK_ID {planned,pending,in-progress,blocked,completed,cancelled}

Set a task to any allowed status.

positional arguments:
  TASK_ID
  {planned,pending,in-progress,blocked,completed,cancelled}

options:
  -h, --help            show this help message and exit
  --reason REASON       Recorded as a Work Log entry.
```

## `ai-team tracker`

```text
usage: ai-team tracker [-h] COMMAND ...

Inspect the local work-item tracker.

options:
  -h, --help  show this help message and exit

commands:
  COMMAND
    path      Print the absolute tracker folder shared by every worktree of this repository.
```

## `ai-team tracker path`

```text
usage: ai-team tracker path [-h] [--json]

Print the absolute tracker folder shared by every worktree of this repository.

options:
  -h, --help  show this help message and exit
  --json      Emit JSON output.
```

## `ai-team validate`

```text
usage: ai-team validate [-h] [--specs] [--plan PLAN] [--json]

Validate artifact metadata, cross-references, and feature-spec structure.

options:
  -h, --help   show this help message and exit
  --specs      Validate specs only.
  --plan PLAN  Check the task plan of this spec or change-request instead: dependencies, shared
               files, placeholder text and verification methods.
  --json       Emit JSON output.
```
