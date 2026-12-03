# ai-team CLI Usage Guide

This guide covers installation, initialisation, daily workflows, the expected
`ai-team/` folder structure, and a maintainer section. For an exhaustive list
of every command, flag, and argument, see [commands.md](commands.md).

---

## Table of Contents

1. [Development warning](#development-warning)
2. [Installation](#installation)
3. [Initialisation](#initialisation)
4. [Daily Workflows](#daily-workflows)
5. [Project Folder Structure](#project-folder-structure)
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

### Version mismatch warning

When the project's `.ai-team.toml` records an `[init].framework_version` that
differs from the running `ai-team` version (exact string comparison, as in
`ai-team check-layout`), every command except `init` also writes this warning
once to stderr, after the development warning:

```text
Warning: .ai-team.toml framework_version <configured> does not match ai-team <running>. Install ai-team <configured>, or run `ai-team init --update-skills` to update the project to <running>.
```

The warning is skipped when:

- no project or no `.ai-team.toml` is found;
- the versions are equal;
- `[init].framework_version` is missing, empty, or not a version string;
- `.ai-team.toml` is not valid TOML;
- the command is `ai-team init`, or the run is root `--help` or `--version`.

The warning never changes stdout, `--json` output, or the exit code.

---

## Installation

**Requirements:** Python 3.14 or later, or [uv](https://docs.astral.sh/uv/) for the Claude Code plugin.

### With the Claude Code plugin

In Claude Code, run:

```text
/plugin install ai-team --marketplace aurora-firmware/the-ai-team
```

The plugin (`plugin/` in this repository, listed by `.claude-plugin/marketplace.json`) puts `plugin/bin/ai-team` on the PATH of Claude's Bash tool, after your own PATH entries. It runs the release wheel whose version is the plugin's `version` through `uvx`, so `ai-team` is available to Claude, not in your own terminal. An `ai-team` you installed yourself runs instead. A SessionStart hook tells Claude, in a project with `.ai-team.toml`, when uv is missing, when another `ai-team` runs instead of the plugin's, or when `[init] framework_version` differs from the plugin version. The agents and skills still come from `ai-team init`.

In a project with `.ai-team.toml`, the plugin also shows a work board, read from `ai-team status --json` and the `ai-team list ... --json` commands with the same `ai-team` Claude runs:

- **A line above the prompt:** how many approved specs have all their tasks done, tasks done out of tasks planned, tasks in progress and open bugs; `⚑ N need you` when something waits on the product owner; and the role at work, in its own colour (`Developer on T-014 4m`).
- **`/ai-team:board`**, a pane with the task and bug counts, a **Needs you** section (blocked tasks and bugs, change-requests waiting for approval, specs waiting for Gate 1), the roles at work, a progress bar per approved spec and change-request (its tasks done out of its tasks planned, cancelled tasks left out), the tasks in progress, the critical and high bugs, the open bugs, the next pending tasks and the change-requests in flight. Press an item to read its file in the pane, formatted; **Back to the board** returns.
- **Toasts** when an item changes state: a task completed, an item blocked, a change-request waiting for approval, a new item.
- **`/ai-team:changes`**, which lists every item this session changed.

A spec counts as done when all its tasks are completed; one whose tasks were never tracked shows "no tracked tasks". The board refreshes every minute, right after Claude runs an `ai-team` command that changes state (`init`, `task`, `bug`, `change-request`, `spec` or `adr`), and when a role subagent reports. `/ai-team:board` and `/ai-team:changes` are the plugin's two skills (`plugin/skills/`); the board answers them itself, so they reach the model only where the board is not loaded, and then summarise `ai-team status` instead. Its code is a hooks module, `plugin/hooks/board.tsx`, with its tests in `plugin/hooks/board.test.tsx` (`claude plugin test plugin`). The terminal draws no Claude Code theme, so the board's colours are its own.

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

The wheel carries the package-owned sources in `cli/src/ai_team/init/sources/`,
which `ai-team init` writes into a project. The build never reads the
repository's `.claude/` folder.

### Verify the install

```bash
ai-team --version
```

---

## Initialisation

`ai-team init` scaffolds a fresh AI-team repository, adopts a repository that
already has some of the files, and upgrades one that is already initialised.
Run it from the target project's root directory.

```bash
ai-team init [PATH] [OPTIONS]
```

`PATH` defaults to `.` (the current directory).

### Init cases

`init` looks at the repository and picks one of three cases. The detection
does not depend on any flag: `init` detects an upgrade from `[init] framework_version`
in `.ai-team.toml`.

| Case | Detected when | What `init` does |
|---|---|---|
| Upgrade | `.ai-team.toml` exists in the repository root and records `[init] framework_version`. | Keeps every configured setting and asks two questions (below); a question that covers no files is not asked. Nothing is overwritten without a yes. Missing project-skeleton files that no question covers are written without a question and never overwritten. |
| New project | There is no `.ai-team.toml` that records `[init] framework_version` (a hand-written one that presets settings is kept), and none of the files `init` would write exists. | Writes the scaffold, the tracker folder and `.ai-team.toml`. No overwrite question is asked. |
| Adoption | There is no `.ai-team.toml` that records `[init] framework_version`, but some files `init` would write already exist: agent, skill or project files, or a root `AGENTS.md`. | Lists the existing agent, skill and project files and asks once: `Overwrite these existing files?` Root `AGENTS.md` is not part of that question; it follows the table under [Root guidance files](#root-guidance-files). |

**Upgrade questions.** An upgrade asks, in order:

1. `Update the ai-team docs (AGENTS.md, .gitignore) in <project dir>?`
2. `Update the agents and skills?`

Each defaults to no. `--update-docs` answers the first yes and `--update-skills`
answers the second yes without asking; with `--no-interactive` an unanswered
question is no. A yes on the agents and skills question also bumps
`[init].framework_version` in `.ai-team.toml`, so run it to clear the version
mismatch warning.
`init` writes no coding guidelines file and never touches one the project keeps.

**Adoption question.** Answering no (or running with `--no-interactive`) keeps
every existing file, writes only the missing ones and lists the skipped files.
Answering yes overwrites them, and each replaced file is reported as
`OVERWROTE: <path>`.

**Stale definitions.** After an upgrade updates the agents and skills, any agent
or skill in `.claude/agents/` and `.claude/skills/` that this version of `ai-team` does not ship is
left alone, and `init` writes this warning to stderr:

```text
Warning: these skills or agents are not shipped by this version of ai-team; they were neither updated nor removed:
- <path>
```

### Flags

| Flag | Description |
|---|---|
| `--dry-run` | Print what the real run with the same flags would do, without touching the filesystem. Lines are `WOULD WRITE` (new file), `WOULD OVERWRITE` (every approved overwrite, including `--update-docs` and `--update-skills` on an upgrade), `WOULD CREATE` (a missing tracker folder), `WOULD UPDATE` (a `.gitignore` missing the tracker rule) and `WOULD PROMPT` (a root `AGENTS.md`, or a file covered by an upgrade or adoption question, that the interactive run would ask about; a dry run never prompts). The first line reports the detected case: `CASE: upgrade`, `CASE: new project` or `CASE: adoption`. Root guidance files the real run would skip are not listed. |
| `--force` | Answer yes to every overwrite question: on an upgrade both the docs and the agents-and-skills questions, on an adoption the single overwrite question, and the root guidance prompts per the table under [Root guidance files](#root-guidance-files). Configured `[project] dir`, `[tracker] dir`, `[git] integration_branch`, `[git] release_branch` and any other tables are kept on an upgrade. Every existing file that is replaced is reported as `OVERWROTE: <path>`. |
| `--update-docs` | On an upgrade, update the ai-team docs without asking. |
| `--update-skills` | On an upgrade, update the agents and skills without asking. |
| `--project-dir TEXT` | Artifact folder, at any depth (e.g. `docs/ai-team`). Defaults to the configured `[project] dir`, else `ai-team`. Must be relative and contain no `..`. |
| `--integration-branch TEXT` | Branch that task, bug, and planning work integrates into. Defaults to the configured `[git] integration_branch`, else `dev-agent`. |
| `--release-branch TEXT` | Branch the integration branch merges into after Gate 5 sign-off. Defaults to the configured `[git] release_branch`, else `main`. |
| `--no-interactive` | Skip all prompts. |
| `--create-root-guidance` | Create root `AGENTS.md` from a starter template without prompting, in interactive and non-interactive mode. An existing file is replaced only together with `--force`. Defaults to false. |

### What gets scaffolded

`ai-team init` never copies `ai-process/`. The agents, skills and project skeleton
come from the package-owned sources bundled under `ai_team.init.sources`
(`project/`, `agents/`, `skills/`); the starter root `AGENTS.md` comes from its `root/` folder.

`init` always writes `.claude/agents/` and `.claude/skills/`. Running
`ai-team init .` writes:

```
ai-team/
  AGENTS.md       ← project guidance file
  specs/
  decisions/
  docs/
.ai-team/
  tracker/        ← local work-item tracker (git-ignored)
.claude/
  agents/
  skills/
.ai-team.toml     ← includes [tracker] dir = ".ai-team/tracker"
.gitignore        ← gains a /.ai-team/ rule
```

The next steps printed by `init` name each skill as `/name`.

Each folder is created with a `.gitkeep` placeholder so git tracks the
empty directories.

`.ai-team.toml` is the marker file that tells the CLI where the project root
is. It records the framework version used.

### Root guidance files

After scaffolding the project skeleton and tool files, `ai-team init` offers to
create a root-level `AGENTS.md` from a starter template. `AGENTS.md` is the only
guidance file `init` generates, in the project folder and in the repository root.
It tells AI tools how to build, test, and run your project.

- **Interactive mode** (default): the CLI prompts for the file. Answer `y` to
  create a starter template, or `n` to skip.
- **`--create-root-guidance`**: creates the file without prompting, in
  interactive and non-interactive mode. Useful in CI or scripted setup flows.
- **`--no-interactive` without `--create-root-guidance`**: skips the file.

Existing root guidance files are never overwritten unless `--force` is also passed:

| Flags, file exists | Interactive | `--no-interactive` |
|---|---|---|
| none | left untouched | left untouched |
| `--force` | prompts; overwritten on yes | left untouched |
| `--force --create-root-guidance` | overwritten, no prompt | overwritten, no prompt |

Every file `init` creates is reported on stdout as `WROTE: <path>` (`WOULD WRITE` in a dry run) and every file it replaces as `OVERWROTE: <path>` (`WOULD OVERWRITE` in a dry run). The tracker folder it creates is reported as `CREATED: <path>` (`WOULD CREATE` in a dry run) and the root `.gitignore` it adds the tracker rule to as `UPDATED: <path>` (`WOULD UPDATE` in a dry run). Only an adoption lists kept files, on stderr: the existing agent, skill and project-skeleton files its overwrite question kept. Kept root guidance is not listed, and an upgrade lists no kept files. The `WROTE` and `OVERWROTE` lines cover root guidance, generated agents and skills, project-skeleton files, and `.ai-team.toml`.

### Example: preview then initialise

```bash
# Preview without writing
ai-team init . --no-interactive --dry-run

# Initialise for real (interactive: prompts for root AGENTS.md)
ai-team init .

# Non-interactive with root guidance files
ai-team init . --no-interactive --create-root-guidance
```

---

## Daily Workflows

### Check the repository layout

Run the read-only layout diagnostic from anywhere inside an initialized
repository:

```bash
ai-team check-layout
```

The command runs four ordered validation levels:

1. **Level 1 — expected directories.** Checks the configured project directory,
   every directory in the current project scaffold, and the agent and skill
   directories. Extra directories are allowed. Also
   reports a tracker folder that lies inside the repository but is not ignored
   by git.
2. **Level 2 — artifact names and frontmatter.** Checks managed specs and
   decisions in the project directory, and tasks, bugs, and change requests in
   the tracker, for the expected filename and required frontmatter. Tasks, bugs,
   and change requests must have an allowed `status` value; specs and decisions
   must have a `status` field.
3. **Level 3 — root guidance.** Requires root `AGENTS.md`. It must contain
   non-placeholder `Build and Install`, `Test`, `Run`, `Lint and Format`, and
   `Key Conventions` guidance.
4. **Level 4 — version alignment.** Checks that the framework version recorded
   in `.ai-team.toml` exactly matches the running CLI distribution version.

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

List all tasks (all states) or filter by state:

```bash
ai-team list tasks
ai-team list tasks --state in-progress
```

Show a specific task (rendered markdown):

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

# Record what a task waits for when creating it
ai-team task new "Add the export endpoint" --depends-on T-004 --depends-on T-006

# Claim an item: set it in-progress, create its branch from the integration branch, record both
ai-team task start T-007 --branch
ai-team bug start B-002 --branch

# Append a dated entry (text on stdin, or --file, or --text)
ai-team log T-007 session < handoff.md
ai-team log B-002 diagnosis --file diagnosis.md
ai-team log T-007 guidance --re-review --text "Park F2; fix F1."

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

- **They decide on frontmatter only.** The fields are `depends-on`, `branch`,
  `base-commit`, `stage` and `reviewed-through`, and the CLI writes them. The
  body of a work item is prose; the CLI appends to it and reads no decision
  from it. A dependency written only under `## Dependencies` is not seen by
  `next`.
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

`ai-team status --json` also reports `phase` (`mvp` or `evolution`),
`product_version` (the latest `X.Y.Z` or `vX.Y.Z` tag merged into the release
branch, or `null`), `baseline_test_command` and `invalid`.

### Create a spec or ADR

```bash
# New specification (lands in ai-team/specs/ as S-NNN-<slug>.md)
ai-team spec new "Billing reconciliation" --author "planner" --status draft

# New Architecture Decision Record (lands in ai-team/decisions/), created accepted
ai-team adr new "Use PostgreSQL for ledger storage"

# An ADR that awaits the product owner's decision is created proposed
ai-team adr new "Move ledger to event sourcing" --status proposed
```

`spec new` writes a draft scaffold of a feature spec. The spec-writing agent
fills it through the exported `new-spec` skill, which follows the authoring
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
`ai-team task|bug|change-request set-status` or the `start`/`complete`/`block`/`resolve`
shortcuts — never by moving files.

List change requests, specs, and ADRs:

```bash
ai-team list change-requests
ai-team list specs
ai-team list adrs
```

### Generate a Gate 5 status report

Gate 5 is the product owner's release sign-off at the end of each increment:
the product owner sees the product run, merges the integration branch
(`[git] integration_branch`, default `dev-agent`) into the release branch
(`[git] release_branch`, default `main`), and tags the release. These two
commands give the context needed:

```bash
# Inline summary in the terminal
ai-team status

# Write a full progress report to ai-team/docs/reports/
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
ai-team validate --all

# Validate tasks and bugs only
ai-team validate --tasks --bugs

# Validate change requests only
ai-team validate --change-requests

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

## Project Folder Structure

Every command that reads or writes artifacts resolves the project root through
the **locator**, which tries four strategies in order:

1. **Explicit `root=` argument** — only when callers pass `root` programmatically.
2. **`AI_TEAM_ROOT` environment variable** — set this to override auto-detection
   in CI or scripts:
   ```bash
   export AI_TEAM_ROOT=/path/to/repo
   ```
3. **Walk up from `cwd` looking for `.ai-team.toml`** — uses the `[project] dir`
   value from the file as the artifact folder name.
4. **Walk up from `cwd` looking for a folder named `ai-team`** — the
   convention-based fallback.

If no project root is found the CLI prints an error that suggests running
`ai-team init` and exits with code 1.

### The `.ai-team.toml` marker

`ai-team init` writes `.ai-team.toml` in the repository root with content
similar to:

```toml
[project]
dir = "ai-team"

[tracker]
dir = ".ai-team/tracker"

[git]
integration_branch = "dev-agent"
release_branch = "main"

[test]
baseline = "uv run pytest"   # optional; init does not write it

[init]
framework_version = "0.1.0"
```

The `[project] dir` key is what the locator reads in strategy 3. It accepts any
relative folder inside the repository, at any depth (for example
`docs/ai-team`), with no `..` component; `check-layout` validates it and checks
the artifacts inside it.

To preset settings before the first `ai-team init`, write only the `[project]`,
`[tracker]` and `[git]` tables and leave out `[init]`: `init` writes `[init]` itself,
and a marker that already records `[init] framework_version` is treated as an upgrade.

The `[git] integration_branch` key names the branch that task, bug, and
planning work integrates into (default `dev-agent`). The `[git] release_branch`
key names the branch the integration branch merges into after Gate 5 sign-off
(default `main`).

The optional `[test] baseline` key names the command that runs the project's
whole test suite. When it is set, the loops and `integrate` use it and do not
search the project guidance for a test command. `init` keeps it on an upgrade.

The generated agents and skills name these settings through the variables
`AI_TEAM_PROJECT_DIR`, `AI_TEAM_INTEGRATION_BRANCH` and `AI_TEAM_RELEASE_BRANCH`,
defined in the `using-ai-team` skill. The agents read their values from
`.ai-team.toml` when they need them and ask the product owner when a key is
missing, so changing a setting needs no refresh of the agents and skills.
The generated ai-team docs still name the artifact folder through the
`{{project_dir}}` placeholder, which `ai-team init` fills in when it writes
them: after changing `[project] dir`, run `ai-team init . --update-docs`.
Hand edits to generated files are overwritten by that refresh.

### Expected layout

```
<repo-root>/
  .ai-team.toml               ← locator marker; written by ai-team init
  ai-team/                    ← artifact root (name comes from [project] dir)
    specs/                    ← feature specifications
      archive/                ← superseded and withdrawn specs (not created by init;
                              │  spec IDs and validation also scan it)
    decisions/                ← Architecture Decision Records (ADR-NNN-*.md)
    docs/reports/             ← on-demand status reports (git-ignored by default)
  .ai-team/tracker/           ← local work-item tracker ([tracker] dir; git-ignored)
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

`ai-team init` scaffolds an `ai-team/.gitignore` with a `.ai-team.lock` entry,
so the sentinel never shows up as untracked in `git status`, and a
`docs/reports/` entry that keeps on-demand status reports untracked.

---

## For Maintainers

### Module map

The `ai_team` package lives in `cli/src/ai_team/` and is structured as:

| Module / Package | Purpose |
|---|---|
| `ai_team.cli` | Root Typer app and console-script entry point (`ai-team`). |
| `ai_team.commands/` | One module per command group; auto-discovered at startup. |
| `ai_team.commands._shared` | Helpers shared by several command modules (not mounted as a command). |
| `ai_team.core/` | Pure-Python helpers with no Typer dependency. |
| `ai_team.core.locator` | Project root resolution (four-strategy locator). |
| `ai_team.core.config` | Reads `.ai-team.toml` settings and fills the `{{project_dir}}`, `{{integration_branch}}` and `{{release_branch}}` placeholders. |
| `ai_team.core.layout` | Layout contract and the `check-layout` levels. |
| `ai_team.core.tracker` | Local tracker: folder resolution and work-item lookup. |
| `ai_team.core.lock` | The `.ai-team.lock` sentinel for concurrent ID allocation. |
| `ai_team.core.ids` | Sequential ID allocation (`T-NNN`, `B-NNN`, etc.). |
| `ai_team.core.fs` | Artifact file read/write helpers. |
| `ai_team.core.models` | Dataclasses for task, bug, change-request, spec, and ADR frontmatter. |
| `ai_team.core.templates` | Loads bundled Markdown templates from the package. |
| `ai_team.core.tool_paths` | Where the exported agents and skills go in a project. |
| `ai_team.core.validate` | Artifact metadata validation logic. |
| `ai_team.core.workitems` | Loop bookkeeping on task and bug files: next-item selection, the frontmatter fields the CLI owns, dated entries, the product phase. |
| `ai_team.core.plan_checks` | The mechanical Gate 2 checks behind `validate --plan`. |
| `ai_team.core.spec_content` | Structural checks for feature-spec bodies. |
| `ai_team.templates/` | Bundled Markdown artifact templates (task, bug, change-request, spec, system-overview, adr, progress-report). Read at runtime. |
| `ai_team.init.sources/` | Authored sources that `init` reads at runtime: `agents/`, `skills/`, `project/` and `root/` (the starter root `AGENTS.md`). |
| `ai_team.render` | Rich console and JSON output helpers. |

### How to add a new command

1. Create a new module in `cli/src/ai_team/commands/`, e.g. `my_cmd.py`.
2. Expose two module-level attributes:
   - `NAME: str` — the subcommand name as it appears on the CLI.
   - `app: typer.Typer` — the Typer application for the command group.
3. No changes to `cli.py` or `commands/__init__.py` are needed; auto-discovery
   picks up the new module via `pkgutil.iter_modules` at startup.

A broken command module (import error or missing attributes) is skipped silently
so it cannot crash the whole CLI.

### How to run the tests

```bash
cd cli
uv run pytest
```

Run a specific test file:

```bash
uv run pytest tests/test_task_new.py -v
```

### How to maintain the init sources

`ai-team init` writes a project's files straight from the package-owned sources.
There is no generated copy: edit a source, and the next build ships it.

- `cli/src/ai_team/init/sources/skills/<name>/SKILL.md` — one source file per
  skill, plus its optional `assets/`, `references/` and `scripts/` folders. A skill
  folder holds nothing else: `init` exports everything in it, except `__pycache__`
  and `.DS_Store`. Written to `.claude/skills/`.
- `cli/src/ai_team/init/sources/agents/*.md` — one source file per agent, written
  to `.claude/agents/`.
- `cli/src/ai_team/init/sources/project/` — the project skeleton: `AGENTS.md`,
  `.gitignore`, and the empty `specs/`, `decisions/` and `docs/` folders.
- `cli/src/ai_team/init/sources/root/AGENTS.md` — the starter root guidance.

The artifact templates in `cli/src/ai_team/templates/` are read from the installed
package in the same way.

`ai-team init` never copies `ai-process/`. The specification layer is
intentionally excluded — only the implementation layer (agents, skills) and the
project skeleton are bundled.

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

**Release hygiene.** Public releases must not include secrets, tokens, passwords,
environment variable values, usernames, emails, machine paths, hostnames, or any
other data that could identify or compromise a machine. Before tagging, scan newly
added docs, examples, and scratch files for sensitive material and replace it with
placeholders if needed.

**End-to-end packaging check.** Run this sequence from a clean shell to confirm
the package builds, installs, and initializes correctly:

```bash
cd cli && uv build \
  && pipx install --force dist/*.whl \
  && d=$(mktemp -d) && ai-team init "$d" --no-interactive \
  && ai-team --version && (cd "$d" && ai-team status) \
  && test -d "$d/ai-team" && test -d "$d/.claude" && test -f "$d/.ai-team.toml"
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

Run this from the repository root. The script calls `typer ai_team.cli utils docs`
via `uv run` and prepends the generated-file header.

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
