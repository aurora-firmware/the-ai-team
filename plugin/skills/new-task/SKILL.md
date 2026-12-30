---
name: new-task
description: Create a new task via the ai-team CLI. Use when a task file must be created, such as during spec breakdown or for a follow-up task.
argument-hint: "[optional: task title]"
allowed-tools: Read, Write, Edit, Bash
---

# New Task

Create one task file and fill every section of it.
This skill owns the shape of a single task: its fields, the Verification Methods and the Task Quality Rules.
Plan-level rules (coverage, dependency ordering, file conflicts across tasks) belong to `spec-breakdown`, and Gate 2 to `spec-breakdown-review`.

## Input Requirements

Argument: `$ARGUMENTS`

- `title` — required
- `priority` — required: `critical`, `high`, `medium` or `low`
- `description` — the Description section
- `source-requirements` — the source spec ID, REQ identifiers and AC scenarios; for a change-request, its sections
- `acceptance-criteria` — the EARS criteria, replacing the `AC-*` placeholders; or, for a task whose criteria are the spec's own, the citing line (Task Quality Rules, Cited or written)
- `dependencies` — task IDs that must complete first, each with what it provides, or `None`
- `interfaces` — the **Consumes** and **Produces** names that cross a task boundary, or `none` for each
- `files-to-touch` — optional; the files the plan needs named, each with the change it needs (Task Quality Rules, Files only where needed)
- `verification` — the content for the method chosen (see Verification Methods)
- `assigned-role` — optional; defaults to `unassigned`
- `tier` — optional; the model tier the Developer runs on: `cheap`, `standard` or `top` (Task Quality Rules, Sized). Defaults to `standard`
- `spec` — optional; the ID of the spec or change-request whose requirements the task implements
- `plan` — optional; the ID of the spec or change-request whose breakdown introduces the task, which can differ from `spec` when the task implements an amendment to another spec
- `status` — `planned` for a task created during spec breakdown (the caller passes its `plan`): the task stays out of the loops until its plan passes Gate 2. `pending` for every other task, which is exempt from Gate 2: a task created outside a breakdown, or a follow-up task routed by spec-truth reconciliation

Every input except `files-to-touch`, `assigned-role`, `tier`, `spec`, `plan` and `status` is needed before the task can leave this skill.
A calling skill provides them all in the invocation text, and this skill uses them without follow-up questions.
When the product owner invokes it directly, ask only for the missing values.

## Procedure

1. Resolve the inputs. When the argument is the only input, it is the title.
2. Run `ai-team task new "<title>" --priority <priority> --status <status> [--tier <tier>] [--assigned-role <role>] [--spec <spec>] [--plan <plan>] [--depends-on <task-id>]... --json`, with one `--depends-on` for each task that must be completed first, and capture `id` and `path` from the JSON response.
   The task file is in the local tracker, outside version control: never commit it.
3. Replace the template text of each section with its input: Description, Source Requirements, Acceptance Criteria, Dependencies, Interfaces, Files to Touch and Verification. For Verification, keep the template comment and replace the command block, as the method requires.
   With no `files-to-touch` input, write `Not listed: the Developer decides.` under Files to Touch.
   Delete the Source Requirements, Acceptance Criteria and Interfaces template comments once those sections are filled; keep the Verification, Work Log and Review comments.
   Pass `--tier` only when the tier is not `standard`: the loop reads the field when it dispatches the Developer, and takes `standard` when it is absent.
4. Check the filled task against the Task Quality Rules. Fix what fails, or, when an input is the cause, return it to the caller naming the rule.
5. Confirm creation with the `id` and `path` from the CLI.

## Verification Methods

This section is the delivered owner of the verification rules: what makes a criterion verifiable, the three methods, test scope, and how to choose the check. The other skills point here.
Each acceptance criterion of a task is verified by one method. `spec-breakdown` chooses it; this skill records it in the Verification section.

### A criterion that can be verified

A criterion is verifiable when its check is **repeatable**: it gives the same answer on every run, whatever the machine, the load and the other tests.
A repeatable criterion states a count, an order of events, or a state the product exposes, under conditions the check itself sets.
A criterion is about the product, never about a test or a helper.

