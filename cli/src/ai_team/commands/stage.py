"""`ai-team stage` — read or record where a work item is in its review cycle."""

from __future__ import annotations

import typer
from typer.core import TyperGroup

from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.fs import read_artifact
from ai_team.core.workitems import STAGES, field, set_fields

NAME = "stage"


class _Group(TyperGroup):
    allow_interspersed_args = True


app = typer.Typer(
    help="Read or record the review-cycle stage of a task or bug.",
    invoke_without_command=True,
    cls=_Group,
)


@app.callback()
def default(
    item_id: str = typer.Argument(..., help="Task or bug ID."),
    stage: str | None = typer.Argument(
        None, help="Stage to record, one of: " + ", ".join(STAGES)
    ),
) -> None:
    """Print the stage of a work item, or record a new one.

    The stage is where a loop re-enters the cycle when it resumes the item.
    """
    kind, path = find_work_item(project_root("tracker"), item_id)
    if stage is None:
        model, _ = read_artifact(path, kind)
        typer.echo(str(field(model, "stage") or ""))
        return
    if stage not in STAGES:
        typer.echo(
            f"Unknown stage '{stage}'; use one of: " + ", ".join(STAGES), err=True
        )
        raise typer.Exit(code=1)
    set_fields(path, kind, {"stage": stage})
    typer.echo(stage)
