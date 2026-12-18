# Architecture

High-level design of the ai-team solution components named in
[S-000](../ai-team/specs/S-000-system-overview.md). This document describes the
repository as it is; the contract of each component is owned by its specs and ADRs
in [`docs/ai-team/`](../ai-team/).

## Components

| Component | Lives in | Role |
|---|---|---|
| Team definition | `ai-process/`, `plugin/agents/`, `plugin/skills/` | The process rules, and the agent roles and procedures that carry them out |
| Plugin | `plugin/` (`.claude-plugin/plugin.json`, `bin/ai-team`, `hooks/`, the `board`, `changes` and `setup` skills and the setup skill's `assets/`) | Holds the only copy of the agents and skills and delivers it to Claude Code, sets a project up, puts the CLI on Claude's `PATH` at the plugin's version, and shows the state of the project (ADR-006) |
| Extension | `extension/` and the root `package.json` | Delivers the same agents and skills to pi, read from `plugin/`; moves the conversation from role to role, gives each role its model and the CLI at the plugin's version, and opens and edits files (ADR-006, S-012) |
| CLI | `cli/src/ai_team/` (`cli.py`, `commands/`, `core/`, `templates/`) | The `ai-team` command: `check-layout`, artifact creation from the templates, listing, validation, lifecycle moves, the local tracker and reports. It sets nothing up and assumes no project setting |
| End-user documentation | `cli/docs/usage.md`, `cli/docs/commands.md` (generated), `guides/setup_guide.md`, `guides/customization_guide.md` | How to install, set up, customise and use ai-team |

## How they fit together

```
ai-process/ ──(rules)──> plugin/agents, plugin/skills ──┐
                                                        ▼
        marketplace ──> Claude Code plugin ──> adopting project's Claude session
                              │                  (agents and skills ai-team:<name>,
                              │                   /ai-team:setup, ai-team command)
                              │                              │
                              │ setup skill writes           ▼
                              └──────────────> .ai-team.toml, <project dir>/, .gitignore, AGENTS.md

plugin/agents, plugin/skills, plugin/bin ──(read at run time)──> extension/ ──> pi session
        pi install git:<repository> ──> the repository as a pi package ──┘  (/ai-team:<name>,
                                                                             ai-team command)

cli/src/ai_team/templates/ ──> ai-team CLI (release wheel of the plugin's version,
                                run through uvx) ── gen_docs.sh ──> cli/docs/commands.md
```

- **Single source.** The agents and skills are authored once, under `plugin/agents/`
  and `plugin/skills/`, and reach a project through the plugin in Claude Code and the
  extension in pi, which read the same files (ADR-006). Nothing exports, copies, links or generates them. The project
  skeleton and the root guidance template are assets of the `setup` skill.
- **Work item bookkeeping decides on frontmatter.** The commands the loops call (`next`, `start`, `log`, `stage`, `review-package`, `plan activate`) read decisions only from frontmatter fields the CLI writes itself, write each file whole and atomically, and skip a file they cannot parse, reporting it as `invalid`. A work item's body is prose the CLI appends to and never decides on, so a badly written item costs that item and never a loop run.
- **Read at runtime.** The `new` commands read the artifact templates
  (`cli/src/ai_team/templates/`) from the installed package. The wheel holds those
  templates and no agent, skill, skeleton or guidance text.
- **Self-contained delivery.** What the plugin delivers (everything under `plugin/agents/` and
  `plugin/skills/`) and the artifact templates never refer
  to `guides/` or `ai-process/`, which are not delivered. A rule a guide owns that
  delivered skills need is copied into one delivered owner, which the other
  delivered files point to: the verification rules in
  `ai-process/guidelines/verification_methods.md` are carried by the `new-task`
  skill's Verification Methods. Review enforces this; no test checks it (CR-009).
  Delivered files name a framework rule or a project document in plain words
  ("the product phase", "the coding guidelines the project guidance names"), never
  by a path. The default location of the project's documents is stated only where
  they are created or introduced: the bootstrap in the `spec-breakdown` skill, the
  `feature-architecture` skill (which creates missing architecture documents), the
  root `AGENTS.md` template and the project folder's `AGENTS.md`.
- **Two agent tools.** Claude Code and pi are the supported agent tools, and root
  `AGENTS.md` the only guidance file (ADR-006, which superseded ADR-005).
- **No project setting is assumed.** The folder of specs and ADRs, the tracker folder
  and the integration and release branches have no default in the CLI. A command that
  needs one fails without it, naming the key and `/ai-team:setup`; the setup skill
  asks the product owner for it and records it in `.ai-team.toml`.
- **One version.** A release ships the plugin, the extension, the agents, the skills and the CLI of one version,
  so no version is compared at run time and `.ai-team.toml` records none.
- **CLI layering.** `cli.py` holds the command table, a plain `argparse` parser, and
  `main`, which imports the module of the command it runs; `commands/` holds one module per
  command or command group; `core/` holds the shared logic and imports the standard
  library only (ADR-007); the module map is in
  [`cli/docs/usage.md`](../../cli/docs/usage.md#module-map). Commands call `core`; `core` does not import
  `commands`.
- **Artifacts.** Specs and ADRs live in the project folder (`[project] dir`, here
  `docs/ai-team/`) under version control. Tasks, bugs and change-requests live in the
  local tracker (`[tracker] dir`, here `.ai-team/`), outside version control
  (S-006).
- **Command reference.** `cli/docs/commands.md` is generated from the CLI by
  `bash cli/scripts/gen_docs.sh`; CI fails when it is stale.

## Component design

How the parts behind each spec are built. The specs own what each part does; this
section records the design that used to sit in their Architecture sections.

### Layout diagnostics (S-003)

- `check-layout` (`core/layout.py`) only reads. `resolve_layout` works out the
  repository root, the project folder and the expected skeleton folders from
  `.ai-team.toml`, never from the network and never from a packaged scaffold.
- Three levels run in order, from structural prerequisites to content, so a missing
  input is told apart from a malformed one: (1) the marker, its keys, expected folders
  and tracker placement, (2) artifact names and frontmatter, (3) the configured root
  guidance. A later level reports a missing prerequisite instead of failing.
- Each level returns `LayoutFinding` entries (level, path, problem, suggested fix),
  and one run reports them all together.
- The development warning goes to stderr, so output meant for machine parsing stays
  clean. No version mismatch warning exists: the plugin ships the CLI of its own
  version.

### Local tracker (S-006)

- `core/tracker.py` resolves `[tracker] dir` (`resolve_tracker_dir`). There is no
  default: a missing or invalid value raises `SettingMissing`. A relative path
  resolves against the `.ai-team.toml` folder in the main working tree, so every
  worktree of a repository sees the same tracker.
- The store keeps one flat folder per kind (`tasks/`, `bugs/`, `change-requests/`),
  plus `review-packages/` for loop scratch files. A work item's state is its
  `status` field only; no folder or filename encodes it.
- Skills create, find and transition work items only through `ai-team` commands.
  They edit the body of a file whose path a command reported.

### Plan branches and task tier (CR-013)

How CR-013 is built.

- **Choosing the branch.** A `core` function decides the branch and its base from
  frontmatter and the repository, and the command layer runs the checkout and exits
  on a git refusal, as `create_work_branch` does today. Every check and git step runs
  before a field or the status is written, so a refusal changes nothing.
- **Plan branch name.** `feature/<file stem of the plan artifact>`, which is
  `feature/<plan-id>-<slug>`. A spec plan is resolved through
  `spec_reference_aliases` (specs and `specs/archive/` in `[project] dir`), and a
  change-request plan through the tracker's `change-requests/`. The name is computed
  the same way at every claim, so the tasks of one plan meet on one branch. A plan that
  resolves to no artifact fails the claim. `task start` on a spec plan therefore needs
  `[project] dir`, by S-011's rule that a command needs a key when it reads what the
  key names.
- **Create or check out.** `git rev-parse --verify refs/heads/<name>`: when the
  branch exists, `git checkout <name>`, and the base is its head. Otherwise
  `git checkout -b <name> <integration branch>`, and the base is the head of the
  integration branch.
- **A bug's branch.** With no `task`, the bug gets a branch of its own. A `task`
  that names no task fails the claim. When the named task's recorded `branch` starts
  with `feature/` and exists in git, the bug is claimed there with the base rule above.
  Otherwise it gets a branch of its own. The task's `branch` is used rather than its
  `plan`, because a task that was never claimed has no work on any branch.
- **Review-package range.** Let `mb` be `git merge-base <integration branch> HEAD`.
  The diff base is `mb` when the item's `base-commit` is an ancestor of `mb`, which
  covers a branch of its own, synced or not, and gives today's range. Otherwise the base
  is `base-commit`, which covers a plan branch. An item with no `base-commit` uses `mb`.
  The log, the stat and the diff all run from that base. The "since the previous
  package" diff stays limited to the files changed since that base. A plan branch that
  is synced during an item is only ever synced by the bug filed at a failed
  integration. Its package also holds the merged-in change, and the Reviewer reviews
  only the item's own change and the conflict resolutions.
- **Selection.** `select_next` receives the bugs beside the tasks, still from
  frontmatter only, so `next` keeps needing only `[tracker] dir`. A task's plan key is
  the leading `S-NNN` or `CR-NNN` of its `plan` value, or the raw value when it has
  none; no spec is read. A pending task waits:
  - while a task with its plan key is `blocked`, and its `waits_for` lists those
    tasks;
  - on a dependency that is not `completed`, as today;
  - on a `completed` dependency whose plan key differs from its own (or that the task
    has no plan for) while a task with that key is not `completed` or `cancelled`, or
    a bug whose `task` names such a task is not `resolved`. Its `waits_for` lists the
    dependency.
- **Tier.** The `Task` model gains an optional `tier`, written only when
  `task new --tier` is given, so a task created without it has no field and its JSON
  object is unchanged (REQ-017). The option accepts only `cheap`, `standard` and
  `top`. One check in `core/validate.py` reports a `tier-invalid` error, and both
  `validate_project` and `validate_plan` call it.
- **Seams.** None: the product is in the Evolution phase, and no need is volatile.
  The selection is a pure function over parsed items, which a unit test can reach
  directly. The git behaviour is tested on the fixture repository the bookkeeping
  tests already use.
- **Checks.** Each check is a test:
  - AC-018.1: integration scope, `next` over tracker fixtures.
  - AC-018.3 and AC-018.5: integration scope, `start` and `review-package` on a
    fixture git repository.
  - AC-018.4: integration scope, `validate` over tracker fixtures.
  - AC-018.6: integration scope, `task new` writing the tracker file.
  - AC-003.1, AC-004.3, AC-007.2, their bug equivalents, AC-008.1 and S-011
    AC-013.3: integration scope, as today.

  The product exposes nothing new for these checks.

### System overview support (S-007)

Where each S-000 rule lives:

| Rule | Owner |
|---|---|
| Fixed section structure of the overview | `cli/src/ai_team/templates/system-overview.md` |
| S-000 content contract: sections, component definition and checks, groups, Decisions needed, Users scope, S-000 versus spec boundary | `ai-process/guidelines/system_overview_spec.md` |
| Writing S-000 with the product owner, greenfield or brownfield; completion after Gate 1; brownfield change request; hand-over to the bootstrap | `new-system-overview` skill |
| Feature spec Purpose names the S-000 component; system-wide structure stays in S-000 | `cli/src/ai_team/templates/spec.md` and the `new-spec` skill |
| Creating S-000, protecting its ID, creating the bootstrap spec, accepting tasks an earlier version created from S-000, the missing-S-000 hint | `ai-team spec new`, `task new`, `validate` and the hint |
| The bootstrap spec (a fixed contract), its decision round, and its tasks, including the default `docs/development/` location | `templates/bootstrap.md` and `ai-team spec new --bootstrap`; the `feature-architecture` skill (decision round); the `spec-breakdown` skill |
| Planner and Architect read S-000 first when it exists | Planner and Architect agent descriptions |
| Suggesting the overview when S-000 does not exist | `using-ai-team` and `brainstorm` skills |
| A new or changed spec stays within S-000's components | `architecture-consistency-review` skill |
| Gate 1 criteria for S-000; S-000 left out of the pre-Gate-5 completion review | `ai-process/processes/quality_gates.md` |
| S-000 is committed on the integration branch and binds once `approved` | `git-conventions` skill and `ai-process/guidelines/git_conventions.md` |

Every rule that treats S-000 differently from other specs is keyed on the ID
`S-000` alone.

### Spec content validation

- `core/spec_content.py` holds the structural checks on feature-spec bodies, kept
  apart from semantic review. `validate_feature_content` is a pure function of the
  spec text and its status: it returns `(code, message)` findings and never edits
  the file. `core/validate.py` calls it for specs in `review` or `approved` and adds
  the path and level. The format it checks is owned by
  `guides/spec_authoring_guide.md`; the module implements it with the standard
  library `re` only.
- Requirement blocks are found by heading level and checked one at a time. Each
  REQ heading is classified as deferred or specified before its body is checked. A
  deferred requirement is recognised only by a title ending in the literal suffix
  ` (deferred)` (CR-010), so a title that merely contains the word stays specified.
  The classification picks the body checks: a specified requirement gets the
  obligation and acceptance checks, and a deferred one gets the intent and
  no-acceptance checks instead. Both read the body before its first `####` heading
  as the statement. Both kinds enter the same requirement inventory, so identifier
  uniqueness and the at-least-one-requirement rule treat them alike. Whole-document
  checks (sections, placeholders) ignore the classification.

### CLI documentation (generated reference: S-008)

- `cli/docs/usage.md` is hand-written and holds what a generator cannot produce:
  installation, workflows, the folder structure and the maintainer notes.
- `cli/docs/commands.md` is generated by `cli/scripts/gen_docs.sh` and committed, so
  it is readable without a build and the generated file can be replaced without
  touching hand-written text. The CI `lint` job fails when it is stale. It holds, for
  the program and then each command group and command, a heading with the full command
  and the help `argparse` prints for it. The generator, a script of this repository, is
  described in [`tech_stack.md`](tech_stack.md#command-reference-generation).
- `ai-process/architecture/component_map.md` maps each skill to the `ai-team`
  commands it invokes.

### Plugin distribution and required settings (S-011)

How S-011 and its S-003, S-006 and S-000 amendments are built, with the decisions
that shaped it.

**Where things live (ADR-006).**

| Part | Path | Component |
|---|---|---|
| The four agents | `plugin/agents/<role>.md` | Team definition text, delivered by the Plugin |
| The Team definition skills | `plugin/skills/<name>/SKILL.md` | Team definition text, delivered by the Plugin |
| The plugin's own skills | `plugin/skills/board/`, `plugin/skills/changes/`, `plugin/skills/setup/` | Plugin |
| Project skeleton | `plugin/skills/setup/assets/project/` (`AGENTS.md`, `.gitignore`, `specs/.gitkeep`, `decisions/.gitkeep`, `docs/.gitkeep`) | Plugin |
| Root guidance template | `plugin/skills/setup/assets/root/AGENTS.md` | Plugin |
| Manifest, launcher, session check, board | `plugin/.claude-plugin/plugin.json`, `plugin/bin/ai-team`, `plugin/hooks/` | Plugin |
| Artifact templates | `cli/src/ai_team/templates/` | CLI |

- The files were moved with `git mv`, so their history follows them. Claude Code finds
  `agents/` and `skills/` at the plugin root by convention: `plugin.json` has no
  path fields, only a description that names the agents and skills. No task changes
  its `version`: the product owner sets it to `2.0.0` at the release, after the Gate 5
  sign-off (S-011 Assumptions, Compatibility; `AGENTS.md`, Releases).
- The CLI package holds no `init` command, no packaged sources, no tool paths and no
  placeholder rendering. `render.py` is the console helper module. The wheel holds
  `ai_team/templates/` and no Markdown outside it; `pyproject.toml` includes
  `src/ai_team/**`.
- Agents preload their skills by the qualified name (`skills: ai-team:tdd ...`). A
  bare name can resolve to another skill of that name, such as Claude Code's built-in
  `code-review`, as the demonstration of the plugin found; the product owner decided
  on the qualified name, and `using-ai-team` says once that the team's skills are the
  `ai-team:` ones. A test over the agents' `skills:` fields forbids a bare name.

**The setup skill.** `/ai-team:setup` is procedure text with assets and no script and
no CLI command. It works in this order, so nothing is written before every answer is in:

1. Stop outside a git repository (`git rev-parse --show-toplevel` fails).
2. Run `ai-team check-layout` at the repository root and read the marker and key
   findings (S-003 REQ-013) to learn which of the four keys are missing, empty or
   invalid. With no `.ai-team.toml` the only finding is the missing file, which names
   no key, so all four keys need an answer. A `.ai-team.toml` that does not parse
   is repaired first, with the product owner: the skill shows the parser's finding,
   asks how the lines should read, and makes only that edit, on a yes; with no
   correction it writes nothing and reports. The CLI is the one owner of what a valid value is; the skill states the
   constraints to the product owner but does not judge values itself.
3. Ask for those keys only; record the answers in `.ai-team.toml` with the Edit tool
   (Write when the file is missing), keeping every other table and key. A value the skill suggests is recorded only when the
   product owner picks it, and a key left unanswered is not written. Then run
   `ai-team check-layout` again before writing anything else: a key it still reports
   as invalid is asked once more with the constraint the finding names, and a key with
   no valid answer counts as missing for steps 4 and 5, so nothing is written from an
   invalid value (for example a skeleton under `../x`).
4. Write the skeleton into `[project] dir` (skipped when that key stays missing).
   Each asset is rendered into a scratch file outside the repository by literal
   replacement of its `project_dir` placeholder with the Read and Write tools, not by
   `sed`, whose replacement text gives `&`, `|` and a newline in the value a meaning;
   a missing file is copied from the scratch file, an existing one is compared with
   `diff -u <project file> <scratch file>`, left alone when identical, and replaced
   only on a yes, one question per differing file. Writing and comparing the same
   rendered bytes is what makes "identical" and "byte for byte" exact. Every value
   from `.ai-team.toml`, and every path built from it, goes into a shell command as
   one single-quoted word, so a hostile value in a cloned repository is data.
5. Add the tracker rule to the root `.gitignore` when `[tracker] dir` lies inside the
   repository and `git check-ignore -q <dir>/` fails; never create the tracker folder.
   The trailing slash matters: for a folder that does not exist yet, git tests the
   path as a file and a directory-only rule such as `/<dir>/` does not match it.
   `check-layout` uses the same `<dir>/` form, so the skill and the CLI agree on what
   counts as ignored (B-056).
6. Root `AGENTS.md`: when the file is missing, offer the template and create it only
   on a yes. When it exists, compare it with the template using `diff -u`, leave it
   when identical, and replace it only on a yes after showing the diff; any other
   answer leaves it byte for byte as it was (S-011 REQ-007, REQ-010).
7. Run `ai-team check-layout` again and report each key recorded, each file written,
   replaced or kept, any key still missing, and the remaining findings.

Only `assets/project/AGENTS.md` holds a placeholder (`{{project_dir}}`). The skill
reads its assets from its own base directory, which Claude Code gives it.

**Settings with no defaults (CLI).**

- `core/config.py` owns the four required keys as one table, `REQUIRED_SETTINGS`: for
  each, its `[<table>] <key>` name, what it is for (the sentence the error prints) and
  its validator. `[project] dir` uses `is_valid_project_dir` and the git keys
  `is_valid_branch_name`; `[tracker] dir` uses `is_valid_tracker_dir`, which accepts a
  string with something other than whitespace in it, so a whitespace-only value fails
  like a missing key (T-213). The value is stripped before it is used. No default
  branch, project folder or tracker folder exists. Optional settings (`[test]
  baseline`) keep their readers.
- Errors are one hierarchy in `core/config.py`, which imports no command:
  `ProjectSettingError` with `MarkerNotFound` (no `.ai-team.toml`, REQ-014),
  `SettingMissing` (a key missing, empty or invalid, saying which of the two,
  REQ-013) and `ProjectFolderMissing` (REQ-015). Each builds the stderr message the
  S-011 contract asks for, for example
  ``Error: [git] release_branch is missing in .ai-team.toml. It names the branch the
  integration branch merges into after the Gate 5 sign-off, which this command needs.
  Ask the product owner for it and record it in .ai-team.toml, or run /ai-team:setup.``
  `DevelopmentWarningGroup.invoke` in `cli.py` catches `ProjectSettingError`, prints
  the message to stderr and exits 1.
- The locator (`core/locator.py`) finds only the marker: the explicit root,
  `AI_TEAM_ROOT`, or the nearest `.ai-team.toml` walking up from the working
  directory. The first marker found is the project, so a missing project folder never
  sends the search to a parent marker (REQ-015). No search by folder name exists.
- `ProjectRoot` resolves each group on first use and caches it: `project_dir`,
  `specs`, `decisions` and `docs` need a valid `[project] dir` whose folder exists;
  `tracker`, `tasks`, `bugs` and `change_requests` need `[tracker] dir`;
  `integration_branch` and `release_branch` are properties that need their key.
- Each command declares the keys it needs at its start, before it reads, prints or
  writes anything: `project_root(*needs)` in `commands/_shared.py` touches every
  declared group, so a missing key fails the command before any output (REQ-021).
  The lazy properties are the safety net for a group a command forgot to declare.
  What each command declares:

  | Command | Needs |
  |---|---|
  | `spec new`, `spec` transitions, `adr new`, `list specs`, `show` of an `S-`/`ADR-` ID | `[project] dir` |
  | `task`, `bug`, `change-request` commands other than `start`, `list` of work items, `show` of a `T-`/`B-`/`CR-` ID, `next`, `log`, `stage`, `plan activate`, `tracker path` | `[tracker] dir` |
  | `task start`, `bug start` | `[tracker] dir`, `[git] integration_branch`; `[project] dir` too for a task whose plan is a spec |
  | `review-package` | `[tracker] dir`, `[git] integration_branch` |
  | `validate` | `[project] dir`, `[tracker] dir` |
  | `status`, `report` | `[project] dir`, `[tracker] dir`, `[git] release_branch` |
  | `check-layout` | none: it reports a missing marker or key as a finding (S-003 REQ-013) |

  A `show` whose identifier is not a whole ID declares both folder keys. `--help` and
  `--version` resolve nothing.
- The root callback does not resolve the project, so only commands that need the
  project locate it.
- `check-layout` (`core/layout.py`) reads the marker with the non-raising validators
  of `core/config.py` and turns each missing marker or missing, empty or invalid key
  into a level 1 finding with `/ai-team:setup` as the fix; a check whose input is
  missing is reported as not completed (S-003 REQ-004, REQ-010). Its repository root is
  the nearest marker, else the git top level, else the working directory. Level 1
  expects the project folder and the constant
  `SKELETON_FOLDERS = ("specs", "decisions", "docs")`. Its tracker check runs
  `git check-ignore -q <dir>/`, as the setup skill does.
- Level 3 (S-003 REQ-008) tells a filled section from the starter's placeholder text
  without reading the starter from a package. `core/layout.py` holds the constant
  `STARTER_GUIDANCE_PLACEHOLDERS`: for each heading of `_GUIDANCE_HEADINGS`, the
  frozenset of placeholder content lines, as `_content_lines` reads them (stripped,
  non-empty, code fences skipped). A section is a placeholder when its content lines
  are empty or a subset of that heading's set. It is a set of lines the check
  compares against, not a template: nothing renders or writes it. When the root
  template's wording changes, the old lines stay in the set beside the new ones, so a
  root `AGENTS.md` written from an earlier template is still recognised.
  Rejected: a fixed marker in the template that level 3 detects without a copy,
  because root `AGENTS.md` files written by 1.x `init` carry no marker, so their
  untouched sections would pass; and dropping the detection, which changes approved
  S-003 REQ-008.

**Session-start check.** `plugin/hooks/session-start.sh` reads no framework version.
It lists the names the plugin ships at run time (the stems of
`$plugin_root/agents/*.md` and the folder names of `$plugin_root/skills/*/`) and checks
`$root/.claude/agents/<name>.md` and `$root/.claude/skills/<name>/`, so the notice
needs no list of its own. It prints one note naming the folder or folders found, and
only in a project with `.ai-team.toml`; the notes about a different `ai-team` on the
`PATH` and about a missing uv are the others. The notice sits in one function, to be
deleted once 1.x projects have moved on.

**Tests.**

- The tests over plugin files stay in `cli/tests/`, so the `test` job's
  `uv run pytest` runs them and S-010 keeps its two checks. `cli/tests/plugin_paths.py`
  is the one place that knows the plugin root
  (`Path(__file__).parents[2] / "plugin"`). `test_skill_frontmatter_closure.py`,
  `test_using_ai_team_skill.py` and `test_status_report_invocation.py` read through
  it. `test_plugin_structure.py` is the plugin structure test (AC-001.1, AC-002.1,
  AC-008.1): it asserts that `SKELETON_FOLDERS` equals the folders of
  `assets/project/`, so level 1 and the setup skill cannot disagree, and that each
  required section of `assets/root/AGENTS.md`, read with `_markdown_sections` and
  `_content_lines`, is a subset of its `STARTER_GUIDANCE_PLACEHOLDERS` set, so a
  template edit fails the test until the constant gains the new lines.
  `test_session_start.py` runs the session-start check, and `test_required_settings.py`
  covers the keys and their errors.
- No test of `init`, the export, placeholder rendering, a version warning or a level
  4 exists: they were deleted with the requirements they verified.
- Testability seam: the fixture builder `make_project(root, *, project_dir,
  tracker_dir, integration_branch, release_branch, omit=())` in
  `cli/tests/project_fixtures.py` writes `.ai-team.toml` and the skeleton folders;
  `omit` takes `"<table>.<key>"` names for the missing-key cases. Its keyword
  arguments default to the values the tests assert (`ai-team`, `.ai-team/tracker`,
  `dev-agent`, `main`): they are test values the builder always writes into the
  marker, so no product default is exercised.
- Testability seam: the session-start check reads `CLAUDE_PROJECT_DIR` and `PATH`
  only, so its integration tests run the script with `bash` against a fixture project,
  a `PATH` holding a stub `uvx` and the system tools, and no other `ai-team`.

**Demonstrations.** A plugin under test is loaded from the work branch with
`claude --plugin-dir <checkout>/plugin`. Its launcher downloads the release wheel of
the plugin's version, which does not exist before the release, so the CLI built from
the branch is installed into a scratch folder and put first on the `PATH` of the
demonstration's `claude` process only (for example
`UV_TOOL_DIR=/tmp/<demo>/tools UV_TOOL_BIN_DIR=/tmp/<demo>/bin uv tool install <checkout>/cli`,
then `PATH=/tmp/<demo>/bin:$PATH claude --plugin-dir <checkout>/plugin`). The
launcher's own rule lets that `ai-team` run first, and the session check's note about
it is expected during a demonstration. It is never installed into the user's own tool
folder: a user-installed `ai-team` also runs first in every other session, including
the loop that runs the demonstration, and uninstalling it afterwards would remove one
the user installed. When the marketplace release of the plugin is also installed, the
demonstration records which plugin the listed `ai-team:` agents and skills come from,
or disables the installed one for the session. Agents run with their preloaded skills
as subagents, which is how the loops start them; `claude --agent ai-team:<role>` runs
an agent as the main thread and does not preload `skills:`.

**Rejected alternatives.**

- An opt-out of the export (`ai-team init --no-export`, CR-011 and CR-012): the
  definitions would have two sources.
- Symlinks from `plugin/` to CLI sources, or a committed copy kept equal by a test:
  the definitions must exist once.
- A CLI setup command that writes `.ai-team.toml` and the skeleton from flags: the
  setup skill asks for each missing value in the session.
- A 1.x deprecation period before removing `init`: the definitions would exist in two
  places during it.
- Earlier designs of the sources, which the plugin replaced: separate scaffold files
  per tool; one skill body with generated per-tool headers, used while Claude and Codex
  were both exported; a fully structured model of agents and skills that generates
  every tool artifact; and rendering placeholders in a generator (CR-003). The text
  is now delivered as authored, and only the setup skill fills `{{project_dir}}`.

**Seams and deferred decisions.**

- Skill names in agent and skill text resolve to the plugin's `ai-team:` skills only
  when qualified: agents preload them as `ai-team:<name>`, and `using-ai-team` tells
  every agent to invoke `ai-team:<name>`. No code seam: the names are text, and the
  frontmatter closure test checks them.
- Deferred: a CLI command that sets a key (S-011 REQ-019). The key table in
  `core/config.py` is where it would take its names and validators.
- Deferred: `claude plugin validate` in CI. The CI container has no Claude Code, and
  no criterion needs it; the maintainer runs it before a release.

### The pi extension (S-012)

How S-012 is built. Tried on pi 1.10.0 with a stand-in model on 2026-12-17: the six
operations, the brief that marks the role, the model switch, the system-prompt sections,
the refusal, the `PATH` order, and both ways to drive pi in a test. The earlier trial
S-012 cites showed rendered Markdown on pi 1.10.0, and the browser and both ways of
editing on pi 1.6.0 only.

**Where things live (ADR-006).**

| Part | Path |
|---|---|
| Package manifest pi reads, with the development scripts and tools | `package.json` and `package-lock.json` at the repository root |
| The extension's code and its tests | `extension/`, `extension/tests/` |
| Roles and skills, read at run time | `plugin/agents/`, `plugin/skills/` |
| Launcher of the CLI release, and the one version | `plugin/bin/ai-team`, `plugin/.claude-plugin/plugin.json` |

- `pi install git:…` clones the whole repository, so the extension finds `plugin/`
  beside its own folder. The manifest names only the extension's entry file. It declares
  no skills, is `private`, and has no `version`: the plugin manifest's version is the
  only one.
- `extension/` has one module per concern: the skills and roles read from `plugin/`, the
  conversation operations, the CLI, the model tiers, and opening and editing files. It
  has no runtime dependency beyond the packages pi supplies.

**Skills and roles.**

- One function lists the folders of `plugin/skills/` without `board` and `changes`. The
  commands and the list given to the agent both come from it, so they cannot disagree.
- Each skill without `user-invocable: false` is registered as the command
  `ai-team:<name>`. The command reads `SKILL.md` when it runs, drops the frontmatter,
  puts the arguments in place of `$ARGUMENTS` (after the text when the skill has no such
  place), names the skill's folder, and sends the result as the user's message.
- The agent gets a system-prompt section, `ai-team-skills`, with the name
  (`ai-team:<name>`), description and file of every skill in the list, and the rule that
  a skill name in the ai-team's text, with or without `ai-team:`, means the one listed
  there. The skills are not handed to pi's own skill discovery: there the first skill of
  a name wins, so a user's `code-review` could replace the plugin's, and each skill would
  be offered a second time as `/skill:<name>`.
- A role's conversation gets one more section, `ai-team-role`: the body of
  `plugin/agents/<role>.md` and the text of each skill its `skills:` field names. Both
  sections are built from the files before each run, so an edited file is used by the
  next run with no reload.

**The conversation operations.**

- The agent calls one tool, `ai_team_session`, with `operation`, `role`, `tier` and
  `text` (the brief, the report, or what to keep). The shared skill text names this tool
  and its operations, so these names are fixed.
- pi changes sessions only from a command. The tool checks the request, remembers it and
  ends the run. When the run has settled, the extension dispatches its internal command
  `/ai-team-session`, which takes the remembered request and carries it out. Typed by
  hand, with nothing remembered, the command does nothing.
- A request the rules refuse makes the tool fail with the reason, and nothing is
  remembered. The decision is one pure function of the operation, whether the
  conversation is a role's, whether pi saves the conversation, and the roles it has
  already started. A second request in the same run is refused too.
- **The brief marks the role.** The brief is sent as a custom message, `ai-team-brief`,
  that starts the run. Its details hold the role, the file of the conversation that
  started it, and the model to run on. A conversation is a role's when its branch holds
  such a message, and the last one counts. No other state is kept, so closing pi or
  compacting a conversation loses nothing.

  | Operation | How |
  |---|---|
  | `fresh` | New session with this one as its parent, then the brief |
  | `branch` | Copy of the session up to its last entry, then the brief |
  | `branch_compact` | The same copy, compacted on the main conversation's model, then the brief |
  | `resume` | The newest session, by creation, whose parent is this one and whose brief names the role, then the new brief |
  | `return` | Switch to the session the brief names, then the report, headed by the role's name, as a user message |
  | `compact` | pi's compaction with the given focus, then a message that tells the agent to go on |

- Compaction is pi's own, which keeps the most recent messages (pi's
  `compaction.keepRecentTokens`) and summarises the rest. When pi answers that there is
  nothing to compact, the work goes on as it is. When compaction is interrupted or fails
  for another reason, nothing starts, the product owner is told, and the main
  conversation is the open one again.
- An interrupted run settles as aborted: the remembered request is dropped.
- A role's run that settles with no request is asked once for its report. The second time,
  pi shows a warning that names the role and nothing is sent. A Planner's run whose last
  answer holds a question mark ended with a question for the product owner: it is not
  asked, and pi waits. The count starts again when the product owner writes, or with a new brief.
- The status entry `ai-team` in pi's footer names the role, or `main`.

**The CLI.**

- The extension puts `plugin/bin` first on the `PATH` of pi's own process, once. The
  shell tool inherits it, so `ai-team` is the launcher's even when the user has another
  one. Claude Code puts the same folder last; S-012 REQ-013 asks for the other order.
- The tool `ai_team` takes the command's arguments as a list, and an optional text for
  standard input, and runs the launcher with no shell between. It returns standard
  output. On a non-zero exit it fails with everything the command printed. Output longer
  than pi's limit for a tool is cut, with a line saying so. It lists no commands of its
  own, so a new CLI command needs no change here.
- At session start, with an `.ai-team.toml` in the folder or above it and no `uvx` on the
  `PATH`, pi shows a warning that uv is needed.

**Models.**

- `/ai-models` uses pi's selection dialogs and writes `ai-team.json` in pi's personal
  folder (`getAgentDir()`): for each tier set, its provider, model and thinking level.
- The model is decided when a role starts: the tier's model when pi lists it as
  available, otherwise the main conversation's model and thinking level. The brief
  carries the decision, and the role's conversation applies it before its first request.
  It is passed even when no tier is set, because a new session would start on pi's
  default model. pi records the model in each session, so returning and resuming bring
  back the right one.
- With no tier given, the `model` field of the role's definition decides: `haiku` is
  `cheap`, `sonnet` is `standard` and `opus` is `top`.

**Opening and editing.**

- `/open` shows Markdown with pi's own Markdown component in an overlay that scrolls, and
  gives an HTML file to `xdg-open` (`open` on macOS), detached. One
  function decides from the path: Markdown, HTML, or a refusal that names the file and the
  reason. `/edit` refuses a file that does not exist.
- `/edit` runs the editor through `sh`, with the file as a separate argument, so a name is
  never shell code. With `TMUX` set it opens a tmux window and pi stays usable; otherwise
  pi's screen stops until the editor ends, and is then drawn again.

**How the shared text names the tools.** `using-ai-team` holds the one table of
how each tool starts, continues and ends a role. Every other role and skill text says
"start a fresh `<role>`", "start the `<role>` from this conversation", "continue the same
`<role>`", "return the report" and "compact this conversation", and points there.

| Step | Claude Code | pi |
|---|---|---|
| Start a fresh role | The `Agent` tool with `ai-team:<role>` and the tier's model | `fresh` |
| Start a role from this conversation | The same; the brief carries what was decided here | `branch`, or `branch_compact` after a long conversation |
| Continue the same role | A message to the agent that ran before | `resume` |
| Return the report | The final message | `return` |
| Compact this conversation | Nothing to do | `compact` |

The tiers map to `haiku`, `sonnet` and `opus` in the Claude Code column only.

**Tests.** They run real pi 1.10.0 from the development dependencies, never a mocked
extension interface, because what can break is the fit with pi.

- Most integration tests start `pi --mode rpc` with this repository as the package, a
  temporary personal folder (`PI_CODING_AGENT_DIR`), and a stand-in model: a local HTTP
  server in the test, on a free port, that records each request and answers from a
  script. A small line client drives pi, because the one pi ships cannot answer a dialog.
- pi's RPC mode draws no screen. The tests of `/open` with Markdown and of `/edit` run pi
  in a private tmux server and read its pane. "Outside tmux" is the same with `TMUX`
  removed from pi's environment.
- `uvx`, `xdg-open`, the editor and another `ai-team` are stand-in scripts on the test's
  `PATH`. The stand-in `uvx` runs the CLI of the checkout, or prints the release it was
  asked for.
- A test waits for an event, a recorded request or a text on the pane, never for a time.
- The type check (`npm run check`) covers the code and the tests.

**Demonstrations.** Before a release there is no wheel of its version, so `uvx` is a
script in a scratch folder, first on the `PATH` of the demonstration's pi only, that runs
the CLI built from the branch. An extension under test is installed from a local checkout,
or from GitHub at a pushed commit.

**Checks.** Scope and what each needs exposed. Nothing is added to the product for a
check: the tests use pi's own settings, the status entry and stand-ins on the `PATH`.

| Criterion | Method and scope |
|---|---|
| AC-001.1, AC-014.1, AC-015.1, AC-022.1 | Demonstration in the sample project; AC-022.1 also runs the existing plugin tests |
| AC-002.1 | Inspection of `extension/` |
| AC-003.1, AC-003.2, AC-004.1, AC-004.2, AC-005.1, AC-006.1, AC-007.1, AC-008.1, AC-008.2, AC-010.1, AC-010.2, AC-011.1, AC-016.1, AC-017.1 | Integration, RPC mode and the stand-in model; AC-004.2 reads the status entry, AC-016.1 answers the dialogs |
| AC-009.1 | Integration, RPC mode and the stand-in model |
| AC-009.2 | Unit, on the function that decides whether an operation is allowed |
| AC-012.1, AC-012.2 | Integration, RPC mode, a fixture project and the CLI of the checkout |
| AC-013.1, AC-013.2, AC-019.1 | Integration, RPC mode and stand-in scripts |
| AC-018.1, AC-020.1, AC-020.2 | Integration, pi in a private tmux server; AC-020.2 also with the stand-in model, because `/edit` has no screen to give the editor in RPC mode |
| AC-018.2 | Unit, on the function that decides how `/open` treats a path |

**Seams and deferred decisions.**

- No volatility seam. Reading `plugin/` and calling pi each sit in the modules that need
  them; an adapter over pi's interface would have one user.
- Deferred: the work board and notices in pi (S-012 REQ-021). Nothing here depends on it.

**Rejected alternatives.**

- pi's own skill discovery and `/skill:` commands: a name collision can pick another
  skill, and arguments are added after the text instead of in their place.
- A reload after `/edit`: not needed, since the files are read for each run.
- One tool for each CLI command: a second description of the CLI that would go stale.
- Replacing pi's shell tool to set the `PATH`: changing the process environment is one
  line and leaves the tool alone.
- A role recorded in a file or in memory: the brief already says it and stays with the
  conversation.

### Opening files beside the conversation (CR-014)

How CR-014 changes `/open` and adds the tool `open_file`. For Markdown and for the
opener's result, this section replaces the first bullet of "Opening and editing" above. The code
stays in `extension/files.ts`. Tried on Debian 13 with pi 1.10.0 on 2026-12-18: the tmux
pane, `less` with pi's rendering, a window of GNOME Terminal and one of xterm, a terminal
that cannot start, and pi taking input while a command waits.

**Where Markdown opens.** One pure function picks the place from pi's mode, the platform,
the environment and the programs on the `PATH`:

| Place | When |
|---|---|
| tmux pane | pi has its terminal screen, `TMUX` is set, and `less` is on the `PATH` |
| New terminal window | The same without `TMUX`, on Linux, with `DISPLAY` or `WAYLAND_DISPLAY` set and `x-terminal-emulator` on the `PATH` |
| Inside pi | Everything else |

- A place that fails is followed by the view inside pi, never by another place. With
  `open_file` there is no view inside pi: the tool fails with a message that tells the
  agent to ask the product owner to type `/open <file>`.
- `x-terminal-emulator` is the command Debian and its derivatives give the user's default
  terminal. It takes `-e` and a command with its arguments. A system without it shows the
  document inside pi.

**The document.** Pi renders it with its own Markdown component and theme, because a
separate process cannot load pi's packages. The text goes to a new file with a random name in the
system's temporary folder, created with mode 0600 and only if the name is free. The pane
or window runs one constant command, with the file as an argument of its own:

```sh
sh -c 'exec < "$1" && rm -- "$1" && LESS= less -R' sh <file>
```

- The file is deleted as soon as it is open, so it does not stay while the document is
  read. `less` reads the open file and takes its keys from the terminal. Pi deletes the
  file itself when the place fails.
- `LESS` is emptied because a user's `-F` would close a short document at once.
- Width: in tmux, half of pi's pane, `floor((pane_width - 1) / 2)`, given to
  `split-window -h -l` and to the renderer. In a window, 80 columns, the usual width of a
  new terminal: `x-terminal-emulator` has no option for the size.
- The pane is opened with `-t` and pi's own `TMUX_PANE`, so it is beside pi whatever window
  the user looks at. `/open` gives it the keyboard, and closing it gives the keyboard back
  to pi. `open_file` adds `-d`, so what the user is typing still goes to pi.

**Whether it opened.** In tmux, the exit status of `split-window`. For a window, pi waits
for the first of: the file is gone (it opened), the terminal cannot be started or ends with
an error (it failed), or 10 seconds have passed (it failed). An exit with status 0 decides
nothing, because some terminals hand the window to a running process and end. The terminal
is started detached, with no standard streams, and outlives pi. A window that comes after
the limit finds no file and closes.

**The opener.** It is started as before. Pi waits for the first of: it ends, it cannot be
started, or 5 seconds have passed. An error, a non-zero status or a signal is a failure,
reported with the file's name. An opener still running after 5 seconds counts as
successful, and how it ends later is ignored: on some desktops it lives as long as the
browser.

**Waiting.** The command's handler and the tool await these results. Pi takes input while a
command's handler waits. Nothing is left running to report later, because pi refuses a notice
from a conversation that has been replaced.

**One path for both.** `/open` and `open_file` (one parameter, `path`, read from the project
folder) share the decision on the file, the opener and the opening of a place. They
differ in how they report (a notice, or a result or an error of the tool), in the
keyboard, and in the view inside pi, which only `/open` has.

**Checks.** Nothing is added to the product for a check. The stand-in
`x-terminal-emulator` opens its command in a window of the test's own tmux server, so the
real `sh` and `less` run. Pi's environment in the tests has no `DISPLAY` unless a test sets one,
so no test opens a window on a desktop.

| Criterion | Method and scope |
|---|---|
| AC-018.1 | Integration, pi in a private tmux server: in tmux, outside it with the stand-in terminal, and outside it with no display. The first two also send pi a message while the document is open, and find the temporary folder empty. In tmux, the active pane is the document's after `/open` and pi's after `q` |
| A terminal that fails to start (AC-018.3) | Integration: the stand-in terminal ends with status 1 and the document is shown inside pi |
| AC-018.2 | Unit, as before |
| AC-019.1, AC-019.2 | Integration, RPC mode and a stand-in opener; AC-019.2 also through `open_file` |
| AC-023.1 | Integration: the HTML file in RPC mode, the Markdown file in the private tmux server, both with the stand-in model calling the tool; pi's pane is still the active one |
| AC-023.2 | Integration, pi in a private tmux server with `TMUX` removed: once with no display, once with the stand-in terminal ending with status 1 |
| AC-023.3 | Integration, RPC mode and the stand-in model; the reasons are those of the unit tests of AC-018.2 |
| The choice of the place, with its boundary cases | Unit, on the function that decides |

The two time limits are guards, and no test waits for them.

**Seams and deferred decisions.** None. Another terminal command is one more case in the
function that picks the place, if a system without `x-terminal-emulator` asks for it.

**Rejected alternatives.**

- The window reports its size and pi renders for it: a second exchange between pi and the window,
  to save a narrow column in a wide window.
- A list of terminals to try (`gnome-terminal`, `konsole`, `kitty`): each takes its command
  in its own way, and the view inside pi already covers the rest.
- Deleting the file when `less` ends: it would stay behind when the window is killed, and
  pi would need another sign that the window opened.
- Reporting an opener that fails at any time: a browser that crashes an hour later would be
  reported as a file that did not open.

### The notice with no ai-team project (CR-015)

How CR-015 is built. Tried on pi 1.10.0 on 2026-12-18: the notice stays on pi's screen
after the start, and opening a new conversation gives the reason `new`.

- pi's `session_start` event carries a reason. The notice is shown only for `startup`,
  which pi sends once for each process. A new, resumed or copied conversation and a reload
  have other reasons, so no state is kept.
- The handler that warns about uv (`extension/cli.ts`) shows it, as an `info` notice of pi:
  it is on the screen only and never in the conversation.
- It is shown when no `.ai-team.toml` is in the folder or above it, and a `.git` is. The
  first is the check the uv warning already uses, and the rule by which the CLI finds a
  project. The second is the same walk up the folders for another name; `.git` may be a file,
  as in a worktree. No `git` is run.

**Checks.** Nothing is exposed for a check.

| Criterion | Method and scope |
|---|---|
| AC-024.1 | Integration, RPC mode and the stand-in model: start, open a new conversation, send one message, then count the notices and read the request |
| AC-024.2 | Integration, RPC mode: the notices recorded once pi has answered a first request |

**Seams and deferred decisions.** None. A setting that turns the notice off is not built
until it is asked for (CR-015, Risks).

### The launcher fetches uv when it is missing (CR-016)

How CR-016 is built. The design stays in `plugin/bin/ai-team`, which both agent tools
run, as a few bash functions with no new file and no new dependency.

- **Order.** With `uvx` on the `PATH` the launcher runs `uvx --quiet --from <wheel url>
  ai-team <arguments>` as it does today. Otherwise it uses `<cache>/ai-team/uv/<uv
  version>/uv`, downloading it first when that file is not there, and runs
  `<that uv> tool run --quiet --from <wheel url> ai-team <arguments>` (`uvx` is that
  command's short name). Only `uv` is taken from the archive, so one file is the whole copy.
- **Cache folder.** `<cache>` is `XDG_CACHE_HOME` when it is set to an absolute path,
  otherwise `$HOME/.cache`, on Linux and macOS alike, as uv itself does. A relative or
  empty `XDG_CACHE_HOME` is ignored, as the XDG rules say. With neither an absolute
  `XDG_CACHE_HOME` nor a `HOME`, the download fails with that cause. The version is part of
  the path, so a new pin downloads its own copy. The launcher leaves the folders of older
  pins alone: the user can delete the cache.
- **The pin.** A block at the top of the launcher holds `uv_version` and a `case` on
  `"$(uname -s) $(uname -m)"` that sets the target and its SHA-256 for each platform:
  `Linux x86_64` gives `x86_64-unknown-linux-musl`, `Linux aarch64` and `Linux arm64` give
  `aarch64-unknown-linux-musl`, `Darwin x86_64` gives `x86_64-apple-darwin`, and `Darwin
  arm64` gives `aarch64-apple-darwin`. Any other platform fails, naming it, also where
  uv publishes a build for it (32-bit and other Linux architectures): the launcher pins
  these four and no others. The Linux
  builds are uv's static musl ones, so the launcher needs no check of the C library.
  A comment above the block says where the values come from: the archive is
  `https://github.com/astral-sh/uv/releases/download/<uv version>/uv-<target>.tar.gz`
  and its checksum the `.sha256` file published beside it. Updating the pin means editing
  the version and the four checksums by hand. The pinned uv must be able to fetch a Python
  that satisfies the CLI's `requires-python`; the pin is the latest uv release on the day
  the task makes it.
- **Bash 3.2.** macOS runs the launcher with its own bash 3.2, so the code uses no
  associative arrays, `mapfile` or case conversion. That is why the pin is a `case`.
- **Download and check.** `curl --fail --silent --show-error --location --proto '=https'
  --output` writes the archive into a private folder made with `mktemp -d
  "<cache>/ai-team/uv/.download-XXXXXX"`, which is on the same file system as the copy.
  `sha256sum`, or `shasum -a 256` where there is no `sha256sum` (macOS), gives its
  checksum. The launcher compares it with the pin before running or extracting anything,
  then extracts only `uv-<target>/uv` with `tar -xzf`.
- **Putting it in place.** `mkdir -p` makes the version folder, and `mv -f` renames the
  extracted `uv` into it. A rename on one file system happens in one step, so a run sees
  either no copy, and downloads, or a whole verified one. When two runs start at once,
  each downloads into its own private folder and renames a file with the same contents;
  whichever rename comes last wins, and both run a whole copy. Nothing is locked.
- **Clean-up.** A `trap` on `EXIT` removes the private folder when the launcher fails or
  is interrupted. On success the launcher removes it itself before `exec`, because an
  `exec` runs no `EXIT` trap. A folder left by a killed run is never read, since only the
  renamed `uv` counts as a copy.
- **What is printed.** Before the download, one line on stderr:
  `ai-team plugin: uv is not on the PATH; downloading uv <version> into <folder>, once.`
  No command of the download writes to stdout, so stdout is the CLI's own. Every failure
  goes through one function that prints one line and exits 127:
  `ai-team plugin: cannot download uv <version>: <cause>. Install uv
  (https://docs.astral.sh/uv/) to run ai-team without the download.` The causes are: no
  `curl`; a platform the launcher has no pinned uv for, naming it; the cache folder cannot
  be made or written; curl failed, with curl's own message, taken from its stderr; neither
  `sha256sum` nor `shasum`; a checksum that does not match; and an archive that does not
  extract. It is one line because the extension's `runCli` and the plugin's board show the
  last line of stderr when a command fails.
- **What the launcher writes.** Only under `<cache>/ai-team/uv/`. It adds nothing to the
  `PATH` and edits no shell profile: it never runs uv's installer or `uv tool
  update-shell`. The uv it runs then writes what any uv writes when it runs a tool: its
  own cache (`<cache>/uv`) and, when no Python on the machine meets the CLI's
  `requires-python`, the Python it downloads into uv's data folder
  (`~/.local/share/uv/python` by default). That is uv's behaviour, the same as with an
  installed uv, not the launcher's.
- **Session checks.** `plugin/hooks/session-start.sh` loses its note about a missing uv;
  the note about another `ai-team` on the `PATH` and the exported-copies notice stay.
  In `extension/cli.ts` the `session_start` handler loses its uv warning (`UV_WARNING`
  and its condition) and keeps the CR-015 notice. `isOnPath` stays: `extension/files.ts`
  uses it for `less` and the terminal. Nothing else in the extension changes, since it
  runs the same launcher and already passes stderr on when a command fails. When CR-016 is
  built, the sentences about uv being needed in the S-011, S-012 and CR-015 sections above
  no longer hold. Spec-truth reconciliation brings them in line with this section.

**Tests.** They live in `cli/tests/test_launcher.py`, a pytest test beside
`test_session_start.py`, so the `test` job runs them (S-010). They never reach the network
or the user's cache.

- Each run gets a `PATH` of stand-ins and links to the system tools it needs (`bash`,
  `sed`, `dirname`, `mkdir`, `mktemp`, `tar`, `gzip`, `mv`, `rm`, `cut`, `sha256sum`).
  `HOME` and `XDG_CACHE_HOME` point into the test's own folder.
- The stand-in `curl` records its arguments in a file, then copies a fixture archive to
  the `--output` path, or prints a curl-like error and exits 6. The fixture archive is
  built by the test with `tarfile`, with a stand-in `uv` script that prints its arguments
  and creates a marker file in the test's folder, for each of the four targets. The
  marker shows whether anything from the archive ran.
- Checksums: for the runs that must succeed, the test copies the launcher and
  `.claude-plugin/plugin.json` into a fixture plugin folder and replaces each 64-digit
  checksum in the copy with the fixture archive's. It asserts that it replaced four. The
  mismatch test runs the launcher unchanged, so the real pins fail against the fixture.
- A stand-in `uname` gives each of the four platforms, and one other, to check the URL
  asked for and the refusal.
- Two runs started together: the stand-in `curl` of each run writes a file and waits until
  the other run's file exists before copying, with a time limit that fails the test. The
  test then checks that both runs printed the stand-in uv's output and that the version
  folder holds one `uv` and no private folder is left.
- `test_session_start.py` drops its stub `uvx`, so AC-017.2 runs with no uv on the `PATH`.
  The extension's AC-013.2 tests are removed with the criterion. One test is kept with its
  expectation reversed: in a project with no `uvx` on the `PATH`, pi shows no warning. The
  `isOnPath` test is relabelled to the CR-014 criterion that relies on it.

**Checks.** The criterion identifiers are those the CR's possible amendments propose. The
product exposes nothing for a check: the tests set `PATH`, `HOME` and `XDG_CACHE_HOME`,
and copy the launcher into a fixture plugin folder.

| Criterion | Method and scope |
|---|---|
| S-011 AC-022.1 | Integration: stand-in `uvx` and recording `curl`; stdout is the stand-in's, `curl` was not called, and no cache folder exists |
| S-011 AC-022.2 | Integration: no `uvx`, the patched copy and the fixture archive. The first run exits 0, its stdout is the stand-in uv's alone, it prints one stderr line, and it calls `curl` once with the pinned URL. The second run calls no `curl` and prints nothing on stderr |
| S-011 AC-022.3 | Integration: no `uvx`, the patched copy, and a stand-in `curl` that fails (exit 6). Exit 127, stderr is one line naming curl's failure and the uv install, no `uv` in the version folder and no private folder left; a run after it with a working stand-in `curl` calls `curl` again |
| S-011 AC-022.4 | Integration: no `uvx`, the unchanged launcher and the fixture archive, so the real pins do not match. Exit 127, one line naming the checksum, no `uv` in the version folder, and no marker file: nothing from the archive ran |
| S-011 AC-022.5 | Integration: no `uvx` and no `curl` on the test's `PATH`. Exit 127, one line naming the missing `curl` and the uv install, no `uv` in the version folder |
| S-011 AC-022.6 | Integration: no `uvx`, a stand-in `uname` giving a platform outside the four (`Linux riscv64`). Exit 127, one line naming that platform and the uv install, `curl` not called, no `uv` in the version folder |
| S-011 AC-022.7 | Integration: no `uvx`, the patched copy, a fixture `HOME` holding `.profile`, `.bashrc` and `.zshrc`, and `XDG_CACHE_HOME` inside it. The test lists every file under the fixture `HOME`, with its contents' hash, before and after one downloading run: every new or changed file is under `<cache>/ai-team/uv/`, and the profile files are unchanged. The stand-in uv writes nothing there, so this checks the launcher's own writes, which is what the criterion states |
| S-011 AC-023.1 | Integration: no `uvx`, the patched copy, two launcher processes started together, each with a stand-in `curl` that waits for the other's before it writes the archive (time limit fails the test), so both downloads overlap. Both exit 0 and print the stand-in uv's output; the version folder holds one `uv` equal to the fixture's, and no private folder is left |
| S-011 AC-017.2 (changed) | Integration, the existing session-start test with no `uvx` on the `PATH` |
| The pin itself | Inspection: the four checksums equal the `.sha256` files of the pinned release. Demonstration on a Linux x86-64 machine with network: with no uv on the `PATH` and a scratch `XDG_CACHE_HOME`, `plugin/bin/ai-team --version`, at a released plugin version, downloads uv once, prints that version and downloads nothing the second time. This also shows that the musl build fetches a Python that runs the CLI |

**Seams and deferred decisions.** No volatility seam; the Evolution phase needs none.
Deferred: Windows (S-012 excludes it); a script that refreshes the pin, since by hand is
what CR-016 asks for; removing the copies of older pins and the private folders of killed
runs, which nothing reads.

**Rejected alternatives.**

- uv's own installer script (`curl … | sh`): it edits shell profiles and puts uv on the
  user's `PATH` unless told otherwise, and it runs a script that the launcher cannot check
  against a pin.
- Checking the checksum against the `.sha256` file downloaded beside the archive: it comes
  from the same place as the archive, so it proves nothing a pin does not.
- A lock around the download: one rename per run already keeps a partial file from being
  run, and a lock left by a killed run would need clean-up rules.
- The `gnu` Linux builds: the launcher would have to tell glibc from musl to pick one.
- Overriding the checksum or the download URL through an environment variable for the
  tests: that would add a way around the pin to the product only for tests.

### The board in pi (S-012 0.6 amendment, REQ-025–REQ-029)

How the board of S-012 REQ-025 to REQ-029 is built. Of
REQ-021, progress by spec, the list of what waits for the product owner and the notices
stay deferred. Checked in pi 1.10.0's source on 2026-12-18: how the editor gets keys, how
shortcuts and raw input are dispatched, that a session replacement removes extension
overlays, and that session_start runs before pi fills the prompt history. Tried the same
day: the extension's module, and what it holds, is the same after two new conversations.

**Modules.** `/open`, `/edit` and `open_file` keep their behaviour.

| Module | Holds |
|---|---|
| `extension/board.ts` (new) | `/board`, the Left key, the view (layout, keys, rendering), reopening it after a conversation change, and its refreshes |
| `extension/now.ts` (new) | What Now shows: the CLI calls, and the rows built from their results |
| `extension/browse.ts` (new) | The entries of a folder; what the preview of a file is |
| `extension/files.ts` | Exports what the board shares with `/open` and `/edit`: whether a path is Markdown or HTML, `openInBrowser`, and editing a file, with the editor run on pi's terminal taken out of `/edit` into a function given pi's screen |
| `extension/cli.ts` | Exports a call of the launcher that returns standard output, or fails with the last non-empty line the CLI wrote on standard error |
| `extension/index.ts` | Sets the role of the status entry and of Now from one value, at session start and before each run |

**Opening it.**

- `/board` opens the board in pi's terminal screen; in any other mode it notifies an
  error: the board needs pi's terminal screen.
- Left: at each session start in the terminal screen, the board wraps the prompt editor.
  It takes the editor factory already set (`ctx.ui.getEditorComponent()`), or, with none,
  pi's own `CustomEditor` with `embedWorkingStatus: true`, as pi's default editor has.
  It sets a factory that builds that editor and replaces the instance's `handleInput`:
  Left (`matchesKey(data, "left")`) with `getText() === ""` opens the board; every other
  key, and Left with text, goes to the editor's own handler.
- Why this is safe. pi gives a key to the editor only while it has the keyboard, so Left
  in pi's selectors and dialogs, some of which use Left, is never taken. Left with text
  reaches the editor unchanged. Another extension's editor set before this one is kept,
  with its own keys and look. One set after it that follows pi's composition rule
  (`getEditorComponent` first) keeps the Left key. One that replaces the editor without it
  removes only the Left key: `/board` still opens the board. pi copies the text, padding,
  autocomplete and app keys into a custom editor, and fills the prompt history after the
  extensions' session_start, so nothing of the prompt is lost.
- The board is an overlay of `ctx.ui.custom`, over the whole screen, as the view of
  `/open` is. Nothing awaits its promise. It adds nothing to the conversation and does not
  stop a run.
- Rejected: `pi.registerShortcut("left")`, because pi consumes every key a shortcut
  matches, so Left could not move the cursor with text in the prompt;
  `ctx.ui.onTerminalInput`, because it receives every key whatever has the keyboard and
  cannot tell that the prompt has it, so Left in a selector would open the board.

**Staying open across a change of conversation.** When a role starts, returns or is
resumed, pi replaces the session and removes every extension overlay without closing it.
The board's state (section, folder, selections, scroll, keyboard owner) is kept in
`board.ts`'s module and cleared only when the board closes. `session_shutdown` closes the
tracker watcher. At the next session start in the terminal screen, a state that is still
set is shown again with the new context, and Now is read again. While the board is open it
has the keyboard, so only the agent's conversation operations replace the session.

**Now.**

- The role is the value `index.ts` gives the status entry `ai-team`: the starting brief
  before a run, else the open conversation's brief, else none. Now shows the role, or
  that no role is at work. A role that changes updates Now.
- Items: `ai-team list tasks --state in-progress --json` and
  `ai-team list bugs --state in-progress --json`, run at the same time. When a task names
  a `spec` or `plan`, `ai-team list specs --json` and
  `ai-team list change-requests --json` give their titles and files. Rows: each task, then
  its plan and spec, indented, each ID named once across Now (a plan that is the spec is
  one row); then each bug. Each row holds its file; one the lists do not give has none,
  and its preview is empty. With no item, Now says that nothing is in progress.
- The first failing call ends the reading. Now shows its message in one line, cut to the
  pane's width; Files is unaffected.
- Refreshes: when the board opens or is shown again, when the role changes, and when the
  tracker folder changes. `ai-team tracker path` is run once for each opening. Its folder
  is watched with `fs.watch` and `recursive: true`, and changes coming within 100 ms are
  read once. A read that is asked for while one runs is run once, after it. Without a
  tracker folder, nothing is watched.

**Files.**

- The root is `ctx.cwd`. A folder is read with `readdirSync`. A link is listed as what it
  points to, and an entry that cannot be read as a file. `.git` is always left out.
  Folders come first, then files, each in code-unit order of the name.
- What git ignores is listed like any other entry, by the product owner's decision after
  trying the board: git is not asked.
- Right or Enter on a folder lists it with the first entry selected. Left lists the folder
  above with the folder left behind selected, and at the root closes the board.

**The preview.**

- A file over 1,048,576 bytes (from `stat`) is not read: the preview says that it is
  larger than 1 MB. Otherwise its bytes are read, and a file with a NUL byte, or that a
  `TextDecoder("utf-8", { fatal: true })` refuses, is not a text file: the preview says
  so. Anything else is text.
- Markdown (the extensions `/open` uses) is rendered with pi's `Markdown` component and
  `getMarkdownTheme()`, at the preview's width. Other text is shown line by line as in the
  file, cut at the width and not wrapped, with tabs turned into spaces and other control
  characters shown as U+FFFD, so that a file never sends the terminal a sequence.
- The file is read when it is selected, never watched. A folder or a row with no file
  leaves the preview empty.
- With the keyboard, Up and Down scroll by one line, PgUp and PgDn by the preview's height
  in lines, Home to the first line and End to the point where the last line is at the
  bottom, which is also as far as any key scrolls. PgUp and PgDn are matched as the view
  inside pi of `/open` matches them (`tui.select.pageUp`, `tui.select.pageDown`), and Home
  and End with `matchesKey`.
- Enter on an HTML file calls `openInBrowser`. A failure is reported with
  `ctx.ui.notify`, as `/open` reports it. It is also shown on the board's last line until
  the next key, because the board covers the conversation. The board stays open with the
  file selected.
- `e` on a file edits it as `/edit` does: in tmux, a window of its own. Outside tmux, the
  board stops pi's screen (`tui.stop()`), runs the editor, then starts the screen and
  draws it again, with the board still open. A missing editor, or a status other than 0,
  gives `/edit`'s message in the same way as the browser's. `e` on a folder does nothing.

**Layout.** It is computed at each render from the width pi gives the overlay, so a resize
needs nothing else. At 100 columns or more, the list takes `floor(width / 3)` columns,
then a one-column divider, then the preview. Under 100, one pane is shown: the list, or
the preview while it has the keyboard. The list shows `Now` and its rows, then `Files`
with the folder's path from the root, and its entries scrolled to keep the selection in
view. The selected section's heading is marked. The last line holds the keys, or the
latest error. The other keys are matched with `matchesKey`, as the contract names them, and
not through pi's remappable keybindings.

**Checks.** Nothing is added to the product for a check. The test support gains one thing:
`startPiScreen` takes the screen's columns and rows, 150 by 50 when not given, for
AC-029.1. The fixtures use what exists: `fixtureProject`, `standInUvx("checkout")` with
`runCheckoutCli` for the tracker, the stand-in opener and editor of the `/open` and `/edit`
tests, and `hold()` of the stand-in model for a run in progress.

| Criterion | Method and scope |
|---|---|
| AC-025.1 | Integration, pi in a private tmux server with the stand-in model: a held run, Left, Tab, the run released, Esc; then `/board` and `q`; the next recorded request holds nothing of the board |
| AC-025.2 | Integration, private tmux server: type `abc`, Left, `X`; the prompt reads `abXc` and no board is drawn |
| AC-025.3 | Integration, RPC mode: the notice of `/board` |
| AC-026.1, AC-026.2, AC-026.4 | Integration, private tmux server, a fixture project and the checkout's CLI; AC-026.1 starts a Developer through the stand-in model, and its task, spec and plan are written in the fixture's tracker and project folder; AC-026.4 leaves out `[tracker] dir` |
| AC-026.3 | Integration, private tmux server, the stand-in model and the checkout's CLI: the board opened during a held run; the test sets a task in progress with the CLI, then the model asks for a fresh Developer; the screen shows both, and no key reopened the board |
| AC-027.1 | Integration, private tmux server |
| AC-027.2 | Integration: `browse.ts`'s listing called on a fixture git repository, with no pi |
| AC-028.1–AC-028.3 | Integration, private tmux server; AC-028.1 reaches the end with End; AC-028.2 with the stand-in opener, AC-028.3 with a small PNG and a 1,048,577-byte text file |
| AC-028.4 | Integration, private tmux server with the stand-in editor: its window names the file. A second test outside tmux checks that pi's screen and the board come back once the editor ends, as AC-020.1 does for `/edit` |
| AC-029.1 | Integration, private tmux server at 99 and at 100 columns |
| The text test, the size limit and the order of entries | Unit, on `browse.ts` |
| Now's rows, each ID once | Unit, on `now.ts`, from given CLI results |

**Seams and deferred decisions.** No seam: the project is in the Evolution phase, and every
part has one user. Deferred, with REQ-021: progress by spec, the waiting list and notices.
They would add rows to `now.ts` and nothing to how the board opens.

**Rejected alternatives.**

- Polling the tracker while the board is open: it runs the CLI through `uvx` every few
  seconds, where the watcher reads the tracker only after it changed.
- Refreshing only after the agent's tool calls: it misses a change made outside pi.
- Reading the tracker's files directly: the CLI owns their format (S-006), and the
  extension already reaches the work items only through it.
- Leaving out what git ignores, with an exception for the tracker folder: built first, and
  removed because the product owner wants to see those files.

### The CLI on the standard library (CR-017)

How CR-017 is built (ADR-007). The behaviour of every kept command stays as it is; the
existing tests are the check that it did, so each step of the work leaves them passing.

- **The command table.** `cli.py` holds `build_parser()`, written as plain `argparse`
  calls: a subparser per command group and per command, with each argument's help beside
  it. Each command sets `run="<module>:<function>"` with `set_defaults`. The parser is
  made with `prog="ai-team"` and `color=False`, so help is plain text in a terminal too.
  A group given no command is a usage error (subparsers with `required=True`), and every
  usage error exits 2, as with Typer. `--version` (`-V`) prints `__version__` from
  `ai_team/_version.py`, which `hatch-vcs` writes at build time, instead of asking
  `importlib.metadata`.
- **One entry point.** `main(argv=None) -> int` writes the development warning to stderr
  first, so `--help`, `--version` and usage errors carry it once too (S-003 REQ-001).
  It then parses, imports `ai_team.commands.<module>`, calls `<function>(args)` with the
  parsed `Namespace`, and returns the function's exit code (`None` is 0). A command fails
  by raising `CliError(message, code=1)`, which `main` prints as one stderr line; a
  `ProjectSettingError` prints `Error: <message>` and exits 1, as today. The console
  script is `ai-team = "ai_team.cli:main"`. The discovery in `commands/__init__.py` and
  the `NAME` and `app` of each module go.
- **Loading only what a command needs.** `cli.py` imports `argparse` and `sys` only. The
  command's module is imported after parsing, so `--help`, `--version` and a usage error
  import no command module. A command module imports the `core` modules it uses; `core`
  imports only the standard library and never `commands`.
- **Plain output.** `render.py` keeps `print_json` and gets `print_table(columns, rows)`:
  a header row and one row per item, each column padded to its widest cell, two spaces
  between columns. Nothing is cut or wrapped, in a terminal or a pipe, so what B-052 fixed
  stays fixed. `show` and `status` print their Markdown as it is written. All output goes
  through `sys.stdout` and `sys.stderr` looked up when it is written, never bound at
  import time, so the tests can capture it.
- **Frontmatter.** `core/frontmatter.py` is the only code that knows the fences. It
  replaces the eight fence splits (`core/models.py`, two in `core/fs.py`, `core/ids.py`,
  `core/plan_checks.py`, `commands/adr.py`, `commands/spec.py`, `commands/_shared.py`).
  - *Fences.* The frontmatter is the lines between a first line `---` and the next line
    that is `---`. The body is the text after the closing line, less one leading blank
    line, as today.
  - *What is read.* Blank lines and lines whose first non-blank character is `#` are
    skipped. Every other line starts a field `key: value` at column 0, with a key of
    letters, digits, `-` and `_` that starts with a letter or `_` and appears once. The
    value is one of: a plain scalar, ending at the first ` #`; a single-quoted scalar, in
    which `''` is `'`; a double-quoted scalar with the escapes of YAML 1.2 (`\n`, `\t`,
    `\e`, `\0`, `\_`, `\N`, `\xNN`, `\uNNNN`, `\UNNNNNNNN` and the rest of its table),
    which `ruamel.yaml` wrote for a title with a control character; a flow list `[a, b]`
    of plain or quoted items, `[]` being empty; nothing, followed by `- item` lines all
    at one indentation, which is a block list, or by no such line, which is null; `null`
    or `~`, which is null. A null or empty list item (`- null`, `- ~`, `-`) reads as the
    string `None`, as CLI versions on `ruamel.yaml` read it. A value is a string as
    written, a list of strings, or null; no number, boolean or date is typed, so
    `2026-12-18T10:00:00Z` stays as written. Only a space and a tab are blanks: a `#`
    starts a comment only after one of them, and any other Unicode space (U+00A0, U+3000)
    is text that is kept, at either end of a value too.
  - *Folded values.* CLI versions before the B-024 fix (2026-10-20) wrapped long titles
    at `ruamel.yaml`'s width of 80, and this repository's tracker still holds such files
    (B-001, B-002, CR-002 and archived tasks). So a plain, a single-quoted and a
    double-quoted scalar are read over the lines that follow, as YAML folds them: a line
    break reads as one space, each blank line as a line break, and the blanks around a
    line break are dropped. A plain scalar goes on over lines indented with spaces, and
    starts on the line after the key when its first word passed the width; a comment
    ends it. A quoted scalar goes on until its closing quote, whatever the lines hold; a
    backslash that ends a line of a double-quoted one joins the next line to it.
  - *What is refused.* Anything else raises `FrontmatterError` naming the file and the
    line: a nested map, a `|` or `>` block scalar, an anchor, alias or tag, a `{` flow
    map, a key given twice, a line with no key, a quoted scalar that never closes, an
    escape YAML does not know. So does a line this reader would read differently from
    YAML: `: ` in a plain value or `:` at its end, in a continuation line and a list
    item too (`status: pending` followed by ` title: abc`); a line that continues a
    plain value after a comment, or is indented with a tab; a value that starts with
    `- ` or `? `; a list in a list, or list items indented differently; a key that is a
    boolean or null word; and a line break other than LF or CRLF (a lone CR, U+0085,
    U+2028, U+2029). The rule is that the reader gives the value `ruamel.yaml` gave or
    refuses the file, and never gives another value silently. `validate` reports it as
    its existing `frontmatter-invalid` finding, `check-layout` as a level 2 finding
    (S-003 REQ-007), `next`, `list` and `status` skip the file and report it (S-006
    REQ-018), and a command on that one file fails with the message. Nothing rewrites
    such a file.
  - *Writing a change.* `set_field(text, key, value)` and `remove_field(text, key)` touch
    only that key's lines. A changed key becomes one line in place, keeping the ` # ...`
    comment its first line had (`status: completed  # planned | pending | ...`), set apart
    from the new value by a space when it was glued to a closing quote or bracket
    (`status: 'pending'# note`, which YAML reads as a comment); a new key
    is added as the last frontmatter line; a removed key loses its lines. Every other line,
    the body included, stays byte for byte. A file is still written whole and atomically
    (`os.replace`), as today. A new artifact's frontmatter is written whole, in its kind's
    field order, as today.
  - *Writing a value.* Plain when it starts with a letter, holds only letters, digits,
    spaces and `-_./()+`, does not end in a space, and is not `true`, `false`, `yes`,
    `no`, `on`, `off` or `null` in any case. Double-quoted when it holds
    a character YAML does not allow raw or reads as a line break (a control character,
    U+007F to U+009F, U+2028, U+2029, U+FEFF), each written as `\t`, `\n`, `\xNN` or
    `\uNNNN`, escapes `ruamel.yaml` reads too. Otherwise single-quoted, with `'` doubled. Dates and versions so
    keep the quotes they have today (`'2026-12-18'`, `'0.1'`). A list with items is
    written in block form (`- T-012`), as today, and an empty one as `[]`.
  - *Equal to today.* `--json` turns every value into a string today, so reading the text
    as written gives the same object. A prototype of these rules read all 347 frontmatter
    blocks of `docs/ai-team/`, the tracker and the templates on 2026-12-18 and gave the
    same values, keys and key order as `ruamel.yaml` for every one (two were first refused
    because the prototype checked a continuation line like a value; a continuation line
    is taken as it is). The only typed values `ruamel.yaml` found were unquoted dates,
    which read the same. A difference remains only for an unquoted number or boolean,
    which `ruamel.yaml` reformats (`0.10` to `0.1`, `true` to `True`), and for an
    unquoted timestamp with a time (`2026-12-18T10:00:00Z`, which it gave as
    `2026-12-18T10:00:00+00:00`). After the review of the module the comparison was run
    again with `ruamel.yaml`: the 383 frontmatter blocks of `docs/ai-team/`, the
    templates, `plugin/` and the tracker read the same; 45,000 generated titles that
    `ruamel.yaml` wrote plain, single- and double-quoted at width 80 read as it read
    them, but for 153 it wrote with a raw U+0085, U+2028 or U+2029, which are refused;
    and of 450,000 generated frontmatter blocks none read as another value.
- **One artifact type.** `core/models.py` holds one `Artifact` (kind, path, the ordered
  fields, the frontmatter lines, the body) and one table of required fields and field
  order per kind, in place of the five dataclasses, five parse functions and five field
  lists. The `--json` object stays the fields plus `path` (`artifact_object`, S-006
  REQ-017).
- **File names.** `core/slug.py` `slugify(title)`, done in the order python-slugify
  does it: decode `&name;`, `&#NN;` and `&#xHH;` (`html.entities.name2codepoint`), take
  the NFKD form, drop what is not ASCII, lowercase, remove a comma between two digits,
  turn every run of other characters into one `-`, and strip `-` from both ends. For
  300,000 random titles of ASCII letters, digits and punctuation it gave python-slugify's
  slug for all but two, each an entity that names a non-Latin symbol; accented Latin
  letters lose their accent as today. Letters with no accent to remove (`ß`, `æ`, `ø`,
  `œ`) and other scripts are dropped where python-slugify spelled them out. A title that
  leaves no slug (today it gives `T-012-.md`) gets the kind as its slug, the kind as the
  `new` command names it: `task`, `bug`, `change-request`, `spec` or `adr`
  (`T-012-task.md`, `CR-018-change-request.md`). The caller passes the kind to
  `slugify(title, fallback)`; the file name keeps the form `<ID>-<slug>.md`, so the ID
  patterns of `core/ids.py` and the file name checks of `validate` and `check-layout`
  stay as they are.
- **Less code.** Deleted as dead: `fs.move_artifact`, `fs._infer_kind` (every caller
  passes the kind, which becomes required), `config.marker_project_dir`,
  `marker_integration_branch`, `marker_release_branch` and `config.REQUIRED_SETTINGS`;
  each was checked to have no caller outside tests on 2026-12-18. Kept once: the listing
  of an artifact folder's Markdown files (now in `commands/list.py`, `commands/report.py`,
  `commands/status.py`, `core/tracker.py` and `core/validate.py`), the task and bug
  transitions (`_transition_task` and `_transition_bug` become one function taking the
  kind), and the git call (`core/tracker.py`, `core/workitems.py`, `core/layout.py`,
  `commands/check_layout.py` become one `core/git.py` function returning the exit code
  and output).
- **Removed commands and flags.** They go from the parser with their code and tests;
  `validate` keeps `--specs` and `--plan`. A removed command or flag is then a usage
  error (exit 2).
- **Command reference (S-008).** `cli/scripts/gen_docs.sh` keeps its arguments, header
  and exit codes. Its last step runs `uv run python scripts/commands_md.py`, a script of
  this repository that imports `build_parser()` and writes, for the program and then each
  group and command in the order the parser defines them, a heading with the full command
  (`` ## `ai-team task new` ``) and the parser's `format_help()` in a `text` block. It sets
  `COLUMNS=100` before formatting, so the output does not depend on the terminal.
  `argparse` help is the same for one Python minor version; the CI container and
  `mise.toml` both use 3.14. `typer-cli` leaves the `dev` group.
- **Tests.** `tests/cli_runner.py` gives a `CliRunner` whose `invoke(main, args,
  input=None)` swaps `sys.stdin`, `sys.stdout` and `sys.stderr` for in-memory streams,
  calls `main(args)`, catches `SystemExit`, and returns a result with `exit_code`,
  `stdout`, `stderr`, `output` (both streams in the order written, as Click's) and
  `exception`, the attributes the tests use. The 23 test files change only the import
  and the `app` they pass. It is a plain function call, so the tests stay as fast as now.

**Order of the work.** Each step leaves `npm test && (cd cli && uv run pytest)` and the
drift check passing, and removes at most one dependency.

1. The removed commands and flags go, with their tests, while Typer still runs the CLI;
   `commands.md` is regenerated.
2. The dead code goes and the duplicates are made one (listing, transitions, git),
   except the fence splits and the models, which step 4 replaces.
3. `tests/cli_runner.py`, first driving the Typer app through a `main(argv)` that wraps
   it, and the 23 test files moved to it. Typer's `CliRunner` is no longer used.
4. `core/frontmatter.py` and the one `Artifact` type, with a test that compares the new
   reader with `ruamel.yaml` over every Markdown file with frontmatter under
   `docs/ai-team/` and the templates, plus fixture files for each shape of the subset,
   the wrapped titles and each refused shape; and that a status change by the new writer
   leaves every other line unchanged. The tracker is local and not in CI, so the same
   comparison is run once over this repository's tracker and its result recorded in the
   task's Work Log. Then every reader and writer moves to the new module, `ruamel.yaml`
   is removed, and the comparison test keeps its fixtures with their expected values
   written out.
5. `core/slug.py`, with a test table of titles and python-slugify's slugs for them,
   written out; then `python-slugify` is removed. `tomli-w`, which nothing imports, is
   removed in the same step or alone.
6. Plain output: `print_table`, `show` and `status`; then `rich` is removed.
7. The `argparse` table, `main` and the lazy loading, the new generator in
   `gen_docs.sh` and a regenerated `commands.md`; then Typer and `typer-cli` are removed.
   The `pyproject.toml` declares no runtime dependency.

**Documents that change with the work.** `architecture.md`: the CLI layering bullet
(`cli.py` wires the parser, not a Typer app) and the CLI documentation (S-008) section.
The `[project] dir` row of the table of what each command
needs loses `list adrs`. `tech_stack.md`: the Command reference generation section (the generator above, in
place of `typer-cli`) and the runtime dependencies. `coding_guidelines.md`, Stack: the
CLI declares no runtime dependency, and adding one needs an ADR superseding ADR-007. Each
is changed by the task that changes what it describes; `cli/docs/usage.md` changes by
direct pull request.

**Checks.** The criterion identifiers are those the CR's possible amendments name. The
product exposes nothing new for a check.

| Criterion | Method and scope |
|---|---|
| S-006 AC-019.1, each form of the subset is read | Unit: the reader over fixture frontmatter of each shape of the subset (plain, single- and double-quoted scalars, block and flow lists, comments, null, a wrapped title on continuation lines), with the expected values written out, an unquoted `0.10` and `true` among them read as written |
| S-006 AC-019.2, a write keeps the other lines | Unit: a status change on a fixture with comments, quoted values and lists; the file differs only in that key's line, which keeps its comment |
| S-006 AC-019.3, a file outside the subset | Unit: each refused shape (nested map, block scalar, anchor, flow map, repeated key) raises `FrontmatterError` naming the line. Unit: each line YAML would read differently is refused the same way (`test_what_yaml_reads_differently_is_refused`). Integration: `validate --json` on a fixture project with a task, a bug, a change-request, a spec and an ADR, each with a nested map: one `frontmatter-invalid` finding per file naming the file and the line, and every file byte for byte unchanged |
| S-006 AC-004.2 (task only), AC-008.1 (bug through its named transitions) | Integration, the existing tests changed; `test_bug_set_status_records_reason` goes |
| S-006 AC-014.1, AC-016.1, AC-016.3 and AC-017.3 (changed) | Integration, the existing tests changed to the commands that stay |
| File names (no AC: no approved spec owns the slug rule) | Unit: `slugify` over a table of titles with python-slugify's slugs written out, accented titles, `Straße` giving `strae`, and an empty or all-punctuation title giving the fallback; integration: `task new "!!!"` creates `T-001-task.md` |
| S-008 AC-007.1, AC-009.2, AC-009.3, AC-012.1 | Integration, the existing tests in `test_gen_docs.py`; the test that `typer-cli` is in the `dev` group goes |
| S-008 AC-007.2, AC-008.1 | Inspection of the regenerated `commands.md`, as today |
| The removed commands and flags | Integration: each one exits 2 with a usage error |
| Kept commands keep names, flags, `--json` and exit codes | The existing suite, passing after every step |
| No runtime dependency; a command loads only what it needs | Inspection of `cli/pyproject.toml`; integration: in a subprocess, `main(["tracker", "path"])` leaves no other `ai_team.commands` module in `sys.modules` |

**Seams and deferred decisions.** No seam: the Evolution phase needs none, and the
frontmatter module is the one place its format lives. Deferred: reading frontmatter
beyond the subset, until a requirement needs it.

**Rejected alternatives.**

- Command modules that register their own subparsers: building the parser would import
  every module, which is what the lazy loading removes.
- Generating `commands.md` from `argparse`'s private `_actions`: `format_help()` already
  gives every argument, choice and default.
- A YAML-1.2-faithful reader that types numbers and booleans as `ruamel.yaml` does, to
  keep its reformatting: more code for a case no artifact has.
- Rewriting the whole frontmatter on a change, as `ruamel.yaml` did: it re-quotes lines
  the change did not touch.
