"""Tests for read-only project layout contract validation."""

from __future__ import annotations

import importlib.resources as resources
import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ai_team.cli import app
from ai_team.core.layout import (
    LayoutContract,
    LayoutFinding,
    check_layout,
    check_level_1,
    check_level_2,
    check_level_3,
    resolve_layout,
)
from ai_team.core.tool_paths import EXPORT_PATHS
from tests.project_fixtures import make_project


def _write_marker(
    repo: Path,
    *,
    project_dir: str = "ai-team",
    leftover_tools: tuple[str, ...] | None = None,
    omit: tuple[str, ...] = (),
) -> None:
    """Write a marker with the required keys; ``leftover_tools`` adds an unread ``tools`` key."""
    make_project(repo, project_dir=project_dir, omit=omit)
    tools_line = ""
    if leftover_tools is not None:
        tools_line = "tools = [" + ", ".join(f'"{t}"' for t in leftover_tools) + "]\n"
    marker = repo / ".ai-team.toml"
    marker.write_text(
        marker.read_text(encoding="utf-8")
        + f'\n[init]\n{tools_line}framework_version = "0.1.0"\n',
        encoding="utf-8",
    )


def _create_current_scaffold(repo: Path) -> None:
    scaffold_root = resources.files("ai_team.init").joinpath("sources")
    exports = [("project", "ai-team")]
    exports.extend((subfolder, destination) for subfolder, destination in EXPORT_PATHS)
    for source_name, destination_name in exports:
        source = scaffold_root.joinpath(source_name)
        for entry in source.rglob("*"):
            if entry.is_dir():
                (repo / destination_name / entry.relative_to(source)).mkdir(
                    parents=True, exist_ok=True
                )
        (repo / destination_name).mkdir(parents=True, exist_ok=True)


def _snapshot(repo: Path) -> list[tuple[str, bool, bytes | None]]:
    return [
        (
            path.relative_to(repo).as_posix(),
            path.is_dir(),
            None if path.is_dir() else path.read_bytes(),
        )
        for path in sorted(repo.rglob("*"))
    ]


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    # Work items live in the tracker; artifact checks still need the project dir.
    for parent in path.parents:
        if parent.name == ".ai-team":
            (parent.parent / "ai-team").mkdir(exist_ok=True)
            break


def _frontmatter(**values: str) -> str:
    fields = "\n".join(f"{key}: {value}" for key, value in values.items())
    return f"---\n{fields}\n---\n\nBody.\n"


_VALID_GUIDANCE = """\
# Project Guidance

## Build and Install

Run `uv build` from `cli/`.

## Test

Run `uv run pytest` from `cli/`.

## Run

This package is a CLI; run `uv run ai-team --help`.

## Lint and Format

Run `uv run ruff check .` and `uv run ruff format --check .`.

## Key Conventions

Keep framework sources separate from generated scaffolds.
"""


def test_resolve_layout_reads_the_four_required_keys_without_findings(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path, project_dir="team-state", leftover_tools=("codex",))

    contract, findings = resolve_layout(tmp_path)

    assert contract == LayoutContract(
        repo=tmp_path,
        marker=tmp_path / ".ai-team.toml",
        project_dir=tmp_path / "team-state",
        tracker_dir_valid=True,
    )
    assert findings == []


@pytest.mark.parametrize(
    "marker",
    [None, "not valid = [toml"],
    ids=["missing-marker", "unparsable-marker"],
)
def test_resolve_layout_reports_a_missing_or_unparsable_marker_with_no_default_ac_2(
    tmp_path: Path, marker: str | None
) -> None:
    if marker is not None:
        (tmp_path / ".ai-team.toml").write_text(marker, encoding="utf-8")

    contract, findings = resolve_layout(tmp_path)

    assert contract.project_dir is None
    assert [(f.level, f.path) for f in findings] == [(1, ".ai-team.toml")]
    assert "/ai-team:setup" in findings[0].suggested_fix
    assert "tool" not in findings[0].problem.lower()


