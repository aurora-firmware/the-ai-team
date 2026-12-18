"""
ai_team.core.frontmatter — the frontmatter of an artifact file (S-006 REQ-019).

The only code that knows the ``---`` fences and the format between them. It
reads a subset of YAML and nothing else:

  - one ``key: value`` per line, the key at column 0;
  - plain, single-quoted and double-quoted scalars;
  - a plain or quoted scalar continued on indented lines, joined with one
    space, as CLI versions before 2026-10-20 wrote long titles;
  - lists in block form (``- item`` lines) and flow form (``[a, b]``);
  - ``#`` comments, on a line of their own or after a value.

A value is the string as written, a list of strings, or None: no number,
boolean or date is typed. Anything else (a nested map, a block scalar, an
anchor, a flow map, a key given twice) raises ``FrontmatterError`` naming the
source and the line.

A change touches only the lines of the key it sets (``set_field``,
``remove_field``); every other line, the body included, stays byte for byte.
"""

from __future__ import annotations

import json
import re
from typing import NamedTuple

Value = str | list[str] | None

FENCE = "---"
_KEY = re.compile(r"([A-Za-z0-9_-]+):(?:[ \t]+(.*))?$")
_COMMENT = re.compile(r"(?:^|\s)#")
_NULLS = ("null", "Null", "NULL", "~")
_REFUSED_STARTS = {
    "|": "a block scalar",
    ">": "a block scalar",
    "&": "an anchor",
    "*": "an alias",
    "!": "a tag",
    "{": "a flow map",
}
_NOT_A_VALUE_START = "%@`,]}"
_PLAIN = re.compile(r"[^\W\d_][\w \-./()+]*")
_RESERVED = {"true", "false", "yes", "no", "on", "off", "null"}
_CONTROL = re.compile(r"[\x00-\x1f\x7f\x85\u2028\u2029]")


class FrontmatterError(ValueError):
    """Raised when frontmatter is absent, outside the subset, or lacks a required field.

    The message names the source (the file) and, for a line that cannot be
    read, the line.
    """


class _Entry(NamedTuple):
    key: str
    value: Value
    start: int  # index of the key's line in the file's lines
    end: int  # index after the key's last line
    comment: str  # the "  # ..." after the value on the key's line, or ""


def _fences(lines: list[str], source: str) -> int:
    """Return the index of the closing fence line, or raise."""
    if not lines or lines[0].rstrip() != FENCE:
        raise FrontmatterError(f"No YAML frontmatter block found in {source}")
    for index in range(1, len(lines)):
        if lines[index].rstrip() == FENCE:
            return index
    raise FrontmatterError(
        f"Unclosed YAML frontmatter block (missing closing ---) in {source}"
    )


def split(text: str, source: str = "frontmatter") -> tuple[list[str], str]:
    """Return ``(frontmatter lines, body)`` of *text*, without reading the lines.

    The frontmatter is the lines between a first line ``---`` and the next line
    that is ``---``. The body is the text after the closing line, less one
    leading blank line.
    """
    lines = text.split("\n")
    close = _fences(lines, source)
    body = "\n".join(lines[close + 1 :])
    return lines[1:close], body.removeprefix("\n")


def _quoted(text: str) -> tuple[str, str] | None:
    """Return ``(value, rest of the line)`` of a quoted scalar; None when it does not close.

    A double-quoted scalar is read with ``json.loads``, so the JSON escapes are
    the ones accepted, plus YAML's escaped space; another escape is a ValueError.
    """
    quote = text[0]
    token = quote
    index = 1
    while index < len(text):
        char = text[index]
        if quote == '"' and char == "\\":
            pair = text[index : index + 2]
            token += " " if pair == "\\ " else pair
            index += 2
        elif char != quote:
            token += char
            index += 1
        elif quote == "'" and text[index + 1 : index + 2] == "'":
            token += "'"
            index += 2
        else:
            rest = text[index + 1 :]
            if quote == "'":
                return token[1:], rest
            return json.loads(token + quote, strict=False), rest
    return None


