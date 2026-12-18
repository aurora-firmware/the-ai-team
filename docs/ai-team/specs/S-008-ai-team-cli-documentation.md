---
title: "CLI command reference generation"
version: "0.8"
status: approved
created: 2026-05-14
author: planner
id: S-008
---

# CLI command reference generation

## Purpose

This spec covers the generated command reference, the part of the S-000 **End-user
documentation** component that the CLI's code produces. A command reference written by
hand drifts from the code, so users read flags that no longer exist. The reference
`cli/docs/commands.md` is generated from the CLI with one command, committed, and
checked against a fresh generation, so it never drifts. The hand-written documentation
(`cli/docs/usage.md`, the README, the guides and `component_map.md`) is text that changes
through direct pull requests and is not part of this spec.

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| End user running `ai-team` in a consuming project | Answer any question about a command or flag | P1 | `cli/docs/commands.md` lists every command, argument and flag of the released CLI | REQ-007, REQ-008 |
| Maintainer changing a command in this repository | Keep the reference current with one command | P1 | `gen_docs.sh` regenerates it, and the drift check fails when it was forgotten | REQ-009, REQ-012 |

## Exclusions

- **Hand-written documentation.** `cli/docs/usage.md`, the README, `guides/setup_guide.md`,
  `AGENTS.md` and the CLI mapping in `component_map.md` are text maintained by direct pull
  requests (`AGENTS.md`, Change Paths); this spec no longer states their content.
- **A hosted documentation site.** No MkDocs, Sphinx, Read the Docs, or published docs
  website. A release attaches `commands.md` as a file (S-010).
- **CLI behaviour.** This spec does not define any CLI command, flag, or output; those are
  owned by the specs that introduce them, and the reference describes the result.

## Alternatives Considered

None. The two alternatives weighed for the command reference, a custom
generator and running `utils docs` through the installed console script, were
implementation approaches; `docs/development/tech_stack.md` records them.

## Interfaces

**Exposed — `cli/docs/commands.md` (REQ-007, REQ-008).** A committed Markdown file
holding the reference for the `ai-team` program, generated from the CLI's own command
definitions and preceded by this header. **Contract:**

```
<!-- GENERATED FILE — do not edit by hand.
     Regenerate with: bash cli/scripts/gen_docs.sh -->
```

**Exposed — `cli/scripts/gen_docs.sh` (REQ-009).**
- Invocation: `bash cli/scripts/gen_docs.sh [--output <path>]`, from any working
  directory.
- Default output: `cli/docs/commands.md` in the repository.
- `--output <path>` writes elsewhere; a relative path resolves against the caller's
  working directory, and missing parent folders are created.
- Errors: an unknown argument, or `--output` without a path, prints an error and a
  usage line to standard error and exits with status 2. A generation failure exits
  non-zero.

**Consumed.**
- The CLI's own command definitions in the module `ai_team.cli`, whose commands and
  help text are the reference's source. The generator needs no tool beyond the CLI's
  code (ADR-007).

## Workflow

```
Maintainer changes a CLI command, argument, option, or help text
  ↓
Runs bash cli/scripts/gen_docs.sh from the repository root              (REQ-009)
  ↓
Commits the updated cli/docs/commands.md alongside the code change      (REQ-007)
  ↓
CI lint job regenerates commands.md and fails on any difference (S-010)
```

Failure paths: if the maintainer forgets to regenerate, the local test suite and the
CI drift check fail (REQ-007, S-010). If `gen_docs.sh` gets a bad argument it exits 2
without touching any file (REQ-009). If the CLI's command definitions cannot be
loaded, generation fails with a non-zero exit.

## Behavioral Requirements

### REQ-007 — Generated, committed reference

`cli/docs/commands.md` SHALL be committed to the repository and SHALL equal the output
of `gen_docs.sh` for the committed code, covering every command group, subcommand,
argument and flag, including the global flags.

#### AC-007.1 — Committed file matches generation

- **Given:** a clean checkout
- **When:** `gen_docs.sh --output <temp file>` runs
- **Then:** the temp file is byte-identical to `cli/docs/commands.md`

**Verification:** Test: `test_committed_commands_md_matches_generated_output` in
`cli/tests/test_gen_docs.py`; CI drift check (S-010).

#### AC-007.2 — Commands and global flags present

- **Given:** `cli/docs/commands.md`
- **When:** it is searched for each top-level command and for `--version` and
  `--help`
- **Then:** each is found

**Verification:** Inspection of `cli/docs/commands.md` for each top-level command,
`--version` and `--help`.

### REQ-008 — Generated-file header

`commands.md` SHALL start with the header defined in Interfaces, stating that it is
generated, must not be edited by hand, and is regenerated with
`bash cli/scripts/gen_docs.sh`.

#### AC-008.1 — Header present

- **Given:** `cli/docs/commands.md`
- **When:** its first lines are read
- **Then:** they are the header from Interfaces

