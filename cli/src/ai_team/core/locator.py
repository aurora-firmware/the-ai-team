"""
ai_team.core.locator — locate the consuming project's root directory.

The project is found by its ``.ai-team.toml`` only, in this order:
  1. Explicit ``root`` keyword argument.
  2. ``AI_TEAM_ROOT`` environment variable.
  3. The nearest ``.ai-team.toml`` walking up from ``cwd``.
The first marker found is the project; no folder name is searched for, and a
missing project folder never sends the search to a marker above it.

This module has no Typer dependency and may be imported from anywhere.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from ai_team.core.config import (
    MarkerNotFound,
    ProjectFolderMissing,
    marker_project_dir,
    read_marker,
)
from ai_team.core.tracker import resolve_tracker_dir

MARKER_NAME = ".ai-team.toml"


@dataclass(frozen=True)
class ProjectRoot:
    """Absolute paths to every AI-team artifact directory in a project.

    Specs, ADRs, and docs live in the project directory under version control.
    Tasks, bugs, and change-requests live in the local tracker (spec S-006).
    """

    repo: Path
    """The repository root (the directory that contains the project folder)."""

    project_dir: Path
    """The top-level artifact directory (e.g. ``repo/project``)."""

    specs: Path
    """``project_dir/specs``."""

    tracker: Path
    """The local work-item tracker folder (``[tracker] dir``; outside version control)."""

    tasks: Path
    """``tracker/tasks`` — task files; state is the ``status`` field."""

    bugs: Path
    """``tracker/bugs`` — bug files; state is the ``status`` field."""

    change_requests: Path
    """``tracker/change-requests`` — change-request files."""

    decisions: Path
    """``project_dir/decisions``."""

    docs: Path
    """``project_dir/docs``."""

    @classmethod
    def _from_repo_and_project_dir_name(
        cls, repo: Path, project_dir_name: str
    ) -> "ProjectRoot":
        """Build a ProjectRoot from a repo root and the artifact folder name."""
        pd = repo / project_dir_name
        tracker = resolve_tracker_dir(repo)
        return cls(
            repo=repo,
            project_dir=pd,
            specs=pd / "specs",
            decisions=pd / "decisions",
            docs=pd / "docs",
            tracker=tracker,
            tasks=tracker / "tasks",
            bugs=tracker / "bugs",
            change_requests=tracker / "change-requests",
        )


def find_project_root(cwd: Path, *, root: Path | None = None) -> ProjectRoot:
    """Locate the project by its ``.ai-team.toml`` and return its artifact paths.

    The explicit *root*, else ``AI_TEAM_ROOT``, else the nearest marker walking
    up from *cwd* names the project; the first marker found is the project.

    Raises
    ------
    MarkerNotFound
        When no ``.ai-team.toml`` is found.
    ProjectFolderMissing
        When the marker's ``[project] dir`` names a folder that does not exist.
        The search never continues to a marker above it.
    """
    repo = _find_marker_folder(cwd.resolve(), root)
    marker = read_marker(repo)
    dir_name = marker_project_dir(marker)
    if dir_name is None or not (repo / dir_name).is_dir():
        raise ProjectFolderMissing(dir_name or "(no valid [project] dir)")
    return ProjectRoot._from_repo_and_project_dir_name(repo, dir_name)


def _find_marker_folder(cwd: Path, root: Path | None) -> Path:
    """Return the folder holding the project's ``.ai-team.toml``."""
    env_root = os.environ.get("AI_TEAM_ROOT")
    explicit = root or (Path(env_root) if env_root else None)
    if explicit is not None:
        folder = explicit.resolve()
        if (folder / MARKER_NAME).is_file():
            return folder
        raise MarkerNotFound()
    for candidate in (cwd, *cwd.parents):
        if (candidate / MARKER_NAME).is_file():
            return candidate
    raise MarkerNotFound()