def _plain(text: str) -> tuple[str, str]:
    """Return ``(value, comment)`` of a plain scalar that ends at the first `` #``."""
    match = _COMMENT.search(text)
    value = (text[: match.start()] if match else text).rstrip()
    return value, text[len(value) :]


def _flow_list(text: str) -> tuple[list[str], str] | None:
    """Return ``(items, rest of the line)`` of ``[a, b]``; None when it cannot be read."""
    items: list[str] = []
    rest = text[1:].lstrip()
    while rest and not rest.startswith("]"):
        if rest[0] in "'\"":
            parsed = _quoted(rest)
            if parsed is None:
                return None
            item, rest = parsed
        else:
            end = min(
                (pos for pos in (rest.find(","), rest.find("]")) if pos >= 0),
                default=-1,
            )
            if end < 0:
                return None
            item, rest = rest[:end].strip(), rest[end:]
            if not item or item[0] in "[{&*!|>":
                return None
        items.append(item)
        rest = rest.lstrip()
        if rest.startswith(","):
            rest = rest[1:].lstrip()
        elif not rest.startswith("]"):
            return None
    return (items, rest[1:]) if rest.startswith("]") else None


def _entries(lines: list[str], close: int, source: str) -> list[_Entry]:
    """Read the frontmatter of a file's *lines*, whose closing fence is at *close*."""

    def refuse(index: int, problem: str) -> FrontmatterError:
        return FrontmatterError(
            f"Invalid frontmatter in {source}, line {index + 1}: {problem}"
        )

    def skipped(line: str) -> bool:
        return not line.strip() or line.lstrip().startswith("#")

    def is_item(line: str) -> bool:
        return line.strip() == "-" or line.lstrip().startswith("- ")

    def quoted(index: int, text: str) -> tuple[str, str] | None:
        try:
            return _quoted(text)
        except ValueError as exc:
            raise refuse(index, f"an escape in the quoted value is not read ({exc})")

    def comment_only(index: int, rest: str) -> str:
        if rest.strip() and not rest.lstrip().startswith("#"):
            raise refuse(index, f"unexpected text after the value: {rest.strip()!r}")
        return rest.rstrip()

    entries: list[_Entry] = []
    seen: set[str] = set()
    index = 1
    while index < close:
        if skipped(lines[index]):
            index += 1
            continue
        start = index
        match = _KEY.match(lines[start].rstrip())
        if match is None:
            raise refuse(start, "expected 'key: value' at the start of the line")
        key = match.group(1)
        if key in seen:
            raise refuse(start, f"the key '{key}' is given twice")
        seen.add(key)
        after_colon = lines[start].rstrip()[len(key) + 1 :]
        raw = after_colon.strip()
        index += 1

        if raw[:1] in ("'", '"') and quoted(start, raw) is None:
            # A quoted value folded over the next lines: they are all its text.
            parsed = None
            while parsed is None and index < close:
                if piece := lines[index].strip():
                    # A backslash that ends a double-quoted line joins the next
                    # line to it; any other line break reads as one space.
                    escaped = (len(raw) - len(raw.rstrip("\\"))) % 2 == 1
                    if raw[0] == '"' and escaped:
                        raw = raw[:-1] + piece
                    else:
                        raw += " " + piece
                    parsed = quoted(start, raw)
                index += 1
            if parsed is None:
                raise refuse(start, "the quoted value does not close")
            comment_only(index - 1, parsed[1])
            entries.append(_Entry(key, parsed[0], start, index, ""))
            continue

        # The lines that belong to this key: its list items or its continuation.
        more: list[int] = []
        while index < close:
            line = lines[index]
            if not skipped(line):
                if not (line[0] in " \t" or is_item(line)):
                    break
                more.append(index)
            index += 1
        end = index = more[-1] + 1 if more else start + 1

        value: Value
        comment = ""
        if not raw or raw.startswith("#"):
            comment = after_colon if raw else ""
            value = None
            if more:
                value = []
                for at in more:
                    if not is_item(lines[at]):
                        raise refuse(at, "a nested map or indented block is not read")
                    item = lines[at].strip()[1:].strip()
                    if item[:1] in ("'", '"'):
                        parsed = quoted(at, item)
                        if parsed is None:
                            raise refuse(at, "the quoted item does not close")
                        comment_only(at, parsed[1])
                        value.append(parsed[0])
                    else:
                        value.append(_plain(item)[0])
        elif raw[0] in "'\"":
            if more:
                raise refuse(more[0], "unexpected line after a quoted value")
            value, rest = quoted(start, raw)
            comment = comment_only(start, rest)
        elif raw[0] == "[":
            flow = None if more else _flow_list(raw)
            if flow is None:
                raise refuse(start, "the flow list cannot be read on one line")
            value, comment = flow[0], comment_only(start, flow[1])
        elif raw[0] in _REFUSED_STARTS:
            raise refuse(start, f"{_REFUSED_STARTS[raw[0]]} is not read")
        elif raw[0] in _NOT_A_VALUE_START:
            raise refuse(start, f"a value cannot start with {raw[0]!r}; quote it")
        elif more:
            # A plain value continued on indented lines, joined with one space.
            for at in more:
                if lines[at][0] not in " \t":
                    raise refuse(at, "a list item after a value is not read")
            value = " ".join([raw, *(lines[at].strip() for at in more)])
        else:
            value, comment = _plain(raw)
            if value in _NULLS:
                value = None
        entries.append(_Entry(key, value, start, end, comment))
    return entries


