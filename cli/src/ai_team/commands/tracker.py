"""`ai-team tracker` command group for the local work-item tracker."""

from __future__ import annotations

from ai_team.commands._shared import project_root
from ai_team.render import print_json


def tracker_path(args) -> int | None:
    """Print the absolute tracker folder shared by every worktree of this repository."""
    root = project_root("tracker")
    if args.as_json:
        print_json(
            {
                "tracker": str(root.tracker),
                "tasks": str(root.tasks),
                "bugs": str(root.bugs),
                "change_requests": str(root.change_requests),
            }
        )
        return
    print(str(root.tracker))
