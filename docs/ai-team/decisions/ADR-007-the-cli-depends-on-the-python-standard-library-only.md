---
id: ADR-007
title: The CLI depends on the Python standard library only
status: accepted
created: '2026-12-18'
---

# ADR-007: The CLI depends on the Python standard library only

## Context

CR-017: the product owner wants the `ai-team` CLI lighter and on standard-library modules where possible.
The wheel declares Typer, Rich, `ruamel.yaml`, `tomli-w` and `python-slugify`, which bring twelve packages (about 12 MB) for a tool that reads and writes small text files, and Typer, Rich and `ruamel.yaml` take most of the 90 to 130 ms the CLI needs to import (measured with `python -X importtime` on 2026-12-18).

## Decision

The wheel of the `ai-team` CLI declares no runtime dependency.
It uses `argparse` for the command line, prints plain text, reads and writes frontmatter with a module of its own for the subset the artifacts use, and makes file names with a slug function of its own.
Development tools (pytest, Ruff) stay in the `dev` dependency group. A new runtime dependency needs an ADR that supersedes this one.

## Consequences

- `uvx` installs one package, and a command imports only the modules it runs.
- The frontmatter module reads only the stated subset; a file outside it is a `frontmatter-invalid` finding, never a crash.
- The help layout is `argparse`'s, and the command reference is generated from the `argparse` parser by a script of this repository, with no tool beyond the CLI's own code.
- The project maintains the frontmatter, slug and table code that the libraries provided.

## Alternatives Considered

- **Keep the libraries:** the product owner chose the standard library (CR-017).
- **PyYAML instead of `ruamel.yaml`:** still a dependency, and it drops comments on a write.
- **`typer-slim` instead of Typer:** still a dependency, through Click.
