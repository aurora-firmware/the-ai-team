---
title: System overview (S-000) support
version: '0.9'
status: approved  # draft | review | approved | superseded
created: '2026-10-19'
author: planner
id: S-007
---

# System overview (S-000) support

## Purpose

This spec covers the system-overview support in the S-000 **CLI** component. A project started with the AI team had no
document above its specs, so every spec re-invented why the project exists and how it
is split, specs overlapped, left gaps or fixed interfaces before the component
boundaries were settled, and a new session had no single place to learn what the
project is for. Each project can have one canonical, plain-language overview spec,
**S-000**, that states its purpose, users, pain points, use cases and solution and
breaks the solution into components with explicit boundaries, without defining
technology or interfaces. This spec owns the CLI support for it: creating
S-000, keeping it out of normal spec numbering, accepting it as a task's source, and
hinting when it is missing. The template, the content contract and the writing
procedure are text the framework ships, maintained by direct pull requests
(`AGENTS.md`, Change Paths).

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| Product owner starting a project, with the Planner | Write down what the project is for and how it divides before any feature spec | P1 | `ai-team spec new --overview` creates S-000 from its template | REQ-001, REQ-002 |
| Product owner or agent in a project with no S-000 | Learn that the overview is missing and how to create it | P2 | CLI commands print a one-line hint on stderr | REQ-004 |
| Planner starting the project bootstrap | Create the bootstrap spec from the framework's fixed contract | P1 | `spec new --bootstrap` writes a review-ready spec that names no technology | REQ-009 |
| Project with bootstrap tasks created from S-000 by an earlier version | Keep those tasks valid | P2 | `task new` and `validate` accept S-000 as a task's spec | REQ-003 |

## Exclusions

- **A separate artifact type or folder for the overview.** S-000 is a spec, so it reuses spec numbering, status, Gate 1 approval, the Amendment Log and the architecture consistency review.
- **A `component` field in spec frontmatter, or a component-to-spec mapping.** The ID `0` is the only marker that a spec is the project overview. A spec names the S-000 component it covers in its Purpose, in prose.
- **Progress tracking inside S-000.** S-000 does not record which components are specified, in progress or done. Pending and completed work is read from specs and tasks.
- **Technology choices and interface contracts in S-000.** S-000 may ask the technology questions, in a development-infrastructure component's Decisions needed; the answers belong in the project's architecture documents and ADRs.
- **Mandatory S-000 in existing projects.** Projects that already have specs are not required to create S-000.
- **A switch to turn the missing-S-000 hint off.** The hint is always on.
- **The S-000 template, content contract and writing procedure.** `cli/src/ai_team/templates/system-overview.md`, `ai-process/guidelines/system_overview_spec.md`, the feature spec template's Purpose comment and the `new-system-overview` skill are text maintained by direct pull requests; this spec does not state their content.
- **Process rules for S-000.** Session-start reading, Gate 1 criteria, the completion review, the planning-branch merge, the project bootstrap and the brownfield findings are owned by the agents, skills and `ai-process/` documents listed in `docs/development/architecture.md` (System overview support); this spec does not restate them.

## Alternatives Considered

- **A separate artifact type or folder for the overview.** Rejected: as a spec, S-000
  reuses spec numbering, status, Gate 1, the Amendment Log and the consistency review
  without new machinery.
- **A `component` field in spec frontmatter.** Rejected in favour of the Purpose
  naming the component in prose, so no mapping has to be kept in step.
- **Bootstrap tasks straight from S-000.** This was the design until 2026-12-02. It was
  replaced by a bootstrap spec (REQ-009): S-000 asks technology questions and answers
  none, so tasks planned from it left those choices to a Developer.

## Interfaces

**Exposed — `ai-team spec new --overview` (REQ-001).** Creates
`<specs>/S-000-<slug>.md` from the system-overview template, with the usual spec
frontmatter and ID `S-000`. The title argument is optional and defaults to
`System Overview`. With `--json` it prints the spec's JSON object (S-006 REQ-017). It
refuses, exiting non-zero, when an S-000 already exists in the specs folder or its
archive.

