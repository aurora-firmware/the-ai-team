"""The frontmatter the CLI reads and writes (S-006 REQ-019)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_team.core import frontmatter
from ai_team.core.frontmatter import FrontmatterError

REPO_ROOT = Path(__file__).resolve().parents[2]

EVERY_FORM = """\
---
# a comment line
id: T-012
title: 'It''s: quoted'  # a comment after a value
note: "tab\\there \\u00e9"
status: pending  # planned | pending
wrapped: A title an old CLI wrapped at eighty columns goes on
  to the next line - and the one after
  # not part of it
folded: 'A quoted title an old CLI wrapped: it goes on
  #22 to the next line'
depends-on:
- T-001
- 'T-002'
indented:
  - T-003 # a comment after an item
  -   "T-004"
flow: [a, 'b c', "d"]
empty-flow: []
nothing:
null-word: null
tilde: ~
version: 0.10
flag: true
created: 2026-05-10
stamp: 2026-12-18T10:00:00Z
url: http://example.com/a#b
---

Body.
"""


def test_each_form_of_the_subset_is_read():
    """AC-019.1: every form of the subset, values as written."""
    fields, body = frontmatter.parse(EVERY_FORM)

    assert fields == {
        "id": "T-012",
        "title": "It's: quoted",
        "note": "tab\there é",
        "status": "pending",
        "wrapped": (
            "A title an old CLI wrapped at eighty columns goes on "
            "to the next line - and the one after"
        ),
        "folded": (
            "A quoted title an old CLI wrapped: it goes on #22 to the next line"
        ),
        "depends-on": ["T-001", "T-002"],
        "indented": ["T-003", "T-004"],
        "flow": ["a", "b c", "d"],
        "empty-flow": [],
        "nothing": None,
        "null-word": None,
        "tilde": None,
        "version": "0.10",
        "flag": "true",
        "created": "2026-05-10",
        "stamp": "2026-12-18T10:00:00Z",
        "url": "http://example.com/a#b",
    }
    assert list(fields)[:4] == ["id", "title", "note", "status"]
    assert body == "Body.\n"


def test_a_double_quoted_value_folded_with_escaped_line_breaks_is_read():
    text = '---\ntitle: "a\\tb wrapped\\\n  \\ here and\n  there"\n---\n'

    assert frontmatter.parse(text)[0] == {"title": "a\tb wrapped here and there"}


WITH_COMMENTS = """\
---
id: "T-010"   # the id
title: 'Keep: me'
status: pending  # planned | pending | in-progress
depends-on:
- T-001
- T-002
# a note
created: 2026-05-10
---
Body with --- in it.

---
"""


def test_a_write_keeps_every_other_line():
    """AC-019.2: a status change differs only in that key's line, which keeps its comment."""
    changed = frontmatter.set_field(WITH_COMMENTS, "status", "in-progress")

    assert changed == WITH_COMMENTS.replace(
        "status: pending  # planned", "status: in-progress  # planned"
    )


def test_a_new_key_becomes_the_last_frontmatter_line_and_a_removed_key_loses_its_lines():
    added = frontmatter.set_field(WITH_COMMENTS, "stage", "review")
    assert added == WITH_COMMENTS.replace(
        "created: 2026-05-10\n---", "created: 2026-05-10\nstage: review\n---"
    )

    removed = frontmatter.remove_field(WITH_COMMENTS, "depends-on")
    assert removed == WITH_COMMENTS.replace("depends-on:\n- T-001\n- T-002\n", "")
    assert frontmatter.remove_field(WITH_COMMENTS, "absent") == WITH_COMMENTS


def test_a_list_is_written_in_block_form_and_an_empty_one_in_flow_form():
    one = frontmatter.set_field(WITH_COMMENTS, "depends-on", ["T-009"])
    assert one == WITH_COMMENTS.replace("- T-001\n- T-002\n", "- T-009\n")

    none = frontmatter.set_field(WITH_COMMENTS, "depends-on", [])
    assert none == WITH_COMMENTS.replace(
        "depends-on:\n- T-001\n- T-002\n", "depends-on: []\n"
    )


