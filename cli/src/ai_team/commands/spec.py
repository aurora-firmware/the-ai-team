"""`ai-team spec` command group for specification artifact operations."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import typer

from ai_team.commands._shared import (
    artifact_object_from_file,
    hint_missing_overview,
    project_root,
)
from ai_team.core import frontmatter
from ai_team.core.fs import ArtifactExists
from ai_team.core.ids import OVERVIEW_ID, next_spec_id, overview_exists
from ai_team.core.lock import LockTimeout, create_artifact_with_lock
from ai_team.core.models import Artifact, artifact_from_text
from ai_team.core.slug import slugify
from ai_team.core.templates import load_template
from ai_team.render import print_json

NAME = "spec"
app = typer.Typer(help="Create and manage specification artifacts.")

SpecStatus = Literal["draft", "review", "approved", "superseded", "withdrawn"]
DEFAULT_OVERVIEW_TITLE = "System Overview"


BOOTSTRAP_TITLE = "Project bootstrap"


@app.command("new")
def new_spec(
    title: str | None = typer.Argument(
        None, help="Spec title. Optional with --overview or --bootstrap."
    ),
    author: str = typer.Option("planner", "--author"),
    status: SpecStatus = typer.Option("draft", "--status"),
    overview: bool = typer.Option(
        False,
        "--overview",
        help="Create the S-000 system overview from the system-overview template.",
    ),
    bootstrap: bool = typer.Option(
        False,
        "--bootstrap",
        help="Create the project bootstrap spec from the bootstrap template.",
    ),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    """Create a new specification artifact from the bundled template."""
    if overview and bootstrap:
        typer.echo("Use either --overview or --bootstrap, not both.", err=True)
        raise typer.Exit(code=2)
    if title is None:
        if not (overview or bootstrap):
            typer.echo("Missing argument 'TITLE'.", err=True)
            raise typer.Exit(code=2)
        title = DEFAULT_OVERVIEW_TITLE if overview else BOOTSTRAP_TITLE
    spec_title = title
    root = project_root("project_dir")
    if not overview:
        hint_missing_overview(root)

    def allocate_id() -> str:
        if not overview:
            return next_spec_id(root)
        if overview_exists(root):
            raise ArtifactExists(
                f"{OVERVIEW_ID} already exists in specs/ or specs/archive/; "
                "refusing to create a second system overview."
            )
        return OVERVIEW_ID

    def build(spec_id: str) -> tuple[Path, Artifact, str]:
        slug = slugify(spec_title, "spec")
        dest = root.specs / f"{spec_id}-{slug}.md"

        text = load_template(
            "system-overview" if overview else "bootstrap" if bootstrap else "spec"
        )
        # The template's frontmatter lines are kept; only the values change.
        for key, value in (
            ("id", spec_id),
            ("title", spec_title),
            ("version", "0.1"),
            ("status", status),
            ("created", date.today().isoformat()),
            ("author", author),
        ):
            text = frontmatter.set_field(text, key, value)
        model = artifact_from_text(text, "spec", "the spec template")
        body = model.body

        body = body.replace("# [Specification Title]", f"# {spec_title}", 1)
        if bootstrap:
            body = body.replace(f"# {BOOTSTRAP_TITLE}", f"# {spec_title}", 1)
        return dest, model, body

    try:
        spec_id, dest = create_artifact_with_lock(
            root.project_dir,
            allocate_id=allocate_id,
            build=build,
        )
    except ArtifactExists as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    except LockTimeout as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    absolute_path = str(dest.resolve())
    if as_json:
        print_json(artifact_object_from_file(dest, "spec"))
        return

    typer.echo(absolute_path)
