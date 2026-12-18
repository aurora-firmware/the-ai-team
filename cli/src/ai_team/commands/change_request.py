"""`ai-team change-request` command group for change-request artifact operations.

Change-requests live in the local tracker; their state is the frontmatter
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
)
from ai_team.core.fs import ArtifactExists, read_artifact, update_status
from ai_team.core.ids import next_change_request_id
from ai_team.core.lock import LockTimeout, create_artifact_with_lock
from ai_team.core.models import Artifact, new_artifact
from ai_team.core.slug import slugify
from ai_team.core.templates import load_template
from ai_team.core.tracker import find_item
from ai_team.render import print_json


def new_change_request(args) -> int | None:
    """Create a new change-request in the tracker from the bundled template."""
    root = project_root("tracker")
    hint_missing_overview(root)

    def build(cr_id: str) -> tuple[Path, Artifact, str]:
        slug = slugify(args.title, "change-request")
        dest = root.change_requests / f"{cr_id}-{slug}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)

        body = template_body(load_template("change-request"), "Change-request")
        body = body.replace("# [Change Request Title]", f"# {args.title}", 1)
        model = new_artifact(
            "change-request",
            id=cr_id,
            title=args.title,
            status="pending",
            created=date.today().isoformat(),
        )
        return dest, model, body

    try:
        cr_id, dest = create_artifact_with_lock(
            root.tracker,
            allocate_id=lambda: next_change_request_id((root.change_requests,)),
            build=build,
        )
    except (ArtifactExists, LockTimeout) as exc:
        raise CliError(str(exc)) from exc

    absolute_path = str(dest.resolve())
    if args.as_json:
        print_json(artifact_object_from_file(dest, "change-request"))
        return

    print(absolute_path)


def set_change_request_status(args) -> int | None:
    """Set a change-request to pending, approved, or rejected."""
    root = project_root("tracker")
    path = find_item(root.change_requests, args.cr_id)
    if path is None:
        raise CliError(
            f"Change request '{args.cr_id}' not found in {root.change_requests}"
        )

    cr, _ = read_artifact(path, "change-request")
    if cr.status == args.status:
        print(f"Change request {args.cr_id} already {args.status}.")
        return
    update_status(path, args.status, kind="change-request")
    print(str(path.resolve()))