@pytest.mark.parametrize(
    ("value", "written"),
    [
        ("pending", "pending"),
        ("in-progress", "in-progress"),
        ("T-012", "T-012"),
        ("task/T-012-a_b.c", "task/T-012-a_b.c"),
        ("Plain title (with parens) + more", "Plain title (with parens) + more"),
        ("Café déjà vu", "Café déjà vu"),
        ("2026-12-18", "'2026-12-18'"),
        ("0.1", "'0.1'"),
        ("true", "'true'"),
        ("No", "'No'"),
        ("null", "'null'"),
        ("Fix: the colon", "'Fix: the colon'"),
        ("a #hash", "'a #hash'"),
        ("it's", "'it''s'"),
        ("trailing ", "'trailing '"),
        ("", "''"),
        ("[agent role]", "'[agent role]'"),
        ("a\tb", '"a\\tb"'),
        ("line\nbreak", '"line\\nbreak"'),
    ],
)
def test_a_value_is_written_plain_single_or_double_quoted_and_reads_back(
    value, written
):
    assert frontmatter.format_value(value) == written
    assert frontmatter.parse(f"---\nkey: {written}\n---\n")[0] == {"key": value}


def test_a_new_file_is_written_whole_without_its_null_fields():
    text = frontmatter.dump(
        {"id": "T-001", "title": "A: b", "tier": None, "depends-on": []}, "# Body\n"
    )

    assert text == "---\nid: T-001\ntitle: 'A: b'\ndepends-on: []\n---\n\n# Body\n"
    assert frontmatter.parse(text) == (
        {"id": "T-001", "title": "A: b", "depends-on": []},
        "# Body\n",
    )


@pytest.mark.parametrize(
    ("lines", "line", "problem"),
    [
        ("id: T-001\nmeta:\n  owner: me", 4, "nested map"),
        ("id: T-001\ntext: |\n  block", 3, "block scalar"),
        ("id: T-001\ntext: >\n  folded", 3, "block scalar"),
        ("id: &anchor T-001", 2, "anchor"),
        ("id: T-001\nother: *anchor", 3, "alias"),
        ("id: !tag T-001", 2, "tag"),
        ("id: T-001\nmeta: {owner: me}", 3, "flow map"),
        ("id: T-001\ntitle: a\nid: T-002", 4, "given twice"),
        ("id: T-001\njust some text", 3, "key: value"),
        ("id: T-001\ntitle: 'never closes", 3, "does not close"),
        ('id: T-001\ntitle: "bad \\q escape"', 3, "escape"),
        ("id: T-001\nlist: [a, b", 3, "flow list"),
    ],
)
def test_each_refused_shape_names_its_line(lines, line, problem):
    """AC-019.3: anything outside the subset is refused, naming the file and the line."""
    text = f"---\n{lines}\n---\nBody.\n"

    with pytest.raises(FrontmatterError) as error:
        frontmatter.parse(text, "tasks/T-001-demo.md")

    message = str(error.value)
    assert f"tasks/T-001-demo.md, line {line}:" in message
    assert problem in message
    with pytest.raises(FrontmatterError):
        frontmatter.set_field(text, "id", "T-009")
    with pytest.raises(FrontmatterError):
        frontmatter.remove_field(text, "id")


def _read(line: str):
    return frontmatter.parse(f"---\n{line}\n---\n", "x.md")[0]


@pytest.mark.parametrize("space", ["\u00a0", "\u2009", "\u2003", "\u3000", "\x1f"])
def test_only_a_space_or_a_tab_starts_a_comment_or_is_stripped(space):
    """A ``#`` after another Unicode space is text, and such a space at either
    end of a value stays, as ``ruamel.yaml`` read them."""
    assert _read(f"title: Fix issue{space}#12 in parser") == {
        "title": f"Fix issue{space}#12 in parser"
    }
    assert _read(f"title: {space}abc{space}  ") == {"title": f"{space}abc{space}"}
    assert _read(f"title: '{space}abc{space}'") == {"title": f"{space}abc{space}"}
    assert _read(f"title: abc\n  {space}def{space}") == {
        "title": f"abc {space}def{space}"
    }
    assert _read(f"list: [{space}a{space}, b]\nitems:\n- {space}c{space}") == {
        "list": [f"{space}a{space}", "b"],
        "items": [f"{space}c{space}"],
    }
    with pytest.raises(FrontmatterError):  # not a blank line
        _read(f"title: a\n{space}")


