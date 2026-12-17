---
id: S-011
title: Framework distribution through the Claude Code plugin
version: '0.6'
status: approved  # draft | review | approved | superseded | withdrawn
created: '2026-12-04'
author: planner
---

# Framework distribution through the Claude Code plugin

## Purpose

This spec covers the S-000 **Plugin** component (added by the S-000 0.6
amendment, replacing **Generators**) and the project-settings behaviour of the **CLI**
component, and supersedes S-009. Today `ai-team init` copies the agents and skills into
every project's `.claude/`, while the Claude Code plugin already runs the CLI of its own
version: a project holds a second copy of the definitions that drifts from the plugin,
which needs `[init] framework_version`, a version mismatch warning, a layout-check level
and upgrade flags only to notice the drift, and the CLI fills a missing setting with a
default (`ai-team`, `dev-agent`, `main`, `.ai-team/tracker`) that agents then act on as
if the product owner had chosen it. Since the agents and skills name the project
settings by variables that `using-ai-team` defines (commit 12fc88fd), nothing needs to
be written into them per project, so the plugin can be their only copy. When this work
is done, installing or updating the plugin is how a project gets its agents and skills,
`/ai-team:setup` records the four project settings and writes the project skeleton,
`ai-team init` no longer exists, and a CLI command that needs a setting the project has
not recorded fails and names it. It ships as the breaking release 2.0.0.

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| Product owner setting up a new project | Get the agents, skills, settings and project skeleton in place | P1 | After `/plugin install` and `/ai-team:setup`, the agents and skills are loaded from the plugin, `.ai-team.toml` holds the four settings the product owner gave, and the skeleton is written | REQ-003, REQ-006–REQ-011 |
| Product owner updating a project | Take a newer framework version without losing project content | P1 | `/plugin update` brings the agents and skills; re-running `/ai-team:setup` offers each changed ai-team doc and changes nothing without a yes | REQ-001, REQ-012 |
| Product owner of a project set up with 1.x | Learn that the agents and skills now come from the plugin, and migrate | P2 | The session-start notice names the exported copies that can be deleted; re-running `/ai-team:setup` keeps the recorded settings and asks for the missing ones | REQ-006, REQ-012, REQ-017 |
| Agent running a CLI command | Never act on a setting the product owner did not give | P1 | A command that needs a missing or invalid key fails naming it; with no `.ai-team.toml` it points to `/ai-team:setup`; commands that do not need the key still run, and `check-layout` reports the missing marker or key as a finding | REQ-013–REQ-016, REQ-021 |
| Maintainer changing an agent or skill | Change it in one place and ship it | P1 | The definition exists once, in the plugin, and the next plugin release ships it | REQ-001, REQ-002, REQ-004, REQ-005 |

## Exclusions

What this specification explicitly does NOT cover:

- **Other agent tools.** This spec covers Claude Code. The pi agent reads the same files
  of `plugin/` through the extension S-012 specifies. There is no export for Codex or any
  other tool, and the setup skill does not read, migrate or remove Codex folders a
  project already has.
- **The plugin without the CLI, and other CLI install routes.** The plugin keeps running
  the CLI release of its own version from the release wheel. No CLI install route is
  specified or removed here; a CLI installed some other way brings no agents or skills.
- **Changing what any agent or skill does**, other than adding the setup skill. Their
  wording, including how they name the project settings, is the Team definition's own
  contract and changes by direct pull request (S-000, Team definition); this spec only
  requires that the plugin delivers it without rendering (REQ-004). The workflow, the
  gates and the roles are unchanged.
- **Optional settings.** Settings other than the four required keys, such as
  `[test] baseline`, keep their current behaviour, including having no value.
- **Removing exported copies.** Neither the session-start notice nor the setup skill
  deletes agents or skills a 1.x `ai-team init` exported into `.claude/`; the product
  owner deletes them.
- **A deprecation period.** 1.x projects get no release in which both `ai-team init` and
  the plugin's agents and skills work; they migrate once, to the major release 2.0.0
  (Assumptions, Compatibility).
- **Removing the 2.0 notice.** Taking the session-start notice out after some releases is
  a release chore, not a requirement of this spec.
- **Exporting `ai-process/`.** The plugin ships no `ai-process/`, as `init` exported none.

## Alternatives Considered

- **An opt-out of the export (`ai-team init --no-export`, CR-011 and CR-012).** `init`
  keeps exporting by default and a project could take the agents and skills from the
  plugin instead. Rejected by the product owner: the definitions would have two sources.
- **Symlinks from `plugin/` to the CLI sources, or a committed copy in `plugin/` kept
  equal to them by a test.** Rejected by the product owner: the definitions must exist
  once.
- **A smaller CLI setup command instead of the setup skill**, writing `.ai-team.toml` and
  the skeleton from flags. Rejected: the product owner chose the setup skill, which asks
  for each missing value in the session.
- **A 1.x deprecation period before removing `init`.** Rejected by the product owner:
  the definitions would exist in two places during it.

## Interfaces

