"""`ai-team log` — append a dated entry to a task or bug file."""

from __future__ import annotations

import sys
from pathlib import Path

from ai_team.cli import CliError
from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.fs import set_fields
from ai_team.core.workitems import ENTRY_KINDS, append_entry


def default(args) -> int | None:
    """Append the text under the entry's heading and record the stage it leads to.

    A missing section is created. Headings inside the text are pushed below the
    entry's own, so the text cannot end the section it is appended to.
    """
    if args.entry not in ENTRY_KINDS:
        raise CliError(
            f"Unknown entry '{args.entry}'; use one of: " + ", ".join(ENTRY_KINDS)
        )
    try:
        text = (
            Path(args.file).read_text(encoding="utf-8")
            if args.file
            else sys.stdin.read()
        )
    except (OSError, ValueError) as exc:
        raise CliError(f"Cannot read the entry text: {exc}") from exc
    if not text.strip():
        raise CliError("The entry text is empty.")

    kind, path = find_work_item(project_root("tracker"), args.item_id)
    heading = append_entry(
        path, kind, args.entry, text, suffix=" (re-review)" if args.re_review else ""
    )
    new_stage = "review" if args.re_review else ENTRY_KINDS[args.entry][2]
    if new_stage is not None:
        set_fields(path, {"stage": new_stage})
    print(heading)