**Verification:** Inspection of the first lines of `cli/docs/commands.md` against the
header in Interfaces.

### REQ-009 — Regeneration command

`gen_docs.sh` SHALL regenerate the reference with one command, SHALL write
`cli/docs/commands.md` by default, SHALL write to `--output <path>` when given, and
SHALL reject invalid arguments as defined in Interfaces.

#### AC-009.1 — Default output

- **Given:** a checkout with the `dev` dependencies installed
- **When:** `bash cli/scripts/gen_docs.sh` runs from the repository root
- **Then:** `cli/docs/commands.md` is rewritten

**Verification:** Demonstration: run the script from the repository root and see
`cli/docs/commands.md` rewritten. `test_gen_docs_default_output_path_is_committed_commands_md`
in `cli/tests/test_gen_docs.py` checks the default path in the script.

#### AC-009.2 — Relative output path

- **Given:** a working directory other than the repository root
- **When:** `gen_docs.sh --output relative.md` runs there
- **Then:** `relative.md` is created in that working directory

**Verification:** Test: `test_gen_docs_resolves_relative_output_against_caller_cwd`
in `cli/tests/test_gen_docs.py`.

#### AC-009.3 — Invalid arguments

- **Given:** a checkout
- **When:** `gen_docs.sh --bogus` or `gen_docs.sh --output` runs
- **Then:** it exits non-zero and prints a usage line to standard error

**Verification:** Test: `test_gen_docs_rejects_invalid_arguments` in
`cli/tests/test_gen_docs.py`.

## Quality Requirements

### REQ-012 — Deterministic generation

Running `gen_docs.sh` twice on the same code SHALL produce identical output, so the
drift check fails only on real changes.

#### AC-012.1 — Two runs match

- **Given:** a checkout
- **When:** `gen_docs.sh --output` runs twice to two files
- **Then:** the files are identical

**Verification:** Test: `test_gen_docs_is_idempotent` in `cli/tests/test_gen_docs.py`.

Security, privacy, accessibility and performance requirements do not apply: the
documentation is static Markdown in the repository, holds no secrets or personal
data, and no generation-time target was agreed.

## Configuration Requirements

None. The reference is generated from the CLI's own command definitions, with no tool
beyond the CLI's code (ADR-007), so no documentation tooling dependency is configured.

## Assumptions and Dependencies

- **The generated output is deterministic** for unchanged code and one Python minor
  version. Confirmed by REQ-012's test. If a Python upgrade changes the layout of the
  help text, the drift check fails until `commands.md` is regenerated.
- **`uv` is available** to run the generator; `gen_docs.sh` runs it through `uv run`.
- **S-010's CI drift check** enforces REQ-007 on every pull request. Without it, drift
  is caught only by the local test suite.

## Success Criteria

1. Every pull request whose committed `commands.md` differs from a fresh generation
   fails CI or the local test suite (REQ-007, REQ-012).
2. `cli/tests/test_gen_docs.py` passes, covering the committed reference and the
   generator (REQ-007, REQ-009, REQ-012), and inspection finds the reference's commands,
   global flags and header (REQ-007, REQ-008).

## Implementation Order

All of it is delivered. Later changes follow the amendment flow.

## Open Questions

None. How the reference is generated is ADR-007's and is described in
`docs/development/tech_stack.md`; the CI drift check is wired in (S-010).

## Amendment Log

