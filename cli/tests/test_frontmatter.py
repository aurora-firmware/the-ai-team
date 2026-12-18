"""The frontmatter the CLI reads and writes (S-006 REQ-019)."""

from __future__ import annotations

from pathlib import Path

import pytest
from ruamel.yaml import YAML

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


@pytest.mark.parametrize("text", ["No frontmatter.\n", "---\nid: T-001\nno close\n"])
def test_a_file_without_both_fences_is_refused(text):
    with pytest.raises(FrontmatterError):
        frontmatter.parse(text, "x.md")


def _as_json_gave_it(value: object) -> object:
    if value is None:
        return None
    if isinstance(value, list):
        return [str(entry) for entry in value]
    return str(value)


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
def test_the_reader_gives_what_ruamel_gave_for_every_artifact_and_template(path):
    """Same keys, key order and values as ``ruamel.yaml`` gave ``--json``."""
    text = path.read_text(encoding="utf-8")
    old = YAML(typ="rt").load(text[3 : text.find("\n---", 3)])

    fields, _ = frontmatter.parse(text, str(path))

    assert list(fields.items()) == [
        (str(key), _as_json_gave_it(value)) for key, value in old.items()
    ]
