import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { listFolder, plainLines, PREVIEW_LIMIT_BYTES, previewOf, textOf } from "../browse.ts";
import { nowRows } from "../now.ts";
import { bareRepository, fixtureProject, pathWith, runCheckoutCli, standInUvx } from "./support/cli.ts";
import { type Answer, conversation, startModel } from "./support/model.ts";
import { atTestEnd, startPi } from "./support/pi.ts";
import { standIn } from "./support/stand_in.ts";
import { type PiScreen, startPiScreen } from "./support/terminal.ts";

const OPENER = process.platform === "darwin" ? "open" : "xdg-open";
const TITLE = "ai-team board";
const LAST_LINE = "The last line of the report.";
const README = [
  "# Pond report",
  "",
  "| Frog | Count |",
  "|------|-------|",
  "| green | 12 |",
  "",
  ...Array.from({ length: 80 }, (_, index) => `Paragraph ${index + 1} of the pond report.\n`),
  LAST_LINE,
].join("\n");
const PACKAGE = '{\n  "name": "pond",\n  "private": true\n}\n';
/** The first bytes of a PNG image, which hold NUL bytes. */
const PNG = Uint8Array.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d]);

const freshDeveloper = (text: string): Answer => ({
  tool: "ai_team_session",
  arguments: { operation: "fresh", role: "developer", tier: "standard", text },
});

/** An ai-team project with a few files, whose tracker git ignores. */
async function pondProject(): Promise<string> {
  const project = await fixtureProject();
  await writeFile(join(project, ".gitignore"), ".ai-team/tracker/\n");
  await mkdir(join(project, "docs/ai-team/specs"), { recursive: true });
  await writeFile(join(project, "docs/guide.md"), "# Guide\n");
  await writeFile(join(project, "README.md"), README);
  await writeFile(join(project, "package.json"), PACKAGE);
  return project;
}

/** A pending task T-001 of the spec S-001 and the plan CR-001. */
async function planPond(project: string): Promise<void> {
  await runCheckoutCli(project, ["spec", "new", "The pond"]);
  await runCheckoutCli(project, ["change-request", "new", "A deeper pond"]);
  await runCheckoutCli(project, ["task", "new", "Dig the pond", "--spec", "S-001", "--plan", "CR-001"]);
}

/** pi on a screen, in the project, with the CLI of this checkout. */
async function startInProject(project: string, options: { env?: Record<string, string>; folders?: string[] } = {}, size = {}) {
  const model = await startModel();
  const path = pathWith(...(options.folders ?? []), await standInUvx("checkout"));
  const screen = await startPiScreen({ model, project, path, ...(options.env && { env: options.env }) }, size);
  return { model, screen };
}

const isOpen = (screen: PiScreen) => screen.visible().includes(TITLE);

async function openBoard(screen: PiScreen): Promise<void> {
  screen.press("Left");
  await screen.waitUntil(() => isOpen(screen) && !screen.visible().includes("Reading the tracker"));
}

/** Selects Files and moves down to the entry, which must be below the selection. */
async function selectFile(screen: PiScreen, name: string): Promise<void> {
  if (!screen.visible().includes("▸ Files")) {
    screen.press("Tab");
    await screen.waitUntil(() => screen.visible().includes("▸ Files"));
  }
  while (!screen.visible().includes(`> ${name}`)) {
    const before = screen.visible();
    screen.press("Down");
    await screen.waitUntil(() => screen.visible() !== before);
  }
}

/** The lines of Now that are under its heading. */
function nowLines(screen: PiScreen): string[] {
  const lines = screen.visible().split("\n").map((line) => line.split("│")[0]?.trim() ?? "");
  const from = lines.findIndex((line) => line.endsWith("Now"));
  const to = lines.findIndex((line) => line.includes("Files  "));
  return lines.slice(from + 1, to).filter((line) => line !== "");
}

test("a file with a NUL byte or that is not UTF-8 is not text (REQ-028)", () => {
  assert.equal(textOf(new TextEncoder().encode("Le héron.\n")), "Le héron.\n");
  assert.equal(textOf(PNG), undefined);
  assert.equal(textOf(Uint8Array.from([0x66, 0xff, 0x67])), undefined);
  assert.equal(textOf(new Uint8Array()), "");
});

