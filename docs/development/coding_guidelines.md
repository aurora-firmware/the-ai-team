# Project Coding Guidelines

This document extends the framework coding standards in `ai-process/guidelines/coding_standards.md` with the rules for this repository's CLI in `cli/` and its pi extension in `extension/`. Stack, Formatting and Lint, and Testing are about the CLI.

## Stack

- Python 3.14 or newer (`requires-python = ">=3.14"` in `cli/pyproject.toml`).
- `uv` manages the environment and the lock file. Run every tool through `uv run` from `cli/`.
- The CLI declares no runtime dependency: it uses the Python standard library only ([ADR-007](../ai-team/decisions/ADR-007-the-cli-depends-on-the-python-standard-library-only.md)). Adding one needs an ADR that supersedes ADR-007. Development tools go in the `dev` dependency group.
- A command is a function that takes the parsed arguments and is named in the command table of `cli/src/ai_team/cli.py`. It fails by raising `CliError`. `core/` imports no command.
- Frontmatter is read and written only through `core/frontmatter.py`.

## Formatting and Lint

- Ruff is the formatter and linter, configured in `cli/pyproject.toml`: target `py314`, line length 88, lint rules `E`, `F`, and `I` (import sorting), with `E501` ignored.
- Check with `uv run ruff format --check .` and `uv run ruff check .` from `cli/`.

## Testing

- Tests use pytest and live in `cli/tests/`.
- Run them with `uv run pytest` from `cli/`.

## The pi Extension

- TypeScript in strict mode, in syntax Node runs by removing the types: no `enum`, `namespace` or parameter properties. pi and the tests load the source as it is; there is no build.
- Import what pi supplies from `@earendil-works/pi-coding-agent`, `@earendil-works/pi-tui` and `typebox`, and add no runtime dependency.
- Treat what comes from a file, a command or a session entry as `unknown`, and check it before use. No `any`, and no type assertion where a check would do.
- A tool fails by throwing an error the agent can act on.
- Decisions are pure functions, apart from the code that calls pi, so unit tests reach them without a stand-in for pi.
- Agent and skill text is read from `plugin/`, never written in the code.
- The commands and the test set-up are in [`tech_stack.md`](tech_stack.md#the-pi-extension-s-012-adr-006) and [`architecture.md`](architecture.md#the-pi-extension-s-012).