def parse(text: str, source: str = "frontmatter") -> tuple[dict[str, Value], str]:
    """Return ``(fields, body)`` of *text*: the fields in file order, values as written."""
    lines = text.split("\n")
    close = _fences(lines, source)
    fields = {entry.key: entry.value for entry in _entries(lines, close, source)}
    return fields, split(text, source)[1]


def format_value(value: str) -> str:
    """Return the scalar *value* as it is written in frontmatter.

    Plain when it starts with a letter, holds only letters, digits, spaces and
    ``-_./()+``, does not end in a space and is not a YAML boolean or null word.
    Double-quoted when it holds a control character, single-quoted otherwise.
    """
    if _CONTROL.search(value):
        return json.dumps(value, ensure_ascii=False)
    if (
        _PLAIN.fullmatch(value)
        and not value.endswith(" ")
        and value.lower() not in _RESERVED
    ):
        return value
    return "'" + value.replace("'", "''") + "'"


def _field_lines(key: str, value: str | list[str]) -> list[str]:
    if isinstance(value, list):
        if not value:
            return [f"{key}: []"]
        return [f"{key}:", *(f"- {format_value(str(item))}" for item in value)]
    return [f"{key}: {format_value(str(value))}"]


def dump(fields: dict[str, Value], body: str) -> str:
    """Return a whole new file: *fields* in order, None values left out, then *body*."""
    lines = [FENCE]
    for key, value in fields.items():
        if value is not None:
            lines += _field_lines(key, value)
    return "\n".join([*lines, FENCE, "", body])


def set_field(
    text: str, key: str, value: str | list[str], source: str = "frontmatter"
) -> str:
    """Return *text* with *key* set to *value*, every other line unchanged.

    A key that exists becomes one line in place (a list, its lines) and keeps
    the comment its first line had; a new key becomes the last frontmatter line.
    """
    lines = text.split("\n")
    close = _fences(lines, source)
    new = _field_lines(key, value)
    for entry in _entries(lines, close, source):
        if entry.key == key:
            new[0] += entry.comment
            lines[entry.start : entry.end] = new
            break
    else:
        lines[close:close] = new
    return "\n".join(lines)


def remove_field(text: str, key: str, source: str = "frontmatter") -> str:
    """Return *text* without the lines of *key*, every other line unchanged."""
    lines = text.split("\n")
    close = _fences(lines, source)
    for entry in _entries(lines, close, source):
        if entry.key == key:
            del lines[entry.start : entry.end]
            break
    return "\n".join(lines)
