# The AI Team Definition

> Agent-development guide for this repository. For user-facing setup and usage,
> see [README.md](README.md) and `guides/`. The index of internal documents is
> [`docs/development/AGENTS.md`](docs/development/AGENTS.md). Before opening a pull
> request or filing an issue, read
> [`docs/development/contributing.md`](docs/development/contributing.md).

This repository defines the AI-team framework itself: the rules in `ai-process/`,
the authoring contracts in `guides/`, and the CLI/package implementation in
`cli/`.

## Build and Install

From `cli/`:

```bash
python scripts/sync_init_scaffolds.py
uv build
```

Run `python scripts/sync_init_scaffolds.py` whenever anything under
`cli/src/ai_team/init/sources/project/`, `sources/agents/` or `sources/skills/`
changes, and commit the regenerated `cli/src/ai_team/init/scaffolds/` with the
change: `uv run pytest` fails when the committed scaffolds differ from a fresh
sync. `sources/root/` and `cli/src/ai_team/templates/` are read by the CLI at
runtime and need no sync.

If you change a command, a flag or its help text, regenerate `cli/docs/commands.md`
with `bash cli/scripts/gen_docs.sh` (from the repository root) before committing;
CI fails when it is stale. Building, tagging and publishing a release are described
in [`cli/docs/usage.md`, For Maintainers](cli/docs/usage.md#for-maintainers).

## Test

From `cli/`:

```bash
uv run pytest
```

Use the repo-level checks before reporting work complete. If `uv` cannot write to
its default cache in this environment, point the cache at a writable location
under `/tmp`.

## Run

Two `ai-team` CLIs are used in this repository:

- **The released CLI** manages this repository's own artifacts (specs, ADRs and the
  tracker). `mise run setup:ai-team` installs the version pinned by `AI_TEAM_REF` in
  `mise.toml` into `.tmp/tools/`, which mise puts on `PATH`. It matches
  `[init].framework_version` in `.ai-team.toml`. To try another ref, set
  `AI_TEAM_REF` in the git-ignored `mise.local.toml`.
- **The CLI built from source** tries out changes: `uv run ai-team <command>` from
  `cli/`. It prints the version mismatch warning in this repository; that is
  expected.

If a required project-specific command or rule is not documented here, stop and
ask rather than guessing.

## Lint and Format

From `cli/`:

```bash
uv run ruff format --check .
uv run ruff check .
```

`bash cli/scripts/install-hooks.sh` installs an optional pre-commit hook that runs
the format check.

## Change Paths

The full ai-team process is for the CLI's code, where tests do the checking.
The rules and the text the framework ships change through direct pull requests.

| What the change touches | Path |
|---|---|
| Python code under `cli/src/ai_team/` (commands, tracker, validation, generator logic) and its tests | The full ai-team process: a spec or change-request in `docs/ai-team/`, Feature Architecture, a task plan through Gate 2, and the development loop. The change-request may need no spec amendment when no approved spec owns the behaviour |
| `ai-process/`, `guides/`, the text of agents, skills and templates under `cli/src/ai_team/`, `cli/docs/`, `docs/development/`, the README and its diagrams | A direct pull request into `dev-agent` from a short-lived branch (`chore/<slug>`, `docs/<slug>` or `fix/<slug>`), with no spec, task or bug. `ai-process/` changes first, then what implements it, and the scaffolds and docs are regenerated in the same pull request |
| Both: a rule that needs CLI support | Split it. The rule text lands first by direct pull request, then the CLI change goes through the process |
| Review comments on an open pull request | Commit the fix on that pull request's branch |

GitHub issues are the intake for all of these.
Tracker items (tasks, bugs, change-requests) exist only for CLI work in the process.
The framework itself is tried out end to end in a separate sample project, not in this repository.

## Releases

