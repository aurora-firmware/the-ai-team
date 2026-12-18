"""`ai-team stage` — read or record where a work item is in its review cycle."""

from __future__ import annotations

from ai_team.cli import CliError
from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.fs import read_artifact, set_fields
from ai_team.core.workitems import STAGES, field


def default(args) -> int | None:
    """Print the stage of a work item, or record a new one.

    The stage is where a loop re-enters the cycle when it resumes the item.
    """
    kind, path = find_work_item(project_root("tracker"), args.item_id)
    if args.stage is None:
        model, _ = read_artifact(path, kind)
        print(str(field(model, "stage") or ""))
        return
    if args.stage not in STAGES:
        raise CliError(
            f"Unknown stage '{args.stage}'; use one of: " + ", ".join(STAGES)
        )
    set_fields(path, {"stage": args.stage})
    print(args.stage)