@pytest.mark.parametrize(
    ("omit", "table_key"),
    [
        ("project.dir", "[project] dir"),
        ("tracker.dir", "[tracker] dir"),
        ("git.integration_branch", "[git] integration_branch"),
        ("git.release_branch", "[git] release_branch"),
    ],
)
def test_resolve_layout_reports_each_missing_required_key_ac_1(
    tmp_path: Path, omit: str, table_key: str
) -> None:
    make_project(tmp_path, omit=(omit,))

    contract, findings = resolve_layout(tmp_path)

    assert [(f.level, f.path) for f in findings] == [(1, ".ai-team.toml")]
    assert table_key in findings[0].problem
    assert "missing" in findings[0].problem
    assert "/ai-team:setup" in findings[0].suggested_fix
    if omit == "project.dir":
        assert contract.project_dir is None


@pytest.mark.parametrize(
    ("table", "key", "value", "constraint"),
    [
        ("project", "dir", "../x", "without '..'"),
        ("project", "dir", "", "without '..'"),
        ("tracker", "dir", "", "non-empty"),
        ("git", "integration_branch", "bad name", "branch name"),
        ("git", "release_branch", "", "branch name"),
    ],
)
def test_resolve_layout_reports_an_empty_or_invalid_key_naming_its_constraint_ac_1(
    tmp_path: Path, table: str, key: str, value: str, constraint: str
) -> None:
    make_project(tmp_path)
    marker = tmp_path / ".ai-team.toml"
    text = marker.read_text(encoding="utf-8")
    original = {
        "project.dir": "ai-team",
        "tracker.dir": ".ai-team/tracker",
        "git.integration_branch": "dev-agent",
        "git.release_branch": "main",
    }[f"{table}.{key}"]
    marker.write_text(
        text.replace(f'{key} = "{original}"', f'{key} = "{value}"'), encoding="utf-8"
    )

    contract, findings = resolve_layout(tmp_path)

    assert [(f.level, f.path) for f in findings] == [(1, ".ai-team.toml")]
    assert f"[{table}] {key}" in findings[0].problem
    assert constraint in findings[0].problem
    assert "/ai-team:setup" in findings[0].suggested_fix
    if (table, key) == ("project", "dir"):
        assert contract.project_dir is None


def test_check_layout_reports_both_faulty_keys_and_exits_1_ac_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_project(tmp_path, project_dir="../x", omit=("git.release_branch",))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(app, ["check-layout"])

    assert result.exit_code == 1
    assert result.stdout.count("Problem: Marker value") == 2
    assert "[project] dir" in result.stdout
    assert "[git] release_branch" in result.stdout


def test_check_layout_without_a_marker_does_not_take_ai_team_folder_ac_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "ai-team" / "specs").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(app, ["check-layout"])

    assert result.exit_code == 1
    assert "Path: .ai-team.toml" in result.stdout
    assert "/ai-team:setup" in result.stdout
    assert "Spec and decision checks not completed" in result.stdout
    assert "Required scaffold directory 'ai-team" not in result.stdout


def test_a_missing_required_key_stops_only_the_checks_that_need_it_ac_3(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path, omit=("project.dir",))
    _write(tmp_path / "ai-team" / "specs" / "Bad Spec.md", "x")
    _write(tmp_path / ".ai-team/tracker/tasks/T-001-task.md", "not frontmatter")

    findings = check_layout(tmp_path)

    problems = " ".join(f.problem for f in findings)
    assert "Spec and decision checks not completed" in problems
    assert "Bad Spec.md" not in " ".join(f.path for f in findings)
    assert any(f.path.endswith("T-001-task.md") for f in findings)
    assert any(f.level == 3 and f.path == "AGENTS.md" for f in findings)


