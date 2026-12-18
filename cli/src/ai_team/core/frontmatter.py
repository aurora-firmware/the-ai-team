"""
ai_team.core.frontmatter — the frontmatter of an artifact file (S-006 REQ-019).

The only code that knows the ``---`` fences and the format between them. It
reads a subset of YAML and nothing else:

  - one ``key: value`` per line, the key at column 0;
  - plain, single-quoted and double-quoted scalars, the double-quoted ones
    with the escapes of YAML 1.2;
  - a plain or quoted scalar folded over the next lines as YAML folds it (a
    line break reads as one space, a blank line as a line break), as CLI
    versions before 2026-10-20 wrote long titles;
  - lists in block form (``- item`` lines) and flow form (``[a, b]``);
  - ``#`` comments, on a line of their own or after a value.

A value is the string as written, a list of strings, or None: no number,
boolean or date is typed. Only a space and a tab are blanks: any other Unicode
space is text. Anything else (a nested map, a block scalar, an anchor, a flow
map, a key given twice), and any line YAML would read differently, raises
``FrontmatterError`` naming the source and the line.

A change touches only the lines of the key it sets (``set_field``,
``remove_field``); every other line, the body included, stays byte for byte.
"""

from __future__ import annotations

import re
from typing import NamedTuple

Value = str | list[str] | None