**Exposed — missing-S-000 hint (REQ-004).** **Contract:** one line on stderr:
``Hint: this project has no system overview (S-000). Create one with `ai-team spec new --overview`, or ask your agent to use the new-system-overview skill.``

**Consumed.**
- The spec ID allocator, which skips `S-000` for normal specs.
- The spec archive, searched for an existing S-000.

## Workflow

```
Product owner describes the project
  ↓
Planner writes S-000 with the product owner (new-system-overview)          (REQ-001)
  ↓
Architect reviews S-000 for internal consistency
  ↓
★ Product owner approves S-000 (Gate 1)
  ↓
Planner sets S-000 to approved and merges its planning branch
  ↓
Brownfield only: Planner proposes a change request aligning existing specs with S-000
  ↓
Planner creates the bootstrap spec with `spec new --bootstrap`             (REQ-009)
  ↓
★ Product owner settles the Architect's proposed decisions and approves it (Gate 1)
  ↓
Task breakdown → Architect checks the task plan (Gate 2) → work loop
  ↓
Planner writes one spec per component or slice, naming its component
  ↓
Architect checks each spec against S-000 (consistency review)
  ↓
★ Product owner approves each spec (Gate 1) → breakdown → tasks
```

The owners of each step are listed in `docs/development/architecture.md`. Failure paths:
`spec new --overview` refuses a second S-000, including one in the archive (REQ-001).
While no S-000 exists, the CLI keeps hinting but never blocks (REQ-004).

## Behavioral Requirements

### REQ-001 — Creating S-000

`ai-team spec new --overview` SHALL create S-000 from the system-overview template in
the specs folder with ID `S-000`, and SHALL refuse when an S-000 already exists in the
specs folder or its archive.

#### AC-001.1 — Creation

- **Given:** a project with no S-000
- **When:** `ai-team spec new --overview --json` runs
- **Then:** `S-000-system-overview.md` is created from the system-overview template
  with title `System Overview`, and the JSON is the spec's object (S-006 REQ-017),
  with `id` `S-000`, its `status` and its absolute `path`

**Verification:** Tests:
`test_spec_new_overview_creates_s_000_from_system_overview_template`,
`test_spec_new_overview_json_emits_the_spec_object` and
`test_spec_new_overview_defaults_title_to_system_overview` in
`cli/tests/test_spec_new.py`.

#### AC-001.2 — Duplicate refused

- **Given:** an S-000 in the specs folder, or one in the spec archive
- **When:** `ai-team spec new --overview` runs
- **Then:** it fails and creates nothing

**Verification:** Tests: `test_spec_new_overview_refuses_when_s_000_exists_in_specs`
and `test_spec_new_overview_refuses_when_s_000_exists_in_archive` in
`cli/tests/test_spec_new.py`.

### REQ-002 — Normal spec numbering

Normal spec creation SHALL start at `S-001` and SHALL never allocate `S-000`.

#### AC-002.1 — S-000 is skipped

- **Given:** a project whose only spec is S-000
- **When:** `ai-team spec new "Feature"` runs
- **Then:** the new spec is `S-001`

**Verification:** Tests: `test_spec_new_allocates_s_001_when_s_000_is_the_only_spec` in
`cli/tests/test_spec_new.py` and `test_next_spec_id_returns_s_001_when_s_000_is_the_only_spec`
in `cli/tests/test_ids.py`.

### REQ-003 — Tasks from S-000

`ai-team task new` SHALL accept `S-000` as a task's source spec, and `ai-team validate`
SHALL NOT report a task whose spec is S-000, under any form of the reference.

#### AC-003.1 — Bootstrap task accepted

- **Given:** a project with an S-000
- **When:** `ai-team task new "Set up CI" --spec S-000` runs and then `validate` runs
- **Then:** the task is created and `validate` reports nothing for it