**Exposed — the plugin's agents and skills (REQ-001–REQ-005).** **Contract:**
`plugin/agents/` holds one file per role (`architect.md`, `developer.md`, `planner.md`,
`reviewer.md`); `plugin/skills/<name>/` holds every skill, each with a `SKILL.md` and
optional `assets/`, `references/` and `scripts/` folders, including the plugin's own
`board`, `changes` and `setup` skills. Claude Code offers them as `ai-team:<name>`
(`ai-team:dev-loop`, `ai-team:developer`). The CLI package ships no agent, skill,
project skeleton or root guidance template; it keeps the artifact templates its `new`
commands use.

**Exposed — `/ai-team:setup` (REQ-006–REQ-012).** Run by the product owner in a
session of a supported agent tool opened in the project. It asks for each missing value of the four keys
below, records the answers in `.ai-team.toml`, writes what is missing of the project
skeleton and the tracker ignore rule, offers the root `AGENTS.md` when it is missing,
asks before replacing any existing file it ships, and ends by listing each key it
recorded and each file it wrote, replaced or kept.

**Exposed — `.ai-team.toml` (REQ-006, REQ-013–REQ-016).** **Contract:** a TOML file at
the project root. Four keys are required; none has a default.

| Key | What it is | Value |
|---|---|---|
| `[project] dir` | The folder holding the project's specs, ADRs and ai-team docs (`AI_TEAM_PROJECT_DIR`) | A relative path inside the repository, any depth, no `..` |
| `[tracker] dir` | The local tracker folder for tasks, bugs and change-requests (S-006) | A relative path (resolved as S-006 REQ-001 says), an absolute path or a `~` path |
| `[git] integration_branch` | The branch reviewed task and bug branches merge into (`AI_TEAM_INTEGRATION_BRANCH`) | A branch name |
| `[git] release_branch` | The branch the integration branch merges into after the Gate 5 sign-off (`AI_TEAM_RELEASE_BRANCH`) | A branch name |

An empty string counts as missing. Every other table and key is kept as the project
wrote it; a leftover `[init]` table, `framework_version` included, is read by nothing.

**Exposed — missing-key failure (REQ-013, REQ-021).** **Contract:** a command that needs
a key that is missing, empty or invalid exits 1, writes nothing to stdout (with or
without `--json`) and changes no file, and its stderr message names the key in the form
`[<table>] <key>`, says what the key is for, says whether it is missing or invalid, and
says it is recorded in `.ai-team.toml` by asking the product owner or running
`/ai-team:setup`. A `.ai-team.toml` that cannot be read or parsed fails the same way,
but its message says the file is invalid and why, and names no key as missing. A
command needs a key when it reads or writes what the key names:

| Key | Needed by commands that |
|---|---|
| `[project] dir` | read or write specs or ADRs (for example `list specs`, `spec new`, `show` of a spec, `validate`, `status`, `report`) |
| `[tracker] dir` | read or write tasks, bugs, change-requests or loop files (for example `list tasks`, `task new`, `show` of a task, `next`, `log`, `tracker path`, `status`) |
| `[git] integration_branch` | create a work branch from it or compare with it (`task start`, `bug start`, `review-package`) |
| `[git] release_branch` | report the product phase (`status`, `report`) |

`check-layout` needs no key: it reports a missing, empty or invalid key as a level 1
finding on stdout, reports the checks that need the value as not completed, and runs
the others (S-003 REQ-004, REQ-013).

**Exposed — no-marker failure (REQ-014).** **Contract:** with no `.ai-team.toml` in the
starting directory or above it (or in the folder `AI_TEAM_ROOT` names), every command
except `check-layout`, `--help` and `--version` exits 1 with a stderr message that says
no `.ai-team.toml` was found and that `/ai-team:setup` sets the project up.
`check-layout` reports the missing marker as a level 1 finding instead (S-003
REQ-013).

**Exposed — session-start notice (REQ-017).** In a project with `.ai-team.toml` whose
`.claude/agents/` or `.claude/skills/` holds an agent or skill with the name of one the
plugin ships, the plugin's session-start check tells Claude that the ai-team agents and
skills now come from the plugin, names the folder or folders holding the exported
copies, and says they can be deleted. The check's other notes (another `ai-team` on the
PATH, uv missing) are unchanged.

**Removed (REQ-005, REQ-014, REQ-016, REQ-017, and the S-003 0.7 amendment).**
`ai-team init` and all its options;
`[init] framework_version`; the version mismatch warning (S-003 REQ-002);
`check-layout` level 4 (S-003 REQ-009); the session-start version note; the CLI's
search for a folder named `ai-team` when no `.ai-team.toml` is found.

**Consumed.**
- Claude Code's plugin loading: agents and skills under the plugin's namespace. Agents
  preload their skills as `ai-team:<name>` and `using-ai-team` points to
  `ai-team:<name>`, because a bare skill name can resolve to another skill of that name,
  such as a built-in; `Skill(<name>)` grants in skill frontmatter keep bare names
  (Assumptions).
- The Project Variables section of the `using-ai-team` skill, which defines the three
  variables and what an agent does when an `ai-team` command names a missing or invalid
  key of `.ai-team.toml` (Assumptions).
- S-006 for where the tracker lies and its creation on the first write; S-003 for the
  layout check, amended by the S-003 0.7 amendment.

## Workflow

### New project

