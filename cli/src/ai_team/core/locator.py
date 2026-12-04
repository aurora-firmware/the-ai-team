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
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from ai_team.core.config import (
    PROJECT_DIR_SETTING,
    TRACKER_DIR_SETTING,
    MarkerNotFound,
    ProjectFolderMissing,
    integration_branch,
    read_marker,
    release_branch,
    required_setting,
)
from ai_team.core.tracker import resolve_tracker_dir

MARKER_NAME = ".ai-team.toml"


@dataclass(frozen=True)
class ProjectRoot:
    """Absolute paths to every AI-team artifact directory in a project.

    Specs, ADRs, and docs live in the project directory under version control.
    Tasks, bugs, and change-requests live in the local tracker (spec S-006).

    Each group resolves on first use and is cached, so a command fails only for
    a setting it needs, with no default used for a missing one:
    ``project_dir``, ``specs``, ``decisions`` and ``docs`` need a valid
    ``[project] dir`` whose folder exists; ``tracker``, ``tasks``, ``bugs`` and
    ``change_requests`` need ``[tracker] dir``; ``integration_branch`` and
    ``release_branch`` need their ``[git]`` key.
    """

    repo: Path
    """The repository root (the directory that contains ``.ai-team.toml``)."""

    _project_dir: Path | None = field(default=None, repr=False)
    _tracker: Path | None = field(default=None, repr=False)

    @classmethod
    def _with_paths(cls, repo: Path, project_dir: Path, tracker: Path) -> ProjectRoot:
        """Build a ProjectRoot whose folders are already known, not read."""
        return cls(repo, project_dir, tracker)

    @cached_property
    def project_dir(self) -> Path:
        """The top-level artifact directory (``[project] dir`` under ``repo``)."""
        if self._project_dir is not None:
            return self._project_dir
        name = required_setting(read_marker(self.repo), PROJECT_DIR_SETTING)
        if not (self.repo / name).is_dir():
            raise ProjectFolderMissing(name)
        return self.repo / name

    @cached_property
    def specs(self) -> Path:
        """``project_dir/specs``."""
        return self.project_dir / "specs"

    @cached_property
    def decisions(self) -> Path:
        """``project_dir/decisions``."""
        return self.project_dir / "decisions"

    @cached_property
    def docs(self) -> Path:
        """``project_dir/docs``."""
        return self.project_dir / "docs"

    @cached_property
    def tracker(self) -> Path:
        """The local work-item tracker folder (``[tracker] dir``; outside version control)."""
        if self._tracker is not None:
            return self._tracker
        value = required_setting(read_marker(self.repo), TRACKER_DIR_SETTING)
        return resolve_tracker_dir(self.repo, value)

    @cached_property
    def tasks(self) -> Path:
        """``tracker/tasks`` — task files; state is the ``status`` field."""
        return self.tracker / "tasks"

    @cached_property
    def bugs(self) -> Path:
        """``tracker/bugs`` — bug files; state is the ``status`` field."""
        return self.tracker / "bugs"

    @cached_property
    def change_requests(self) -> Path:
        """``tracker/change-requests`` — change-request files."""
        return self.tracker / "change-requests"

    @property
    def integration_branch(self) -> str:
        """``[git] integration_branch``."""
        return integration_branch(self.repo)

    @property
    def release_branch(self) -> str:
        """``[git] release_branch``."""
        return release_branch(self.repo)


def find_project_root(cwd: Path, *, root: Path | None = None) -> ProjectRoot:
    """Locate the project by its ``.ai-team.toml`` and return its artifact paths.

    The explicit *root*, else ``AI_TEAM_ROOT``, else the nearest marker walking
    up from *cwd* names the project; the first marker found is the project.
    The settings are read when a group is first used, never here.

    Raises
    ------
    MarkerNotFound
        When no ``.ai-team.toml`` is found.
    """
    return ProjectRoot(_find_marker_folder(cwd.resolve(), root))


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
