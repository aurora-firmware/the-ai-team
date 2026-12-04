"""`ai-team log` — append a dated entry to a task or bug file."""

from __future__ import annotations

import sys
from pathlib import Path

import typer
from typer.core import TyperGroup

from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.workitems import ENTRY_KINDS, STAGES, append_entry, set_fields

NAME = "log"


class _Group(TyperGroup):
    allow_interspersed_args = True


app = typer.Typer(
    help="Append a dated entry to a task or bug file.",
    invoke_without_command=True,
    cls=_Group,
)


@app.callback()
def default(
    item_id: str = typer.Argument(..., help="Task or bug ID."),
    entry: str = typer.Argument(..., help="One of: " + ", ".join(ENTRY_KINDS)),
    file: Path | None = typer.Option(
        None, "--file", help="Read the entry text from this file instead of stdin."
    ),
    text: str | None = typer.Option(None, "--text", help="The entry text."),
    re_review: bool = typer.Option(
        False, "--re-review", help="Mark a guidance entry as needing a new review."
    ),
    stage: str | None = typer.Option(
        None, "--stage", help="Stage to record instead of the entry's own."
    ),
) -> None:
    """Append the text under the entry's heading and record the stage it leads to.

    A missing section is created. Headings inside the text are pushed below the
    entry's own, so the text cannot end the section it is appended to.
    """
    if entry not in ENTRY_KINDS:
        typer.echo(
            f"Unknown entry '{entry}'; use one of: " + ", ".join(ENTRY_KINDS), err=True
        )
        raise typer.Exit(code=1)
    if stage is not None and stage not in STAGES:
        typer.echo(
            f"Unknown stage '{stage}'; use one of: " + ", ".join(STAGES), err=True
        )
        raise typer.Exit(code=1)
    if text is None:
        try:
            text = file.read_text(encoding="utf-8") if file else sys.stdin.read()
        except (OSError, ValueError) as exc:
            typer.echo(f"Cannot read the entry text: {exc}", err=True)
            raise typer.Exit(code=1) from exc
    if not text.strip():
        typer.echo("The entry text is empty.", err=True)
        raise typer.Exit(code=1)

    kind, path = find_work_item(project_root("tracker"), item_id)
    heading = append_entry(
        path, kind, entry, text, suffix=" (re-review)" if re_review else ""
    )
    new_stage = stage or ("review" if re_review else ENTRY_KINDS[entry][2])
    if new_stage is not None:
        set_fields(path, kind, {"stage": new_stage})
    typer.echo(heading)
