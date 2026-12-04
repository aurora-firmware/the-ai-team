"""`ai-team review-package` — write the diff a Reviewer reads."""

from __future__ import annotations

import typer
from typer.core import TyperGroup

from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.config import integration_branch
from ai_team.core.fs import read_artifact
from ai_team.core.workitems import field, git, set_fields

NAME = "review-package"


class _Group(TyperGroup):
    allow_interspersed_args = True


app = typer.Typer(
    help="Write the review package of a task or bug branch.",
    invoke_without_command=True,
    cls=_Group,
)


@app.callback()
def default(
    item_id: str = typer.Argument(..., help="Task or bug ID."),
) -> None:
    """Write the review package for the checked-out work item branch and print its path.

    The package holds the commits, the changed files and the diff against the
    integration branch, plus the diff since the previous package when there was
    one. It lives in the tracker and is never committed.
    """
    root = project_root("tracker", "integration_branch")
    kind, path = find_work_item(root, item_id)
    model, _ = read_artifact(path, kind)
    base = integration_branch(root.repo)

    code, head = git(root.repo, "rev-parse", "HEAD")
    if code != 0:
        typer.echo(f"Cannot read HEAD: {head.strip()}", err=True)
        raise typer.Exit(code=1)
    head = head.strip()
    _, current = git(root.repo, "rev-parse", "--abbrev-ref", "HEAD")
    recorded = field(model, "branch")
    if recorded and current.strip() != str(recorded):
        typer.echo(
            f"{item_id} is on branch '{recorded}', but '{current.strip()}' is checked out.",
            err=True,
        )
        raise typer.Exit(code=1)

    commands = [
        ("log", "--oneline", f"{base}..HEAD"),
        ("diff", "--stat", f"{base}...HEAD"),
        ("diff", "-U10", f"{base}...HEAD"),
    ]
    last = field(model, "reviewed-through")
    if last and str(last) != head:
        if git(root.repo, "merge-base", "--is-ancestor", str(last), "HEAD")[0] == 0:
            # Limited to the files this item changes: after the integration branch
            # is merged in, the plain range would show other items' work too.
            _, names = git(root.repo, "diff", "--name-only", f"{base}...HEAD")
            changed = [name for name in names.splitlines() if name]
            if changed:
                commands.append(("diff", "-U10", f"{last}..HEAD", "--", *changed))

    sections = [f"# Review package — {model.id}", "", f"Reviewed through: {head}", ""]
    for args in commands:
        code, out = git(root.repo, *args)
        if code != 0:
            typer.echo(f"git {' '.join(args)} failed: {out.strip()}", err=True)
            raise typer.Exit(code=1)
        sections += [f"## git {' '.join(args)}", "", "```", out.rstrip("\n"), "```", ""]

    package = root.tracker / "review-packages" / f"{model.id}.md"
    package.parent.mkdir(parents=True, exist_ok=True)
    package.write_text("\n".join(sections), encoding="utf-8")
    set_fields(path, kind, {"reviewed-through": head})
    typer.echo(str(package.resolve()))
