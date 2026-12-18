"""The commands and flags CR-017 removed are usage errors."""

from __future__ import annotations

import pytest

from tests.cli_runner import CliRunner
from tests.project_fixtures import make_project


@pytest.mark.parametrize(
    "args",
    [
        ["bug", "set-status", "B-001", "resolved"],
        ["list", "adrs"],
        ["list", "tasks", "--spec", "S-001"],
        ["validate", "--all"],
        ["validate", "--tasks"],
        ["validate", "--bugs"],
        ["validate", "--adrs"],
        ["validate", "--change-requests"],
        ["log", "T-001", "note", "--text", "x"],
        ["log", "T-001", "note", "--stage", "review"],
    ],
)
def test_a_removed_command_or_flag_is_a_usage_error(monkeypatch, tmp_path, args):
    from ai_team.cli import main

    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, args, input="text\n")

    assert result.exit_code == 2, result.output