1. The product owner installs the plugin from the marketplace (`/plugin install`).
   Claude Code loads the agents and skills as `ai-team:<name>` (REQ-001, REQ-003).
2. ★ The product owner runs `/ai-team:setup` and answers for the project folder, the
   integration branch, the release branch and the tracker folder (REQ-006).
3. The setup skill writes `.ai-team.toml`, the project skeleton with the project folder
   filled in, and the root `.gitignore` tracker rule when the tracker lies inside the
   repository (REQ-007–REQ-009).
4. ★ When root `AGENTS.md` is missing, the product owner says whether to create it from
   the template (REQ-010).
5. The setup skill lists what it recorded and wrote. The first command that writes a
   work item creates the tracker folder (S-006 REQ-001).

### Updating a project

1. The product owner updates the plugin (`/plugin update`); the agents and skills of the
   new version load in the next session (REQ-001).
2. ★ The product owner runs `/ai-team:setup` again. It keeps every key already set, asks
   only for missing ones, and for each shipped file whose project copy differs, shows the
   difference and asks before replacing it (REQ-012).

### Project set up with 1.x

1. At session start, the plugin's check finds exported copies under `.claude/` and
   tells Claude, which tells the product owner (REQ-017).
2. The product owner follows the migration notes of the 2.0.0 release notes (Assumptions,
   Compatibility): run `/ai-team:setup`, which keeps the settings already recorded and
   asks for any missing key (1.x projects often lack `[tracker] dir` or
   `[git] release_branch`), and delete the exported copies (REQ-006, REQ-012). A
   leftover `[init]` table may stay (REQ-016).

### A command meets a missing key

1. An agent runs a CLI command that needs a key `.ai-team.toml` lacks; the command fails
   naming the key and changes nothing (REQ-013, REQ-021).
2. ★ In the main session, the agent asks the product owner for the value, records it
   under its key in `.ai-team.toml` and runs the failed command again, which passes. A
   subagent instead stops before the step that needs the value and returns
   `Result: BLOCKED` with `Next Owner: Product Owner`, naming the key; its caller asks the
   product owner, records the value and dispatches the work again (the `using-ai-team`
   Project Variables).

Failure and boundary paths: a command that does not need the missing key runs as before
(REQ-013). With no `.ai-team.toml`, every command but `check-layout`, `--help` and
`--version` fails and points to `/ai-team:setup`, even when a folder named `ai-team`
exists (REQ-014); `check-layout` reports a missing marker or key as a level 1 finding
and runs its other checks (S-003 REQ-004, REQ-013). A
configured project folder that does not exist fails the commands that need it
(REQ-015). When the product owner gives no value for a key, the setup skill records the
others and writes nothing that needs the missing one (REQ-006). Outside a git
repository the setup skill stops before writing anything (REQ-006).

## Behavioral Requirements

### REQ-001 — The plugin is the only source of the agents and skills

The plugin SHALL hold the four agents under `plugin/agents/` and every skill under
`plugin/skills/<name>/`, and no other copy of an agent or skill definition SHALL exist in
the repository or the CLI package, whether committed, generated or linked.

#### AC-001.1 — Every role and skill is in the plugin

- **Given:** the repository
- **When:** `plugin/agents/` and `plugin/skills/` are listed
- **Then:** there is one real file (not a symlink) per role, `architect.md`,
  `developer.md`, `planner.md` and `reviewer.md`, and every skill an agent preloads or a
  skill grants with `Skill(<name>)` has a folder under `plugin/skills/`

**Verification:** Test (unit): a test over the repository lists `plugin/agents/` and
`plugin/skills/`, and fails on a missing role file, a symlink, or a preloaded or
granted skill with no folder.

#### AC-001.2 — No second copy

- **Given:** the repository and the CLI package built from it
- **When:** they are read for agent and skill definitions outside `plugin/`
- **Then:** the CLI package holds no agent, skill, project skeleton or root guidance
  template, and no folder outside `plugin/` holds a copy of or a link to a plugin agent
  or skill

**Verification:** Inspection of `cli/src/ai_team/`, the file list of the built wheel and
the repository tree outside `plugin/`.

### REQ-002 — Skill folder contents

Every plugin skill folder SHALL hold a `SKILL.md` that starts with its frontmatter, and
MAY hold `assets/`, `references/` and `scripts/` folders; it SHALL hold no other file or
folder.

#### AC-002.1 — Skill folders hold only what Claude Code reads

- **Given:** the plugin's skill folders
- **When:** each is listed and its `SKILL.md` frontmatter is parsed
- **Then:** each holds a `SKILL.md` whose frontmatter parses and names the skill, and
  nothing besides `assets/`, `references/` and `scripts/`

**Verification:** Test (unit): a test over `plugin/skills/` fails on a missing or
unparsable `SKILL.md` frontmatter or an extra entry.

### REQ-003 — Agents and skills load under the plugin's namespace

WHEN the plugin is installed in Claude Code, Claude Code SHALL offer the agents and
skills as `ai-team:<name>`, and an agent's preloaded skills and the skill names that
skills and the main session invoke SHALL resolve to the plugin's skills.

#### AC-003.1 — Loaded and resolved in a project

- **Given:** the sample project with no `.claude/agents/` or `.claude/skills/`, and the
  plugin installed at the version under test
