# Customization Guide

This guide explains what to adapt when adopting the AI team framework for your project.

## What the Plugin Provides As-Is

The ai-team plugin is the only source of the agents and skills, for both supported agent tools, Claude Code and pi.
Claude Code loads them from the installed plugin, namespaced as `ai-team:<name>` (for example `ai-team:dev-loop` and `ai-team:developer`); the pi extension reads the same files from its own install and offers the skills as `/ai-team:<name>` commands.
Nothing is copied into your project.
They are generic and work for any project without modification:

| Category | Where it comes from |
|---|---|
| **Agent definitions** | The plugin's `agents/` — roles are universal |
| **Skill definitions** | The plugin's `skills/` — procedures are language-agnostic |
| **Action skills** | Action skills in the plugin's `skills/` |

Updating the plugin (`/plugin update`) or the extension (`pi update --extensions`) is how your project gets a newer version of them.

The `ai-process/` specification documents (process docs, guidelines, architecture docs) are **not** shipped. They live in the AI team definition meta-repository and serve as the authoritative spec for the rules that agents and skills implement. Your project does not need them; the agent and skill files already embed the rules they need to execute.

## What to Customize

Artifact templates (for example task, bug, spec, and ADR templates) are bundled in the `ai-team` CLI and rendered by commands such as `ai-team task new`. They are not copied into your project and there is no project-level override, so changing a template means changing `cli/src/ai_team/templates/` in the framework.

The plugin's agents and skills are not edited per project: a plugin update replaces them.
Project-specific rules go in the project's own documents (below), and project-specific procedures go in skills of your own ([Extending the Framework](#extending-the-framework)).

The project settings, the project skeleton and the root `AGENTS.md` are written by the plugin's setup skill, `/ai-team:setup`.
It asks you for the four settings `.ai-team.toml` must hold, none of which has a default: `[project] dir`, `[tracker] dir`, `[git] integration_branch` and `[git] release_branch`.
The files it writes are yours to edit.
Re-running it after a plugin update keeps every setting already recorded, asks only for missing ones, and for each file it ships whose project copy differs, shows the difference and replaces it only when you say yes.

### Must Customize

**`AGENTS.md`** — Your project's identity:
- Add a title and a short description of your project above the sections.
- Add your tech stack, repository layout, and the specific build/run/test/lint commands agents should use.
- Point agents to project-local conventions, including the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`) if present.
- Keep the five sections `ai-team check-layout` requires: `## Build and Install`, `## Test`, `## Run`, `## Lint and Format`, and `## Key Conventions`.

**`README.md`** — Your project's README:
- Write a new README describing your actual project, not the framework.
- Reference the framework workflow in a "Development Process" section.

**Project-local coding guidance** — Stack-specific rules:
- The framework's general, language-agnostic coding standards are built into the plugin's agents and skills; you do not edit them.
- Put project-specific coding rules in the coding guidelines the project guidance names (default `docs/development/coding_guidelines.md`), referenced by your `AGENTS.md`.
- Include formatter, linter, test framework, dependency policy, naming conventions, file layout, and framework conventions there.
- Agents and skills should discover these details from the target project instead of relying on hardcoded defaults in the framework.

**Verification commands** — Project-specific commands:
- Define build, run, lint, test, and integration verification commands in `AGENTS.md`, task files, README, or project-local docs.
- The integration procedure reads these commands from the project; it should stop and ask if it cannot determine the correct command.
- Name the project's own test sets beyond the regression suite (performance, stress and others), the command for each and when each runs, as the [setup guide](setup_guide.md#step-4-customize-for-your-stack) describes. The framework decides none of this.

### Root AGENTS.md

`/ai-team:setup` offers to create one root-level guidance file from a starter template when the project has none, and creates it only when you say yes.
`AGENTS.md` is the only root guidance file it writes:

- **`AGENTS.md`** (repo root) — read by the dev-loop and the agents. It documents
  the build, test, run, and lint commands and the conventions for your project.
  The dev-loop reads this file before starting any session so agents can run
  your tests without guessing.

The starter comes from the setup skill's root guidance template
(`plugin/skills/setup/assets/root/AGENTS.md` in the framework repository) and uses the five sections
`ai-team check-layout` requires: `## Build and Install`, `## Test`, `## Run`,
`## Lint and Format`, and `## Key Conventions`.

