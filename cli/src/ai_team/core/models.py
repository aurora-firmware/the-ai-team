"""
ai_team.core.models — the one type every artifact is read into.

Provides:
  - ``Artifact`` — a task, bug, spec, ADR or change-request: its kind, its
    frontmatter fields in file order, and the file's text on both sides of them.
  - ``FIELDS`` and ``REQUIRED`` — per kind, the order a new artifact's fields
    are written in and the fields that must be present.
  - ``parse_artifact(path, kind)`` — read an artifact file;
    ``artifact_from_text(text, kind, source)`` reads its text.
  - ``new_artifact(kind, **fields)`` — an artifact that has no file yet.
  - ``dump_frontmatter(artifact, body)`` — the complete file text.
  - ``FrontmatterError`` — raised when the frontmatter cannot be read or a
    required field is missing.

The frontmatter format itself lives in ``ai_team.core.frontmatter``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ai_team.core import frontmatter
from ai_team.core.frontmatter import FrontmatterError, Value

__all__ = [
    "FIELDS",
    "REQUIRED",
    "Artifact",
    "FrontmatterError",
    "artifact_from_text",
    "dump_frontmatter",
    "new_artifact",
    "parse_artifact",
]

# Per kind: the order a new artifact's fields are written in. A field with no
# value is left out.
FIELDS: dict[str, tuple[str, ...]] = {
    "task": (
        "id",
        "title",
        "status",
        "priority",
        "assigned-role",
        "created",
        "tier",
        "spec",
        "plan",
        "blocked_from",
        "depends-on",
    ),
    "bug": ("id", "title", "severity", "status", "created", "task", "blocked_from"),
    "spec": ("title", "version", "status", "created", "author", "id"),
    "adr": ("id", "title", "status", "created", "supersedes"),
    "change-request": ("id", "title", "status", "created"),
}

# Per kind: the fields that must be present and not null. A bug's ``created``
# and a spec's ``id`` are optional: older artifacts have none.
REQUIRED: dict[str, tuple[str, ...]] = {
    "task": ("id", "title", "status", "priority", "assigned-role", "created"),
    "bug": ("id", "title", "severity", "status"),
    "spec": ("title", "version", "status", "created", "author"),
    "adr": ("id", "title", "status", "created"),
    "change-request": ("id", "title", "status", "created"),
}


@dataclass
class Artifact:
    """One artifact: its kind and its frontmatter fields, in file order.

    Two artifacts are equal when their kind and fields are.

    A field reads as an attribute, with ``_`` for ``-`` in its key
    (``task.assigned_role``, ``task.status``): a string, or None when the field
    is absent or null. ``depends_on`` is the one list: the IDs, or None when
    the dependencies are not recorded.
    """

    kind: str
    fields: dict[str, Value]
    body: str = field(default="", compare=False)
    # The file's text up to the body, kept as read so that writing a new body
    # leaves the frontmatter byte for byte. None for an artifact with no file.
    head: str | None = field(default=None, compare=False, repr=False)
    path: Path | None = field(default=None, compare=False)

    def __getattr__(self, name: str) -> str | list[str] | None:
        if name.startswith("_"):
            raise AttributeError(name)
        value = self.fields.get(name, self.fields.get(name.replace("_", "-")))
        if name == "depends_on":
            return [value] if isinstance(value, str) else value
        return None if value is None else str(value)


def artifact_from_text(text: str, kind: str, source: str) -> Artifact:
    """Read the artifact of *kind* whose file text is *text*; *source* names it in errors.

    Raises ``FrontmatterError`` when the frontmatter is absent, cannot be read
    (S-006 REQ-019), or lacks a field its kind requires.
    """
    fields, body = frontmatter.parse(text, source)
    for key in REQUIRED[kind]:
        if fields.get(key) is None:
            raise FrontmatterError(
                f"Required frontmatter field '{key}' is missing or null in {source}"
            )
    return Artifact(kind, fields, body, text[: len(text) - len(body)])


def parse_artifact(path: Path | str, kind: str) -> Artifact:
    """Read the artifact of *kind* at *path*; raises as ``artifact_from_text`` does."""
    path = Path(path)
    artifact = artifact_from_text(path.read_text(encoding="utf-8"), kind, str(path))
    artifact.path = path
    return artifact


def new_artifact(kind: str, **values: Value) -> Artifact:
    """Return an artifact of *kind* with no file: *values* in the kind's field order.

    A keyword names a field with ``_`` for ``-`` (``assigned_role``); a None
    value leaves the field out.
    """
    by_key = {
        key: values.get(key, values.get(key.replace("-", "_"))) for key in FIELDS[kind]
    }
    return Artifact(kind, {k: v for k, v in by_key.items() if v is not None})


def dump_frontmatter(artifact: Artifact, body: str) -> str:
    """Return the complete file text of *artifact* with *body*.

    An artifact read from a file keeps its frontmatter lines as they are; a new
    one is written whole, in its kind's field order.
    """
    if artifact.head is None:
        return frontmatter.dump(artifact.fields, body)
    # A file that ended at its closing fence gets the line break and blank line.
    separator = "" if artifact.head.endswith("\n") else "\n\n"
    return artifact.head + separator + body
