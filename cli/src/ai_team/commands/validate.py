"""`ai-team validate` command."""

from __future__ import annotations

from ai_team.commands._shared import hint_missing_overview, project_root
from ai_team.core.plan_checks import validate_plan
from ai_team.core.validate import validate_project
from ai_team.render import print_json, print_table


def _render_findings_table(findings: list[dict[str, str]]) -> None:
    columns = ["Path", "Level", "Code", "Message"]
    print_table(
        columns, [[finding[name.lower()] for name in columns] for finding in findings]
    )


def _report(payload: list[dict[str, str]], as_json: bool) -> int:
    """Print the findings; return 1 when one of them is an error, else 0."""
    if as_json:
        print_json(payload)
    else:
        _render_findings_table(payload)
        print(f"{len(payload)} findings")
    if any(finding["level"] == "error" for finding in payload):
        return 1
    return 0


def default(args) -> int | None:
    root = project_root("project_dir", "tracker")
    hint_missing_overview(root)
    if args.plan is not None:
        findings = validate_plan(root, args.plan)
        return _report([finding.as_dict() for finding in findings], args.as_json)
    # --specs checks the specs only; with no flag every kind is checked.
    others = not args.specs
    findings = validate_project(
        root,
        tasks=others,
        bugs=others,
        specs=True,
        adrs=others,
        change_requests=others,
    )
    return _report([finding.as_dict() for finding in findings], args.as_json)
