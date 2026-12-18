"""
Tests for T-001: Bootstrap cli/ uv project, and for the command table of CR-017.

Covers:
  AC-2: `ai-team --version` prints the package version.
  AC-3: The console-script entry point resolves to ai_team.cli:main.
  AC-5: Package data directories are declared in pyproject.toml.
"""

import importlib
import importlib.metadata
import importlib.util
import json
import socket

import pytest

from tests.cli_runner import CliRunner
from tests.project_fixtures import make_project

DEVELOPMENT_WARNING = (
    "Warning: ai-team is under development. Please report issues at "
    "https://github.com/aurora-firmware/the-ai-team/issues"
)

# ---------------------------------------------------------------------------
# AC-2 and AC-3: version callback and entry point
# ---------------------------------------------------------------------------


def test_version_output_matches_package_metadata():
    """--version prints the version string declared in pyproject.toml."""
    from ai_team.cli import main

    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    expected_version = importlib.metadata.version("ai-team")
    assert expected_version in result.output


def test_version_without_the_generated_version_module(monkeypatch):
    """A checkout whose build wrote no _version.py still runs: the metadata has the version."""
    import sys

    from ai_team.cli import main

    monkeypatch.setitem(sys.modules, "ai_team._version", None)
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert importlib.metadata.version("ai-team") in result.output


def test_entry_point_resolves_to_cli_main():
    """The ai-team console-script entry point points at ai_team.cli:main."""
    entry_points = importlib.metadata.entry_points(group="console_scripts")
    ai_team_ep = next((ep for ep in entry_points if ep.name == "ai-team"), None)
    assert ai_team_ep is not None, "No 'ai-team' entry point found in console_scripts"
    assert ai_team_ep.value == "ai_team.cli:main"


@pytest.mark.parametrize(
    ("args", "expected_exit_code"),
    [
        (["--help"], 0),
        (["--version"], 0),
        (["list", "tasks"], 0),
        (["not-a-command"], 2),
    ],
)
def test_every_invocation_emits_development_warning_once(
    args, expected_exit_code, monkeypatch, tmp_path
):
    """Help, version, success, and errors each emit one stderr warning."""
    from ai_team.cli import main

    monkeypatch.chdir(tmp_path)
    make_project(tmp_path)

    result = CliRunner().invoke(main, args)

    assert result.exit_code == expected_exit_code
    assert result.stderr.count(DEVELOPMENT_WARNING) == 1


def test_json_command_keeps_warning_out_of_stdout(monkeypatch, tmp_path):
    """JSON output remains parseable because the warning is stderr-only."""
    from ai_team.cli import main

    monkeypatch.chdir(tmp_path)
    make_project(tmp_path)

    result = CliRunner().invoke(main, ["list", "tasks", "--json"])

    assert result.exit_code == 0
    assert isinstance(json.loads(result.stdout), list)
    assert DEVELOPMENT_WARNING not in result.stdout
    assert result.stderr.count(DEVELOPMENT_WARNING) == 1


def test_leftover_framework_version_is_read_by_nothing_ac_016_1(monkeypatch, tmp_path):
    """A leftover [init] table adds no warning: stderr holds only the development warning."""
    from ai_team.cli import main

    monkeypatch.chdir(tmp_path)
    make_project(tmp_path)
    with (tmp_path / ".ai-team.toml").open("a", encoding="utf-8") as marker:
        marker.write('\n[init]\nframework_version = "0.1.0"\n')

    result = CliRunner().invoke(main, ["list", "specs"])

    assert result.exit_code == 0
    assert result.stderr.strip() == DEVELOPMENT_WARNING


def test_development_warning_does_not_make_a_network_request(monkeypatch):
    """Displaying the warning performs no network connection."""
    from ai_team.cli import main

    def reject_network_request(*args, **kwargs):
        pytest.fail("the development warning attempted a network request")

    monkeypatch.setattr(socket, "create_connection", reject_network_request)

    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert result.stderr.count(DEVELOPMENT_WARNING) == 1


# ---------------------------------------------------------------------------
# The command table (CR-017)
# ---------------------------------------------------------------------------


def _commands(parser, path=()):
    """Yield ``(command path, parser)`` for every command of the table."""
    import argparse

    groups = [
        action
        for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    ]
    if not groups:
        yield path, parser
    for group in groups:
        for name, child in group.choices.items():
            yield from _commands(child, (*path, name))


def test_every_command_of_the_table_names_a_function_that_exists():
    """Each command's ``run`` is ``<module>:<function>`` of ``ai_team.commands``."""
    from ai_team.cli import build_parser

    commands = dict(_commands(build_parser()))

    assert len(commands) == 32
    for path, parser in commands.items():
        module, function = parser.get_default("run").split(":")
        loaded = importlib.import_module(f"ai_team.commands.{module}")
        assert callable(getattr(loaded, function)), path


