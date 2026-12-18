"""``ai-team check-layout`` command."""

from __future__ import annotations

import os
from pathlib import Path

from ai_team.core.git import git
from ai_team.core.layout import LayoutFinding
from ai_team.core.layout import check_layout as run_layout_checks


def _git_top_level(cwd: Path) -> Path | None:
    code, out = git(cwd, "rev-parse", "--show-toplevel")
    return Path(out.strip()).resolve() if code == 0 else None


def _repository_root(cwd: Path) -> Path:
    configured_root = os.environ.get("AI_TEAM_ROOT")
    if configured_root:
        return Path(configured_root).resolve()

    cwd = cwd.resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / ".ai-team.toml").exists():
            return candidate
    return _git_top_level(cwd) or cwd


def _sort_key(finding: LayoutFinding) -> tuple[int, str, str, str]:
    return (
        finding.level,
        finding.path,
        finding.problem,
        finding.suggested_fix,
    )


def _render_findings(findings: list[LayoutFinding]) -> None:
    if not findings:
        print("Layout check passed: no findings.")
        return

    print(f"{len(findings)} layout findings")
    for finding in sorted(findings, key=_sort_key):
        print()
        print(f"Level: {finding.level}")
        print(f"Path: {finding.path}")
        print(f"Problem: {finding.problem}")
        print(f"Suggested fix: {finding.suggested_fix}")


def default(args) -> int | None:
    """Run all repository layout checks without changing the repository."""
    findings = run_layout_checks(_repository_root(Path.cwd()))
    _render_findings(findings)
    if findings:
        return 1
