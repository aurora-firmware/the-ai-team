"""The session-start hook's notice about exported copies of agents and skills (S-011 REQ-017)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.plugin_paths import PLUGIN_ROOT

HOOK = PLUGIN_ROOT / "hooks" / "session-start.sh"
SYSTEM_TOOLS = ("bash", "git", "sed", "head", "dirname", "basename")


@pytest.fixture
def tool_path(tmp_path: Path) -> str:
    """A PATH holding a stub uvx and the system tools the hook uses, and no ai-team."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "uvx"
    stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stub.chmod(0o755)
    for tool in SYSTEM_TOOLS:
        found = shutil.which(tool)
        assert found is not None, tool
        (bin_dir / tool).symlink_to(found)
    return str(bin_dir)


def make_project(tmp_path: Path, framework_version: str = "1.0.0") -> Path:
    project = tmp_path / "project"
    project.mkdir()
    (project / ".ai-team.toml").write_text(
        f'[init]\nframework_version = "{framework_version}"\n', encoding="utf-8"
    )
    return project


def run_hook(project: Path, path: str) -> str:
    env = {"CLAUDE_PROJECT_DIR": str(project), "PATH": path}
    result = subprocess.run(
        ["bash", str(HOOK)], env=env, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_notes_exported_skills_folder_ac_1(tmp_path: Path, tool_path: str) -> None:
    project = make_project(tmp_path)
    skill = project / ".claude" / "skills" / "using-ai-team"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# using-ai-team\n", encoding="utf-8")

    output = run_hook(project, tool_path)

    assert "now come from the plugin" in output
    assert ".claude/skills/" in output
    assert "can be deleted" in output
    assert ".claude/agents/" not in output


def test_prints_nothing_for_other_skills_and_older_version_ac_2(
    tmp_path: Path, tool_path: str
) -> None:
    project = make_project(tmp_path, framework_version="0.0.1")
    own_skill = project / ".claude" / "skills" / "my-own-skill"
    own_skill.mkdir(parents=True)
    (own_skill / "SKILL.md").write_text("# mine\n", encoding="utf-8")

    assert run_hook(project, tool_path) == ""


def test_names_both_folders_in_one_note_ac_3(tmp_path: Path, tool_path: str) -> None:
    project = make_project(tmp_path)
    (project / ".claude" / "skills" / "tdd").mkdir(parents=True)
    (project / ".claude" / "agents").mkdir(parents=True)
    (project / ".claude" / "agents" / "developer.md").write_text(
        "x\n", encoding="utf-8"
    )

    output = run_hook(project, tool_path)

    assert output.count("ai-team plugin:") == 1
    assert ".claude/agents/" in output
    assert ".claude/skills/" in output
