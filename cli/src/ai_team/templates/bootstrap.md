---
id: "S-000"
title: "Project bootstrap"
version: "0.1"
status: draft  # draft | review | approved | superseded | withdrawn
created: YYYY-MM-DD
author: "[Author name or agent role]"
---

# Project bootstrap

<!--
The bootstrap contract. It is the same for every project and names no
technology: it states what must be true before feature work starts. The
technology answers come from the Architect's decision round on this spec, which
the product owner settles together with its approval. Adjust a requirement only
when the project guidance or the product owner says it does not apply, and say
so under Exclusions.
-->

## Purpose

This spec covers the development-infrastructure components of S-000. A project
cannot take feature work until it builds, its tests run, and the people and agents
working on it can find its rules. The bootstrap makes that true once, so that every
later spec, task and review can rely on it. Its outcome is a repository in which a
fresh checkout builds and tests with documented commands, and the project guidance
names those commands and the project's own documents.

## Users and Journeys

| Actor | Goal | Priority | Outcome | Requirements |
|---|---|---|---|---|
| Developer or agent starting a task | Build and test the project without asking how | P1 | The documented commands work on a fresh checkout | REQ-001, REQ-002, REQ-005 |
| Agent applying the project's rules | Find the architecture, the technology choices and the coding guidelines | P1 | The project guidance names each document, and each exists | REQ-003, REQ-004 |
| Product owner or newcomer | Learn what the project is | P2 | The README describes it | REQ-006 |

## Exclusions

- Solution features: they come from feature specs, never from this spec.
- Technology choices: the Architect proposes them in the decision round and the
  product owner settles them with this spec's approval; this spec names none.
- Decisions S-000 marks `(Later)`, and infrastructure components S-000 marks
  `In MVP: no` while the project is in the MVP phase: each is decided by the spec
  that first needs it.

## Alternatives Considered

None. The bootstrap contract is fixed by the framework, so that agents can rely on
the same guarantees in every project.

## Interfaces

**Exposed — project guidance (REQ-003).** The root project guidance file is what every
agent reads first. After the bootstrap it names the build, test, lint and run
commands, and the location of the architecture document, the technology document and
the coding guidelines.

**Exposed — baseline test setting (REQ-002).** `[test] baseline` in `.ai-team.toml`
holds the command that runs the whole test suite.

**Consumed — S-000.** The components, the development-infrastructure decisions and,
in the MVP phase, the MVP scope.

## Workflow

```
S-000 approved
  ↓
This spec is created from the framework's template
  ↓
Architect: consistency review, then the decision round — one proposed answer, one
alternative and the reason for each S-000 "Decisions needed" question not marked (Later)
  ↓
★ Product owner: picks an option, states a constraint or leaves it to the Architect,
  for each decision, and approves this spec (Gate 1)
  ↓
Architect records the answers in the technology and architecture documents and ADRs
  ↓
Task breakdown, Gate 2, and the work loop, as for any spec
```

Boundary path: in a project with existing code, each requirement is checked first,
and tasks are planned only for what is not yet true. Failure path: a requirement that
cannot be met as written (for example a project with nothing to build) is settled
with the product owner before approval and recorded under Exclusions.

## Behavioral Requirements

### REQ-001 — A fresh checkout builds

A fresh checkout of the integration branch SHALL build with one command that the
project guidance names, in the environment the project documents. A project with no
build step SHALL say so in the project guidance instead.

#### AC-001.1 — Build from a fresh checkout

- **Given:** a fresh checkout of the integration branch in the documented environment
- **When:** the build command the project guidance names is run
- **Then:** it exits successfully, or the guidance states that the project has no
  build step

**Verification:** Demonstration: run the documented build command on a fresh checkout
and observe a successful exit.

### REQ-002 — The tests run and pass

The project SHALL have one command that runs its whole automated test suite. The
command SHALL pass on a fresh checkout, run at least one test, and be recorded as
`[test] baseline` in `.ai-team.toml` and in the project guidance. The run SHALL
fail, not wait, when it passes a global time limit, so a hung test is a failure.

