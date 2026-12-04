"""Read-only resolution and validation of the AI-team repository layout."""

from __future__ import annotations

import importlib.resources as resources
import re
import subprocess
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources.abc import Traversable
from pathlib import Path

from ai_team.core.config import (
    is_valid_branch_name,
    is_valid_project_dir,
    is_valid_tracker_dir,
)
from ai_team.core.locator import ProjectRoot
from ai_team.core.tool_paths import EXPORT_IGNORED_NAMES, EXPORT_PATHS
from ai_team.core.tracker import is_inside, resolve_tracker_dir
from ai_team.core.validate import Finding as ArtifactFinding
from ai_team.core.validate import validate_project

_GUIDANCE_FILENAME = "AGENTS.md"
_GUIDANCE_HEADINGS = (
    "Build and Install",
    "Test",
    "Run",
    "Lint and Format",
    "Key Conventions",
)
_HEADING_PATTERN = re.compile(r"^##[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)


@dataclass(frozen=True)
class LayoutFinding:
    """One actionable violation of a numbered layout validation level."""

    level: int
    path: str
    problem: str
    suggested_fix: str


@dataclass(frozen=True)
class LayoutContract:
    """Locally resolved inputs used by every layout validation level.

    ``project_dir`` is ``None`` and ``tracker_dir_valid`` is False when the marker
    does not hold a usable value: there is no default to fall back on.
    """

    repo: Path
    marker: Path
    project_dir: Path | None
    tracker_dir_valid: bool


_SETUP_FIX = "Run /ai-team:setup to write the missing settings to .ai-team.toml."

_Key = tuple[str, str, Callable[[object], bool], str]
_REQUIRED_KEYS: tuple[_Key, ...] = (
    (
        "project",
        "dir",
        is_valid_project_dir,
        "a relative directory path inside the repository without '..'",
    ),
    ("tracker", "dir", is_valid_tracker_dir, "a non-empty string"),
    (
        "git",
        "integration_branch",
        is_valid_branch_name,
        "a plain git branch name without spaces, '..' or '//'",
    ),
    (
        "git",
        "release_branch",
        is_valid_branch_name,
        "a plain git branch name without spaces, '..' or '//'",
    ),
)


def _finding(
    level: int,
    path: str,
    problem: str,
    suggested_fix: str,
) -> LayoutFinding:
    return LayoutFinding(level, path, problem, suggested_fix)


def _marker_finding(problem: str) -> LayoutFinding:
    return _finding(1, ".ai-team.toml", problem, _SETUP_FIX)


def _read_marker(marker: Path) -> tuple[dict, LayoutFinding | None]:
    if not marker.is_file():
        return {}, _marker_finding(
            "Repository marker .ai-team.toml is missing; project settings cannot be resolved."
        )
    try:
        with marker.open("rb") as stream:
            return tomllib.load(stream), None
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return {}, _marker_finding(f"Repository marker .ai-team.toml is invalid: {exc}")


def resolve_layout(repo: Path) -> tuple[LayoutContract, list[LayoutFinding]]:
    """Resolve the marker's required settings without mutation or defaults."""

    repo = repo.resolve()
    marker = repo / ".ai-team.toml"
    data, marker_finding = _read_marker(marker)
    if marker_finding is not None:
        return LayoutContract(repo, marker, None, False), [marker_finding]

    findings: list[LayoutFinding] = []
    valid: dict[tuple[str, str], object] = {}
    for table, key, is_valid, constraint in _REQUIRED_KEYS:
        section = data.get(table)
        value = section.get(key) if isinstance(section, dict) else None
        if is_valid(value):
            valid[(table, key)] = value
            continue
        state = "missing" if value is None else "empty or invalid"
        findings.append(
            _marker_finding(
                f"Marker value [{table}] {key} is {state}; it must be {constraint}."
            )
        )
    project_value = valid.get(("project", "dir"))
    return (
        LayoutContract(
            repo=repo,
            marker=marker,
            project_dir=repo / project_value
            if isinstance(project_value, str)
            else None,
            tracker_dir_valid=("tracker", "dir") in valid,
        ),
        sorted(findings, key=_sort_key),
    )


def _resource_directories(root: Traversable) -> list[Path]:
    """Return directory paths below an importlib Traversable resource root."""

    directories: list[Path] = []

    def walk(node: Traversable, relative: Path) -> None:
        for child in node.iterdir():
            if child.is_dir() and child.name not in EXPORT_IGNORED_NAMES:
                child_relative = relative / child.name
                directories.append(child_relative)
                walk(child, child_relative)

    walk(root, Path())
    return directories


def _expected_directories(contract: LayoutContract) -> list[Path]:
    scaffold_root = resources.files("ai_team.init").joinpath("sources")
    expected: list[Path] = []
    if contract.project_dir is not None:
        expected.append(contract.project_dir)
        expected.extend(
            contract.project_dir / relative
            for relative in _resource_directories(scaffold_root.joinpath("project"))
        )
    for scaffold_subfolder, destination in EXPORT_PATHS:
        destination_root = contract.repo / destination
        expected.append(destination_root)
        expected.extend(
            destination_root / relative
            for relative in _resource_directories(
                scaffold_root.joinpath(scaffold_subfolder)
            )
        )
    return expected


def _missing_directory_fix(contract: LayoutContract, path: Path) -> str:
    """Suggest the init command that recreates a missing scaffold directory."""
    if contract.project_dir is not None and path.is_relative_to(contract.project_dir):
        return "Create the directory by restoring the current scaffold or rerunning 'ai-team init'."
    return "Create the directory by restoring the current scaffold or running 'ai-team init --update-skills'."


def _not_completed(level: int, check: str, key: str) -> LayoutFinding:
    return _finding(
        level,
        ".ai-team.toml",
        f"{check} not completed: {key} is missing or invalid.",
        _SETUP_FIX,
    )


def _tracker_findings(contract: LayoutContract) -> list[LayoutFinding]:
    """Report an in-repository tracker that git does not ignore."""

    findings: list[LayoutFinding] = []
    if not contract.tracker_dir_valid:
        return [_not_completed(1, "Tracker ignore check", "[tracker] dir")]
    tracker = resolve_tracker_dir(contract.repo)
    if is_inside(tracker, contract.repo):
        display_path = tracker.relative_to(contract.repo).as_posix()
        try:
            completed = subprocess.run(
                ["git", "-C", str(contract.repo), "check-ignore", "-q", display_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            completed = None
        if completed is not None and completed.returncode == 1:
            findings.append(
                _finding(
                    1,
                    display_path,
                    f"Tracker folder '{display_path}' is inside the repository but not ignored by git.",
                    f"Add '/{display_path.split('/')[0]}/' to the repository's root .gitignore.",
                )
            )
    return findings


def check_level_1(contract: LayoutContract) -> list[LayoutFinding]:
    """Report missing directories and tracker ignore problems."""

    findings = _tracker_findings(contract)
    if contract.project_dir is None:
        findings.append(_not_completed(1, "Project scaffold check", "[project] dir"))
    for path in _expected_directories(contract):
        if not path.is_dir():
            display_path = path.relative_to(contract.repo).as_posix()
            findings.append(
                _finding(
                    1,
                    display_path,
                    f"Required scaffold directory '{display_path}' is missing.",
                    _missing_directory_fix(contract, path),
                )
            )
    return sorted(findings, key=_sort_key)


_LEVEL_2_CODES = {
    "filename-pattern",
    "frontmatter-invalid",
    "id-missing",
    "id-pattern",
    "status-invalid",
}


def _artifact_suggested_fix(finding: ArtifactFinding) -> str:
    if finding.code == "filename-pattern":
        return "Rename the artifact to the filename convention stated in the problem."
    if finding.code == "status-invalid":
        return "Set the frontmatter status to one of the allowed values named in the problem."
    if finding.code == "id-pattern":
        return "Correct the frontmatter id to the required artifact ID pattern."
    if finding.code == "id-missing":
        return "Add the required artifact id to the YAML frontmatter."
    return (
        "Correct the YAML frontmatter and add every required field for this "
        "artifact type."
    )


def check_level_2(contract: LayoutContract) -> list[LayoutFinding]:
    """Report managed artifact naming, frontmatter, and status violations."""

    findings: list[LayoutFinding] = []
    scopes: list[dict[str, bool]] = []
    # The tracker scopes never read the project folder, so an unresolved
    # project dir leaves the root pointing at the repository itself.
    display_path = (
        ""
        if contract.project_dir is None
        else contract.project_dir.relative_to(contract.repo).as_posix()
    )
    root = ProjectRoot._from_repo_and_project_dir_name(contract.repo, display_path)
    # Tasks, bugs, and change-requests live in the tracker, so they are
    # checked even when the project directory is missing.
    if contract.tracker_dir_valid:
        scopes += [{"tasks": True}, {"bugs": True}, {"change_requests": True}]
    else:
        findings.append(_not_completed(2, "Tracker artifact checks", "[tracker] dir"))
    if contract.project_dir is None:
        findings.append(_not_completed(2, "Spec and decision checks", "[project] dir"))
    elif contract.project_dir.is_dir():
        scopes += [{"specs": True}, {"adrs": True}]
    else:
        findings.append(
            _finding(
                2,
                display_path,
                f"Spec and decision checks are blocked because project directory '{display_path}' is missing or is not a directory.",
                "Restore the configured project directory, then rerun the layout check.",
            )
        )
    for scope in scopes:
        try:
            artifact_findings = validate_project(root, **scope)
        except (OSError, UnicodeError) as exc:
            scope_name = next(iter(scope)).replace("_", " ")
            findings.append(
                _finding(
                    2,
                    display_path,
                    f"The {scope_name} artifact check is blocked: {exc}",
                    "Restore readable managed artifact inputs, then rerun the layout check.",
                )
            )
            continue

        findings.extend(
            _finding(
                2,
                finding.path,
                finding.message,
                _artifact_suggested_fix(finding),
            )
            for finding in artifact_findings
            if finding.code in _LEVEL_2_CODES
        )
    return sorted(findings, key=_sort_key)


def _markdown_sections(content: str) -> dict[str, str]:
    matches = list(_HEADING_PATTERN.finditer(content))
    return {
        match.group(1).strip(): content[
            match.end() : matches[index + 1].start()
            if index + 1 < len(matches)
            else len(content)
        ].strip()
        for index, match in enumerate(matches)
    }


def _content_lines(content: str) -> set[str]:
    return {
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.strip().startswith("```")
    }


def _starter_guidance_sections(filename: str) -> dict[str, str]:
    starter = resources.files("ai_team.init").joinpath("sources", "root", filename)
    return _markdown_sections(starter.read_text(encoding="utf-8"))


def _is_placeholder_section(content: str, starter_content: str) -> bool:
    content_lines = _content_lines(content)
    return not content_lines or content_lines <= _content_lines(starter_content)


def check_level_3(contract: LayoutContract) -> list[LayoutFinding]:
    """Report missing or placeholder root AGENTS.md guidance."""

    filename = _GUIDANCE_FILENAME
    path = contract.repo / filename
    if not path.is_file():
        return [
            _finding(
                3,
                filename,
                f"Root guidance file '{filename}' is missing.",
                f"Create '{filename}' and fill every required project-guidance section.",
            )
        ]

    try:
        content = path.read_text(encoding="utf-8")
        starter_sections = _starter_guidance_sections(filename)
    except (OSError, UnicodeError) as exc:
        return [
            _finding(
                3,
                filename,
                f"Root guidance checks for '{filename}' are blocked: {exc}",
                "Restore a readable UTF-8 guidance file, then rerun the layout check.",
            )
        ]

    findings: list[LayoutFinding] = []
    sections = _markdown_sections(content)
    for heading in _GUIDANCE_HEADINGS:
        if heading not in sections:
            findings.append(
                _finding(
                    3,
                    filename,
                    f"Root guidance file '{filename}' is missing required section '{heading}'.",
                    f"Add a '## {heading}' section containing project-specific guidance.",
                )
            )
        elif _is_placeholder_section(sections[heading], starter_sections[heading]):
            findings.append(
                _finding(
                    3,
                    filename,
                    f"Required section '{heading}' in '{filename}' contains only starter-template placeholder content.",
                    f"Replace the '{heading}' placeholder with project-specific guidance.",
                )
            )
    return sorted(findings, key=_sort_key)


def _sort_key(finding: LayoutFinding) -> tuple[int, str, str, str]:
    return finding.level, finding.path, finding.problem, finding.suggested_fix


def check_layout(repo: Path) -> list[LayoutFinding]:
    """Run implemented layout levels and return deterministic findings."""

    contract, findings = resolve_layout(repo)
    findings.extend(check_level_1(contract))
    findings.extend(check_level_2(contract))
    findings.extend(check_level_3(contract))
    return sorted(findings, key=_sort_key)