| Form | Why it fails | Write instead |
|---|---|---|
| A duration ("within N seconds") | Depends on the machine and the load | A period the product keeps and can be started with, tested on a clock the test moves; an order of events; a speed budget, verified by the project's own tests and never in the regression suite |
| A universal ("at any point", "never", "every") | No finite test | The named points, each tested, and the mechanism that covers the rest, verified by design inspection |
| A negative ("no call while held") | Nothing to wait for | A positive state: "parked with no call in flight", "the count is final once settled" |
| A fact about the host (every process, a given port) | Depends on what else runs there | A rule over an input the test supplies, and one integration case with the real thing |
| What a model decides | The test replays its own script | What the product offers and enforces; the rest is a trial, not a test |
| A rule about the tests | Not product behavior | The project's test guidelines |

### The methods


- **Test** — an automated check in the project's test suite that runs the product and passes or fails by assertion, for behavior the product exhibits. A test is never written for the content of documentation (user docs, guides, READMEs, specs, skills, process documents, templates): documentation is verified by inspection. A test may check only structure the product's code reads or writes (frontmatter that must parse, a heading it parses, a placeholder or row it replaces), that a committed generated file equals its generator's fresh output, and a generator's behavior on fixture input; never other headings, sections, commands or text. No test only proves that something was removed (such as "command is not registered").
  A test a task delivers is a **loop test**: repeatable, with no fixed sleep and no assertion on measured time or load. It joins the regression suite.
  Its **scope** is *unit* (one function or module that decides), *integration* (two parts across one boundary, such as a store, a process or a socket) or *journey* (one user journey through the running product). Prove a claim at the smallest scope that can show it; keep one journey test per journey for the wiring, with many assertions on one run; a criterion proven at one scope needs no second proof at another.
  The Verification section names the scope and holds the command(s); the test files are listed in Files to Touch when the task lists files.
- **Inspection** — someone reads the changed artifact, checks the observation each acceptance criterion states, and records what was checked and the result; for prose, also that the text agrees with its references. The Developer carries it out and records it, and the Reviewer re-checks it. It is used for documentation, other prose, configuration, and changes that only remove something. The documentation rule does not require documentation to be part of a task, nor fix when it is inspected; that is the project's decision.
  A **design inspection** verifies a property of code that holds because of how the code is built: a write is atomic because it is a single rename, a module starts no timer, a tool runs with no prompt. Its record names the files read and the property checked; where a static check of the property is cheap (a search that fails the build, a lint rule), the task adds it.
  The Verification section holds the line `Inspection:`, one bullet per acceptance criterion to check, and one bullet per reference: the source spec, each accepted ADR the text must agree with, and S-000 when it exists.
- **Demonstration** — someone runs the product or a pipeline once, outside the test suite, and observes the outcome. It is used when the behavior depends on an environment the test suite cannot reproduce, such as a CI run, and must be observable from the task branch, because its record is checked before integration. Prefer a demonstration an agent can run, for example in a container that simulates the remote environment, over a manual step for the product owner, and state in the record what the simulation does not cover. A figure measured again and again (a speed, a load limit) is not a demonstration: it belongs to the project's own tests.
  The Verification section holds the line `Demonstration:`, the command or steps to run, and the expected observation.

A task has inspected or demonstrated criteria when its Verification section holds an `Inspection:` or `Demonstration:` line. The template's comment may precede that line, so detect the line, not the first line of the section.
A task whose criteria name different methods holds a part for each: the test command block, then the `Inspection:` list, then the `Demonstration:`.
Every task also runs the project's full test suite as a regression check when the project documents one; a task with no test of its own lists that command under its method's bullets.
A task that cites the spec's criteria (Task Quality Rules, Cited or written) states `Per the spec: each cited criterion by the method its Verification line names.` in place of the per-criterion parts, with the commands that run the tests it will add when they are known, and the full-suite command.

**The project's own tests.** The project may keep tests outside the work loop (performance, stress, soak and others); its guidance says which exist, the command for each and when each runs. A spec criterion whose Verification names the project's own tests gets no task, and is not uncovered.

**Choosing the check.** Choose by the kind of claim, and take the smallest check that proves it:

| The claim | The check |
|---|---|
| A property of how the code is built (atomic write, no timer, no prompt) | Design inspection, with a static check where one is cheap |
| A rule or a decision, with its boundary and rejection cases | Unit test on the function that decides |
| Two parts work together across one boundary | Integration test, one per mechanism |
| A user journey completes | One journey test per journey, with many assertions on one run |
| Behavior that needs a real environment, shown once | Demonstration |
| A speed, a load limit, or anything that measures real time | The project's own tests |

