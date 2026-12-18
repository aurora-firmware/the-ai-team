"""The slug in an artifact's file name (CR-017)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_team.core.slug import slugify
from tests.cli_runner import CliRunner
from tests.project_fixtures import make_project


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        # python-slugify 8.0.4 gave each of these slugs.
        ("Add CLI scaffold", "add-cli-scaffold"),
        (
            "Fix: the login flow (tokens & sessions)",
            "fix-the-login-flow-tokens-sessions",
        ),
        ("R&D: 100% done", "r-d-100-done"),
        ("1,000,000 users, 2 admins", "1000000-users-2-admins"),
        ("v1.2.3-rc.1", "v1-2-3-rc-1"),
        ("snake_case and CamelCase", "snake-case-and-camelcase"),
        ("  --surrounded--  ", "surrounded"),
        ("it's the user's choice", "it-s-the-user-s-choice"),
        ("AT&amp;T &lt;b&gt;bold&lt;/b&gt;", "at-t-b-bold-b"),
        ("Tom &#38; Jerry &#x26; co", "tom-jerry-co"),
        ("caf&eacute; menu", "cafe-menu"),
        ("quote &#39;x&#39; here", "quote-x-here"),
        ("Ünïcödé Tïtle", "unicode-title"),
        ("naïve café", "naive-cafe"),
        ("Crème brûlée à la carte", "creme-brulee-a-la-carte"),
        ("Señor Nuñez", "senor-nunez"),
        ("Žluťoučký kůň", "zlutoucky-kun"),
        ("A/B test #22: [draft] {v2}", "a-b-test-22-draft-v2"),
        ("issue-22 add a command", "issue-22-add-a-command"),
        ("100%", "100"),
        ("a  b\tc\nd", "a-b-c-d"),
        ("T-012", "t-012"),
        ("E = mc^2", "e-mc-2"),
        ('tabs\tand "quotes"', "tabs-and-quotes"),
    ],
)
def test_a_title_gives_the_slug_python_slugify_gave(title, slug):
    assert slugify(title, "task") == slug


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Straße", "strae"),
        ("Über-größe", "uber-groe"),
        ("æther øl œuvre", "ther-l-uvre"),
        ("Łódź", "odz"),
        ("日本語 notes", "notes"),
    ],
)
def test_a_letter_with_no_accent_to_drop_and_another_script_are_dropped(title, slug):
    assert slugify(title, "task") == slug


@pytest.mark.parametrize("title", ["", "!!!", "   ", "日本語", "&amp;", "'"])
def test_a_title_that_leaves_no_slug_gets_the_fallback(title):
    assert slugify(title, "change-request") == "change-request"


@pytest.mark.parametrize(
    ("args", "name"),
    [
        (["task", "new", "!!!"], "T-001-task.md"),
        (["bug", "new", "!!!"], "B-001-bug.md"),
        (["change-request", "new", "!!!"], "CR-001-change-request.md"),
        (["spec", "new", "!!!"], "S-001-spec.md"),
        (["adr", "new", "!!!"], "ADR-001-adr.md"),
    ],
)
def test_new_names_the_file_by_its_kind_when_the_title_leaves_no_slug(
    monkeypatch, tmp_path, args, name
):
    from ai_team.cli import main

    make_project(tmp_path)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, [*args, "--json"])

    assert result.exit_code == 0, result.output
    created = json.loads(result.stdout)
    assert Path(created["path"]).name == name
    assert created["title"] == "!!!"
    assert json.loads(CliRunner().invoke(main, ["validate", "--json"]).stdout) == []
