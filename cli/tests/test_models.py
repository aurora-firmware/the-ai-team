"""
Tests for T-003: ai_team.core.models — frontmatter dataclasses, parsers, and dumper.

Covers:
  AC-1: parse_artifact(path, "task") returns a Task with all fields populated from
        valid frontmatter.
  AC-2: dump_frontmatter(model, body) round-trips through the matching
        parse_* to an equal model.
  AC-3: Missing or invalid required field raises FrontmatterError naming
        the field and path.
  AC-4: YAML comments and key order are preserved across parse/dump cycles.
"""

from pathlib import Path

import pytest

from ai_team.core.models import (
    FrontmatterError,
    dump_frontmatter,
    new_artifact,
    parse_artifact,
)

# ---------------------------------------------------------------------------
# Fixtures: minimal valid frontmatter files for each artifact type
# ---------------------------------------------------------------------------


def write_file(tmp_path: Path, name: str, content: str) -> Path:
    """Write *content* to *tmp_path/name* and return the path."""
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


VALID_TASK_CONTENT = """\
---
id: "T-001"
title: "Add CLI scaffold"
status: pending
priority: high
assigned-role: developer
created: 2026-05-10
---

# Add CLI scaffold

Task body here.
"""

VALID_TASK_WITH_SPEC_CONTENT = """\
---
id: "T-002"
title: "Implement models"
status: in-progress
priority: medium
assigned-role: developer
created: 2026-05-10
spec: "ai-team-python-cli"
---

Body.
"""

VALID_BUG_CONTENT = """\
---
id: "B-001"
title: "Crash on empty input"
severity: high
status: open
created: 2026-05-10
---

# Crash on empty input
"""

VALID_BUG_WITH_TASK_CONTENT = """\
---
id: "B-002"
title: "Regression in parser"
severity: medium
status: in-progress
created: 2026-05-10
task: "T-003"
---

Body.
"""

VALID_SPEC_CONTENT = """\
---
title: "ai-team Python CLI"
version: "0.1"
status: approved
created: 2026-05-10
author: planner
---

# ai-team Python CLI
"""

VALID_ADR_CONTENT = """\
---
id: "ADR-001"
title: "Use ruamel.yaml for round-trip parsing"
status: accepted
created: 2026-05-10
---

# ADR-001: Use ruamel.yaml
"""

VALID_ADR_WITH_SUPERSEDES_CONTENT = """\
---
id: "ADR-002"
title: "Switch to pyyaml"
status: superseded
created: 2026-05-10
supersedes: "ADR-001"
---

Body.
"""

VALID_CHANGE_REQUEST_CONTENT = """\
---
id: "CR-001"
title: "Tighten task wording"
status: pending
created: 2026-05-28
---

# Tighten task wording
"""


# ---------------------------------------------------------------------------
# AC-1: parse_artifact returns a Task with all fields populated
# ---------------------------------------------------------------------------


def test_parse_task_returns_task_instance(tmp_path):
    """parse_artifact returns a Task dataclass instance."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    result = parse_artifact(path, "task")
    assert result.kind == "task"


def test_parse_task_populates_common_fields(tmp_path):
    """parse_artifact populates id, title, status, and created from frontmatter."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    result = parse_artifact(path, "task")
    assert result.id == "T-001"
    assert result.title == "Add CLI scaffold"
    assert result.status == "pending"
    assert result.created == "2026-05-10"


def test_parse_task_populates_type_specific_fields(tmp_path):
    """parse_artifact populates priority and assigned_role from frontmatter."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    result = parse_artifact(path, "task")
    assert result.priority == "high"
    assert result.assigned_role == "developer"


def test_parse_task_spec_is_none_when_absent(tmp_path):
    """parse_artifact sets spec to None when the frontmatter has no spec field."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    result = parse_artifact(path, "task")
    assert result.spec is None


def test_parse_task_populates_optional_spec_when_present(tmp_path):
    """parse_artifact populates spec when the frontmatter includes a spec field."""
    path = write_file(tmp_path, "T-002-task.md", VALID_TASK_WITH_SPEC_CONTENT)
    result = parse_artifact(path, "task")
    assert result.spec == "ai-team-python-cli"


def test_parse_bug_returns_bug_instance(tmp_path):
    """parse_artifact returns a Bug dataclass instance."""
    path = write_file(tmp_path, "B-001-bug.md", VALID_BUG_CONTENT)
    result = parse_artifact(path, "bug")
    assert result.kind == "bug"


