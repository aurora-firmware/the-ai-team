"""
ai_team.core.plan_checks — the mechanical checks on a task plan (Gate 2).

These checks read task bodies, which agents write freely. What a check cannot
parse becomes a finding on that task; it never raises and never hides the
findings of the other tasks.

This module has no Typer dependency.
"""

from __future__ import annotations

import re
from pathlib import Path

from ai_team.core import frontmatter
from ai_team.core.frontmatter import FrontmatterError
from ai_team.core.locator import ProjectRoot
from ai_team.core.validate import (
    Finding,
    spec_reference_aliases,
    tier_finding,
    to_relative_path,
)
from ai_team.core.workitems import load_items

_PLACEHOLDER_WORDS = re.compile(r"\b(TBD|TODO)\b")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_PLACEHOLDERS = (
    "implement later",
    "add appropriate error handling",
    "[Task Title]",
    "path/to/file-a.ext",
    "T-XXX",
    "AC-1: ...",
    "# Command(s) to verify the task is complete",
)
_SIMILAR_TO = re.compile(r"similar to task \S+", re.IGNORECASE)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_LISTED_PATH = re.compile(r"^\s*[-*]\s+`([^`]+)`")


def _section(body: str, heading: str) -> str | None:
    """Return the text of the ``## heading`` section of *body*, or None."""
    lines = body.splitlines()
    try:
        start = lines.index(f"## {heading}")
    except ValueError:
        return None
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start + 1 : end])


def _prose(text: str) -> str:
    """Return *text* without its frontmatter, title, and inline code.

    A task may be about a marker ("Remove the TODO comments", `docs/TODO.md`);
    only a marker left in the task's own prose is a placeholder.
    """
    try:
        text = frontmatter.split(text)[1]
    except FrontmatterError:
        pass
    lines = [line for line in text.splitlines() if not line.startswith("# ")]
    return _INLINE_CODE.sub("", "\n".join(lines))


def _verification_methods(section: str) -> int:
    """Count the verification methods a ``## Verification`` section states."""
    command = any(
        line.strip() and not line.strip().startswith("#")
        for block in re.findall(r"```[^\n]*\n(.*?)```", section, re.DOTALL)
        for line in block.splitlines()
    )
    return (
        int(command)
        + int(bool(re.search(r"^\s*Inspection:", section, re.MULTILINE)))
        + int(bool(re.search(r"^\s*Demonstration:", section, re.MULTILINE)))
    )


def _reaches(graph: dict[str, list[str]], start: str, goal: str) -> bool:
    seen: set[str] = set()
    stack = [start]
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph.get(node, []))
    return False


def validate_plan(root: ProjectRoot, plan_id: str) -> list[Finding]:
    """Return the findings on the tasks whose ``plan`` is *plan_id*."""
    findings: list[Finding] = []

    def add(path: Path | str, code: str, message: str, level: str = "error") -> None:
        shown = path if isinstance(path, str) else to_relative_path(path, root.repo)
        findings.append(Finding(path=shown, level=level, code=code, message=message))

    aliases = spec_reference_aliases(root, plan_id)
    items, invalid = load_items(root.tasks, "task")
    for entry in invalid:
        add(entry["path"], "frontmatter-invalid", entry["reason"])
    all_ids = {str(task.id) for _, task in items}
    plan = [
        (path, task)
        for path, task in items
        if task.plan in aliases and task.status != "cancelled"
    ]
    if not plan:
        add(str(root.tasks), "plan-empty", f"No task names the plan '{plan_id}'.")
        return findings

    graph = {str(task.id): list(task.depends_on or []) for _, task in items}
    files: dict[str, list[tuple[Path, str]]] = {}

    for path, task in plan:
        task_id = str(task.id)
        if task.depends_on is None:
            add(
                path,
                "plan-dependencies-unrecorded",
                f"{task_id} has no 'depends-on' field; create plan tasks with "
                "`ai-team task new --depends-on`, or add 'depends-on: []'.",
            )
        if (finding := tier_finding(path, root, task)) is not None:
            findings.append(finding)
        for dependency in task.depends_on or []:
            if dependency not in all_ids:
                add(
                    path,
                    "plan-dependency-missing",
                    f"{task_id} depends on {dependency}, which does not exist.",
                )
            elif _reaches(graph, dependency, task_id):
                add(
                    path,
                    "plan-dependency-cycle",
                    f"{task_id} and {dependency} depend on each other.",
                )

        try:
            body = _COMMENT.sub("", path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            add(path, "plan-body-unreadable", str(exc))
            continue

        found = [text for text in _PLACEHOLDERS if text in body]
        found += sorted(set(_PLACEHOLDER_WORDS.findall(_prose(body))))
        found += _SIMILAR_TO.findall(body)
        if found:
            add(
                path,
                "plan-placeholder",
                f"{task_id} still holds placeholder text: " + "; ".join(found),
            )

        verification = _section(body, "Verification")
        methods = 0 if verification is None else _verification_methods(verification)
        if methods == 0:
            add(
                path,
                "plan-verification",
                f"{task_id} states no verification: it needs a command block, an "
                "'Inspection:' list or a 'Demonstration:'.",
            )

        touched = _section(body, "Files to Touch")
        listed = [
            match.group(1)
            for line in (touched or "").splitlines()
            if (match := _LISTED_PATH.match(line))
        ]
        if not listed:
            add(
                path,
                "plan-files-unreadable",
                f"{task_id} lists no file as '- `path`' under '## Files to Touch'; "
                "shared files could not be checked for it.",
                level="warning",
            )
        for name in listed:
            files.setdefault(name, []).append((path, task_id))

    for name, owners in sorted(files.items()):
        for index, (path, first) in enumerate(owners):
            for _, second in owners[index + 1 :]:
                if not (
                    _reaches(graph, first, second) or _reaches(graph, second, first)
                ):
                    add(
                        path,
                        "plan-shared-file",
                        f"{first} and {second} both touch `{name}` and neither "
                        "depends on the other.",
                    )
    return findings
