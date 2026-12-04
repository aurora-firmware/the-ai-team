"""Location of the plugin files, for tests.

Tests read the plugin only through these paths, so a change to the plugin
layout is made here and nowhere else.
"""

from __future__ import annotations

import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parents[2] / "plugin"
AGENTS = PLUGIN_ROOT / "agents"
SKILLS = PLUGIN_ROOT / "skills"
SETUP_ASSETS = SKILLS / "setup" / "assets"


def skill_path(name: str) -> Path:
    return SKILLS / name / "SKILL.md"


def skill_text(name: str) -> str:
    return skill_path(name).read_text(encoding="utf-8")


def skill_frontmatter(name: str) -> str:
    """Return the leading `---` ... `---` block of a skill's SKILL.md."""
    match = re.match(r"---\n.*?\n---(?=\n)", skill_text(name), re.DOTALL)
    if match is None:
        raise ValueError(f"{name} SKILL.md has no leading frontmatter block")
    return match.group(0)
