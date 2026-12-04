"""Tests for the package-owned sources that `ai-team init` writes into a project."""

from __future__ import annotations

from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "src" / "ai_team" / "init" / "sources"

EXPORTED_ROLES = ["architect", "developer", "planner", "reviewer"]
SKILL_SUPPORTING_FOLDERS = {"assets", "references", "scripts"}


def test_package_owned_skill_sources_hold_only_skill_md_with_frontmatter() -> None:
    skill_dirs = sorted(path for path in (SOURCES / "skills").iterdir())

    assert skill_dirs
    for skill_dir in skill_dirs:
        assert skill_dir.is_dir(), f"not a skill folder: {skill_dir}"
        skill_md = skill_dir / "SKILL.md"
        assert skill_md.is_file(), f"skill '{skill_dir.name}' has no SKILL.md"
        assert skill_md.read_text(encoding="utf-8").startswith("---\n")
        others = {entry.name for entry in skill_dir.iterdir()} - {"SKILL.md"}
        assert others <= SKILL_SUPPORTING_FOLDERS, (
            f"skill '{skill_dir.name}' holds entries init must not export: "
            f"{sorted(others - SKILL_SUPPORTING_FOLDERS)}"
        )


def test_init_sources_include_change_request_skill() -> None:
    assert (SOURCES / "skills" / "change-request" / "SKILL.md").is_file()


def test_package_owned_agent_sources_cover_each_exported_role() -> None:
    agents = SOURCES / "agents"

    assert sorted(path.name for path in agents.iterdir()) == [
        f"{role}.md" for role in EXPORTED_ROLES
    ]
    for path in agents.iterdir():
        assert path.is_file() and not path.is_symlink()