**Verification:** Tests: `test_task_new_creates_task_with_overview_spec_and_json_output`
in `cli/tests/test_task_new.py`, and `test_validate_reports_no_finding_for_task_whose_spec_is_s000`
and `test_validate_reports_no_finding_for_task_whose_spec_reaches_s000_by_alias` in
`cli/tests/test_validate.py`.

### REQ-009 — Creating the bootstrap spec

`ai-team spec new --bootstrap` SHALL create a spec from the bundled bootstrap
template, with the next spec ID and the title "Project bootstrap" unless a title is
given. The created spec SHALL hold no `[TODO]` marker and SHALL pass `ai-team validate`
as a `review` spec. `--bootstrap` together with `--overview` SHALL be rejected.

#### AC-009.1 — Bootstrap spec created review-ready

- **Given:** a project with a specs folder
- **When:** `ai-team spec new --bootstrap --status review` runs and then
  `validate --specs` runs
- **Then:** `S-NNN-project-bootstrap.md` exists with no `[TODO]`, and `validate`
  reports nothing

**Verification:** Test: `test_spec_new_bootstrap_creates_a_review_ready_bootstrap_spec`
in `cli/tests/test_spec_new.py`.

#### AC-009.2 — Both flags rejected

- **Given:** a project with a specs folder
- **When:** `ai-team spec new --overview --bootstrap` runs
- **Then:** it exits with a usage error and creates nothing

**Verification:** Test: `test_spec_new_rejects_overview_with_bootstrap` in
`cli/tests/test_spec_new.py`.

### REQ-004 — Missing-S-000 hint

WHILE no S-000 exists in the specs folder or its archive, `validate`, `status`,
`report` and every artifact-creating command (`spec new`, `task new`, `bug new`,
`adr new`, `change-request new`) SHALL write the hint from Interfaces once to stderr.
The hint SHALL NOT change stdout or the exit code, SHALL NOT be configurable, and
SHALL NOT be written by `spec new --overview` or once S-000 exists. A failure while
checking for S-000 SHALL NOT change the command's result.

#### AC-004.1 — Hint on stderr only

- **Given:** a project with no S-000
- **When:** `validate --json`, `status --json`, `report`, `spec new`, `adr new` or a
  tracker `new` command runs
- **Then:** stderr holds the hint; stdout holds only the command's own output

**Verification:** Tests: the `*_prints_hint_to_stderr_*` tests,
`test_hint_is_printed_even_when_config_file_is_present` and
`test_tracker_new_commands_print_hint_to_stderr_when_no_s_000` in
`cli/tests/test_missing_overview_hint.py`.

#### AC-004.2 — No hint when S-000 exists or is being created

- **Given:** a project with an S-000, or a project running `spec new --overview`
- **When:** the commands above run
- **Then:** no hint is written

**Verification:** Tests: the `*_prints_no_hint_*` tests and
`test_spec_new_overview_prints_no_hint` in `cli/tests/test_missing_overview_hint.py`.

#### AC-004.3 — Exit codes and errors unchanged

- **Given:** a project with no S-000 and a validation error, or an S-000 check that
  raises
- **When:** `validate` runs
- **Then:** it keeps its error exit code and stdout; a failing check prints no hint
  and changes nothing

**Verification:** Tests: `test_validate_keeps_error_exit_code_when_hint_is_printed`,
`test_validate_keeps_stdout_and_exit_code_when_existence_check_raises` and
`test_hint_missing_overview_swallows_existence_check_errors` in
`cli/tests/test_missing_overview_hint.py`.

## Quality Requirements

None. The behaviour is local file creation and an advisory hint; no security, privacy,
accessibility or performance target applies.

## Configuration Requirements

None. The hint is always on and S-000 is found by its ID; no setting is involved.

## Assumptions and Dependencies

- **The spec ID allocator and archive lookup** are shared with normal specs; REQ-001
  and REQ-002 rely on them treating `S-000` by ID alone.
