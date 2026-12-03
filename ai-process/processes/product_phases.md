# Product Phases

A project moves through two phases.
The phase decides how much a spec settles before it is approved, what the Architect optimises for, and what each release sign-off checks.
This document owns the phase rules; the workflow, the gates and the role procedures apply them.

## The Two Phases

| Phase | Product version | Focus |
|---|---|---|
| **MVP** | No release yet, or the latest release is `0.x.y` | Reach a minimum viable product that runs: build the MVP use cases S-000 names in small increments, each one running end to end, and keep what is likely to change easy to change |
| **Evolution** | The latest release is `1.0.0` or later | Rework existing implementations, fix bugs, and steer the features with the product running in the hands of its users |

## How the Phase Is Known

The phase comes from the product version, never from a separate setting.
The product version is the latest release tag on the release branch (`main` by default; see the [git conventions](../guidelines/git_conventions.md#branch-model)).
The tag format is `vX.Y.Z` unless the project guidance names another.
A project with no release tag is in the MVP phase.

Only the product owner tags a release, at [Gate 5](quality_gates.md#gate-5-release-sign-off).
The `1.0.0` tag is the product owner's statement that the MVP is ready, and it may be set only after the [MVP exit criteria](quality_gates.md#mvp-exit-criteria) pass.
After it the project is in the Evolution phase for good.

The Planner and the Architect read the phase at session start, together with S-000.

## Increments

Work reaches the product owner in increments.
An increment is the work integrated between two release sign-offs: one or more specs, spec amendments and change-requests, their tasks, and the bugs fixed meanwhile.
Each increment ends with the product running, the product owner seeing it work (Gate 5), and a release tag.

- **Small specs, deferred detail.** A spec states in full only the requirements the next increment builds, and records the rest as [deferred requirements](#deferred-requirements).
- **Walking skeleton first.** In the MVP phase the first increment is the thinnest path through the MVP components that lets a user complete one MVP use case end to end. Later increments widen and deepen that path.
- **Vertical slices.** A task plan builds working paths through the components, not one component layer after another, so the product can be run as soon as the plan completes.
- **Feedback.** What the product owner learns at an increment's sign-off becomes the next increment's input: filled deferred requirements, new specs, change-requests, bugs and tasks.

## Deferred Requirements

A spec may record a requirement as **deferred**: a decided intent that is not specified or built yet.
A deferred requirement carries a one-line intent and no acceptance criteria; its detail is TBD.
It is not a `[TODO]`: a `[TODO]` is an open question that blocks approval, while a deferred requirement is the product owner's decision to specify that part later.
`guides/spec_authoring_guide.md` owns how a deferred requirement is written.

- A spec with deferred requirements is approved at Gate 1 like any spec. Gate 1 and Gate 2 apply to its specified requirements only; a deferred requirement gets no task.
- No specified requirement may depend on the behaviour of a deferred one.
- TBD never reaches a task: Gate 2 still rejects any task with placeholder text.
- **Filling a deferred requirement** is a spec amendment, marked pending until it is approved ([Amending an Approved Spec](../guidelines/git_conventions.md#amending-an-approved-spec)). It goes through the Architect's consistency review and is approved by the product owner at Gate 1, as any spec is. Its tasks then pass Gate 2. It needs no change-request: it adds scope the spec already announced and changes nothing built.
- A deferred requirement may also be retired, with the product owner's approval, as an amendment that records why.

Deferred requirements are allowed in both phases; the MVP phase relies on them most.
Every status report lists the open deferred requirements, so none is forgotten.

## The MVP Phase

### S-000 Decides the MVP Scope

S-000 marks each use case `MVP` or `Later`, and each component as needed by the MVP or not ([system overview spec](../guidelines/system_overview_spec.md)).
The MVP scope is a product decision about what the first usable release does; it is not an implementation order.
Feature specs in the MVP phase cover MVP use cases.
A spec for a `Later` use case waits for the Evolution phase unless the product owner moves the use case into the MVP scope, which is an S-000 amendment approved at Gate 1.

The decision round of the project bootstrap answers only the Decisions needed questions the MVP needs; S-000 marks the others `Later`, and they are answered when a later spec first needs them.

### The Architect Designs for Change

In the MVP phase, Feature Architecture adds a volatility analysis.
The aim is that the parts most likely to change after the MVP can be reworked without reworking what depends on them.

1. **Rate each need stable or volatile.** A need is volatile when a recorded reason says it is likely to change: a deferred requirement or a `Later` use case will extend it; it rests on an open question or an unconfirmed assumption; it depends on an external system or service; its technology was chosen without evidence that it meets the requirements; or the product owner says the area is uncertain.
2. **Put each volatile need behind a seam.** A seam is a named interface between the volatile part and the rest of the software. The architecture documents record each seam: what sits behind it, the reason it is expected to change, and what may depend on it. Code outside a seam depends on its interface, never on what sits behind it.
3. **Defer what the MVP does not need.** A technology or design decision no MVP requirement needs is deferred to the point where a requirement first needs it. The architecture documents record each deferred decision, the seam that keeps it open, and what will force it. A deferred decision is never left to the Developer: a task that relies on it fails Gate 2.
4. **Mark durable decisions provisional.** An ADR accepted in the MVP phase records that it is provisional, so the MVP exit confirms or supersedes it.

A seam needs a recorded reason: volatility, or what a criterion's check needs the product to expose (a clock the test moves, a start value for a period, a state to wait on, a named checkpoint).
The testability reason applies in both phases ([choosing the check](../guidelines/verification_methods.md#choosing-the-check)).
A stable need gets the simplest design that meets its requirements: an interface added only in case something changes is speculative design, and the Architect does not add it.

### Changing What Was Built

A change to an approved requirement that is already built goes through a change-request, as in any phase.
In the MVP phase a change-request may change an interface freely: there are no users to keep compatible, so it needs no migration and no deprecation.

## The Evolution Phase

The process runs as the [workflow overview](workflow_overview.md) describes, with these differences from the MVP phase:

- **Compatibility.** A change-request or spec that changes an interface users or external systems rely on records how existing users are kept working: a deprecation period, a migration, or a new major version. The product owner approves that choice with the change-request or at Gate 1.
- **Scope.** Specs may cover any use case. The `MVP` and `Later` marks in S-000 remain as the record of what the MVP contained; an S-000 written in this phase has none.
- **Architecture.** The volatility analysis is optional; a seam for what a check needs the product to expose is still recorded. When a seam proves wrong or a deferred decision is forced, the Architect records the new decision as usual, and the rework is planned as tasks.
- **Rework.** Reworking an existing implementation without changing its behaviour is planned as tasks, either from a spec or change-request or as tasks created outside a breakdown.