- **When:** a session lists its agents and skills, and `/ai-team:work-loop` runs one task
- **Then:** `ai-team:dev-loop`, `ai-team:developer` and the other agents and skills are
  listed, and the run's Developer and Reviewer start with their preloaded `ai-team:`
  skills and follow them, and the loop invokes the `ai-team:` skills it names

**Verification:** Demonstration in the sample project with Claude Code: list the
agents and skills, run one task through `/ai-team:work-loop`, and observe the
transcript.

### REQ-004 — Plugin text needs no rendering

Because the plugin delivers its agent and skill text as written, with no rendering
step, the text under `plugin/agents/` and `plugin/skills/` SHALL hold no `{{...}}`
placeholder, except in the setup skill's skeleton assets, which the setup skill fills
when it writes them (REQ-008).

#### AC-004.1 — No placeholder outside the skeleton assets

- **Given:** `plugin/agents/` and `plugin/skills/`
- **When:** they are searched for `{{`
- **Then:** it occurs only in the setup skill's skeleton assets

**Verification:** Inspection of `plugin/agents/` and `plugin/skills/` (a search for
`{{`).

### REQ-005 — No `init` command

The CLI SHALL have no `init` command and none of its options; `ai-team init` SHALL fail
as an unknown command and write nothing.

#### AC-005.1 — `init` is gone

- **Given:** the CLI built from this version
- **When:** its command reference and its top-level help are read
- **Then:** neither lists `init`, and `cli/docs/commands.md` has no `ai-team init`
  section

**Verification:** Inspection of `ai-team --help` and the regenerated
`cli/docs/commands.md`.

### REQ-006 — The setup skill records the four settings

The plugin SHALL provide the `setup` skill (`/ai-team:setup`). WHEN it runs in a git
repository, it SHALL ask the product owner for each of `[project] dir`, `[tracker] dir`,
`[git] integration_branch` and `[git] release_branch` that `.ai-team.toml` lacks, holds
empty, or holds invalid, SHALL record only values the product owner gives (a value it
suggests becomes the value only when the product owner picks it), SHALL keep every key
already set and every other table and key, and SHALL write `.ai-team.toml` at the
project root. WHEN the product owner gives no value for a key, it SHALL record the
others, write nothing that needs the missing one, and name the key that stays missing.
Outside a git repository it SHALL stop before writing anything and say why.

#### AC-006.1 — The skill's procedure

- **Given:** the setup skill
- **When:** it is read
- **Then:** it asks for each missing, empty or invalid key and only those, gives the
  value constraints of Interfaces, records only the product owner's answers, keeps every
  other setting, handles an unanswered key and a non-git folder as above, and ends by
  listing what it recorded and wrote

**Verification:** Inspection of `plugin/skills/setup/SKILL.md`, against Interfaces and
REQ-006–REQ-012.

#### AC-006.2 — A fresh project with non-default branches

- **Given:** a fresh git repository with no `.ai-team.toml` and the plugin installed
- **When:** the product owner runs `/ai-team:setup` and answers `docs/ai-team`,
  `.ai-team/tracker`, `develop` and `stable`
- **Then:** `.ai-team.toml` records exactly those four values, the skeleton is written
  under `docs/ai-team/`, and `ai-team check-layout` reports no level 1 finding

**Verification:** Demonstration in the sample project.

### REQ-007 — The setup skill writes only what is missing

The setup skill SHALL write each file and folder it ships that the project lacks — the
project skeleton (REQ-008), the root `.gitignore` tracker rule (REQ-009) and, on
request, the root `AGENTS.md` (REQ-010) — and for each such file the project already
has with different content, SHALL show the difference and replace it only when the
product owner says yes. A file it does not replace SHALL stay byte for byte as it was.

#### AC-007.1 — Existing files are asked about

- **Given:** the setup skill
- **When:** it is read
- **Then:** it writes missing files without a question, shows the difference for each
  existing file it ships whose content differs, replaces one only on a yes, and leaves
  an identical file alone without a question

**Verification:** Inspection of `plugin/skills/setup/SKILL.md`.

### REQ-008 — Project skeleton

The setup skill's assets SHALL hold the project skeleton: the project `AGENTS.md`, which
explains the purpose of each artifact folder; `specs/`, `decisions/` and `docs/`; and a
`.gitignore` that ignores the `.ai-team.lock` sentinel. They SHALL hold no task, bug or
change-request folder and no coding guidelines file. The setup skill SHALL write the
skeleton into the folder `[project] dir` names, with the project folder filled in
wherever the skeleton names it, so no placeholder remains in the project.

#### AC-008.1 — Skeleton contents

- **Given:** the setup skill's assets
- **When:** the skeleton they hold is listed
- **Then:** it holds exactly the project `AGENTS.md`, `.gitignore`, `specs/`,
  `decisions/` and `docs/` (each folder kept by an empty placeholder file)

**Verification:** Test (unit): a test over `plugin/skills/setup/assets/` compares the
listed skeleton with the expected set and checks that the skeleton `.gitignore` ignores
`.ai-team.lock`.

#### AC-008.2 — Guidance explains the folders and names the project folder

