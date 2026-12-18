"""`ai-team review-package` — write the diff a Reviewer reads."""

from __future__ import annotations

from ai_team.cli import CliError
from ai_team.commands._shared import find_work_item, project_root
from ai_team.core.config import integration_branch
from ai_team.core.fs import read_artifact, set_fields
from ai_team.core.git import git
from ai_team.core.workitems import field


def default(args) -> int | None:
    """Write the review package for the checked-out work item branch and print its path.

    The package holds the commits, the changed files and the diff of the item's
    own change, plus the diff since the previous package when there was one. On a
    plan branch the change starts at the item's base commit, so the earlier tasks
    of the plan are left out; on a branch of its own it is the diff against the
    integration branch. It lives in the tracker and is never committed.
    """
    root = project_root("tracker", "integration_branch")
    kind, path = find_work_item(root, args.item_id)
    model, _ = read_artifact(path, kind)
    base = integration_branch(root.repo)

    code, head = git(root.repo, "rev-parse", "HEAD")
    if code != 0:
        raise CliError(f"Cannot read HEAD: {head.strip()}")
    head = head.strip()
    _, current = git(root.repo, "rev-parse", "--abbrev-ref", "HEAD")
    recorded = field(model, "branch")
    if recorded and current.strip() != str(recorded):
        raise CliError(
            f"{args.item_id} is on branch '{recorded}', but '{current.strip()}' is checked out."
        )

    # A base commit that is not behind the merge base with the integration
    # branch is a claim on a plan branch that already held earlier tasks.
    started = field(model, "base-commit")
    code, merge_base = git(root.repo, "merge-base", base, "HEAD")
    on_plan_branch = bool(started) and (
        code != 0
        or git(
            root.repo, "merge-base", "--is-ancestor", str(started), merge_base.strip()
        )[0]
        != 0
    )
    changes = f"{started}..HEAD" if on_plan_branch else f"{base}...HEAD"
    commits = f"{started}..HEAD" if on_plan_branch else f"{base}..HEAD"
    commands = [
        ("log", "--oneline", commits),
        ("diff", "--stat", changes),
        ("diff", "-U10", changes),
    ]
    last = field(model, "reviewed-through")
    if last and str(last) != head:
        if git(root.repo, "merge-base", "--is-ancestor", str(last), "HEAD")[0] == 0:
            # Limited to the files this item changes: after the integration branch
            # is merged in, the plain range would show other items' work too.
            _, names = git(root.repo, "diff", "--name-only", changes)
            changed = [name for name in names.splitlines() if name]
            if changed:
                commands.append(("diff", "-U10", f"{last}..HEAD", "--", *changed))

    sections = [f"# Review package — {model.id}", "", f"Reviewed through: {head}", ""]
    for call in commands:
        code, out = git(root.repo, *call)
        if code != 0:
            raise CliError(f"git {' '.join(call)} failed: {out.strip()}")
        sections += [f"## git {' '.join(call)}", "", "```", out.rstrip("\n"), "```", ""]

    package = root.tracker / "review-packages" / f"{model.id}.md"
    package.parent.mkdir(parents=True, exist_ok=True)
    package.write_text("\n".join(sections), encoding="utf-8")
    set_fields(path, {"reviewed-through": head})
    print(str(package.resolve()))