@pytest.mark.parametrize(
    "value",
    [
        "Fix issue\u00a0#12",
        "\u00a0lead and trail\u3000",
        "a\u2009b",
        "x\u2003",
        "caf\u00e9 \u00e0 la carte",
        "a  b",
        " lead",
        "tab\tinside",
        "del\x7fete",
        "c1\x85 \x9f",
        "sep\u2028a\u2029b",
        "bom\ufeff",
        'quote " and \\ with\x00nul',
        "bell\x07 esc\x1b vt\x0b cr\r",
        "- item",
        "? what",
        "key: value",
        "ends:",
        "\U0001f600 smile",
    ],
)
def test_a_written_value_reads_back_as_it_was(value):
    written = frontmatter.format_value(value)

    assert _read(f"key: {written}") == {"key": value}
    assert _read(f"key:\n- {written}") == {"key": [value]}
    assert "\n" not in written


@pytest.mark.parametrize(
    ("value", "written"),
    [
        ("del\x7fete", '"del\\x7fete"'),
        ("nul\x00", '"nul\\x00"'),
        ("esc\x1b[0m", '"esc\\x1b[0m"'),
        ("next\x85line", '"next\\x85line"'),
        ("sep\u2028", '"sep\\u2028"'),
        ("bom\ufeff", '"bom\\ufeff"'),
        ('q"\\\x01', '"q\\"\\\\\\x01"'),
    ],
)
def test_a_control_character_is_written_as_an_escape_every_cli_version_reads(
    value, written
):
    """``\\xNN`` and ``\\uNNNN`` are escapes ``ruamel.yaml`` read too; it refused
    the raw characters."""
    assert frontmatter.format_value(value) == written


@pytest.mark.parametrize(
    ("escape", "char"),
    [
        ("\\0", "\x00"),
        ("\\a", "\x07"),
        ("\\b", "\x08"),
        ("\\t", "\t"),
        ("\\\t", "\t"),
        ("\\n", "\n"),
        ("\\v", "\x0b"),
        ("\\f", "\x0c"),
        ("\\r", "\r"),
        ("\\e", "\x1b"),
        ("\\ ", " "),
        ('\\"', '"'),
        ("\\/", "/"),
        ("\\\\", "\\"),
        ("\\N", "\x85"),
        ("\\_", "\u00a0"),
        ("\\L", "\u2028"),
        ("\\P", "\u2029"),
        ("\\x41", "A"),
        ("\\x7f", "\x7f"),
        ("\\u00e9", "\u00e9"),
        ("\\U0001F600", "\U0001f600"),
    ],
)
def test_each_yaml_escape_of_a_double_quoted_value_is_read(escape, char):
    """The escapes of YAML 1.2, which earlier CLI versions wrote for control characters."""
    assert _read(f'title: "a{escape}b"') == {"title": f"a{char}b"}


@pytest.mark.parametrize(
    "escape", ["\\q", "\\'", "\\x4g", "\\u12", "\\U00110000", "\\U0001F60", "\\x+1"]
)
def test_an_unknown_escape_is_refused(escape):
    with pytest.raises(FrontmatterError, match="escape"):
        _read(f'title: "a{escape}"')
    with pytest.raises(FrontmatterError, match="escape"):
        _read(f'list: ["a{escape}"]')


