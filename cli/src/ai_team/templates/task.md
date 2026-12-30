---
id: "T-000"
title: "[Task Title]"
status: pending  # planned | pending | in-progress | blocked | completed | cancelled
priority: medium  # critical | high | medium | low
assigned-role: "[agent role or unassigned]"
created: YYYY-MM-DD
---

# [Task Title]

## Description

What needs to be done and why.
Include enough context that an agent can start working without asking questions.

## Source Requirements

<!-- Cite the feature spec ID, REQ identifiers, and AC scenarios this task
  implements or verifies. For a change-request or S-000, cite its relevant
  sections; do not invent feature requirement identifiers for those artifacts. -->

Name the source requirements and acceptance scenarios this task covers.

## Acceptance Criteria

<!-- When the criteria are exactly acceptance criteria of the spec, cite them
  instead of restating them, with this one line:
    The acceptance criteria of S-NNN cited under Source Requirements, as the spec states them.

EARS pattern reference. Every criterion written here must match one pattern:
  1. Ubiquitous            — The system shall [outcome]
  2. Event-driven          — WHEN [trigger] THE SYSTEM SHALL [outcome]
  3. Unwanted-behaviour    — IF [fault] THEN THE SYSTEM SHALL [outcome]
  4. State-driven          — WHILE [state] THE SYSTEM SHALL [outcome]
  5. Optional              — WHERE [feature included] THE SYSTEM SHALL [outcome]
  Patterns 1 and 4 need a named state the test can set or wait on: "shall
  always" or "while" over an unnamed moment cannot be tested. A criterion
  states a count, an order of events or a state, never a duration, and is
  about the product, never about a test or a helper.

Examples:
  AC-1: WHEN the user submits valid credentials THE SYSTEM SHALL
        redirect to /dashboard before it shows any other page.
  AC-2: IF the password is incorrect THEN THE SYSTEM SHALL return 401
        and display "Invalid credentials".
  AC-3: The system shall log every authentication attempt with user id
        and outcome.
-->

AC-1: ...
AC-2: ...
AC-3: ...

## Dependencies

- `T-XXX` — brief description of what must be completed first
- None (if no dependencies)

## Interfaces

<!-- Name each interface that crosses a task boundary, exactly as it will appear
in code. A name consumed here must be produced by a task listed under
Dependencies, or already exist. Names used only inside the task are not listed;
a plan of one task has "none" for both. -->

- **Consumes:** `name(signature)` from `T-XXX`, or "none"
- **Produces:** `name(signature)` this task adds or changes, or "none"

## Files to Touch

<!-- Optional. List a file when another task of the plan also changes it, when
the plan requires it (a generated file to regenerate), or when it is not obvious
from the spec and the architecture documents. Otherwise write:
Not listed: the Developer decides. -->

- `path/to/file-a.ext` — what changes are needed
- `path/to/file-b.ext` — what changes are needed

## Verification

<!-- Run context: each line runs from the repository root in a fresh shell,
independently of the other lines; a line that needs another directory changes
into it on that line (`cd <dir> && <command>`).
Method, per criterion (chosen during planning; see the new-task skill's
Verification Methods): criteria verified by test keep the command block and name
the scope (unit, integration or journey). Criteria verified by inspection add an
`Inspection:` line, one bullet per acceptance criterion to check, and one per
reference: the source spec, each accepted ADR it must agree with, and S-000 when
it exists. Criteria verified by demonstration add a `Demonstration:` line, the
command or steps, and the expected observation. A task with no test replaces the
command block. Every task also lists the project's full test suite command, when
the project documents one. A task that cites the spec's criteria writes
`Per the spec: each cited criterion by the method its Verification line names.`
and keeps the command block for the full test suite command. -->

```bash
# Command(s) to verify the task is complete
```

## Work Log

<!-- Mandatory. Append one entry per session boundary. Format:
### Session N — YYYY-MM-DD
Free-prose body: what was done this session, what was tried and
rejected, decisions made, what remains for next session.

Start every session by reading the entries below.
The final entry serves as the handoff to the reviewer. -->

## Review

<!-- Reviewer: append verdict here after each review cycle.

### Review Verdict — YYYY-MM-DD
PASS | FAIL | ESCALATE
Reviewed through: <HEAD sha>

- Every finding of the work item, numbered F1, F2, ... across cycles: location,
  the claim or rule it is measured against, what is wrong and why (never a fix),
  and its status: Open, Fixed (confirmed), or Accepted.
- For PASS: brief confirmation that both stages passed; every finding is closed.
- For ESCALATE: design issue and why normal Developer fixes cannot resolve it.
-->
