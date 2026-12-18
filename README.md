# The AI Team Definition

A reusable operating framework for projects developed by AI agent teams.

<p align="center">
  <img src="docs/images/readme/00_two_gates.svg" alt="The product owner hands a feature request to Gate 1, where they approve the spec; Planner, Architect, Developer, Reviewer and Integration then run autonomously through Gates 2 to 4; the product owner sees the increment run and releases it at Gate 5" width="100%">
</p>

## What This Is

The AI Team Definition is a reusable framework that lets a team of AI agents build and maintain software in a project autonomously.
It defines the rules the agents follow (how work is planned, implemented, reviewed, integrated and approved) and installs those rules into any project in one step, together with the agent roles and procedures that carry them out and the tooling that supports them.
With the framework in place, the product owner hands feature work and bug fixes to the agents and gets back changes that have been tested, reviewed and integrated, along with a clear record of what was decided and why.

The product owner decides what gets built and what ships: they approve each specification or change-request before it is broken into tasks, and see each increment run before they release it to the main line.
They also start the development and bug-fix loops and decide escalations.
The agents do the rest, and stop to ask only when the rules say they must.

ai-team is made of five components (see [S-000](docs/ai-team/specs/S-000-system-overview.md)):

- **Team definition**: the process rules in `ai-process/`, and the agent roles and procedures (skills) that carry them out, authored under `plugin/agents/` and `plugin/skills/`.
- **Plugin** (`plugin/`): the Claude Code plugin that delivers the agents and skills to a project as their only copy, sets a project up (`/ai-team:setup`), puts the `ai-team` command on Claude's PATH at the plugin's version, and shows the project's state.
- **Extension** (`extension/`): the pi extension that delivers the same agents and skills, read from the plugin's copy, to a project in the pi agent, moves the conversation from role to role, runs the roles on the models you choose, puts the `ai-team` command at the extension's version in front of pi's PATH, and opens and edits files from pi.
- **CLI** (`cli/`): the `ai-team` command that people and agents use to check a project's layout, and create, validate and move specs, tasks, bugs, ADRs and change-requests through their lifecycle, with tasks, bugs and change-requests kept in a local tracker outside the project's history.
- **End-user documentation**: how to install, set up, customise and use ai-team (`cli/docs/`, `guides/`).

A project installs the plugin in Claude Code, or the extension in pi, and runs `/ai-team:setup`, which records the four required settings in `.ai-team.toml`, writes the project skeleton and optionally offers starter root guidance in that project's repository.
The agents and skills stay in the plugin, which the extension also reads: the project holds no copy of them.
This repository's own `.claude/` folder is git-ignored local configuration, used only when running agents here; the plugin does not read or ship it.

<p align="center">
  <img src="docs/images/readme/04_init_stamp.svg" alt="This repository's five components (team definition, plugin, extension, CLI, end-user docs) feed the /ai-team:setup command, which writes the ai-team artifact folders, .ai-team.toml, an optional AGENTS.md, .gitignore and the local tracker into any project; the plugin keeps the agents and skills, and the extension reads them" width="100%">
</p>

Developer documentation for working on ai-team itself is in [`docs/development/`](docs/development/AGENTS.md).

## The ai-process

The ai-process lives in `ai-process/` and has three layers:

| Layer | Folder | Defines |
|---|---|---|
| Workflows | `ai-process/processes/` | How work flows from idea to shipped feature: the full lifecycle of specs, tasks, bugs, and decisions, plus quality gates and escalation procedures |
| Standards | `ai-process/guidelines/` | How code, git history, and documents must be written: coding standards, review checklists, markdown conventions |
| Structure | `ai-process/architecture/` | How the AI team itself is organized: agent roles, skill boundaries, component responsibilities |

Everything in `ai-process/` is the **specification layer** — the authoritative source of truth.
The agents and skills authored under `plugin/agents/` and `plugin/skills/` are the **implementation layer** — they must faithfully execute what the ai-process defines, and the plugin delivers them to a target project.

<p align="center">
  <img src="docs/images/readme/05_spec_vs_impl.svg" alt="ai-process/ (workflows, standards, structure) dictates the agents, skills and project skeleton under plugin/, which are checked against it" width="100%">
</p>

## Process Overview

Work moves in increments.
In each one the product owner shapes and approves a small specification, the agents plan and build it, and the product owner sees the product run and releases it; what they learn shapes the next increment.
A spec states in full only what the coming increment builds and records the rest as deferred requirements.
Before the `1.0.0` release the project is in the MVP phase: S-000 marks the use cases the minimum viable product needs, and the Architect puts what is likely to change behind clear interfaces. From `1.0.0` on, the Evolution phase reworks, fixes and steers the product ([`product_phases.md`](ai-process/processes/product_phases.md)).