test("a file of 1,048,576 bytes is previewed and one byte more is not (REQ-028)", async () => {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-preview-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  await writeFile(join(folder, "limit.txt"), "a".repeat(PREVIEW_LIMIT_BYTES));
  await writeFile(join(folder, "over.txt"), "a".repeat(PREVIEW_LIMIT_BYTES + 1));
  await writeFile(join(folder, "notes.MD"), "# Notes\n");

  assert.equal(previewOf(join(folder, "limit.txt")).kind, "text");
  assert.deepEqual(previewOf(join(folder, "over.txt")), {
    kind: "reason",
    message: "This file is larger than 1 MB, so it is not previewed.",
  });
  assert.deepEqual(previewOf(join(folder, "notes.MD")), { kind: "markdown", text: "# Notes\n" });
  assert.equal(previewOf(join(folder, "missing.txt")).kind, "reason");
});

test("plain text keeps its lines, and holds nothing the terminal would act on (REQ-028)", () => {
  assert.deepEqual(plainLines("one\r\n\ttwo\n\nfour\n"), ["one", "    two", "", "four"]);
  assert.deepEqual(plainLines("red \x1b[31m bell \x07"), ["red \ufffd[31m bell \ufffd"]);
});

test("Now lists each task with its plan and its spec, then each bug, and names an ID once (REQ-026)", () => {
  const documents = [
    { id: "S-012", title: "The pond", path: "/work/S-012.md" },
    { id: "CR-015", title: "A deeper pond", path: "/work/CR-015.md" },
  ];
  const tasks = [
    { id: "T-231", title: "Dig", path: "/work/T-231.md", spec: "S-012", plan: "CR-015" },
    { id: "T-232", title: "Fill", path: "/work/T-232.md", spec: "S-012", plan: "S-012" },
    { id: "T-233", title: "Stock", path: "/work/T-233.md", spec: "S-099", plan: "S-099" },
  ];
  const bugs = [{ id: "B-007", title: "A leak", path: "/work/B-007.md" }];

  assert.deepEqual(nowRows(tasks, bugs, documents), [
    { text: "T-231 Dig", file: "/work/T-231.md", depth: 0 },
    { text: "CR-015 A deeper pond", file: "/work/CR-015.md", depth: 1 },
    { text: "S-012 The pond", file: "/work/S-012.md", depth: 1 },
    { text: "T-232 Fill", file: "/work/T-232.md", depth: 0 },
    { text: "T-233 Stock", file: "/work/T-233.md", depth: 0 },
    { text: "S-099", file: undefined, depth: 1 },
    { text: "B-007 A leak", file: "/work/B-007.md", depth: 0 },
  ]);
});

test("folders are listed before files, without .git and what git ignores, but with the tracker (AC-027.2)", async () => {
  const repository = await bareRepository();
  const tracker = join(repository, ".ai-team/tracker");
  await writeFile(join(repository, ".gitignore"), "build/\n.ai-team/tracker/\n");
  await writeFile(join(repository, "README.md"), "# Pond\n");
  for (const folder of ["src", "build", ".ai-team/tracker/tasks", ".ai-team/cache"]) {
    await mkdir(join(repository, folder), { recursive: true });
  }
  await writeFile(join(repository, "src/Zebra.ts"), "");
  await writeFile(join(repository, "src/apple.ts"), "");
  const names = (folder: string, trackerFolder?: string) => listFolder(folder, trackerFolder).map((entry) => entry.name);

  assert.deepEqual(names(repository, tracker), [".ai-team", "src", ".gitignore", "README.md"]);
  assert.deepEqual(names(join(repository, ".ai-team"), tracker), ["cache", "tracker"]);
  assert.deepEqual(names(tracker, tracker), ["tasks"]);
  assert.deepEqual(names(join(repository, ".ai-team")), ["cache"], "with no tracker folder known, nothing ignored is listed");
  assert.deepEqual(names(join(repository, "src")), ["Zebra.ts", "apple.ts"], "by name, in code-unit order");
  assert.deepEqual(listFolder(repository, tracker).map((entry) => entry.isFolder), [true, true, false, false]);
});

test("outside a git repository every entry is listed (REQ-027)", async () => {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-browse-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  await writeFile(join(folder, ".gitignore"), "build/\n");
  await mkdir(join(folder, "build"));

  assert.deepEqual(listFolder(folder).map((entry) => entry.name), ["build", ".gitignore"]);
});