- **Given:** the skeleton's project `AGENTS.md` and the setup skill
- **When:** they are read
- **Then:** the `AGENTS.md` explains each artifact folder, and the skill fills in the
  project folder when it writes the skeleton

**Verification:** Inspection of the skeleton `AGENTS.md` under
`plugin/skills/setup/assets/` and of `plugin/skills/setup/SKILL.md`.

### REQ-009 — Tracker ignore rule

WHEN `[tracker] dir` lies inside the repository, the setup skill SHALL add one ignore
rule for it to the root `.gitignore`, creating the file when it is missing and keeping
every existing rule, and SHALL add nothing when a rule already ignores the folder. The
setup skill SHALL NOT create the tracker folder; the CLI creates it on the first write
(S-006 REQ-001).

#### AC-009.1 — The rule, once

- **Given:** the setup skill
- **When:** it is read
- **Then:** it adds the tracker ignore rule only for a tracker inside the repository,
  only when `git check-ignore` does not already match the folder, keeps existing rules,
  and creates no tracker folder

**Verification:** Inspection of `plugin/skills/setup/SKILL.md`.

### REQ-010 — Root guidance on request

WHEN root `AGENTS.md` is missing, the setup skill SHALL offer to create it from the root
guidance template in its assets, and SHALL create it only when the product owner says
yes; when the product owner declines, it SHALL say that the autonomous loops need the
project's commands documented there. The template SHALL invite the project's commands,
including the test command. An existing root `AGENTS.md` falls under REQ-007.

#### AC-010.1 — The offer

- **Given:** the setup skill
- **When:** it is read
- **Then:** it offers the template only when root `AGENTS.md` is missing, creates it only
  on a yes, and gives the follow-up message on a no

**Verification:** Inspection of `plugin/skills/setup/SKILL.md`.

#### AC-010.2 — The template invites the project's commands

- **Given:** the root guidance template in the setup skill's assets
- **When:** it is read
- **Then:** it asks the project to document its build, test, run, lint and format
  commands and conventions, under the sections `check-layout` level 3 requires

**Verification:** Inspection of the root guidance template under
`plugin/skills/setup/assets/`.

### REQ-011 — Coding guidelines left to the project

The setup skill SHALL NOT write a coding guidelines file, and SHALL NOT replace, report
or ask about one the project keeps, at any location. The location rule is owned by
`ai-process/guidelines/coding_standards.md`.

#### AC-011.1 — Guidelines untouched

- **Given:** the setup skill and its assets
- **When:** they are read
- **Then:** the assets hold no coding guidelines file, and the skill names no coding
  guidelines file among the files it writes or compares

**Verification:** Inspection of `plugin/skills/setup/`.

### REQ-012 — Re-running the setup skill

Running the setup skill in a project it has already set up SHALL be how the project's
ai-team docs are updated after a plugin update: it SHALL keep every key already set, ask
only for missing or invalid keys, and change no file without the product owner's yes.

#### AC-012.1 — Nothing changes without a yes

- **Given:** the sample project set up with the current plugin, then a skeleton file
  edited by hand
- **When:** `/ai-team:setup` runs again and the product owner answers no
- **Then:** no question about a key is asked, the setup skill shows the difference for
  the edited file, and `git status --porcelain` is empty afterwards

**Verification:** Demonstration in the sample project.

### REQ-013 — A command fails on a missing key it needs

WHEN a CLI command needs a key of Interfaces that `.ai-team.toml` lacks, holds empty, or
holds invalid, it SHALL fail with the missing-key failure of Interfaces before changing
anything. A command that does not need that key SHALL run as it does with the key set.
`check-layout` needs no key: it SHALL report a missing or invalid key as S-003 REQ-004
and REQ-013 say, not with the missing-key failure.

#### AC-013.1 — Release branch removed and restored

- **Given:** a project whose `.ai-team.toml` holds all four keys, then the same project
  without `[git] release_branch`
- **When:** `ai-team status` and `ai-team list specs` run, and then `status` again after
  the key is restored
- **Then:** without the key, `status` exits 1 naming `[git] release_branch` and
  `list specs` exits 0 with its usual output; with the key restored, `status` exits 0

**Verification:** Test (integration): the CLI run against a fixture git repository.

#### AC-013.2 — Tracker folder key missing

- **Given:** a project with `[project] dir` and no `[tracker] dir`
- **When:** `ai-team list tasks` and `ai-team list specs` run
- **Then:** `list tasks` exits 1 naming `[tracker] dir`; `list specs` exits 0

**Verification:** Test (integration): the CLI run against a fixture git repository.

#### AC-013.3 — Integration branch missing

- **Given:** a project without `[git] integration_branch` and a pending task
- **When:** `ai-team task start <id>` runs
- **Then:** it exits 1 naming `[git] integration_branch`, no branch is created, and the
  task stays `pending`

**Verification:** Test (integration): the CLI run against a fixture git repository.

#### AC-013.4 — Project folder key missing or invalid

- **Given:** a project without `[project] dir`, and one whose `[project] dir` is `../x`
- **When:** `ai-team list specs` runs in each
- **Then:** each exits 1 naming `[project] dir`, the first as missing and the second as
  invalid

**Verification:** Test (integration): the CLI run against fixture git repositories.