def test_parse_bug_populates_all_fields(tmp_path):
    """parse_artifact populates id, title, severity, status, and created."""
    path = write_file(tmp_path, "B-001-bug.md", VALID_BUG_CONTENT)
    result = parse_artifact(path, "bug")
    assert result.id == "B-001"
    assert result.title == "Crash on empty input"
    assert result.severity == "high"
    assert result.status == "open"
    assert result.created == "2026-05-10"


def test_parse_bug_task_is_none_when_absent(tmp_path):
    """parse_artifact sets task to None when the frontmatter has no task field."""
    path = write_file(tmp_path, "B-001-bug.md", VALID_BUG_CONTENT)
    result = parse_artifact(path, "bug")
    assert result.task is None


def test_parse_bug_populates_optional_task_when_present(tmp_path):
    """parse_artifact populates task when the frontmatter includes a task field."""
    path = write_file(tmp_path, "B-002-bug.md", VALID_BUG_WITH_TASK_CONTENT)
    result = parse_artifact(path, "bug")
    assert result.task == "T-003"


def test_parse_spec_returns_spec_instance(tmp_path):
    """parse_artifact returns a Spec dataclass instance."""
    path = write_file(tmp_path, "ai-team-cli.md", VALID_SPEC_CONTENT)
    result = parse_artifact(path, "spec")
    assert result.kind == "spec"


def test_parse_spec_populates_all_fields(tmp_path):
    """parse_artifact populates title, version, status, created, and author."""
    path = write_file(tmp_path, "ai-team-cli.md", VALID_SPEC_CONTENT)
    result = parse_artifact(path, "spec")
    assert result.title == "ai-team Python CLI"
    assert result.version == "0.1"
    assert result.status == "approved"
    assert result.created == "2026-05-10"
    assert result.author == "planner"


def test_parse_adr_returns_adr_instance(tmp_path):
    """parse_artifact returns an Adr dataclass instance."""
    path = write_file(tmp_path, "ADR-001-use-ruamel.md", VALID_ADR_CONTENT)
    result = parse_artifact(path, "adr")
    assert result.kind == "adr"


def test_parse_adr_populates_all_fields(tmp_path):
    """parse_artifact populates id, title, status, and created."""
    path = write_file(tmp_path, "ADR-001.md", VALID_ADR_CONTENT)
    result = parse_artifact(path, "adr")
    assert result.id == "ADR-001"
    assert result.title == "Use ruamel.yaml for round-trip parsing"
    assert result.status == "accepted"
    assert result.created == "2026-05-10"


def test_parse_adr_supersedes_is_none_when_absent(tmp_path):
    """parse_artifact sets supersedes to None when frontmatter omits it."""
    path = write_file(tmp_path, "ADR-001.md", VALID_ADR_CONTENT)
    result = parse_artifact(path, "adr")
    assert result.supersedes is None


def test_parse_adr_populates_optional_supersedes_when_present(tmp_path):
    """parse_artifact populates supersedes when the frontmatter includes it."""
    path = write_file(tmp_path, "ADR-002.md", VALID_ADR_WITH_SUPERSEDES_CONTENT)
    result = parse_artifact(path, "adr")
    assert result.supersedes == "ADR-001"


def test_parse_change_request_returns_change_request_instance(tmp_path):
    """parse_artifact returns a ChangeRequest dataclass instance."""
    path = write_file(tmp_path, "CR-001-change.md", VALID_CHANGE_REQUEST_CONTENT)
    result = parse_artifact(path, "change-request")
    assert result.kind == "change-request"


def test_parse_change_request_populates_all_fields(tmp_path):
    """parse_artifact populates id, title, status, and created."""
    path = write_file(tmp_path, "CR-001-change.md", VALID_CHANGE_REQUEST_CONTENT)
    result = parse_artifact(path, "change-request")
    assert result.id == "CR-001"
    assert result.title == "Tighten task wording"
    assert result.status == "pending"
    assert result.created == "2026-05-28"


# ---------------------------------------------------------------------------
# AC-2: dump_frontmatter round-trips through parse_* to an equal model
# ---------------------------------------------------------------------------


