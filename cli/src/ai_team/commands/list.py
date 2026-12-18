"""`ai-team list` command group for listing project artifacts."""

from __future__ import annotations

import sys
from pathlib import Path

from ai_team.commands._shared import artifact_object, project_root
from ai_team.core.models import parse_artifact
from ai_team.core.tracker import iter_items
from ai_team.core.validate import spec_reference_aliases
from ai_team.core.workitems import load_items
from ai_team.render import print_json, print_table


def _collect_markdown_files(
    folder: Path,
    state: str | None,
    kind: str,
) -> list[dict[str, object]]:
    """Return the JSON object of every spec in *folder* whose status is *state*."""
    objects: list[dict[str, object]] = []
    for path in iter_items(folder):
        model = parse_artifact(path, kind)
        if state is not None and model.status != state:
            continue
        objects.append(artifact_object(model, path))
    return objects


def _collect_by_status(
    folder: Path,
    state: str | None,
    kind: str,
) -> list[dict[str, object]]:
    """Return the JSON object of every work item in *folder* whose status is *state*."""
    objects: list[dict[str, object]] = []
    items, invalid = load_items(folder, kind)
    for entry in invalid:
        # One unreadable file costs one item, never the listing.
        print(f"Skipped {entry['path']}: {entry['reason']}", file=sys.stderr)
    for path, model in items:
        if state is not None and model.status != state:
            continue
        objects.append(artifact_object(model, path))
    return objects


def _emit(
    columns: list[str],
    objects: list[dict[str, object]],
    as_json: bool,
) -> None:
    """Print *objects* as JSON, or as a table of the named *columns*."""
    if as_json:
        print_json(objects)
        return
    print_table(
        columns,
        [[str(obj.get(column.lower(), "")) for column in columns] for obj in objects],
    )


def tasks(args) -> int | None:
    """List tasks from the tracker."""
    root = project_root("tracker")
    plan_aliases = (
        None if args.plan is None else spec_reference_aliases(root, args.plan)
    )
    objects = [
        obj
        for obj in _collect_by_status(root.tasks, args.state, "task")
        if plan_aliases is None or obj.get("plan") in plan_aliases
    ]
    _emit(
        ["ID", "Title", "Status", "Priority", "Assigned-Role"],
        objects,
        args.as_json,
    )


def bugs(args) -> int | None:
    """List bugs from the tracker."""
    objects = _collect_by_status(project_root("tracker").bugs, args.state, "bug")
    _emit(["ID", "Title", "Status", "Severity"], objects, args.as_json)


def specs(args) -> int | None:
    """List specs from the project specs folder."""
    objects = _collect_markdown_files(
        project_root("project_dir").specs, args.state, "spec"
    )
    _emit(["ID", "Title", "Status", "Version"], objects, args.as_json)


def change_requests(args) -> int | None:
    """List change requests from the tracker."""
    objects = _collect_by_status(
        project_root("tracker").change_requests, args.state, "change-request"
    )
    _emit(["ID", "Title", "Status"], objects, args.as_json)
