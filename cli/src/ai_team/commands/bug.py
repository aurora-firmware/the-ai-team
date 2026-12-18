"""`ai-team bug` command group for bug artifact operations.

Bugs live in the local tracker; their lifecycle state is the frontmatter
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
from ai_team.core.ids import next_bug_id
from ai_team.core.lock import LockTimeout, create_artifact_with_lock
from ai_team.core.models import Artifact, new_artifact
from ai_team.core.slug import slugify
from ai_team.core.templates import load_template
from ai_team.render import print_json

NAME = "bug"
app = typer.Typer(help="Create and manage bug artifacts.")

Severity = Literal["critical", "high", "medium", "low"]


@app.command("new")
def new_bug(
    title: str,
    severity: Severity = typer.Option("medium", "--severity"),
    task: str | None = typer.Option(None, "--task"),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Create a new open bug in the tracker from the bundled template."""
    root = project_root("tracker")
    hint_missing_overview(root)

    def build(bug_id: str) -> tuple[Path, Artifact, str]:
        slug = slugify(title, "bug")
        dest = root.bugs / f"{bug_id}-{slug}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)

        body = template_body(load_template("bug"), "Bug")
        body = body.replace("# [Bug Title]", f"# {title}", 1)
        model = new_artifact(
            "bug",
            id=bug_id,
            title=title,
            severity=severity,
            status="open",
            created=date.today().isoformat(),
            task=task,
        )
        return dest, model, body

    try:
        bug_id, dest = create_artifact_with_lock(
            root.tracker,
            allocate_id=lambda: next_bug_id(root),
            build=build,
        )
    except (ArtifactExists, LockTimeout) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    absolute_path = str(dest.resolve())
    if as_json:
        print_json(artifact_object_from_file(dest, "bug"))
        return

    typer.echo(absolute_path)


@app.command("start")
def start_bug(bug_id: str) -> None:
    """Claim an open bug: check out its branch and set it to in-progress.

    A bug whose task is on a plan branch that still exists is claimed on that
    branch. Any other bug gets a branch of its own from the integration branch.
    The branch and its base commit are recorded.
    """
    transition(
        "bug",
        bug_id,
        command="start",
        allowed_from=("open",),
        new_status="in-progress",
        branch=True,
    )


@app.command("resolve")
def resolve_bug(bug_id: str) -> None:
    """Set an in-progress bug to resolved."""
    transition(
        "bug",
        bug_id,
        command="resolve",
        allowed_from=("in-progress",),
        new_status="resolved",
    )


@app.command("unblock")
def unblock_bug(bug_id: str) -> None:
    """Set a blocked bug back to the status it had before it was blocked."""
    transition("bug", bug_id, command="unblock", allowed_from=None, new_status=None)


@app.command("block")
def block_bug(
    bug_id: str,
    reason: str = typer.Option(..., "--reason"),
) -> None:
    """Set a bug to blocked and record the blocking reason in its Work Log."""
    transition(
        "bug",
        bug_id,
        command="block",
        allowed_from=None,
        new_status="blocked",
        work_log_text=f"Blocked: {reason}",
    )
