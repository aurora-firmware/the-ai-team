#!/usr/bin/env bash
# SessionStart hook: in an ai-team project, tells Claude about anything that
# stops the plugin's CLI from matching the project, and about copies of the
# agents and skills that ai-team 1.x exported. Prints nothing otherwise,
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
notes=()

installed="$(command -v ai-team 2>/dev/null || true)"
if [[ -n "$installed" && "$installed" != "$plugin_root/bin/ai-team" ]]; then
  notes+=("The \`ai-team\` command runs the CLI installed at $installed, not the plugin's ai-team ${plugin_version}.")
elif ! command -v uvx >/dev/null 2>&1; then
  notes+=("The plugin's \`ai-team\` command needs uv, which is not on PATH. Tell the product owner to install uv (https://docs.astral.sh/uv/) before any ai-team command is run.")
fi

# Notice for projects exported by ai-team 1.x; delete this function and its
# call once those projects have moved on.
note_exported_copies() {
  local path name folders=()
  for path in "$plugin_root"/agents/*.md; do
    name="$(basename "$path" .md)"
    [[ -f "$root/.claude/agents/$name.md" ]] && { folders+=(".claude/agents/"); break; }
  done
  for path in "$plugin_root"/skills/*/; do
    name="$(basename "$path")"
    [[ -d "$root/.claude/skills/$name" ]] && { folders+=(".claude/skills/"); break; }
  done
  [[ ${#folders[@]} -eq 0 ]] && return
  local joined="${folders[0]}"
  [[ ${#folders[@]} -gt 1 ]] && joined="${folders[0]} and ${folders[1]}"
  notes+=("The ai-team agents and skills now come from the plugin. ${joined} of this project hold copies that can be deleted.")
}
note_exported_copies

[[ ${#notes[@]} -eq 0 ]] && exit 0
printf 'ai-team plugin: %s\n' "${notes[@]}"
exit 0
