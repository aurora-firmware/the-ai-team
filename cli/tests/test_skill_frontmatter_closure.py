"""Skill and agent frontmatter declares consistent skills and tools.

Agents get no `Skill` or `Agent` tool: a subagent runs only the skills
preloaded through its `skills:` field and cannot spawn other subagents.
"""

from __future__ import annotations

import re

import pytest

from tests.plugin_paths import AGENTS as AGENT_DIR
from tests.plugin_paths import SKILLS as SKILL_DIR
from tests.plugin_paths import skill_frontmatter

SKILLS = sorted(path.name for path in SKILL_DIR.iterdir() if path.is_dir())
AGENTS = sorted(path.stem for path in AGENT_DIR.glob("*.md"))
PLUGIN_PREFIX = "ai-team:"


def _field(frontmatter: str, key: str) -> str:
    match = re.search(rf"^{key}:[ \t]*(.*)$", frontmatter, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _allowed_tools(skill: str) -> list[str]:
    value = _field(skill_frontmatter(skill), "allowed-tools")
    return [tool.strip() for tool in value.split(",") if tool.strip()]


def _skill_dependencies(skill: str) -> set[str]:
    return {
        match.group(1)
        for tool in _allowed_tools(skill)
        if (match := re.fullmatch(r"Skill\(([a-z0-9-]+)\)", tool))
    }


def _agent_frontmatter(agent: str) -> str:
    text = (AGENT_DIR / f"{agent}.md").read_text(encoding="utf-8")
    match = re.match(r"---\n.*?\n---(?=\n)", text, re.DOTALL)
    if match is None:
        raise ValueError(f"{agent}.md has no leading frontmatter block")
    return match.group(0)


def _preloaded_names(agent: str) -> list[str]:
    return _field(_agent_frontmatter(agent), "skills").split()


def _preloaded_skills(agent: str) -> set[str]:
    return {name.removeprefix(PLUGIN_PREFIX) for name in _preloaded_names(agent)}


def test_sources_are_found():
    assert SKILLS
    assert AGENTS


@pytest.mark.parametrize("skill", SKILLS)
def test_skill_dependencies_name_existing_model_invocable_skills(skill: str):
    for dependency in _skill_dependencies(skill):
        assert dependency in SKILLS, f"{skill} declares missing Skill({dependency})"
        target = skill_frontmatter(dependency)
        assert _field(target, "disable-model-invocation") != "true", (
            f"{skill} declares Skill({dependency}), which disables model invocation"
        )


@pytest.mark.parametrize("agent", AGENTS)
def test_agent_preloads_skills_by_their_plugin_qualified_names(agent: str):
    """A bare name can resolve to another skill of that name, such as a built-in."""
    bare = [
        name for name in _preloaded_names(agent) if not name.startswith(PLUGIN_PREFIX)
    ]
    assert not bare, f"{agent} preloads {bare} without the {PLUGIN_PREFIX} prefix"


@pytest.mark.parametrize("agent", AGENTS)
def test_agent_preloads_existing_skills_closed_under_their_dependencies(agent: str):
    preloaded = _preloaded_skills(agent)

    assert preloaded <= set(SKILLS), preloaded - set(SKILLS)
    for skill in sorted(preloaded):
        missing = _skill_dependencies(skill) - preloaded
        assert not missing, f"{agent} preloads {skill} but not {sorted(missing)}"