Releases are tagged on `main` with no `v` prefix (`1.2.3`), as [`cli/docs/usage.md`](cli/docs/usage.md#how-to-build-and-release) describes.
This is the tag format the product phase is read from ([`product_phases.md`](ai-process/processes/product_phases.md#how-the-phase-is-known)).
Set `version` in `plugin/.claude-plugin/plugin.json` to the tag before tagging: CI refuses a release whose tag differs from it.

## Key Conventions

| Path | Purpose |
|---|---|
| `ai-process/` | Framework rules: workflows, standards, and architecture. The single source of truth |
| `guides/` | Authoring contracts for agents, skills and specs, and the adopter setup and customization guides |
| `cli/src/ai_team/init/sources/` | Source of truth for exported agents, skills, the project skeleton and the root guidance starter |
| `cli/src/ai_team/templates/` | Source of truth for CLI artifact templates |
| `cli/docs/` | User and maintainer documentation for the CLI |
| `plugin/`, `.claude-plugin/marketplace.json` | The Claude Code plugin and the marketplace that lists it: `bin/ai-team` runs the release wheel of the plugin's version through `uvx`, a SessionStart hook checks an ai-team project, and a hooks module (`hooks/board.tsx`) shows the work board and toasts and answers the plugin's two skills, `/ai-team:board` and `/ai-team:changes`. It ships none of the ai-team's agents or skills: those come from `ai-team init` |
| `docs/ai-team/` | Spec and ADR artifacts for this repo; tasks, bugs and change-requests live in the local tracker (`ai-team tracker path`) |
| `docs/development/` | Internal developer docs: architecture, tech stack, coding guidelines, and the index of internal documents |
| `docs/images/readme/` | README diagrams. When a rule they show changes, update `generate_diagrams.py` and rerun it (the command is in its docstring) |

`cli/src/ai_team/init/scaffolds/` is generated from `sources/project/`,
`sources/agents/` and `sources/skills/`.
Do not edit generated scaffolds to change framework behavior.

- `ai-process/` dictates what the agents, skills, guides and CLI do. Where another
  document is unclear, follow `ai-process/`. Where `ai-process/` itself seems
  wrong, stop and tell the product owner instead of working around it.
- Keep framework behavior in `ai-process/`, `guides/`, or the CLI source tree.
- Specs in `docs/ai-team/` cover the CLI and its packaging. They never restate a
  rule `ai-process/` already owns; they point to it.
- Do not read from or depend on the repo-local `.claude/` folder.
- Do not hardcode project-specific test, build, deploy, or run commands into the
  framework sources; consuming projects must supply those details themselves.
- Keep skills procedural and agents role-based. If a rule is shared, own it in
  one place and reference it elsewhere.
- Update the source of truth first, then regenerate scaffolds and docs together.
- Name hand-written documents in snake_case (`ai-process/guidelines/markdown_conventions.md`).
- Use the existing git and review conventions in `ai-process/guidelines/`.
- Not every change goes through the full ai-team process (spec, tasks, gates,
  loops). [Change Paths](#change-paths) says which path a change takes. This
  is this repository's override of the branch model in
  `ai-process/guidelines/git_conventions.md`.
- The framework is in the Evolution phase since `1.0.0`
  ([`product_phases.md`](ai-process/processes/product_phases.md)). A change
  that breaks what adopting projects rely on keeps them working: a deprecation
  period, a migration, or a new major version, recorded in the pull request or
  change-request. Adopters rely on the `ai-team` commands, flags and `--json`
  output, the `.ai-team.toml` settings, the tracker layout, the artifact
  formats `ai-team validate` accepts, and the names of the installed agents and
  skills. Wording changes to rules, skills and docs are not breaking.
- Reference docs:
  - `guides/agent_template.md`
  - `guides/skill_template.md`
  - `guides/spec_authoring_guide.md`
  - `guides/skill_testing_guide.md`
  - `guides/setup_guide.md`
  - `ai-process/processes/workflow_overview.md`
  - `ai-process/processes/product_phases.md`

If a change would alter the framework contract, update `ai-process/` and the
owning spec or guide before changing the implementation.
