"""`ai-team plan` — operations on the task plan of a spec or change-request."""

from __future__ import annotations

import sys

from ai_team.cli import CliError
from ai_team.commands._shared import project_root
from ai_team.core.fs import update_status
from ai_team.core.validate import spec_reference_aliases
from ai_team.core.workitems import load_items


def activate(args) -> int | None:
    """Set every planned task of a plan to pending, and print their IDs."""
    root = project_root("tracker")
    aliases = spec_reference_aliases(root, args.plan_id)
    items, invalid = load_items(root.tasks, "task")
    for entry in invalid:
        print(f"Skipped {entry['path']}: {entry['reason']}", file=sys.stderr)
    activated = 0
    named = 0
    for path, task in items:
        named += task.plan in aliases
        if task.status == "planned" and task.plan in aliases:
            update_status(path, "pending", kind="task")
            print(str(task.id))
            activated += 1
    if named == 0:
        raise CliError(f"No task names the plan '{args.plan_id}'.")
    if activated == 0:
        print(f"The plan '{args.plan_id}' has no planned task left.", file=sys.stderr)
