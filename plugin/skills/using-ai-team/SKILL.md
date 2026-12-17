---
name: using-ai-team
description: Establishes how to find and invoke the AI team's skills, and requires matching a skill to the situation before any other action. Use at the start of any request or work item, before clarifying questions, code search, or edits.
allowed-tools: Read, Glob, Grep, Bash, Agent, Skill
---

# Using the AI Team

Find and invoke the AI team's skills before acting.
The skills hold the procedures, gates, and artifact rules for this project; acting from memory instead of from the matching skill skips them.

## Input Requirements

- **The current request or work item:** the product owner's message, or the task, bug, spec, or change-request being worked.
- **Required tools or dependencies:** the `ai-team` CLI.

If you run as one of the four roles with an explicit task and a named skill, skip the Procedure below and follow that skill instead. The Project Variables, and how a role returns its report (Roles and Conversations), still apply.

The AI team's skills are the `ai-team:` ones. A bare name such as `code-review` or `debug` can also name another skill, such as a built-in: invoke `ai-team:<name>`.

## Project Variables

The agents and skills name three project settings by variable.
Each variable stands for its value: write the value wherever the text shows the variable, in a path, a command or a message.
They are not environment variables; never write `$AI_TEAM_INTEGRATION_BRANCH` in a command.

| Variable | What it is | Where its value comes from |
|---|---|---|
| `AI_TEAM_PROJECT_DIR` | The folder, relative to the repository root, that holds the project's specs (`specs/`), ADRs (`decisions/`) and ai-team docs (`docs/`) | `[project] dir` in `.ai-team.toml` |
| `AI_TEAM_INTEGRATION_BRANCH` | The branch that reviewed task and bug branches merge into, and that every task and bug branch starts from | `[git] integration_branch` in `.ai-team.toml` |
| `AI_TEAM_RELEASE_BRANCH` | The branch the integration branch merges into, and is tagged on, after the Gate 5 release sign-off | `[git] release_branch` in `.ai-team.toml` |

Read `.ai-team.toml` at the repository root for the value before the first use of a variable.
Never assume a value: no default applies, and a branch or folder that happens to exist is not a value.
When the key is missing or empty, or an `ai-team` command fails naming a missing or invalid key of `.ai-team.toml` (any key, `[tracker] dir` included):

- **In the main session:** ask the product owner for the value, record the answer under its key in `.ai-team.toml`, so it is not asked again, and run the failed command again.
- **As a role:** stop before the step that needs the value and return `Result: BLOCKED` with `Next Owner: Product Owner`, naming the missing key. The caller asks the product owner, records the value and starts the work again.

## Roles and Conversations

The main session starts the four roles: `planner`, `architect`, `developer` and `reviewer`. Each works in a conversation of its own, one at a time, and returns the report `role-report` defines.
The skills name each step in the same words for every agent tool. This table is the only place that says how a tool carries it out:

| Step | In Claude Code | In pi (the `ai_team_session` tool is present) |
|---|---|---|
| **Start a fresh `<role>`** — it knows only its prompt | The `Agent` tool, with agent `ai-team:<role>` and the tier's `model` | Operation `fresh`, with the role, the tier and the prompt |
| **Start the `<role>` from this conversation** — it needs what was said here | The same; write what was decided here into the prompt | Operation `branch`; `branch_compact` when the conversation is long and a summary is enough |
| **The Planner talks with the product owner** — `brainstorm` and the skills it goes on to | This conversation runs the skill itself | Operation `branch`, with role `planner` |
| **Continue the same `<role>`** — it keeps its earlier work | A message to the agent that ran before | Operation `resume`, with the role and the prompt |
| **Return the report** — a role's last act | The final message | Operation `return`, with the report |
| **Compact this conversation** — keep what is named, drop the detail | Nothing to do | Operation `compact`, with what to keep |

The model tiers are `cheap`, `standard` and `top`. In Claude Code they are the `model` values `haiku`, `sonnet` and `opus`. In pi the product owner chooses each tier's model with `/ai-models`.

After starting or continuing a role, go on when its report arrives. In pi that ends the current run, and the report comes as the next message.
Only the main session starts or continues a role; a role never does.

## Procedure

### Step 1: Classify the Situation

Before the first action of a request — including a clarifying question, a code search, or a file edit — find the row below that matches the situation.

This table owns the order of the steps. A role's skill ends with that role's own result and its `Next Owner`; it never tells its caller which skill comes next, and no role starts another role.

