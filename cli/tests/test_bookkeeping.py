"""Loop bookkeeping commands: next, start --branch, log, stage, review-package,
plan activate, validate --plan, and the status fields the skills read.

The rule under test throughout: commands decide on frontmatter only, and one
unreadable file costs one item, never the run.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ai_team.cli import app
from ai_team.core.models import parse_bug, parse_task
from ai_team.core.workitems import field
from tests.project_fixtures import make_project

TASK = """\
---
id: "{id}"
title: "Task {id}"
status: {status}
priority: {priority}
assigned-role: developer
created: {created}
{extra}---

## Description

Body.

## Files to Touch

{files}

## Verification

```bash
uv run pytest
```

## Work Log

## Review
"""

BUG = """\
---
id: "{id}"
title: "Bug {id}"
severity: {severity}
status: {status}
created: 2026-05-10
---

## Summary

Body.
"""


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _git(tmp_path, "-c", "init.defaultBranch=main", "init")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "T")
    make_project(tmp_path)
    (tmp_path / ".gitignore").write_text(".ai-team/\n", encoding="utf-8")
    _git(tmp_path, "add", ".gitignore")
    _git(tmp_path, "commit", "-q", "-m", "init")
    _git(tmp_path, "branch", "dev-agent")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _task(
    project: Path,
    task_id: str,
    status: str = "pending",
    *,
    priority: str = "medium",
    created: str = "2026-05-10",
    extra: str = "",
    files: str = "- `src/a.py` — change",
) -> Path:
    path = project / ".ai-team" / "tracker" / "tasks" / f"{task_id}-demo.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        TASK.format(
            id=task_id,
            status=status,
            priority=priority,
            created=created,
            extra=extra,
            files=files,
        ),
        encoding="utf-8",
    )
    return path


def _bug(project: Path, bug_id: str, status: str, severity: str) -> Path:
    path = project / ".ai-team" / "tracker" / "bugs" / f"{bug_id}-demo.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        BUG.format(id=bug_id, status=status, severity=severity), encoding="utf-8"
    )
    return path


def _run(*args: str, input: str | None = None):
    return CliRunner().invoke(app, list(args), input=input)


def _json(*args: str):
    result = _run(*args)
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


# --- next -------------------------------------------------------------------


def test_next_resumes_an_in_progress_task_before_claiming(project):
    _task(project, "T-001", priority="critical")
    _task(project, "T-002", "in-progress", priority="low")

    payload = _json("next", "tasks", "--json")

    assert payload["action"] == "resume"
    assert payload["item"]["id"] == "T-002"


def test_next_claims_by_priority_then_age(project):
    _task(project, "T-001", priority="medium", created="2026-05-01")
    _task(project, "T-002", priority="high", created="2026-05-09")
    _task(project, "T-003", priority="high", created="2026-05-02")

    payload = _json("next", "tasks", "--json")

    assert (payload["action"], payload["item"]["id"]) == ("claim", "T-003")


def test_next_holds_back_a_task_whose_dependency_is_not_completed(project):
    _task(project, "T-001", "blocked")
    _task(project, "T-002", priority="critical", extra="depends-on: [T-001]\n")
    _task(project, "T-003", priority="low", extra="depends-on: []\n")

    payload = _json("next", "tasks", "--json")

    assert payload["item"]["id"] == "T-003"
    assert payload["waiting"] == [{"id": "T-002", "waits_for": ["T-001"]}]
    assert payload["blocked"] == ["T-001"]


def test_next_reports_nothing_runnable(project):
    _task(project, "T-001", "completed")

    payload = _json("next", "tasks", "--json")

    assert payload["action"] is None and payload["item"] is None


def test_next_skips_an_unreadable_file_and_reports_it(project):
    _task(project, "T-001")
    bad = project / ".ai-team" / "tracker" / "tasks" / "T-002-bad.md"
    bad.write_text("no frontmatter here\n", encoding="utf-8")

    payload = _json("next", "tasks", "--json")

    assert payload["item"]["id"] == "T-001"
    assert [entry["path"] for entry in payload["invalid"]] == [str(bad.resolve())]


def test_next_ignores_dependencies_written_in_the_body(project):
    path = _task(project, "T-001")
    path.write_text(
        path.read_text(encoding="utf-8")
        + "\n## Dependencies\n\n- `T-999` — not a real field\n",
        encoding="utf-8",
    )

    assert _json("next", "tasks", "--json")["item"]["id"] == "T-001"


def test_next_bugs_orders_open_bugs_by_severity(project):
    _bug(project, "B-001", "open", "low")
    _bug(project, "B-002", "open", "critical")
    _bug(project, "B-003", "resolved", "critical")

    payload = _json("next", "bugs", "--json")

    assert (payload["action"], payload["item"]["id"]) == ("claim", "B-002")


def test_next_items_resumes_first_then_ranks_bugs_before_tasks(project):
    _task(project, "T-001", priority="high")
    _bug(project, "B-001", "open", "high")
    _bug(project, "B-002", "open", "low")

    payload = _json("next", "items", "--json")
    assert (payload["action"], payload["kind"], payload["item"]["id"]) == (
        "claim",
        "bug",
        "B-001",
    )

    _task(project, "T-002", "in-progress", priority="low")
    payload = _json("next", "items", "--json")
    assert (payload["action"], payload["kind"], payload["item"]["id"]) == (
        "resume",
        "task",
        "T-002",
    )


def test_next_items_prefers_a_higher_ranked_task_over_a_bug(project):
    _task(project, "T-001", priority="critical")
    _bug(project, "B-001", "open", "medium")

    assert _json("next", "items", "--json")["item"]["id"] == "T-001"


def test_list_and_status_survive_an_unreadable_file(project):
    _task(project, "T-001")
    bad = project / ".ai-team" / "tracker" / "tasks" / "T-002-bad.md"
    bad.write_text("---\nid: [unclosed\n---\n", encoding="utf-8")

    listed = _run("list", "tasks", "--json")
    status = _json("status", "--json")

    assert listed.exit_code == 0
    assert [item["id"] for item in json.loads(listed.stdout)] == ["T-001"]
    assert status["counts"]["tasks"]["pending"] == 1
    assert [entry["path"] for entry in status["invalid"]] == [str(bad.resolve())]


# --- task new --depends-on -----------------------------------------------------


def test_task_new_records_dependencies_in_frontmatter(project):
    first = _json("task", "new", "First", "--json")
    second = _json("task", "new", "Second", "--depends-on", "T-001", "--json")

    assert first["depends-on"] == []
    assert second["depends-on"] == ["T-001"]
    assert parse_task(Path(second["path"])).depends_on == ["T-001"]


# --- start --branch ------------------------------------------------------------


def test_task_start_branch_creates_the_branch_and_records_it(project):
    path = _task(project, "T-001")
    base = _git(project, "rev-parse", "dev-agent")

    result = _run("task", "start", "T-001", "--branch")

    assert result.exit_code == 0, result.output
    task = parse_task(path)
    assert task.status == "in-progress"
    assert _git(project, "rev-parse", "--abbrev-ref", "HEAD") == "task/T-001-demo"
    assert field(task, "branch") == "task/T-001-demo"
    assert field(task, "base-commit") == base
    assert field(task, "stage") == "implement"


def test_task_start_branch_changes_nothing_when_git_refuses(project):
    path = _task(project, "T-001")
    _git(project, "branch", "task/T-001-demo")

    result = _run("task", "start", "T-001", "--branch")

    assert result.exit_code == 1
    task = parse_task(path)
    assert task.status == "pending"
    assert field(task, "branch") is None


def test_bug_start_branch_records_the_diagnose_stage(project):
    path = _bug(project, "B-001", "open", "high")

    result = _run("bug", "start", "B-001", "--branch")

    assert result.exit_code == 0, result.output
    bug = parse_bug(path)
    assert bug.status == "in-progress"
    assert field(bug, "branch") == "bug/B-001-demo"
    assert field(bug, "stage") == "diagnose"


# --- log and stage -------------------------------------------------------------


def test_log_session_appends_under_the_work_log_and_moves_to_review(project):
    path = _task(project, "T-001", "in-progress")

    result = _run("log", "T-001", "session", input="Did the work.\n")

    assert result.exit_code == 0, result.output
    text = path.read_text(encoding="utf-8")
    work_log = text[text.index("## Work Log") : text.index("## Review")]
    assert "### Session 1 — " in work_log and "Did the work." in work_log
    assert field(parse_task(path), "stage") == "review"


def test_log_keeps_headings_in_the_text_inside_the_section(project):
    path = _task(project, "T-001", "blocked")

    _run("log", "T-001", "escalation", input="## Report\n\n### Decision needed\nx\n")
    _run("log", "T-001", "session", "--text", "Later entry.")

    text = path.read_text(encoding="utf-8")
    work_log = text[text.index("## Work Log") : text.index("## Review")]
    assert "#### Report" in work_log and "##### Decision needed" in work_log
    assert "Later entry." in work_log
    assert "\n## Report" not in text


def test_log_ignores_a_heading_inside_a_code_block(project):
    path = _task(project, "T-001", "in-progress")
    fence = "`" * 3

    _run("log", "T-001", "session", input=f"{fence}bash\n## build first\n{fence}\n")
    _run("log", "T-001", "session", "--text", "Second entry.")

    text = path.read_text(encoding="utf-8")
    assert "### Session 2 — " in text
    assert text.index("## build first") < text.index(fence + "\n\n### Session 2")


def test_status_text_names_an_unreadable_file(project):
    _task(project, "T-001")
    bad = project / ".ai-team" / "tracker" / "tasks" / "T-002-bad.md"
    bad.write_text("no frontmatter\n", encoding="utf-8")

    result = _run("status")

    assert result.exit_code == 0
    assert "T-002-bad.md" in result.output


def test_log_creates_a_missing_section(project):
    path = _bug(project, "B-001", "in-progress", "high")

    result = _run("log", "B-001", "diagnosis", "--text", "Root cause: x.")

    assert result.exit_code == 0, result.output
    text = path.read_text(encoding="utf-8")
    assert "## Diagnosis Log" in text and "### Diagnosis — " in text
    assert field(parse_bug(path), "stage") == "implement"


def test_log_guidance_re_review_marks_the_heading_and_the_stage(project):
    path = _task(project, "T-001", "in-progress")

    result = _run("log", "T-001", "guidance", "--re-review", "--text", "Park F2.")

    assert "(re-review)" in result.stdout
    assert field(parse_task(path), "stage") == "review"


def test_log_rejects_empty_text_and_unknown_entries(project):
    _task(project, "T-001", "in-progress")

    assert _run("log", "T-001", "session", input="  \n").exit_code == 1
    assert _run("log", "T-001", "bogus", "--text", "x").exit_code == 1


def test_stage_records_and_prints(project):
    _task(project, "T-001", "in-progress")

    assert _run("stage", "T-001", "integrate").exit_code == 0
    assert _run("stage", "T-001").stdout.strip() == "integrate"
    assert _run("stage", "T-001", "bogus").exit_code == 1


# --- review-package --------------------------------------------------------------


def test_review_package_holds_the_range_and_the_diff_since_the_last_one(project):
    path = _task(project, "T-001")
    _run("task", "start", "T-001", "--branch")
    (project / "a.txt").write_text("one\n", encoding="utf-8")
    _git(project, "add", "a.txt")
    _git(project, "commit", "-q", "-m", "feat: one")

    first = _run("review-package", "T-001")
    assert first.exit_code == 0, first.output
    package = Path(first.stdout.strip())
    head = _git(project, "rev-parse", "HEAD")
    assert field(parse_task(path), "reviewed-through") == head
    assert "+one" in package.read_text(encoding="utf-8")

    (project / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    _git(project, "commit", "-q", "-am", "fix: two")
    _run("review-package", "T-001")

    assert f"git diff -U10 {head}..HEAD" in package.read_text(encoding="utf-8")


def test_review_package_refuses_another_branch(project):
    _task(project, "T-001")
    _run("task", "start", "T-001", "--branch")
    _git(project, "checkout", "-q", "dev-agent")

    assert _run("review-package", "T-001").exit_code == 1


# --- plan activate and validate --plan -------------------------------------------


def test_plan_activate_sets_only_the_planned_tasks_of_the_plan(project):
    one = _task(project, "T-001", "planned", extra="plan: CR-001\n")
    two = _task(project, "T-002", "planned", extra="plan: CR-002\n")

    result = _run("plan", "activate", "CR-001")

    assert result.stdout.split() == ["T-001"]
    assert parse_task(one).status == "pending"
    assert parse_task(two).status == "planned"


def _codes(plan: str) -> list[str]:
    result = _run("validate", "--plan", plan, "--json")
    return sorted(finding["code"] for finding in json.loads(result.stdout))


def test_validate_plan_passes_a_sound_plan(project):
    _task(project, "T-001", "planned", extra="plan: CR-001\ndepends-on: []\n")
    _task(project, "T-002", "planned", extra="plan: CR-001\ndepends-on: [T-001]\n")

    assert _codes("CR-001") == []


def test_validate_plan_reports_dependency_and_shared_file_problems(project):
    _task(project, "T-001", "planned", extra="plan: CR-001\ndepends-on: [T-009]\n")
    _task(project, "T-002", "planned", extra="plan: CR-001\n")

    assert _codes("CR-001") == [
        "plan-dependencies-unrecorded",
        "plan-dependency-missing",
        "plan-shared-file",
    ]


def test_validate_plan_reports_placeholders_and_a_body_it_cannot_parse(project):
    _task(
        project,
        "T-001",
        "planned",
        extra="plan: CR-001\ndepends-on: []\n",
        files="Decide later, TBD.",
    )

    result = _run("validate", "--plan", "CR-001", "--json")
    findings = {f["code"]: f["level"] for f in json.loads(result.stdout)}

    assert findings == {"plan-placeholder": "error", "plan-files-unreadable": "warning"}
    assert result.exit_code == 1


def test_plan_activate_fails_for_a_plan_no_task_names(project):
    _task(project, "T-001", "pending", extra="plan: CR-001\n")

    assert _run("plan", "activate", "CR-009").exit_code == 1
    assert _run("plan", "activate", "CR-001").exit_code == 0


def test_validate_plan_reports_an_empty_plan(project):
    _task(project, "T-001", "planned", extra="plan: CR-001\ndepends-on: []\n")

    assert _codes("CR-009") == ["plan-empty"]


def test_validate_plan_reports_a_dependency_cycle(project):
    _task(project, "T-001", "planned", extra="plan: CR-001\ndepends-on: [T-002]\n")
    _task(project, "T-002", "planned", extra="plan: CR-001\ndepends-on: [T-001]\n")

    assert set(_codes("CR-001")) == {"plan-dependency-cycle"}


def test_validate_plan_reports_a_task_with_no_verification(project):
    path = _task(project, "T-001", "planned", extra="plan: CR-001\ndepends-on: []\n")
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("uv run pytest\n", ""), encoding="utf-8")

    assert _codes("CR-001") == ["plan-verification"]


def test_validate_plan_accepts_a_task_about_a_marker(project):
    """A marker in the title or in a path is the task's subject, not a placeholder."""
    path = _task(
        project,
        "T-001",
        "planned",
        extra="plan: CR-001\ndepends-on: []\n",
        files="- `docs/TODO.md` — remove",
    )
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace('title: "Task T-001"', 'title: "Remove the TODO markers"'),
        encoding="utf-8",
    )

    assert _codes("CR-001") == []


def test_validate_plan_ignores_a_cancelled_task(project):
    _task(project, "T-001", "cancelled", extra="plan: CR-001\ndepends-on: []\n")
    _task(project, "T-002", "planned", extra="plan: CR-001\ndepends-on: []\n")

    assert _codes("CR-001") == []


# --- status fields -------------------------------------------------------------


def test_status_reports_the_phase_from_the_release_tag(project):
    assert _json("status", "--json")["phase"] == "mvp"

    _git(project, "tag", "0.9.0")
    assert _json("status", "--json")["product_version"] == "0.9.0"
    assert _json("status", "--json")["phase"] == "mvp"

    _git(project, "tag", "v1.2.0")
    _git(project, "tag", "2.0.0-rc1")
    payload = _json("status", "--json")
    assert (payload["phase"], payload["product_version"]) == ("evolution", "v1.2.0")


def test_status_reports_the_configured_baseline_test_command(project):
    assert _json("status", "--json")["baseline_test_command"] is None

    settings = project / ".ai-team.toml"
    settings.write_text(
        settings.read_text(encoding="utf-8") + '\n[test]\nbaseline = "uv run pytest"\n',
        encoding="utf-8",
    )

    assert _json("status", "--json")["baseline_test_command"] == "uv run pytest"