def test_the_table_names_the_values_the_commands_accept():
    """The values written in the table are the ones the commands check against."""
    from ai_team.cli import build_parser
    from ai_team.core.tracker import (
        BUG_STATUSES,
        CHANGE_REQUEST_STATUSES,
        TASK_STATUSES,
    )
    from ai_team.core.workitems import ENTRY_KINDS, STAGES

    commands = dict(_commands(build_parser()))

    def choices(path, dest):
        (action,) = [a for a in commands[path]._actions if a.dest == dest]
        return action.choices

    assert tuple(choices(("task", "set-status"), "status")) == tuple(TASK_STATUSES)
    assert tuple(choices(("change-request", "set-status"), "status")) == tuple(
        CHANGE_REQUEST_STATUSES
    )
    assert set(choices(("task", "new"), "status")) < set(TASK_STATUSES)
    assert "open" in BUG_STATUSES

    def squeezed(text):
        return "".join(text.split())

    assert ",".join(ENTRY_KINDS) in squeezed(commands[("log",)].format_help())
    assert ",".join(STAGES) in squeezed(commands[("stage",)].format_help())


@pytest.mark.parametrize(
    "args", [["tracker", "path"], ["--help"], ["--version"], ["tracker"], ["nope"]]
)
def test_a_command_loads_only_its_own_module(tmp_path, args):
    """``main`` imports the module of the command it runs and no other command."""
    import subprocess
    import sys

    make_project(tmp_path)
    code = (
        "import sys\n"
        "from ai_team.cli import main\n"
        "try:\n"
        f"    main({args!r})\n"
        "except SystemExit:\n"
        "    pass\n"
        "print(sorted(m for m in sys.modules if m.startswith('ai_team.commands.')))\n"
    )

    result = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
    expected = (
        ["ai_team.commands._shared", "ai_team.commands.tracker"]
        if args == ["tracker", "path"]
        else []
    )
    assert result.stdout.splitlines()[-1] == str(expected)


def test_a_failing_command_prints_one_line_and_exits_with_its_code(
    monkeypatch, tmp_path
):
    """A ``CliError`` becomes one stderr line and the exit code it carries."""
    from ai_team.cli import main

    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    missing = CliRunner().invoke(main, ["stage", "T-404"])
    assert missing.exit_code == 1
    assert missing.stdout == ""
    assert missing.stderr.splitlines()[1:] == [
        f"No task or bug 'T-404' in {tmp_path / '.ai-team' / 'tracker'}"
    ]

    usage = CliRunner().invoke(main, ["spec", "new", "--overview", "--bootstrap"])
    assert usage.exit_code == 2
    assert usage.stderr.splitlines()[1:] == [
        "Use either --overview or --bootstrap, not both."
    ]


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["task"],
        ["task", "new"],
        ["task", "new", "A", "--priority", "urgent"],
        ["task", "set-status", "T-001", "done"],
        ["task", "block", "T-001"],
        ["list", "tasks", "--sta", "pending"],
        ["validate", "--spec"],
        ["status", "extra"],
        ["show"],
        ["log", "T-001"],
    ],
)
def test_a_usage_error_exits_2_and_writes_nothing_to_stdout(
    monkeypatch, tmp_path, args
):
    from ai_team.cli import main

    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, args)

    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.splitlines()[0] == DEVELOPMENT_WARNING
    assert "usage: ai-team" in result.stderr


def test_options_are_accepted_after_the_arguments(monkeypatch, tmp_path):
    from ai_team.cli import main

    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    created = runner.invoke(main, ["task", "new", "Order", "--json"])
    assert created.exit_code == 0, created.output

    shown = runner.invoke(main, ["show", "T-001", "--json"])
    assert json.loads(shown.stdout)["id"] == "T-001"
    text = tmp_path / "entry.md"
    text.write_text("Looked at it.\n", encoding="utf-8")
    logged = runner.invoke(main, ["log", "T-001", "note", "--file", str(text)])
    assert logged.exit_code == 0, logged.output
    before = runner.invoke(main, ["--file", str(text), "log", "T-001", "note"])
    assert before.exit_code == 2


# ---------------------------------------------------------------------------
# Render helper
# ---------------------------------------------------------------------------


def test_print_json_outputs_valid_json(capsys):
    """render.print_json serialises a dict to a JSON string on stdout."""
    import json

    from ai_team.render import print_json

    data = {"key": "value", "number": 42}
    print_json(data)
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert parsed == data


# ---------------------------------------------------------------------------
# AC-5: package data directories present in installed package
# ---------------------------------------------------------------------------


def test_package_data_dirs_are_importable_as_packages():
    """
    ai_team/templates is reachable via importlib.resources, and the CLI no
    longer ships an ai_team.init package: the plugin is the only source of
    the agents and skills.
    """
    import importlib.resources as res

    templates_pkg = res.files("ai_team") / "templates"

    assert templates_pkg.is_dir()
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("ai_team.init")


def test_missing_project_root_prints_clean_error_and_exits_1(monkeypatch, tmp_path):
    """A command run outside any project reports the locator error, not a traceback."""
    from ai_team.cli import main

    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["list", "tasks"])

    assert result.exit_code == 1
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert ".ai-team.toml" in result.stderr
    assert "/ai-team:setup" in result.stderr


def test_print_table_pads_each_column_to_its_widest_cell(capsys):
    """render.print_table writes aligned columns and cuts nothing."""
    from ai_team.render import print_table

    long_title = "A title that is longer than any terminal is wide " * 3
    print_table(
        ["ID", "Title", "Status"],
        [["T-001", "Short", "pending"], ["T-002", long_title, ""]],
    )

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "ID     Title" + " " * (len(long_title) - 5) + "  Status"
    assert lines[1] == "T-001  Short" + " " * (len(long_title) - 5) + "  pending"
    assert lines[2] == "T-002  " + long_title.rstrip()
