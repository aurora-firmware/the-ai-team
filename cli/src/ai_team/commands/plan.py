"""`ai-team plan` — operations on the task plan of a spec or change-request."""

from __future__ import annotations

import typer

from ai_team.commands._shared import project_root
from ai_team.core.fs import update_status
from ai_team.core.models import parse_task
from ai_team.core.validate import spec_reference_aliases
from ai_team.core.workitems import load_items

NAME = "plan"
app = typer.Typer(help="Work on the task plan of a spec or change-request.")


@app.command()
def activate(
    plan_id: str = typer.Argument(..., help="Spec or change-request ID of the plan."),
) -> None:
    """Set every planned task of a plan to pending, and print their IDs."""
    root = project_root("tracker")
    aliases = spec_reference_aliases(root, plan_id)
    items, invalid = load_items(root.tasks, parse_task)
    for entry in invalid:
        typer.echo(f"Skipped {entry['path']}: {entry['reason']}", err=True)
    activated = 0
    named = 0
    for path, task in items:
        named += task.plan in aliases
        if task.status == "planned" and task.plan in aliases:
            update_status(path, "pending", kind="task")
            typer.echo(str(task.id))
            activated += 1
    if named == 0:
        typer.echo(f"No task names the plan '{plan_id}'.", err=True)
        raise typer.Exit(code=1)
    if activated == 0:
        typer.echo(f"The plan '{plan_id}' has no planned task left.", err=True)
