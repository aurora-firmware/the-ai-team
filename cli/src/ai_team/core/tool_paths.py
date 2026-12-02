"""Export paths shared by `init` and layout validation."""

from __future__ import annotations

# Each pair maps a subfolder of the packaged sources to its repo-relative destination.
EXPORT_PATHS: tuple[tuple[str, str], ...] = (
    ("agents", ".claude/agents"),
    ("skills", ".claude/skills"),
)

# Names never exported from the packaged sources, wherever they appear.
EXPORT_IGNORED_NAMES: frozenset[str] = frozenset({"__pycache__", ".DS_Store"})