FENCE = "---"
_BLANKS = " \t"  # what YAML strips; str.strip() alone also strips U+00A0 and the like
_LINE_END = " \t\r"
_KEY = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*))?$")
_COMMENT = re.compile(r"(?:^|[ \t])#")
_OTHER_LINE_BREAK = re.compile(r"[\x85\u2028\u2029]|\r(?!\Z)")
_NULLS = ("null", "Null", "NULL", "~")
_NULL_ITEM = "None"  # what earlier CLI versions made of a null list item
_REFUSED_STARTS = {
    "|": "a block scalar",
    ">": "a block scalar",
    "&": "an anchor",
    "*": "an alias",
    "!": "a tag",
    "{": "a flow map",
    "[": "a list inside a list",
}
_NOT_A_VALUE_START = re.compile(r"[%@`,\]}]|[-?](?:[ \t]|$)")
_MAP_COLON = re.compile(r":(?:[ \t]|$)")
_ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}
_HEX_ESCAPES = {"x": 2, "u": 4, "U": 8}
_PLAIN = re.compile(r"[^\W\d_][\w \-./()+]*")
_RESERVED = {"true", "false", "yes", "no", "on", "off", "null"}
# The characters YAML does not allow raw, or reads as a line break.
_CONTROLS = r"\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff\ufeff\ufffe\uffff"
_CONTROL = re.compile(f"[{_CONTROLS}]")
_ESCAPED = re.compile(f'["\\\\{_CONTROLS}]')
_WRITTEN_ESCAPES = {'"': '\\"', "\\": "\\\\", "\t": "\\t", "\n": "\\n"}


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
    if not lines or lines[0].rstrip(_LINE_END) != FENCE:
        raise FrontmatterError(f"No YAML frontmatter block found in {source}")
    for index in range(1, len(lines)):
        if lines[index].rstrip(_LINE_END) == FENCE:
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

    A double-quoted scalar has the escapes of YAML 1.2 (``_ESCAPES`` and the
    hexadecimal ``x``, ``u`` and ``U`` ones); another escape is a ValueError.
    """
    quote = text[0]
    value = ""
    index = 1
    while index < len(text):
        char = text[index]
        if quote == '"' and char == "\\":
            code = text[index + 1 : index + 2]
            digits = text[index + 2 : index + 2 + _HEX_ESCAPES.get(code, 0)]
            if not code:
                return None
            if code in _ESCAPES:
                value += _ESCAPES[code]
            elif (
                code in _HEX_ESCAPES
                and re.fullmatch(f"[0-9A-Fa-f]{{{_HEX_ESCAPES[code]}}}", digits)
                and int(digits, 16) <= 0x10FFFF
            ):
                value += chr(int(digits, 16))
            else:
                escape = "\\" + code + digits
                raise ValueError(f"the escape {escape!r} in a quoted value is not read")
            index += 2 + len(digits)
        elif char != quote:
            value += char
            index += 1
        elif quote == "'" and text[index + 1 : index + 2] == "'":
            value += "'"
            index += 2
        else:
            return value, text[index + 1 :]
    return None


def _plain(text: str) -> tuple[str, str]:
    """Return ``(value, comment)`` of a plain scalar that ends at the first `` #``.

    A ``: `` in it, or a ``:`` at its end, is a ValueError: YAML reads a map there.
    """
    match = _COMMENT.search(text)
    value = (text[: match.start()] if match else text).rstrip(_BLANKS)
    if _MAP_COLON.search(value):
        raise ValueError(
            "': ' in a plain value, or ':' at its end, is a nested map to YAML, "
            "which is not read; quote the value"
        )
    return value, text[len(value) :]


def _refused_start(text: str) -> str | None:
    """Return why a value that starts like *text* is not read; None when it is."""
    if text[0] in _REFUSED_STARTS:
        return f"{_REFUSED_STARTS[text[0]]} is not read"
    if match := _NOT_A_VALUE_START.match(text):
        return f"a value cannot start with {match.group().strip(_BLANKS)!r}; quote it"
    return None


def _flow_list(text: str) -> tuple[list[str], str] | None:
    """Return ``(items, rest of the line)`` of ``[a, b]``; None when it cannot be read."""
    items: list[str] = []
    rest = text[1:].lstrip(_BLANKS)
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
            item, rest = rest[:end].strip(_BLANKS), rest[end:]
            if not item or _refused_start(item) or re.search("^[?]|[{}#]", item):
                return None
            item = _NULL_ITEM if item in _NULLS else _plain(item)[0]
        items.append(item)
        rest = rest.lstrip(_BLANKS)
        if rest.startswith(","):
            rest = rest[1:].lstrip(_BLANKS)
        elif not rest.startswith("]"):
            return None
    return (items, rest[1:]) if rest.startswith("]") else None


def _entries(lines: list[str], close: int, source: str) -> list[_Entry]:
    """Read the frontmatter of a file's *lines*, whose closing fence is at *close*."""

    def refuse(index: int, problem: str) -> FrontmatterError:
        return FrontmatterError(
            f"Invalid frontmatter in {source}, line {index + 1}: {problem}"
        )

    def read(index: int, reader, text: str):
        try:
            return reader(text)
        except ValueError as exc:
            raise refuse(index, str(exc)) from None

    def skipped(line: str) -> bool:
        text = line.strip(_LINE_END)
        return not text or text.startswith("#")

    def is_item(line: str) -> bool:
        text = line.strip(_LINE_END)
        return text == "-" or text.startswith("- ")

    def comment_only(index: int, rest: str) -> str:
        text = rest.strip(_BLANKS)
        if text and not text.startswith("#"):
            raise refuse(index, f"unexpected text after the value: {text!r}")
        return rest.rstrip(_BLANKS)

    def one_line(index: int, text: str) -> tuple[str | None, str]:
        """Return ``(value, comment)`` of a scalar on one line; None for a null."""
        if text[:1] in ("'", '"'):
            parsed = read(index, _quoted, text)
            if parsed is None:
                raise refuse(index, "the quoted value does not close")
            return parsed[0], comment_only(index, parsed[1])
        if text and (problem := _refused_start(text)):
            raise refuse(index, problem)
        value, comment = read(index, _plain, text)
        return (None if not value or value in _NULLS else value), comment

    for index in range(1, close):
        if _OTHER_LINE_BREAK.search(lines[index]):
            raise refuse(index, "a line break other than LF or CRLF is not read")

    entries: list[_Entry] = []
    seen: set[str] = set()
    index = 1
    while index < close:
        if skipped(lines[index]):
            index += 1
            continue
        start = index
        match = _KEY.match(lines[start].rstrip(_LINE_END))
        if match is None:
            raise refuse(start, "expected 'key: value' at the start of the line")
        key = match.group(1)
        if key in seen:
            raise refuse(start, f"the key '{key}' is given twice")
        if key.lower() in _RESERVED:
            raise refuse(start, f"the key '{key}' is a boolean or null word of YAML")
        seen.add(key)
        after_colon = lines[start].rstrip(_LINE_END)[len(key) + 1 :]
        raw = after_colon.strip(_BLANKS)
        index += 1
        first = start  # the line the value starts on
        if (
            not raw
            and index < close
            and lines[index][:1] == " "
            and not skipped(lines[index])
            and not is_item(lines[index])
        ):
            # ruamel.yaml put a title whose first word passed its width there.
            first = index
            raw = lines[first].strip(_LINE_END)
            index += 1

        if raw[:1] in ("'", '"') and read(first, _quoted, raw) is None:
            # A quoted value folded over the next lines, which are all its text.
            # A line break reads as one space and each blank line as a line
            # break; a backslash that ends a double-quoted line joins the next
            # line to it.
            text = lines[first].rstrip("\r")
            text = raw + text[len(text.rstrip(_BLANKS)) :]  # its blanks at the end
            parsed = None
            blank_lines = 0
            while parsed is None and index < close:
                piece = lines[index].strip(_LINE_END)
                index += 1
                if not piece:
                    blank_lines += 1
                    continue
                kept = text.rstrip(_BLANKS)
                escaped = (
                    raw[0] == '"' and (len(kept) - len(kept.rstrip("\\"))) % 2 == 1
                )
                if escaped and kept != text:  # the backslash escapes a blank
                    kept, escaped = text[: len(kept) + 1], False
                text = kept[:-1] if escaped else kept
                text += "\n" * blank_lines or ("" if escaped else " ")
                text += lines[index - 1].rstrip("\r").lstrip(_BLANKS)
                blank_lines = 0
                parsed = read(first, _quoted, text)
            if parsed is None:
                raise refuse(first, "the quoted value does not close")
            comment_only(index - 1, parsed[1])
            entries.append(_Entry(key, parsed[0], start, index, ""))
            continue

        # The lines that belong to this key: its list items or its continuation.
        more: list[int] = []
        while index < close:
            line = lines[index]
            if not skipped(line):
                if not (line[0] in _BLANKS or is_item(line)):
                    break
                more.append(index)
            index += 1
        end = index = more[-1] + 1 if more else first + 1

        value: Value
        comment = ""
        if not raw or raw.startswith("#"):
            comment = after_colon if raw else ""
            value = None
            if more:
                value = []
                indent = lines[more[0]].find("-")
                for at in more:
                    if not is_item(lines[at]):
                        raise refuse(at, "a nested map or indented block is not read")
                    if lines[at][: indent + 1] != lines[more[0]][: indent + 1]:
                        raise refuse(at, "the list items are not indented alike")
                    item = one_line(at, lines[at].strip(_LINE_END)[1:].strip(_BLANKS))
                    value.append(_NULL_ITEM if item[0] is None else item[0])
        elif raw[0] == "[":
            flow = None if more else read(first, _flow_list, raw)
            if flow is None:
                raise refuse(first, "the flow list cannot be read on one line")
            value, comment = flow[0], comment_only(first, flow[1])
        elif raw[0] in "'\"" and more:
            raise refuse(more[0], "unexpected line after a quoted value")
        else:
            value, comment = one_line(first, raw)
            # A plain value goes on, as YAML folds it, on the lines indented
            # with spaces: a line break reads as one space, each blank line as
            # a line break, and a comment ends the value.
            ended = bool(comment)
            blank_lines = 0
            for at in range(first + 1, end):
                piece = lines[at].strip(_LINE_END)
                if not piece:
                    blank_lines += 1
                elif piece.startswith("#"):
                    ended = True
                elif ended:
                    raise refuse(at, "a value cannot go on after a comment")
                elif lines[at][0] != " ":
                    raise refuse(
                        at, "only a line indented with spaces continues a value"
                    )
                else:
                    text, rest = read(at, _plain, piece)
                    value = (value or raw) + ("\n" * blank_lines or " ") + text
                    ended, blank_lines, comment = bool(rest), 0, ""
        entries.append(_Entry(key, value, start, end, comment))
    return entries


