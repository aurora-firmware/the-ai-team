import assert from "node:assert/strict";
import { test } from "node:test";
import { dirname } from "node:path";
import { fillArguments, readRole, readSkills, skillMessage } from "../plugin.ts";

test("arguments replace the place the text gives them", () => {
  assert.equal(fillArguments("Argument: `$ARGUMENTS`\nGo.", "a title"), "Argument: `a title`\nGo.");
});

test("every place for arguments is replaced", () => {
  assert.equal(fillArguments("$ARGUMENTS and $ARGUMENTS", "x"), "x and x");
});

test("arguments follow the text when it has no place for them", () => {
  assert.equal(fillArguments("The skill text.", "a title"), "The skill text.\n\na title");
});

test("no arguments leave an empty place", () => {
  assert.equal(fillArguments("Argument: `$ARGUMENTS`", ""), "Argument: ``");
});

test("no arguments add nothing to a text without a place for them", () => {
  assert.equal(fillArguments("The skill text.", ""), "The skill text.");
});

test("characters special in a replacement are kept as typed", () => {
  const typed = "cost $& then $1 and $$ and $` and $'";
  assert.equal(fillArguments("Argument: $ARGUMENTS", typed), `Argument: ${typed}`);
  assert.equal(fillArguments("No place.", typed), `No place.\n\n${typed}`);
});

test("a skill command's text gives the skill's folder and names no variable (REQ-003)", () => {
  const skill = readSkills().find(({ name }) => name === "new-bug");
  assert.ok(skill);

  const message = skillMessage(skill, "a title");

  assert.ok(message.includes(`The folder of this skill is ${dirname(skill.file)}.`));
  assert.ok(!message.includes("CLAUDE_SKILL_DIR"));
});

test("a role's preloaded skills give each skill's folder and name no variable (REQ-004)", () => {
  const { instructions } = readRole("developer");

  const skill = readSkills().find(({ name }) => name === "tdd");
  assert.ok(skill);
  assert.ok(instructions.includes(`The folder of this skill is ${dirname(skill.file)}.`));
  assert.ok(!instructions.includes("CLAUDE_SKILL_DIR"));
});