What a check needs the product to expose (a clock the test moves, a start value for a period, a state to wait on, a named checkpoint) is a reason for a seam, which Feature Architecture records.

**Choosing the method.** Each criterion of a task has the method its source acceptance criterion names. A task may cover criteria with different methods, such as a behavior and its documentation: its Verification section then holds a part for each. A requirement that needs two methods has one scenario per method. The Developer may prove a criterion at a smaller scope than planned and records it in the Work Log; a change of method goes to the Architect. For a change-request, which has no acceptance criteria: a test for product behavior that is added or changed, an inspection for prose, configuration or a change that only removes something, and a demonstration for behavior that depends on the environment.

**Run context.** Each Verification line runs from the repository root in a fresh shell, independently of the other lines. A line that needs another directory changes into it on that line: `cd <dir> && <command>`.

## Task Quality Rules

Every task file this skill produces is:

- **Atomic** — one outcome, which may be as large as the whole spec or change-request. Two outcomes that have nothing to do with each other are two tasks.
- **Sized** — whoever creates the task decides its size and its `tier` together, by their own judgement; in a breakdown that is the Planner. Nothing but the one outcome limits the size: no count of files, criteria, lines, sessions or review passes. A task may be the whole spec or change-request, one vertical slice, or smaller. Reasons to split a draft, to weigh and not to apply mechanically: its parts could be integrated one without the other, the product owner asked for a checkpoint between them, or a part is mechanical work that suits a cheaper tier. The `tier` is `cheap` for mechanical, fully specified work, `standard` by default, and `top` for a task that is large or needs design judgement within what the architecture decided.
- **Verifiable** — its Verification section proves every criterion by its method: a test command, an `Inspection:` list, or a `Demonstration:` with steps and the expected observation; for cited criteria, the line that points to the spec's methods.
- **Self-contained** — the Description gives an agent enough context to start without questions, naming every prior decision and convention it depends on that the spec and the architecture documents do not already state. It repeats nothing they state.
- **Source-traceable** — Source Requirements cites the source spec ID, REQ identifiers and AC scenarios implemented or verified; for a change-request, its sections, never invented identifiers. Approved behavior is preserved in the derived criteria.
- **About the product** — every acceptance criterion states what the product does, never what a test or a test helper does. A task's criteria are the spec's criteria it covers, not new copies of them.
- **Cited or written** — when the task's criteria are exactly acceptance criteria of its spec, Acceptance Criteria holds one line, `The acceptance criteria of <spec-id> cited under Source Requirements, as the spec states them.`, and Source Requirements lists them (or says `every requirement of <spec-id> that is not deferred`). Write criteria out only when the source has none (a change-request, a chore) or the task covers part of one.
- **EARS-compliant** — every acceptance criterion written in the task matches one of the five EARS patterns in the template, and is repeatable, as A criterion that can be verified describes ("works well under load" and "within 2 seconds" are not). A criterion that resists EARS usually means the task is not atomic.
- **Dependency-honest** — a task that reads or modifies something another pending task creates lists that task under `Dependencies` and was created with `--depends-on` for it. The loop reads the `depends-on` field, never the section.
- **Interface-explicit** — `Interfaces` names, exactly as they will appear in code, each type, function or file the task **Consumes** from another task (with the task that produces it) and each it **Produces** for another task, copied from the producing task (a task consuming `clearFullLayers()` from one that produces `clearLayers()` fails). Names used only inside the task are the Developer's to choose and are not listed. `none` when there are none, as in a plan of one task; never empty.
- **Files only where needed** — Files to Touch names a file when two tasks of the plan both change it, when a rule of the plan requires it (a generated file to regenerate, the command reference), or when the file is not obvious from the spec and the architecture documents. Otherwise it says `Not listed: the Developer decides.`
- **No placeholders** — no `TBD`, `TODO`, "implement later" or "fill in details"; no "add appropriate error handling", "add validation" or "handle edge cases" without saying what; no "write tests for the above" without naming the behavior; no "similar to Task N" in place of the content; no reference to a type, function or method that no task defines.
