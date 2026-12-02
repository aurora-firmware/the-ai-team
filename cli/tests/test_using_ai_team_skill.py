"""Issue #29: the using-ai-team meta-skill."""

from __future__ import annotations

import re

from tests.source_paths import skill_frontmatter


def test_frontmatter_matches_skill_authoring_rules():
    header = skill_frontmatter("using-ai-team")

    assert "name: using-ai-team" in header
    description = re.search(r"^description: (.+)$", header, re.MULTILINE)
    assert description and len(description.group(1)) <= 1024
