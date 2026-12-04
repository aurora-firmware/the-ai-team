# Architecture

High-level design of the ai-team solution components named in
[S-000](../ai-team/specs/S-000-system-overview.md). This document describes the
repository as it is; the contract of each component is owned by its specs and ADRs
in [`docs/ai-team/`](../ai-team/).

## Components

| Component | Lives in | Role |
|---|---|---|
| Team definition | `ai-process/`, `cli/src/ai_team/init/sources/agents/`, `cli/src/ai_team/init/sources/skills/` | The process rules, and the agent roles and procedures that carry them out |
| Generators | `cli/src/ai_team/init/sources/project/`, `cli/src/ai_team/init/sources/root/`, `cli/src/ai_team/templates/` | Produce every file the CLI hands to a project: exported agents and skills, the project skeleton, starter guidance and artifact templates |
| CLI | `cli/src/ai_team/` (`cli.py`, `commands/`, `core/`) | The `ai-team` command: `init`, `check-layout`, artifact creation, listing, validation, lifecycle moves, the local tracker and reports |
| End-user documentation | `cli/docs/usage.md`, `cli/docs/commands.md` (generated), `guides/setup_guide.md`, `guides/customization_guide.md` | How to install, set up, customise and use ai-team |

## How they fit together

```
ai-process/ ──(rules)──> sources/agents, sources/skills ──┐
sources/project, sources/root, templates/ ────────────────┤ (read at runtime)
                                                          ▼
                               packaged in the wheel: ai-team CLI ── init ──> adopting project
                                              │                    (.claude/, ai-team/, AGENTS.md,
                                              │                     .ai-team.toml)
                                              └── gen_docs.sh ──> cli/docs/commands.md
```

- **Single source.** Agents, skills, the project skeleton and the root guidance
  starter are authored once under `cli/src/ai_team/init/sources/`.
  They ship inside the package as they are, and `init` reads them from there: no
  generated copy exists.
- **Work item bookkeeping decides on frontmatter.** The commands the loops call (`next`, `start --branch`, `log`, `stage`, `review-package`, `plan activate`) read decisions only from frontmatter fields the CLI writes itself, write each file whole and atomically, and skip a file they cannot parse, reporting it as `invalid`. A work item's body is prose the CLI appends to and never decides on, so a badly written item costs that item and never a loop run.
- **Read at runtime.** `init` and the `new` commands read the sources and the
  artifact templates (`cli/src/ai_team/templates/`) from the installed package.
- **Self-contained delivery.** What `init` delivers (the artifact templates and
  everything under `cli/src/ai_team/init/sources/`) never refers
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
  starter root `AGENTS.md` and the project folder's `AGENTS.md`.
