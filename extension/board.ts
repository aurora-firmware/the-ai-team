import { type FSWatcher, watch } from "node:fs";
import { dirname, relative } from "node:path";
import {
  CustomEditor,
  type ExtensionAPI,
  type ExtensionContext,
  getMarkdownTheme,
  type KeybindingsManager,
  type Theme,
} from "@earendil-works/pi-coding-agent";
import { type Component, Markdown, matchesKey, truncateToWidth, type TUI, visibleWidth } from "@earendil-works/pi-tui";
import { type Entry, listFolder, plainLines, previewOf } from "./browse.ts";
import { isAiTeamProject, runCli } from "./cli.ts";
import { editFile, fileKind, openInBrowser } from "./files.ts";
import { type NowRow, readNow } from "./now.ts";

type EditorFactory = NonNullable<ReturnType<ExtensionContext["ui"]["getEditorComponent"]>>;

/** From this width on, the list and the preview are side by side. */
const SIDE_BY_SIDE_COLUMNS = 100;
/** The lines of the board that are neither list nor preview: its title and its keys. */
const FRAME_ROWS = 2;
/** Changes of the tracker that come within this time are read once. */
const TRACKER_SETTLE_MS = 100;
const NO_SCREEN = "The board needs pi's terminal screen.";
const NO_PROJECT = "No ai-team project here.";
const LIST_KEYS = "Up Down move  Right opens  Left back, closes at the top  Tab Now/Files  e edit  Esc or q closes";
const PREVIEW_KEYS = "Up Down PgUp PgDn Home End scroll  Left back to the list  e edit  Esc or q closes";

/** What the open board shows. It outlives a change of conversation, which removes the view. */
interface Board {
  /** The folder pi runs in. */
  root: string;
  section: "now" | "files";
  hasPreviewKeyboard: boolean;
  /** The folder Files lists. */
  folder: string;
  entries: Entry[];
  nowIndex: number;
  fileIndex: number;
  previewTop: number;
  /** What failed last, shown in place of the keys until the next key. */
  message: string | undefined;
}

/** What Now knows of the tracker. */
interface Tracked {
  rows: NowRow[];
  error: string | undefined;
  isRead: boolean;
}

let board: Board | undefined;
let role: string | undefined;
let tracked: Tracked = { rows: [], error: undefined, isRead: false };
/** The tracker folder, whose entries Files lists although git ignores them. */
let tracker: string | undefined;
let watcher: FSWatcher | undefined;
/** The screen the board is drawn on; none between two conversations. */
let screen: { tui: TUI; close: () => void } | undefined;
let isReading = false;
let isReadAskedAgain = false;
/** The editors this module has set, each with the one it wraps. */
const wrapped = new WeakMap<EditorFactory, EditorFactory | undefined>();

/** The role at work, as the status entry names it; none in the main conversation. */
export function showRole(next: string | undefined): void {
  if (role === next) return;
  role = next;
  if (board !== undefined && isAiTeamProject(board.root)) void readTracker(board.root);
  screen?.tui.requestRender();
}

export function registerBoard(pi: ExtensionAPI): void {
  pi.registerCommand("board", {
    description: "Show what the agent is working on and the project's files",
    handler: async (_args, ctx) => {
      if (ctx.mode !== "tui") return ctx.ui.notify(NO_SCREEN, "error");
      openBoard(ctx);
    },
  });

  pi.on("session_start", (_event, ctx) => {
    if (ctx.mode !== "tui") return;
    openOnLeft(ctx);
    // pi removed the view with the conversation it belonged to.
    if (board !== undefined) show(ctx);
  });

  pi.on("session_shutdown", () => {
    stopWatching();
    screen = undefined;
  });
}

