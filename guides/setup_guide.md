# Setup Guide — Starting a New Project

This guide walks you through bootstrapping a new project using the AI team framework.

## Prerequisites

- A git repository for your new project.
- An agent tool: Claude Code, or pi 1.10.0 or newer.
- For the Claude Code plugin and the pi extension: network access. They run the CLI through [uv](https://docs.astral.sh/uv/) and fetch it on first use when it is missing, which needs `curl`.
For a standalone install: Python 3.14 or later and `pipx` (`python -m pip install --user pipx` if needed).

## Setup Steps

### Step 1: Install the `ai-team` CLI

Install the CLI with the plugin for Claude Code, with the extension for pi, or on its own.

**The Claude Code plugin.** In Claude Code, run:

```text
/plugin install ai-team --marketplace aurora-firmware/the-ai-team
```

On Claude Code releases older than 2.1.275, add the marketplace first with `/plugin marketplace add aurora-firmware/the-ai-team`, then run `/plugin install ai-team@the-ai-team`.

The plugin puts `ai-team` on the PATH of Claude's Bash tool. The command runs the CLI release that matches the plugin version through `uvx`, which downloads it on first use. When uv is not installed, the command first downloads a pinned uv into your cache folder (`~/.cache/ai-team/uv/`), once, and says so in one line. It is not on your own terminal's PATH, so ask Claude to run the commands in this guide. If you also install the CLI yourself, your install runs instead of the plugin's. At session start in an ai-team project, the plugin tells Claude when another `ai-team` runs instead of its own.

The plugin also ships the ai-team's agents and skills.
Claude Code offers them as `ai-team:<name>` (`/ai-team:dev-loop`, the `ai-team:developer` agent); nothing is copied into your project.

In an ai-team project the plugin also shows a work board, which only Claude Code has: a line above the prompt with the progress, what needs you and the role at work; `/ai-team:board`, a pane with the progress by spec, what needs you and the work in flight, where pressing an item shows its file; toasts when items change state; and `/ai-team:changes`, what this session changed.
See [`cli/docs/usage.md`](../cli/docs/usage.md#with-the-claude-code-plugin).

**The pi extension.** In a terminal, run:

```bash
pi install git:github.com/aurora-firmware/the-ai-team
```

Add `@<release tag>` to install a release.
Like the plugin, the extension runs the CLI release of its own version through `uvx`, and puts it on the PATH pi runs with, in front of any `ai-team` you installed yourself (the other order than in Claude Code).
It is not on your own terminal's PATH either, so ask pi's agent to run the commands in this guide.
It offers the skills as `/ai-team:<name>` commands (`/ai-team:dev-loop`), and runs each role in a conversation of its own; nothing is copied into your project.
It has no work board.
The commands `/ai-models`, `/open`, `/edit` and `/board`, and updating, are in [`cli/docs/usage.md`](../cli/docs/usage.md#with-the-pi-extension).

**A standalone install** gives you the `ai-team` command in your own terminal.
The agents and skills still come from the plugin or the extension.
Download the wheel from the project's GitHub Releases page:

```bash
pipx install https://github.com/aurora-firmware/the-ai-team/releases/download/<tag>/ai_team-<version>-py3-none-any.whl
```

To install a local build instead, see [`cli/docs/usage.md`, From a local build](../cli/docs/usage.md#from-a-local-build).

Daily commands you will use most often:

```bash
ai-team status
ai-team task new "<title>"
ai-team task start <task-id>
ai-team validate
ai-team report
```

For a full usage walkthrough see [`cli/docs/usage.md`](../cli/docs/usage.md); for an exhaustive command and flag reference see [`cli/docs/commands.md`](../cli/docs/commands.md).

### Step 2: Set Up the Project

In Claude Code or pi, in your target repository, run:

```text
/ai-team:setup
```

The setup skill asks you for the four settings the project needs and records your answers in `.ai-team.toml`. It never picks a value for you, and there are no defaults:

- `[project] dir` — the folder for the specs, ADRs and ai-team docs, a relative path at any depth (such as `ai-team` or `docs/ai-team`);
- `[tracker] dir` — the local tracker folder for tasks, bugs and change-requests (such as `.ai-team`);
- `[git] integration_branch` — the branch reviewed task and bug branches merge into (such as `dev-agent`);
- `[git] release_branch` — the branch the integration branch merges into at the Gate 5 sign-off (such as `main`).

It then writes the project skeleton into the project folder (`specs/`, `decisions/` and `docs/`, with the folder's own `AGENTS.md` and `.gitignore`), adds the tracker folder to the root `.gitignore` when the tracker lies inside the repository, and offers a starter root `AGENTS.md` when the repository has none.

Tasks, bugs, and change-requests do not live in the project directory. They live in the local tracker, outside version control; the CLI creates the folder on its first write.

Setup never overwrites a file without asking: a file that differs from the plugin's version is shown as a diff and replaced only on your yes.
Run `/ai-team:setup` again after a plugin or extension update to refresh the ai-team docs; it keeps every setting already recorded and asks only for missing ones.
A CLI command that needs a setting the project lacks fails and names it; the agent then asks you for the value and records it.

The `ai-process/` specification documents are not shipped. They live in the AI team definition meta-repository and serve as the authoritative spec for the rules the agents and skills implement. You do not need them in your project.

### Step 3: Fill In Your Project's AGENTS.md

Fill in the `AGENTS.md` in your project root. It is the one root guidance file `ai-team check-layout` level 3 requires. The test instructions in this file are especially important: `dev-loop` starts baseline command discovery from root project guidance, then follows clear references to project-local docs such as the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`), README files, build configuration, or other documented test instructions. If no automated baseline command is documented, or the available guidance is ambiguous, `dev-loop` will ask the product owner for the intended command or for explicit confirmation that no automated baseline test is available before claiming a task.

If you declined the starter `AGENTS.md` in Step 2, create the file yourself. `ai-team check-layout` requires these `##` sections in it: `Build and Install`, `Test`, `Run`, `Lint and Format`, and `Key Conventions`. Fill in your project's commands and conventions under each.

### Step 4: Customize for Your Stack

**Baseline test instructions** — Fill in the command agents should run to execute the test suite. Put it in root guidance (`AGENTS.md`) or clearly reference a project-local doc that contains it. `dev-loop` reads project guidance at startup; if the command is missing or ambiguous, the loop asks for product owner clarification before claiming a task. If your project has no automated tests, state that explicitly so the loop can record the confirmation and continue.

**Test sets** — The framework fixes only the regression suite: the tests tasks deliver, run before every merge into the integration branch. Give it a global time limit, so a hang is a failure, and one shared test support (setup, waiting, cleanup) that every test uses. Any other test set (performance, stress, soak, a full browser matrix) is the project's own: the project guidance says which exist, the command for each, and when each runs. A spec criterion may name the project's own tests as its verification; it then gets no task. A project with only the regression suite says so in one line.

**Coding guidelines** — setup does not write them. The project bootstrap (see Step 6) writes them once S-000 is approved, to the document the project guidance names (default `docs/development/coding_guidelines.md`), with project-specific rules:
- Stack and framework conventions.
- Formatter, linter, and dependency policy.
- Naming conventions and file layout.
- Testing conventions, the shared test support and where test fixtures live.
- The test sets, the command for each and when each runs (see Test sets above).
- Any commands not already listed in `AGENTS.md`.

The framework's general, language-agnostic coding standards are already built into the plugin's agents and skills; this file only adds your project's rules.

**`.claude/settings.json`** (Claude Code only) — Configure permissions for your project.
Every agent runs the `ai-team` CLI through Bash, so allow it, and add your own build and test commands:
```json
{
  "permissions": {
    "allow": ["Bash(ai-team:*)"],
    "deny": []
  }
}
```

### Step 5: Verify the Setup

Run these checks to confirm everything is in place:

1. **Layout**: Ask the agent to run `ai-team check-layout`.
   It reports no finding once the settings, the project folders and the root `AGENTS.md` sections are in place.
   Artifact templates are bundled in the CLI and are not copied into the project.

2. **Slash commands work**: Run `/ai-team:status-report` — it should produce an empty report with zero counts.

3. **Create a test task**: Run `/ai-team:new-task` and verify a file appears in the `tasks/` folder of the tracker (`ai-team tracker path`) and that `git status` stays clean.

4. **Cancel the test task**: `ai-team task set-status <task-id> cancelled --reason "setup check"`. Work items are changed only through `ai-team` commands; there is no delete command.

5. **Project guidance exists**: Confirm root guidance has a real baseline test command or clearly points to the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`) or equivalent project-local guidance that contains it. If the project has no automated baseline test, state that explicitly.

### Step 6: Start Working

Your project is ready. Start with S-000, the system overview (`/new-system-overview`). Before the `1.0.0` release the project is in the MVP phase, and S-000 marks which use cases the minimum viable product needs ([product phases](../ai-process/processes/product_phases.md)). After S-000 is approved, run the project bootstrap: the planner creates the bootstrap spec (`ai-team spec new --bootstrap`), a fixed contract that names no technology. The architect then proposes an answer and an alternative for each technology decision S-000 asks for, and you settle them in one round together with the spec's approval. The bootstrap tasks (environment configuration, build and test commands, coding guidelines, project guidance, and the README description) then run through `/dev-loop` before feature work. The bootstrap writes the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`).

Work then runs in increments. Each increment takes a few small specs to a running product that the product owner sees and releases, and what the product owner learns shapes the next one. A spec states in full only what the coming increment builds and records the rest as deferred requirements, to be filled later. The typical feature workflow is:

1. **Describe a feature** — write what you want built.
2. **Brainstorm** — the planner agent explores approaches and produces a specification (`/new-spec`) for the coming increment, recording what is not needed yet as deferred requirements.
3. **Check consistency** — the architect checks the spec against the approved specs and accepted ADRs.
4. **Decide the architecture** — in the same pass, the architect decides how the spec is built (technology and design) and records it in ADRs and the architecture documents. In the MVP phase it also puts what is likely to change behind seams.
5. **Approve the spec** — the product owner reviews and approves (Gate 1).
6. **Break into tasks** — the planner decomposes the spec into atomic tasks, as vertical slices that leave the product running.
7. **Run Gate 2 preflight** — the architect validates the task plan before development starts.
8. **Run `/dev-loop`** — autonomously implements, reviews, and integrates each task. Gate 3 code review and Gate 4 integration verification happen inside the loop. When nothing has changed the integration branch since a run that verified it, start the loop with `/dev-loop green` to skip its baseline test run; the Developers then trust that the base is green instead of running the suite before they start. `/bug-loop green` and `/work-loop green` do the same.
9. **Fix bugs with `/bug-loop`** — when open bugs exist, the loop diagnoses first, then fixes, reviews, and integrates. `/work-loop` does steps 8 and 9 in one run, taking tasks and bugs from one queue.
10. **Reconcile the specs** — when the queue is drained, the architect checks that each approved spec the work touched is still true of what was built.
11. **Release sign-off** — the product owner runs `/status-report`, sees the increment work, merges `dev-agent` into `main` and tags the release (Gate 5). Then the next increment starts.

Set `[test] baseline` in `.ai-team.toml` to the command that runs your whole test suite, so the loops never have to search for it.

After step 5, `/orchestrate S-NNN` runs steps 6 to 10 and the status report in one go. It stops with a summary of the decisions waiting when something needs the product owner.

Tasks you create by hand with `ai-team task new` skip steps 1 to 7: they are `pending` straight away and the loop picks them up.
For the full workflow, see the process diagrams in the [README](https://github.com/aurora-firmware/the-ai-team#readme).