- **The owners listed in `docs/development/architecture.md`** keep the S-000 process rules. When
  one changes, the owner changes; this spec changes only if the CLI changes.

## Success Criteria

1. In a project with no specs, `ai-team spec new --overview` creates
   `S-000-system-overview.md` from the system-overview template, and a second run fails
   (REQ-001).
2. After S-000 exists, `ai-team spec new "Feature"` creates `S-001` (REQ-002).
3. A task created with `--spec S-000` passes `ai-team validate` (REQ-003).
4. Without S-000, every listed command prints the hint on stderr with unchanged stdout
   and exit code; with S-000, none does (REQ-004).

## Implementation Order

All of it is delivered. Later changes follow the amendment flow.

## Open Questions

None.

## Amendment Log

| Date | What changed | Why | Affected tasks |
|------|-------------|-----|----------------|
| 2026-10-20 | Requirement 3: a design-review task may name S-000 as a reference; the Developer and Reviewer read it when they run or check that review, not at session start. Driven by CR-003 §2 and Architecture Consistency Review finding F2. | CR-003 introduces design-review verification against the source spec, accepted ADRs and S-000, which the session-start rule for Developer and Reviewer did not allow for. | None in flight |
| 2026-10-24 | Content contract: component definition and checks, solution and development-infrastructure groups, Decisions needed, Users scope. Exclusions and Design Principles: S-000 asks technology questions and produces only bootstrap tasks. Workflow, Requirements 2, 9 and 10 restated; Requirements 11–14 added (post-Gate-1 completion, project bootstrap, internal development documentation, brownfield findings). Brownfield adoption: components from use cases; findings become a CR. Driven by CR-004 items 1–9. | Writing this repository's S-000 needed a component model and a post-approval step the contract did not define (CR-004). | None in flight |
| 2026-10-24 | Workflow: the brownfield change request comes before the bootstrap tasks, matching `new-system-overview`; Requirement 11 reworded ("S-000's own planning branch does not wait for Gate 2"). In-flight CR-004 amendment from the PR #48 review. | The diagram and the skill gave different orders, and "S-000 has no Gate 2" read as contradicting the bootstrap plan's Gate 2. | None in flight |
| 2026-10-26 | Restructured to the spec format from PR #51, with three scope changes decided by the product owner. (1) Removed the backward-compatibility promises: old requirement 8's "existing approved specs stay valid unchanged", the content contract's "an S-000 with a flat Components list stays valid", and "existing specs are not rewritten to the new template" from the exclusions. (2) The S-000 content contract is no longer restated; REQ-006 makes the spec authoring guide its owner. (3) Process rules owned elsewhere (old requirements 3, 4, 6, 7, 9–14 and the Brownfield adoption section) are no longer restated; Responsibility Separation names their owners. New REQ-001–REQ-008 cover the CLI, template, guide, feature template and skill. Version bumped to 0.3. | The validator rejects approved specs without the new sections; the no-backward-compatibility policy; single ownership of shared rules. | None; the flat-list promise is removed from the guide, the system-overview template, and the `new-system-overview` and `architecture-consistency-review` skills on the same branch |
| 2026-10-26 | AC-005.1 drops the removed `test_t078_s000_content_contract.py` test; AC-006.1, AC-007.1 and AC-008.1 are verified by inspection; Success Criterion 5 follows. | Tests that assert the wording of skills, process documents, guides or user docs were removed; under the spec authoring guide's Verification methods such criteria are verified by inspection. | None |
| 2026-10-26 | The actor called "the human" is now named the product owner, as S-000 defines it. Wording only. Driven by PR #59. | One name for the main actor across the framework and its specs. | None |
| 2026-10-27 | Paths to the renamed hand-written documents follow the snake_case naming rule in `ai-process/guidelines/markdown_conventions.md` (for example `guides/setup_guide.md`, `ai-process/architecture/component_map.md`). Wording only. | Product owner decision: hand-written documents are named in snake_case. | None |
| 2026-10-30 | Exclusions: the answers to S-000's technology questions belong in the project's architecture documents and ADRs, no longer in "later specs". No change to S-000's own scope. Driven by issue #64. | Specs describe what the product does; the architecture documents and ADRs describe how it is built, and no spec makes a technology choice. | None |
| 2026-11-01 | Interfaces: `spec new --overview --json` prints the spec's JSON object, deferring to S-006 REQ-017, instead of only the `id` and `path`; AC-001.1's "Then" names that object (`id` `S-000`, `status`, absolute `path`) and its test is renamed `test_spec_new_overview_json_emits_the_spec_object`. Version bumped to 0.5. Driven by B-040 (product owner decision, 2026-11-01) and its Architecture Consistency Review finding C1. | S-006 REQ-017 gives every `new`, `list` and `show` command one flat JSON object; S-007 still described the old `id`-and-`path` output. | B-040 implements it |
| 2026-11-02 | Migrated to the 0.19.0 spec template. Alternatives Considered moves to a top-level section unchanged; the owner of each S-000 rule, formerly under Responsibility Separation, is listed in `docs/development/architecture.md`, and Exclusions, Workflow and Assumptions point there. Architecture (Design Principles, System Diagram, Responsibility Separation) is removed. Each Design Principle was already a requirement or its rationale, so no requirement changes and the version is unchanged. Driven by T-187. | The 0.19.0 spec template has no Architecture section and requires a top-level Alternatives Considered: a spec describes what the product does, and the architecture documents and ADRs describe how it is built (#64). | T-187 |
| 2026-11-21 | AC-005.1 is verified by inspection of `cli/src/ai_team/templates/system-overview.md` against the template contract in Interfaces; its three template content tests in `cli/tests/test_templates.py` are removed. Success Criterion 5 follows. Version bumped to 0.6. Driven by CR-009 item 2 and its Architecture Consistency Review. | Documentation content, including a template's headings and sections, is verified by inspection, never by a code test (spec authoring guide, Verification methods). | CR-009 task plan |
| 2026-11-27 | Retitled from "System Overview Spec (S-000)" to "System overview (S-000) support". The S-000 content contract moved from `guides/spec_authoring_guide.md` to `ai-process/guidelines/system_overview_spec.md`; REQ-006 and AC-006.1 now name that file. | The old title read as S-000 itself; the contract belongs in ai-process, the single source of truth. | None in flight |
| 2026-11-29 | Retired REQ-005 (S-000 template), REQ-006 (content contract in ai-process), REQ-007 (feature specs name their component) and REQ-008 (writing procedure); REQ-001–REQ-004 are unchanged. The spec now covers only the S-000 **CLI** component. Purpose, Users and Journeys, Exclusions, Interfaces, Workflow, Assumptions and Success Criteria follow; Implementation Order is removed because all of it was delivered. Version bumped to 0.8. | This repository's specs now cover only behaviour the CLI's code produces; templates, ai-process and skills are text that changes through direct pull requests (`AGENTS.md`, Change Paths). | None |
| 2026-11-29 | spec-truth reconciliation — PASS | MVP exit: every named Verification test exists and the full suite passes on dev-agent 88a20c06; interface contracts and inspections hold | none |
| 2026-12-02 | Added REQ-009 with AC-009.1 and AC-009.2: `spec new --bootstrap` creates the project bootstrap spec from a bundled template. Alternatives Considered, Users and Journeys and the Workflow follow: the bootstrap now has its own spec, and S-000 never has a task plan. REQ-003 stays, so tasks created from S-000 by an earlier version remain valid. Version bumped to 0.9. Decided by the product owner on 2026-12-02 from the process review (finding B3), as a direct change with no change-request. | S-000 asks technology questions and answers none, so bootstrap tasks planned from it left those choices to a Developer, with neither the product owner nor the Architect asked. | REQ-009 added; none in flight |