| Date | What changed | Why | Affected tasks |
|------|-------------|-----|----------------|
| 2026-07-05 | Replaced stale repo-local `.claude/` ownership wording with package-owned scaffold source ownership. | S-004 architecture consistency review found the archived documentation spec contradicted the approved scaffold ownership model. | none |
| 2026-10-20 | Moved out of `specs/archive/` as S-008 (it had no ID). Removed the delivered Component 5 (archive the development spec) and the one-time authoring flow; replaced `--include-ai-process` with the current `init` flags; replaced the folder-based `tasks/`/`bugs/` structure with the project directory plus the S-006 tracker; added the CI drift check (S-010) as a design principle; resolved the three open questions from `cli/scripts/gen_docs.sh`, `cli/pyproject.toml` and `.github/workflows/ci.yml`; the TOML example became prose. Driven by CR-003 §10 and Architecture Consistency Review finding F4. | The spec was still `approved` in the archive and the only written contract for `cli/docs/`, but described a removed flag, the pre-S-006 folder structure and completed work. | None in flight |
| 2026-10-25 | Initialisation no longer lists `--tools`. Driven by CR-007. | `init` has no tool selection (S-009, ADR-003). | None in flight |
| 2026-10-25 | Restructured to the spec format from PR #51: added Users and Journeys, Alternatives Considered (the custom generator, moved from Exclusions, and the console-script invocation), Interfaces, Behavioral Requirements REQ-001–REQ-011 with acceptance scenarios, Quality Requirements REQ-012, Assumptions and Dependencies, and Success Criteria; the Components section was split into Interfaces and requirements, the `init` flag list was replaced by a link to `commands.md`, and source line references were dropped. Format restructure only, no scope change, so the version is unchanged. | The validator now rejects approved specs without the new sections. | None |
| 2026-10-26 | The root guidance file is `AGENTS.md`; `CLAUDE.md` was renamed. Wording only. | This repository follows ADR-003: Claude Code reads root `AGENTS.md`. | None |
| 2026-10-26 | REQ-003: the fifth daily workflow is "validate artifacts", without archiving. REQ-004: the tracker folder holds `tasks/`, `bugs/` and `change-requests/`, with no `archive/`; the project `specs/archive/` stays. AC-004.1 Verification now names `test_usage_md_describes_tracker_folders`, which already checks the tracker folders. Version bumped to 0.4. Driven by CR-008 and Architecture Consistency Review finding F2. | CR-008 removes the `ai-team archive` command and the tracker archive (S-006). | CR-008 task plan |
| 2026-10-26 | REQ-001–REQ-006: `usage.md` content is verified by inspection; the keyword smoke tests in `cli/tests/test_usage_guide.py` were removed, and AC-003.1 keeps the test that checks example commands against `commands.md`. Success Criteria 2 and 3 follow. | Tests that assert the wording of skills, process documents, guides or user docs were removed; under the spec authoring guide's Verification methods such criteria are verified by inspection. | None |
| 2026-10-27 | Paths to the renamed hand-written documents follow the snake_case naming rule in `ai-process/guidelines/markdown_conventions.md` (for example `guides/setup_guide.md`, `ai-process/architecture/component_map.md`). Wording only. | Product owner decision: hand-written documents are named in snake_case. | None |
| 2026-11-02 | Migrated to the 0.19.0 spec template. Alternatives Considered is now a top-level section: its two entries (a custom generator, the console-script invocation) were implementation approaches and move to `docs/development/tech_stack.md`, and the section states None; the two-file design moves to `docs/development/architecture.md`; Open Questions points to `tech_stack.md`. Architecture (Design Principles, System Diagram, Responsibility Separation) is removed. Each Design Principle was already a requirement or its rationale, so no requirement changes and the version is unchanged. Driven by T-187. | The 0.19.0 spec template has no Architecture section and requires a top-level Alternatives Considered: a spec describes what the product does, and the architecture documents and ADRs describe how it is built (#64). | T-187 |
| 2026-11-21 | AC-003.1 keeps only its Inspection clause; `test_usage_md_example_commands_exist_in_commands_md` and `cli/tests/test_usage_guide.py` are removed. AC-007.2 is verified by inspection of `cli/docs/commands.md` for each top-level command, `--version` and `--help`, and AC-008.1 by inspection of its first lines against the header in Interfaces; their content tests in `cli/tests/test_gen_docs.py` are removed. AC-007.1 and AC-012.1 keep their tests. Success Criteria 2 and 3 follow. Version bumped to 0.6. Driven by CR-009 item 2 and its Architecture Consistency Review. | Documentation content is verified by inspection, never by a code test; a test may check that a committed generated file equals its generator's fresh output (spec authoring guide, Verification methods). | CR-009 task plan |
| 2026-11-29 | Retitled from "ai-team CLI Documentation" to "CLI command reference generation". Retired REQ-001–REQ-006 (`usage.md` content), REQ-010 (the component-map CLI mapping) and REQ-011 (README, setup guide and contributor pointers); REQ-007–REQ-009 and REQ-012 are unchanged. Users and Journeys, Exclusions, Interfaces, Workflow, Assumptions and Success Criteria follow; Implementation Order is removed because all of it was delivered. Version bumped to 0.7. | This repository's specs now cover only behaviour the CLI's code produces; hand-written documentation changes through direct pull requests (`AGENTS.md`, Change Paths). | None |
| 2026-11-29 | spec-truth reconciliation — PASS | MVP exit: every named Verification test exists and the full suite passes on dev-agent 88a20c06; interface contracts and inspections hold | none |
| 2026-12-17 | spec-truth reconciliation — PASS | no drift source recorded; commands.md equals a fresh generation | none |
| 2026-12-18 | The reference is generated from the CLI's own command definitions, with no tool beyond the CLI's code; how is ADR-007's. The text that named Typer and `typer-cli` follows: Interfaces (the reference and both Consumed entries), the Workflow failure path, Configuration Requirements (now None), Assumptions and Dependencies and Open Questions. No requirement is added, changed or retired: REQ-007–REQ-009 and REQ-012 with their acceptance scenarios are unchanged. Version bumped to 0.8. Driven by CR-017, approved by the product owner. | The CLI depends on the Python standard library only (ADR-007), so Typer and `typer-cli` leave the project. | None: built directly at the product owner's request |