@pytest.mark.parametrize(
    ("before", "value", "after"),
    [
        ("status: 'pending'# note", "blocked", "status: blocked # note"),
        ('status: "pending"# note', "blocked", "status: blocked # note"),
        ("status: 'pending'# note", "0.1", "status: '0.1' # note"),
        ("status: 'pending'# note", "a\tb", 'status: "a\\tb" # note'),
        ("status: [a]# note", "blocked", "status: blocked # note"),
        ("status: [a]# note", [], "status: [] # note"),
        ("status: 'pending'\t# note", "blocked", "status: blocked\t# note"),
        ("status: pending # note", "blocked", "status: blocked # note"),
        ("status:  # note", "blocked", "status: blocked  # note"),
    ],
)
def test_a_kept_comment_is_set_apart_from_the_new_value(before, value, after):
    """A comment glued to a closing quote or bracket is a comment (``ruamel.yaml``
    read it so); glued to a plain value it would become part of it."""
    text = f"---\n{before}\n---\n"
    assert frontmatter.parse(text)[0]["status"] != "blocked"

    changed = frontmatter.set_field(text, "status", value)

    assert changed == f"---\n{after}\n---\n"
    assert frontmatter.parse(changed)[0] == {"status": value}


def test_a_hash_glued_to_a_plain_value_is_part_of_it():
    assert _read("status: pending# note") == {"status": "pending# note"}


OLD_CLI_FOLDS = """\
---
plain: Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor
  incididunt ut labore - et dolore
single: 'Lorem: ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor
  incididunt ut labore

  et dolore # magna'
double: "Lorem\\tipsum dolor sit amet consectetur adipiscing elit sed do eiusmod\\
  \\ tempor incididunt ut labore  et\\
  \\  dolore"
---
"""


def test_a_title_an_old_cli_folded_is_read_as_it_was():
    """What ``ruamel.yaml`` wrote at its width of 80 for these three titles."""
    assert frontmatter.parse(OLD_CLI_FOLDS)[0] == {
        "plain": (
            "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod "
            "tempor incididunt ut labore - et dolore"
        ),
        "single": (
            "Lorem: ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod "
            "tempor incididunt ut labore\net dolore # magna"
        ),
        "double": (
            "Lorem\tipsum dolor sit amet consectetur adipiscing elit sed do eiusmod "
            "tempor incididunt ut labore  et  dolore"
        ),
    }


@pytest.mark.parametrize(
    ("lines", "value"),
    [
        ("title: abc\n\n  def", "abc\ndef"),
        ("title: abc\n\n \n  def", "abc\n\ndef"),
        ("title: 'abc\n\n  def'", "abc\ndef"),
        ("title: 'abc  \n\n\n  def'", "abc\n\ndef"),
        ('title: "abc\n\n  def"', "abc\ndef"),
        ('title: "abc\n  def\n\n  ghi"', "abc def\nghi"),
        ('title: "abc\\\n\n  def"', "abc\ndef"),
        ('title: "abc \\\n  def"', "abc def"),
        ('title: "abc\\ \n  def"', "abc  def"),
        ('title: "abc\\\\\n  def"', "abc\\ def"),
        ("title: 'abc\ndef'", "abc def"),
        ("title: 'abc\n  # x\n  def'", "abc # x def"),
        ("title: abc\n  def # x", "abc def"),
        ("title: abc\n  def\n  # x", "abc def"),
        ("title: abc\n\n  # x", "abc"),
        ("title: abc\n  #22 def", "abc"),
        ("title: abc\n  - def", "abc - def"),
        ("title: abc\n  d:x :y", "abc d:x :y"),
        ("title: abc\r\n  def\r", "abc def"),
        ("title:\n  abc def\n  ghi", "abc def ghi"),
        ("title: \n  'abc: def\n  ghi'  # x", "abc: def ghi"),
        ("title:\n  abc # x", "abc"),
    ],
)
def test_a_folded_value_is_read_as_yaml_folds_it(lines, value):
    """A blank line in a folded value is a line break, and a comment ends a
    plain one: each value here is the one ``ruamel.yaml`` gave."""
    assert _read(lines) == {"title": value}


