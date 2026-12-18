"""`ai-team task` command group for task artifact operations.

Tasks live in the local tracker; their lifecycle state is the frontmatter
``status`` field (spec S-006).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import typer

from ai_team.commands._shared import (
    artifact_object_from_file,
    hint_missing_overview,
    project_root,
    template_body,
    transition,
)
from ai_team.core.fs import ArtifactExists
from ai_team.core.ids import next_task_id
from ai_team.core.lock import LockTimeout, create_artifact_with_lock
from ai_team.core.models import Artifact, new_artifact
from ai_team.core.slug import slugify
from ai_team.core.templates import load_template
from ai_team.core.tracker import TASK_STATUSES
from ai_team.render import print_json

NAME = "task"
app = typer.Typer(help="Create and manage task artifacts.")

Priority = Literal["critical", "high", "medium", "low"]
TaskStatus = Literal[
    "planned", "pending", "in-progress", "blocked", "completed", "cancelled"
]
NewTaskStatus = Literal["planned", "pending"]
Tier = Literal["cheap", "standard", "top"]


@app.command("new")
def new_task(
    title: str,
    priority: Priority = typer.Option("medium", "--priority"),
    assigned_role: str = typer.Option("unassigned", "--assigned-role"),
    spec: str | None = typer.Option(
        None, "--spec", help="Source spec or change-request ID."
    ),
    plan: str | None = typer.Option(
        None,
        "--plan",
        help="Spec or change-request ID of the plan that introduces the task.",
    ),
    status: NewTaskStatus = typer.Option(
        "pending",
        "--status",
        help="'planned' keeps the task out of /dev-loop until its plan passes Gate 2.",
    ),
    depends_on: list[str] | None = typer.Option(
        None,
        "--depends-on",
        help="ID of a task that must be completed first; repeat for several.",
    ),
    tier: Tier | None = typer.Option(
        None,
        "--tier",
        help="Model tier the Developer runs on. A task with none runs on 'standard'.",
    ),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Create a new task in the tracker from the bundled template."""
    root = project_root("tracker")
    hint_missing_overview(root)

    def build(task_id: str) -> tuple[Path, Artifact, str]:
        slug = slugify(title, "task")
        dest = root.tasks / f"{task_id}-{slug}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)

        body = template_body(load_template("task"), "Task")
        body = body.replace("# [Task Title]", f"# {title}", 1)
        model = new_artifact(
            "task",
            id=task_id,
            title=title,
            status=status,
            priority=priority,
            assigned_role=assigned_role,
            created=date.today().isoformat(),
            tier=tier,
            spec=spec,
            plan=plan,
            # Always written, also when empty: an absent field means the
            # dependencies were never recorded.
            depends_on=list(depends_on or []),
        )
        return dest, model, body

    try:
        task_id, dest = create_artifact_with_lock(
            root.tracker,
            allocate_id=lambda: next_task_id(root),
            build=build,
        )
    except (ArtifactExists, LockTimeout) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    absolute_path = str(dest.resolve())
    if as_json:
        print_json(artifact_object_from_file(dest, "task"))
        return

    typer.echo(absolute_path)


@app.command("start")
def start_task(task_id: str) -> None:
    """Claim a pending task: check out its branch and set it to in-progress.

    A task with a plan is claimed on its plan's branch, `feature/<plan>`, which
    is created from the integration branch when the plan has none. Any other
    task gets a branch of its own. The branch and its base commit are recorded.
    """
    transition(
        "task",
        task_id,
        command="start",
        allowed_from=("pending",),
        new_status="in-progress",
        branch=True,
    )


@app.command("complete")
def complete_task(task_id: str) -> None:
    """Set an in-progress task to completed."""
    transition(
        "task",
        task_id,
        command="complete",
        allowed_from=("in-progress",),
        new_status="completed",
    )


@app.command("unblock")
def unblock_task(task_id: str) -> None:
    """Set a blocked task back to the status it had before it was blocked."""
    transition("task", task_id, command="unblock", allowed_from=None, new_status=None)


@app.command("block")
def block_task(
    task_id: str,
    reason: str = typer.Option(..., "--reason"),
) -> None:
    """Set a task to blocked and record the blocking reason in its Work Log."""
    transition(
        "task",
        task_id,
        command="block",
        allowed_from=None,
        new_status="blocked",
        work_log_text=f"Blocked: {reason}",
    )


@app.command("set-status")
def set_task_status(
    task_id: str,
    status: TaskStatus = typer.Argument(
        ..., help="One of: " + ", ".join(TASK_STATUSES)
    ),
    reason: str | None = typer.Option(
        None, "--reason", help="Recorded as a Work Log entry."
    ),
) -> None:
    """Set a task to any allowed status."""
    transition(
        "task",
        task_id,
        command="set-status",
        allowed_from=None,
        new_status=status,
        work_log_text=None if reason is None else f"Status set to {status}: {reason}",
    )
