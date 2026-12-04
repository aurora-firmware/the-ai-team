"""Tests over the setup skill's assets in the plugin."""

from __future__ import annotations

import re

from ai_team.core.layout import (
    SKELETON_FOLDERS,
    STARTER_GUIDANCE_PLACEHOLDERS,
    _content_lines,
    _markdown_sections,
)
from tests.plugin_paths import AGENTS, SETUP_ASSETS, SKILLS, skill_frontmatter

SKELETON = SETUP_ASSETS / "project"
ROOT_GUIDANCE = SETUP_ASSETS / "root" / "AGENTS.md"
ROLES = ["architect", "developer", "planner", "reviewer"]
SKILL_SUPPORTING_FOLDERS = {"assets", "references", "scripts"}


def test_skeleton_holds_exactly_the_empty_lifecycle_skeleton_ac_1() -> None:
    files = sorted(
        path.relative_to(SKELETON).as_posix()
        for path in SKELETON.rglob("*")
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
        assert (SKELETON / leaf / ".gitkeep").read_bytes() == b""


def test_skeleton_gitignore_ignores_the_lock_sentinel_ac_1() -> None:
    lines = (SKELETON / ".gitignore").read_text(encoding="utf-8").splitlines()

    assert ".ai-team.lock" in lines


def test_skeleton_folders_equal_the_skeleton_directories_ac_2() -> None:
    folders = {path.name for path in SKELETON.iterdir() if path.is_dir()}

    assert folders == set(SKELETON_FOLDERS)


def test_root_guidance_required_sections_hold_only_placeholder_lines_ac_3() -> None:
    sections = _markdown_sections(ROOT_GUIDANCE.read_text(encoding="utf-8"))

    for heading, placeholders in STARTER_GUIDANCE_PLACEHOLDERS.items():
        assert heading in sections, f"missing section '{heading}'"
        assert _content_lines(sections[heading]) <= placeholders, heading


def test_cli_package_holds_no_skeleton_and_no_root_guidance_ac_4() -> None:
    sources = SETUP_ASSETS.parents[3] / "cli" / "src" / "ai_team" / "init" / "sources"

    assert not (sources / "project").exists()
    assert not (sources / "root").exists()


def _field(frontmatter: str, key: str) -> str:
    match = re.search(rf"^{key}:[ \t]*(.*)$", frontmatter, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _agent_frontmatter(role: str) -> str:
    text = (AGENTS / f"{role}.md").read_text(encoding="utf-8")
    match = re.match(r"---\n.*?\n---(?=\n)", text, re.DOTALL)
    assert match, f"{role}.md has no leading frontmatter block"
    return match.group(0)


def _required_skills() -> set[str]:
    names: set[str] = set()
    for role in ROLES:
        names |= {
            name.removeprefix("ai-team:")
            for name in _field(_agent_frontmatter(role), "skills").split()
        }
    for skill_dir in SKILLS.iterdir():
        granted = _field(skill_frontmatter(skill_dir.name), "allowed-tools")
        names |= set(re.findall(r"Skill\(([a-z0-9-]+)\)", granted))
    return names


def test_plugin_agents_hold_one_real_file_per_role_ac_1() -> None:
    assert sorted(path.name for path in AGENTS.iterdir()) == [
        f"{role}.md" for role in ROLES
    ]
    for path in AGENTS.iterdir():
        assert path.is_file() and not path.is_symlink()


def test_plugin_holds_a_skill_folder_for_every_preloaded_or_granted_skill_ac_1() -> (
    None
):
    required = _required_skills()

    assert required
    for name in sorted(required):
        assert (SKILLS / name).is_dir(), f"no plugin skill folder for '{name}'"


def test_plugin_skill_folders_hold_a_named_skill_md_and_only_supporting_folders_ac_2() -> (
    None
):
    skill_dirs = sorted(SKILLS.iterdir())

    assert skill_dirs
    for skill_dir in skill_dirs:
        assert skill_dir.is_dir(), f"not a skill folder: {skill_dir}"
        assert (skill_dir / "SKILL.md").is_file(), f"{skill_dir.name} has no SKILL.md"
        assert _field(skill_frontmatter(skill_dir.name), "name") == skill_dir.name
        others = {entry.name for entry in skill_dir.iterdir()} - {"SKILL.md"}
        assert others <= SKILL_SUPPORTING_FOLDERS, (
            f"skill '{skill_dir.name}' holds unexpected entries: "
            f"{sorted(others - SKILL_SUPPORTING_FOLDERS)}"
        )


def test_cli_source_tree_holds_no_init_package_ac_3() -> None:
    assert not (SETUP_ASSETS.parents[3] / "cli" / "src" / "ai_team" / "init").exists()
