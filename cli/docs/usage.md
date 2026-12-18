# ai-team CLI Usage Guide

This guide covers installation, setting up a project, daily workflows, the
project settings and folder structure, and a maintainer section. For an exhaustive list
of every command, flag, and argument, see [commands.md](commands.md).

---

## Table of Contents

1. [Development warning](#development-warning)
2. [Installation](#installation)
3. [Setting up a project](#setting-up-a-project)
4. [Daily Workflows](#daily-workflows)
5. [Project Settings and Folder Structure](#project-settings-and-folder-structure)
6. [For Maintainers](#for-maintainers)

---

## Development warning

For every invocation, `ai-team` emits this warning exactly once:

```text
Warning: ai-team is under development. Please report issues at https://github.com/aurora-firmware/the-ai-team/issues
```

The warning goes to stderr for help, version, successful commands, failed
commands, and commands that emit JSON. Normal human-readable and JSON output
remains on stdout, so redirect or parse stdout without including the warning.

---

## Installation

**Requirements:** Python 3.14 or later for a standalone install; the CLI itself needs nothing but Python: it declares no other package. The Claude Code plugin and the pi extension need neither Python nor uv installed: their `ai-team` command runs the CLI through [uv](https://docs.astral.sh/uv/), and fetches uv on first use when it is missing, which needs `curl`.
The pi extension also needs pi 1.10.0 or newer.

### With the Claude Code plugin

In Claude Code, run:

```text
/plugin install ai-team --marketplace aurora-firmware/the-ai-team
```

The plugin (`plugin/` in this repository, listed by `.claude-plugin/marketplace.json`) puts `plugin/bin/ai-team` on the PATH of Claude's Bash tool, after your own PATH entries. It runs the release wheel whose version is the plugin's `version` through `uvx`, so `ai-team` is available to Claude, not in your own terminal. With no uv on the PATH, it first downloads one pinned uv release into your cache folder (`~/.cache/ai-team/uv/`, or under `XDG_CACHE_HOME`), once, checks it against a checksum, and prints one line on stderr saying so; when it cannot, it names the cause and exits 127. An `ai-team` you installed yourself runs instead. A SessionStart hook tells Claude, in a project with `.ai-team.toml`, when another `ai-team` runs instead of the plugin's, and when `.claude/agents/` or `.claude/skills/` holds an exported copy of an agent or skill the plugin ships (left by ai-team 1.x), which can be deleted.

The plugin is also the only source of the agents and skills, for Claude Code and for the pi extension, which reads the same files.
Claude Code offers them as `ai-team:<name>` (`ai-team:dev-loop`, `ai-team:developer`), and each agent preloads its skills by that name (`skills: ai-team:using-ai-team ai-team:tdd ...`).
They live in `plugin/agents/` and `plugin/skills/`; the CLI package carries none of them, and no command exports or copies them.
A plugin release ships the agents, skills and CLI of one version.

In a project with `.ai-team.toml`, the plugin also shows a work board, read from `ai-team status --json` and the `ai-team list ... --json` commands with the same `ai-team` Claude runs:

- **A line above the prompt:** how many approved specs have all their tasks done, tasks done out of tasks planned, tasks in progress and open bugs; `⚑ N need you` when something waits on the product owner; and the role at work, in its own colour (`Developer on T-014 4m`).
- **`/ai-team:board`**, a pane with the task and bug counts, a **Needs you** section (blocked tasks and bugs, change-requests waiting for approval, specs waiting for Gate 1), the roles at work, a progress bar per approved spec and change-request (its tasks done out of its tasks planned, cancelled tasks left out), the tasks in progress, the critical and high bugs, the open bugs, the next pending tasks and the change-requests in flight. Press an item to read its file in the pane, formatted; **Back to the board** returns.
- **Toasts** when an item changes state: a task completed, an item blocked, a change-request waiting for approval, a new item.
- **`/ai-team:changes`**, which lists every item this session changed.

A spec counts as done when all its tasks are completed; one whose tasks were never tracked shows "no tracked tasks". The board refreshes every minute, right after Claude runs an `ai-team` command that changes state (`task`, `bug`, `change-request`, `spec` or `adr`), and when a role subagent reports. `/ai-team:board` and `/ai-team:changes` are the plugin's two skills (`plugin/skills/`); the board answers them itself, so they reach the model only where the board is not loaded, and then summarise `ai-team status` instead. Its code is a hooks module, `plugin/hooks/board.tsx`, with its tests in `plugin/hooks/board.test.tsx` (`claude plugin test plugin`). The terminal draws no Claude Code theme, so the board's colours are its own.

### With the pi extension

The ai-team also runs in the [pi agent](https://pi.dev), from the same roles and skills as in Claude Code.
Install the extension once, for your user:

```bash
pi install git:github.com/aurora-firmware/the-ai-team
```

To install a release instead of the repository's default branch, add its tag, with no `v` prefix: `pi install git:github.com/aurora-firmware/the-ai-team@<release tag>`.
The install adds no file to your projects.
pi pins a tag: `pi update --extensions` keeps an install at its tag, so to move to another release, run `pi remove git:github.com/aurora-firmware/the-ai-team@<old tag>` and install the new tag.
Without a tag, `pi update --extensions` brings the install to the head of the default branch.
`pi list` shows what is installed; pi's own documentation has the other package commands.

Like the plugin, the extension runs the `ai-team` CLI release of its own version through `uvx`, and fetches uv on first use when it is missing.
When pi starts in a git repository with no ai-team project, it shows one notice that points to `/ai-team:setup`.
The extension puts its CLI in front of the PATH pi runs with, for the agent's shell commands and for its own `ai_team` tool, so it runs before an `ai-team` you installed yourself: the other order than in Claude Code.
The agent also has a tool, `ai_team`, that runs the same CLI with the arguments it gives, and a tool, `ai_team_session`, that moves the work from one role's conversation to another's.
A third tool, `open_file`, opens a file for you when you ask the agent to.
None of them is a command you type.

In a git repository, set the project up with `/ai-team:setup`, as [Setting up a project](#setting-up-a-project) describes.

**Commands.**

| Command | What it does |
|---|---|
| `/ai-team:<skill> [arguments]` | Runs a skill, under its name in Claude Code (`/ai-team:work-loop`, `/ai-team:new-bug The list is empty`). Every skill a user can start is offered, except `board` and `changes`, which Claude Code's interface needs |
| `/ai-models` | Shows the model and thinking level of each tier, and lets you set or clear one, from the models available to you in pi |
| `/open <file>` | Shows a Markdown file rendered, and scrollable, beside the conversation (`q` closes it); opens an HTML file in the default browser. Any other file is refused |
| `/edit <file>` | Opens any text file in your editor |
| `/board` | Shows the board: what the agent is working on, and the project's files with a preview. Left on an empty prompt opens it too |

A path is read from the project folder.
The roles and skills are read again before each run, so a role or skill you change with `/edit` is used from the next run, with no reload.

**Reading a file beside the conversation.**
pi stays usable while a Markdown file is open. Where the file opens depends on where pi runs:

| Where pi runs | Where the file opens |
|---|---|
| In tmux | In a pane beside pi. `/open` gives it the keyboard, and closing it gives the keyboard back to pi |
| In a terminal on a Linux desktop that has the `x-terminal-emulator` command, as Debian and Ubuntu do | In a new terminal window |
| Anywhere else, or when the pane or window cannot be opened | Inside pi, which is usable again once you close the file (Esc or `q`) |

The pane and the window need `less`, and its keys work there, such as `/` to search.
The file is shown as it was when you opened it: open it again to see a later change, or after you resize the pane.

You can also ask the agent to open a file ("open the report"). In tmux the keyboard then stays with pi.
The agent does not use the view inside pi: where that is the only one, it asks you to type `/open <file>`.
When the browser cannot be started or ends with an error, pi tells you, or tells the agent if it opened the file.

**Roles and the conversation.**
The roles and skills tell the agent when to start a role.
Each role works in a conversation of its own, and the extension moves between them: the role's instructions are in its conversation only, and its report goes back to the conversation that started it.
The footer of pi shows the role at work, or `main` in the main conversation.
Only the main conversation starts a role, and only one role works at a time, on one work item.
A role whose run ends with no report is asked for it once, and then pi tells you which role returned none.
A Planner whose last answer holds a question mark has ended with a question for you, and pi waits for your answer.
If you interrupt a run, nothing the agent had asked for runs until you write.

**The board.**
`/board`, or Left on an empty prompt, covers the conversation with two sections and a preview; the agent keeps working meanwhile.
Now names the role at work and lists the tasks and bugs in progress, each task with its plan and its spec.
Files lists the folder pi runs in, with what git ignores, and without `.git`.
The preview shows the selected file: Markdown rendered, other text as it is, and a line saying why for a file that is not text or is larger than 1 MB.
Under 100 columns the board shows one pane, and the preview takes the list's place while it has the keyboard.

| Key | What it does |
|---|---|
| Up, Down | Move the selection through Now and then Files, or scroll the preview while it has the keyboard |
| Tab | Switches between Now and Files |
| Right, Enter | Go into a folder, or give the preview the keyboard. Enter on an HTML file opens it in the browser |
| PgUp, PgDn, Home, End | Scroll the preview while it has the keyboard |
| Left | From the preview, back to the list; in Files, the folder above; at the folder pi runs in, or in Now, closes the board |
| `e` | Edits the selected file, as `/edit` does |
| Esc, `q` | Close the board |

**Model tiers.**
A role runs on a tier: `cheap`, `standard` or `top`.
The agent names the tier when it starts the role, and otherwise the role's definition does (its `model` field: `haiku` is `cheap`, `sonnet` is `standard`, `opus` is `top`).
`/ai-models` stores your choice in `ai-team.json` in pi's own folder, so it applies to every project and survives a restart, and no project file changes.
A tier you have not set, and a tier whose model pi no longer offers, run on the model of the main conversation; for the second, pi also tells you.
When the role returns, the main conversation has its own model again.

**Editor.**
`/edit` runs the editor named by the `VISUAL` variable, else `EDITOR`, else `nano`; when none can run, it asks you to set `EDITOR`.
The editor must return only when you close the file.
In tmux it opens in a window of its own and pi stays usable.
Outside tmux it has pi's terminal until you close it.

**Resuming after pi was closed.**
The tracker records each work item's stage.
Start pi in the project and run the loop again (`/ai-team:work-loop`): it continues the item that was in progress from its stage, and does not start it again.
What a role had said when pi stopped in the middle of an answer is not recovered.

**What pi does not have.**
There is no work board, no notice of a change of state and no `/ai-team:board` or `/ai-team:changes`; ask the agent for `ai-team status`, or run `/ai-team:status-report`.
Work does not run in parallel, and Windows is not supported.
The extension works in pi's terminal interface.

### From GitHub Releases

```bash
pipx install https://github.com/aurora-firmware/the-ai-team/releases/download/<tag>/ai_team-<version>-py3-none-any.whl
```

### From a local build

Clone this repository, then:

```bash
cd cli
uv build
pipx install --force dist/*.whl
```

The wheel carries the CLI and the artifact templates in
`cli/src/ai_team/templates/`. It carries no agent, skill, project skeleton or
guidance template: those are in `plugin/`. The build never reads the
repository's `.claude/` folder.

### Verify the install

```bash
ai-team --version
```

---

## Setting up a project

The agents and skills come from the plugin or the extension, and the CLI sets
nothing up.
In a Claude Code or pi session opened in the project's git repository, the product owner runs the setup skill:

```text
/ai-team:setup
```

Setup asks for each of the four required settings that `.ai-team.toml` lacks
(see [The `.ai-team.toml` marker](#the-ai-teamtoml-marker)) and records only the
answers the product owner gives. It then:

- writes what is missing of the project skeleton under `[project] dir`
  (`AGENTS.md`, `.gitignore`, `specs/`, `decisions/` and `docs/`), with the project folder filled in;
- adds the tracker folder to the root `.gitignore` when it lies inside the
  repository and git does not ignore it yet;
- offers the root `AGENTS.md` from a starter template when it is missing; it
  tells AI tools how to build, test and run your project;
- shows a difference and asks before replacing any existing file it ships, and
  never replaces one without a yes;
- ends by listing each key it recorded and each file it wrote, replaced or kept.

A key with no valid answer is not recorded, and nothing that needs it is
written. Setup stops before writing anything outside a git repository.

Run it again after a plugin or extension update: it keeps every key already set, asks only
for missing ones, and offers to refresh the shipped files that differ.
`ai-team check-layout` shows what is missing at any time.

---

## Daily Workflows

### Check the repository layout

Run the read-only layout diagnostic from anywhere inside a project:

```bash
ai-team check-layout
```

The command needs no setting. It runs three ordered validation levels:

1. **Level 1 — marker, keys and expected directories.** Reports a missing or
   unparsable `.ai-team.toml` (a finding that names no key), or else each of the
   four required keys that is missing, empty or invalid, naming the key and the constraint its value
   breaks, with `/ai-team:setup` as the fix. A check that needs a missing value
   is reported as not completed, and the other checks run. Otherwise it checks the
   configured project directory and every directory of the project skeleton
   (extra directories are allowed), and reports a tracker folder that lies inside
   the repository but is not ignored by git.
2. **Level 2 — artifact names and frontmatter.** Checks managed specs and
   decisions in the project directory, and tasks, bugs, and change requests in
   the tracker, for the expected filename and required frontmatter. Tasks, bugs,
   and change requests must have an allowed `status` value; specs and decisions
   must have a `status` field.
3. **Level 3 — root guidance.** Requires root `AGENTS.md`. It must contain
   non-placeholder `Build and Install`, `Test`, `Run`, `Lint and Format`, and
   `Key Conventions` guidance.

Each finding reports `Level`, `Path`, `Problem`, and `Suggested fix`. Findings
are ordered by level and then path. A clean repository prints an explicit
success message and returns exit code 0; one or more findings are all reported
before the command returns exit code 1.

`check-layout` only observes the repository: it does not repair, create, move,
rename, rewrite, or delete files or directories. Suggested fixes are guidance
for the user, and no project guidance command is executed.

### Create and ship a task

```bash
# 1. Create a new pending task
ai-team task new "Add user onboarding flow" --priority high --assigned-role developer

# 2. Start work (sets status: in-progress)
ai-team task start T-001

# 3. Mark complete (sets status: completed)
ai-team task complete T-001
```

If a task gets stuck:

```bash
# Block with a reason
ai-team task block T-001 --reason "Waiting for API contract from backend team"

# Unblock when the blocker is resolved (restores the status it had before block)
ai-team task unblock T-001
```

`block` records the status the item had in a `blocked_from` frontmatter field,
and `unblock` restores that status and removes the field. An item blocked
without that record (for example by a hand edit) unblocks to `in-progress`.

An option value that starts with `-` is written with `=`, here and for every
other option: `--reason=-x`, not `--reason -x`.

List all tasks (all states) or filter by state:

```bash
ai-team list tasks
ai-team list tasks --state in-progress
```

Show a specific task (its Markdown file, as written):

```bash
ai-team show T-001
```

### File and resolve a bug

```bash
# 1. File a new bug
ai-team bug new "Login crashes on empty token" --severity high

# 2. Start investigation (sets status: in-progress)
ai-team bug start B-001

# 3. Resolve when fixed (sets status: resolved)
ai-team bug resolve B-001
```

If a bug is deferred, block it the same way as a task; the bug-fix loop skips
it until it is unblocked:

```bash
# Block with a reason (sets status: blocked)
ai-team bug block B-001 --reason "Deferred until the payment provider fixes its API"

# Unblock when the blocker is resolved (restores the status it had before block,
# so a bug deferred while open comes back open)
ai-team bug unblock B-001
```

List bugs:

```bash
ai-team list bugs
ai-team list bugs --state open
```

### Commands the loops use

The development and bug-fix loops keep their bookkeeping through these
commands instead of editing work item files by hand. They are plain commands,
and work the same when you run them yourself.

```bash
# Which item comes next: resume an in-progress one, else claim by priority, age and dependencies
ai-team next tasks --json
ai-team next bugs --json

# Record what a task waits for, and the model tier it is sized for, when creating it
ai-team task new "Add the export endpoint" --depends-on T-004 --depends-on T-006
ai-team task new "Build the export slice" --plan S-012 --tier top

# Claim an item: set it in-progress, check out its branch, record both
ai-team task start T-007
ai-team bug start B-002

# Append a dated entry (text on stdin, or --file)
ai-team log T-007 session < handoff.md
ai-team log B-002 diagnosis --file diagnosis.md
echo "Park F2; fix F1." | ai-team log T-007 guidance --re-review

# Read or record where the review cycle re-enters when the item is resumed
ai-team stage T-007
ai-team stage T-007 integrate

# Write the diff the Reviewer reads; prints the package path
ai-team review-package T-007

# Gate 2: mechanical checks of a plan, then activation
ai-team validate --plan S-012
ai-team plan activate S-012
```

These commands follow four rules, so that a badly written work item never
breaks a loop run:

- **They decide on frontmatter only.** The fields are `depends-on`, `plan`, a
  bug's `task`, `branch`, `base-commit`, `stage` and `reviewed-through`, and the
  CLI writes them. The body of a work item is prose; the CLI appends to it and
  reads no decision from it. A dependency written only under `## Dependencies`
  is not seen by `next`. Git is read only to check out a branch and to find a
  package's range, with one exception: `bug start` reads whether a plan branch
  still exists to decide which kind of branch the bug goes on.
- **Every write is whole and atomic.** A command parses the file before it
  writes, so a failure leaves the file as it was.
- **One unreadable file costs one item.** `next`, `list` and `status` skip a
  file they cannot parse. `next <kind> --json` and `status --json` return it in an
  `invalid` list with its path and the reason; `list` and the text form of
  `status` name it on stderr.
- **Appending tolerates the body.** `log` creates a missing section, and moves
  headings inside the text below the entry's own heading. `validate --plan`
  reads task bodies and reports what it cannot parse as a finding.

`ai-team next tasks --json`, `next bugs --json` and `next items --json` (tasks
and bugs as one queue) return one object:

| Field | Meaning |
|---|---|
| `action` | `resume`, `claim`, or `null` when nothing can run |
| `kind` | With `next items` only: `task` or `bug`, the kind of the selected item |
| `item` | The selected item: its frontmatter fields and `path`, or `null` |
| `waiting` | Pending tasks held back, each with `id` and the `waits_for` IDs |
| `blocked` | IDs of the blocked items |
| `invalid` | Files that could not be read, each with `path` and `reason` |

**Which branch `start` checks out.** `task start` and `bug start` always claim
on a branch, and need `[git] integration_branch`. To change a task's status with no
branch, use `task set-status`.

| Item | Branch | Base commit recorded |
|---|---|---|
| Task with a `plan` | `feature/<plan-id>-<slug>`, the file stem of the spec or change-request. Created from the integration branch when the plan has none, checked out otherwise | The head of that branch at the claim |
| Bug whose `task` is on a plan branch that still exists | That plan branch | The head of that branch at the claim |
| Any other task or bug | `task/<id>-<slug>` or `bug/<id>-<slug>`, created from the integration branch | The head of the integration branch |

A task whose `plan` names no spec or change-request, and a bug whose `task`
names no task, are refused, and nothing changes.

**What `review-package` holds.** The item's own change: on a plan branch, the
commits since the item's base commit, without the earlier tasks of the plan;
on a branch of its own, the diff against the integration branch, also after
the branch was synced with it.

**What a task waits for.** `next` holds a pending task back, and lists it under
`waiting`, when:

- a task it depends on is not `completed`;
- a task of its own plan is `blocked`;
- it depends on a completed task of another plan that is still open. A plan is
  open while one of its tasks is not `completed` or `cancelled`, or a bug that
  names one of its tasks is not `resolved`.

No field records that a plan's branch was merged. The loop integrates a plan
branch when its last task is completed, before it selects again, and at its
next start when a run stopped in between. On a plan branch a task is
therefore `completed` when its review passes, before its change reaches the
integration branch.

**The tier.** `--tier` takes `cheap`, `standard` or `top`. The CLI only stores
it: the loop dispatches the Developer on it, and reads a task with no `tier`
as `standard`. `ai-team validate` reports any other value.

`ai-team status --json` also reports `phase` (`mvp` or `evolution`),
`product_version` (the latest `X.Y.Z` or `vX.Y.Z` tag merged into the release
branch, or `null`), `baseline_test_command` and `invalid`.

### Create a spec or ADR

```bash
# New specification (lands in <project dir>/specs/ as S-NNN-<slug>.md)
ai-team spec new "Billing reconciliation" --author "planner" --status draft

# New Architecture Decision Record (lands in <project dir>/decisions/), created accepted
ai-team adr new "Use PostgreSQL for ledger storage"

# An ADR that awaits the product owner's decision is created proposed
ai-team adr new "Move ledger to event sourcing" --status proposed
```

`spec new` writes a draft scaffold of a feature spec. The spec-writing agent
fills it through the plugin's `new-spec` skill, which follows the authoring
contract in the framework's spec authoring guide.

### System overview (S-000)

S-000 is the project's system overview. Create it once with:

```bash
ai-team spec new --overview
```

The title is optional with `--overview`; the spec is created from the
system-overview template. Agents can do the same through the
`new-system-overview` skill.

When a project has no S-000, `validate`, `report`, `status` and the `new`
commands (`task new`, `bug new`, `change-request new`, `spec new`, `adr new`) print an
advisory hint to stderr: "this project has no system overview (S-000)". The
hint is always on, never changes stdout or exit codes, and disappears once
S-000 exists.

`ai-team spec new --bootstrap` creates the project bootstrap spec from the
framework's fixed contract: what must be true before feature work starts (the
project builds, its tests run, the project guidance names the commands and the
project's documents). It names no technology. The Architect proposes the
technology answers and the product owner settles them with the spec's approval.
The title is optional.

S-000 itself has no task plan. A task whose `spec` is `S-000`, created by an
earlier version of the framework, stays valid: `validate` does not report it.

### File a change request

Change requests capture proposed changes before they are planned as tasks.
They land in the local tracker's `change-requests/` folder (outside version control) with a `CR-NNN-<slug>.md` filename.

```bash
# Create a new pending change request (lands in the tracker)
ai-team change-request new "Revamp onboarding flow"

# Emit machine-readable output for agent use
ai-team change-request new "Revamp onboarding flow" --json

# Record the product owner's decision
ai-team change-request set-status CR-001 approved
```

Tasks, bugs, and change-requests all live in the local tracker; `ai-team tracker path`
prints its location. Their state is the frontmatter `status` field, changed with
`ai-team task set-status`, `ai-team change-request set-status` or the
`start`/`complete`/`block`/`unblock`/`resolve` commands — never by moving files.

List change requests and specs:

```bash
ai-team list change-requests
ai-team list specs
```

### Generate a Gate 5 status report

Gate 5 is the product owner's release sign-off at the end of each increment:
the product owner sees the product run, merges the integration branch
(`[git] integration_branch`) into the release branch
(`[git] release_branch`), and tags the release. These two
commands give the context needed:

```bash
# Inline summary in the terminal
ai-team status

# Write a full progress report to <project dir>/docs/reports/
ai-team report

# Override the output path
ai-team report --out /tmp/custom-report.md
```

`ai-team status` shows counts of active specs (neither superseded nor withdrawn, excluding the
S-000 overview), tasks in every state, bugs by state,
in-progress tasks, blocked tasks and bugs, and the unresolved (open,
in-progress or blocked) critical/high bugs.

`ai-team report` renders the same data into a markdown file using the bundled
report template. Its sign-off test-run line is left for whoever produces the
report to fill in with the project's test command, run on the integration
branch at sign-off, and its result. The `status-report` skill also fills the
release and phase, the open deferred requirements and, for the `1.0.0`
release, the MVP exit criteria.

### Validate artifacts

```bash
# Validate all artifact types
ai-team validate

# Validate specs only
ai-team validate --specs

# Check the task plan of a spec or change-request (Gate 2)
ai-team validate --plan S-012

# Emit JSON for scripting
ai-team validate --json
```

For feature specs in `review` or `approved` status, `validate --specs` also
checks the spec structure, ignoring comments and code:

- every required section is present once and is not empty (Amendment Log may be
  empty);
- Behavioral Requirements has at least one `REQ-NNN — Title` heading, numbered
  from 001, and each requirement that is not deferred states a SHALL or MUST
  obligation;
- Quality Requirements holds requirements or `None` followed by a reason;
- each requirement that is not deferred has `AC-NNN.M — Title` scenarios with
  matching numbers, nested under it, with content and a nonempty
  `**Verification:**` line;
- a deferred requirement, whose heading ends with ` (deferred)`, has one
  paragraph starting with a nonempty `**Deferred:**` intent
  (`spec-deferred-intent`) and no `####` scenarios (`spec-deferred-acceptance`);
  how to write one is in `guides/spec_authoring_guide.md`;
- requirement and scenario identifiers are unique, and no scenario sits outside
  a requirement;
- no TODO, TBD, TBR, or clarification placeholders, and no unchanged template
  headings, remain.

Drafts are not checked, and S-000 follows its separate system-overview
contract. These checks establish structure, not semantic completeness or product owner
approval.

Exit code is 1 if any error-level finding is reported.

---

## Project Settings and Folder Structure

Every command that reads or writes artifacts resolves the project root through
the **locator**, which tries three strategies in order:

1. **Explicit `root=` argument** — only when callers pass `root` programmatically.
2. **`AI_TEAM_ROOT` environment variable** — set this to override auto-detection
   in CI or scripts:
   ```bash
   export AI_TEAM_ROOT=/path/to/repo
   ```
3. **Walk up from `cwd` looking for `.ai-team.toml`** — the nearest one is the
   project. The CLI never takes a folder named `ai-team`, or any other folder,
   as the project in its place.

The CLI assumes no project setting. The settings come from `.ai-team.toml` and
have no default; the failures below say what to do.

### The `.ai-team.toml` marker

`.ai-team.toml` sits in the repository root. It marks the project root and holds
the project's settings. `/ai-team:setup` writes it, or you write it by hand.
Four keys are required, and none has a default:

```toml
[project]
dir = "docs/ai-team"

[tracker]
dir = ".ai-team"

[git]
integration_branch = "dev-agent"
release_branch = "main"

[test]
baseline = "uv run pytest"   # optional
```

| Key | What it is | Value |
|---|---|---|
| `[project] dir` | The folder holding the project's specs, ADRs and ai-team docs | A relative path inside the repository, at any depth, with no `..` |
| `[tracker] dir` | The local tracker folder for tasks, bugs and change-requests | A relative path (resolved as [Expected layout](#expected-layout) says), an absolute path or a `~` path |
| `[git] integration_branch` | The branch reviewed task and bug branches merge into | A branch name |
| `[git] release_branch` | The branch the integration branch merges into after the Gate 5 sign-off | A branch name |

An empty string counts as missing. Every other table and key is kept as the
project wrote it.

The optional `[test] baseline` key names the command that runs the project's
whole test suite. When it is set, the loops and `integrate` use it and do not
search the project guidance for a test command.

The agents and skills name the settings through the variables
`AI_TEAM_PROJECT_DIR`, `AI_TEAM_INTEGRATION_BRANCH` and `AI_TEAM_RELEASE_BRANCH`,
defined in the `using-ai-team` skill. They read the values from `.ai-team.toml`
when they need them, so changing a setting needs no refresh of the agents and
skills.

### What fails without a setting

A command that needs a key that is missing, empty or invalid exits 1, writes
nothing to stdout (with or without `--json`) and changes no file. Its stderr
message names the key as `[<table>] <key>`, says what the key is for and whether
it is missing or invalid, and says to record it in `.ai-team.toml` by asking the
product owner or running `/ai-team:setup`. A command needs a key when it reads or
writes what the key names:

| Key | Needed by commands that |
|---|---|
| `[project] dir` | read or write specs or ADRs (for example `list specs`, `spec new`, `show` of a spec, `validate`, `status`, `report`) |
| `[tracker] dir` | read or write tasks, bugs, change-requests or loop files (for example `list tasks`, `task new`, `show` of a task, `next`, `log`, `tracker path`, `status`) |
| `[git] integration_branch` | create a work branch from it or compare with it (`task start`, `bug start`, `review-package`) |
| `[git] release_branch` | report the product phase (`status`, `report`) |

A command that does not need the missing key runs as before. Two more failures:

- **No `.ai-team.toml`**, in the starting folder or above it (or in the folder
  `AI_TEAM_ROOT` names): every command except `check-layout`, `--help` and
  `--version` exits 1 with a stderr message that says no `.ai-team.toml` was found
  and that `/ai-team:setup` sets the project up.
- **A project folder that does not exist**: when `[project] dir` is valid but its
  folder is missing, a command that needs it exits 1 naming the folder and
  pointing to `/ai-team:setup`. The CLI does not look for another
  `.ai-team.toml` above the project.

`check-layout` is the exception to all three: it reports a missing marker or key
as a level 1 finding and runs the checks that do not need it.

### Expected layout

```
<repo-root>/
  .ai-team.toml               ← locator marker and settings; written by /ai-team:setup
  <project dir>/              ← artifact root ([project] dir)
    specs/                    ← feature specifications
      archive/                ← superseded and withdrawn specs (not created by setup;
                              │  spec IDs and validation also scan it)
    decisions/                ← Architecture Decision Records (ADR-NNN-*.md)
    docs/reports/             ← on-demand status reports (git-ignored by default)
  <tracker dir>/              ← local work-item tracker ([tracker] dir; git-ignored)
    tasks/                    ← T-NNN-*.md; state is the status field
    bugs/                     ← B-NNN-*.md; state is the status field
    change-requests/          ← CR-NNN-*.md; state is the status field
    review-packages/          ← loop scratch files: <id>.md review package
```

Tasks, bugs, and change-requests live in the tracker, outside version control.
A relative `[tracker] dir` resolves against the folder holding `.ai-team.toml`
in the repository's main working tree, so every git worktree shares one
tracker; `ai-team tracker path` prints the resolved folder. The development
and bug-fix loops write scratch review packages to
`<tracker>/review-packages/<id>.md`, locating the tracker with
`ai-team tracker path`.

Artifact filenames follow the patterns `T-NNN-<slug>.md` (tasks),
`B-NNN-<slug>.md` (bugs), `CR-NNN-<slug>.md` (change-requests), `S-NNN-<slug>.md`
(specs), and `ADR-NNN-<slug>.md` (ADRs). The CLI allocates the next sequential task, bug, and change-request ID
by scanning the tracker, and the next spec ID by
scanning `specs/` on the current branch. Legacy spec files without the `S-NNN-` prefix are
also accepted by validation.

### The `.ai-team.lock` sentinel

The first time `ai-team task new`, `bug new`, or `change-request new` runs, it
creates a sentinel file at `<tracker>/.ai-team.lock`, and `spec new` creates one
at `<project_dir>/.ai-team.lock`, to coordinate concurrent artifact-ID
allocation across processes and worktrees. This file is deliberately
never deleted: the lock is a kernel-level `flock` on the file, released
automatically when the holding process exits, so leaving the sentinel on disk
is harmless and removing it would reopen the race the lock exists to prevent.

`/ai-team:setup` writes `<project dir>/.gitignore` with a `.ai-team.lock` entry,
so the sentinel never shows up as untracked in `git status`, and a
`docs/reports/` entry that keeps on-demand status reports untracked.

---

## For Maintainers

### Module map

The `ai_team` package lives in `cli/src/ai_team/` and is structured as:

| Module / Package | Purpose |
|---|---|
| `ai_team.cli` | The command table (`build_parser()`, plain `argparse`) and the console-script entry point `main` (`ai-team`). |
| `ai_team.commands/` | One module per command or command group; `main` imports the one a command needs. |
| `ai_team.commands._shared` | Helpers shared by several command modules (not a command). |
| `ai_team.core/` | What the commands are built on. It imports the standard library only, and no command. |
| `ai_team.core.locator` | Project root resolution (three-strategy locator). |
| `ai_team.core.config` | Reads `.ai-team.toml`: the four required settings with their validity rules, and the failures a missing one, a missing marker or a missing project folder raises. |
| `ai_team.core.layout` | Layout contract and the `check-layout` levels. |
| `ai_team.core.tracker` | Local tracker: folder resolution and work-item lookup. |
| `ai_team.core.lock` | The `.ai-team.lock` sentinel for concurrent ID allocation. |
| `ai_team.core.ids` | Sequential ID allocation (`T-NNN`, `B-NNN`, etc.). |
| `ai_team.core.frontmatter` | The frontmatter the CLI reads and writes: the fences, the subset of forms, and a write that changes only its key's lines (S-006 REQ-019). |
| `ai_team.core.fs` | Artifact file read/write helpers. |
| `ai_team.core.git` | The one git call: exit code and output. |
| `ai_team.core.slug` | The slug in an artifact's file name. |
| `ai_team.core.models` | The one `Artifact` type, and the fields and required fields of each kind. |
| `ai_team.core.templates` | Loads bundled Markdown templates from the package. |
| `ai_team.core.validate` | Artifact metadata validation logic. |
| `ai_team.core.workitems` | Loop bookkeeping on task and bug files: next-item selection, the frontmatter fields the CLI owns, dated entries, the product phase. |
| `ai_team.core.plan_checks` | The mechanical Gate 2 checks behind `validate --plan`. |
| `ai_team.core.spec_content` | Structural checks for feature-spec bodies. |
| `ai_team.templates/` | Bundled Markdown artifact templates, read at runtime by the `new` commands and `report`. |
| `ai_team.render` | Plain-text table and JSON output helpers. |

### How to add a new command

1. Write the command as a function in a module of `cli/src/ai_team/commands/`,
   e.g. `my_cmd.py`. It takes the parsed arguments (`args`, an
   `argparse.Namespace`) and returns the exit code, or nothing for 0. It fails by
   raising `CliError(message, code=1)` from `ai_team.cli`.
2. Add the command to `build_parser()` in `cli/src/ai_team/cli.py`: its
   arguments and flags with their help, and `run="<module>:<function>"`.
3. Regenerate `cli/docs/commands.md` (below).

`cli.py` imports `argparse` and `sys` only; `main` imports the command's module
after it has parsed the arguments. The CLI declares no runtime dependency
([ADR-007](../../docs/ai-team/decisions/ADR-007-the-cli-depends-on-the-python-standard-library-only.md)),
so a command uses the standard library and `ai_team.core`.

### How to run the tests

There are two suites, the CLI's first:

```bash
cd cli
uv run pytest
```

Run a specific test file:

```bash
uv run pytest tests/test_task_new.py -v
```

And the pi extension's, from the repository root, after `npm ci` once:

```bash
npm run check
npm test
```

`npm run check` type-checks the extension and its tests.
`npm test` runs the tests with Node's own runner; they need `git`, `tmux`, `less` and `uv`, and a synced `cli/` environment (`uv sync` in `cli/`).
The plugin's own tests are a third suite (`claude plugin test plugin`). [`tech_stack.md`](../../docs/development/tech_stack.md#the-pi-extension-s-012-adr-006) has the tools.

### Where the agents and skills live

They are not part of the CLI package. They live once, under `plugin/`:
Claude Code gets them through the plugin and pi through the extension (ADR-006), and
nothing exports, copies or generates them:

- `plugin/agents/<role>.md` — one source file per agent.
- `plugin/skills/<name>/SKILL.md` — one source file per skill, plus its optional
  `assets/`, `references/` and `scripts/` folders. Claude Code offers them as
  `ai-team:<name>`, and an agent preloads its skills by that name in its
  `skills:` line.
- `plugin/skills/setup/assets/project/` — the project skeleton `/ai-team:setup`
  writes: `AGENTS.md`, `.gitignore`, and the empty `specs/`, `decisions/` and
  `docs/` folders.
- `plugin/skills/setup/assets/root/AGENTS.md` — the starter root guidance.

Edit a source, and the next plugin release ships it. The artifact templates in
`cli/src/ai_team/templates/` stay in the CLI wheel and are read from the
installed package. Neither the plugin nor the wheel copies `ai-process/`: the
specification layer is intentionally excluded.

### How to build and release

```bash
cd cli
uv build
```

The wheel and source distribution land in `cli/dist/`. Before tagging, set
`version` in `plugin/.claude-plugin/plugin.json` to the tag: the plugin runs the
release wheel of that version, and CI refuses to release a tag that differs from
it. To publish a release, push a version tag with no `v` prefix (`1.2.3`, or `1.2.3-label`, which CI
builds as the PEP 440 local version `1.2.3+label`; the GitHub Release is not
marked as a pre-release):

```bash
git tag 1.2.3
git push origin 1.2.3
```

CI then builds the wheel and sdist, regenerates `commands.md`, and publishes a
GitHub Release with those files attached.

The tag is also the release of the pi extension, which has no build and no version of its own: `pi install git:github.com/aurora-firmware/the-ai-team@<tag>` installs the repository at the tag.
Its CLI is the wheel of the plugin's `version`, and that wheel exists only once CI has published the release, so an extension installed at a tag cannot run `ai-team` until then.
An install without a tag follows the default branch, whose `version` may name a release that is not published yet.

**Release hygiene.** Public releases must not include secrets, tokens, passwords,
environment variable values, usernames, emails, machine paths, hostnames, or any
other data that could identify or compromise a machine. Before tagging, scan newly
added docs, examples, and scratch files for sensitive material and replace it with
placeholders if needed.

**End-to-end packaging check.** Run this sequence from a clean shell to confirm
the package builds and installs, and that a project with no `.ai-team.toml`
fails as it should:

```bash
cd cli && uv build \
  && pipx install --force dist/*.whl \
  && ai-team --version \
  && d=$(mktemp -d) && git -C "$d" init -q \
  && (cd "$d" && ! ai-team status 2>/dev/null) \
  && (cd "$d" && ai-team check-layout; test $? -eq 1)
```

To install the local wheel for manual testing:

```bash
pipx install --force cli/dist/*.whl
```

### How to regenerate `commands.md`

`cli/docs/commands.md` is a generated file — do not edit it by hand. Regenerate
it with:

```bash
bash cli/scripts/gen_docs.sh
```

Run this from the repository root. The script runs `cli/scripts/commands_md.py`
via `uv run` and prepends the generated-file header. `commands_md.py` writes, for
the program and then each command group and command, a heading and the help
`argparse` prints for it, at a fixed width of 100 columns. The help text is that
of the Python version in use, so regenerate with the Python `mise.toml` names.

The full usage form is:

```bash
bash cli/scripts/gen_docs.sh [--output <path>]
```

Without `--output`, the script writes the tracked `cli/docs/commands.md`. Pass
`--output <path>` to write the generated docs elsewhere, for example to compare
them against the tracked file without modifying it:

```bash
bash cli/scripts/gen_docs.sh --output /tmp/commands.md
```

A relative `<path>` resolves against the caller's working directory.
