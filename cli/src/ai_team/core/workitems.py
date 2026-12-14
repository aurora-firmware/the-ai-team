"""
ai_team.core.workitems — bookkeeping on task and bug files for the loops.

Every decision made here reads frontmatter only. The body of a work item is
prose that agents write freely: this module appends to it and never reads a
decision from it. A file that cannot be read costs one item, never the run:
``load_items`` returns it in an ``invalid`` list instead of raising.

This module has no Typer dependency.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from datetime import date
from pathlib import Path

from ai_team.core.fs import ArtifactKind, read_artifact, write_artifact
from ai_team.core.locator import ProjectRoot
from ai_team.core.tracker import find_item, iter_items

STAGES = ("diagnose", "implement", "review", "verdict", "integrate")

PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

# Entry kind -> (section heading, entry heading, stage the entry moves the item to).
# A None entry heading numbers the entry as the next ``### Session N``.
ENTRY_KINDS: dict[str, tuple[str, str | None, str | None]] = {
    "session": ("## Work Log", None, "review"),
    "diagnosis": ("## Diagnosis Log", "Diagnosis", "implement"),
    "guidance": ("## Work Log", "Architect guidance", None),
    "amendment": ("## Work Log", "Task amendment", None),
    "spec-amendment": ("## Work Log", "Spec amendment", "implement"),
    "deviation": ("## Work Log", "Recorded deviation", None),
    "escalation": ("## Work Log", "Product owner escalation", None),
    "note": ("## Work Log", "Note", None),
}


def load_items(
    folder: Path, parser: Callable[[Path], object]
) -> tuple[list[tuple[Path, object]], list[dict[str, str]]]:
    """Parse every work item in *folder*; return ``(items, invalid)``.

    *invalid* holds one ``{"path", "reason"}`` object per file that could not
    be read or parsed.
    """
    items: list[tuple[Path, object]] = []
    invalid: list[dict[str, str]] = []
    for path in iter_items(folder):
        try:
            items.append((path, parser(path)))
        except (OSError, ValueError) as exc:  # FrontmatterError is a ValueError
            invalid.append({"path": str(path.resolve()), "reason": str(exc)})
    return items, invalid


def field(model: object, key: str) -> object:
    """Return the raw frontmatter value of *key*, or None."""
    source = getattr(model, "_source_map", None) or {}
    return source.get(key)


def depends_on(model: object) -> list[str] | None:
    """Return a task's ``depends-on`` IDs; None for a bug or when not recorded."""
    return getattr(model, "depends_on", None)


def set_fields(path: Path, kind: ArtifactKind, fields: dict[str, object]) -> None:
    """Set bookkeeping *fields* on the work item at *path*; a None value removes the key.

    Only for the fields the dataclasses do not model (``branch``,
    ``base-commit``, ``stage``, ``reviewed-through``); ``status`` changes through
    ``update_status``.

    The whole file is parsed before the atomic write, so a failure leaves it untouched.
    """
    model, body = read_artifact(path, kind)
    source = model._source_map
    for key, value in fields.items():
        if value is None:
            source.pop(key, None)
        else:
            source[key] = value
    write_artifact(path, model, body, overwrite=True)


def _demote_headings(text: str) -> str:
    """Push every heading in *text* to level 4 or deeper, outside code fences.

    An entry sits under a ``###`` heading inside a ``##`` section; a ``## `` or
    ``### `` line in its text would end the entry or the section for every reader.
    """
    lines = text.strip("\n").splitlines()
    levels = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        match = None if fenced else re.match(r"^(#{1,6}) ", line)
        levels.append(len(match.group(1)) if match else 0)
    present = [level for level in levels if level]
    shift = max(0, 4 - min(present)) if present else 0
    return "\n".join(
        ("#" * min(6, level + shift) + line[level:]) if level else line
        for line, level in zip(lines, levels, strict=True)
    )


def append_entry(
    path: Path,
    kind: ArtifactKind,
    entry: str,
    text: str,
    *,
    suffix: str = "",
) -> str:
    """Append *text* as a dated entry of kind *entry*; return the heading written.

    A missing section heading is created at the end of the file, never an error.
    """
    section, title, _ = ENTRY_KINDS[entry]
    model, body = read_artifact(path, kind)
    lines = body.splitlines()

    try:
        start = lines.index(section)
    except ValueError:
        lines.extend(["", section, ""])
        start = len(lines) - 2

    end = len(lines)
    fenced = False
    for idx in range(start + 1, len(lines)):
        if lines[idx].lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and lines[idx].startswith("## "):
            end = idx
            break
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1

    today = date.today().isoformat()
    if title is None:
        numbers = [
            int(match.group(1))
            for line in lines[start:end]
            if (match := re.match(r"^### Session (\d+)\b", line))
        ]
        heading = f"### Session {max(numbers, default=0) + 1} — {today}"
    else:
        heading = f"### {title} — {today}{suffix}"

    block = ["", heading, _demote_headings(text), ""]
    lines = lines[:end] + block + lines[end:]
    write_artifact(path, model, "\n".join(lines).rstrip() + "\n", overwrite=True)
    return heading


def _sort_key(model: object, rank_field: str) -> tuple[int, str, str]:
    rank = PRIORITY_ORDER.get(str(getattr(model, rank_field, "")), len(PRIORITY_ORDER))
    return (rank, str(getattr(model, "created", "") or ""), str(model.id))


_PLAN_KEY = re.compile(r"^(?:S|CR)-\d+")


def plan_key(model: object) -> str | None:
    """Return the plan a task belongs to: the leading ``S-NNN`` or ``CR-NNN`` of
    its ``plan`` field, the raw value when it has no such prefix, None with no plan."""
    plan = getattr(model, "plan", None)
    if not plan:
        return None
    match = _PLAN_KEY.match(str(plan))
    return match.group(0) if match else str(plan)


