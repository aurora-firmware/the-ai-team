import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { join } from "node:path";
import { Recording } from "./model.ts";
import { atTestEnd, type PiOptions, setUpPi } from "./pi.ts";

/** A guard against a pi that does not stop, not the time it is expected to take. */
const STOP_LIMIT_MS = 10_000;

/** A pi on its own screen, in a tmux server that serves nothing else. */
export interface PiScreen {
  /** The text on the screen and above it. */
  read(): string;
  /** Resolves when the text is on the screen. */
  waitForText(text: string): Promise<void>;
  /** Types one line in pi's editor and sends it with Enter. */
  enter(line: string): Promise<void>;
}

/** Starts pi on a screen of its own and waits until it is ready. It is stopped when the running test ends. */
export async function startPiScreen(options: PiOptions): Promise<PiScreen> {
  const { command, args, env, personalDir, project } = await setUpPi(options);
  // The socket is a file of this test alone, so no other tmux server is ever reached.
  const server = ["-S", join(personalDir, "tmux"), "-f", "/dev/null"];
  const tmux = (...words: string[]) => execFileSync("tmux", [...server, ...words], { encoding: "utf8" });
  const variables = Object.entries({ ...env, TERM: "xterm-256color" }).map(([name, value]) => `${name}=${value}`);
  // In control mode, tmux writes a line whenever the screen changes: a wait needs no clock.
  const client = spawn(
    "tmux",
    [...server, "-u", "-C", "new-session", "-x", "150", "-y", "50", "-c", project]
      .concat("env", "-i", ...variables, command, ...args),
    { env: { PATH: process.env.PATH, TERM: "xterm-256color" } },
  );
  const changes = new Recording<string>();
  client.stdout.setEncoding("utf8").on("data", (text: string) => changes.add(text));
  client.on("error", (error) => changes.end(error));
  client.on("close", () => changes.end(new Error("pi's screen has closed.")));

  const read = () => tmux("capture-pane", "-p", "-J", "-S", "-");
  const waitForText = async (text: string) => {
    for (;;) {
      const from = changes.items.length;
      if (from > 0 && read().includes(text)) return;
      await changes.waitFor(() => true, from);
    }
  };

  atTestEnd(async () => {
    if (client.exitCode !== null || client.signalCode !== null) return;
    const exit = once(client, "exit");
    const guard = setTimeout(() => tmux("kill-server"), STOP_LIMIT_MS);
    // tmux ends with its only program, so pi has stopped before its folders are removed.
    process.kill(Number(tmux("display-message", "-p", "#{pane_pid}")), "SIGTERM");
    await exit;
    clearTimeout(guard);
  });

  // The footer names the model once pi takes input.
  await waitForText(options.models?.[0] ?? "main");
  return {
    read,
    waitForText,
    enter: async (line) => {
      tmux("send-keys", "-l", line);
      await waitForText(line.slice(0, 40));
      tmux("send-keys", "Enter");
    },
  };
}