| Situation | Skill to invoke first |
|---|---|
| A feature request or problem needs a design before anything is built | `brainstorm`, then `new-spec`: the Planner talks with the product owner (Roles and Conversations) |
| `ai-team list specs` shows no `S-000`, or the project is being adopted into the ai-team process | Suggest the system overview (`new-system-overview`) before any feature spec. The product owner decides |
| S-000 is approved and `ai-team list specs` shows no bootstrap spec (title "Project bootstrap") | Suggest the project bootstrap: `ai-team spec new --bootstrap`, the Architect's pass with its decision round, Gate 1, then `spec-breakdown` like any spec (`new-system-overview`, After Gate 1). The product owner decides |
| The product owner asks for a change to approved, already implemented scope that does not warrant a full spec | `change-request` |
| The Planner returns a TODO-free spec, change-request or amendment (`Next Owner: Architect`) | Start a fresh Architect for its pass: `architecture-consistency-review`, then `feature-architecture` in the same session. Give both reports to the Planner, who revises for every finding, and repeat the pass until none is left. Gate 1 follows it |
| An ADR was created or changed | `architecture-consistency-review` |
| An approved spec or change-request needs a task breakdown | `spec-breakdown`, run by the Planner started from this conversation (a summary of it is enough) |
| The product owner wants to fill or retire a deferred requirement of an approved spec | An amendment marked pending (**Amending an Approved Spec** in `git-conventions`), written by the Planner with the `new-spec` recipes, then the Architect's pass and Gate 1, then `spec-breakdown` when it adds requirements |
| The Planner returns the planned tasks of a breakdown (`Next Owner: Architect`) | Start a fresh Architect with `spec-breakdown-review` (Gate 2), giving it the ID and path of the approved work and each task as `<task-id>: <absolute path>`. On `FAIL`, give the report to the Planner, who corrects the tasks, and run Gate 2 again; for an architecture gap the Architect runs `feature-architecture` first. On `PASS`, run `ai-team plan activate <id>`: the tasks become `pending`. `ESCALATE` goes to the product owner |
| `spec-breakdown` returns `BLOCKED` because the work has no feature architecture | Start a fresh Architect with `feature-architecture`, then start `spec-breakdown` again. A Spec finding on approved work changes approved scope: it goes to the product owner |
| The product owner wants approved work carried through to the release sign-off without starting each step | `orchestrate`, which follows this table step after step and stops where the product owner must decide. Suggest `/ai-team:orchestrate` when approved work or a ready queue waits; the product owner decides |
| Pending tasks are ready to implement, or open bugs need fixing | Suggest `/ai-team:work-loop` (tasks and bugs in one run), or `/ai-team:dev-loop` or `/ai-team:bug-loop` for one kind; the product owner decides. A Developer the loop started uses `tdd`, and `debug` before a bug fix |
| A test fails or code misbehaves outside a loop | `debug` |
| Completed task or bug work needs review | `code-review` |
| A Review Verdict lists Open findings that need answers | `receive-code-review` |
| A reviewed branch must be merged | `integrate` |
| Work is blocked after self-recovery was exhausted | `escalation-review` |
| The task queue is drained: no task of a spec or change-request is still pending, in progress or blocked | Before `/ai-team:status-report` and the Gate 5 release sign-off, have the Architect run `architecture-consistency-review` in completion mode (spec-truth reconciliation) for each approved spec the work touched (every approved spec before the `1.0.0` release), S-000 excluded, passing those specs and the tracker paths of the completed tasks and bugs |
| A spec, task, bug, or ADR must be created | `new-spec`, `new-task`, `new-bug`, or `new-adr` — never hand-create the file |
| Anything commits, branches, or merges | `git-conventions` |
| About to claim work is complete, passing, fixed, merged, or reviewed | `evidence-before-claims` |
| The product owner asks for project state or release sign-off context (Gate 5) | `status-report` |

A suggestion the product owner declines is not repeated in the same session; continue as before.

`work-loop`, its two entry points `dev-loop` and `bug-loop`, and `orchestrate` start only when the product owner asks for them. Asking for `orchestrate` asks for the loop it runs. The loop drives each work item through `review-cycle`. Never start any of them on your own.

### Step 2: Check the Gate Preconditions

The skill chain is gated.
Before starting a stage, confirm the artifact it needs exists:

1. Implementing a task needs a task that is `pending` or `in-progress` in the tracker: one that passed Gate 2 with its approved spec or change-request, or one exempt from Gate 2 (created outside a breakdown, or a follow-up routed by spec-truth reconciliation).
2. Fixing a bug needs a bug file with a Diagnosis Log, produced by `debug`.
3. Task breakdown needs a spec that is approved and free of product-owner-answerable `[TODO]` markers.
4. Integration needs a Reviewer PASS recorded in the task or bug file.
5. Merging the integration branch into `AI_TEAM_RELEASE_BRANCH` and tagging the release need the product owner's Gate 5 release sign-off.

If a precondition is missing, stop and report which artifact is missing and which skill produces it.
Do not do the earlier stage's work inline to get around it.

### Step 3: Invoke, Then Act

1. Invoke the matching skill and follow it exactly. If it carries a checklist, work through it in order.
2. When several skills match, invoke the process skill first (`brainstorm`, `debug`, `spec-breakdown`) and the implementation skill (`tdd`) after it.
3. When no row matches, proceed without a skill. Do not invent a match.
4. Instructions from the product owner and the project's root `AGENTS.md` take precedence over a skill. Skills take precedence over default behavior.

## Output Format

- **Final response:** none of its own. This skill ends by invoking the matching skill, or by stating that no skill applies.
- **When blocked:** name the missing precondition, the artifact that should satisfy it, and the skill that produces it.

## Common Pitfalls

- Treating a request as too small for a skill. A one-line fix still starts with `debug` or `tdd`.
- Remembering a skill instead of invoking it. Skills change; load the current text.