def test_a_missing_tracker_dir_stops_the_tracker_checks_only_ac_3(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path, omit=("tracker.dir",))
    _write(tmp_path / "ai-team" / "specs" / "Bad Spec.md", "x")
    _write(tmp_path / ".ai-team/tracker/tasks/T-001-task.md", "not frontmatter")

    findings = check_layout(tmp_path)

    assert any("Tracker artifact checks not completed" in f.problem for f in findings)
    assert not any(f.path.endswith("T-001-task.md") for f in findings)
    assert any(f.path.endswith("Bad Spec.md") for f in findings)
    assert any(f.level == 3 and f.path == "AGENTS.md" for f in findings)


def test_check_layout_passes_with_the_four_keys_and_the_skeleton_ac_4(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    _write(tmp_path / "AGENTS.md", _VALID_GUIDANCE)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)

    result = CliRunner().invoke(app, ["check-layout"])

    assert result.exit_code == 0
    assert result.stdout.strip() == "Layout check passed: no findings."


def test_repository_root_is_the_git_top_level_when_no_marker_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_team.commands.check_layout import _repository_root

    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    nested = tmp_path / "pkg" / "sub"
    nested.mkdir(parents=True)

    assert _repository_root(nested) == tmp_path.resolve()


def test_repository_root_is_the_working_directory_when_git_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_team.commands.check_layout import _repository_root

    monkeypatch.delenv("AI_TEAM_ROOT", raising=False)
    monkeypatch.setenv("PATH", "")
    nested = tmp_path / "pkg"
    nested.mkdir()

    assert _repository_root(nested) == nested.resolve()


def test_check_layout_checks_the_nearest_marker_above_a_nested_directory_ac_5(
    tmp_path: Path,
) -> None:
    from ai_team.commands.check_layout import _repository_root

    _write_marker(tmp_path)
    nested = tmp_path / "pkg" / "sub"
    (nested / "ai-team").mkdir(parents=True)

    assert _repository_root(nested) == tmp_path.resolve()


