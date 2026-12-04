"""Tests for T-214: commands declare the keys they need and fail before any output.

Covers S-011 REQ-021 (AC-021.1) and REQ-013.
"""

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ai_team.cli import app
from ai_team.commands._shared import project_root
from ai_team.core.config import SettingMissing
from tests.project_fixtures import make_project

runner = CliRunner()


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _committed_project(root: Path, omit: str) -> None:
    make_project(root, omit=[omit])
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--allow-empty", "-m", "init")


def _files(root: Path) -> set[Path]:
    return {path for path in root.rglob("*") if ".git" not in path.parts}


def test_project_root_fails_on_a_declared_group_with_a_missing_key_ac_021_1(
    tmp_path, monkeypatch
):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SettingMissing, match=r"\[tracker\] dir"):
        project_root("tracker")


def test_project_root_ignores_a_group_it_does_not_declare_ac_021_1(
    tmp_path, monkeypatch
):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    assert project_root("project_dir").repo == tmp_path


def test_status_json_without_release_branch_writes_nothing_ac_1(tmp_path, monkeypatch):
    _committed_project(tmp_path, "git.release_branch")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["status", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert _git(tmp_path, "status", "--porcelain") == ""


def test_spec_new_json_without_project_dir_creates_no_file_ac_2(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["project.dir"])
    before = _files(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["spec", "new", "X", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert _files(tmp_path) == before


def test_validate_without_tracker_dir_names_the_key_ac_3(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["validate"])
    assert result.exit_code == 1
    assert "[tracker] dir" in result.stderr
    assert result.stdout == ""


def test_report_without_release_branch_writes_no_file_req_021(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["git.release_branch"])
    before = _files(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["report"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert _files(tmp_path) == before


def test_list_specs_does_not_need_the_tracker_req_021(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["list", "specs", "--json"])
    assert result.exit_code == 0


def test_list_tasks_without_tracker_dir_writes_nothing_req_021(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["list", "tasks", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""


def test_show_spec_id_does_not_need_the_tracker_req_021(tmp_path, monkeypatch):
    project = make_project(tmp_path, omit=["tracker.dir"])
    (project / "specs" / "S-001-x.md").write_text(
        '---\ntitle: "X"\nversion: "0.1"\nstatus: draft\ncreated: 2026-05-10\n'
        "author: planner\nid: S-001\n---\n\nBody.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["show", "S-001", "--json"])
    assert result.exit_code == 0


def test_show_task_id_without_tracker_dir_writes_nothing_req_021(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["show", "T-001", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""


def test_show_slug_fragment_with_an_id_prefix_searches_every_folder_req_021(
    tmp_path, monkeypatch
):
    project = make_project(tmp_path)
    (project / "specs" / "S-001-b-tree-index.md").write_text(
        '---\ntitle: "B tree"\nversion: "0.1"\nstatus: draft\ncreated: 2026-05-10\n'
        "author: planner\nid: S-001\n---\n\nBody.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["show", "b-tree", "--json"])
    assert result.exit_code == 0


def test_task_start_branch_without_integration_branch_changes_nothing_ac_1(
    tmp_path, monkeypatch
):
    _committed_project(tmp_path, "git.integration_branch")
    monkeypatch.chdir(tmp_path)
    created = runner.invoke(app, ["task", "new", "X", "--status", "pending", "--json"])
    assert created.exit_code == 0, created.stderr
    path = Path(json.loads(created.stdout)["path"])
    before = path.read_text(encoding="utf-8")
    branches = _git(tmp_path, "branch", "--list")
    task_id = json.loads(created.stdout)["id"]
    result = runner.invoke(app, ["task", "start", task_id, "--branch"])
    assert result.exit_code == 1
    assert "[git] integration_branch" in result.stderr
    assert _git(tmp_path, "branch", "--list") == branches
    assert path.read_text(encoding="utf-8") == before


def test_task_new_json_without_tracker_dir_creates_no_file_ac_2(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    before = _files(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["task", "new", "X", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert _files(tmp_path) == before


def test_tracker_path_without_tracker_dir_names_the_key_ac_3(tmp_path, monkeypatch):
    make_project(tmp_path, omit=["tracker.dir"])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["tracker", "path"])
    assert result.exit_code == 1
    assert "[tracker] dir" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize(
    "command",
    [
        ["task", "new", "X", "--json"],
        ["bug", "new", "X", "--json"],
        ["change-request", "new", "X", "--json"],
    ],
)
@pytest.mark.parametrize(
    "project_dir_line",
    ["", 'dir = "../outside"', 'dir = "absent"'],
    ids=["missing", "invalid", "folder-absent"],
)
def test_tracker_new_does_not_need_project_dir_req_013(
    tmp_path, monkeypatch, command, project_dir_line
):
    (tmp_path / ".ai-team.toml").write_text(
        f"[project]\n{project_dir_line}\n\n"
        '[tracker]\ndir = ".ai-team/tracker"\n\n'
        '[git]\nintegration_branch = "dev-agent"\nrelease_branch = "main"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, command)
    assert result.exit_code == 0, result.stderr
    assert Path(json.loads(result.stdout)["path"]).is_file()
    assert "[project] dir" not in result.stderr


@pytest.mark.parametrize(
    "command",
    [["list", "specs", "--json"], ["task", "new", "X", "--json"], ["status", "--json"]],
)
def test_unparsable_marker_is_reported_as_invalid_not_missing_req_013(
    tmp_path, monkeypatch, command
):
    make_project(tmp_path)
    marker = tmp_path / ".ai-team.toml"
    marker.write_text(
        marker.read_text(encoding="utf-8") + "\n[tracker\n", encoding="utf-8"
    )
    before = _files(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, command)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert ".ai-team.toml is invalid" in result.stderr
    assert "is missing" not in result.stderr
    assert _files(tmp_path) == before
