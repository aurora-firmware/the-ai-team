#!/usr/bin/env bash
# SessionStart hook: in an ai-team project, tells Claude about anything that
# stops the plugin's CLI from matching the project. Prints nothing otherwise,
# and never fails the session.
set -uo pipefail

plugin_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
project_dir="${CLAUDE_PROJECT_DIR:-$PWD}"
root="$(git -C "$project_dir" rev-parse --show-toplevel 2>/dev/null || printf '%s' "$project_dir")"
config="$root/.ai-team.toml"

[[ -f "$config" ]] || exit 0

read_version() {
  sed -n 's/^[[:space:]]*'"$1"'[[:space:]]*[:=][[:space:]]*"\([^"]*\)".*/\1/p' "$2" | head -n 1
}

plugin_version="$(read_version '"version"' "$plugin_root/.claude-plugin/plugin.json")"
project_version="$(read_version framework_version "$config")"
notes=()

installed="$(command -v ai-team 2>/dev/null || true)"
if [[ -n "$installed" && "$installed" != "$plugin_root/bin/ai-team" ]]; then
  notes+=("The \`ai-team\` command runs the CLI installed at $installed, not the plugin's ai-team ${plugin_version}.")
elif ! command -v uvx >/dev/null 2>&1; then
  notes+=("The plugin's \`ai-team\` command needs uv, which is not on PATH. Tell the product owner to install uv (https://docs.astral.sh/uv/) before any ai-team command is run.")
elif [[ -n "$project_version" && -n "$plugin_version" && "$project_version" != "$plugin_version" ]]; then
  notes+=("This project's agents and skills are ai-team ${project_version} ([init] framework_version in .ai-team.toml), but the plugin runs ai-team ${plugin_version}. Tell the product owner, who can run \`ai-team init --update-skills\` to update the project to ${plugin_version}.")
fi

[[ ${#notes[@]} -eq 0 ]] && exit 0
printf 'ai-team plugin: %s\n' "${notes[@]}"
exit 0