def _open_plans(
    tasks: list[tuple[Path, object]], bugs: list[tuple[Path, object]]
) -> set[str]:
    """Return the plans whose branch is not treated as integrated.

    A plan is treated as integrated when each of its tasks is ``completed`` or
    ``cancelled`` and every bug that names one of them is ``resolved``. Nothing
    records the merge: the loop integrates such a plan before it selects again.
    """
    key_by_task = {str(model.id): plan_key(model) for _, model in tasks}
    unfinished = {
        key
        for _, model in tasks
        if (key := plan_key(model)) and model.status not in ("completed", "cancelled")
    }
    with_bug = {
        key
        for _, bug in bugs
        if bug.status != "resolved"
        and (key := key_by_task.get(str(getattr(bug, "task", None))))
    }
    return unfinished | with_bug


def select_next(
    items: list[tuple[Path, object]],
    *,
    kind: str,
    bugs: list[tuple[Path, object]] | None = None,
) -> tuple[tuple[Path, object] | None, str | None, list[dict[str, object]]]:
    """Pick the next work item: ``(item, action, waiting)``.

    An ``in-progress`` item is resumed before anything is claimed. Otherwise the
    claimable item (``pending`` task, ``open`` bug) with the highest priority or
    severity, then the oldest ``created``. *waiting* lists the pending tasks held
    back, each with the tasks it waits for: a dependency that is not
    ``completed``, a ``blocked`` task of its own plan, or a completed dependency
    in another plan that is still open (``_open_plans``, which reads *bugs*).
    """
    rank_field = "priority" if kind == "task" else "severity"
    claimable = "pending" if kind == "task" else "open"
    in_progress = sorted(
        (item for item in items if item[1].status == "in-progress"),
        key=lambda item: _sort_key(item[1], rank_field),
    )
    if in_progress:
        return in_progress[0], "resume", []

    by_id = {str(model.id): model for _, model in items}
    open_plans = _open_plans(items, bugs or []) if kind == "task" else set()
    waiting: list[dict[str, object]] = []
    ready: list[tuple[Path, object]] = []
    for item in items:
        model = item[1]
        if model.status != claimable:
            continue
        own = plan_key(model)
        unmet = [
            str(other.id)
            for _, other in items
            if own and other.status == "blocked" and plan_key(other) == own
        ]
        for dep in depends_on(model) or []:
            needed = by_id.get(dep)
            if needed is None or needed.status != "completed":
                unmet.append(dep)
            elif (key := plan_key(needed)) and key != own and key in open_plans:
                unmet.append(dep)
        if unmet:
            waiting.append({"id": str(model.id), "waits_for": unmet})
        else:
            ready.append(item)
    if not ready:
        return None, None, waiting
    ready.sort(key=lambda item: _sort_key(item[1], rank_field))
    return ready[0], "claim", waiting


def branch_exists(repo: Path, branch: str) -> bool:
    """Return True when the local branch *branch* exists in *repo*."""
    return git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")[0] == 0


def choose_branch(root: ProjectRoot, path: Path, kind: str, model: object) -> str:
    """Return the branch the work item at *path* is claimed on.

    A task with a ``plan`` goes on ``feature/<stem of the plan artifact>``, so the
    tasks of one plan meet on one branch. A bug whose ``task`` is on a plan branch
    that still exists goes on that branch: the branch is deleted when it is
    integrated, so an existing one is open. Every other item gets
    ``<kind>/<file stem>``. Raises ``ValueError`` when a plan or a bug's task
    names nothing.
    """
    from ai_team.core.validate import plan_artifact_stem

    own = f"{kind}/{path.stem}"
    if kind == "task":
        plan = getattr(model, "plan", None)
        if not plan:
            return own
        stem = plan_artifact_stem(root, str(plan))
        if stem is None:
            raise ValueError(
                f"{model.id} names the plan '{plan}', which is no spec or change-request."
            )
        return f"feature/{stem}"

    task_id = getattr(model, "task", None)
    if not task_id:
        return own
    task_path = find_item(root.tasks, str(task_id))
    if task_path is None:
        raise ValueError(
            f"{model.id} names the task '{task_id}', which is not in the tracker. "
            "Correct or remove the 'task' field of the bug."
        )
    task, _ = read_artifact(task_path, "task")
    recorded = str(field(task, "branch") or "")
    if recorded.startswith("feature/") and branch_exists(root.repo, recorded):
        return recorded
    return own


def git(repo: Path, *args: str) -> tuple[int, str]:
    """Run ``git -C repo <args>``; return ``(exit code, stdout or stderr)``."""
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except OSError as exc:
        return 1, str(exc)
    return done.returncode, done.stdout if done.returncode == 0 else done.stderr


_VERSION_TAG = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def product_phase(repo: Path, release_branch: str) -> tuple[str, str | None]:
    """Return ``(phase, product version)`` from the latest release tag on *release_branch*.

    The phase is ``mvp`` before version 1.0.0 and when no release tag exists,
    ``evolution`` from 1.0.0 on. Tags with a pre-release label are not releases.
    """
    code, out = git(repo, "tag", "--merged", release_branch)
    if code != 0:
        code, out = git(repo, "tag")
    versions = [
        (tuple(int(part) for part in match.groups()), tag)
        for tag in (out.split() if code == 0 else [])
        if (match := _VERSION_TAG.match(tag))
    ]
    if not versions:
        return "mvp", None
    numbers, tag = max(versions)
    return ("evolution" if numbers[0] >= 1 else "mvp"), tag