#### What it's for

This file gives AI tools the project-specific context they cannot infer from
source code alone: how to install dependencies, how to run the test suite, how
to lint, and what environment assumptions apply. Without it, agents fall back
to guessing — or stop and ask, slowing down the loop.

#### The command sections

The dev-loop reads `## Test` for the baseline verification command; agents use
the other sections for build, run, and lint commands. For example:

```markdown
## Test

\`\`\`bash
uv run pytest
\`\`\`

## Lint and Format

\`\`\`bash
uv run ruff format --check .
uv run ruff check .
\`\`\`
```

Keep these sections accurate. If a command changes (new linter added,
test runner changed), update `AGENTS.md` in the same commit.

#### Workflow after `/ai-team:setup` creates it

1. Open the generated `AGENTS.md` from the starter template.
2. Replace the generic `# Project Guidance for Claude` title and introduction with your project's name and description.
3. Fill in your actual commands under `## Build and Install`, `## Test`,
   `## Run`, and `## Lint and Format`.
4. Add your tech stack, repo layout, and any agent-facing conventions under
   `## Key Conventions`.
5. Commit the file. It is yours to maintain — re-running `/ai-team:setup`
   shows the difference from the template and replaces the file only when you
   say yes.

### Changing the Process

The agent roles, quality gates and escalation thresholds are defined by the framework's `ai-process/` documents, which are not shipped, and carried out by the plugin's agents and skills. The workflow expects all four agents (Planner, Architect, Developer, Reviewer): the procedures hand work to each of them by name (the loops spawn the Developer, Reviewer and Architect, and Gate 2 runs between the Planner and the Architect).

To change the gate model, the escalation thresholds or the set of roles, change the framework itself: update `ai-process/` first, then the agents and skills that implement it, as described in the framework's README ("Contributing to This Project"). The plugin's agents and skills cannot be changed for one project: a change to them is a change to the plugin, and reaches projects in a plugin release.

## Extending the Framework

### Adding New Agent Roles

A project's own agents and skills live in its `.claude/agents/` and `.claude/skills/`, next to the plugin's, under names the plugin does not use.
The pi extension reads only the plugin's roles and skills, so these are for Claude Code.

Use `guides/agent_template.md` as a reference. Common additions:
- **DevOps agent** — manages CI/CD, deployment, infrastructure.
- **Documentation agent** — writes user-facing docs, API references.
- **Security agent** — dedicated security review, dependency auditing.

### Adding New Skills

Create a new directory under `.claude/skills/<name>/` with a `SKILL.md` file. Common additions:
- **Database migration** — schema changes with rollback procedures.
- **API design** — REST/GraphQL endpoint design following project conventions.
- **Performance profiling** — identify and fix performance bottlenecks.

### Adding New Action Skills

Create a new directory under `.claude/skills/<name>/` with a `SKILL.md` file. Reference existing skills as examples.

## Retrofitting Into an Existing Project

If you have an existing codebase:

1. Follow the setup guide to create the directory structure alongside your existing code. `/ai-team:setup` writes only the files that are missing; for each file it ships that already exists with different content, it shows the difference and replaces it only when you say yes.
2. Your existing source code stays where it is — the framework directories are additive.
3. Write or update `AGENTS.md` so agents can find project commands and repository layout.
4. Migrate existing issues/tasks by creating a task for each open item with `ai-team task new`, or a bug with `ai-team bug new`. They land in the local tracker as `pending` tasks or `open` bugs that the loops can pick up; split a task or turn it into a change-request later when it needs planning.
5. Write the S-000 system overview spec — what the project is for and how it divides into components (`ai-team spec new --overview` or the `new-system-overview` skill), and get it approved. A project that has already released `1.0.0` is in the Evolution phase, and its S-000 carries no MVP marks ([product phases](../ai-process/processes/product_phases.md)).
6. Run the project bootstrap after S-000 is approved (the bootstrap spec, `ai-team spec new --bootstrap`): its tasks fill in the project guidance and the coding guidelines (the document the project guidance names, default `docs/development/coding_guidelines.md`), instead of you writing them by hand.
7. Create an ADR in the project folder's `decisions/` documenting the decision to adopt this framework.
