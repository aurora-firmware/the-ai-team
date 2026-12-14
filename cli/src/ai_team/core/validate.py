"""Validation checks for AI-team artifacts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ai_team.core.locator import ProjectRoot
from ai_team.core.models import (
    FrontmatterError,
    Task,
    parse_adr,
    parse_bug,
    parse_change_request,
    parse_spec,
    parse_task,
)
from ai_team.core.spec_content import SPEC_STATUSES, validate_feature_content
from ai_team.core.tracker import (
    BUG_STATUSES,
    CHANGE_REQUEST_STATUSES,
    TASK_STATUSES,
    TIERS,
    find_item,
    iter_items,
)


@dataclass(frozen=True)
class Finding:
    """A single validation result item."""

    path: str
    level: str
    code: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "path": self.path,
            "level": self.level,
            "code": self.code,
            "message": self.message,
        }


TASK_ID_RE = re.compile(r"^T-\d{3}$")
BUG_ID_RE = re.compile(r"^B-\d{3}$")
SPEC_ID_RE = re.compile(r"^S-\d{3}$")
ADR_ID_RE = re.compile(r"^ADR-\d{3}$")
CHANGE_REQUEST_ID_RE = re.compile(r"^CR-\d{3}$")
SLUGGED_FILENAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")
# New-style spec filenames: S-NNN-<slug>.md
SPEC_PREFIXED_FILENAME_RE = re.compile(r"^S-\d{3}-[a-z0-9][a-z0-9-]*\.md$")


def _should_skip(path: Path) -> bool:
    return path.name == ".gitkeep" or path.match("TEMPLATE-*.md")


def _iter_markdown_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(
        path
        for path in folder.glob("*.md")
        if path.is_file() and not _should_skip(path)
    )


def _finding(path: Path, root: ProjectRoot, code: str, message: str) -> Finding:
    return Finding(
        path=to_relative_path(path, root.repo),
        level="error",
        code=code,
        message=message,
    )


def _check_id_pattern(
    findings: list[Finding],
    root: ProjectRoot,
    path: Path,
    *,
    artifact_label: str,
    artifact_id: str,
    pattern: re.Pattern[str],
) -> None:
    if pattern.match(artifact_id):
        return
    findings.append(
        _finding(
            path,
            root,
            "id-pattern",
            (
                f"{artifact_label} id '{artifact_id}' does not match expected "
                f"pattern '{pattern.pattern}'."
            ),
        )
    )


def _check_stateful_filename(
    findings: list[Finding],
    root: ProjectRoot,
    path: Path,
    artifact_id: str,
) -> None:
    expected = re.compile(rf"^{re.escape(artifact_id)}-[a-z0-9][a-z0-9-]*\.md$")
    if expected.match(path.name):
        return
    findings.append(
        _finding(
            path,
            root,
            "filename-pattern",
            (
                f"Filename '{path.name}' does not match expected "
                f"'{artifact_id}-<slug>.md'."
            ),
        )
    )


def _check_status(
    findings: list[Finding],
    root: ProjectRoot,
    path: Path,
    artifact_label: str,
    status: str,
    allowed: tuple[str, ...],
) -> None:
    if status in allowed:
        return
    findings.append(
        _finding(
            path,
            root,
            "status-invalid",
            (
                f"{artifact_label} status '{status}' is not one of: "
                + ", ".join(allowed)
                + "."
            ),
        )
    )


def _check_spec_filename(
    findings: list[Finding],
    root: ProjectRoot,
    path: Path,
    *,
    spec_id: str | None,
) -> None:
    """Check spec filename against both legacy and new-style patterns.

    Accepts:
    - Legacy: ``<slug>.md`` (all-lowercase slug, no S-NNN prefix).
    - New-style: ``S-NNN-<slug>.md`` where the prefix matches the frontmatter id.

    Reports a ``filename-pattern`` finding when neither pattern matches, or when
    the S-NNN prefix is present but does not match the frontmatter id.
    """
    if SPEC_PREFIXED_FILENAME_RE.match(path.name):
        # New-style filename: verify prefix matches frontmatter id.
        id_prefix = path.name.split("-", 2)[:2]  # e.g. ["S", "001"]
        filename_id = "-".join(id_prefix)  # e.g. "S-001"
        if spec_id is not None and filename_id != spec_id:
            findings.append(
                _finding(
                    path,
                    root,
                    "filename-pattern",
                    (
                        f"Spec filename '{path.name}' id prefix '{filename_id}' "
                        f"does not match frontmatter id '{spec_id}'."
                    ),
                )
            )
        return
    if SLUGGED_FILENAME_RE.match(path.name):
        # Legacy filename: all-lowercase slug with no id prefix — always valid.
        return
    # Neither pattern matches.
    findings.append(
        _finding(
            path,
            root,
            "filename-pattern",
            (
                f"Spec filename '{path.name}' does not match "
                f"'<slug>.md' or 'S-NNN-<slug>.md'."
            ),
        )
    )


def _spec_reference_exists(reference: str, spec_slugs: set[str]) -> bool:
    if reference in spec_slugs:
        return True
    if reference.endswith(".md"):
        return reference[:-3] in spec_slugs
    return False


def spec_reference_aliases(root: ProjectRoot, reference: str) -> set[str]:
    """Return every task ``spec:`` value that refers to the same plan as *reference*.

    A spec can be cited by filename stem, bare slug, or frontmatter id, each
    optionally with ``.md``; all of them resolve to one alias set. A reference
    that names no spec (a change-request ID, or an unknown value) is its own
    only alias.
    """
    wanted = reference[:-3] if reference.endswith(".md") else reference
    for folder in (root.specs, root.specs / "archive"):
        for path in _iter_markdown_files(folder):
            entries = _spec_index_entries(path)
            if wanted in entries:
                return entries | {f"{entry}.md" for entry in entries}
    return {reference, wanted}


def plan_artifact_stem(root: ProjectRoot, reference: str) -> str | None:
    """Return the file stem of the change-request or spec that *reference* names.

    Every task of one plan resolves to the same stem, whichever form its
    ``plan`` field uses. None when *reference* names no artifact. The specs
    folder is read only when no change-request matches.
    """
    wanted = reference[:-3] if reference.endswith(".md") else reference
    path = find_item(root.change_requests, wanted)
    if path is not None:
        return path.stem
    for folder in (root.specs, root.specs / "archive"):
        for path in _iter_markdown_files(folder):
            if wanted in _spec_index_entries(path):
                return path.stem
    return None


def tier_finding(path: Path, root: ProjectRoot, task: Task) -> Finding | None:
    """Return a ``tier-invalid`` finding when *task* has a tier outside ``TIERS``."""
    if task.tier is None or task.tier in TIERS:
        return None
    return _finding(
        path,
        root,
        "tier-invalid",
        f"Tier '{task.tier}' is not one of: " + ", ".join(TIERS),
    )


def _spec_index_entries(path: Path) -> set[str]:
    """Return every reference string that should resolve to the spec at *path*.

    Accepts the full filename stem, the legacy bare slug (the stem with any
    ``S-NNN-`` prefix stripped), and the frontmatter ``id`` when present.
    """
    entries = {path.stem}
    prefix_match = SPEC_PREFIXED_FILENAME_RE.match(path.name)
    if prefix_match:
        bare_slug = path.stem.split("-", 2)[2]
        entries.add(bare_slug)
    try:
        spec = parse_spec(path)
    except FrontmatterError:
        return entries
    if spec.id is not None:
        entries.add(spec.id)
    return entries


def _build_spec_slugs(root: ProjectRoot) -> set[str]:
    """Build the set of reference strings that resolve to an existing spec.

    Scans both ``specs/`` and ``specs/archive/`` so archived specs remain
    resolvable by task ``spec:`` references.
    """
    spec_slugs: set[str] = set()
    for folder in (root.specs, root.specs / "archive"):
        for path in _iter_markdown_files(folder):
            spec_slugs.update(_spec_index_entries(path))
    return spec_slugs


def validate_project(
    root: ProjectRoot,
    *,
    tasks: bool = False,
    bugs: bool = False,
    specs: bool = False,
    adrs: bool = False,
    change_requests: bool = False,
) -> list[Finding]:
    """Validate selected artifact categories and return findings."""
    findings: list[Finding] = []

    # Cross-reference indexes are built independently from selected scopes so
    # `--tasks`, `--bugs`, and `--adrs` can still validate references.
    spec_slugs = _build_spec_slugs(root)
    change_request_ids = _existing_change_request_ids(root)
    task_ids = _existing_task_ids(root)
    adr_ids = _existing_adr_ids(root)

    if tasks:
        for path in iter_items(root.tasks):
            try:
                task = parse_task(path)
            except FrontmatterError as exc:
                findings.append(_finding(path, root, "frontmatter-invalid", str(exc)))
                continue

            _check_id_pattern(
                findings,
                root,
                path,
                artifact_label="Task",
                artifact_id=task.id,
                pattern=TASK_ID_RE,
            )
            _check_stateful_filename(findings, root, path, task.id)
            _check_status(findings, root, path, "Task", task.status, TASK_STATUSES)
            if (finding := tier_finding(path, root, task)) is not None:
                findings.append(finding)
            for field_name, reference in (("spec", task.spec), ("plan", task.plan)):
                if reference and not (
                    _spec_reference_exists(reference, spec_slugs)
                    or reference in change_request_ids
                ):
                    findings.append(
                        _finding(
                            path,
                            root,
                            f"task-{field_name}-missing",
                            (
                                f"Task {field_name} reference '{reference}' does "
                                "not resolve to an existing spec or change-request."
                            ),
                        )
                    )

    if bugs:
        for path in iter_items(root.bugs):
            try:
                bug = parse_bug(path)
            except FrontmatterError as exc:
                findings.append(_finding(path, root, "frontmatter-invalid", str(exc)))
                continue

            _check_id_pattern(
                findings,
                root,
                path,
                artifact_label="Bug",
                artifact_id=bug.id,
                pattern=BUG_ID_RE,
            )
            _check_stateful_filename(findings, root, path, bug.id)
            _check_status(findings, root, path, "Bug", bug.status, BUG_STATUSES)
            if bug.task and bug.task not in task_ids:
                findings.append(
                    _finding(
                        path,
                        root,
                        "bug-task-missing",
                        (
                            f"Bug task reference '{bug.task}' does not "
                            "resolve to an existing task."
                        ),
                    )
                )

    if specs:
        for path in _iter_markdown_files(root.specs):
            try:
                spec = parse_spec(path)
            except FrontmatterError as exc:
                findings.append(_finding(path, root, "frontmatter-invalid", str(exc)))
                continue

            source_map = spec._source_map or {}
            spec_id = source_map.get("id")
            if spec_id is None:
                findings.append(
                    _finding(
                        path,
                        root,
                        "id-missing",
                        "Spec frontmatter is missing required 'id' field.",
                    )
                )
            else:
                _check_id_pattern(
                    findings,
                    root,
                    path,
                    artifact_label="Spec",
                    artifact_id=str(spec_id),
                    pattern=SPEC_ID_RE,
                )

            _check_spec_filename(
                findings, root, path, spec_id=str(spec_id) if spec_id else None
            )
            _check_status(findings, root, path, "Spec", spec.status, SPEC_STATUSES)
            if spec_id != "S-000":
                for code, message in validate_feature_content(
                    path.read_text(encoding="utf-8"),
                    status=spec.status,
                ):
                    findings.append(_finding(path, root, code, message))

    if adrs:
        for path in _iter_markdown_files(root.decisions):
            try:
                adr = parse_adr(path)
            except FrontmatterError as exc:
                findings.append(_finding(path, root, "frontmatter-invalid", str(exc)))
                continue

            _check_id_pattern(
                findings,
                root,
                path,
                artifact_label="ADR",
                artifact_id=adr.id,
                pattern=ADR_ID_RE,
            )
            _check_stateful_filename(findings, root, path, adr.id)
            if adr.supersedes and adr.supersedes not in adr_ids:
                findings.append(
                    _finding(
                        path,
                        root,
                        "adr-supersedes-missing",
                        (
                            f"ADR supersedes reference '{adr.supersedes}' does not "
                            "resolve to an existing ADR."
                        ),
                    )
                )

    if change_requests:
        for path in iter_items(root.change_requests):
            try:
                cr = parse_change_request(path)
            except FrontmatterError as exc:
                findings.append(_finding(path, root, "frontmatter-invalid", str(exc)))
                continue

            _check_id_pattern(
                findings,
                root,
                path,
                artifact_label="Change request",
                artifact_id=cr.id,
                pattern=CHANGE_REQUEST_ID_RE,
            )
            _check_stateful_filename(findings, root, path, cr.id)
            _check_status(
                findings,
                root,
                path,
                "Change request",
                cr.status,
                CHANGE_REQUEST_STATUSES,
            )

    return findings


def _existing_change_request_ids(root: ProjectRoot) -> set[str]:
    change_request_ids: set[str] = set()
    for path in iter_items(root.change_requests):
        if not path.name.startswith("CR-"):
            continue
        try:
            change_request_ids.add(parse_change_request(path).id)
        except FrontmatterError:
            continue
    return change_request_ids


def _existing_task_ids(root: ProjectRoot) -> set[str]:
    task_ids: set[str] = set()
    for path in iter_items(root.tasks):
        if not path.name.startswith("T-"):
            continue
        try:
            task_ids.add(parse_task(path).id)
        except FrontmatterError:
            continue
    return task_ids


def _existing_adr_ids(root: ProjectRoot) -> set[str]:
    adr_ids: set[str] = set()
    for path in _iter_markdown_files(root.decisions):
        try:
            adr_ids.add(parse_adr(path).id)
        except FrontmatterError:
            continue
    return adr_ids


def to_relative_path(path: Path, repo: Path) -> str:
    """Return *path* relative to *repo* when possible."""
    try:
        return str(path.relative_to(repo))
    except ValueError:
        return str(path)