test("the board opens on Left and on /board while a run goes on, and adds nothing to the conversation (AC-025.1)", async (t) => {
  const { model, screen } = await startInProject(await pondProject());
  const release = model.hold();
  model.answer({ text: "The pond is calm." });
  await screen.enter("Hello.");
  await model.waitForRequest(() => true);

  await openBoard(screen);
  const onLeft = screen.visible();
  screen.press("Tab");
  await screen.waitUntil(() => screen.visible().includes("▸ Files"));
  release();
  screen.press("Escape");
  await screen.waitUntil(() => !isOpen(screen) && screen.visible().includes("The pond is calm."));
  await screen.enter("/board");
  await screen.waitUntil(() => isOpen(screen));
  const onCommand = screen.visible();
  screen.press("q");
  await screen.waitUntil(() => !isOpen(screen));

  await t.test("each time the board shows Now, selected, and Files over the conversation", () => {
    for (const shown of [onLeft, onCommand]) {
      assert.ok(shown.includes("▸ Now") && shown.includes("Files  ./"), shown);
      assert.ok(!shown.includes("Hello."), "the conversation is covered");
    }
  });

  await t.test("the model's next request holds nothing from the board", async () => {
    model.answer({ text: "Nothing to add." });
    await screen.enter("Again.");
    await screen.waitForText("Nothing to add.");
    assert.deepEqual(conversation(model.requests[1]), [
      { role: "user", text: "Hello." },
      { role: "assistant", text: "The pond is calm." },
      { role: "user", text: "Again." },
    ]);
    assert.equal(model.requests.length, 2);
  });
});

test("Left with text in the prompt moves the cursor and opens no board (AC-025.2)", async () => {
  const { screen } = await startInProject(await pondProject());

  screen.tmux("send-keys", "-t", screen.pane, "-l", "abc");
  screen.press("Left");
  screen.tmux("send-keys", "-t", screen.pane, "-l", "X");
  await screen.waitForText("abXc");

  assert.ok(!isOpen(screen));
});

test("/board is refused where pi has no terminal screen (AC-025.3)", async () => {
  const pi = await startPi({ model: await startModel() });

  await pi.prompt("/board");

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  assert.equal(notice.message, "The board needs pi's terminal screen.");
});

test("Now follows the tracker and the role while the board is open, and shows a Developer's task (AC-026.1, AC-026.3)", async (t) => {
  const project = await pondProject();
  await planPond(project);
  const { model, screen } = await startInProject(project);
  const releaseMain = model.hold();
  const releaseDeveloper = model.hold();
  model.answer(freshDeveloper("Dig the pond."), { text: "The pond is dug." });
  await screen.enter("Have the pond dug.");
  await model.waitForRequest(() => true);
  await openBoard(screen);
  const atOpening = nowLines(screen);

  await runCheckoutCli(project, ["task", "set-status", "T-001", "in-progress"]);
  await screen.waitUntil(() => screen.visible().includes("T-001 Dig the pond"));
  releaseMain();
  await screen.waitUntil(() => screen.visible().includes("Role: Developer"));
  const changed = nowLines(screen);
  screen.press("Escape");
  await screen.waitUntil(() => !isOpen(screen));

  await t.test("the change shows on the board that was open (AC-026.3)", () => {
    assert.deepEqual(atOpening, ["No role is at work.", "Nothing is in progress."]);
    assert.deepEqual(changed, ["Role: Developer", "> T-001 Dig the pond", "CR-001 A deeper pond", "S-001 The pond"]);
  });

  await t.test("in the Developer's conversation, Enter on the task gives its rendered file the keyboard (AC-026.1)", async () => {
    await openBoard(screen);
    await screen.waitUntil(() => screen.visible().includes("> T-001 Dig the pond"));
    const now = nowLines(screen);
    screen.press("Enter");
    await screen.waitUntil(() => screen.visible().includes("▸ .ai-team/tracker/tasks/T-001-dig-the-pond.md"));

    assert.deepEqual(now, ["Role: Developer", "> T-001 Dig the pond", "CR-001 A deeper pond", "S-001 The pond"]);
    assert.ok(screen.visible().includes("Acceptance Criteria"));
    assert.ok(!screen.visible().includes("## Acceptance Criteria"), "the heading marker is gone");
    assert.ok(screen.visible().includes("PgUp PgDn"), "the keys are those of the preview");
  });
  releaseDeveloper();
});

test("with no role at work and nothing in progress, Now says so and Files lists the folder (AC-026.2)", async () => {
  const { screen } = await startInProject(await pondProject());

  await openBoard(screen);
  screen.press("Tab");
  await screen.waitUntil(() => screen.visible().includes("▸ Files"));

  assert.deepEqual(nowLines(screen), ["No role is at work.", "Nothing is in progress."]);
  for (const name of ["> docs/", "README.md", "package.json"]) assert.ok(screen.visible().includes(name), name);
});

