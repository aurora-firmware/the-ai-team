# Verification Methods

This document owns the verification vocabulary: what makes a criterion verifiable, the three methods, and how to choose the check. Specs, tasks, skills, and process documents use these three methods and no others. The `new-task` skill implements them for tasks, and the other skills refer to it.

## The Methods

- **Test** — an automated check in the project's test suite that runs the product and passes or fails by assertion. Use it for behavior the product exhibits. A test is never written for the content of documentation (user docs, guides, READMEs, specs, skills, process documents, templates): documentation is verified by inspection. A test may check only structure the product's code reads or writes (frontmatter that must parse, a heading it parses, a placeholder or row it replaces), that a committed generated file equals its generator's fresh output, and a generator's behavior on fixture input; never other headings, sections, commands or text. No test only proves that something was removed.
  - **Loop test.** A test a task delivers is repeatable (below): it has no fixed sleep and asserts nothing about measured time or load. It joins the regression suite.
  - **Scope.** A test is a *unit* test (one function or module that decides), an *integration* test (two parts across one boundary, such as a store, a process or a socket) or a *journey* test (one user journey through the running product). Prove a claim at the smallest scope that can show it. Keep one journey test per journey for the wiring, with many assertions on one run. A criterion proven at one scope needs no second proof at another.
- **Inspection** — someone reads the changed artifact, checks the observation each criterion states, and records what was checked and the pass or fail result. For a task, the Developer carries out and records the inspection, and the Reviewer re-checks it. For prose, the inspection also checks that the text agrees with its references: the source spec, each accepted ADR, and S-000 when it exists. Use it for documentation, other prose, configuration, and changes that only remove something. The documentation rule does not require documentation to be part of a task, nor fix when it is inspected; that is the project's decision (for example, contrasting the text after each release).
  - **Design inspection.** Inspection also verifies a property of code that holds because of how the code is built: a write is atomic because it is a single rename, a module starts no timer, a tool runs with no prompt. The record names the files read and the property checked. Where a static check of the property is cheap (a search that fails the build, a lint rule), the task adds it.
- **Demonstration** — someone runs the product or a pipeline once, outside the test suite, and observes the outcome. The record names the command or steps and the observed result. Use it when the behavior depends on an environment the test suite cannot reproduce, such as a CI run. A task's demonstration must be observable from the branch the task is built on, for example a CI run on the pushed branch, because its record is checked before the branch is integrated. Prefer a demonstration an agent can run, for example in a container that simulates the remote environment, over a manual step for the product owner, and state in the record what the simulation does not cover. A figure measured again and again (a speed, a load limit) is not a demonstration: it belongs to the project's own tests.

## The Project's Own Tests

The project may keep tests outside the work loop: performance, stress, soak, a full browser matrix, or none.
The project's guidance says which exist, the command for each, and when each runs (with the regression suite, on a merge to `main`, at a release, or on demand); the framework decides none of this.
A spec's Verification line may name the project's own tests. Such a criterion gets no task and is not uncovered at Gate 2; nothing in the work loop runs or blocks on it.

## A Criterion That Can Be Verified

A criterion is verifiable when its check is **repeatable**: it gives the same answer on every run, whatever the machine, the load and the other tests.
A repeatable criterion states a count, an order of events, or a state the product exposes, under conditions the check itself sets.
A criterion is about the product, never about a test or a helper.

These forms fail the rule, and each has a form that passes:

| Form | Why it fails | Write instead |
|---|---|---|
| A duration ("within N seconds") | Depends on the machine and the load | A period the product keeps and can be started with, tested on a clock the test moves; an order of events; a speed budget, verified by the project's own tests and never in the regression suite |
| A universal ("at any point", "never", "every") | No finite test | The named points, each tested, and the mechanism that covers the rest, verified by design inspection |
| A negative ("no call while held") | Nothing to wait for | A positive state: "parked with no call in flight", "the count is final once settled" |
| A fact about the host (every process, a given port) | Depends on what else runs there | A rule over an input the test supplies, and one integration case with the real thing |
| What a model decides | The test replays its own script | What the product offers and enforces; the rest is a trial, not a test |
| A rule about the tests | Not product behavior | The project's test guidelines |

## Choosing the Check

Choose by the kind of claim, and take the smallest check that proves it:

| The claim | The check |
|---|---|
| A property of how the code is built (atomic write, no timer, no prompt) | Design inspection, with a static check where one is cheap |
| A rule or a decision, with its boundary and rejection cases | Unit test on the function that decides |
| Two parts work together across one boundary | Integration test, one per mechanism |
| A user journey completes | One journey test per journey, with many assertions on one run |
| Behavior that needs a real environment, shown once | Demonstration |
| A speed, a load limit, or anything that measures real time | The project's own tests |

What a check needs the product to expose (a clock the test moves, a start value for a period, a state to wait on, a named checkpoint) is a reason for a seam ([the Architect designs for change](../processes/product_phases.md#the-architect-designs-for-change)). The Architect confirms each criterion's method and scope, and records what the product must expose, in Feature Architecture.

## One Method Per Criterion

Each criterion of a task takes the method its source criterion names. A task that cites the spec's criteria instead of restating them records their methods in the same way, naming each criterion by its identifier. A task may cover criteria with different methods, such as a behavior and its documentation: its Verification then records each. A requirement that needs two methods (named points tested, the mechanism between them inspected) has one scenario per method. When the source is a change-request or S-000, which have no acceptance criteria, the Planner applies the same rule: a test for product behavior that is added or changed, an inspection for prose, configuration, or a change that only removes something, and a demonstration for behavior that depends on the environment.
The Developer may prove a criterion at a smaller scope than planned, and records it in the Work Log. A change of method goes to the Architect.
Whatever the method, the project's full test suite, when the project documents one, still runs as a regression check.