def parse(text: str, source: str = "frontmatter") -> tuple[dict[str, Value], str]:
    """Return ``(fields, body)`` of *text*: the fields in file order, values as written."""
    lines = text.split("\n")
    close = _fences(lines, source)
    fields = {entry.key: entry.value for entry in _entries(lines, close, source)}
    return fields, split(text, source)[1]


def _written_escape(match: re.Match[str]) -> str:
    char = match.group()
    code = ord(char)
    return _WRITTEN_ESCAPES.get(char) or (
        f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}"
    )


def format_value(value: str) -> str:
    """Return the scalar *value* as it is written in frontmatter.

    Plain when it starts with a letter, holds only letters, digits, spaces and
    ``-_./()+``, does not end in a space and is not a YAML boolean or null word.
    Double-quoted when it holds a character YAML does not allow raw or reads as
    a line break, each written as ``\\t``, ``\\n``, ``\\xNN`` or ``\\uNNNN``, which
    ``ruamel.yaml`` read too. Single-quoted otherwise.
    """
    if _CONTROL.search(value):
        return '"' + _ESCAPED.sub(_written_escape, value) + '"'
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
    the comment its first line had, set apart from the value by a blank; a new
    key becomes the last frontmatter line.
    """
    lines = text.split("\n")
    close = _fences(lines, source)
    new = _field_lines(key, value)
    for entry in _entries(lines, close, source):
        if entry.key == key:
            glued = entry.comment[:1] not in ("", *_BLANKS)
            new[0] += " " * glued + entry.comment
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
