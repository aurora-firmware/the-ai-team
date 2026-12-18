"""`ai-team task` command group for task artifact operations.

Tasks live in the local tracker; their lifecycle state is the frontmatter
``status`` field (spec S-006).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from ai_team.cli import CliError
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
from ai_team.render import print_json


def new_task(args) -> int | None:
    """Create a new task in the tracker from the bundled template."""
    root = project_root("tracker")
    hint_missing_overview(root)

    def build(task_id: str) -> tuple[Path, Artifact, str]:
        slug = slugify(args.title, "task")
        dest = root.tasks / f"{task_id}-{slug}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)

        body = template_body(load_template("task"), "Task")
        body = body.replace("# [Task Title]", f"# {args.title}", 1)
        model = new_artifact(
            "task",
            id=task_id,
            title=args.title,
            status=args.status,
            priority=args.priority,
            assigned_role=args.assigned_role,
            created=date.today().isoformat(),
            tier=args.tier,
            spec=args.spec,
            plan=args.plan,
            # Always written, also when empty: an absent field means the
            # dependencies were never recorded.
            depends_on=list(args.depends_on or []),
        )
        return dest, model, body

    try:
        task_id, dest = create_artifact_with_lock(
            root.tracker,
            allocate_id=lambda: next_task_id(root),
            build=build,
        )
    except (ArtifactExists, LockTimeout) as exc:
        raise CliError(str(exc)) from exc

    absolute_path = str(dest.resolve())
    if args.as_json:
        print_json(artifact_object_from_file(dest, "task"))
        return

    print(absolute_path)


def start_task(args) -> int | None:
    """Claim a pending task: check out its branch and set it to in-progress.

    A task with a plan is claimed on its plan's branch, `feature/<plan>`, which
    is created from the integration branch when the plan has none. Any other
    task gets a branch of its own. The branch and its base commit are recorded.
    """
    transition(
        "task",
        args.task_id,
        command="start",
        allowed_from=("pending",),
        new_status="in-progress",
        branch=True,
    )


def complete_task(args) -> int | None:
    """Set an in-progress task to completed."""
    transition(
        "task",
        args.task_id,
        command="complete",
        allowed_from=("in-progress",),
        new_status="completed",
    )


def unblock_task(args) -> int | None:
    """Set a blocked task back to the status it had before it was blocked."""
    transition(
        "task", args.task_id, command="unblock", allowed_from=None, new_status=None
    )


def block_task(args) -> int | None:
    """Set a task to blocked and record the blocking reason in its Work Log."""
    transition(
        "task",
        args.task_id,
        command="block",
        allowed_from=None,
        new_status="blocked",
        work_log_text=f"Blocked: {args.reason}",
    )


def set_task_status(args) -> int | None:
    """Set a task to any allowed status."""
    transition(
        "task",
        args.task_id,
        command="set-status",
        allowed_from=None,
        new_status=args.status,
        work_log_text=None
        if args.reason is None
        else f"Status set to {args.status}: {args.reason}",
    )