/** Left with an empty prompt opens the board; any other key is the editor's, which stays the one in use. */
function openOnLeft(ctx: ExtensionContext): void {
  const current = ctx.ui.getEditorComponent();
  const base = current !== undefined && wrapped.has(current) ? wrapped.get(current) : current;
  const factory: EditorFactory = (tui, theme, keybindings) => {
    const editor = base?.(tui, theme, keybindings) ?? new CustomEditor(tui, theme, keybindings, { embedWorkingStatus: true });
    const handleInput = editor.handleInput.bind(editor);
    editor.handleInput = (data) => {
      if (matchesKey(data, "left") && editor.getText() === "") openBoard(ctx);
      else handleInput(data);
    };
    return editor;
  };
  wrapped.set(factory, base);
  ctx.ui.setEditorComponent(factory);
}

function openBoard(ctx: ExtensionContext): void {
  if (board !== undefined) return;
  board = {
    root: ctx.cwd,
    section: "now",
    hasPreviewKeyboard: false,
    folder: ctx.cwd,
    entries: [],
    nowIndex: 0,
    fileIndex: 0,
    previewTop: 0,
    message: undefined,
  };
  tracked = { rows: [], error: undefined, isRead: false };
  show(ctx);
}

/** Draws the board over the conversation and follows the tracker. Nothing waits for the view to close. */
function show(ctx: ExtensionContext): void {
  const open = board;
  if (open === undefined) return;
  open.entries = listFolder(open.folder, tracker);
  void ctx.ui
    .custom<void>(
      (tui, theme, keybindings, done) => {
        screen = { tui, close: () => done() };
        return boardView(open, ctx, tui, theme, keybindings);
      },
      { overlay: true, overlayOptions: { width: "100%", maxHeight: "100%", anchor: "top-left" } },
    )
    .catch(() => {});
  void followTracker(open);
}

function closeBoard(): void {
  board = undefined;
  stopWatching();
  screen?.close();
  screen = undefined;
}

function stopWatching(): void {
  watcher?.close();
  watcher = undefined;
}

/** Reads Now, and reads it again whenever the tracker folder changes. */
async function followTracker(open: Board): Promise<void> {
  stopWatching();
  // Outside a project the CLI is not run: it would be fetched only to say that there is none.
  if (!isAiTeamProject(open.root)) {
    tracked = { rows: [], error: NO_PROJECT, isRead: true };
    return;
  }
  void readTracker(open.root);
  const folder = await runCli(["tracker", "path"], open.root).then(
    (path) => path.trim(),
    () => undefined,
  );
  if (board !== open) return;
  tracker = folder;
  open.entries = listFolder(open.folder, tracker);
  open.fileIndex = Math.min(open.fileIndex, Math.max(0, open.entries.length - 1));
  screen?.tui.requestRender();
  if (folder === undefined) return;
  let settle: NodeJS.Timeout | undefined;
  try {
    watcher = watch(folder, { recursive: true }, () => {
      clearTimeout(settle);
      settle = setTimeout(() => void readTracker(open.root), TRACKER_SETTLE_MS);
    });
    watcher.on("error", stopWatching);
  } catch {
    // A tracker folder that is not there yet is not watched: Now is read when the board opens.
  }
}

/** One reading at a time; one asked for meanwhile runs once, after it. */
async function readTracker(root: string): Promise<void> {
  if (isReading) {
    isReadAskedAgain = true;
    return;
  }
  isReading = true;
  try {
    tracked = { rows: await readNow(root), error: undefined, isRead: true };
  } catch (error) {
    tracked = { rows: [], error: error instanceof Error ? error.message : String(error), isRead: true };
  }
  isReading = false;
  screen?.tui.requestRender();
  if (isReadAskedAgain) {
    isReadAskedAgain = false;
    await readTracker(root);
  }
}

