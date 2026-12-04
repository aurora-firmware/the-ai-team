---
name: feature-architecture
description: Decide how a spec or change-request is built — technology, protocol stacks and implementation design — and record it in the architecture documents and ADRs. Use in the Architect's pass before Gate 1, right after architecture-consistency-review passes on a TODO-free feature spec or change-request, or when task breakdown finds approved work with no feature architecture.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, Skill(new-adr), Skill(git-conventions)
effort: high
---

# Feature Architecture

**Ownership boundary:** this skill owns the *how* of one spec or change-request: the technology, protocol stacks and implementation design it is built with. The spec owns the *what* (behaviour, requirements, interfaces) and is never edited here. Task decomposition is `spec-breakdown`'s.

The Architect runs this skill in the same session as `architecture-consistency-review`, right after that review returns `PASS`, before the product owner approves the work at Gate 1. The product owner then approves work that is consistent and has a recorded how, and nothing is reviewed again after the approval.
It also runs at the start of `spec-breakdown` for approved work that has no feature architecture yet.

## Input Requirements

- **The work** — the path and ID of the TODO-free feature spec or change-request.
- **Architecture documents** — the documents the project guidance names for architecture (the design of the solution components) and technology (the technology answers).
- **Decision records** — all ADRs in `AI_TEAM_PROJECT_DIR/decisions/`; `accepted` ones are binding.
- **Coding guidelines** — the coding guidelines the project guidance names, and the project `AGENTS.md`.
- **S-000** — when it exists and is approved.
- **The product phase** — `phase` in `ai-team status --json` (`mvp` or `evolution`; `product_version` is the release tag it comes from).

Return `BLOCKED`, deciding and committing nothing, when:

- the work is not given, or the work still has a product-owner-answerable `[TODO]`;
- the work is S-000, which is a reference and has no feature architecture.

## Procedure

### Step 1: Read the Work and the Architecture

Check out `AI_TEAM_INTEGRATION_BRANCH`, following the before-point Hygiene Check in `git-conventions`.
Read the spec or change-request, S-000, the architecture documents, every accepted ADR, and the coding guidelines. Read the project structure where the existing code shows how a component is built today.

If the architecture documents do not exist, create them at the location the project guidance names, or at the default location (`docs/development/architecture.md` and `docs/development/tech_stack.md`). For the bootstrap spec this is expected: its decision round writes them first. For any other work, say so under `Obstacles Encountered`: the project was not bootstrapped.

### Step 2: List What the Work Needs

Go through the requirements, interfaces, quality requirements and configuration requirements, and list each thing the work needs from the architecture. A deferred requirement adds no need of its own; it is an input to Step 3a. Add each Open Questions entry owned by the Architect: it is a need to decide, and the preference it names is weighed in Step 4, not taken as decided.

- the components that carry it, and how they connect;
- the technology each component uses: language, framework, libraries;
- protocols and formats between internal components;
- where and how data is stored;
- how a quality requirement (performance, security, reliability) is met.

A technology or format the spec fixes as an interface (Contract material that users or external systems see) is a given here, not a decision.

### Step 3: Classify Each Need

- **Covered** — an architecture document or an accepted ADR already decides it, and the decision meets the spec.
- **Gap** — nothing decides it yet.
- **Conflict** — an existing decision cannot meet a requirement of the work.

### Step 3a: Rate Volatility (MVP Phase)

In the MVP phase, rate each need stable or volatile; in the Evolution phase this step is optional.

- **Volatile** needs have a recorded reason to expect change: a deferred requirement or a `Later` use case of S-000 will extend it; it rests on an open question or an unconfirmed assumption; it depends on an external system or service; its technology was chosen without evidence that it meets the requirements; or the product owner says the area is uncertain.
- **Seams.** Put each volatile need behind a seam: a named interface between the volatile part and the rest of the software. Step 5 records each seam with what sits behind it, the reason it is expected to change, and what may depend on it.
- **Deferred decisions.** A technology or design decision no requirement of this work needs is deferred to the work that first needs it. Step 5 records it with the seam that keeps it open and what will force it. A deferred decision is never left to the Developer.
- **No speculative seams.** A stable need gets the simplest design that meets its requirements. Add no interface without a recorded reason: volatility, or what a check needs the product to expose (Step 3b).

### Step 3b: Confirm How Each Criterion Is Checked

In both phases, for each acceptance scenario of the work, confirm its method and, for a test, its scope (unit, integration or journey), choosing the smallest check that proves the claim, as `new-task`'s Verification Methods describe.
Record what the product must expose for the check: a clock the test moves, a start value for a period, a state to wait on, a named checkpoint. Each is a seam with a testability reason; Step 5 records it like any seam.
A criterion that is not repeatable as worded, or whose method does not fit its claim, is a Spec finding for the Planner.

### Step 4: Decide the Gaps and Conflicts

For each gap, choose the option that meets the work's requirements and fits the existing architecture and coding guidelines. Prefer what the project already uses; a new framework for one feature needs a reason the existing one cannot meet.

- A **durable decision** — hard to reverse, or relied on by more than this work — is recorded with `new-adr`, status `accepted`. In the MVP phase the ADR keeps the template's `**Provisional:**` line, so the MVP exit confirms or supersedes it; in the Evolution phase it drops that line. Provide `title` and as `description` the spec or change-request ID and the facts `new-adr` asks for. `new-adr` commits the ADR and runs its consistency review; list each correction that review routes to the Planner under `Spec findings`.
- A **local design choice** that only this work relies on is recorded in the architecture documents, without an ADR.