test("Down goes from Now into Files, and Up comes back to a row of Now (REQ-025)", async () => {
  const project = await pondProject();
  await planPond(project);
  const { screen } = await startInProject(project);
  await openBoard(screen);

  screen.press("Down");
  await screen.waitUntil(() => screen.visible().includes("▸ Files") && screen.visible().includes("> .ai-team/"));
  await runCheckoutCli(project, ["task", "set-status", "T-001", "in-progress"]);
  await screen.waitUntil(() => screen.visible().includes("S-001 The pond"));
  screen.press("Up");
  await screen.waitUntil(() => screen.visible().includes("▸ Now"));

  assert.match(screen.visible(), /> +S-001 The pond/);
});

test("a tracker that cannot be read is one line of Now, and Files and the preview work (AC-026.4)", async () => {
  const project = await fixtureProject({ projectDir: "docs/ai-team", integrationBranch: "dev", releaseBranch: "main" });
  await writeFile(join(project, "package.json"), PACKAGE);
  const { screen } = await startInProject(project);

  await openBoard(screen);
  const now = nowLines(screen);
  await selectFile(screen, "package.json");
  await screen.waitUntil(() => screen.visible().includes('"name": "pond",'));

  assert.equal(now.length, 2, now.join("\n"));
  assert.match(now[1] ?? "", /^Error: .*\[tracker\]/);
  assert.ok(screen.visible().includes(".ai-team.toml"));
});

test("outside an ai-team project Now says so without running the CLI, and Files works (REQ-026)", async () => {
  const screen = await startPiScreen({ model: await startModel(), path: pathWith(await standInUvx("release")) });
  await writeFile(join(screen.project, "package.json"), PACKAGE);

  await openBoard(screen);
  const now = nowLines(screen);
  await selectFile(screen, "package.json");
  await screen.waitUntil(() => screen.visible().includes('"name": "pond",'));

  assert.deepEqual(now, ["No role is at work.", "No ai-team project here."]);
});

test("Right lists a folder, Left the folder above, and Left at the folder pi runs in closes the board (AC-027.1)", async () => {
  const { screen } = await startInProject(await pondProject());
  await openBoard(screen);
  await selectFile(screen, "docs/");

  screen.press("Right");
  await screen.waitUntil(() => screen.visible().includes("Files  docs/"));
  const inside = screen.visible();
  screen.press("Left");
  await screen.waitUntil(() => screen.visible().includes("Files  ./"));
  const above = screen.visible();
  screen.press("Left");
  await screen.waitUntil(() => !isOpen(screen));

  assert.ok(inside.includes("> ai-team/") && inside.includes("guide.md") && !inside.includes("README.md"), inside);
  assert.ok(above.includes("> docs/") && above.includes("README.md"), above);
});

test("Markdown is previewed rendered and scrolls to its end, and other text is shown as it is (AC-028.1)", async (t) => {
  const { screen } = await startInProject(await pondProject());
  await openBoard(screen);

  await selectFile(screen, "README.md");
  const selected = screen.visible();
  screen.press("Enter");
  await screen.waitUntil(() => screen.visible().includes("▸ README.md"));
  screen.press("End");
  await screen.waitUntil(() => screen.visible().includes(LAST_LINE));
  screen.press("Home");
  await screen.waitUntil(() => screen.visible().includes("Pond report"));
  screen.press("PageDown");
  await screen.waitUntil(() => !screen.visible().includes("Pond report"));
  screen.press("Left");
  await screen.waitUntil(() => screen.visible().includes("▸ Files"));
  await selectFile(screen, "package.json");

  await t.test("the heading and the table are rendered, and the file is longer than the preview", () => {
    assert.ok(selected.includes("Pond report") && !selected.includes("# Pond report"), "the heading marker is gone");
    assert.ok(!selected.includes("|------"), "the table is drawn, not quoted");
    assert.match(selected, /Frog\s+│\s+Count/);
    assert.ok(!selected.includes(LAST_LINE));
  });

  await t.test("the lines of package.json are as in the file", () => {
    const preview = screen.visible().split("\n").map((line) => line.slice(line.indexOf("│") + 1).trimEnd());
    const first = preview.indexOf("{");
    assert.deepEqual(preview.slice(first, first + 4), PACKAGE.trimEnd().split("\n"));
  });
});

test("Enter on an HTML file hands it to the browser and the board stays open (AC-028.2)", async () => {
  const project = await pondProject();
  const page = join(project, "report.html");
  await writeFile(page, "<p>The pond.</p>");
  const opener = await standIn(OPENER, `printf '%s\\n' "$1"`);
  const { screen } = await startInProject(project, { folders: [opener.folder] });
  await openBoard(screen);
  await selectFile(screen, "report.html");

  screen.press("Enter");
  const received = await opener.started();
  await opener.release();

  assert.equal(received.trim(), page);
  assert.ok(isOpen(screen) && screen.visible().includes("> report.html"));
  assert.ok(screen.visible().includes("<p>The pond.</p>"), "the preview shows its text");
});