### REQ-014 — No `.ai-team.toml`

WHEN no `.ai-team.toml` is found, every CLI command except `check-layout`, `--help` and
`--version` SHALL fail with the no-marker failure of Interfaces, and the CLI SHALL NOT
take a folder named `ai-team`, or any other folder, as the project in its place.
`check-layout` SHALL report the missing marker as S-003 REQ-013 says.

#### AC-014.1 — A folder named `ai-team` is not a project

- **Given:** a git repository with an `ai-team/specs/` folder and no `.ai-team.toml`
- **When:** `ai-team list specs` runs, and `ai-team --version` runs
- **Then:** `list specs` exits 1 with stderr pointing to `/ai-team:setup`; `--version`
  exits 0

**Verification:** Test (integration): the CLI run against a fixture git repository.

### REQ-015 — Configured project folder missing

WHEN `[project] dir` is valid but the folder it names does not exist, a command that
needs it SHALL exit 1 with a stderr message naming the folder and pointing to
`/ai-team:setup`, and SHALL NOT look for another `.ai-team.toml` above the project.

#### AC-015.1 — Missing folder named

- **Given:** a project whose `.ai-team.toml` names `docs/ai-team`, which does not exist,
  inside a parent folder that holds another `.ai-team.toml`
- **When:** `ai-team list specs` runs in the project
- **Then:** it exits 1 naming `docs/ai-team` and pointing to `/ai-team:setup`, and lists
  nothing from the parent

**Verification:** Test (integration): the CLI run against fixture folders.

### REQ-016 — A leftover `[init]` table is ignored

No CLI command SHALL read the `[init]` table of `.ai-team.toml`; a leftover
`framework_version` SHALL change no command's output, warning or exit code.

#### AC-016.1 — Leftover version

- **Given:** a project with the four keys and `[init] framework_version = "0.1.0"`
- **When:** `ai-team list specs` runs
- **Then:** it exits 0 and its stderr holds only the development warning (S-003
  REQ-001)

**Verification:** Test (integration): the CLI run against a fixture git repository.

### REQ-017 — Session-start notice for exported copies

WHEN a Claude Code session starts in a project with `.ai-team.toml` whose
`.claude/agents/` holds `<name>.md` or whose `.claude/skills/` holds `<name>/` for an
agent or skill the plugin ships, the plugin's session-start check SHALL give Claude the
notice of Interfaces. It SHALL give no notice about the framework version. The notice
SHALL be the only text in the plugin, its agents and skills, or the CLI that tells a
1.x project about the change.

#### AC-017.1 — Exported copies found

- **Given:** a project with `.ai-team.toml` and `.claude/skills/using-ai-team/SKILL.md`
- **When:** the session-start check runs
- **Then:** its output says the agents and skills now come from the plugin, names
  `.claude/skills/`, and says the copies can be deleted

**Verification:** Test (integration): the check script run against a fixture project.

#### AC-017.2 — No notice without copies

- **Given:** a project with `.ai-team.toml` holding a leftover `[init] framework_version`
  that differs from the plugin version, `.claude/skills/` holding only a skill whose name
  the plugin does not ship, uv on the PATH and no other `ai-team` installed
- **When:** the session-start check runs
- **Then:** its output is empty

**Verification:** Test (integration): the check script run against a fixture project.

#### AC-017.3 — One place

- **Given:** the plugin, its agents and skills, and the CLI sources
- **When:** they are read
- **Then:** only the session-start check mentions exported 1.x copies, and nothing reads
  `framework_version`

**Verification:** Inspection of `plugin/` and `cli/src/ai_team/`.

### REQ-019 — Set a key from the CLI (deferred)

**Deferred:** A CLI command records a value for one of the four keys in `.ai-team.toml`,
so an agent can record the product owner's answer without editing TOML by hand, if
agents turn out to write the file wrongly.

## Quality Requirements

### REQ-021 — A failing command changes nothing

A command that fails with the missing-key or no-marker failure SHALL write nothing to
stdout, also with `--json`, and SHALL leave every file unchanged.

#### AC-021.1 — JSON run on a missing key

- **Given:** a project without `[git] release_branch` and a clean working tree
- **When:** `ai-team status --json` runs
- **Then:** it exits 1, stdout is empty, and `git status --porcelain` prints nothing

**Verification:** Test (integration): the CLI run against a fixture git repository.

## Configuration Requirements

**Project folder** (REQ-006, REQ-013–REQ-015)
- **What must exist:** `[project] dir`, the folder of specs, ADRs and ai-team docs.
- **Where it lives:** `.ai-team.toml` at the project root; recorded by `/ai-team:setup`
  or by an agent on the product owner's answer.
- **Constraints:** a relative path inside the repository, any depth, no `..`.
- **Missing-value behaviour:** a command that needs it fails naming it (REQ-013); no
  default.

**Tracker folder** (REQ-006, REQ-009, REQ-013)
- **What must exist:** `[tracker] dir`, the local tracker folder.
- **Where it lives:** `.ai-team.toml` at the project root.
- **Constraints:** relative (resolved as S-006 REQ-001 says), absolute or `~`. Inside the
  repository it must be ignored by git.
