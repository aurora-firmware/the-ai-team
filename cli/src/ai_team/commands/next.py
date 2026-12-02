"""`ai-team next` — pick the work item a loop takes next."""

from __future__ import annotations

import typer

from ai_team.commands._shared import artifact_object, project_root
from ai_team.core.models import parse_bug, parse_task
from ai_team.core.workitems import load_items, select_next
from ai_team.render import print_json

NAME = "next"
app = typer.Typer(help="Pick the next task or bug a loop works on.")


def _emit_next(kind: str, as_json: bool) -> None:
    root = project_root()
    folder, parser = (
        (root.tasks, parse_task) if kind == "task" else (root.bugs, parse_bug)
    )
    items, invalid = load_items(folder, parser)
    selected, action, waiting = select_next(items, kind=kind)
    payload: dict[str, object] = {
        "action": action,
        "item": None if selected is None else artifact_object(selected[1], selected[0]),
        "waiting": waiting,
        "blocked": [str(model.id) for _, model in items if model.status == "blocked"],
        "invalid": invalid,
    }
    if as_json:
        print_json(payload)
        return
    if selected is None:
        typer.echo(f"No {kind} can run.")
    else:
        typer.echo(f"{action} {selected[1].id} {selected[0].resolve()}")
    for entry in waiting:
        typer.echo(f"waiting {entry['id']}: {', '.join(entry['waits_for'])}")
    for entry in invalid:
        typer.echo(f"invalid {entry['path']}: {entry['reason']}", err=True)


@app.command()
def tasks(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Pick the next task: an in-progress one to resume, else the pending task
    with the highest priority, then the oldest, whose depends-on tasks are completed."""
    _emit_next("task", as_json)


@app.command()
def bugs(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Pick the next bug: an in-progress one to resume, else the open bug with
    the highest severity, then the oldest."""
    _emit_next("bug", as_json)
