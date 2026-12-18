import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { join } from "node:path";
import { Recording } from "./model.ts";
import { atTestEnd, type PiOptions, setUpPi } from "./pi.ts";

/** A guard against a pi that does not stop, not the time it is expected to take. */
const STOP_LIMIT_MS = 10_000;

/** A pi on its own screen, in a tmux server that serves nothing else. */
export interface PiScreen {
  /** The project folder pi works in. */
  readonly project: string;
  /** The text on pi's screen and above it. */
  read(): string;
  /** The text on pi's screen now, without what scrolled off it. */
  visible(): string;
  /** Resolves when the text is on the screen. */
  waitForText(text: string): Promise<void>;
  /** Resolves when `isReady` holds; it is asked again after every change of the screen. */
  waitUntil(isReady: () => boolean): Promise<void>;
  /** Sends one key, named as tmux names it (`End`, `Escape`), to pi's pane. */
  press(key: string): void;
  /** The id of pi's pane, which stays the same when the screen shows another window. */
  readonly pane: string;
  /** Runs a tmux command on this screen's own server and returns what it prints. */
  tmux(...words: string[]): string;
  /** Types one line in pi's editor and sends it with Enter. */
  enter(line: string): Promise<void>;
  /** The pane that holds the document `/open` showed beside pi, in a pane or in a window: the one that is not pi's. */
  readonly document: {
    /** The text on the document's screen; empty while there is none. */
    visible(): string;
    /** Sends one key to the document's pane. */
    press(key: string): void;
  };
  /** The id of the pane that has the keyboard. */
  activePane(): string;
}

/**
 * Starts pi on a screen of its own and waits until it is ready. It is stopped when the running test ends.
 * pi runs in tmux, with `TMUX` set; `isOutsideTmux` removes it from pi's environment. The screen has
 * `columns` by `rows` characters.
 */
export async function startPiScreen(
  options: PiOptions,
  { isOutsideTmux = false, columns = 150, rows = 50 } = {},
): Promise<PiScreen> {
  const { command, args, env, personalDir, project } = await setUpPi(options);
  // The socket is a file of this test alone, so no other tmux server is ever reached.
  const server = ["-S", join(personalDir, "tmux"), "-f", "/dev/null"];
  const tmux = (...words: string[]) => execFileSync("tmux", [...server, ...words], { encoding: "utf8" });
  const variables = Object.entries({ ...env, TERM: "xterm-256color" }).map(([name, value]) => `${name}=${value}`);
  const removed = isOutsideTmux ? ["-u", "TMUX", "-u", "TMUX_PANE"] : [];
  // In control mode, tmux writes a line whenever the screen changes: a wait needs no clock.
  const client = spawn(
    "tmux",
    [...server, "-u", "-C", "new-session", "-x", String(columns), "-y", String(rows), "-c", project]
      .concat("env", ...removed, ...variables, command, ...args),
    // The server passes its environment to the panes it opens. A `less` there draws box characters as UTF-8 whatever the host's locale.
    { env: { PATH: process.env.PATH, TERM: "xterm-256color", LESSCHARSET: "utf-8" } },
  );
  const changes = new Recording<string>();
  client.stdout.setEncoding("utf8").on("data", (text: string) => changes.add(text));
  client.on("error", (error) => changes.end(error));
  client.on("close", () => changes.end(new Error("pi's screen has closed.")));

  // pi's pane is the only one until a test opens a window, so it is asked for once, when the screen is up.
  let pane: string | undefined;
  const paneId = () => (pane ??= tmux("display-message", "-p", "#{pane_id}").trim());
  const read = () => tmux("capture-pane", "-p", "-J", "-t", paneId(), "-S", "-");
  const visible = () => tmux("capture-pane", "-p", "-J", "-t", paneId());
  const waitUntil = async (isReady: () => boolean) => {
    for (;;) {
      const from = changes.items.length;
      if (from > 0 && isReady()) return;
      await changes.waitFor(() => true, from);
    }
  };
  const waitForText = (text: string) => waitUntil(() => read().includes(text));

  const documentPane = () =>
    tmux("list-panes", "-a", "-F", "#{pane_id}").trim().split("\n").find((id) => id !== "" && id !== paneId());

  // Each pane's program leads a process group: pi's holds an editor that has its terminal, and
  // an editor in a window of its own has another.
  const signalPanes = (signal: NodeJS.Signals) => {
    const groups = tmux("list-panes", "-a", "-F", "#{pane_pid}").trim().split("\n").map(Number);
    for (const group of groups) process.kill(-group, signal);
  };
  atTestEnd(async () => {
    if (client.exitCode !== null || client.signalCode !== null) return;
    const exit = once(client, "exit");
    const guard = setTimeout(() => signalPanes("SIGKILL"), STOP_LIMIT_MS);
    // pi handles the signal only once the editor it waits for has ended, so the editor gets it too.
    // tmux ends with its last program, so all have stopped before their folders are removed.
    signalPanes("SIGTERM");
    await exit;
    clearTimeout(guard);
  });

  // The footer names the model once pi takes input.
  await waitForText(options.models?.[0] ?? "main");
  return {
    project,
    read,
    visible,
    waitForText,
    waitUntil,
    get pane() {
      return paneId();
    },
    tmux,
    document: {
      visible: () => {
        const id = documentPane();
        return id === undefined ? "" : tmux("capture-pane", "-p", "-J", "-t", id);
      },
      press: (key) => {
        const id = documentPane();
        if (id === undefined) throw new Error("No document is open beside pi.");
        tmux("send-keys", "-t", id, key);
      },
    },
    activePane: () => tmux("display-message", "-p", "#{pane_id}").trim(),
    press: (key) => void tmux("send-keys", "-t", paneId(), key),
    enter: async (line) => {
      tmux("send-keys", "-t", paneId(), "-l", line);
      await waitForText(line.slice(0, 40));
      tmux("send-keys", "-t", paneId(), "Enter");
    },
  };
}
