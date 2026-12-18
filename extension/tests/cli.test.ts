import assert from "node:assert/strict";
import { test } from "node:test";
import { chmod, mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { failureMessage, isInGitRepository, isOnPath, limitOutput } from "../cli.ts";
import {
  bareRepository,
  emptyFolder,
  fixtureProject,
  gitStatus,
  pathWith,
  pluginVersion,
  runCheckoutCli,
  standInUvx,
  usersAiTeam,
} from "./support/cli.ts";
import { isRecord, startModel, type StandInModel } from "./support/model.ts";
import { startPi, type PiEvent } from "./support/pi.ts";

/** The text of the tool result that answered the model's latest call. */
function lastToolResult(model: StandInModel): string {
  const message = model.requests.at(-1)?.messages.at(-1);
  assert.equal(message?.role, "tool");
  return message.text;
}

function warnings(events: readonly PiEvent[]): string[] {
  return events
    .filter((event) => event.method === "notify" && event.notifyType === "warning")
    .map((event) => String(event.message));
}

function setupNotices(events: readonly PiEvent[]): PiEvent[] {
  return events.filter(
    (event) => event.method === "notify" && String(event.message).includes("/ai-team:setup"),
  );
}

test("a repository with no ai-team project shows one notice naming setup, kept out of the conversation and the tree (AC-024.1)", async () => {
  const model = await startModel();
  const project = await bareRepository();
  const pi = await startPi({ model, project, path: pathWith(await standInUvx("release")) });

  await pi.send({ type: "new_session" });
  await pi.run("hello there");

  const shown = setupNotices(pi.events);
  assert.equal(shown.length, 1);
  assert.equal(shown[0].notifyType, "info");
  const sent = model.requests.at(-1)?.messages.filter((message) => message.role === "user");
  assert.deepEqual(sent?.map((message) => message.text), ["hello there"]);
  assert.ok(model.requests.every((request) => !JSON.stringify(request).includes("/ai-team:setup")));
  assert.equal(gitStatus(project), "");
});

test("a project, a folder in one and a folder outside a repository show no setup notice (AC-024.2)", async () => {
  const project = await fixtureProject();
  const inside = join(project, "src", "deep");
  await mkdir(inside, { recursive: true });
  const outside = await emptyFolder();
  const path = pathWith(await standInUvx("release"));

  for (const folder of [project, inside, outside]) {
    const pi = await startPi({ model: await startModel(), project: folder, path });
    await pi.run("first message");
    assert.deepEqual(setupNotices(pi.events), [], folder);
  }
});

test("a .git that is a file, as in a worktree, counts as a repository (AC-024.1)", async () => {
  const folder = await emptyFolder();
  await writeFile(join(folder, ".git"), "gitdir: /elsewhere\n");
  const below = join(folder, "a", "b");
  await mkdir(below, { recursive: true });

  assert.equal(isInGitRepository(below), true);
  assert.equal(isInGitRepository(await emptyFolder()), false);
});

test("a task made through the tool is in the project's tracker and shows as the CLI shows it (AC-012.1)", async () => {
  const model = await startModel();
  const project = await fixtureProject();
  const path = pathWith(await standInUvx("checkout"));
  const pi = await startPi({ model, project, path });
  model.answer({ tool: "ai_team", arguments: { args: ["task", "new", "Walk the dog", "--json"] } }, { text: "made" });

  await pi.run("make a task");
  const made: unknown = JSON.parse(lastToolResult(model));
  assert.ok(isRecord(made) && typeof made.id === "string");
  model.answer({ tool: "ai_team", arguments: { args: ["show", made.id, "--json"] } }, { text: "shown" });
  await pi.run("show it");

  const direct = await runCheckoutCli(project, ["show", made.id, "--json"]);
  assert.deepEqual(JSON.parse(lastToolResult(model)), JSON.parse(direct));
  const listed: unknown = JSON.parse(await runCheckoutCli(project, ["list", "tasks", "--json"]));
  assert.ok(JSON.stringify(listed).includes(made.id));
});

test("the tool works in the folder of the session, also after a session of another project is resumed (AC-012.1)", async () => {
  const model = await startModel();
  const path = pathWith(await standInUvx("checkout"));
  const other = await fixtureProject();
  const first = await startPi({ model, project: other, path });
  await first.run("start a session here");
  const state = await first.send({ type: "get_state" });
  assert.ok(isRecord(state) && typeof state.sessionFile === "string");
  await first.stop();
  const started = await fixtureProject();
  const pi = await startPi({ model, project: started, path, personalDir: first.personalDir });
  await pi.send({ type: "switch_session", sessionPath: state.sessionFile });
  model.answer({ tool: "ai_team", arguments: { args: ["task", "new", "Feed the cat", "--json"] } }, { text: "made" });

  await pi.run("make a task");

  const made: unknown = JSON.parse(lastToolResult(model));
  assert.ok(isRecord(made) && typeof made.id === "string");
  assert.ok(JSON.stringify(JSON.parse(await runCheckoutCli(other, ["list", "tasks", "--json"]))).includes(made.id));
  assert.ok(!JSON.stringify(JSON.parse(await runCheckoutCli(started, ["list", "tasks", "--json"]))).includes(made.id));
});

test("a project without [tracker] dir fails the tool call with the CLI's message (AC-012.2)", async () => {
  const model = await startModel();
  const project = await fixtureProject({
    projectDir: "docs/ai-team",
    integrationBranch: "dev",
    releaseBranch: "main",
  });
  const path = pathWith(await standInUvx("checkout"));
  const pi = await startPi({ model, project, path });
  model.answer({ tool: "ai_team", arguments: { args: ["list", "tasks"] } }, { text: "failed" });

  const from = pi.events.length;
  await pi.run("list the tasks");

  const end = pi.events.slice(from).find(
    (event) => event.type === "tool_execution_end" && event.toolName === "ai_team",
  );
  assert.equal(end?.isError, true);
  assert.match(lastToolResult(model), /\[tracker\] dir/);
});

test("the release of plugin.json runs for --version in the shell tool and in the tool (AC-013.1)", async () => {
  const model = await startModel();
  const version = await pluginVersion();
  const path = pathWith(await usersAiTeam(), await standInUvx("release"));
  const pi = await startPi({ model, project: await fixtureProject(), path });
  const release = new RegExp(`/download/${version.replaceAll(".", "\\.")}/`);

  model.answer({ tool: "bash", arguments: { command: "ai-team --version" } }, { text: "shell" });
  await pi.run("in the shell");
  const fromShell = lastToolResult(model);
  model.answer({ tool: "ai_team", arguments: { args: ["--version"] } }, { text: "tool" });
  await pi.run("with the tool");
  const fromTool = lastToolResult(model);

  assert.match(fromShell, release);
  assert.match(fromTool, release);
  assert.ok(!fromShell.includes("the-users-own-ai-team"));
});

test("the arguments reach the command as they are, with no shell between (AC-013.1)", async () => {
  const model = await startModel();
  const path = pathWith(await standInUvx("release"));
  const pi = await startPi({ model, project: await fixtureProject(), path });
  model.answer({ tool: "ai_team", arguments: { args: ["$(echo injected)", "a b"] } }, { text: "done" });

  await pi.run("odd arguments");

  assert.deepEqual(lastToolResult(model).split("\n").slice(1, 3), ["$(echo injected)", "a b"]);
});

test("a session in a project with no uv on the PATH tells the product owner uv is needed (AC-013.2)", async () => {
  const pi = await startPi({
    model: await startModel(),
    project: await fixtureProject(),
    path: await emptyFolder(),
  });

  const shown = warnings(pi.events);

  assert.equal(shown.length, 1);
  assert.match(shown[0], /uv/);
});

test("a session with uv on the PATH shows no warning (AC-013.2)", async () => {
  const pi = await startPi({
    model: await startModel(),
    project: await fixtureProject(),
    path: pathWith(await standInUvx("release")),
  });

  assert.deepEqual(warnings(pi.events), []);
});

test("a session outside an ai-team project shows no warning without uv (AC-013.2)", async () => {
  const pi = await startPi({
    model: await startModel(),
    project: await emptyFolder(),
    path: await emptyFolder(),
  });

  assert.deepEqual(warnings(pi.events), []);
});

test("output over pi's limit is cut with a line that says so (AC-013.1)", () => {
  const long = Array.from({ length: 100_000 }, (_, index) => `line ${index}`).join("\n");

  const shown = limitOutput(long);

  assert.ok(shown.length < long.length);
  assert.match(shown, /Output cut/);
  assert.equal(limitOutput("short\n"), "short\n");
});

test("only an executable file counts as a program on the PATH (AC-013.2)", async () => {
  const folder = await emptyFolder();
  await mkdir(join(folder, "a-directory"));
  await writeFile(join(folder, "not-executable"), "#!/bin/sh\n");
  await writeFile(join(folder, "runnable"), "#!/bin/sh\n");
  await chmod(join(folder, "runnable"), 0o755);

  assert.equal(isOnPath("runnable", folder), true);
  assert.equal(isOnPath("not-executable", folder), false);
  assert.equal(isOnPath("a-directory", folder), false);
  assert.equal(isOnPath("missing", folder), false);
});

test("a command ended by a signal fails with the signal named (AC-013.1)", () => {
  const message = failureMessage({ code: null, signal: "SIGTERM", stdout: "partial", stderr: "oops" });

  assert.match(message, /SIGTERM/);
  assert.match(message, /partial/);
  assert.match(message, /oops/);
  assert.doesNotMatch(message, /null/);
  assert.match(failureMessage({ code: 2, signal: null, stdout: "", stderr: "bad" }), /exit(ed)? (with )?(code )?2/);
});
