import { spawn, spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync, watch } from "node:fs";
import { rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";
import { randomUUID } from "node:crypto";
import {
  type ExtensionAPI,
  type ExtensionCommandContext,
  getMarkdownTheme,
  type KeybindingsManager,
  type Theme,
} from "@earendil-works/pi-coding-agent";
import { type Component, Key, Markdown, matchesKey, truncateToWidth, type TUI } from "@earendil-works/pi-tui";
import { Type } from "typebox";
import { isOnPath } from "./cli.ts";

export type OpenDecision = { kind: "markdown" } | { kind: "html" } | { kind: "refusal"; message: string };

const MARKDOWN_EXTENSIONS = [".md", ".markdown"];
const HTML_EXTENSIONS = [".html", ".htm"];
const DEFAULT_EDITOR = "nano";
const CLEAR_SCREEN = "\x1b[2J\x1b[H";
const TERMINAL = "x-terminal-emulator";
/** What the pane or window runs: `$1` is the rendered document, which is open once it is deleted. `LESS` is emptied because a user's `-F` would close a short document at once. */
const PAGER_SCRIPT = 'exec < "$1" && rm -- "$1" && LESS= less -R';
/** The usual width of a new terminal window, which `x-terminal-emulator` has no option to set. */
const WINDOW_COLUMNS = 80;
/** A guard against a terminal that never opens the document, not the time it is expected to take. */
const WINDOW_LIMIT_MS = 10_000;
/** A guard: an opener still running after this counts as having opened the file, and is not waited for. */
const OPENER_LIMIT_MS = 5_000;
const VIEW_HINT = "Up Down PgUp PgDn Home End scroll, Esc or q closes";
/** The lines of the view that are not the document: its title and its hint. */
const VIEW_FRAME_ROWS = 2;

/** The message that refuses a path with no file. */
export function noFile(file: string): string {
  return `${file}: there is no file at this path.`;
}

/** What a file is by its extension, in any case. */
export function fileKind(file: string): "markdown" | "html" | "other" {
  const extension = extname(file).toLowerCase();
  if (MARKDOWN_EXTENSIONS.includes(extension)) return "markdown";
  return HTML_EXTENSIONS.includes(extension) ? "html" : "other";
}

/** How `/open` shows the file at `file`, or why it does not. */
export function decideOpen(file: string, isFile: boolean): OpenDecision {
  if (!isFile) return { kind: "refusal", message: noFile(file) };
  const kind = fileKind(file);
  if (kind !== "other") return { kind };
  return {
    kind: "refusal",
    message: `${file}: it is neither Markdown nor HTML, so /open cannot show it. Use /edit to change it.`,
  };
}

/** The editor to run: `VISUAL`, else `EDITOR`, else `nano`. */
export function editorCommand(env: { VISUAL?: string | undefined; EDITOR?: string | undefined }): string {
  return env.VISUAL || env.EDITOR || DEFAULT_EDITOR;
}

export function registerFiles(pi: ExtensionAPI): void {
  pi.registerCommand("open", {
    description: "Show a Markdown file beside pi, or open an HTML file in the browser",
    handler: async (args, ctx) => {
      const file = resolveFile(args, ctx);
      if (file === undefined) return;
      const decision = decideOpen(file, isFile(file));
      if (decision.kind === "refusal") ctx.ui.notify(decision.message, "error");
      else if (decision.kind === "html") await openInBrowser(file).catch((error: Error) => ctx.ui.notify(error.message, "error"));
      else await showMarkdownBeside(file, ctx);
    },
  });

  pi.registerTool({
    name: "open_file",
    label: "open file",
    description:
      "Opens a Markdown or HTML file for the user: Markdown in a tmux pane or terminal window beside pi, HTML in the browser. " +
      "The file is not added to the conversation.",
    parameters: Type.Object({
      path: Type.String({ description: "The path of the file, relative to the project folder or absolute." }),
    }),
    async execute(_id, params, _signal, _onUpdate, ctx) {
      const file = resolve(ctx.cwd, params.path);
      const decision = decideOpen(file, isFile(file));
      if (decision.kind === "refusal") throw new Error(decision.message);
      if (decision.kind === "html") await openInBrowser(file);
      else await openMarkdownBeside(file, params.path, ctx.mode);
      return { content: [{ type: "text", text: `Opened ${file}.` }], details: undefined };
    },
  });

  pi.registerCommand("edit", {
    description: "Edit a text file in your editor (VISUAL, else EDITOR, else nano)",
    handler: async (args, ctx) => {
      const file = resolveFile(args, ctx);
      if (file === undefined) return;
      const found = findEditor(file);
      if ("failure" in found) return ctx.ui.notify(found.failure, "error");
      if (process.env.TMUX) {
        const failure = editInTmuxWindow(found.editor, file);
        if (failure !== undefined) ctx.ui.notify(failure, "error");
      } else await editInTerminal(found.editor, file, ctx);
    },
  });
}

/** The editor that can edit the file, or why there is none. */
function findEditor(file: string): { editor: string } | { failure: string } {
  if (!isFile(file)) return { failure: noFile(file) };
  const editor = editorCommand(process.env);
  if (canRun(editor)) return { editor };
  return { failure: `There is no editor to run (${editor}): set EDITOR to the one you use.` };
}

/**
 * Edits the file as `/edit` does, for a caller that has pi's screen: in tmux in a window of its
 * own, else on the screen until the editor ends. Returns why it failed, or nothing.
 */
export function editFile(file: string, tui: TUI): string | undefined {
  const found = findEditor(file);
  if ("failure" in found) return found.failure;
  return process.env.TMUX ? editInTmuxWindow(found.editor, file) : editOnScreen(found.editor, file, tui);
}

/** The file the command names: relative to the project folder, spaces included. */
function resolveFile(args: string, ctx: ExtensionCommandContext): string | undefined {
  const name = args.trim();
  if (name === "") {
    ctx.ui.notify("Give the path of a file.", "error");
    return undefined;
  }
  return resolve(ctx.cwd, name);
}

function isFile(file: string): boolean {
  return statSync(file, { throwIfNoEntry: false })?.isFile() === true;
}

/** Whether the first word of the editor command is a program on the `PATH`; a path or a quoted word is left to `sh`. */
function canRun(editor: string): boolean {
  const program = editor.trim().split(/\s+/)[0] ?? "";
  if (/[/"'\\]/.test(program)) return true;
  return isOnPath(program, process.env.PATH ?? "");
}

/**
 * Starts the opener and waits for the first of: it ends, it cannot be started, or the limit passes.
 * An error, a non-zero status or a signal rejects with the file's name; after the limit the file
 * counts as opened, and how the opener ends later is ignored.
 */
export function openInBrowser(file: string): Promise<void> {
  const opener = process.platform === "darwin" ? "open" : "xdg-open";
  return new Promise((resolveOpen, reject) => {
    const child = spawn(opener, [file], { detached: true, stdio: "ignore" });
    const limit = setTimeout(settle, OPENER_LIMIT_MS);
    function settle(error?: Error): void {
      clearTimeout(limit);
      if (error) reject(error);
      else resolveOpen();
    }
    child.on("error", (error) => settle(new Error(`${file}: ${opener} did not start: ${error.message}`)));
    child.on("exit", (code, signal) => {
      settle(code === 0 ? undefined : new Error(`${file}: ${opener} ended with ${signal ?? `status ${code}`}.`));
    });
    child.unref();
  });
}

/** Where Markdown opens: a pane or a window beside pi, else the view inside pi. */
export type Place = "pane" | "window" | "inside";

/** The place for a Markdown document, from pi's mode, the platform, and the environment of pi's process. */
export function choosePlace(
  mode: string,
  platform: string,
  env: { PATH?: string | undefined; TMUX?: string | undefined; DISPLAY?: string | undefined; WAYLAND_DISPLAY?: string | undefined },
): Place {
  const path = env.PATH ?? "";
  if (mode !== "tui" || !isOnPath("less", path)) return "inside";
  if (env.TMUX) return "pane";
  const hasDisplay = Boolean(env.DISPLAY || env.WAYLAND_DISPLAY);
  return platform === "linux" && hasDisplay && isOnPath(TERMINAL, path) ? "window" : "inside";
}

/**
 * Renders the Markdown `file` and opens it in a tmux pane or a new terminal window.
 * The new pane has the keyboard unless `hasKeyboard` is false. Rejects with the reason when it did not
 * open; the caller decides what follows.
 */
export async function openBeside(file: string, place: Place, { hasKeyboard = true } = {}): Promise<void> {
  if (place === "inside") throw new Error(`${file}: there is no pane or window beside pi to open it in.`);
  const width = place === "pane" ? paneWidth() : WINDOW_COLUMNS;
  const text = readFileSync(file, "utf8");
  const lines = new Markdown(text, 1, 0, getMarkdownTheme()).render(width);
  // Mode 0600 and a name that must be free: no one else reads the document or has put a file there.
  const document = join(tmpdir(), `ai-team-open-${randomUUID()}.txt`);
  await writeFile(document, `${lines.join("\n")}\n`, { flag: "wx", mode: 0o600 });
  try {
    if (place === "pane") openPane(document, width, hasKeyboard);
    else await openWindow(document);
  } catch (error) {
    await rm(document, { force: true });
    throw error;
  }
}

/** Half of pi's pane, less the divider. */
function paneWidth(): number {
  const pane = requireTmuxPane();
  const result = spawnSync("tmux", ["display-message", "-p", "-t", pane, "#{pane_width}"], { encoding: "utf8" });
  const width = Number(result.stdout);
  if (result.status !== 0 || !Number.isInteger(width)) {
    throw new Error(`tmux did not give the width of pi's pane: ${result.stderr || result.error?.message}`);
  }
  return Math.floor((width - 1) / 2);
}

function requireTmuxPane(): string {
  const pane = process.env.TMUX_PANE;
  if (!pane) throw new Error("TMUX_PANE is not set, so pi's pane is not known.");
  return pane;
}

/** The new pane has the keyboard, and gives it back to pi's pane when it closes; with `-d` pi keeps it. */
function openPane(document: string, width: number, hasKeyboard: boolean): void {
  const detach = hasKeyboard ? [] : ["-d"];
  const args = ["split-window", ...detach, "-h", "-l", String(width), "-t", requireTmuxPane(), ...pagerCommand(document)];
  const result = spawnSync("tmux", args, { encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error(`tmux did not open a pane: ${result.stderr || result.error?.message}`);
  }
}

/**
 * Starts the terminal, which outlives pi, and waits for the first of: the document is deleted (it
 * opened it), the terminal cannot start or ends with an error, or the limit passes. A terminal that
 * ends with status 0 decides nothing: some hand the window to a running process and end.
 */
function openWindow(document: string): Promise<void> {
  return new Promise((resolveOpen, reject) => {
    const child = spawn(TERMINAL, ["-e", ...pagerCommand(document)], { detached: true, stdio: "ignore" });
    const watcher = watch(document, () => {
      if (!existsSync(document)) settle();
    });
    const limit = setTimeout(() => settle(new Error(`${TERMINAL} did not open the document in time.`)), WINDOW_LIMIT_MS);
    let isSettled = false;
    function settle(error?: Error): void {
      if (isSettled) return;
      isSettled = true;
      clearTimeout(limit);
      watcher.close();
      if (error) reject(error);
      else resolveOpen();
    }
    child.on("error", (error) => settle(new Error(`${TERMINAL} did not start: ${error.message}`)));
    child.on("exit", (code, signal) => {
      if (code !== 0) settle(new Error(`${TERMINAL} ended with ${signal ?? `status ${code}`}.`));
    });
    child.unref();
    if (!existsSync(document)) settle();
  });
}

/** The program and arguments that show `document`; the path is an argument of its own, never shell code. */
function pagerCommand(document: string): string[] {
  return ["sh", "-c", PAGER_SCRIPT, "sh", document];
}

/** Beside pi when a place is there, and inside it when not or when the place failed. */
async function showMarkdownBeside(file: string, ctx: ExtensionCommandContext): Promise<void> {
  const place = choosePlace(ctx.mode, process.platform, process.env);
  if (place !== "inside") {
    try {
      return await openBeside(file, place);
    } catch {
      // The view inside pi follows: the document is shown, and no notice is added to what AC-018.3 asks.
    }
  }
  await showMarkdown(file, ctx);
}

/** For the agent there is no view inside pi: a place that is missing or fails ends in a message that names what the user can do. */
async function openMarkdownBeside(file: string, path: string, mode: string): Promise<void> {
  const place = choosePlace(mode, process.platform, process.env);
  const askForOpen = `Opened nothing. Ask the product owner to type /open ${path}`;
  if (place === "inside") throw new Error(`${file}: there is no pane or window beside pi to open it in. ${askForOpen}`);
  try {
    await openBeside(file, place, { hasKeyboard: false });
  } catch (error) {
    throw new Error(`${file}: ${error instanceof Error ? error.message : String(error)} ${askForOpen}`);
  }
}

async function showMarkdown(file: string, ctx: ExtensionCommandContext): Promise<void> {
  if (ctx.mode !== "tui") return ctx.ui.notify(`${file}: Markdown is shown on pi's terminal screen only.`, "error");
  const text = readFileSync(file, "utf8");
  await ctx.ui.custom<void>(
    (tui, theme, keybindings, done) => markdownView({ text, title: file, tui, theme, keybindings, done }),
    { overlay: true, overlayOptions: { width: "100%", maxHeight: "100%", anchor: "top-left" } },
  );
}

interface MarkdownViewOptions {
  text: string;
  title: string;
  tui: TUI;
  theme: Theme;
  keybindings: KeybindingsManager;
  done: () => void;
}

/** Pi's Markdown component in a view that fills the screen and scrolls. */
function markdownView({ text, title, tui, theme, keybindings, done }: MarkdownViewOptions): Component {
  const markdown = new Markdown(text, 1, 0, getMarkdownTheme());
  let top = 0;
  let pageSize = 1;
  return {
    render(width) {
      const body = markdown.render(width);
      pageSize = Math.max(1, tui.terminal.rows - VIEW_FRAME_ROWS);
      top = Math.max(0, Math.min(top, body.length - pageSize));
      const shown = body.slice(top, top + pageSize);
      const padding = Array.from({ length: pageSize - shown.length }, () => "");
      const position = `${Math.min(top + 1, body.length)}-${top + shown.length}/${body.length}`;
      return [
        truncateToWidth(theme.bold(title), width),
        ...shown,
        ...padding,
        truncateToWidth(theme.fg("dim", `${VIEW_HINT}  ${position}`), width),
      ];
    },
    handleInput(data) {
      if (keybindings.matches(data, "tui.select.cancel") || data === "q") return done();
      if (keybindings.matches(data, "tui.select.up")) top -= 1;
      else if (keybindings.matches(data, "tui.select.down")) top += 1;
      else if (keybindings.matches(data, "tui.select.pageUp")) top -= pageSize;
      else if (keybindings.matches(data, "tui.select.pageDown")) top += pageSize;
      else if (matchesKey(data, Key.home)) top = 0;
      else if (matchesKey(data, Key.end)) top = Number.MAX_SAFE_INTEGER;
      else return;
      tui.requestRender();
    },
    invalidate() {
      markdown.invalidate();
    },
  };
}

/** In tmux the editor gets a window of its own and pi stays usable. Returns why none opened, or nothing. */
function editInTmuxWindow(editor: string, file: string): string | undefined {
  const result = spawnSync("tmux", ["new-window", "-n", "edit", ...editorArguments(editor, file)], {
    encoding: "utf8",
  });
  if (result.status === 0) return undefined;
  return `${file}: tmux did not open a window for the editor: ${result.stderr || result.error?.message}`;
}

/** Outside tmux pi's screen stops until the editor ends, and is then drawn again. */
async function editInTerminal(editor: string, file: string, ctx: ExtensionCommandContext): Promise<void> {
  if (ctx.mode !== "tui") return ctx.ui.notify(`${file}: the editor needs pi's terminal screen.`, "error");
  const failure = await ctx.ui.custom<string | undefined>((tui, _theme, _keybindings, done) => {
    done(editOnScreen(editor, file, tui));
    return { render: () => [], invalidate() {} };
  });
  if (failure !== undefined) ctx.ui.notify(failure, "error");
}

/** Gives the editor pi's terminal until it ends. Returns the message of a status other than 0, or nothing. */
function editOnScreen(editor: string, file: string, tui: TUI): string | undefined {
  tui.stop();
  process.stdout.write(CLEAR_SCREEN);
  const [program = "sh", ...rest] = editorArguments(editor, file);
  const { status } = spawnSync(program, rest, { stdio: "inherit" });
  tui.start();
  tui.requestRender(true);
  return status === 0 ? undefined : `${file}: the editor ended with status ${status ?? "none"}.`;
}

/** `sh` runs the editor, which is shell code, with the file as an argument of its own: a file name is never shell code. */
function editorArguments(editor: string, file: string): string[] {
  return ["sh", "-c", `${editor} "$@"`, "sh", file];
}