- **One export target.** Claude is the only agent tool the CLI exports to (ADR-003).
- **CLI layering.** `cli.py` wires the Typer app; `commands/` holds one module per
  command group; `core/` holds the shared logic; the module map is in
  [`cli/docs/usage.md`](../../cli/docs/usage.md#module-map). Commands call `core`; `core` does not import
  `commands`.
- **Artifacts.** Specs and ADRs live in the project folder (`[project] dir`, here
  `docs/ai-team/`) under version control. Tasks, bugs and change-requests live in the
  local tracker (`[tracker] dir`, here `.ai-team/tracker/`), outside version control
  (S-006).
- **Command reference.** `cli/docs/commands.md` is generated from the CLI by
  `bash cli/scripts/gen_docs.sh`; CI fails when it is stale.

## Component design

How the parts behind each spec are built. The specs own what each part does; this
section records the design that used to sit in their Architecture sections.

### Layout diagnostics (S-003)

- `check-layout` (`core/layout.py`) only reads. `resolve_layout` works out the
  repository root, the project folder, the expected scaffold folders and the running
  CLI version from `.ai-team.toml` and the installed package, never from the network.
- Four levels run in order, from structural prerequisites to content, so a missing
  input is told apart from a malformed one: (1) expected folders and tracker
  placement, (2) artifact names and frontmatter, (3) the configured root guidance,
  (4) the scaffold and CLI version match. A later level reports a missing
  prerequisite instead of failing.
- Each level returns `LayoutFinding` entries (level, path, problem, suggested fix),
  and one run reports them all together.
- The development warning and the version mismatch warning go to stderr, so output
  meant for machine parsing stays clean.

### Local tracker (S-006)

- `core/tracker.py` resolves `[tracker] dir` (`resolve_tracker_dir`). A relative path
  resolves against the `.ai-team.toml` folder in the main working tree, so every
  worktree of a repository sees the same tracker.
- The store keeps one flat folder per kind (`tasks/`, `bugs/`, `change-requests/`),
  plus `review-packages/` for loop scratch files. A work item's state is its
  `status` field only; no folder or filename encodes it.
- Skills create, find and transition work items only through `ai-team` commands.
  They edit the body of a file whose path a command reported.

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
  installation, `init`, workflows, the folder structure and the maintainer notes.
- `cli/docs/commands.md` is generated by `cli/scripts/gen_docs.sh` and committed, so
  it is readable without a build and the generated file can be replaced without
  touching hand-written text. The CI `lint` job fails when it is stale. The
  generator is described in [`tech_stack.md`](tech_stack.md#command-reference-generation).
- `ai-process/architecture/component_map.md` maps each skill to the `ai-team`
  commands it invokes.

### Init sources (S-009)

- Each skill is one source `SKILL.md`, frontmatter followed by its body, in the form
  Claude reads. `init` copies `sources/project/`, `sources/agents/` and
  `sources/skills/` straight from the package and fills in the placeholders, because
  only `init` knows the project folder and the branches. Until 2026-12-02 a generator
  script copied the sources into a committed `scaffolds/` tree first; since CR-007 that
  copy was identical to the sources, so it was removed.
- Alternatives that were rejected:
  - Separate scaffold files per tool, copied as is: the shared skill text drifts
    between tool formats unless every change is made twice.
  - One skill body with generated per-tool headers: used while Claude and Codex were
    both exported. After CR-007 dropped Codex, the header merge removed no
    duplication.
  - A fully structured model of agents and skills that generates every tool
    artifact: too broad, because it needs a new schema, migration rules and a review
    of every agent definition.
  - Rendering placeholders in the generator (CR-003): the project folder and
    integration branch are known only when `init` runs.

### Plugin distribution and required settings (S-011)

Design for S-011 and its S-003, S-006 and S-000 amendments, decided before Gate 1
and approved with S-011. Once S-011 is built, its tasks
replace the Components table, the diagram and the bullets of How they fit together,
the S-003 bullets on resolution, level 4 and the version warning, the S-006 tracker
default, and the Init sources (S-009) section above with what this section describes.

**Where things live (ADR-005).**

| Part | Path | Component |
|---|---|---|
| The four agents | `plugin/agents/<role>.md` | Team definition text, delivered by the Plugin |
| The Team definition skills | `plugin/skills/<name>/SKILL.md` | Team definition text, delivered by the Plugin |
| The plugin's own skills | `plugin/skills/board/`, `plugin/skills/changes/`, `plugin/skills/setup/` | Plugin |
| Project skeleton | `plugin/skills/setup/assets/project/` (`AGENTS.md`, `.gitignore`, `specs/.gitkeep`, `decisions/.gitkeep`, `docs/.gitkeep`) | Plugin |
| Root guidance template | `plugin/skills/setup/assets/root/AGENTS.md` | Plugin |
| Manifest, launcher, session check, board | `plugin/.claude-plugin/plugin.json`, `plugin/bin/ai-team`, `plugin/hooks/` | Plugin |
| Artifact templates | `cli/src/ai_team/templates/` (unchanged) | CLI |

- The files move with `git mv`, so their history follows them. Claude Code finds
  `agents/` and `skills/` at the plugin root by convention: `plugin.json` gains no
  path fields, only a description that names the agents and skills. No task changes
  its `version`: the product owner sets it to `2.0.0` at the release, after the Gate 5
  sign-off (S-011 Assumptions, Compatibility; `AGENTS.md`, Releases).
- `cli/src/ai_team/init/` (the package and its `sources/`), `commands/init.py`,
  `core/tool_paths.py` and the placeholder constants and `render_placeholders` of
  `core/config.py` are deleted. `render.py` is the console helper module and stays.
  The wheel then holds `ai_team/templates/` and no Markdown outside it; `pyproject.toml`
  needs no change, because it includes `src/ai_team/**`.

**The setup skill.** `/ai-team:setup` is procedure text with assets and no script and
no CLI command (S-011 Alternatives). It works in this order, so nothing is written
before every answer is in:

1. Stop outside a git repository (`git rev-parse --show-toplevel` fails).
2. Run `ai-team check-layout` at the repository root and read the marker and key
   findings (S-003 REQ-013) to learn which of the four keys are missing, empty or
   invalid. The CLI is the one owner of what a valid value is; the skill states the
   constraints to the product owner but does not judge values itself.
3. Ask for those keys only; record the answers in `.ai-team.toml` with the Edit tool
   (Write when the file is missing), keeping every other table and key. A key left
   unanswered is not written. Then run `ai-team check-layout` again before writing
   anything else: a key it still reports as invalid is asked once more with the
   constraint the finding names, and a key with no valid answer counts as missing
   for steps 4 and 5, so nothing is written from an invalid value (for example a
   skeleton under `../x`).
4. Write the skeleton into `[project] dir` (skipped when that key stays missing).
   Each asset is rendered with
   `sed 's|{{project_dir}}|<dir>|g' <asset>`; a missing file is written from that
   output, an existing one is compared with `diff -u <project file> -` on that output,
   left alone when identical, and replaced only on a yes. Writing and comparing the
   same rendered bytes is what makes "identical" and "byte for byte" exact.
5. Add the tracker rule to the root `.gitignore` when `[tracker] dir` lies inside the
   repository and `git check-ignore -q <dir>` fails; never create the tracker folder.
6. Offer the root `AGENTS.md` template only when the file is missing.
7. Run `ai-team check-layout` again and report each key recorded, each file written,
   replaced or kept, any key still missing, and the remaining findings.

Only `assets/project/AGENTS.md` holds a placeholder (`{{project_dir}}`). The skill
reads its assets from its own base directory, which Claude Code gives it.

**Settings with no defaults (CLI).**

- `core/config.py` owns the four required keys as one table: for each, its
  `[<table>] <key>` name, what it is for (the sentence the error prints) and its
  validator. `[project] dir` uses `is_valid_project_dir` and the git keys
  `is_valid_branch_name`, both unchanged; `[tracker] dir` is valid when it is a
  non-empty string. `DEFAULT_INTEGRATION_BRANCH`, `DEFAULT_RELEASE_BRANCH`,
  `DEFAULT_PROJECT_DIR` and `DEFAULT_TRACKER_DIR` are deleted. Optional settings
  (`[test] baseline`) keep their readers.
- Errors are one hierarchy in `core/config.py`, with no Typer dependency:
  `ProjectSettingError` with `MarkerNotFound` (no `.ai-team.toml`, REQ-014),
  `SettingMissing` (a key missing, empty or invalid, with which of the two,
  REQ-013) and `ProjectFolderMissing` (REQ-015). Each builds the stderr message the
  S-011 contract asks for, for example
  ``Error: [git] release_branch is missing in .ai-team.toml. It names the branch the
  integration branch merges into after the Gate 5 sign-off, which this command needs.
  Ask the product owner for it and record it in .ai-team.toml, or run /ai-team:setup.``
  `DevelopmentWarningGroup.invoke` in `cli.py` catches `ProjectSettingError` where it
  catches `ProjectRootNotFound` today, prints the message to stderr and exits 1.
- The locator (`core/locator.py`) finds only the marker: the explicit root,
  `AI_TEAM_ROOT`, or the nearest `.ai-team.toml` walking up from the working
  directory. The first marker found is the project, so a missing project folder never
  sends the search to a parent marker (REQ-015). The folder-name search is deleted.
- `ProjectRoot` keeps its field names but resolves each group on first use and
  caches it: `project_dir`, `specs`, `decisions` and `docs` need a valid
  `[project] dir` whose folder exists; `tracker`, `tasks`, `bugs` and
  `change_requests` need `[tracker] dir`; `integration_branch` and `release_branch`
  become properties that need their key. `resolve_tracker_dir` takes the value and
  raises `SettingMissing` instead of using a default.
- Each command declares the keys it needs at its start, before it reads, prints or
  writes anything: `project_root(*needs)` in `commands/_shared.py` touches every
  declared group, so a missing key fails the command before any output (REQ-021).
  The lazy properties are the safety net for a group a command forgot to declare.
  What each command declares:

  | Command | Needs |
  |---|---|
  | `spec new`, `spec` transitions, `adr new`, `list specs`, `list adrs`, `show` of an `S-`/`ADR-` ID | `[project] dir` |
  | `task`, `bug`, `change-request` commands without `--branch`, `list` of work items, `show` of a `T-`/`B-`/`CR-` ID, `next`, `log`, `stage`, `plan activate`, `tracker path` | `[tracker] dir` |
  | `task start --branch`, `bug start --branch` | `[tracker] dir`, `[git] integration_branch` |
  | `review-package` | `[tracker] dir`, `[git] integration_branch` |
  | `validate` | `[project] dir`, `[tracker] dir` |
  | `status`, `report` | `[project] dir`, `[tracker] dir`, `[git] release_branch` |
  | `check-layout` | none: it reports a missing marker or key as a finding (S-003 REQ-013) |

  A `show` or `log` whose ID kind is not known before the lookup declares both
  folder keys. `--help` and `--version` resolve nothing.
- The root callback no longer resolves the project: the version mismatch warning and
  `VERSION_MISMATCH_WARNING` are deleted, so only commands that need the project
  locate it.
- `check-layout` (`core/layout.py`) reads the marker with the non-raising validators
  of `core/config.py` and turns each missing marker or missing, empty or invalid key
  into a level 1 finding with `/ai-team:setup` as the fix; a check whose input is
  missing is reported as not completed (S-003 REQ-004, REQ-010). Its repository root is the nearest
  marker, else the git top level, else the working directory. Level 1 expects the
  project folder and the constant `SKELETON_FOLDERS = ("specs", "decisions", "docs")`
  instead of reading the packaged scaffold; level 4, `LayoutContract`'s version
  fields and the `.claude/` expectations are deleted.
- Level 3 (S-003 REQ-008, unchanged) keeps telling a filled section from the
  starter's placeholder text, but no longer reads the starter from the package
  (`_starter_guidance_sections` and its `resources.files("ai_team.init")` read go;
  S-011 AC-001.2). `core/layout.py` holds the constant
  `STARTER_GUIDANCE_PLACEHOLDERS`: for each heading of `_GUIDANCE_HEADINGS`, the
  frozenset of placeholder content lines, as `_content_lines` reads them (stripped,
  non-empty, code fences skipped). A section is a placeholder when its content lines
  are empty or a subset of that heading's set. It is a set of lines the check
  compares against, not a template: nothing renders or writes it. When the root
  template's wording changes, the old lines stay in the set beside the new ones, so a
  root `AGENTS.md` written from an earlier template is still recognised. The read of
  the starter can no longer fail, so the blocked finding covers only the project's
  own file.
  Rejected: a fixed marker in the template that level 3 detects without a copy,
  because root `AGENTS.md` files written by 1.x `init` carry no marker, so their
  untouched sections would pass; and dropping the detection, which changes approved
  S-003 REQ-008.

**Session-start check.** `plugin/hooks/session-start.sh` stops reading
`framework_version`. It lists the names the plugin ships at run time (the stems of
`$plugin_root/agents/*.md` and the folder names of `$plugin_root/skills/*/`) and checks
`$root/.claude/agents/<name>.md` and `$root/.claude/skills/<name>/`, so the notice
needs no list of its own. It prints one note naming the folder or folders found; the
PATH and uv notes are unchanged.

**Tests.**

- The tests over plugin files stay in `cli/tests/`, so the `test` job's
  `uv run pytest` runs them and S-010 keeps its two checks. `cli/tests/source_paths.py`
  becomes `plugin_paths.py`, the one place that knows the plugin root
  (`Path(__file__).parents[2] / "plugin"`). `test_skill_frontmatter_closure.py`,
  `test_using_ai_team_skill.py` and `test_status_report_invocation.py` read through
  it; `test_init_scaffolds.py` becomes the plugin structure test (AC-001.1, AC-002.1,
  AC-008.1), which also asserts that `SKELETON_FOLDERS` equals the folders of
  `assets/project/`, so level 1 and the setup skill cannot disagree, and that each
  required section of `assets/root/AGENTS.md`, read with `_markdown_sections` and
  `_content_lines`, is a subset of its `STARTER_GUIDANCE_PLACEHOLDERS` set, so a
  template edit fails the test until the constant gains the new lines.
- The tests of `init`, the export, placeholder rendering, the version warning and
  level 4 are deleted with the requirements they verify (`test_init*.py`,
  `test_cr003_*.py`, `test_version_mismatch_warning.py`, `test_tool_paths.py`, and
  the matching cases in `test_configurable_project_settings.py` and `test_layout.py`).
- Testability seam: a fixture builder in `cli/tests/` (`make_project(root, *,
  project_dir, tracker_dir, integration_branch, release_branch, omit=())`) writes
  `.ai-team.toml` and the skeleton folders. It replaces `init` and the bare `ai-team/`
  folders the tests use for setup today, and `omit` gives the missing-key cases. Its
  keyword arguments may default to the values the tests assert today (`ai-team`,
  `.ai-team/tracker`, `dev-agent`, `main`): they are test values the builder always
  writes into the marker, so no product default is exercised. It lands before the
  locator change, because that change breaks every test that relies on the
  folder-name search.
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
or disables the installed one for the session.

**Seams and deferred decisions.**

- Bare skill names resolving to the plugin's namespaced skills depend on Claude Code
  (S-011 Assumptions). No code seam: the names are text, and the REQ-003
  demonstration is the check; if resolution changes, the text switches to
  `ai-team:<name>`.
- Deferred: a CLI command that sets a key (S-011 REQ-019). The key table in
  `core/config.py` is where it would take its names and validators.
- Deferred: `claude plugin validate` in CI. The CI container has no Claude Code, and
  no criterion needs it; the maintainer runs it before a release.
