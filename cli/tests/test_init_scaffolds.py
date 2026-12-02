"""Tests for the package-owned sources that `ai-team init` writes into a project."""

from __future__ import annotations

from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "src" / "ai_team" / "init" / "sources"

EXPORTED_ROLES = ["architect", "developer", "planner", "reviewer"]
SKILL_SUPPORTING_FOLDERS = {"assets", "references", "scripts"}


def test_package_owned_project_gitignore_source_ignores_the_lock_sentinel() -> None:
    """B-017: sources/project/.gitignore ships the lock entry."""
    lines = (
        (SOURCES / "project" / ".gitignore").read_text(encoding="utf-8").splitlines()
    )

    assert ".ai-team.lock" in lines
    assert "docs/reports/" in lines


def test_project_source_holds_exactly_the_empty_lifecycle_skeleton() -> None:
    project = SOURCES / "project"

    files = sorted(
        path.relative_to(project).as_posix()
        for path in project.rglob("*")
        if path.is_file()
    )

    assert files == [
        ".gitignore",
        "AGENTS.md",
        "decisions/.gitkeep",
        "docs/.gitkeep",
        "specs/.gitkeep",
    ]
    for leaf in ("decisions", "docs", "specs"):
        assert (project / leaf / ".gitkeep").read_bytes() == b""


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