def test_level_1_reports_every_missing_current_scaffold_directory_and_allows_extra(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    shutil.rmtree(tmp_path / "ai-team" / "specs")
    shutil.rmtree(tmp_path / ".claude" / "agents")
    (tmp_path / "ai-team" / "extra").mkdir()
    contract, resolution_findings = resolve_layout(tmp_path)

    findings = check_level_1(contract)

    assert resolution_findings == []
    assert {finding.path for finding in findings} == {
        "ai-team/specs",
        ".claude/agents",
    }
    assert all(finding.level == 1 for finding in findings)
    assert all(finding.problem and finding.suggested_fix for finding in findings)


def test_level_1_reports_missing_claude_skills(tmp_path: Path) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    shutil.rmtree(tmp_path / ".claude" / "skills")
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_1(contract)

    assert ".claude/skills" in {finding.path for finding in findings}


def test_level_1_reports_no_finding_for_coding_guidelines_outside_the_project_directory(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    contract, _ = resolve_layout(tmp_path)
    without_file = check_level_1(contract)
    guidelines = tmp_path / "docs" / "development" / "coding_guidelines.md"
    guidelines.parent.mkdir(parents=True)
    guidelines.write_text("# Coding guidelines\n", encoding="utf-8")

    with_file = check_level_1(contract)

    assert without_file == []
    assert with_file == []


def test_level_1_does_not_require_bare_tool_roots(tmp_path: Path) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    contract, _ = resolve_layout(tmp_path)

    assert check_level_1(contract) == []
    assert not (tmp_path / ".claude" / "settings.json").exists()


@pytest.mark.parametrize(
    "init_table",
    [
        "",
        '[init]\ntools = "claude"\n',
        '[init]\ntools = ["bogus", 3]\n',
        "[init]\ntools = []\n",
    ],
)
def test_level_1_expects_claude_folders_whatever_init_tools_holds(
    tmp_path: Path, init_table: str
) -> None:
    make_project(tmp_path)
    marker = tmp_path / ".ai-team.toml"
    marker.write_text(marker.read_text(encoding="utf-8") + init_table, encoding="utf-8")
    contract, resolution_findings = resolve_layout(tmp_path)

    findings = check_level_1(contract)

    assert not [f for f in resolution_findings if "tools" in f.problem]
    assert {".claude/agents", ".claude/skills"} <= {f.path for f in findings}


def test_marker_listing_codex_reports_nothing_about_codex_folders_or_claude_md(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path, leftover_tools=("claude", "codex"))
    _create_current_scaffold(tmp_path)
    _write(tmp_path / "AGENTS.md", _VALID_GUIDANCE)
    legacy_skill = tmp_path / ".codex" / "skills" / "tdd"
    legacy_skill.mkdir(parents=True)

    findings = check_layout(tmp_path)

    reported = " ".join(f"{f.path} {f.problem}" for f in findings)
    assert ".codex" not in reported
    assert ".agents" not in reported
    assert "CLAUDE.md" not in reported
    assert legacy_skill.is_dir()


@pytest.mark.parametrize(
    ("relative_path", "content", "expected_problem"),
    [
        (
            "ai-team/specs/Bad Spec.md",
            _frontmatter(
                id="S-001",
                title="Spec",
                version="'0.1'",
                status="approved",
                created="2026-06-24",
                author="planner",
            ),
            "filename",
        ),
        (
            ".ai-team/tracker/tasks/T-001-task.md",
            _frontmatter(
                id="T-001",
                title="Task",
                status="pending",
                priority="medium",
                created="2026-06-24",
            ),
            "frontmatter",
        ),
        (
            ".ai-team/tracker/bugs/not-a-bug.md",
            _frontmatter(
                id="B-001",
                title="Bug",
                severity="medium",
                status="open",
                created="2026-06-24",
            ),
            "filename",
        ),
        (
            ".ai-team/tracker/change-requests/request.md",
            _frontmatter(
                id="CR-001",
                title="Request",
                status="pending",
                created="2026-06-24",
            ),
            "filename",
        ),
        (
            "ai-team/decisions/decision.md",
            _frontmatter(
                id="ADR-001",
                title="Decision",
                status="accepted",
                created="2026-06-24",
            ),
            "filename",
        ),
    ],
)
def test_level_2_reuses_artifact_filename_and_frontmatter_rules(
    tmp_path: Path,
    relative_path: str,
    content: str,
    expected_problem: str,
) -> None:
    _write_marker(tmp_path)
    _write(tmp_path / relative_path, content)
    contract, resolution_findings = resolve_layout(tmp_path)

    findings = check_level_2(contract)

    assert resolution_findings == []
    assert findings
    assert all(finding.level == 2 for finding in findings)
    assert any(expected_problem in finding.problem.lower() for finding in findings)
    assert all(finding.suggested_fix for finding in findings)


@pytest.mark.parametrize(
    ("relative_path", "status"),
    [
        (".ai-team/tracker/tasks/T-001-task.md", "done"),
        (".ai-team/tracker/bugs/B-001-bug.md", "closed"),
    ],
)
def test_level_2_reports_invalid_status_values_with_actionable_fix(
    tmp_path: Path, relative_path: str, status: str
) -> None:
    _write_marker(tmp_path)
    if "/tasks/" in relative_path:
        content = _frontmatter(
            id="T-001",
            title="Task",
            status=status,
            priority="medium",
            **{"assigned-role": "developer"},
            created="2026-06-24",
        )
    else:
        content = _frontmatter(
            id="B-001",
            title="Bug",
            severity="medium",
            status=status,
            created="2026-06-24",
        )
    _write(tmp_path / relative_path, content)
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_2(contract)

    invalid = next(
        finding for finding in findings if "is not one of" in finding.problem
    )
    assert status in invalid.problem
    assert "allowed values" in invalid.suggested_fix.lower()


def test_level_1_does_not_report_legacy_work_item_folders(tmp_path: Path) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    _write(tmp_path / "ai-team" / "tasks" / "pending" / "T-001-old.md", "legacy")
    (tmp_path / "ai-team" / "bugs" / "open").mkdir(parents=True)
    contract, _ = resolve_layout(tmp_path)

    assert check_level_1(contract) == []


def test_level_1_reports_tracker_inside_repository_that_git_does_not_ignore(
    tmp_path: Path,
) -> None:
    import subprocess

    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    contract, _ = resolve_layout(tmp_path)

    assert [finding.path for finding in check_level_1(contract)] == [".ai-team/tracker"]

    (tmp_path / ".gitignore").write_text("/.ai-team/\n", encoding="utf-8")
    assert check_level_1(contract) == []


def test_level_2_ignores_placeholders_and_non_artifact_documentation(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _write(tmp_path / ".ai-team/tracker/tasks/.gitkeep", "")
    _write(tmp_path / ".ai-team/tracker/tasks/TEMPLATE-task.md", "not frontmatter")
    _write(tmp_path / "ai-team/docs/Bad Documentation.md", "not frontmatter")
    contract, _ = resolve_layout(tmp_path)

    assert check_level_2(contract) == []


def test_level_2_reports_malformed_artifact_and_continues_independent_checks(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _write(
        tmp_path / ".ai-team/tracker/tasks/T-001-malformed.md",
        "---\ninvalid: [yaml\n---\n",
    )
    _write(
        tmp_path / "ai-team/decisions/bad-name.md",
        _frontmatter(
            id="ADR-001",
            title="Decision",
            status="accepted",
            created="2026-06-24",
        ),
    )
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_2(contract)

    assert {finding.path for finding in findings} == {
        ".ai-team/tracker/tasks/T-001-malformed.md",
        "ai-team/decisions/bad-name.md",
    }
    assert any("frontmatter" in finding.problem.lower() for finding in findings)
    assert any("filename" in finding.problem.lower() for finding in findings)


def test_invalid_artifact_encoding_is_blocked_and_guidance_check_continues(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    artifact = tmp_path / ".ai-team/tracker/tasks/T-001-invalid-encoding.md"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"\xff")

    findings = check_layout(tmp_path)

    assert any(
        finding.level == 2 and "blocked" in finding.problem.lower()
        for finding in findings
    )
    assert any(
        finding.level == 3
        and finding.path == "AGENTS.md"
        and "missing" in finding.problem.lower()
        for finding in findings
    )


def test_missing_project_directory_still_checks_tracker_artifacts(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    shutil.rmtree(tmp_path / "ai-team")
    task = tmp_path / ".ai-team/tracker/tasks/T-001-invalid-status.md"
    task.parent.mkdir(parents=True)
    task.write_text(
        "---\nid: T-001\ntitle: Invalid status\nstatus: bogus\npriority: low\n"
        "assigned-role: unassigned\ncreated: '2026-10-21'\n---\n\n# Invalid status\n",
        encoding="utf-8",
    )

    contract, _ = resolve_layout(tmp_path)
    findings = check_level_2(contract)

    assert any(
        finding.path == "ai-team" and "blocked" in finding.problem.lower()
        for finding in findings
    )
    assert any(
        finding.path.endswith("T-001-invalid-status.md")
        and "status 'bogus'" in finding.problem
        for finding in findings
    )


def test_level_3_requires_only_root_agents_md_when_codex_is_configured(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path, leftover_tools=("claude", "codex"))
    _write(tmp_path / "AGENTS.md", _VALID_GUIDANCE)
    contract, _ = resolve_layout(tmp_path)

    assert check_level_3(contract) == []
    assert not (tmp_path / "CLAUDE.md").exists()


def test_level_3_requires_agents_md_even_when_init_tools_is_missing(
    tmp_path: Path,
) -> None:
    make_project(tmp_path)
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_3(contract)

    assert [finding.path for finding in findings] == ["AGENTS.md"]
    assert "missing" in findings[0].problem.lower()
    assert findings[0].suggested_fix


def test_level_3_reports_each_missing_or_placeholder_contract_section(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    starter = resources.files("ai_team.init").joinpath("sources", "root", "AGENTS.md")
    _write(tmp_path / "AGENTS.md", starter.read_text(encoding="utf-8"))
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_3(contract)

    assert len(findings) == 5
    combined = " ".join(finding.problem for finding in findings)
    for heading in (
        "Build and Install",
        "Test",
        "Run",
        "Lint and Format",
        "Key Conventions",
    ):
        assert heading in combined
    assert all(finding.level == 3 for finding in findings)
    assert all("placeholder" in finding.problem.lower() for finding in findings)


def test_level_3_reports_missing_section_without_executing_guidance_commands(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    sentinel = tmp_path / "command-ran"
    guidance = _VALID_GUIDANCE.replace(
        "## Test\n\nRun `uv run pytest` from `cli/`.\n\n", ""
    ).replace(
        "Run `uv build` from `cli/`.",
        f"Run `touch {sentinel}` to build.",
    )
    _write(tmp_path / "AGENTS.md", guidance)
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_3(contract)

    assert len(findings) == 1
    assert "Test" in findings[0].problem
    assert "missing" in findings[0].problem.lower()
    assert not sentinel.exists()


def test_level_3_reports_unreadable_guidance_as_blocked(tmp_path: Path) -> None:
    _write_marker(tmp_path)
    (tmp_path / "AGENTS.md").write_bytes(b"\xff")
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_3(contract)

    assert [finding.path for finding in findings] == ["AGENTS.md"]
    assert "blocked" in findings[0].problem.lower()


def test_check_layout_runs_artifact_and_guidance_levels(tmp_path: Path) -> None:
    _write_marker(tmp_path)
    _write(tmp_path / ".ai-team/tracker/tasks/T-001-task.md", "not frontmatter")

    findings = check_layout(tmp_path)

    assert {finding.level for finding in findings} >= {2, 3}
    assert any(finding.path.endswith("T-001-task.md") for finding in findings)
    assert any(finding.path == "AGENTS.md" for finding in findings)


def test_check_layout_returns_ordered_findings_without_modifying_repository(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    (tmp_path / "ai-team" / "unexpected").mkdir(parents=True)
    before = _snapshot(tmp_path)

    findings = check_layout(tmp_path)

    assert findings == sorted(
        findings, key=lambda finding: (finding.level, finding.path)
    )
    assert all(isinstance(finding, LayoutFinding) for finding in findings)
    assert all(
        finding.level and finding.path and finding.problem and finding.suggested_fix
        for finding in findings
    )
    assert _snapshot(tmp_path) == before


def test_level_1_reports_nothing_for_a_freshly_initialised_project(
    tmp_path: Path,
) -> None:
    from typer.testing import CliRunner

    from ai_team.cli import app

    result = CliRunner().invoke(app, ["init", str(tmp_path), "--no-interactive"])
    contract, _ = resolve_layout(tmp_path)

    assert result.exit_code == 0
    assert check_level_1(contract) == []


def test_level_1_suggests_update_skills_for_a_missing_tool_directory(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    shutil.rmtree(tmp_path / ".claude" / "agents")
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_1(contract)

    fixes = {finding.path: finding.suggested_fix for finding in findings}
    assert "ai-team init --update-skills" in fixes[".claude/agents"]


def test_level_1_suggests_plain_init_for_a_missing_project_directory(
    tmp_path: Path,
) -> None:
    _write_marker(tmp_path)
    _create_current_scaffold(tmp_path)
    shutil.rmtree(tmp_path / "ai-team" / "specs")
    contract, _ = resolve_layout(tmp_path)

    findings = check_level_1(contract)

    fixes = {finding.path: finding.suggested_fix for finding in findings}
    assert "--update-skills" not in fixes["ai-team/specs"]
    assert "ai-team init" in fixes["ai-team/specs"]