function boardView(open: Board, ctx: ExtensionContext, tui: TUI, theme: Theme, keybindings: KeybindingsManager): Component {
  /** The preview of the selected file, read when it was selected. */
  let shown: { file: string; width: number; lines: readonly string[] } | undefined;
  let pageSize = 1;

  /** The file under the selection; none on a folder, or on a row the CLI gave no file for. */
  const selection = (): { file?: string; folder?: string } => {
    if (open.section === "now") {
      const file = tracked.rows[open.nowIndex]?.file;
      return file === undefined ? {} : { file };
    }
    const entry = open.entries[open.fileIndex];
    if (entry === undefined) return {};
    return entry.isFolder ? { folder: entry.path } : { file: entry.path };
  };

  const forgetPreview = () => {
    shown = undefined;
    open.previewTop = 0;
  };

  const list = (folder: string) => {
    open.folder = folder;
    open.entries = listFolder(folder, tracker);
    open.fileIndex = 0;
  };

  const fail = (message: string) => {
    ctx.ui.notify(message, "error");
    open.message = message;
    tui.requestRender();
  };

  const fit = (line: string, width: number) => {
    const cut = truncateToWidth(line, width);
    return cut + " ".repeat(Math.max(0, width - visibleWidth(cut)));
  };

  const heading = (text: string, isSelected: boolean) =>
    isSelected ? theme.bold(theme.fg("accent", `▸ ${text}`)) : theme.bold(`  ${text}`);

  const row = (text: string, isSelected: boolean) => (isSelected ? theme.fg("accent", `> ${text}`) : `  ${text}`);

  const nowLines = (): string[] => {
    const isSelected = open.section === "now";
    open.nowIndex = Math.max(0, Math.min(open.nowIndex, tracked.rows.length - 1));
    const working = role === undefined ? "No role is at work." : `Role: ${role[0]?.toUpperCase()}${role.slice(1)}`;
    const items = tracked.rows.map((item, index) => row("  ".repeat(item.depth) + item.text, isSelected && index === open.nowIndex));
    let state: string[] = items;
    if (tracked.error !== undefined) state = [`  ${theme.fg("error", tracked.error.replace(/\s+/g, " "))}`];
    else if (!tracked.isRead) state = [theme.fg("dim", "  Reading the tracker...")];
    else if (items.length === 0) state = ["  Nothing is in progress."];
    return [heading("Now", isSelected), `  ${working}`, ...state];
  };

  const listLines = (width: number, height: number): string[] => {
    const isSelected = open.section === "files";
    const now = nowLines();
    const path = relative(open.root, open.folder);
    const files = heading(`Files  ${path === "" ? "." : path}/`, isSelected);
    const room = Math.max(1, height - now.length - 2);
    // The selection stays in view.
    const top = Math.max(0, Math.min(open.fileIndex - Math.floor(room / 2), open.entries.length - room));
    const entries = open.entries
      .slice(top, top + room)
      .map((entry, index) => row(entry.name + (entry.isFolder ? "/" : ""), isSelected && top + index === open.fileIndex));
    const lines = [...now, "", files, ...(open.entries.length === 0 ? [theme.fg("dim", "  No files.")] : entries)];
    return Array.from({ length: height }, (_, index) => fit(lines[index] ?? "", width));
  };

  const previewContent = (file: string, width: number): readonly string[] => {
    if (shown?.file !== file || shown.width !== width) {
      const preview = previewOf(file);
      let lines: readonly string[];
      if (preview.kind === "reason") lines = [preview.message];
      else if (preview.kind === "text") lines = plainLines(preview.text);
      else lines = new Markdown(preview.text, 1, 0, getMarkdownTheme()).render(width);
      shown = { file, width, lines };
    }
    return shown.lines;
  };

  const previewLines = (width: number, height: number): string[] => {
    const { file } = selection();
    pageSize = Math.max(1, height - 1);
    if (file === undefined) return Array.from({ length: height }, () => " ".repeat(width));
    const content = previewContent(file, width);
    open.previewTop = Math.max(0, Math.min(open.previewTop, content.length - pageSize));
    const page = content.slice(open.previewTop, open.previewTop + pageSize);
    const position = `${Math.min(open.previewTop + 1, content.length)}-${open.previewTop + page.length}/${content.length}`;
    const name = relative(open.root, file);
    const title = open.hasPreviewKeyboard ? theme.bold(theme.fg("accent", `▸ ${name}`)) : theme.bold(`  ${name}`);
    const lines = [`${title}  ${theme.fg("dim", position)}`, ...page];
    return Array.from({ length: height }, (_, index) => fit(lines[index] ?? "", width));
  };

  /** Up and Down go through Now and Files as one list: past the last row of Now is the first entry of Files. */
  const move = (by: number) => {
    const next = (open.section === "now" ? open.nowIndex : open.fileIndex) + by;
    if (open.section === "now" && next >= tracked.rows.length && open.entries.length > 0) {
      open.section = "files";
      open.fileIndex = 0;
    } else if (open.section === "files" && next < 0 && tracked.rows.length > 0) {
      open.section = "now";
      open.nowIndex = tracked.rows.length - 1;
    } else if (open.section === "now") open.nowIndex = Math.max(0, Math.min(next, tracked.rows.length - 1));
    else open.fileIndex = Math.max(0, Math.min(next, open.entries.length - 1));
    forgetPreview();
  };

  /** Right and Enter: into the folder, or the keyboard to the preview. Enter hands an HTML file to the browser. */
  const openSelected = (isEnter: boolean) => {
    const { file, folder } = selection();
    if (folder !== undefined) {
      list(folder);
      forgetPreview();
    } else if (file !== undefined && isEnter && fileKind(file) === "html") {
      openInBrowser(file).catch((error: Error) => fail(error.message));
    } else if (file !== undefined) open.hasPreviewKeyboard = true;
  };

  /** Left in the list: the folder above, with the one left behind selected; at the top, the board closes. */
  const goBack = () => {
    if (open.section === "now" || open.folder === open.root) return closeBoard();
    const left = open.folder;
    list(dirname(left));
    open.fileIndex = Math.max(0, open.entries.findIndex((entry) => entry.path === left));
    forgetPreview();
  };

  const edit = () => {
    const { file } = selection();
    if (file === undefined) return;
    const failure = editFile(file, tui);
    // The file is read again once it is edited on pi's screen.
    shown = undefined;
    if (failure !== undefined) fail(failure);
  };

  const scroll = (data: string) => {
    if (matchesKey(data, "left")) open.hasPreviewKeyboard = false;
    else if (matchesKey(data, "up")) open.previewTop -= 1;
    else if (matchesKey(data, "down")) open.previewTop += 1;
    else if (keybindings.matches(data, "tui.select.pageUp")) open.previewTop -= pageSize;
    else if (keybindings.matches(data, "tui.select.pageDown")) open.previewTop += pageSize;
    else if (matchesKey(data, "home")) open.previewTop = 0;
    else if (matchesKey(data, "end")) open.previewTop = Number.MAX_SAFE_INTEGER;
  };

  const choose = (data: string) => {
    if (matchesKey(data, "tab")) {
      open.section = open.section === "now" ? "files" : "now";
      forgetPreview();
    } else if (matchesKey(data, "up")) move(-1);
    else if (matchesKey(data, "down")) move(1);
    else if (matchesKey(data, "right")) openSelected(false);
    else if (matchesKey(data, "enter")) openSelected(true);
    else if (matchesKey(data, "left")) goBack();
  };

  return {
    render(width) {
      const height = Math.max(1, tui.terminal.rows - FRAME_ROWS);
      const isSideBySide = width >= SIDE_BY_SIDE_COLUMNS;
      let body: string[];
      if (isSideBySide) {
        const listWidth = Math.floor(width / 3);
        const left = listLines(listWidth, height);
        const right = previewLines(width - listWidth - 1, height);
        body = left.map((line, index) => `${line}${theme.fg("dim", "│")}${right[index]}`);
      } else body = open.hasPreviewKeyboard ? previewLines(width, height) : listLines(width, height);
      const keys = open.hasPreviewKeyboard ? PREVIEW_KEYS : LIST_KEYS;
      const last = open.message === undefined ? theme.fg("dim", keys) : theme.fg("error", open.message.replace(/\s+/g, " "));
      return [fit(theme.bold("ai-team board"), width), ...body, fit(last, width)];
    },
    handleInput(data) {
      open.message = undefined;
      if (matchesKey(data, "escape") || data === "q") return closeBoard();
      if (data === "e") edit();
      else if (open.hasPreviewKeyboard) scroll(data);
      else choose(data);
      tui.requestRender();
    },
    invalidate() {
      shown = undefined;
    },
  };
}
