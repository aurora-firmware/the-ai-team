# Setup Guide — Starting a New Project

This guide walks you through bootstrapping a new project using the AI team framework.

## Prerequisites

- A git repository for your new project.
- Claude Code.
- For the Claude Code plugin: [uv](https://docs.astral.sh/uv/). For a standalone install: Python 3.14 or later and `pipx` (`python -m pip install --user pipx` if needed).

## Setup Steps

### Step 1: Install the `ai-team` CLI

Install the CLI one of two ways.

**The Claude Code plugin.** In Claude Code, run:

```text
/plugin install ai-team --marketplace aurora-firmware/the-ai-team
```

On Claude Code releases older than 2.1.275, add the marketplace first with `/plugin marketplace add aurora-firmware/the-ai-team`, then run `/plugin install ai-team@the-ai-team`.

The plugin puts `ai-team` on the PATH of Claude's Bash tool. The command runs the CLI release that matches the plugin version through `uvx`, which downloads it on first use. It is not on your own terminal's PATH, so ask Claude to run the commands in this guide. If you also install the CLI yourself, your install runs instead of the plugin's. At session start in an ai-team project, the plugin tells Claude when uv is missing, when another `ai-team` runs instead of its own, or when the project's agents and skills (`[init] framework_version`) are another version than the plugin's CLI. The plugin does not ship the agents and skills: `ai-team init` still writes them into the project (Step 2).

In an ai-team project the plugin also shows a work board: a line above the prompt with the progress, what needs you and the role at work; `/ai-team:board`, a pane with the progress by spec, what needs you and the work in flight, where pressing an item shows its file; toasts when items change state; and `/ai-team:changes`, what this session changed. See [`cli/docs/usage.md`](../cli/docs/usage.md#with-the-claude-code-plugin).

**A standalone install.** Download the wheel from the project's GitHub Releases page:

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

### Step 2: Initialize the Project

In your target repository, run `ai-team init` to export the bundled agent and skill definitions and create the project folders:

```bash
ai-team init . --no-interactive --create-root-guidance
```

This exports from the CLI package scaffold sources:

- **Agent definitions** into `.claude/agents/`
- **Skill definitions** into `.claude/skills/<name>/SKILL.md`
- **Project directory** `ai-team/` (or the folder set by `--project-dir`) with `specs/`, `decisions/`, and `docs/` folders and its own `AGENTS.md` and `.gitignore`
- **`.ai-team.toml`** configuration file

Tasks, bugs, and change-requests do not live in the project directory. They live in the local tracker, outside version control. `ai-team init` also configures it: it writes `[tracker] dir = ".ai-team/tracker"` to `.ai-team.toml`, creates the folder, and adds `/.ai-team/` to `.gitignore`. To use a different artifact folder (at any depth, such as `docs/ai-team`), integration branch or release branch (the Gate 5 merge target, default `main`), pass `--project-dir`, `--integration-branch` and `--release-branch` to `ai-team init`, or set `[project] dir`, `[git] integration_branch` and `[git] release_branch` in `.ai-team.toml` before running it; leave out `[init]`, which `init` writes itself. `ai-team init` keeps existing values. To upgrade an installed project, re-run `ai-team init`: when `.ai-team.toml` exists and records `[init] framework_version` it asks whether to update the ai-team docs (`ai-team/AGENTS.md`, `ai-team/.gitignore`) and whether to update the agents and skills, each defaulting to no, and keeps every configured value. Pass `--update-docs` or `--update-skills` to answer a question yes without asking (`--update-skills` also clears the framework version mismatch warning), or `--force` to answer every question yes. `init` never writes or touches the coding guidelines; the project bootstrap writes them. Generated agents and skills carry the configured folder and branches, so the development and bug-fix loops take no other integration branch per run; re-run `ai-team init --update-skills --update-docs` after changing any of them, rather than editing the generated files by hand.

The `ai-process/` specification documents are not exported. They live in the AI team definition meta-repository and serve as the authoritative spec for the rules the agents and skills implement. You do not need them in your project.

The exported files are package-owned: `init` writes them from the sources in the CLI package (`cli/src/ai_team/init/sources/`). The framework's agents, skills and project skeleton are changed in those sources, never in the exported copies (see [`cli/docs/usage.md`, How to maintain the init sources](../cli/docs/usage.md#how-to-maintain-the-init-sources)).

### Step 3: Fill In Your Project's AGENTS.md

Fill in the `AGENTS.md` in your project root. `AGENTS.md` is the only generated guidance file, and the one `ai-team check-layout` level 3 requires. The test instructions in this file are especially important: `dev-loop` starts baseline command discovery from root project guidance, then follows clear references to project-local docs such as the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`), README files, build configuration, or other documented test instructions. If no automated baseline command is documented, or the available guidance is ambiguous, `dev-loop` will ask the product owner for the intended command or for explicit confirmation that no automated baseline test is available before claiming a task.

The Step 2 command created a starter root `AGENTS.md` (`--create-root-guidance`) if it was missing; if you ran `init` without that flag, create the file yourself with the headings below. Request it on that first `init` run; on an initialized project, `--create-root-guidance` adds it later if missing. An existing root `AGENTS.md` is never overwritten unless `--force` is also set: `--force` alone prompts in interactive mode and leaves it untouched with `--no-interactive`, while `--force --create-root-guidance` overwrites it without prompting. Every file `init` creates is reported on stdout as `WROTE: <path>` (`WOULD WRITE` in a dry run) and every file it replaces as `OVERWROTE: <path>` (`WOULD OVERWRITE` in a dry run). The tracker folder it creates is reported as `CREATED: <path>` (`WOULD CREATE` in a dry run) and the root `.gitignore` it adds the tracker rule to as `UPDATED: <path>` (`WOULD UPDATE` in a dry run). Only an adoption lists kept files, on stderr: the existing agent, skill and project-skeleton files its overwrite question kept. Kept root guidance is not listed, and an upgrade lists no kept files.

The starter `AGENTS.md` follows the root guidance template in the CLI package (`cli/src/ai_team/init/sources/root/AGENTS.md`). `ai-team check-layout` requires these `##` sections in the file: `Build and Install`, `Test`, `Run`, `Lint and Format`, and `Key Conventions`. If you write the file by hand, use the same headings and fill in your project's commands and conventions.

### Step 4: Customize for Your Stack

**Baseline test instructions** — Fill in the command agents should run to execute the test suite. Put it in root guidance (`AGENTS.md`) or clearly reference a project-local doc that contains it. `dev-loop` reads project guidance at startup; if the command is missing or ambiguous, the loop asks for product owner clarification before claiming a task. If your project has no automated tests, state that explicitly so the loop can record the confirmation and continue.

**Test sets** — The framework fixes only the regression suite: the tests tasks deliver, run before every merge into the integration branch. Give it a global time limit, so a hang is a failure, and one shared test support (setup, waiting, cleanup) that every test uses. Any other test set (performance, stress, soak, a full browser matrix) is the project's own: the project guidance says which exist, the command for each, and when each runs. A spec criterion may name the project's own tests as its verification; it then gets no task. A project with only the regression suite says so in one line.

**Coding guidelines** — `ai-team init` does not scaffold them. The project bootstrap (see Step 6) writes them once S-000 is approved, to the document the project guidance names (default `docs/development/coding_guidelines.md`), with project-specific rules:
- Stack and framework conventions.
- Formatter, linter, and dependency policy.
- Naming conventions and file layout.
- Testing conventions, the shared test support and where test fixtures live.
- The test sets, the command for each and when each runs (see Test sets above).
- Any commands not already listed in `AGENTS.md`.

The framework's general, language-agnostic coding standards are already built into the exported agents and skills; this file only adds your project's rules.

**`.claude/settings.json`** — Configure permissions for your project. Every agent runs the `ai-team` CLI through Bash, so allow it, and add your own build and test commands:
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

1. **Directory structure**: All exported files and project folders exist. Artifact templates are bundled in the CLI and are not copied into the project.
   ```bash
   ls .claude/agents/developer.md
   ls .claude/skills/new-task/SKILL.md
   ls -d ai-team/specs ai-team/decisions ai-team/docs
   ls .ai-team.toml
   ```

2. **Slash commands work**: Run `/status-report` — it should produce an empty report with zero counts.

3. **Create a test task**: Run `/new-task` and verify a file appears in the `tasks/` folder of the tracker (`ai-team tracker path`) and that `git status` stays clean.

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
