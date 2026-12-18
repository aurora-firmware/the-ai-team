"""`ai-team validate` command."""

from __future__ import annotations

import typer
from rich.table import Table

from ai_team.commands._shared import hint_missing_overview, project_root
from ai_team.core.plan_checks import validate_plan
from ai_team.core.validate import validate_project
from ai_team.render import print_json, print_table

NAME = "validate"
app = typer.Typer(
    help="Validate artifact metadata, cross-references, and feature-spec structure.",
    invoke_without_command=True,
)


def _render_findings_table(findings: list[dict[str, str]]) -> None:
    table = Table(title="Validation Findings")
    table.add_column("Path")
    table.add_column("Level")
    table.add_column("Code")
    table.add_column("Message")
    for finding in findings:
        table.add_row(
            finding["path"],
            finding["level"],
            finding["code"],
            finding["message"],
        )
    print_table(table)


def _report(payload: list[dict[str, str]], as_json: bool) -> None:
    """Print the findings and exit 1 when one of them is an error."""
    if as_json:
        print_json(payload)
    else:
        _render_findings_table(payload)
        typer.echo(f"{len(payload)} findings")
    if any(finding["level"] == "error" for finding in payload):
        raise typer.Exit(code=1)


@app.callback()
def default(
    specs: bool = typer.Option(False, "--specs", help="Validate specs only."),
    plan: str | None = typer.Option(
        None,
        "--plan",
        help="Check the task plan of this spec or change-request instead: "
        "dependencies, shared files, placeholder text and verification methods.",
    ),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON output."),
) -> None:
    root = project_root("project_dir", "tracker")
    hint_missing_overview(root)
    if plan is not None:
        _report([finding.as_dict() for finding in validate_plan(root, plan)], as_json)
        return
    # --specs checks the specs only; with no flag every kind is checked.
    others = not specs
    findings = validate_project(
        root,
        tasks=others,
        bugs=others,
        specs=True,
        adrs=others,
        change_requests=others,
    )
    _report([finding.as_dict() for finding in findings], as_json)