- **Missing-value behaviour:** a command that needs it fails naming it (REQ-013); no
  default. An existing value whose folder does not exist yet is created on the first
  write (S-006 REQ-001).

**Integration branch** (REQ-006, REQ-013)
- **What must exist:** `[git] integration_branch`.
- **Where it lives:** `.ai-team.toml` at the project root.
- **Constraints:** a branch name.
- **Missing-value behaviour:** a command that needs it fails naming it (REQ-013); no
  default.

**Release branch** (REQ-006, REQ-013)
- **What must exist:** `[git] release_branch`.
- **Where it lives:** `.ai-team.toml` at the project root.
- **Constraints:** a branch name.
- **Missing-value behaviour:** a command that needs it fails naming it (REQ-013); no
  default.

**Leftover `[init]` table** (REQ-016)
- **What must exist:** nothing; 1.x projects may still hold `[init] framework_version`.
- **Where it lives:** `.ai-team.toml`.
- **Constraints:** none; it is read by nothing.
- **Missing-value behaviour:** not applicable.

## Assumptions and Dependencies

- **Claude Code does not substitute `{{...}}` in plugin text.** A bare skill name can
  resolve to another skill of that name, such as Claude Code's built-in `code-review`,
  so the plugin's agents preload their skills as `ai-team:<name>` and `using-ai-team`
  points to `ai-team:<name>` (ADR-006). `Skill(<name>)` grants in skill frontmatter keep
  bare names, relying on the probe plugin run on Claude Code 2.1.332 (2026-12-01), which
  resolved them to the plugin's namespaced skills; if a later Claude Code release
  changes that, REQ-003's demonstration shows it.