For each conflict, decide whether the existing decision changes. If it does, record the new decision with `new-adr`, `supersedes` naming the old ADR. If no decision can meet the requirement, escalate.

### Step 4a: The Bootstrap Decision Round

Only for the bootstrap spec (title "Project bootstrap"). Its technology choices belong to the product owner, who may have constraints nobody has stated yet, so they are asked before anything is recorded.

1. List every Decisions needed question of S-000's development-infrastructure components that is not marked `(Later)`, and in the MVP phase only those of components marked `In MVP: yes`. Add the choices the bootstrap contract needs that S-000 does not ask (for example the test harness, when no question covers it).
2. For each, propose one answer and one real alternative, each with a one-line reason drawn from S-000's use cases, components and stated constraints, and from the existing code in a project that has some. Prefer what the project already uses.
3. Record nothing yet. Return `Result: PASS` with `Next Owner: Product Owner` and the list under `Decisions proposed`, numbered, so the product owner can answer "1: proposed; 2: alternative; 3: must run offline; 4: your choice".
4. When resumed with the answers: a picked option is the decision; a stated constraint is applied and the decision made within it; a decision left to the Architect is made as proposed. Continue with Step 5 and record each durable decision with `new-adr`, status `accepted`, as Step 4 describes.

Never choose a bootstrap technology without this round, and never leave one to a task.

### Step 5: Update the Architecture Documents

Bring the architecture documents in line with every decision from Step 4: the component design and how components connect in the architecture document, and each technology answer, with its ADR ID when there is one, in the technology document. Record each seam and each deferred decision from Step 3a, each testability seam from Step 3b, and the method and scope confirmed for each criterion. Describe the design; do not write task lists or file-by-file plans.

A spec or change-request that makes a technology choice or records implementation design is reported under `Spec findings` for the Planner; the decision is still made here.
Before Gate 1, a requirement that no technology or design can meet is also a Spec finding: the Planner takes it to the product owner while the spec is still being shaped, and no escalation is needed.

### Step 6: Commit

Commit the architecture-document changes on `AI_TEAM_INTEGRATION_BRANCH`, following `git-conventions` (`docs(architecture): add <id> feature architecture`). Before Gate 1 the work is not approved yet: name its ID in the heading of each section written for it, so the section can be found and removed if the work is withdrawn. When nothing changed, commit nothing and say so in the output.

## Escalation

The Architect is the escalation target, so this escalation goes to the product owner.
Return `ESCALATE` on first detection, without retrying, only for work that is already approved (a run from `spec-breakdown`), or when another approved spec would have to change:

- no technology or design can meet a requirement, and meeting it needs the approved spec or change-request to change;
- a decision would change approved behaviour or interfaces;
- a conflict needs an accepted ADR superseded, and the new ADR's consistency review finds that another approved spec would become untrue.

Every other decision is the Architect's, including one that brings a cost or an external service; record that consequence in the ADR.

Append the Escalation Request block (`role-report`) and the Product Owner Escalation Report in the format `escalation-review` owns.

Fill the escalation request's four fields (`role-report`) for this trigger: **Problem** — the need that cannot be met; **Attempted** — the options considered and why each fails; **Failed because** — why no option meets the approved work; **Question** — the specific decision the product owner must make.

## Output Format

The verdict goes in `Result:`. Next Owner is `Planner` for `PASS` and `BLOCKED`, and `Product Owner` for `ESCALATE` and for a bootstrap decision round that waits for answers (Step 4a).

| Result | When |
|---|---|
| `PASS` | Every need is covered or decided |
| `ESCALATE` | A need must go to the product owner (Escalation) |
| `BLOCKED` | An input is missing, or the work is S-000 |

```text
Work: <spec or change-request ID and path>
Architecture documents: <paths read and updated>

Covered:
- <need>: <architecture document section or ADR ID>

Decided:
- <need>: <decision> (<ADR ID and its consistency-review verdict, or architecture document section>)

Seams and deferred decisions:
- <seam or deferred decision>: <volatility or testability reason> (<architecture document section>); or "none"

Checks confirmed:
- <AC identifier>: <method and scope>; <what the product exposes for it, or "nothing">

Decisions proposed (bootstrap decision round only, before the answers):
- <n>. <question>: <proposed answer> — <reason>; alternative: <answer> — <reason>

Spec findings:
- <statement in the spec that makes a technology choice or records implementation design, a criterion that is not repeatable or whose method does not fit its claim, or a correction an ADR's consistency review routed to the Planner; or "none">

Commit:
- <commit hashes on `AI_TEAM_INTEGRATION_BRANCH`, or "none: the existing architecture covers the work">
```

## Quality Criteria

- Every requirement, interface, quality requirement and configuration requirement of the work was checked against the architecture.
- Every need is covered, decided, or escalated; none is left for the Developer to choose.
- The architecture documents agree with every accepted ADR after the update.
- In the MVP phase, every volatile need is behind a recorded seam.
- Every seam has a volatility or testability reason.
- Every acceptance scenario has a confirmed method and, for a test, a scope.