<p align="center">
  <img src="docs/images/readme/01_process_overview.svg" alt="Three panels. Spec and planning: feature request, brainstorm to spec, one Architect pass for consistency and feature architecture, Gate 1 product owner approval, task breakdown, Gate 2 Architect preflight; a change-request is a lighter vehicle whose product owner approval is Gate 1. Development loop: next pending task, Developer, Reviewer at Gate 3 with FAIL looping back, Integration at Gate 4, then the next task. Release sign-off when the queue is empty: spec-truth check, status report, Gate 5, release tag, and feedback into the next increment. Open bugs go to the bug loop, which diagnoses, fixes, reviews and integrates them" width="100%">
</p>

Inside both loops every task or bug goes through the same review cycle: it is integrated only after the Reviewer passes it.

<p align="center">
  <img src="docs/images/readme/02_review_cycle.svg" alt="Pending task to Developer to Reviewer; FAIL returns to the Developer, PASS goes to Integration and then completed; ESCALATE or a third FAIL goes to the Architect" width="100%">
</p>

Blocked work does not spin: a role first retries within its own threshold, then consults the Architect once, then hands the decision to the product owner.

<p align="center">
  <img src="docs/images/readme/03_escalation.svg" alt="A three-step ladder: role self-recovery, then one Architect consultation when the threshold is exceeded, then the Product Owner when it is not resolved; a resolved consultation returns to the role" width="100%">
</p>

## Agent Roles

Each agent implements a distinct role defined in [`ai-process/architecture/component_map.md`](ai-process/architecture/component_map.md):

| Agent | Responsibility |
|---|---|
| **Planner** | Creates specifications with the product owner, then decomposes approved specifications into executable tasks |
| **Architect** | Owns the architecture and structural review: feature architecture, Gate 2 preflight, architectural consistency, escalation analysis, and ADR decisions |
| **Developer** | Implements tasks and fixes bugs; diagnoses bugs before changing production code; merges `dev-agent` into its branch and resolves conflicts when integration finds it moved |
| **Reviewer** | Reviews task acceptance, bug diagnosis, targeted fixes, verification evidence, and code quality |

## Skills

Skills are reusable procedures agents invoke for common activities.
Each skill implements a workflow or action defined in the ai-process.
Every skill except `role-report`, `coding-standards` and `review-cycle`, which only agents and the loops load, can be started as a slash command (`/<name>`), and the model or any agent can start any of them.

| Skill | What it implements |
|---|---|
| **architecture-consistency-review** | Checks new or changed architecture artifacts against approved specs and accepted ADRs |
| **evidence-before-claims** | Fresh command and actual output required before any claim of completion, passing, or merged |
| **using-ai-team** | Meta-skill: matches the situation to a skill, and checks gate preconditions, before any other action |
| **role-report** | The result every agent returns: report fields, evidence entries, Result and Next Owner values, and passing on an escalation request |
| **brainstorm** | Solution-space exploration before a spec is written |
| **spec-breakdown** | Decomposition of a spec into atomic tasks |
| **feature-architecture** | Architect decision on how an approved spec or change-request is built, recorded in ADRs and the architecture documents |
| **spec-breakdown-review** | Architect validation of task plans before development starts |
| **tdd** | Implementation by each task's planned verification method: a test-driven cycle for test tasks, a recorded inspection or demonstration for the others |
| **debug** | Diagnosis-first debugging: reproduce or confirm, gather evidence, isolate, then fix |
| **code-review** | Two-stage review of the Developer's claims and the project's rules, iterated until both agree on every finding |
| **coding-standards** | The general coding standards the Developer follows and the Reviewer checks, alongside the project's own coding guidelines |
| **receive-code-review** | The Developer's answer to each review finding: a fix, or evidence that it does not hold |
| **git-conventions** | The repository's authoritative branch and commit rules |
| **merge-conflicts** | Git conflict resolution preserving both sides' intent |
| **integrate** | Branch merge with project-discovered verification and task completion |
| **escalation-review** | Architect analysis for blocked work before product owner escalation |
| **review-cycle** | The Developer → Reviewer → Architect → integration cycle shared by both loops, including the review-cycle cap and resuming `in-progress` items |
| **work-loop** | Autonomous Developer → Reviewer → Integration loop across tasks and bugs in one queue, with a diagnosis first for a bug |
| **dev-loop** | The work loop limited to the pending task queue |
| **bug-loop** | The work loop limited to the open bug queue |
| **orchestrate** | Runs an increment from approved work to the Gate 5 sign-off: breakdown, Gate 2, the work loop, reconciliation and the status report, stopping where the product owner must decide |
| **change-request** | Creates a change request by invoking `ai-team change-request new`, then fills its content |
| **new-spec** | Creates a specification by invoking `ai-team spec new`, then fills spec content |
| **new-task** | Creates a task by invoking `ai-team task new`: `planned` during spec breakdown, `pending` otherwise |
| **new-bug** | Creates an evidence-backed bug report by invoking `ai-team bug new`, then fills bug content |
| **new-adr** | Creates an Architecture Decision Record by invoking `ai-team adr new`, then fills ADR content |
| **new-system-overview** | Creates the S-000 system overview by invoking `ai-team spec new --overview`, then fills it in |
| **status-report** | On demand only: summarizes project state with `ai-team status`, and writes a report file with `ai-team report` only when asked |