@pytest.mark.parametrize(
    ("lines", "line", "problem"),
    [
        ("status: pending\n title: abc", 3, "': '"),
        ("status: pending\n title:", 3, "': '"),
        ("status: pending\n  title:\tabc", 3, "': '"),
        ("title: a: b", 2, "': '"),
        ("title: abc:", 2, "': '"),
        ("list:\n- a: b", 3, "': '"),
        ("list: [a: b]", 2, "': '"),
        ("title: abc\n  def # x\n  ghi", 4, "after a comment"),
        ("title: abc\n  # x\n  ghi", 4, "after a comment"),
        ("title: abc # x\n  def", 3, "after a comment"),
        ("title: abc\n\tdef", 3, "indented with spaces"),
        ("title: abc\n- def", 3, "indented with spaces"),
        ("title: - abc", 2, "cannot start with"),
        ("title: -", 2, "cannot start with"),
        ("title: ? abc", 2, "cannot start with"),
        ("list:\n- - a", 3, "cannot start with"),
        ("list:\n- a\n  - b", 4, "indented alike"),
        ("list:\n  - a\n- b", 4, "indented alike"),
        ("list:\n-\n  - b", 4, "indented alike"),
        ("list:\n- &anchor a", 3, "anchor"),
        ("list:\n- [a]", 3, "list inside a list"),
        ("list:\n- {a: b}", 3, "flow map"),
        ("list:\n- 'a' b", 3, "unexpected text"),
        ("list: [a #b, c]", 2, "flow list"),
        ("list: [a, [b]]", 2, "flow list"),
        ("list: [a{b]", 2, "flow list"),
        ("list: [a, , b]", 2, "flow list"),
        ("list: [?a]", 2, "flow list"),
        ("null: a", 2, "null word"),
        ("True: a", 2, "null word"),
        ("12: a", 2, "key: value"),
        ("title: a\x85b", 2, "line break"),
        ("title: 'a\u2028 b'", 2, "line break"),
        ("title:\n  abc\n  def: ghi", 4, "nested map"),
        ("title: 'a\rb'", 2, "line break"),
        ("id: T-1\n# a\x85b", 3, "line break"),
    ],
)
def test_what_yaml_reads_differently_is_refused(lines, line, problem):
    """A line this reader would read differently from YAML is refused, never
    read as another value: ``ruamel.yaml`` raised an error or gave a map, a
    nested list or a folded line for each of these."""
    with pytest.raises(FrontmatterError) as error:
        _read(lines)

    assert f"x.md, line {line}:" in str(error.value)
    assert problem in str(error.value)


def test_a_null_list_item_reads_as_earlier_cli_versions_read_it():
    """``ruamel.yaml`` gave None for it and the CLI made the string ``None`` of that."""
    assert _read("depends-on:\n- null\n- ~\n-\n- # nothing\n- T-001\n- ''") == {
        "depends-on": ["None", "None", "None", "None", "T-001", ""]
    }
    assert _read("depends-on: [null, ~, NULL, T-001, 'null']") == {
        "depends-on": ["None", "None", "None", "T-001", "null"]
    }


@pytest.mark.parametrize("text", ["No frontmatter.\n", "---\nid: T-001\nno close\n"])
def test_a_file_without_both_fences_is_refused(text):
    with pytest.raises(FrontmatterError):
        frontmatter.parse(text, "x.md")


def _artifact_files() -> list[Path]:
    folders = (
        REPO_ROOT / "docs" / "ai-team",
        REPO_ROOT / "cli" / "src" / "ai_team" / "templates",
    )
    return sorted(
        path
        for folder in folders
        for path in folder.rglob("*.md")
        if path.read_text(encoding="utf-8").startswith("---")
    )


@pytest.mark.parametrize(
    "path", _artifact_files(), ids=lambda path: str(path.relative_to(REPO_ROOT))
)
def test_every_artifact_and_template_of_this_repository_is_inside_the_subset(path):
    """The reader gave ``ruamel.yaml``'s keys and values for each of these before
    ``ruamel.yaml`` was removed (CR-017); they must stay readable."""
    fields, _ = frontmatter.parse(path.read_text(encoding="utf-8"), str(path))

    assert fields["title"] and fields["status"] and fields["created"]