def test_dump_frontmatter_task_round_trips(tmp_path):
    """dump_frontmatter output parses back to an equal Task model."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    original = parse_artifact(path, "task")
    dumped = dump_frontmatter(original, "Task body here.\n")

    # Write the dumped output and parse it again.
    roundtrip_path = write_file(tmp_path, "T-001-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "task")
    assert restored == original


def test_dump_frontmatter_task_with_spec_round_trips(tmp_path):
    """dump_frontmatter round-trips a Task that includes an optional spec field."""
    path = write_file(tmp_path, "T-002-task.md", VALID_TASK_WITH_SPEC_CONTENT)
    original = parse_artifact(path, "task")
    dumped = dump_frontmatter(original, "Body.\n")

    roundtrip_path = write_file(tmp_path, "T-002-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "task")
    assert restored == original


def test_dump_frontmatter_bug_round_trips(tmp_path):
    """dump_frontmatter output parses back to an equal Bug model."""
    path = write_file(tmp_path, "B-001-bug.md", VALID_BUG_CONTENT)
    original = parse_artifact(path, "bug")
    dumped = dump_frontmatter(original, "# Crash on empty input\n")

    roundtrip_path = write_file(tmp_path, "B-001-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "bug")
    assert restored == original


def test_dump_frontmatter_spec_round_trips(tmp_path):
    """dump_frontmatter output parses back to an equal Spec model."""
    path = write_file(tmp_path, "spec.md", VALID_SPEC_CONTENT)
    original = parse_artifact(path, "spec")
    dumped = dump_frontmatter(original, "# ai-team Python CLI\n")

    roundtrip_path = write_file(tmp_path, "spec-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "spec")
    assert restored == original


def test_dump_frontmatter_adr_round_trips(tmp_path):
    """dump_frontmatter output parses back to an equal Adr model."""
    path = write_file(tmp_path, "ADR-001.md", VALID_ADR_CONTENT)
    original = parse_artifact(path, "adr")
    dumped = dump_frontmatter(original, "# ADR-001: Use ruamel.yaml\n")

    roundtrip_path = write_file(tmp_path, "ADR-001-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "adr")
    assert restored == original


def test_dump_frontmatter_adr_with_supersedes_round_trips(tmp_path):
    """dump_frontmatter round-trips an Adr with optional supersedes."""
    path = write_file(tmp_path, "ADR-002.md", VALID_ADR_WITH_SUPERSEDES_CONTENT)
    original = parse_artifact(path, "adr")
    dumped = dump_frontmatter(original, "Body.\n")

    roundtrip_path = write_file(tmp_path, "ADR-002-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "adr")
    assert restored == original


def test_dump_frontmatter_change_request_round_trips(tmp_path):
    """dump_frontmatter output parses back to an equal ChangeRequest model."""
    path = write_file(tmp_path, "CR-001-change.md", VALID_CHANGE_REQUEST_CONTENT)
    original = parse_artifact(path, "change-request")
    dumped = dump_frontmatter(original, "# Tighten task wording\n")

    roundtrip_path = write_file(tmp_path, "CR-001-roundtrip.md", dumped)
    restored = parse_artifact(roundtrip_path, "change-request")
    assert restored == original


def test_dump_frontmatter_produces_yaml_fenced_output(tmp_path):
    """dump_frontmatter wraps the frontmatter block in --- fences."""
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    model = parse_artifact(path, "task")
    dumped = dump_frontmatter(model, "body\n")
    assert dumped.startswith("---\n")
    assert "\n---\n" in dumped


# ---------------------------------------------------------------------------
# AC-3: FrontmatterError raised on missing or invalid field
# ---------------------------------------------------------------------------


def test_frontmatter_error_raised_when_task_id_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the id field is absent."""
    content = """\
---
title: "Missing ID"
status: pending
priority: high
assigned-role: developer
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "task-no-id.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "task")
    assert "id" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_raised_when_task_title_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the title field is absent."""
    content = """\
---
id: "T-001"
status: pending
priority: high
assigned-role: developer
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "task-no-title.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "task")
    assert "title" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_raised_when_task_priority_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the priority field is absent."""
    content = """\
---
id: "T-001"
title: "A Task"
status: pending
assigned-role: developer
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "task-no-priority.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "task")
    assert "priority" in str(exc_info.value)


def test_frontmatter_error_raised_when_task_assigned_role_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the assigned-role field is absent."""
    content = """\
---
id: "T-001"
title: "A Task"
status: pending
priority: high
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "task-no-role.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "task")
    assert "assigned-role" in str(exc_info.value)


def test_frontmatter_error_raised_when_bug_severity_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the severity field is absent."""
    content = """\
---
id: "B-001"
title: "A Bug"
status: open
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "bug-no-severity.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "bug")
    assert "severity" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_raised_when_spec_author_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the author field is absent."""
    content = """\
---
title: "A Spec"
version: "0.1"
status: draft
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "spec-no-author.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "spec")
    assert "author" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_raised_when_adr_id_missing(tmp_path):
    """parse_artifact raises FrontmatterError when the id field is absent."""
    content = """\
