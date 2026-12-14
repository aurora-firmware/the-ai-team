"""`ai-team next` — pick the work item a loop takes next."""

from __future__ import annotations

import typer

from ai_team.commands._shared import artifact_object, project_root
from ai_team.core.models import parse_bug, parse_task
from ai_team.core.workitems import PRIORITY_ORDER, load_items, select_next
from ai_team.render import print_json

NAME = "next"
app = typer.Typer(help="Pick the next work item a loop works on.")


def _emit_next(kind: str, as_json: bool) -> None:
    root = project_root("tracker")
    folder, parser = (
        (root.tasks, parse_task) if kind == "task" else (root.bugs, parse_bug)
    )
    items, invalid = load_items(folder, parser)
    # A task can wait on a plan with an unresolved bug, so tasks need the bugs.
    bugs_found = load_items(root.bugs, parse_bug)[0] if kind == "task" else None
    selected, action, waiting = select_next(items, kind=kind, bugs=bugs_found)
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
def items(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Pick the next work item across tasks and bugs: an in-progress one to
    resume, else the one with the highest priority or severity, a bug before a
    task of the same rank, then the oldest."""
    root = project_root("tracker")
    tasks_found, invalid_tasks = load_items(root.tasks, parse_task)
    bugs_found, invalid_bugs = load_items(root.bugs, parse_bug)
    task_pick = select_next(tasks_found, kind="task", bugs=bugs_found)
    bug_pick = select_next(bugs_found, kind="bug")

    def rank(pick: tuple, kind: str) -> tuple:
        item, action, _ = pick
        if item is None:
            return (2,)
        model = item[1]
        level = model.severity if kind == "bug" else model.priority
        return (
            0 if action == "resume" else 1,
            PRIORITY_ORDER.get(str(level), len(PRIORITY_ORDER)),
            0 if kind == "bug" else 1,
            str(model.created or ""),
        )

    kind, (selected, action, _) = min(
        (("bug", bug_pick), ("task", task_pick)),
        key=lambda entry: rank(entry[1], entry[0]),
    )
    payload: dict[str, object] = {
        "action": action,
        "kind": None if selected is None else kind,
        "item": None if selected is None else artifact_object(selected[1], selected[0]),
        "waiting": task_pick[2],
        "blocked": [
            str(model.id)
            for _, model in [*tasks_found, *bugs_found]
            if model.status == "blocked"
        ],
        "invalid": [*invalid_tasks, *invalid_bugs],
    }
    if as_json:
        print_json(payload)
        return
    if selected is None:
        typer.echo("No work item can run.")
    else:
        typer.echo(f"{action} {selected[1].id} {selected[0].resolve()}")


@app.command()
def tasks(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Pick the next task: an in-progress one to resume, else the pending task
    with the highest priority, then the oldest, that waits for nothing: its
    depends-on tasks are completed, its plan has no blocked task, and no
    dependency is in another plan that is still open."""
    _emit_next("task", as_json)


@app.command()
def bugs(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Pick the next bug: an in-progress one to resume, else the open bug with
    the highest severity, then the oldest."""
    _emit_next("bug", as_json)
