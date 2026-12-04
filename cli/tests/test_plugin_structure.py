"""Tests over the setup skill's assets in the plugin."""

from __future__ import annotations

from ai_team.core.layout import (
    SKELETON_FOLDERS,
    STARTER_GUIDANCE_PLACEHOLDERS,
    _content_lines,
    _markdown_sections,
)
from tests.plugin_paths import SETUP_ASSETS

SKELETON = SETUP_ASSETS / "project"
ROOT_GUIDANCE = SETUP_ASSETS / "root" / "AGENTS.md"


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