## Agent Platform Compatibility

The framework supports two agent tools: Claude Code and [pi](https://pi.dev).
The agent and skill definitions are authored once as Markdown under `plugin/` (`agents/*.md` and `skills/<name>/SKILL.md`).
Claude Code loads them through the plugin, and pi through the extension, both as `ai-team:<name>`; nothing copies them into the project.
The work board and its notices are Claude Code only.

The `.claude/` folder at this repository's root is local, git-ignored agent configuration (see [What This Is](#what-this-is)); neither the CLI, the plugin nor the extension reads from it.

## Using This Framework in Your Project

Adopting the framework means installing the plugin or the extension, running `/ai-team:setup` to set up your project, then adding project-local guidance for your stack and commands.
The full walkthrough is in [`guides/setup_guide.md`](guides/setup_guide.md).
For a narrated usage guide see [`cli/docs/usage.md`](cli/docs/usage.md); for an exhaustive command and flag reference see [`cli/docs/commands.md`](cli/docs/commands.md).

### Supported Operating Systems

| Operating system | Support |
|---|---|
| Linux | Supported: the framework is developed and tested on Linux |
| macOS | Best effort: expected to work, but not tested |
| Windows | Not supported yet: the plugin's hook and its `ai-team` command are bash scripts, and the extension runs that command. An agent tool running inside WSL is a Linux environment |

### Install the Plugin or the Extension

The Claude Code plugin, run in Claude Code:

```text
/plugin install ai-team --marketplace aurora-firmware/the-ai-team
```

The plugin puts `ai-team` on Claude's PATH and runs the matching CLI release through [uv](https://docs.astral.sh/uv/).
You need not install uv: when it is missing, the command fetches it on first use, which needs `curl`.
In an ai-team project it also shows the progress, what needs you and the role at work above the prompt and in a pane (`/ai-team:board`), with toasts on changes and `/ai-team:changes`.
It is also how the agents and skills reach the project: the project holds no copy of them.
Ask the agent to run the `ai-team` commands below: in either tool the command is the agent's, not on your own PATH.
See [`guides/setup_guide.md`](guides/setup_guide.md#step-1-install-the-ai-team-cli) for details.

The pi extension, which needs pi 1.10.0 or newer, run in a terminal:

```bash
pi install git:github.com/aurora-firmware/the-ai-team
```

Add `@<release tag>` to install a release.
It offers the skills as `/ai-team:<name>` commands, runs the roles on your own models (`/ai-models`), and adds `/open`, `/edit` and a board of the work and the project's files (`/board`, or Left on an empty prompt).
See [`cli/docs/usage.md`](cli/docs/usage.md#with-the-pi-extension) for how to use and update it.

For a standalone install, which requires Python 3.14 or later, download and install the wheel from the project's GitHub Releases page:

```bash
pipx install https://github.com/aurora-firmware/the-ai-team/releases/download/<tag>/ai_team-<version>-py3-none-any.whl
```

For a local build from this repository:

```bash
cd cli
uv build
pipx install --force dist/*.whl
```

### Set Up a Project

From the target repository root, in Claude Code or pi:

```text
/ai-team:setup
```

The setup skill asks for each required setting `.ai-team.toml` lacks (the specs and ADRs folder, the tracker folder, the integration branch and the release branch), writes only what is missing of the project skeleton in the specs and ADRs folder it was given, and offers a starter root `AGENTS.md`.
Run it again after a plugin or extension update to refresh the ai-team docs.
The `ai-process/` specification documents are not delivered; they live in this meta-repository only and serve as the authoritative spec for the rules the agents and skills implement.

### Daily CLI Commands

The CLI manages project artifacts directly:

```bash
ai-team status
ai-team list tasks
ai-team show T-001
ai-team task new "Add onboarding flow" --priority high --assigned-role developer
ai-team task start T-001
ai-team task complete T-001
ai-team bug new "Login crashes on empty token" --severity high
ai-team bug start B-001
ai-team bug resolve B-001
ai-team spec new "Billing reconciliation" --author "Team"
ai-team adr new "Use PostgreSQL for ledger storage"
ai-team change-request new "Revise planner handoff format"
ai-team check-layout
ai-team validate
ai-team report
```

The action skills use those commands internally. For example, `/new-task` delegates file creation to `ai-team task new`, `/new-bug` delegates to `ai-team bug new`, `/change-request` delegates to `ai-team change-request new`, and `/status-report` delegates to `ai-team status` plus `ai-team report`.

After setup, still fill in your project's `AGENTS.md`, stack-specific commands, and coding guidelines (by default `docs/development/coding_guidelines.md`; name another location in the project guidance).
Keep the framework files generic unless you intentionally fork the process.

<p align="center">
  <img src="docs/images/readme/06_quality_gates.svg" alt="Five gates on a timeline from feature request to main: 1 spec approval by the Product Owner, 2 task plan preflight by the Architect, 3 code review by the Reviewer, 4 integration tests by the integration procedure, 5 release sign-off by the Product Owner once per increment; gates 2 to 4 are automated" width="100%">
</p>

The workflow is:

1. The product owner and Planner shape a specification for the coming increment, recording what is not needed yet as deferred requirements. A smaller change can use a change-request instead.
2. The Architect checks it against the approved specs and decisions, decides how it is built, and records that in ADRs and the architecture documents. The product owner then approves it at Gate 1.
3. The Planner breaks it into tasks, kept in the local tracker (`ai-team tracker path`) outside version control.
4. The Architect validates the task plan at Gate 2.
5. The product owner starts `/dev-loop`, which implements, reviews and integrates each task. Gate 3 code review and Gate 4 integration run inside the loop.
6. Bugs are filed in the local tracker, and the product owner starts `/bug-loop` to fix them. `/work-loop` works tasks and bugs in one run.
7. The Architect checks that each approved spec the work touched is still true.
8. The product owner runs `/status-report`, sees the increment work, merges `dev-agent` into `main` and tags the release at Gate 5. The next increment starts from what they learned.

Steps 3 to 7 and the status report need no product owner decision. `/orchestrate` runs them in one go and stops with a summary when a decision is needed.

See `guides/setup_guide.md` for the complete file list, AGENTS.md starter template, and verification steps.

## Guides

| Guide | Purpose |
|---|---|
| [`guides/setup_guide.md`](guides/setup_guide.md) | Step-by-step walkthrough for bootstrapping a new project with the framework |
| [`guides/customization_guide.md`](guides/customization_guide.md) | What to adapt when tailoring the framework to your project's stack and conventions |
| [`guides/agent_template.md`](guides/agent_template.md) | Canonical template and rules for writing new agent definitions |
| [`guides/skill_template.md`](guides/skill_template.md) | Canonical template and rules for writing new skill definitions |
| [`guides/skill_testing_guide.md`](guides/skill_testing_guide.md) | Method for showing that a new or changed skill works |
| [`guides/spec_authoring_guide.md`](guides/spec_authoring_guide.md) | Authoring contract for feature specifications |

## Repository Structure

```
├── ai-process/
│   ├── processes/       Workflow definitions, quality gates, escalation procedures
│   ├── guidelines/      Coding standards, review checklists, markdown conventions
│   └── architecture/    AI team structure: roles, components, boundaries
├── docs/development/    Internal developer docs: architecture, tech stack, coding guidelines, document index
├── docs/images/readme/  README diagrams and the script that generates them
├── docs/ai-team/        This repo's own managed artifacts (see `[project] dir` in .ai-team.toml)
│   ├── specs/           Feature specifications (with archive/ for superseded versions)
│   ├── decisions/       Architecture Decision Records
│   └── docs/reports/    On-demand status reports (git-ignored)
├── .ai-team/            Local, git-ignored work-item tracker: tasks, bugs, and change-requests
│                        (state is each file's status field; see `ai-team tracker path`)
├── guides/              Adopter setup and customization guides, and the authoring contracts
├── plugin/              The Claude Code plugin: the agents and skills (plugin/agents/,
│                        plugin/skills/), the setup skill's assets, hooks and bin/ai-team
├── extension/           The pi extension, which reads the agents and skills from plugin/
├── package.json         The package manifest pi reads, with the extension's scripts
└── cli/                 `ai-team` CLI package
```


## Contributing to This Project

Start with the [contributing guide](docs/development/contributing.md): how to set up, where each rule lives, and the pull request and issue formats.
