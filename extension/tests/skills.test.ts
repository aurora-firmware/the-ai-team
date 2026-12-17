import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { startModel, type ModelRequest } from "./support/model.ts";
import { startPi } from "./support/pi.ts";

const SKILLS = join(import.meta.dirname, "../../plugin/skills");
const NOT_OFFERED = ["board", "changes"];

function skillFiles(): { name: string; text: string }[] {
  return readdirSync(SKILLS)
    .filter((name) => !NOT_OFFERED.includes(name))
    .map((name) => ({ name, text: readFileSync(join(SKILLS, name, "SKILL.md"), "utf8") }));
}

function isUserInvocable(text: string): boolean {
  return !/^user-invocable: false$/m.test(text.split(/^---$/m)[1] ?? "");
}

function systemText(request: ModelRequest): string {
  return request.messages.filter((message) => message.role === "system").map((m) => m.text).join("\n");
}

test("a skill command sends the skill's text with the arguments in place (AC-003.1)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  const skill = skillFiles().find(({ name }) => name === "new-bug");
  assert.ok(skill);
  const body = skill.text.split(/^---$/m).slice(2).join("---");

  await pi.run("/ai-team:new-bug The list is empty");

  const sent = model.requests.at(-1)?.messages.at(-1);
  assert.equal(sent?.role, "user");
  assert.ok(sent.text.includes(body.replaceAll("$ARGUMENTS", "The list is empty").trim()));
  assert.ok(!sent.text.includes("$ARGUMENTS"));
  assert.ok(!sent.text.startsWith("---"));
  assert.ok(sent.text.includes(join(SKILLS, "new-bug")));
});

test("the commands are the user-invocable skills, without board and changes (AC-003.2)", async () => {
  const pi = await startPi({ model: await startModel() });
  const expected = skillFiles()
    .filter(({ text }) => isUserInvocable(text))
    .map(({ name }) => `ai-team:${name}`)
    .sort();

  const data = await pi.send({ type: "get_commands" });

  assert.ok(typeof data === "object" && data !== null && "commands" in data);
  assert.ok(Array.isArray(data.commands));
  const offered = data.commands
    .map((command: unknown) =>
      typeof command === "object" && command !== null && "name" in command ? String(command.name) : "",
    )
    .filter((name: string) => name.startsWith("ai-team:"))
    .sort();
  assert.deepEqual(offered, expected);
  assert.ok(expected.length > 0);
});

test("the agent is told every skill but board and changes, with description and file (AC-003.2)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });

  await pi.run("hello");

  const request = model.requests.at(-1);
  assert.ok(request);
  const system = systemText(request);
  const section = /<ai-team-skills>([^]*?)<\/ai-team-skills>/.exec(system)?.[1] ?? "";
  assert.notEqual(section, "");
  for (const { name, text } of skillFiles()) {
    const description = /^description: (.*)$/m.exec(text)?.[1] ?? "";
    assert.ok(section.includes(`ai-team:${name}`), name);
    assert.ok(section.includes(description), `${name} description`);
    assert.ok(section.includes(join(SKILLS, name, "SKILL.md")), `${name} file`);
  }
  for (const name of NOT_OFFERED) {
    assert.ok(!section.includes(`ai-team:${name}`), name);
  }
  assert.match(section, /with or without `ai-team:`/);
});