- **Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`.**
  No agent uses them (checked 2026-12-04: the four agents set `name`, `description`,
  `tools`, `model` and `skills`).
- **The marketplace installs the plugin from the repository**, so the plugin's agents
  and skills at a release tag are what that release ships, and the plugin's CLI is the
  release wheel of the same version (CI refuses a tag that differs from the plugin
  version).
- **The `using-ai-team` Project Variables section** covers a key that is missing or
  empty, and an `ai-team` command that fails naming a missing or invalid key of
  `.ai-team.toml` (any key, `[tracker] dir` included). In the main session the agent asks
  the product owner for the value, records the answer under its key in `.ai-team.toml`,
  and runs the failed command again. A subagent stops before the step that needs the
  value and returns `Result: BLOCKED` with `Next Owner: Product Owner`, naming the
  missing key; the caller asks the product owner, records the value and dispatches the
  work again. That text is the Team definition's and already says so (commits a5ad618e
  and deb42578, by direct pull request under `AGENTS.md`, Change Paths); this spec adds
  nothing to it.
- **Agents and skills may use any skill.** The plugin's agents preload, and its skills
  and the main session invoke, whichever plugin skills the Team definition names; no
  skill sets `disable-model-invocation` (ADR-004). This is a Team definition rule, which
  changes by direct pull request and is not a requirement of this spec; it relies on
  Claude Code placing no limit on what a plugin subagent preloads, which REQ-003's
  demonstration shows.
- **Compatibility.** The framework is in the Evolution phase. Removing `ai-team init`,
  `[init] framework_version`, the version mismatch warning, `check-layout` level 4 and
  the CLI's setting defaults breaks what 1.x projects rely on, so this work ships as the
  major release 2.0.0, with no deprecation period. The migration is to install the
  plugin, run `/ai-team:setup` (REQ-006, REQ-012) and delete the exported copies the
  session-start notice names (REQ-017). The migration notes go in the release notes of
  2.0.0 only: no documentation shipped with the CLI or the plugin, nor the framework's
  own documentation, describes what 2.0.0 removed or how to migrate. The product owner sets
  `version` in `plugin/.claude-plugin/plugin.json` to `2.0.0` and tags the release after
  the Gate 5 sign-off; CI's release job refuses a tag that differs from that version.
- **The project is a git repository** (S-006), so the tracker ignore rule and
  `git check-ignore` apply.
- **S-006 owns where the tracker lies** and its creation on the first write; its REQ-001
  and REQ-009 change by the S-006 0.15 amendment. **S-003 owns the layout check**,
  amended by the S-003 0.7 amendment. **S-000** gains the Plugin component by the S-000
  0.6 amendment. All three were approved with this spec at its Gate 1.
- **The sample project** is where the plugin and the setup skill are tried end to end
  (REQ-003, REQ-006, REQ-012).

## Success Criteria

1. In the sample project, a fresh repository set up with `/plugin install` and
   `/ai-team:setup`, answering non-default branches, records the four values, passes
   level 1 of `check-layout`, and runs one task through `/ai-team:work-loop` with the
   plugin's agents and skills (REQ-003, REQ-006–REQ-009).
2. The agents and skills exist once, under `plugin/`, and the CLI package holds none
   (REQ-001, REQ-002).
3. With one of the four keys removed, exactly the commands that need it fail naming it,
   with empty stdout and no file changed, and pass once it is restored (REQ-013, REQ-021).
4. With no `.ai-team.toml`, every command but `check-layout`, `--help` and `--version`
   fails pointing to `/ai-team:setup`, and `check-layout` reports the missing marker as
   a finding (REQ-014; S-003 REQ-013).
5. A 1.x project with exported copies gets the session-start notice, and a 2.0 project
   gets none (REQ-017).

## Implementation Order

1. **Settings without defaults** — the CLI fails on a missing key it needs, on a missing
   `.ai-team.toml` and on a missing project folder, ignores `[init]`, and `check-layout`
   reports missing and invalid keys and loses level 4 and the version warning (the S-003
   and S-006 amendments). Observable: the REQ-013–REQ-016 and REQ-021 tests pass.
2. **The plugin holds the agents and skills** — they move into `plugin/`, the CLI
   package ships none, and `ai-team init` is removed. Depends on phase 1, since without
   `init` only the setup skill or a hand-written marker records the keys. Observable:
   the REQ-001 and REQ-002 tests pass, and the CI plugin check (manifest JSON, hook
   script syntax and, where the Claude Code CLI is available, `claude plugin validate`)
   passes.
3. **The setup skill and the session-start notice** — `/ai-team:setup` with its skeleton
   and root template assets, and the hook notice. Depends on phase 2. Observable: the
   REQ-017 tests pass and the setup skill passes its inspection.
4. **Release** — the migration notes in the 2.0.0 release notes, the
   sample-project demonstrations (REQ-003, REQ-006, REQ-012), and the 2.0.0 release by
   the product owner after Gate 5 (Assumptions, Compatibility). The `using-ai-team`
   change it needs has already landed (commits a5ad618e and deb42578). Depends on phase 3.

## Open Questions

None.

## Amendment Log

| Date | What changed | Why | Affected tasks |
|------|-------------|-----|----------------|
| 2026-12-04 | spec-truth reconciliation — FAIL | AC-003.1 "invoke the skills they name" and the bare-name Assumption no longer hold (agents have no Skill tool; agents preload `ai-team:<name>` since 77bd872e); the amendments of S-000 0.6, S-003 0.7 and S-006 0.15 are approved, not pending; amend the spec, no follow-up tasks | none |
| 2026-12-04 | REQ-003 statement: an agent's preloaded skills and the skill names that skills and the main session invoke (was "that agents and skills invoke") resolve to the plugin's skills. AC-003.1 Then: the run's Developer and Reviewer start with their preloaded `ai-team:` skills and follow them, and the loop invokes the `ai-team:` skills it names; its Verification stays a demonstration. Assumptions (first bullet) and Interfaces, Consumed (first item): a bare skill name can resolve to another skill of that name, such as a built-in, so agents preload `ai-team:<name>` and `using-ai-team` points to `ai-team:<name>`; `Skill(<name>)` grants in skill frontmatter keep bare names, relying on the 2026-12-01 probe, and REQ-003's demonstration shows any change. Assumptions, "Agents and skills may use any skill": the agents preload, and the skills and the main session invoke; the reliance is no limit on what a plugin subagent preloads. Purpose, Interfaces (Consumed, third item) and Assumptions no longer call the S-000 0.6, S-003 0.7 and S-006 0.15 amendments pending. Version bumped to 0.2. Driven by spec-truth reconciliation and by ADR-005's amendment (commit aa474216, qualified agent skill names). No scope change. | The built work is right and the spec was stale: the S-011 demonstration (T-227) found a bare skill name resolving to Claude Code's built-in `code-review`, agents have no Skill tool, and the three cross-spec amendments were approved at S-011's Gate 1. | none |
| 2026-12-04 | spec-truth reconciliation — PASS | re-run on 0.2: AC-003.1, REQ-003, the skill-name Assumptions and the Interfaces "Consumed" items hold of what was built (qualified agent preloads, T-227 run 2); no "pending" wording remains | none |
| 2026-12-04 | Compatibility, the 1.x journey and Implementation Order phase 4: the migration notes go in the 2.0.0 release notes, not in a setup-guide migration section; no shipped or framework documentation describes removed features or the migration | Product owner decision | none |
| 2026-12-04 | Interfaces, missing-key failure: a `.ai-team.toml` that cannot be read or parsed fails a command that needs a key with a message saying the file is invalid and why, not that a key is missing. Version bumped to 0.4. No scope change | PR #100 review (C2): an unparsable marker was reported as a missing key, and the agent was told to record a key already present | none |
| 2026-12-14 | AC-013.3 When: `ai-team task start <id>` runs, without `--branch`: the flag is removed and `start` always claims on a branch. Version bumped to 0.5 | CR-013 "Plan branches and task tier in the CLI", a cross-spec amendment approved with it | none |
| 2026-12-17 | Exclusions, "Other agent tools": this spec covers Claude Code only, and the pi agent reads the same files of `plugin/` through the extension of S-012 (was: Claude Code is the only route by which the agents and skills reach a project). Interfaces, `/ai-team:setup`: run in a session of a supported agent tool (was: a Claude Code session). Assumptions: the qualified skill names cite ADR-006, which replaces ADR-005. No requirement changes. Version bumped to 0.6 | S-012 makes pi a second agent tool; the product owner decided on 2026-12-17 to replace ADR-005 | none |
| 2026-12-17 | spec-truth reconciliation — PASS | version 0.6 agrees with ADR-006 and the S-012 work; AC-003.1 shown again in T-238 | none |
