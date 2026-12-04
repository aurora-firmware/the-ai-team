"""
ai_team.core.config — shared ``.ai-team.toml`` settings and placeholder rendering.

Provides:
  - ``ProjectSettingError``, ``MarkerNotFound`` and ``ProjectFolderMissing`` — the
    errors of a project that is not set up, each carrying its stderr message.
  - ``is_valid_project_dir(value)`` — whether ``[project] dir`` is a usable
    relative folder, at any depth (``ai-team`` or ``docs/ai-team``).
  - ``is_valid_tracker_dir(value)`` — whether ``[tracker] dir`` is a string
    with something other than whitespace in it.
  - ``is_valid_branch_name(value)`` — whether a ``[git]`` branch setting is a
    usable branch name.
  - ``REQUIRED_SETTINGS`` and ``SettingMissing`` — the four settings every
    command that needs one fails without, and the error naming it. No default
    is ever used.
  - ``read_marker(repo)`` — the parsed marker, or an empty table when it is
    missing or unreadable.
  - ``required_setting(data, setting)`` — the valid value of a required
    key, or ``SettingMissing``.
  - ``integration_branch(repo)`` — the configured integration branch.
  - ``release_branch(repo)`` — the configured release branch.
  - ``render_placeholders(text, ...)`` — fill the ``{{project_dir}}``,
    ``{{integration_branch}}`` and ``{{release_branch}}`` placeholders used by
    the packaged sources.

This module has no Typer dependency and imports nothing else from ai_team.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import NamedTuple

PROJECT_DIR_PLACEHOLDER = "{{project_dir}}"
INTEGRATION_BRANCH_PLACEHOLDER = "{{integration_branch}}"
RELEASE_BRANCH_PLACEHOLDER = "{{release_branch}}"

SETUP_HINT = "/ai-team:setup"


class RequiredSetting(NamedTuple):
    """One key a command cannot run without."""

    table: str
    key: str
    purpose: str
    """What the key is for, as the sentence ``It <purpose>`` of the error."""
    is_valid: Callable[[object], bool]


class ProjectSettingError(RuntimeError):
    """A project setting a command needs is absent; the message is for stderr."""


class MarkerNotFound(ProjectSettingError):
    """No ``.ai-team.toml`` was found."""

    def __init__(self) -> None:
        super().__init__(
            "No .ai-team.toml was found. It marks the project root and holds its "
            f"settings; {SETUP_HINT} sets the project up."
        )


class ProjectFolderMissing(ProjectSettingError):
    """The folder ``[project] dir`` names does not exist."""

    def __init__(self, folder: str) -> None:
        super().__init__(
            f"The project folder '{folder}' named by [project] dir in .ai-team.toml "
            f"does not exist. Create it or correct the setting, or run {SETUP_HINT}."
        )


class SettingMissing(ProjectSettingError):
    """A required ``.ai-team.toml`` key is missing, empty or invalid."""

    def __init__(self, setting: RequiredSetting, *, is_invalid: bool) -> None:
        state = "invalid" if is_invalid else "missing"
        super().__init__(
            f"[{setting.table}] {setting.key} is {state} in .ai-team.toml. "
            f"It {setting.purpose}, which this command needs. Ask the product "
            f"owner for it and record it in .ai-team.toml, or run {SETUP_HINT}."
        )


_BRANCH_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")


def is_valid_project_dir(value: object) -> bool:
    """Return True for a relative folder path with no ``.`` or ``..`` components."""
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    if value.startswith("/") or value.endswith("/"):
        return False
    parts = PurePosixPath(value).parts
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def is_valid_tracker_dir(value: object) -> bool:
    """Return True for a string with something other than whitespace in it."""
    return isinstance(value, str) and bool(value.strip())


def is_valid_branch_name(value: object) -> bool:
    """Return True for a plain git branch name (no spaces, ``..``, or ``//``)."""
    if not isinstance(value, str) or _BRANCH_PATTERN.fullmatch(value) is None:
        return False
    return not (
        ".." in value
        or "//" in value
        or value.endswith(("/", ".", ".lock"))
        or "/." in value
    )


PROJECT_DIR_SETTING = RequiredSetting(
    "project",
    "dir",
    "names the folder that holds the project's specs, decisions and docs",
    is_valid_project_dir,
)
TRACKER_DIR_SETTING = RequiredSetting(
    "tracker",
    "dir",
    "names the folder that holds the tasks, bugs and change-requests",
    is_valid_tracker_dir,
)
INTEGRATION_BRANCH_SETTING = RequiredSetting(
    "git",
    "integration_branch",
    "names the branch that task and bug branches are created from and merged into",
    is_valid_branch_name,
)
RELEASE_BRANCH_SETTING = RequiredSetting(
    "git",
    "release_branch",
    "names the branch the integration branch merges into after the Gate 5 sign-off",
    is_valid_branch_name,
)
REQUIRED_SETTINGS = (
    PROJECT_DIR_SETTING,
    TRACKER_DIR_SETTING,
    INTEGRATION_BRANCH_SETTING,
    RELEASE_BRANCH_SETTING,
)


def read_marker(repo: Path) -> dict:
    """Return the parsed ``repo/.ai-team.toml``, or ``{}`` when absent or invalid."""
    marker = repo / ".ai-team.toml"
    if not marker.is_file():
        return {}
    try:
        with marker.open("rb") as stream:
            return tomllib.load(stream)
    except OSError, tomllib.TOMLDecodeError:
        return {}


def _table_value(data: dict, table: str, key: str) -> object:
    section = data.get(table)
    return section.get(key) if isinstance(section, dict) else None


def marker_project_dir(data: dict) -> str | None:
    """Return the valid ``[project] dir`` of a parsed marker, else None."""
    value = _table_value(data, "project", "dir")
    return value if is_valid_project_dir(value) else None


def marker_integration_branch(data: dict) -> str | None:
    """Return the valid ``[git] integration_branch`` of a parsed marker, else None."""
    value = _table_value(data, "git", "integration_branch")
    return value if is_valid_branch_name(value) else None


def marker_release_branch(data: dict) -> str | None:
    """Return the valid ``[git] release_branch`` of a parsed marker, else None."""
    value = _table_value(data, "git", "release_branch")
    return value if is_valid_branch_name(value) else None


def required_setting(data: dict, setting: RequiredSetting) -> str:
    """Return the valid value of *setting* in a parsed marker.

    Raises ``SettingMissing`` when the key is absent or empty (missing) or does
    not pass its validator (invalid).
    """
    value = _table_value(data, setting.table, setting.key)
    if value is None or value == "":
        raise SettingMissing(setting, is_invalid=False)
    if not setting.is_valid(value):
        raise SettingMissing(setting, is_invalid=True)
    return value


def baseline_test_command(repo: Path) -> str | None:
    """Return the ``[test] baseline`` command of the project at *repo*, else None."""
    value = _table_value(read_marker(repo), "test", "baseline")
    return value.strip() if isinstance(value, str) and value.strip() else None


def integration_branch(repo: Path) -> str:
    """Return the integration branch of the project at *repo*, or raise ``SettingMissing``."""
    return required_setting(read_marker(repo), INTEGRATION_BRANCH_SETTING)


def release_branch(repo: Path) -> str:
    """Return the release branch of the project at *repo*, or raise ``SettingMissing``."""
    return required_setting(read_marker(repo), RELEASE_BRANCH_SETTING)


def render_placeholders(
    text: str, *, project_dir: str, integration_branch: str, release_branch: str
) -> str:
    """Replace the packaged-source placeholders with the project's settings."""
    return (
        text.replace(PROJECT_DIR_PLACEHOLDER, project_dir)
        .replace(INTEGRATION_BRANCH_PLACEHOLDER, integration_branch)
        .replace(RELEASE_BRANCH_PLACEHOLDER, release_branch)
    )
