---
id: ADR-005
title: The Claude Code plugin is the only source and route of the agents and skills
status: superseded
created: '2026-12-04'
supersedes: ADR-003
---

# ADR-005: The Claude Code plugin is the only source and route of the agents and skills

## Context

ADR-003 made Claude the only export target: `ai-team init` copies the agents and skills from the CLI package into each project's `.claude/` and generates `AGENTS.md` as the only guidance file.
S-011 removes `ai-team init` and makes the Claude Code plugin the only copy of the agents and skills, because a project's exported copy drifted from the plugin that already runs the CLI of its own version.
ADR-003's decision names the export by `init` as the mechanism, so it would no longer be true, while its tool choice (Claude only, no Codex) still holds.

## Decision

The agents live once in `plugin/agents/` and every skill once in `plugin/skills/<name>/`, and the Claude Code plugin, installed from the repository's marketplace, is the only route by which they reach a project; nothing exports, copies, links or generates them anywhere else.
Claude Code stays the only agent tool, with no Codex support, and root `AGENTS.md` stays the only guidance file. The project skeleton and the root guidance template are assets of the plugin's `setup` skill; the CLI package keeps only the artifact templates its `new` commands use.
ADR-003 is superseded; its surviving rule, that no skill sets `disable-model-invocation`, is owned by ADR-004.

## Consequences

- Installing or updating the plugin is how a project gets or updates its agents and skills; a plugin release ships the agents, skills and CLI of one version, so no version check between them is needed.
- The CLI no longer packages, renders or exports text: `cli/src/ai_team/init/`, placeholder rendering and the export paths go, and the tests over agent and skill files read `plugin/`.
- Agent and skill text cannot be rendered per project: it names project settings by the `using-ai-team` variables, and only the setup skill's skeleton assets hold a placeholder, which the setup skill fills.
- Plugin agents get what Claude Code gives plugin agents: they ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`. A bare skill name can resolve to another skill of that name, such as Claude Code's built-in `code-review` (found by the S-011 demonstration, T-227), so the agents preload their skills as `ai-team:<name>` and `using-ai-team` tells agents to invoke `ai-team:<name>` (S-011 Assumptions).
- Projects set up with 1.x migrate once, in the breaking release 2.0.0; adding another agent tool later needs a new decision and a delivery route for that tool.

## Alternatives Considered

- **Amend ADR-003 in place:** its decision is the `init` export, which this replaces; a new record keeps the history of why each mechanism was chosen.
- **Keep the `init` export with an opt-out (CR-011, CR-012):** the definitions would have two sources.
- **Symlinks from `plugin/` to the CLI sources, or a committed copy kept equal by a test:** rejected by the product owner: the definitions must exist once.
- **A CLI setup command instead of a plugin skill:** the product owner chose the setup skill, which asks for each missing value in the session.
