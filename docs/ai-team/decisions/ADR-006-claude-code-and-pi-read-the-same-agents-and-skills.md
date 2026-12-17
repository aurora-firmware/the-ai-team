---
id: ADR-006
title: Claude Code and pi read the same agents and skills
status: accepted
created: '2026-12-17'
supersedes: ADR-005
---

# ADR-006: Claude Code and pi read the same agents and skills

## Context

ADR-005 makes the Claude Code plugin the only source of the agents and skills, the only route by which they reach a project, and Claude Code the only agent tool.
S-012 brings the process to the pi agent: the product owner decided on 2026-12-17 that pi is a second supported agent tool and that every text exists once.
Claude Code loads no file outside the plugin's folder, while a pi package may read any file of the repository it is installed from.

## Decision

Claude Code and pi are the two supported agent tools, and no other is.
The agents live once in `plugin/agents/` and every skill once in `plugin/skills/<name>/`. Claude Code gets them through the plugin, and pi through a pi package that is this repository, whose code in `extension/` reads those same files at run time. Nothing exports, copies, links or generates them anywhere else.
The agent and skill text names no agent tool, except in one place in `using-ai-team` that says, for each tool, how a role is started, continued and ended. The frontmatter stays in Claude Code's form, and the extension translates the parts it needs.

These parts of ADR-005 stay as they were: root `AGENTS.md` is the only guidance file; the project skeleton and the root guidance template are assets of the `setup` skill; the CLI package holds only the artifact templates its `new` commands use; and agents preload their skills, and `using-ai-team` names them, as `ai-team:<name>`.
ADR-005 is superseded.

## Consequences

- A change to an agent or skill reaches both tools from one file, and must work in both before a release.
- The plugin, the extension and the CLI ship from one tag with one version, the one in `plugin/.claude-plugin/plugin.json`. The extension runs the CLI through the plugin's launcher.
- The repository root holds a `package.json`, because pi reads a package's manifest only there.
- The repository gains TypeScript code, its type check and its tests, and CI needs Node.
- The extension depends on pi's extension interface, which can change between pi releases. Its tests run against one fixed pi version, raised on purpose.
- Skill frontmatter that only Claude Code acts on (`allowed-tools`, `effort`, `argument-hint`) has no effect in pi.
- A third agent tool needs a new decision and a route of its own.

## Alternatives Considered

- **Keep Claude Code as the only agent tool (ADR-005):** the product owner wants to run the process in pi.
- **Move the text to a folder shared by both tools, outside `plugin/`:** Claude Code refuses a plugin path that leaves the plugin's folder, so the plugin would need a copy or a build step.
- **A copy of the process skills written for pi:** rejected by the product owner, because the two texts would drift.
- **Generate each tool's text from one source:** adds a build step and generated files to keep in step, when both tools can read the same file.
