import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { cp, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { delimiter, join } from "node:path";
import { test } from "node:test";
import { choosePlace, decideOpen, editorCommand } from "../files.ts";
import { conversation, startModel, type StandInModel } from "./support/model.ts";
import { atTestEnd, startPi } from "./support/pi.ts";
import { startPiScreen } from "./support/terminal.ts";

const REPOSITORY = join(import.meta.dirname, "../..");
const OPENER = process.platform === "darwin" ? "open" : "xdg-open";
const LAST_LINE = "The last line of the report.";
const REPORT = [
  "# Pond report",
  "",
  "| Frog | Count |",
  "|------|-------|",
  "| green | 12 |",
  "",
  ...Array.from({ length: 80 }, (_, index) => `Paragraph ${index + 1} of the pond report.\n`),
  LAST_LINE,
].join("\n");

/** A program that runs in place of an editor or an opener. It reports what `report` prints, then waits to be released. */
interface StandIn {
  /** The folder that holds the program, for a `PATH`. */
  readonly folder: string;
  readonly file: string;
  /** Resolves with what the program reported, once it has. */
  started(): Promise<string>;
  release(): Promise<void>;
}

/** `report` is shell code; the program's arguments are its `$1`, `$2` and so on. */
async function standIn(name: string, report: string, { waits = true } = {}): Promise<StandIn> {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-stand-in-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  const started = join(folder, "started");
  const released = join(folder, "released");
  execFileSync("mkfifo", [started, released]);
  const file = join(folder, name);
  const wait = waits ? `read _ < '${released}'\n` : "";
  await writeFile(file, `#!/bin/sh\n{\n${report}\n} > '${started}'\n${wait}`, { mode: 0o755 });
  return {
    folder,
    file,
    started: () => readFile(started, "utf8"),
    release: () => writeFile(released, "go\n"),
  };
}

/** What the editor says about itself: its terminal, its tmux window, and the file it was given. */
function describeEditor(report: string): { tty: string; window: string; file: string } {
  const [tty = "", window = "", file = ""] = report.trim().split("\n");
  return { tty, window, file };
}

const EDITOR_REPORT = `tty
tmux display-message -p '#{window_id}'
printf '%s\\n' "$1"`;

test("a Markdown file is told by its extension, in any case (REQ-018)", () => {
  for (const file of ["/work/spec.md", "/work/SPEC.MD", "/work/my notes.markdown"]) {
    assert.deepEqual(decideOpen(file, true), { kind: "markdown" }, file);
  }
});

test("an HTML file is told by its extension, in any case (REQ-019)", () => {
  for (const file of ["/work/page.html", "/work/PAGE.HTM"]) {
    assert.deepEqual(decideOpen(file, true), { kind: "html" }, file);
  }
});

test("a path with no file is refused with a message that names it (AC-018.2)", () => {
  const decision = decideOpen("/work/missing.md", false);

  assert.equal(decision.kind, "refusal");
  assert.match(decision.kind === "refusal" ? decision.message : "", /\/work\/missing\.md.*no file/i);
});

test("a file that is neither Markdown nor HTML is refused with the reason (AC-018.2)", () => {
  for (const file of ["/work/data.json", "/work/README"]) {
    const decision = decideOpen(file, true);

    assert.equal(decision.kind, "refusal", file);
    const message = decision.kind === "refusal" ? decision.message : "";
    assert.ok(message.includes(file), message);
    assert.match(message, /neither Markdown nor HTML/);
  }
});

test("the editor is VISUAL, else EDITOR, else nano (Configuration Requirements, Editor)", () => {
  assert.equal(editorCommand({ VISUAL: "vis", EDITOR: "ed" }), "vis");
  assert.equal(editorCommand({ EDITOR: "ed" }), "ed");
  assert.equal(editorCommand({ VISUAL: "", EDITOR: "" }), "nano");
  assert.equal(editorCommand({}), "nano");
});

/** A folder that holds an executable file for each name, to stand for a `PATH`. */
async function programs(...names: string[]): Promise<string> {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-programs-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  for (const name of names) await writeFile(join(folder, name), "#!/bin/sh\n", { mode: 0o755 });
  return folder;
}

test("the place is a tmux pane where pi has its screen, TMUX is set and less is there (AC-018.1)", async () => {
  const path = await programs("less", "x-terminal-emulator");

  assert.equal(choosePlace("tui", "linux", { PATH: path, TMUX: "/tmp/tmux,1,0", DISPLAY: ":0" }), "pane");
  assert.equal(choosePlace("tui", "darwin", { PATH: path, TMUX: "/tmp/tmux,1,0" }), "pane");
  assert.equal(choosePlace("rpc", "linux", { PATH: path, TMUX: "/tmp/tmux,1,0" }), "inside");
  assert.equal(choosePlace("tui", "linux", { PATH: await programs(), TMUX: "/tmp/tmux,1,0" }), "inside");
});

test("the place is a new window outside tmux on Linux with a display and the default terminal (AC-018.1)", async () => {
  const path = await programs("less", "x-terminal-emulator");

  assert.equal(choosePlace("tui", "linux", { PATH: path, DISPLAY: ":0" }), "window");
  assert.equal(choosePlace("tui", "linux", { PATH: path, WAYLAND_DISPLAY: "wayland-0" }), "window");
  assert.equal(choosePlace("tui", "linux", { PATH: path, TMUX: "", DISPLAY: ":0" }), "window");
});

test("the place is inside pi when no window can be opened (AC-018.1)", async () => {
  const both = await programs("less", "x-terminal-emulator");

  assert.equal(choosePlace("tui", "linux", { PATH: both }), "inside", "no display");
  assert.equal(choosePlace("tui", "linux", { PATH: both, DISPLAY: "" }), "inside", "an empty display");
  assert.equal(choosePlace("tui", "darwin", { PATH: both, DISPLAY: ":0" }), "inside", "not Linux");
  assert.equal(choosePlace("rpc", "linux", { PATH: both, DISPLAY: ":0" }), "inside", "no terminal screen");
  assert.equal(choosePlace("tui", "linux", { PATH: await programs("less"), DISPLAY: ":0" }), "inside", "no terminal");
  assert.equal(choosePlace("tui", "linux", { PATH: await programs("x-terminal-emulator"), DISPLAY: ":0" }), "inside", "no less");
});

/** The folder of a program that stands for the user's default terminal, and what it does with its command after `-e`. */
async function standInTerminal(script: string): Promise<string> {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-terminal-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  await writeFile(join(folder, "x-terminal-emulator"), `#!/bin/sh\n${script}\n`, { mode: 0o755 });
  return folder;
}

/** The terminal opens its command in a window of the test's own tmux server, whose socket is in pi's `HOME`. */
const WINDOW_IN_TEST_SERVER = `shift
exec tmux -S "$HOME/tmux" new-window -d -- "$@"`;

/** A folder for pi's temporary files, so that what stays in it is seen. */
async function temporaryFolder(): Promise<string> {
  const folder = await mkdtemp(join(tmpdir(), "ai-team-temporary-"));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  return folder;
}

/** The files pi left in its temporary folder; the folders there are pi's own caches. */
function temporaryFiles(folder: string): string[] {
  return readdirSync(folder, { withFileTypes: true }).filter((entry) => entry.isFile()).map((entry) => entry.name);
}

for (const { place, isOutsideTmux, hasTerminal } of [
  { place: "in a tmux pane beside pi", isOutsideTmux: false, hasTerminal: false },
  { place: "in a new terminal window", isOutsideTmux: true, hasTerminal: true },
]) {
  test(`a long Markdown file is shown rendered ${place}, scrolled to its end and closed, while pi takes input (AC-018.1)`, async (t) => {
    const model = await startModel();
    const temporary = await temporaryFolder();
    const terminal = await standInTerminal(WINDOW_IN_TEST_SERVER);
    const env = { TMPDIR: temporary, ...(hasTerminal ? { DISPLAY: ":99" } : {}) };
    const path = [terminal, process.env.PATH].join(delimiter);
    const screen = await startPiScreen({ model, env, path }, { isOutsideTmux });
    await writeFile(join(screen.project, "pond report.md"), REPORT);
    const piPane = screen.pane;

    await screen.enter("/open pond report.md");
    await screen.waitUntil(() => screen.document.visible().includes("Pond report"));
    const opened = screen.document.visible();
    const keyboardAtOpening = screen.activePane();
    await screen.waitUntil(() => temporaryFiles(temporary).length === 0);
    model.answer({ text: "Greeting received." });
    await screen.enter("Hello.");
    await screen.waitForText("Greeting received.");
    screen.document.press("End");
    await screen.waitUntil(() => screen.document.visible().includes(LAST_LINE));
    screen.document.press("q");
    await screen.waitUntil(() => screen.document.visible() === "");

    await t.test("the heading and the table are rendered, and the file is longer than the screen", () => {
      assert.ok(!opened.includes("# Pond report"), "the heading marker is gone");
      assert.ok(!opened.includes("|------"), "the table is drawn, not quoted");
      assert.match(opened, /Frog\s+│\s+Count/);
      assert.ok(!opened.includes(LAST_LINE));
    });

    await t.test("the conversation has nothing of the file", () => {
      assert.deepEqual(conversation(model.requests[0]), [{ role: "user", text: "Hello." }]);
      assert.ok(!screen.read().includes("Paragraph 3 of the pond report."), "pi's screen has no document");
    });

    await t.test("no temporary file stays", () => {
      assert.deepEqual(temporaryFiles(temporary), []);
    });

    if (!hasTerminal) {
      await t.test("the document has the keyboard, and pi has it back when the document closes (AC-018.1)", () => {
        assert.notEqual(keyboardAtOpening, piPane);
        assert.equal(screen.activePane(), piPane);
      });
    }
  });
}

test("a long Markdown file is shown rendered inside pi where no pane or window can open, and closed (AC-018.1)", async (t) => {
  const model = await startModel();
  const screen = await startPiScreen({ model }, { isOutsideTmux: true });
  await writeFile(join(screen.project, "pond report.md"), REPORT);

  await screen.enter("/open pond report.md");
  await screen.waitUntil(() => screen.visible().includes("Pond report"));
  const opened = screen.visible();
  screen.press("End");
  await screen.waitUntil(() => screen.visible().includes(LAST_LINE));
  screen.press("Escape");
  await screen.waitUntil(() => !screen.visible().includes(LAST_LINE));

  await t.test("the heading and the table are rendered", () => {
    assert.ok(!opened.includes("# Pond report"), "the heading marker is gone");
    assert.ok(!opened.includes("|------"), "the table is drawn, not quoted");
    assert.match(opened, /Frog\s+│\s+Count/);
    assert.ok(!opened.includes(LAST_LINE), "the file is longer than the screen");
  });

  await t.test("the conversation has nothing of the file", async () => {
    model.answer({ text: "Nothing to add." });
    await screen.enter("Hello.");
    await screen.waitForText("Nothing to add.");
    assert.deepEqual(conversation(model.requests[0]), [{ role: "user", text: "Hello." }]);
    assert.ok(!screen.read().includes("Paragraph 3 of the pond report."));
  });
});

test("a terminal that ends with an error is followed by the view inside pi, and no file stays (AC-018.3)", async () => {
  const model = await startModel();
  const temporary = await temporaryFolder();
  const terminal = await standInTerminal("exit 1");
  const screen = await startPiScreen(
    { model, env: { TMPDIR: temporary, DISPLAY: ":99" }, path: [terminal, process.env.PATH].join(delimiter) },
    { isOutsideTmux: true },
  );
  await writeFile(join(screen.project, "pond report.md"), REPORT);

  await screen.enter("/open pond report.md");
  await screen.waitUntil(() => screen.visible().includes("Pond report") && screen.visible().includes("Frog"));

  assert.match(screen.visible(), /Frog\s+│\s+Count/);
  assert.equal(screen.document.visible(), "");
  assert.deepEqual(temporaryFiles(temporary), []);
});

test("an HTML file goes to the opener, by its path, and pi goes on taking input (AC-019.1)", async () => {
  const model = await startModel();
  const opener = await standIn(OPENER, `printf '%s\\n' "$1"`);
  const pi = await startPi({ model, path: [opener.folder, process.env.PATH].join(delimiter) });
  const page = join(pi.project, "my page.html");
  await writeFile(page, "<p>The pond.</p>");

  // The command waits for the opener, so the message is sent without waiting for its end.
  void pi.prompt("/open my page.html");
  const received = await opener.started();
  model.answer({ text: "Still here." });
  await pi.run("Are you there?");
  await opener.release();

  assert.equal(received.trim(), page);
  assert.deepEqual(await pi.send({ type: "get_last_assistant_text" }), { text: "Still here." });
});

/** The text of the tool result the model received after calling a tool, in the request that follows the call. */
function toolResult(model: StandInModel, request = 1): string {
  const messages = model.requests[request]?.messages ?? [];
  const result = messages.filter((message) => message.role === "tool").at(-1);
  if (result === undefined) throw new Error(`Request ${request} holds no tool result.`);
  return result.text;
}

test("an opener that ends with an error is reported to the user with the file's name (AC-019.2)", async () => {
  const model = await startModel();
  const opener = await standIn(OPENER, `printf '%s\\n' "$1"\nexit 1`, { waits: false });
  const pi = await startPi({ model, path: [opener.folder, process.env.PATH].join(delimiter) });
  const page = join(pi.project, "my page.html");
  await writeFile(page, "<p>The pond.</p>");

  void pi.prompt("/open my page.html");
  await opener.started();

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  assert.match(String(notice.message), /my page\.html/);
  assert.equal(notice.notifyType, "error");
});

test("an opener that cannot be started is reported to the user with the file's name (AC-019.2)", async () => {
  const model = await startModel();
  const pi = await startPi({ model, path: await programs() });
  await writeFile(join(pi.project, "my page.html"), "<p>The pond.</p>");

  await pi.prompt("/open my page.html");

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  assert.match(String(notice.message), /my page\.html.*did not start/);
});

test("the agent opens an HTML file with open_file and the opener gets its path (AC-023.1)", async () => {
  const model = await startModel();
  const opener = await standIn(OPENER, `printf '%s\\n' "$1"`);
  const pi = await startPi({ model, path: [opener.folder, process.env.PATH].join(delimiter) });
  const page = join(pi.project, "my page.html");
  await writeFile(page, "<p>The pond.</p>");
  model.answer({ tool: "open_file", arguments: { path: "my page.html" } }, { text: "Opened." });

  const from = pi.events.length;
  await pi.prompt("Open the page.");
  const received = await opener.started();
  await opener.release();
  await pi.waitForRunEnd(from);

  assert.equal(received.trim(), page);
  assert.match(toolResult(model), /opened|my page\.html/i);
});

test("open_file fails with a message that names the file when the opener ends with an error (AC-019.2)", async () => {
  const model = await startModel();
  const opener = await standIn(OPENER, `printf '%s\\n' "$1"\nexit 1`, { waits: false });
  const pi = await startPi({ model, path: [opener.folder, process.env.PATH].join(delimiter) });
  await writeFile(join(pi.project, "my page.html"), "<p>The pond.</p>");
  model.answer({ tool: "open_file", arguments: { path: "my page.html" } }, { text: "It failed." });

  const from = pi.events.length;
  await pi.prompt("Open the page.");
  await opener.started();
  await pi.waitForRunEnd(from);

  const failure = pi.events.find((event) => event.type === "tool_execution_end");
  assert.equal(failure?.isError, true);
  assert.match(toolResult(model), /my page\.html/);
});

test("open_file gives the reason /open gives for a path with no file or a file of another kind (AC-023.3)", async (t) => {
  const model = await startModel();
  const pi = await startPi({ model });
  await writeFile(join(pi.project, "data.json"), "{}");
  const cases = [
    { path: "missing.md", reason: decideOpen(join(pi.project, "missing.md"), false) },
    { path: "data.json", reason: decideOpen(join(pi.project, "data.json"), true) },
  ];

  for (const [index, { path, reason }] of cases.entries()) {
    await t.test(path, async () => {
      model.answer({ tool: "open_file", arguments: { path } }, { text: "Refused." });
      await pi.run(`Open ${path}.`);

      assert.equal(reason.kind, "refusal");
      assert.ok(toolResult(model, index * 2 + 1).includes(reason.kind === "refusal" ? reason.message : ""));
    });
  }
});

test("the agent opens a Markdown file in a tmux pane and pi keeps the keyboard (AC-023.1)", async () => {
  const model = await startModel();
  const screen = await startPiScreen({ model });
  await writeFile(join(screen.project, "pond report.md"), REPORT);
  const piPane = screen.pane;
  model.answer({ tool: "open_file", arguments: { path: "pond report.md" } }, { text: "The report is open." });

  await screen.enter("Open the pond report.");
  await screen.waitForText("The report is open.");
  await screen.waitUntil(() => screen.document.visible().includes("Pond report"));

  assert.equal(screen.activePane(), piPane);
});

test("open_file opens nothing and tells the agent to ask for /open where no pane or window can open (AC-023.2)", async () => {
  const model = await startModel();
  const temporary = await temporaryFolder();
  const screen = await startPiScreen({ model, env: { TMPDIR: temporary } }, { isOutsideTmux: true });
  await writeFile(join(screen.project, "pond report.md"), REPORT);
  model.answer({ tool: "open_file", arguments: { path: "pond report.md" } }, { text: "Could not open it." });

  await screen.enter("Open the pond report.");
  // The view inside pi would cover the answer, so the wait is for the model to receive the tool result.
  await model.waitForRequest(() => true, 1);

  assert.match(toolResult(model), /product owner.*\/open pond report\.md/s);
  assert.equal(screen.document.visible(), "");
  assert.ok(!screen.visible().includes("Frog"), "the view inside pi is not opened");
  assert.deepEqual(temporaryFiles(temporary), []);
});

test("open_file opens nothing and tells the agent to ask for /open when the terminal ends with an error (AC-023.2)", async () => {
  const model = await startModel();
  const temporary = await temporaryFolder();
  const terminal = await standInTerminal("exit 1");
  const screen = await startPiScreen(
    { model, env: { TMPDIR: temporary, DISPLAY: ":99" }, path: [terminal, process.env.PATH].join(delimiter) },
    { isOutsideTmux: true },
  );
  await writeFile(join(screen.project, "pond report.md"), REPORT);
  model.answer({ tool: "open_file", arguments: { path: "pond report.md" } }, { text: "Could not open it." });

  await screen.enter("Open the pond report.");
  // The view inside pi would cover the answer, so the wait is for the model to receive the tool result.
  await model.waitForRequest(() => true, 1);

  assert.match(toolResult(model), /product owner.*\/open pond report\.md/s);
  assert.equal(screen.document.visible(), "");
  assert.ok(!screen.visible().includes("Frog"), "the view inside pi is not opened");
  assert.deepEqual(temporaryFiles(temporary), []);
});

test("/edit refuses a file that does not exist and names it (REQ-020)", async () => {
  const model = await startModel();
  const pi = await startPi({ model });

  await pi.prompt("/edit nothing here.txt");

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  assert.match(String(notice.message), /nothing here\.txt/);
});

test("/edit says to set EDITOR when no editor can run (REQ-020)", async () => {
  const model = await startModel();
  const pi = await startPi({ model, path: "/only/this/folder" });
  await writeFile(join(pi.project, "notes.txt"), "The pond.\n");

  await pi.prompt("/edit notes.txt");

  const notice = await pi.waitForEvent((event) => event.method === "notify");
  assert.match(String(notice.message), /EDITOR/);
});

test("in tmux the editor has a window of its own and pi stays usable (AC-020.1)", async () => {
  const model = await startModel();
  const editor = await standIn("editor", EDITOR_REPORT);
  const screen = await startPiScreen({ model, env: { EDITOR: editor.file } });
  const notes = join(screen.project, "my notes.txt");
  await writeFile(notes, "The pond.\n");
  const piWindow = screen.tmux("display-message", "-p", "-t", screen.pane, "#{window_id}").trim();
  const piTty = screen.tmux("display-message", "-p", "-t", screen.pane, "#{pane_tty}").trim();

  await screen.enter("/edit my notes.txt");
  const running = describeEditor(await editor.started());
  const windows = screen.tmux("list-windows", "-F", "#{window_id}").trim().split("\n");
  model.answer({ text: "Greeting received." });
  await screen.enter("Hello.");
  await screen.waitForText("Greeting received.");
  await editor.release();
  await screen.waitUntil(() => screen.tmux("display-message", "-p", "#{window_id}").trim() === piWindow);

  assert.equal(running.file, notes);
  assert.equal(windows.length, 2);
  assert.ok(windows.includes(running.window) && running.window !== piWindow);
  assert.notEqual(running.tty, piTty);
});

test("outside tmux the editor has pi's terminal and pi's screen is back when it closes (AC-020.1)", async () => {
  const model = await startModel();
  const editor = await standIn(
    "editor",
    `tty
printf 'THE EDITOR HAS THE SCREEN\\n' > /dev/tty
read typed < /dev/tty
printf '%s\\n' "$typed"`,
  );
  const screen = await startPiScreen({ model, env: { EDITOR: editor.file } }, { isOutsideTmux: true });
  await writeFile(join(screen.project, "notes.txt"), "The pond.\n");
  const piTty = screen.tmux("display-message", "-p", "-t", screen.pane, "#{pane_tty}").trim();
  const footer = "main";

  await screen.enter("/edit notes.txt");
  const report = editor.started();
  await screen.waitForText("THE EDITOR HAS THE SCREEN");
  const during = screen.visible();
  // A terminal that pi has not given up is in raw mode: the editor would never get the line.
  await screen.enter("A line for the editor.");
  const [tty, typed] = (await report).trim().split("\n");
  await editor.release();
  await screen.waitUntil(() => screen.visible().includes(footer) && !screen.visible().includes("THE EDITOR"));
  model.answer({ text: "Greeting received." });
  await screen.enter("Hello.");
  await screen.waitForText("Greeting received.");

  assert.equal(tty, piTty);
  assert.equal(typed, "A line for the editor.");
  assert.ok(!during.includes(footer), "pi's screen is not drawn while the editor runs");
  assert.equal(screen.tmux("list-windows", "-F", "#{window_id}").trim().split("\n").length, 1);
});

test("a role edited with /edit is what the Reviewer gets (AC-020.2)", async () => {
  const marker = "The reviewer also counts the frogs.";
  const model = await startModel();
  const packageDir = await mkdtemp(join(tmpdir(), "ai-team-package-"));
  atTestEnd(() => rm(packageDir, { recursive: true, force: true }));
  const ownTests = join(REPOSITORY, "extension/tests");
  for (const name of ["package.json", "extension", "plugin"]) {
    await cp(join(REPOSITORY, name), join(packageDir, name), {
      recursive: true,
      filter: (source) => source !== ownTests,
    });
  }
  const editor = await standIn("editor", `printf '\\n${marker}\\n' >> "$1"`, { waits: false });
  const screen = await startPiScreen({ model, packageDir, env: { EDITOR: editor.file } });

  await screen.enter(`/edit ${join(packageDir, "plugin/agents/reviewer.md")}`);
  await editor.started();
  model.answer({
    tool: "ai_team_session",
    arguments: { operation: "fresh", role: "reviewer", tier: "standard", text: "Review the pond." },
  });
  await screen.enter("Have the pond reviewed.");
  const reviewer = await model.waitForRequest(() => true, 1);

  const system = reviewer.messages.filter((message) => message.role === "system").map((message) => message.text);
  assert.ok(system.join("\n").includes(marker));
});

for (const { place, isOutsideTmux } of [
  { place: "that holds its terminal", isOutsideTmux: true },
  { place: "in a window of its own", isOutsideTmux: false },
]) {
  test(`pi and the editor ${place} are gone when a test ends`, async (t) => {
    let running: { pi: number; editor: number; folders: string[] } | undefined;
    await t.test("a test that ends while the editor runs", async () => {
      const model = await startModel();
      const editor = await standIn("editor", `printf '%s\\n' "$$"`);
      const screen = await startPiScreen({ model, env: { EDITOR: editor.file } }, { isOutsideTmux });
      await writeFile(join(screen.project, "notes.txt"), "The pond.\n");
      const pi = Number(screen.tmux("display-message", "-p", "-t", screen.pane, "#{pane_pid}"));

      await screen.enter("/edit notes.txt");
      const editorPid = Number((await editor.started()).trim());
      running = { pi, editor: editorPid, folders: [screen.project] };
      assert.ok([pi, editorPid].every(isRunning));
    });

    assert.ok(running);
    assert.deepEqual([running.pi, running.editor].filter(isRunning), []);
    assert.deepEqual(running.folders.filter((folder) => existsSync(folder)), []);
  });
}

/** A process that has ended but is not yet reaped (a zombie) is gone: where nothing reaps orphans, it stays one. */
function isRunning(pid: number): boolean {
  try {
    process.kill(pid, 0);
  } catch {
    return false;
  }
  if (!existsSync("/proc/self/stat")) return true;
  try {
    const stat = readFileSync(`/proc/${pid}/stat`, "utf8");
    return stat[stat.lastIndexOf(")") + 2] !== "Z";
  } catch {
    return false;
  }
}
