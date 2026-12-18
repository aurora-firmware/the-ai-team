"""`ai-team show` command for displaying artifact files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import typer
from rich.markdown import Markdown
from typer.core import TyperGroup

from ai_team.commands._shared import artifact_object, project_root
from ai_team.core.fs import read_artifact
from ai_team.core.locator import ProjectRoot
from ai_team.core.tracker import iter_items
from ai_team.render import console, print_json

NAME = "show"


class _ShowGroup(TyperGroup):
    """Allow options after positional args for callback-style default command."""

    allow_interspersed_args = True


app = typer.Typer(
    help="Show an artifact by identifier.",
    invoke_without_command=True,
    cls=_ShowGroup,
)


Kind = Literal["task", "bug", "change-request", "spec", "adr"]


_FOLDER_KEYS = {"S-": ("project_dir",), "ADR-": ("project_dir",)}
_FOLDER_KEYS |= {prefix: ("tracker",) for prefix in ("T-", "B-", "CR-")}


def _needed_groups(identifier: str) -> tuple[str, ...]:
    """Return the groups to resolve for *identifier*: both unless it is a whole ID."""
    for prefix, groups in _FOLDER_KEYS.items():
        if re.fullmatch(rf"{prefix}\d+", identifier, re.IGNORECASE):
            return groups
    return ("project_dir", "tracker")


def _search_roots(
    root: ProjectRoot, groups: tuple[str, ...]
) -> list[tuple[Kind, Path]]:
    candidates: list[tuple[Kind, str, str]] = [
        ("task", "tracker", "tasks"),
        ("bug", "tracker", "bugs"),
        ("change-request", "tracker", "change_requests"),
        ("spec", "project_dir", "specs"),
        ("adr", "project_dir", "decisions"),
    ]
    return [
        (kind, getattr(root, attribute))
        for kind, group, attribute in candidates
        if group in groups
    ]


def _artifact_files(roots: list[tuple[Kind, Path]]) -> list[tuple[Kind, Path]]:
    files: list[tuple[Kind, Path]] = []
    for kind, folder in roots:
        files.extend((kind, path) for path in iter_items(folder))
    return files


def _matches_identifier(identifier: str, kind: Kind, path: Path) -> bool:
    token = identifier.lower()
    if token in path.stem.lower():
        return True

    if kind == "spec":
        return False

    try:
        model, _ = read_artifact(path, kind)
    except ValueError:  # an unreadable file is not the one asked for
        return False
    return model.id is not None and token == model.id.lower()


def _resolve_matches(
    identifier: str, roots: list[tuple[Kind, Path]]
) -> list[tuple[Kind, Path]]:
    return [
        (kind, path)
        for kind, path in _artifact_files(roots)
        if _matches_identifier(identifier, kind, path)
    ]


@app.callback()
def default(
    identifier: str,
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Show an artifact file by ID or slug fragment."""
    groups = _needed_groups(identifier)
    root = project_root(*groups)
    search_roots = _search_roots(root, groups)
    matches = _resolve_matches(identifier, search_roots)
    if not matches:
        searched = ", ".join(str(folder) for _, folder in search_roots)
        typer.echo(
            f"Artifact '{identifier}' not found. Searched roots: {searched}",
            err=True,
        )
        raise typer.Exit(code=1)

    if len(matches) > 1:
        typer.echo(
            f"Multiple artifacts matched '{identifier}':",
            err=True,
        )
        for _, match in matches:
            typer.echo(f"- {match}", err=True)
        raise typer.Exit(code=1)

    kind, selected = matches[0]
    if as_json:
        model, body = read_artifact(selected, kind)
        print_json({**artifact_object(model, selected), "body": body})
        return

    # AC-1 requires rendering markdown output through Rich.
    console.print(Markdown(selected.read_text(encoding="utf-8")))
