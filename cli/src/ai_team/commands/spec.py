"""`ai-team spec` command group for specification artifact operations."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from ai_team.cli import CliError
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

DEFAULT_OVERVIEW_TITLE = "System Overview"


BOOTSTRAP_TITLE = "Project bootstrap"


def new_spec(args) -> int | None:
    """Create a new specification artifact from the bundled template."""
    if args.overview and args.bootstrap:
        raise CliError("Use either --overview or --bootstrap, not both.", code=2)
    spec_title = args.title
    if spec_title is None:
        if not (args.overview or args.bootstrap):
            raise CliError("Missing argument 'TITLE'.", code=2)
        spec_title = DEFAULT_OVERVIEW_TITLE if args.overview else BOOTSTRAP_TITLE
    root = project_root("project_dir")
    if not args.overview:
        hint_missing_overview(root)

    def allocate_id() -> str:
        if not args.overview:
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
            "system-overview"
            if args.overview
            else "bootstrap"
            if args.bootstrap
            else "spec"
        )
        # The template's frontmatter lines are kept; only the values change.
        for key, value in (
            ("id", spec_id),
            ("title", spec_title),
            ("version", "0.1"),
            ("status", args.status),
            ("created", date.today().isoformat()),
            ("author", args.author),
        ):
            text = frontmatter.set_field(text, key, value)
        model = artifact_from_text(text, "spec", "the spec template")
        body = model.body

        body = body.replace("# [Specification Title]", f"# {spec_title}", 1)
        if args.bootstrap:
            body = body.replace(f"# {BOOTSTRAP_TITLE}", f"# {spec_title}", 1)
        return dest, model, body

    try:
        spec_id, dest = create_artifact_with_lock(
            root.project_dir,
            allocate_id=allocate_id,
            build=build,
        )
    except (ArtifactExists, LockTimeout) as exc:
        raise CliError(str(exc)) from exc

    absolute_path = str(dest.resolve())
    if args.as_json:
        print_json(artifact_object_from_file(dest, "spec"))
        return

    print(absolute_path)