---
title: "A Decision"
status: proposed
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "adr-no-id.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "adr")
    assert "id" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_raised_when_change_request_status_missing(tmp_path):
    """parse_artifact raises FrontmatterError when status is absent."""
    content = """\
---
id: "CR-001"
title: "Missing status"
created: 2026-05-28
---
Body.
"""
    path = write_file(tmp_path, "change-request-no-status.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "change-request")
    assert "status" in str(exc_info.value)
    assert str(path) in str(exc_info.value)


def test_frontmatter_error_message_names_field_and_path(tmp_path):
    """FrontmatterError message names both the missing field and the file path."""
    content = """\
---
title: "Missing Status"
version: "0.1"
created: 2026-05-10
author: planner
---
Body.
"""
    path = write_file(tmp_path, "spec-no-status.md", content)
    with pytest.raises(FrontmatterError) as exc_info:
        parse_artifact(path, "spec")
    error_msg = str(exc_info.value)
    assert "status" in error_msg
    assert str(path) in error_msg


def test_frontmatter_error_raised_when_no_frontmatter_block(tmp_path):
    """parse_artifact raises FrontmatterError when YAML frontmatter is missing."""
    content = "Just a plain markdown file with no frontmatter.\n"
    path = write_file(tmp_path, "no-frontmatter.md", content)
    with pytest.raises(FrontmatterError):
        parse_artifact(path, "task")


# ---------------------------------------------------------------------------
# AC-4: YAML comments and key order preserved across parse/dump cycles
# ---------------------------------------------------------------------------


def test_dump_frontmatter_preserves_key_order(tmp_path):
    """
    dump_frontmatter preserves the insertion order of keys so that
    parse → dump → parse produces frontmatter with the same key sequence.
    """
    # This content has keys in a specific order; verify the dumped output
    # respects that order rather than alphabetising them.
    content = """\
---
id: "T-001"
title: "Order Test"
status: pending
priority: high
assigned-role: developer
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "T-001-order.md", content)
    model = parse_artifact(path, "task")
    dumped = dump_frontmatter(model, "Body.\n")

    # Extract the frontmatter section from the dumped output.
    fm_block = dumped.split("---")[1]
    keys_in_order = [
        line.split(":")[0].strip() for line in fm_block.splitlines() if ":" in line
    ]
    expected_order = ["id", "title", "status", "priority", "assigned-role", "created"]
    assert keys_in_order == expected_order


def test_dump_frontmatter_task_optional_field_omitted_when_none(tmp_path):
    """
    dump_frontmatter does not emit the optional 'spec' key when it is None,
    so the round-tripped file stays clean.
    """
    path = write_file(tmp_path, "T-001-task.md", VALID_TASK_CONTENT)
    model = parse_artifact(path, "task")
    assert model.spec is None
    dumped = dump_frontmatter(model, "Task body here.\n")
    assert "spec:" not in dumped


def test_dump_frontmatter_adr_optional_field_omitted_when_none(tmp_path):
    """
    dump_frontmatter does not emit the optional 'supersedes' key when it is None.
    """
    path = write_file(tmp_path, "ADR-001.md", VALID_ADR_CONTENT)
    model = parse_artifact(path, "adr")
    assert model.supersedes is None
    dumped = dump_frontmatter(model, "# ADR-001: Use ruamel.yaml\n")
    assert "supersedes:" not in dumped


def test_dump_frontmatter_task_optional_field_present_when_set(tmp_path):
    """
    dump_frontmatter includes the optional 'spec' key when it is not None,
    so the round-tripped file contains the field.
    """
    path = write_file(tmp_path, "T-002-task.md", VALID_TASK_WITH_SPEC_CONTENT)
    model = parse_artifact(path, "task")
    dumped = dump_frontmatter(model, "Body.\n")
    assert "spec:" in dumped


def test_dump_frontmatter_spec_optional_id_present_when_set(tmp_path):
    """
    dump_frontmatter emits the optional 'id' key for a hand-built Spec, so a
    spec model carrying an S-NNN identifier survives serialisation even when
    it did not come from parse_artifact (and therefore has no source map).
    """
    model = new_artifact(
        "spec",
        title="ai-team Python CLI",
        version="0.1",
        status="approved",
        created="2026-05-10",
        author="planner",
        id="S-002",
    )
    dumped = dump_frontmatter(model, "# ai-team Python CLI\n")
    assert "id: S-002" in dumped

    roundtrip_path = write_file(tmp_path, "S-002-spec.md", dumped)
    assert parse_artifact(roundtrip_path, "spec").id == "S-002"


def test_dump_frontmatter_spec_optional_id_omitted_when_none(tmp_path):
    """
    dump_frontmatter does not emit the optional 'id' key for a legacy spec
    whose frontmatter never carried one.
    """
    path = write_file(tmp_path, "spec.md", VALID_SPEC_CONTENT)
    model = parse_artifact(path, "spec")
    assert model.id is None
    dumped = dump_frontmatter(model, "# ai-team Python CLI\n")
    assert "id:" not in dumped


def test_dump_frontmatter_preserves_inline_comments(tmp_path):
    """
    dump_frontmatter preserves inline YAML comments from the original file
    so that comments survive a parse -> dump cycle.
    """
    content = """\
---
id: "T-010"
title: "Comment Test"
status: pending  # workflow state
priority: high
assigned-role: developer
created: 2026-05-10
---
Body.
"""
    path = write_file(tmp_path, "T-010-comment.md", content)
    model = parse_artifact(path, "task")
    dumped = dump_frontmatter(model, "Body.\n")
    assert "# workflow state" in dumped


def test_dump_frontmatter_preserves_change_request_key_order(tmp_path):
    """dump_frontmatter preserves key order for change-request artifacts."""
    path = write_file(tmp_path, "CR-001-change.md", VALID_CHANGE_REQUEST_CONTENT)
    model = parse_artifact(path, "change-request")
    dumped = dump_frontmatter(model, "# Tighten task wording\n")

    fm_block = dumped.split("---")[1]
    keys_in_order = [
        line.split(":")[0].strip() for line in fm_block.splitlines() if ":" in line
    ]
    expected_order = ["id", "title", "status", "created"]
    assert keys_in_order == expected_order


# ---------------------------------------------------------------------------
# B-004 regression: parse_artifact must accept legacy artifacts without 'created'
# ---------------------------------------------------------------------------


def test_parse_bug_accepts_missing_created(tmp_path):
    """parse_artifact does not raise FrontmatterError when 'created' is absent.

    Legacy resolved-bug artifacts (e.g. B-001) were written before 'created'
    became a field requirement. parse_artifact must return a Bug whose 'created' is
    None rather than aborting with a FrontmatterError.
    """
    content = """\
---
id: "B-001"
title: "Legacy resolved bug"
severity: medium
status: resolved
---

# Legacy resolved bug
"""
    path = write_file(tmp_path, "B-001-legacy.md", content)
    bug = parse_artifact(path, "bug")
    assert bug.kind == "bug"
    assert bug.created is None
    assert bug.id == "B-001"
    assert bug.title == "Legacy resolved bug"
    assert bug.severity == "medium"
    assert bug.status == "resolved"


# ---------------------------------------------------------------------------
# B-024: long frontmatter scalars are written on one line, without trailing
# whitespace, instead of being folded at ruamel's default width of 80.
# ---------------------------------------------------------------------------

LONG_BUG_TITLE = (
    "Frontmatter titles longer than the default YAML width must stay on one line "
    "for grep and whitespace linters to read them whole"
)


def _frontmatter_lines(text: str) -> list[str]:
    """Return the lines between the opening and closing ``---`` fences of *text*."""
    lines = text.split("\n")
    closing_index = lines.index("---", 1)
    return lines[1:closing_index]


def test_dump_frontmatter_keeps_long_title_on_one_line(tmp_path):
    """A title longer than 80 characters is written on a single title: line."""
    model = new_artifact(
        "bug", id="B-100", title=LONG_BUG_TITLE, severity="low", status="open"
    )

    dumped = dump_frontmatter(model, "# Body\n")

    assert f"title: {LONG_BUG_TITLE}\n" in dumped


def test_dump_frontmatter_leaves_no_frontmatter_line_ending_in_whitespace(tmp_path):
    """No frontmatter line ends in a space, so editors and linters stay quiet."""
    model = new_artifact(
        "bug", id="B-100", title=LONG_BUG_TITLE, severity="low", status="open"
    )

    dumped = dump_frontmatter(model, "# Body\n")

    trailing = [line for line in _frontmatter_lines(dumped) if line != line.rstrip()]
    assert trailing == []


def test_dump_frontmatter_long_title_round_trips_and_is_stable(tmp_path):
    """A long title parses back unchanged, and dumping the result again is identical."""
    model = new_artifact(
        "bug", id="B-100", title=LONG_BUG_TITLE, severity="low", status="open"
    )
    first_dump = dump_frontmatter(model, "# Body\n")

    roundtrip_path = write_file(tmp_path, "B-100-roundtrip.md", first_dump)
    restored = parse_artifact(roundtrip_path, "bug")
    second_dump = dump_frontmatter(restored, "# Body\n")

    assert restored.title == LONG_BUG_TITLE
    assert second_dump == first_dump