test("an opener that fails is reported on the board (REQ-028)", async () => {
  const project = await pondProject();
  await writeFile(join(project, "report.html"), "<p>The pond.</p>");
  const opener = await standIn(OPENER, "exit 1", { waits: false });
  const { screen } = await startInProject(project, { folders: [opener.folder] });
  await openBoard(screen);
  await selectFile(screen, "report.html");

  screen.press("Enter");
  void opener.started();

  await screen.waitUntil(() => /report\.html: .* ended with status 1/.test(screen.visible()));
  assert.ok(isOpen(screen));
});

test("an image and a file over 1 MB are not previewed, and the preview says why (AC-028.3)", async () => {
  const project = await pondProject();
  await writeFile(join(project, "frog.png"), PNG);
  await writeFile(join(project, "big.txt"), "a".repeat(PREVIEW_LIMIT_BYTES + 1));
  const { screen } = await startInProject(project);
  await openBoard(screen);

  await selectFile(screen, "big.txt");
  await screen.waitUntil(() => screen.visible().includes("This file is larger than 1 MB, so it is not previewed."));
  await selectFile(screen, "frog.png");
  await screen.waitUntil(() => screen.visible().includes("This is not a text file, so it is not previewed."));

  assert.ok(screen.visible().includes("1-1/1"), "the reason is the one line of the preview");
});

test("in tmux, e gives the selected file to the editor in a window of its own (AC-028.4)", async () => {
  const project = await pondProject();
  const editor = await standIn("editor", `tmux display-message -p '#{window_id}'\nprintf '%s\\n' "$1"`);
  const { screen } = await startInProject(project, { env: { EDITOR: editor.file } });
  const piWindow = screen.tmux("display-message", "-p", "-t", screen.pane, "#{window_id}").trim();
  await openBoard(screen);
  await selectFile(screen, "package.json");

  screen.press("e");
  const [window, file] = (await editor.started()).trim().split("\n");
  await editor.release();
  await screen.waitUntil(() => screen.tmux("display-message", "-p", "#{window_id}").trim() === piWindow);

  assert.equal(file, join(project, "package.json"));
  assert.notEqual(window, piWindow);
  assert.ok(isOpen(screen));
});

test("outside tmux, e gives the editor pi's terminal, and the board is back when it closes (AC-028.4)", async () => {
  const project = await pondProject();
  const editor = await standIn("editor", `printf 'THE EDITOR HAS THE SCREEN\\n' > /dev/tty\nprintf '%s\\n' "$1"`);
  const { screen } = await startInProject(project, { env: { EDITOR: editor.file } }, { isOutsideTmux: true });
  await openBoard(screen);
  await selectFile(screen, "package.json");

  screen.press("e");
  const report = editor.started();
  await screen.waitForText("THE EDITOR HAS THE SCREEN");
  const during = screen.visible();
  const file = (await report).trim();
  await editor.release();
  await screen.waitUntil(() => isOpen(screen) && !screen.visible().includes("THE EDITOR"));

  assert.equal(file, join(project, "package.json"));
  assert.ok(!during.includes(TITLE), "the board is not drawn while the editor runs");
  assert.ok(screen.visible().includes("> package.json"));
});

for (const { columns, isSideBySide } of [
  { columns: 99, isSideBySide: false },
  { columns: 100, isSideBySide: true },
]) {
  test(`at ${columns} columns the board shows ${isSideBySide ? "the list and the preview side by side" : "one pane"} (AC-029.1)`, async () => {
    const project = await pondProject();
    await writeFile(join(project, "notes.txt"), "The pond is wide.\n");
    const { screen } = await startInProject(project, {}, { columns });
    const panes = () => ({
      hasList: screen.visible().includes("Files  ./"),
      hasPreview: screen.visible().includes("The pond is wide."),
    });
    await openBoard(screen);

    await selectFile(screen, "notes.txt");
    const selected = panes();
    screen.press("Enter");
    await screen.waitUntil(() => screen.visible().includes("▸ notes.txt"));
    const opened = panes();
    screen.press("Left");
    await screen.waitUntil(() => screen.visible().includes("▸ Files"));
    const back = panes();

    const both = { hasList: true, hasPreview: true };
    const listAlone = { hasList: true, hasPreview: false };
    assert.deepEqual(selected, isSideBySide ? both : listAlone);
    assert.deepEqual(opened, isSideBySide ? both : { hasList: false, hasPreview: true });
    assert.deepEqual(back, isSideBySide ? both : listAlone);
  });
}
