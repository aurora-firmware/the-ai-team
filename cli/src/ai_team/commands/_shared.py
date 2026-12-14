"""Helpers shared by tracker-aware commands (not a command module: no ``NAME``)."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import typer

from ai_team.core.config import ProjectSettingError, integration_branch
from ai_team.core.fs import ArtifactKind, read_artifact, write_artifact
from ai_team.core.ids import overview_exists
from ai_team.core.locator import ProjectRoot, find_project_root
from ai_team.core.tracker import find_item
from ai_team.core.workitems import branch_exists, choose_branch, git

OVERVIEW_HINT = (
    "Hint: this project has no system overview (S-000). "
    "Create one with `ai-team spec new --overview`, "
    "or ask your agent to use the new-system-overview skill."
)


def project_root(*needs: str) -> ProjectRoot:
    """Locate the project from the cwd and resolve the declared groups.

    Each name in *needs* is a ``ProjectRoot`` group (``project_dir``, ``tracker``,
    ``integration_branch``, ``release_branch``). Touching it here makes a missing
    key fail the command before it reads, prints or writes anything (S-011 REQ-021).
    """
    root = find_project_root(Path.cwd())
    for name in needs:
        getattr(root, name)
    return root


def _json_value(value: object) -> object:
    """Return a frontmatter value as JSON: a list of strings, a string, or null."""
    if value is None:
        return None
    if isinstance(value, list):
        return [str(entry) for entry in value]
    return str(value)


def find_work_item(root: ProjectRoot, item_id: str) -> tuple[str, Path]:
    """Return ``(kind, path)`` of the task or bug *item_id*, or exit with an error."""
    for kind, folder in (("task", root.tasks), ("bug", root.bugs)):
        path = find_item(folder, item_id)
        if path is not None:
            return kind, path
    typer.echo(f"No task or bug '{item_id}' in {root.tracker}", err=True)
    raise typer.Exit(code=1)


def claim_branch(
    root: ProjectRoot, path: Path, kind: str, model: object
) -> dict[str, object]:
    """Check out the branch the work item is claimed on, creating it when needed.

    ``choose_branch`` picks it. A plan branch that exists is checked out, and the
    item starts from its head; any other branch is created from the integration
    branch. Returns the ``branch`` and ``base-commit`` fields to record. Exits
    with the error, before anything is written, when the choice fails or git
    refuses.
    """
    try:
        branch = choose_branch(root, path, kind, model)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    base_branch = integration_branch(root.repo)
    if branch.startswith("feature/") and branch_exists(root.repo, branch):
        source, checkout = branch, ("checkout", branch)
    else:
        source, checkout = base_branch, ("checkout", "-b", branch, base_branch)
    code, out = git(root.repo, "rev-parse", "--verify", f"{source}^{{commit}}")
    if code == 0:
        base = out.strip()
        code, out = git(root.repo, *checkout)
    if code != 0:
        typer.echo(f"Cannot check out {branch}: {out.strip()}", err=True)
        raise typer.Exit(code=1)
    return {"branch": branch, "base-commit": base}


def artifact_object(model: object, path: Path) -> dict[str, object]:
    """Return the flat JSON object of an artifact: its frontmatter fields plus ``path``.

    Every ``--json`` output of ``new``, ``list`` and ``show`` goes through this
    function so the three commands cannot drift apart (S-006 REQ-017).
    """
    source_map = getattr(model, "_source_map", None) or {}
    fields: dict[str, object] = {
        str(key): _json_value(value) for key, value in source_map.items()
    }
    fields["path"] = str(path.resolve())
    return fields


def artifact_object_from_file(path: Path, kind: ArtifactKind) -> dict[str, object]:
    """Parse the artifact file at *path* and return its flat JSON object."""
    model, _ = read_artifact(path, kind)
    return artifact_object(model, path)


def hint_missing_overview(root: ProjectRoot) -> None:
    """Write the advisory missing-S-000 hint to stderr; stdout and exit codes are untouched."""
    try:
        has_overview = overview_exists(root)
    except OSError, ValueError, ProjectSettingError:
        # The hint is advisory: an unreadable specs folder or file (including
        # undecodable text, a ValueError) must never block the command, nor
        # must a [project] dir that a tracker-only command does not need.
        return
    if not has_overview:
        typer.echo(OVERVIEW_HINT, err=True)


def template_body(template: str, label: str) -> str:
    """Return markdown body text after the YAML frontmatter block of *template*."""
    if not template.startswith("---"):
        raise ValueError(f"{label} template is missing opening frontmatter fence.")

    rest = template[3:]
    close_idx = rest.find("\n---")
    if close_idx == -1:
        raise ValueError(f"{label} template is missing closing frontmatter fence.")

    body = rest[close_idx + 5 :]
    if body.startswith("\n"):
        body = body[1:]
    return body


def append_work_log_entry(path: Path, kind: str, text: str) -> None:
    """Append a dated ``### Session N`` entry containing *text* under ``## Work Log``."""
    model, body = read_artifact(path, kind)  # type: ignore[arg-type]
    lines = body.splitlines()
    heading = "## Work Log"

    try:
        start = lines.index(heading)
    except ValueError:
        lines.extend(["", heading, ""])
        start = len(lines) - 3

    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith("## "):
            end = idx
            break

    session_numbers: list[int] = []
    for line in lines[start:end]:
        match = re.match(r"^### Session (\d+)\b", line)
        if match is not None:
            session_numbers.append(int(match.group(1)))
    next_session = max(session_numbers, default=0) + 1

    entry = ["", f"### Session {next_session} — {date.today().isoformat()}", text]
    lines = lines[:end] + entry + lines[end:]
    new_body = "\n".join(lines).rstrip() + "\n"
    write_artifact(path, model, new_body, overwrite=True)
