"""Build an ai-team project folder with explicit settings for CLI tests."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path


def make_project(
    root: Path,
    *,
    project_dir: str = "ai-team",
    tracker_dir: str = ".ai-team/tracker",
    integration_branch: str = "dev-agent",
    release_branch: str = "main",
    omit: Iterable[str] = (),
) -> Path:
    """Write ``root/.ai-team.toml`` with the four required keys; return the project folder.

    ``omit`` lists ``"<table>.<key>"`` names (for example ``"git.release_branch"``)
    to leave out of the file. The defaults are test values, not product defaults.
    """
    omitted = set(omit)
    settings = {
        "project": {"dir": project_dir},
        "tracker": {"dir": tracker_dir},
        "git": {
            "integration_branch": integration_branch,
            "release_branch": release_branch,
        },
    }
    lines: list[str] = []
    for table, keys in settings.items():
        kept = {k: v for k, v in keys.items() if f"{table}.{k}" not in omitted}
        if not kept:
            continue
        lines.append(f"[{table}]")
        lines.extend(f'{key} = "{value}"' for key, value in kept.items())
        lines.append("")
    (root / ".ai-team.toml").write_text("\n".join(lines), encoding="utf-8")

    project = root / project_dir
    for name in ("specs", "decisions", "docs"):
        (project / name).mkdir(parents=True, exist_ok=True)
    return project
