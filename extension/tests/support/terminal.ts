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
}

/**
 * Starts pi on a screen of its own and waits until it is ready. It is stopped when the running test ends.
 * pi runs in tmux, with `TMUX` set; `isOutsideTmux` removes it from pi's environment.
 */
export async function startPiScreen(options: PiOptions, { isOutsideTmux = false } = {}): Promise<PiScreen> {
  const { command, args, env, personalDir, project } = await setUpPi(options);
  // The socket is a file of this test alone, so no other tmux server is ever reached.
  const server = ["-S", join(personalDir, "tmux"), "-f", "/dev/null"];
  const tmux = (...words: string[]) => execFileSync("tmux", [...server, ...words], { encoding: "utf8" });
  const variables = Object.entries({ ...env, TERM: "xterm-256color" }).map(([name, value]) => `${name}=${value}`);
  const removed = isOutsideTmux ? ["-u", "TMUX", "-u", "TMUX_PANE"] : [];
  // In control mode, tmux writes a line whenever the screen changes: a wait needs no clock.
  const client = spawn(
    "tmux",
    [...server, "-u", "-C", "new-session", "-x", "150", "-y", "50", "-c", project]
      .concat("env", ...removed, ...variables, command, ...args),
    { env: { PATH: process.env.PATH, TERM: "xterm-256color" } },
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

  // The pid is asked for while pi is up: once the server has ended, nobody can say.
  let panePid: number | undefined;
  const readPanePid = () => (panePid ??= Number(tmux("display-message", "-p", "-t", paneId(), "#{pane_pid}")));
  const killGroup = () => {
    // pi leads the pane's process group, which holds an editor it started too.
    if (panePid === undefined) return;
    try {
      process.kill(-panePid, "SIGKILL");
    } catch {
      // Nothing of the group is left.
    }
  };
  atTestEnd(async () => {
    if (client.exitCode === null && client.signalCode === null) {
      const exit = once(client, "exit");
      // While an editor holds pi's terminal, pi waits for it and does not handle SIGTERM.
      const guard = setTimeout(() => (panePid === undefined ? client.kill("SIGKILL") : killGroup()), STOP_LIMIT_MS);
      // tmux ends with its only program, so pi has stopped before its folders are removed.
      if (panePid === undefined) client.kill("SIGTERM");
      else process.kill(panePid, "SIGTERM");
      await exit;
      clearTimeout(guard);
    }
    killGroup();
  });

  // The footer names the model once pi takes input.
  await waitForText(options.models?.[0] ?? "main");
  readPanePid();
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
    press: (key) => void tmux("send-keys", "-t", paneId(), key),
    enter: async (line) => {
      tmux("send-keys", "-t", paneId(), "-l", line);
      await waitForText(line.slice(0, 40));
      tmux("send-keys", "-t", paneId(), "Enter");
    },
  };
}
