import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { test } from "node:test";
import { startModel } from "./support/model.ts";
import { setUpPi, startPi } from "./support/pi.ts";

test("pi loads the package and shows the main conversation in its status (AC-004.2)", async () => {
  const pi = await startPi({ model: await startModel() });

  const statuses = pi.events.filter(
    (event) => event.method === "setStatus" && event.statusKey === "ai-team",
  );
  assert.deepEqual(statuses.map((event) => event.statusText), ["main"]);
  const errors = pi.events.filter((event) => event.type === "extension_error");
  assert.deepEqual(errors, []);
  assert.equal(pi.errorOutput(), "");
});

// The tests below prove the test driver that every other test relies on.

test("the driver answers a run from the script, with a tool call and text", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.answer(
    { tool: "bash", arguments: { command: "echo from-the-shell" } },
    { text: "done" },
  );

  await pi.run("use the shell");

  const last = model.requests.map((request) => request.messages.at(-1));
  assert.equal(last.length, 2);
  assert.deepEqual(last[0], { role: "user", text: "use the shell" });
  assert.equal(last[1]?.role, "tool");
  assert.match(last[1]?.text ?? "", /from-the-shell/);
  assert.deepEqual(await pi.send({ type: "get_last_assistant_text" }), { text: "done" });
});

test("a held answer keeps the run open until it is released", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  const release = model.hold();

  await pi.prompt("wait");
  await model.waitForRequest((request) => request.messages.at(-1)?.text === "wait");
  await pi.send({ type: "get_state" });
  const from = pi.events.length;
  assert.ok(!pi.events.some((event) => event.type === "agent_settled"));
  release();

  assert.equal((await pi.waitForRunEnd(from)).aborted, false);
});

test("a held run can be interrupted", async () => {
  const model = await startModel();
  const pi = await startPi({ model });
  model.hold();

  await pi.prompt("wait");
  await model.waitForRequest((request) => request.messages.at(-1)?.text === "wait");
  await pi.interrupt();

  assert.equal((await pi.waitForRunEnd()).aborted, true);
});

test("a later start keeps the personal folder and offers only the models it names", async () => {
  const model = await startModel();
  const settings = { defaultModel: "second" };
  const first = await startPi({ model, models: ["main", "second"], settings });
  await first.run("in the first project");
  await first.stop();

  const { personalDir } = first;
  const second = await startPi({ model, models: ["main"], personalDir });
  assert.notEqual(second.project, first.project);
  await second.run("in the second project");
  const third = await second.restart();
  await third.run("after a restart");

  const used = model.requests.map((request) => request.model);
  assert.deepEqual(used, ["second", "main", "main"]);
  assert.equal(third.project, second.project);
});

test("the driver loads another package, sets the PATH and answers a dialog", async () => {
  const model = await startModel();
  const { personalDir, project } = await setUpPi({ model });
  const manifest = { type: "module", pi: { extensions: ["./ask.ts"] } };
  await writeFile(join(project, "package.json"), JSON.stringify(manifest));
  await writeFile(
    join(project, "ask.ts"),
    `export default (pi) => pi.registerCommand("ask", {
      handler: async (_arguments, ctx) => {
        const choice = await ctx.ui.select("Which one?", ["left", "right"]);
        ctx.ui.notify(choice + " " + process.env.PATH);
      },
    });`,
  );
  const path = "/only/this/folder";
  const pi = await startPi({ model, personalDir, project, packageDir: project, path });

  const asked = pi.prompt("/ask");
  const dialog = await pi.waitForEvent((event) => event.method === "select");
  assert.deepEqual(dialog.options, ["left", "right"]);
  pi.answerDialog(dialog, { value: "right" });
  await asked;

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  const [choice, seenPath] = String(notice.message).split(" ");
  assert.equal(choice, "right");
  assert.ok(seenPath?.split(":").includes(path), seenPath);
  assert.ok(!pi.events.some((event) => event.statusKey === "ai-team"));
});

test("a wait fails with pi's own message when pi cannot start", async () => {
  const model = await startModel();
  const { personalDir, project } = await setUpPi({ model });
  const manifest = { type: "module", pi: { extensions: ["./broken.ts"] } };
  await writeFile(join(project, "package.json"), JSON.stringify(manifest));
  await writeFile(join(project, "broken.ts"), `throw new Error("broken on purpose");`);

  const start = startPi({ model, personalDir, project, packageDir: project });

  await assert.rejects(start, /broken on purpose/);
});

test("pi and its folders are gone when a test ends", async (t) => {
  let folders: string[] = [];
  await t.test("a test that starts pi", async () => {
    const pi = await startPi({ model: await startModel() });
    await pi.run("hello");
    folders = [pi.personalDir, pi.project];
    assert.ok(folders.every((folder) => existsSync(folder)));
  });
  assert.equal(folders.length, 2);
  assert.ok(!folders.some((folder) => existsSync(folder)));
});
