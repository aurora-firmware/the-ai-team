# Tech Stack

Answers to the Decisions needed of the development-infrastructure components in
[S-000](../ai-team/specs/S-000-system-overview.md). This repository is brownfield:
these answers record the setup that already exists.

## Development environment

- **Language and version.** Python 3.14 or newer (`requires-python = ">=3.14"` in
  `cli/pyproject.toml`).
- **Reproducing the environment.** [mise](https://mise.jdx.dev/) installs the tools
  in `mise.toml`: Python 3.14 and the latest `uv` (not pinned). `uv sync` in `cli/` creates the
  virtual environment from `cli/uv.lock`, including the `dev` dependency group.
  The package version comes from git tags through `hatch-vcs`, so a checkout needs
  its tags.
- **Settings and environment values.**
  - `.ai-team.toml` holds this repository's framework settings. The CLI has no
    default for the four required keys (project folder, tracker folder, integration
    branch and release branch), so a command that needs one fails without it.
    Here the project folder is `docs/ai-team`, the tracker folder `.ai-team`,
    the integration branch `dev-agent` and the release branch `main`.
  - The released CLI that manages this repository's artifacts is the `ai-team`
    command of the Claude Code plugin, which runs the release wheel of the plugin's
    version through `uvx`. The CLI run from source (`uv run ai-team` from `cli/`)
    tries out changes. Its session check notes an `ai-team` on the `PATH` that is not
    the plugin's, which is expected while a change is tried.
  - `UV_CACHE_DIR` may point at a writable folder (for example under `/tmp`) where
    the default `uv` cache is not writable.
  - `AI_TEAM_ROOT` overrides project-root detection (see `cli/docs/usage.md`).
- **Files kept out of version control.** `.gitignore`: the local agent folders
  (`.claude`, `.agents`, `.pi`), Python caches and wheels, root-level
  `pr-*-review.md` reports, the local tracker `/.ai-team/`, the scratch folder
  `/.tmp/` and `/mise.local.toml`. `docs/ai-team/.gitignore` is the scaffold's
  the skeleton's: it ignores the `.ai-team.lock` sentinel and the status reports that
  `ai-team report` writes to `docs/ai-team/docs/reports/`.
- **Remote.** A remote is required. The repository is hosted on GitHub as
  `aurora-firmware/the-ai-team` and is reached as `origin`. Access is confirmed when
  `git ls-remote --heads origin` lists at least one branch.

## Test tooling

- **Test harness.** pytest, in `cli/tests/`.
- **Formatting and lint.** Ruff, configured in `cli/pyproject.toml`: target `py314`,
  line length 88, lint rules `E`, `F` and `I`, with `E501` ignored. An optional
  pre-commit hook (`bash cli/scripts/install-hooks.sh`) runs the format check.
- **Commands** (from `cli/`), all of which must pass before work is complete:
  - `uv run pytest`
  - `uv run ruff format --check .`
  - `uv run ruff check .`

## CI pipelines

- **Service and runners.** GitHub Actions (`.github/workflows/ci.yml`) on
  self-hosted Docker runners, in the `ghcr.io/astral-sh/uv:python3.14-trixie-slim`
  container. The container brings `uv` and Python 3.14 together, so the shared
  runner needs only Docker and network access, and no job installs project-specific
  tools on it. It replaced provisioning `uv` with the `astral-sh/setup-uv` action
  (CR-003). Ruff runs with the rules in `cli/pyproject.toml` and no inline
  overrides.
- **Triggers.** Every pull request, pushes to `main`, and version tags
  (`X.Y.Z` or `X.Y.Z-label`).
- **Checks that block a merge.** The `lint` job (ruff format check, ruff lint, and
  `cli/docs/commands.md` up to date with `gen_docs.sh`, and the Claude Code plugin's
  JSON files parse and its scripts are executable and parse) and the `test` job (pytest).
- **Releases.** On a version tag, after `lint` and `test` pass, the `release` job
  checks that the tag equals the `version` in `plugin/.claude-plugin/plugin.json`,
  builds the wheel and sdist with `uv build` (a `-label` suffix becomes a PEP 440
  local version) and publishes a GitHub Release with the wheel, the sdist and
  `cli/docs/commands.md`, with generated release notes.
- **Plugin tests and checks (S-011; ADR-006).** S-010's two checks are the whole
  pipeline. The `lint` job's plugin step parses the plugin's JSON files
  (`.claude-plugin/marketplace.json`, `plugin.json`, `hooks.json`), runs `bash -n` on
  `plugin/bin/ai-team` and `plugin/hooks/session-start.sh`, and tests that both are
  executable. The tests over the plugin's files are pytest tests in `cli/tests/`, run
  by the `test` job, which has `bash` and `git`: the plugin structure (agents, skill
  folders, the setup skill's skeleton and root guidance template), the agents' and
  skills' frontmatter, the session-start check, which runs against a fixture
  project, and the launcher, which runs with stand-ins for `curl` and uv.
  `cli/tests/plugin_paths.py` is where the tests find the
  plugin. `claude plugin validate` is not run in CI, whose container has no Claude
  Code; the maintainer runs it before a release. The wheel holds no agents or skills,
  and the plugin version, which the product owner sets at the release, must equal the
  tag. `cli/scripts/gen_docs.sh` regenerates `cli/docs/commands.md` from the CLI's
  commands and help text.

## The pi extension (S-012; ADR-006)

The design is in [`architecture.md`](architecture.md#the-pi-extension-s-012).

- **Language and runtime.** TypeScript, which pi loads without a build. Development and
  CI use Node 24, added to `mise.toml`; pi 1.10.0 itself needs 22.19 or newer. The code
  keeps to the syntax Node can run by removing the types.
- **Packages.** npm, with `package-lock.json` committed and `/node_modules/` ignored. The
  packages pi supplies (`@earendil-works/pi-coding-agent`, `@earendil-works/pi-tui`,
  `typebox`) are `peerDependencies` with `*`. For development they are also
  `devDependencies` at the exact versions of pi 1.10.0, beside `typescript` and
  `@types/node`. pi installs a package without its development dependencies. A newer pi is
  taken by raising these versions in a change of its own.
- **Type check.** `npm run check`: `tsc` in strict mode with no output, over the code and
  the tests. There is no second formatter or linter.
- **Tests.** `npm test`: Node's own test runner, which needs no test package. They need
  `git`, `tmux`, `less`, `uv` and a synced `cli/` environment.
- **Commands** (from the repository root), which must pass besides those of `cli/`:
  `npm ci` once, then `npm run check` and `npm test`.
- **CI.** The container and the two checks stay as they are (S-010). Both jobs add Node
  with `actions/setup-node` and run `npm ci`. `lint` then runs `npm run check`. `test` also
  installs `tmux` and `less`, and runs `npm test` after `uv sync` and before `uv run pytest`, which
  stays the last step and also runs when `npm test` failed, so one run reports both. The
  `release` job is unchanged: pi installs from the tag, so nothing is added to a release.
- **Programs for reading beside the conversation (CR-014).** `less`, with `tmux` or
  `x-terminal-emulator`, all found on the user's `PATH`; with none of them `/open` shows the document
  inside pi. The tests need `less` too, so the `test` job installs it beside `tmux`.
- **Rejected.** A third CI job: S-010 names two checks and makes a release wait for those
  two. A container with both Node and uv: one more image to build and keep. Debian's
  `nodejs` package: too old for pi. Vitest: a dependency for what Node already does.

## The launcher's uv (CR-016)

The design is in [`architecture.md`](architecture.md#the-launcher-fetches-uv-when-it-is-missing-cr-016).

- **uv when none is on the `PATH`.** One pinned uv release from uv's GitHub releases:
  the static `musl` build on Linux and the `apple-darwin` build on macOS, on x86-64 and
  arm64. Its version and the four SHA-256 checksums are written in `plugin/bin/ai-team`
  and updated by hand.
- **Tools the launcher uses for the download.** `curl`, `tar` with gzip, `mktemp`, and
  `sha256sum`, or `shasum` on macOS. All run under bash 3.2. Nothing is added to the
  plugin, the extension or CI.
- **Tests.** pytest in `cli/tests/`, with a stand-in `curl` and a fixture archive. No
  network.

## Command reference generation

- **Generator.** `cli/scripts/gen_docs.sh` adds the generated-file header and runs
  `cli/scripts/commands_md.py`, a script of this repository. It imports
  `build_parser()` from `ai_team.cli` and writes, for the program and then each command
  group and command in the parser's order, a heading with the full command and the
  parser's `format_help()` in a `text` block. It replaced `typer-cli` when the CLI moved
  to `argparse` (CR-017, ADR-007).
- **Same output everywhere.** The script sets `COLUMNS=100` before it formats, so the
  width does not depend on the terminal. `argparse` help is the same for one Python
  minor version; the CI container and `mise.toml` both use 3.14.
- **Invocation.** The script imports the module `ai_team.cli`, not the installed
  `ai-team` console script, so generation does not depend on an installed script
  (CR-003).

## The CLI on the standard library (CR-017; ADR-007)

The design is in [`architecture.md`](architecture.md#the-cli-on-the-standard-library-cr-017).
The CLI's wheel declares no runtime dependency: `argparse` for the command line, plain
text output, and modules of its own for frontmatter (`core/frontmatter.py`) and file
names (`core/slug.py`). The `dev` dependency group holds pytest and Ruff only. The tests
drive the CLI in-process through `cli/tests/cli_runner.py`, a runner of their own.

## Internal documentation

- **Where architecture and technology choices live.** In `docs/development/`:
  [`architecture.md`](architecture.md) and this file. Contracts live in the specs
  and ADRs under `docs/ai-team/`; these documents describe the current setup and
  never restate them.
- **Who keeps them current.** Whoever changes the setup they describe updates them
  in the same change.
- **The other internal documents** are indexed in
  [`docs/development/AGENTS.md`](AGENTS.md).
