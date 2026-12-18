"""ai_team.core.slug — the slug in an artifact's file name (``<ID>-<slug>.md``)."""

from __future__ import annotations

import re
import unicodedata
from html.entities import name2codepoint

_NAMED = re.compile(r"&(%s);" % "|".join(name2codepoint))
_DECIMAL = re.compile(r"&#(\d+);")
_HEX = re.compile(r"&#x([\da-fA-F]+);")
_COMMA_IN_NUMBER = re.compile(r"(?<=\d),(?=\d)")
_NOT_SLUG = re.compile(r"[^a-z0-9]+")


def _char(code: int, original: str) -> str:
    try:
        return chr(code)
    except ValueError, OverflowError:
        return original


def slugify(title: str, fallback: str) -> str:
    """Return the slug of *title*: lowercase ASCII letters and digits joined by ``-``.

    The steps are python-slugify's, in its order, so a title in ASCII gives the
    slug it always gave. An accented Latin letter loses its accent; any other
    character outside ASCII is dropped. Character references (``&amp;``,
    ``&#38;``, ``&#x26;``) are decoded after that, so what they decode to
    separates like punctuation, an accented letter after its base letter. A
    title that leaves no slug gets *fallback*, the kind of the artifact.
    """
    # An apostrophe in the title separates; one a reference decodes to is dropped.
    text = unicodedata.normalize("NFKD", title.replace("'", "-"))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = _NAMED.sub(lambda m: chr(name2codepoint[m.group(1)]), text)
    text = _DECIMAL.sub(lambda m: _char(int(m.group(1)), m.group(0)), text)
    text = _HEX.sub(lambda m: _char(int(m.group(1), 16), m.group(0)), text)
    text = unicodedata.normalize("NFKD", text).lower().replace("'", "")
    text = _COMMA_IN_NUMBER.sub("", text)
    return _NOT_SLUG.sub("-", text).strip("-") or fallback
