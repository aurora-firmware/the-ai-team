"""
ai_team.core.fs — single chokepoint for filesystem mutation of AI-team artifacts.

Provides:
  - ``read_artifact(path, kind)`` — parse an artifact file and return ``(artifact, body)``.
  - ``write_artifact(path, artifact, body, *, overwrite=False)`` — write an artifact
    file; refuses to overwrite unless ``overwrite=True``.
  - ``set_fields(path, fields)`` — set or remove frontmatter fields, leaving every
    other line of the file as it is.
  - ``update_status(path, new_status, kind)`` — rewrite only the ``status``
    frontmatter field (and ``blocked_from`` for a task or bug).
  - ``ArtifactNotFound`` — raised when a required source file is absent.
  - ``ArtifactExists`` — raised when a write would overwrite an existing file.

Every write replaces the file atomically.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from ai_team.core import frontmatter
from ai_team.core.models import Artifact, dump_frontmatter, parse_artifact

ArtifactKind = Literal["task", "bug", "spec", "adr", "change-request"]


class ArtifactNotFound(FileNotFoundError):
    """Raised when an artifact file that must exist is not found at the given path."""


class ArtifactExists(FileExistsError):
    """Raised when an operation would silently overwrite an existing artifact file."""


def _write_atomically(path: Path, content: str) -> None:
    """Write *content* to *path* through a sibling temp file and ``os.replace``."""
    tmp_path = path.with_suffix(path.suffix + ".tmp~")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def read_artifact(path: Path | str, kind: ArtifactKind) -> tuple[Artifact, str]:
    """Parse an artifact file and return ``(artifact, body)``.

    The body is the text after the closing ``---`` fence, less one leading
    blank line.

    Raises ``ArtifactNotFound`` when *path* does not exist, and
    ``FrontmatterError`` when the frontmatter is absent or cannot be read.
    """
    path = Path(path)
    if not path.exists():
        raise ArtifactNotFound(f"Artifact file not found: {path!s}")
    artifact = parse_artifact(path, kind)
    return artifact, artifact.body


def write_artifact(
    path: Path | str,
    artifact: Artifact,
    body: str,
    *,
    overwrite: bool = False,
) -> None:
    """Write *artifact* with *body* to *path*, atomically.

    The frontmatter lines of an artifact that was read from a file are written
    back as they were. Raises ``ArtifactExists`` when *path* exists and
    *overwrite* is False.
    """
    path = Path(path)
    if path.exists() and not overwrite:
        raise ArtifactExists(
            f"Artifact already exists at {path!s}; pass overwrite=True to replace it."
        )
    _write_atomically(path, dump_frontmatter(artifact, body))


def set_fields(path: Path | str, fields: dict[str, str | list[str] | None]) -> None:
    """Set frontmatter *fields* on the file at *path*; a None value removes the key.

    Only the lines of those keys change. The whole frontmatter is read before
    the atomic write, so a file that cannot be read is left untouched.
    """
    path = Path(path)
    if not path.exists():
        raise ArtifactNotFound(f"Artifact file not found: {path!s}")
    text = path.read_text(encoding="utf-8")
    for key, value in fields.items():
        if value is None:
            text = frontmatter.remove_field(text, key, str(path))
        else:
            text = frontmatter.set_field(text, key, value, str(path))
    _write_atomically(path, text)


def update_status(path: Path | str, new_status: str, kind: ArtifactKind) -> None:
    """Rewrite the ``status`` frontmatter field in *path*, preserving everything else.

    For a task or bug, moving to ``blocked`` also records the previous status in
    ``blocked_from``, and moving to any other status removes that field.

    Raises ``ArtifactNotFound`` when *path* does not exist, and
    ``FrontmatterError`` when the frontmatter is absent or cannot be read.
    """
    artifact, _ = read_artifact(path, kind)
    fields: dict[str, str | list[str] | None] = {"status": new_status}
    if kind in ("task", "bug"):
        # Remember the status a task or bug held before it was blocked so that
        # `unblock` can restore it; any other transition clears the record.
        fields["blocked_from"] = artifact.status if new_status == "blocked" else None
    set_fields(path, fields)
