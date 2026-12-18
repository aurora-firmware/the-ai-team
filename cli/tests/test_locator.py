"""
Tests for ai_team.core.locator: the project is located by its marker only.

Covers S-011 REQ-014 and REQ-015 (T-212):
  AC-1: no ``.ai-team.toml`` fails, even beside an ``ai-team/specs/`` folder.
  AC-2: ``--version`` and ``--help`` need no marker.
  AC-3: a configured project folder that does not exist fails without looking
        for a parent marker.
  AC-4: ``AI_TEAM_ROOT`` and the explicit root name the folder of the marker.
"""

from pathlib import Path

import pytest

from ai_team.cli import main
from ai_team.core.config import MarkerNotFound, ProjectFolderMissing
from ai_team.core.locator import find_project_root
from tests.cli_runner import CliRunner
from tests.project_fixtures import make_project

# ---------------------------------------------------------------------------
# The nearest marker is the project.
# ---------------------------------------------------------------------------


def test_finds_the_marker_in_the_working_directory(tmp_path):
    make_project(tmp_path)
    result = find_project_root(tmp_path)
    assert result.repo == tmp_path
    assert result.project_dir == tmp_path / "ai-team"


def test_finds_the_marker_walking_up_from_a_nested_directory(tmp_path):
    make_project(tmp_path, project_dir="docs/ai-team")
    nested = tmp_path / "src" / "pkg"
    nested.mkdir(parents=True)

    result = find_project_root(nested)

    assert result.repo == tmp_path
    assert result.specs == tmp_path / "docs" / "ai-team" / "specs"


def test_the_nearest_marker_wins_over_a_parent_marker(tmp_path):
    make_project(tmp_path, project_dir="outer")
    inner = tmp_path / "inner"
    inner.mkdir()
    make_project(inner, project_dir="inner-project")

    assert find_project_root(inner).project_dir == inner / "inner-project"


def test_project_root_exposes_tracker_and_artifact_paths(tmp_path):
    make_project(tmp_path, tracker_dir=".ai-team/tracker")
    result = find_project_root(tmp_path)
    tracker = tmp_path / ".ai-team" / "tracker"
    assert result.tasks == tracker / "tasks"
    assert result.bugs == tracker / "bugs"
    assert result.change_requests == tracker / "change-requests"
    assert result.decisions == tmp_path / "ai-team" / "decisions"
    assert result.docs == tmp_path / "ai-team" / "docs"


# ---------------------------------------------------------------------------
# AC-1: no marker, no project.
# ---------------------------------------------------------------------------


def test_raises_marker_not_found_beside_a_folder_named_ai_team_ac_1(tmp_path):
    (tmp_path / "ai-team" / "specs").mkdir(parents=True)
    with pytest.raises(MarkerNotFound):
        find_project_root(tmp_path)


def test_list_specs_fails_beside_a_folder_named_ai_team_ac_1(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    (tmp_path / "ai-team" / "specs").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(main, ["list", "specs"])

    assert result.exit_code == 1
    assert ".ai-team.toml" in result.stderr
    assert "/ai-team:setup" in result.stderr


# ---------------------------------------------------------------------------
# AC-2: --version and --help resolve no project.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("flag", ["--version", "--help"])
def test_version_and_help_succeed_without_a_marker_ac_2(tmp_path, monkeypatch, flag):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(main, [flag])

    assert result.exit_code == 0


# ---------------------------------------------------------------------------
# AC-3: a missing project folder never sends the search to a parent marker.
# ---------------------------------------------------------------------------


def test_missing_project_folder_raises_without_using_a_parent_marker_ac_3(tmp_path):
    make_project(tmp_path)
    child = tmp_path / "child"
    child.mkdir()
    make_project(child, project_dir="docs/ai-team")
    (child / "docs" / "ai-team" / "specs").rmdir()
    (child / "docs" / "ai-team" / "decisions").rmdir()
    (child / "docs" / "ai-team" / "docs").rmdir()
    (child / "docs" / "ai-team").rmdir()

    with pytest.raises(ProjectFolderMissing) as exc_info:
        find_project_root(child).project_dir

    assert "docs/ai-team" in str(exc_info.value)
    assert "/ai-team:setup" in str(exc_info.value)


def test_list_specs_names_the_missing_folder_and_lists_nothing_ac_3(
    tmp_path, monkeypatch
):
    parent_project = make_project(tmp_path)
    (parent_project / "specs" / "S-001-parent.md").write_text("---\nid: S-001\n---\n")
    child = tmp_path / "child"
    child.mkdir()
    (child / ".ai-team.toml").write_text(
        '[project]\ndir = "docs/ai-team"\n', encoding="utf-8"
    )
    monkeypatch.chdir(child)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(main, ["list", "specs"])

    assert result.exit_code == 1
    assert "docs/ai-team" in result.stderr
    assert "/ai-team:setup" in result.stderr
    assert "S-001" not in result.stdout


# ---------------------------------------------------------------------------
# AC-4: the explicit root and AI_TEAM_ROOT name the folder of the marker.
# ---------------------------------------------------------------------------


def test_env_var_names_the_folder_of_the_marker_ac_4(tmp_path, monkeypatch):
    env_repo = tmp_path / "env_repo"
    env_repo.mkdir()
    make_project(env_repo)
    cwd_repo = tmp_path / "cwd_repo"
    cwd_repo.mkdir()
    make_project(cwd_repo)
    monkeypatch.setenv("AI_TEAM_ROOT", str(env_repo))

    assert find_project_root(cwd_repo).repo == env_repo


def test_explicit_root_overrides_env_var_and_walking(tmp_path, monkeypatch):
    kwarg_repo = tmp_path / "kwarg_repo"
    kwarg_repo.mkdir()
    make_project(kwarg_repo)
    env_repo = tmp_path / "env_repo"
    env_repo.mkdir()
    make_project(env_repo)
    monkeypatch.setenv("AI_TEAM_ROOT", str(env_repo))

    assert find_project_root(tmp_path, root=kwarg_repo).repo == kwarg_repo


def test_env_var_folder_without_marker_raises_marker_not_found(tmp_path, monkeypatch):
    empty_repo = tmp_path / "empty_repo"
    (empty_repo / "ai-team").mkdir(parents=True)
    monkeypatch.setenv("AI_TEAM_ROOT", str(empty_repo))
    make_project(tmp_path)

    with pytest.raises(MarkerNotFound):
        find_project_root(tmp_path)


def test_marker_not_found_message_names_the_marker_and_setup(tmp_path):
    with pytest.raises(MarkerNotFound) as exc_info:
        find_project_root(Path(tmp_path))
    assert ".ai-team.toml" in str(exc_info.value)
    assert "/ai-team:setup" in str(exc_info.value)
