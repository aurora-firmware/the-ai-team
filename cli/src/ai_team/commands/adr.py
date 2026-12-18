"""`ai-team adr` command group for ADR artifact operations."""

from __future__ import annotations

from datetime import date

from ai_team.cli import CliError
from ai_team.commands._shared import (
    artifact_object_from_file,
    hint_missing_overview,
    project_root,
    template_body,
)
from ai_team.core.fs import ArtifactExists, write_artifact
from ai_team.core.ids import next_adr_id
from ai_team.core.models import new_artifact
from ai_team.core.slug import slugify
from ai_team.core.templates import load_template
from ai_team.render import print_json


def new_adr(args) -> int | None:
    """Create a new ADR artifact from the bundled template."""
    root = project_root("project_dir")
    hint_missing_overview(root)
    adr_id = next_adr_id(root)
    slug = slugify(args.title, "adr")
    dest = root.decisions / f"{adr_id}-{slug}.md"

    template = load_template("adr")
    body = template_body(template, "ADR")
    body = body.replace("# ADR-000: [Decision Title]", f"# {adr_id}: {args.title}", 1)
    model = new_artifact(
        "adr",
        id=adr_id,
        title=args.title,
        status=args.status,
        created=date.today().isoformat(),
        supersedes=args.supersedes,
    )

    try:
        write_artifact(dest, model, body, overwrite=False)
    except ArtifactExists as exc:
        raise CliError(str(exc)) from exc

    absolute_path = str(dest.resolve())
    if args.as_json:
        print_json(artifact_object_from_file(dest, "adr"))
        return

    print(absolute_path)