#### AC-002.1 — Baseline test command

- **Given:** a fresh checkout of the integration branch in the documented environment
- **When:** the command recorded as `[test] baseline` is run
- **Then:** it exits successfully and reports at least one executed test

**Verification:** Demonstration: run the recorded baseline command on a fresh checkout
and observe a passing run with at least one test.

#### AC-002.2 — A hung test fails the run

- **Given:** the test configuration the baseline command uses
- **When:** it is read
- **Then:** it sets a global time limit for the run, after which the run fails

**Verification:** Inspection of the test configuration.

### REQ-003 — The project guidance names the commands and the documents

The root project guidance SHALL name the build, test, lint and run commands, the
location of the architecture document, the technology document and the coding
guidelines, and the rules common to every role. It SHALL name the project's test
sets: the regression suite, and any of the project's own tests kept outside the
work loop (performance, stress and others), with the command for each, when each
runs, and where the shared test support (setup, waiting, cleanup) lives. A project
with only the regression suite says so in one line.

#### AC-003.1 — Guidance is complete

- **Given:** the root project guidance file
- **When:** it is read
- **Then:** it names each of the four commands, or states that one does not apply, the
  location of each of the three documents, and the test sets with the command and
  the moment each runs, and the location of the shared test support

**Verification:** Inspection of the root project guidance file.

### REQ-004 — The project documents exist

The architecture document (the design of the solution components), the technology
document (the recorded answer to every decision settled in the decision round) and
the coding guidelines SHALL exist at the locations the project guidance names.

#### AC-004.1 — Documents exist and hold the decisions

- **Given:** the locations the project guidance names
- **When:** the three documents are read
- **Then:** each exists, and the technology document records an answer for every S-000
  decision that is not marked `(Later)`

**Verification:** Inspection of the three documents against S-000's decisions.

### REQ-005 — The environment is reproducible

The project SHALL record how its development environment is set up (the environment
manager or container, and the environment variables and settings it needs), and
access to the remote repository SHALL be confirmed.

#### AC-005.1 — Environment set up from the record

- **Given:** a machine with only the documented prerequisites
- **When:** the recorded setup steps are followed
- **Then:** the build and test commands of REQ-001 and REQ-002 run, and the remote
  repository can be reached

**Verification:** Demonstration: follow the recorded setup steps and run both commands.

### REQ-006 — The README describes the project

The README SHALL describe what the project is for and who it serves, written from
S-000.

#### AC-006.1 — README description

- **Given:** the README and S-000
- **When:** both are read
- **Then:** the README's description agrees with S-000's purpose and users

**Verification:** Inspection of the README against S-000.

## Quality Requirements

None. The bootstrap sets no performance, security or accessibility target; a feature
spec states those when a feature needs them.

## Configuration Requirements

- **`[test] baseline`** in `.ai-team.toml` (REQ-002): the command that runs the whole
  test suite. When it is missing, the loops search the project guidance for a test
  command and ask the product owner if they find several.

## Assumptions and Dependencies

- **S-000 is approved.** It supplies the components and the decisions to settle.
- **The decision round is settled with this spec's approval.** The tasks build on the
  recorded answers and decide no technology themselves.

## Success Criteria

1. On a fresh checkout, the documented build and test commands pass (REQ-001, REQ-002,
   REQ-005).
2. An agent reading only the project guidance finds every command and every project
   document (REQ-003, REQ-004).
3. The README describes the project as S-000 does (REQ-006).

## Implementation Order

1. **Environment and build** — the environment record and the build command. Observable:
   AC-001.1 and AC-005.1 pass.
2. **Test harness** — the baseline test command with a first test. Depends on phase 1.
   Observable: AC-002.1 passes.
3. **Documents and guidance** — the coding guidelines, any project document still
   missing, the project guidance and the README. Observable: AC-003.1, AC-004.1 and
   AC-006.1 pass.

## Open Questions

None.

## Amendment Log
