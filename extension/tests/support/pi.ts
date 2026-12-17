import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync } from "node:fs";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after } from "node:test";
import type { RpcCommand } from "@earendil-works/pi-coding-agent";
import { isRecord, Recording, type StandInModel } from "./model.ts";

const REPOSITORY = join(import.meta.dirname, "../../..");
const PROVIDER = "stand-in";
/** A guard against a pi that does not stop, not the time it is expected to take. */
const STOP_LIMIT_MS = 10_000;

export interface PiOptions {
  model: StandInModel;
  /** The model names pi offers in this start; the first is the default. `main` when not given. */
  models?: string[];
  /** pi settings for the personal folder. */
  settings?: Record<string, unknown>;
  /** The personal folder of an earlier start, which keeps its settings unless `settings` is given. */
  personalDir?: string;
  /** The project folder to work in; a new, empty one when not given. */
  project?: string;
  /** The pi package to load; this checkout when not given. */
  packageDir?: string;
  /** The whole `PATH` of pi's process; the test's own when not given. */
  path?: string;
  /** More environment variables for pi's process, such as `EDITOR`. */
  env?: Record<string, string>;
}

/** How to start pi: run `command` with `args` and exactly `env`, in the folder `project`. */
export interface PiSetup {
  command: string;
  args: string[];
  env: Record<string, string>;
  personalDir: string;
  project: string;
}

/** One record pi wrote: an event, an extension's request to the screen, or a response. */
export type PiEvent = Record<string, unknown>;

export type DialogAnswer = { value: string } | { confirmed: boolean } | { cancelled: true };

/** A running pi. An index `from` into `events` makes a wait skip what came before it. */
export interface PiSession {
  readonly personalDir: string;
  readonly project: string;
  /** Everything pi wrote to standard output, oldest first. */
  readonly events: readonly PiEvent[];
  /** Everything pi wrote to standard error. */
  errorOutput(): string;
  /** Sends any RPC command and resolves with the data of pi's response. */
  send(command: RpcCommand): Promise<unknown>;
  /** Sends a prompt or a slash command and resolves when pi has accepted it. */
  prompt(message: string): Promise<void>;
  /** Sends a prompt and resolves with the event that ends its run. */
  run(message: string): Promise<PiEvent>;
  /** Interrupts the current run and resolves when pi is idle. */
  interrupt(): Promise<void>;
  /** Answers the dialog that `waitForEvent` gave. */
  answerDialog(dialog: PiEvent, answer: DialogAnswer): void;
  waitForEvent(matches: (event: PiEvent) => boolean, from?: number): Promise<PiEvent>;
  waitForRunEnd(from?: number): Promise<PiEvent>;
  stop(): Promise<void>;
  /** Stops pi and starts it again with the same options, personal folder and project. */
  restart(): Promise<PiSession>;
}

/**
 * Prepares the folders, the environment and the command line of a pi that never reads
 * the user's own settings. The folders it creates are removed when the running test ends.
 */
export async function setUpPi(options: PiOptions): Promise<PiSetup> {
  const { model, models = ["main"], settings } = options;
  const personalDir = options.personalDir ?? (await createFolder("personal"));
  const project = options.project ?? (await createFolder("project"));

  const provider = {
    baseUrl: model.url,
    api: "openai-completions",
    apiKey: "none",
    // With reasoning, pi keeps the thinking level a test sets.
    models: models.map((id) => ({ id, reasoning: true })),
  };
  await writeJson(join(personalDir, "models.json"), {
    providers: { [PROVIDER]: provider },
  });
  const settingsFile = join(personalDir, "settings.json");
  if (settings || !existsSync(settingsFile)) {
    const defaults = { defaultProvider: PROVIDER, defaultModel: models[0] };
    await writeJson(settingsFile, { ...defaults, ...settings });
  }

  return {
    command: process.execPath,
    args: [
      join(REPOSITORY, "node_modules/.bin/pi"),
      "--extension",
      options.packageDir ?? REPOSITORY,
    ],
    env: {
      // pi also reads the user's skills from ~/.agents.
      HOME: personalDir,
      PATH: options.path ?? process.env.PATH ?? "",
      PI_CODING_AGENT_DIR: personalDir,
      PI_OFFLINE: "1",
      ...options.env,
    },
    personalDir,
    project,
  };
}

/** Starts pi in RPC mode and waits until it is ready. It is stopped when the running test ends. */
export async function startPi(options: PiOptions): Promise<PiSession> {
  const { command, args, env, personalDir, project } = await setUpPi(options);
  const child = spawn(command, [...args, "--mode", "rpc"], { cwd: project, env });
  const records = new Recording<PiEvent>();
  let errorOutput = "";

  const stop = async () => {
    const hasEnded = child.exitCode !== null || child.signalCode !== null;
    if (hasEnded || child.pid === undefined) return;
    const exit = once(child, "exit");
    const guard = setTimeout(() => child.kill("SIGKILL"), STOP_LIMIT_MS);
    child.kill("SIGTERM");
    await exit;
    clearTimeout(guard);
  };
  atTestEnd(stop);

  child.stderr.setEncoding("utf8").on("data", (text: string) => {
    errorOutput += text;
  });
  readLines(child.stdout, (line) => records.add(readEvent(line)));
  child.on("error", (error) => records.end(error));
  child.on("close", (code, signal) => {
    records.end(new Error(`pi ended (${code ?? signal}): ${errorOutput}`));
  });
  // A write to a pi that has ended fails; the wait for its response reports why.
  child.stdin.on("error", () => {});

  const write = (record: object) => {
    child.stdin.write(`${JSON.stringify(record)}\n`);
  };
  const send = async (request: RpcCommand) => {
    const id = crypto.randomUUID();
    const from = records.items.length;
    write({ ...request, id });
    const response = await records.waitFor(
      (record) => record.type === "response" && record.id === id,
      from,
    );
    if (response.success !== true) {
      throw new Error(`pi refused "${request.type}": ${response.error}`);
    }
    return response.data;
  };
  const prompt = async (message: string) => {
    await send({ type: "prompt", message });
  };
  const waitForRunEnd = (from?: number) =>
    records.waitFor((event) => event.type === "agent_settled", from);

  // pi answers once the extensions have handled the start of the session.
  await send({ type: "get_state" });

  return {
    personalDir,
    project,
    events: records.items,
    errorOutput: () => errorOutput,
    send,
    prompt,
    run: async (message) => {
      const from = records.items.length;
      await prompt(message);
      return waitForRunEnd(from);
    },
    interrupt: async () => {
      await send({ type: "abort" });
    },
    answerDialog: (dialog, answer) => {
      write({ type: "extension_ui_response", id: dialog.id, ...answer });
    },
    waitForEvent: (matches, from) => records.waitFor(matches, from),
    waitForRunEnd,
    stop,
    restart: async () => {
      await stop();
      return startPi({ ...options, settings: undefined, personalDir, project });
    },
  };
}

/** Sends a prompt and waits until it and the runs that follow from it, `count` in all, have ended. */
export async function runs(pi: PiSession, count: number, message: string): Promise<void> {
  let from = pi.events.length;
  await pi.prompt(message);
  for (let ended = 0; ended < count; ended++) {
    from = pi.events.indexOf(await pi.waitForRunEnd(from), from) + 1;
  }
}

/** The file of the conversation that is open. */
export async function sessionFile(pi: PiSession): Promise<string> {
  const state = await pi.send({ type: "get_state" });
  if (!isRecord(state) || typeof state.sessionFile !== "string") {
    throw new Error(`pi has no session file: ${JSON.stringify(state)}`);
  }
  return state.sessionFile;
}

/**
 * Creates a folder outside this repository, because pi and the CLI also look in the
 * parent folders.
 */
async function createFolder(name: string): Promise<string> {
  const folder = await mkdtemp(join(tmpdir(), `ai-team-${name}-`));
  atTestEnd(() => rm(folder, { recursive: true, force: true }));
  return folder;
}

const cleanups: (() => Promise<void>)[] = [];

/**
 * Node runs a test's `after` hooks in the order they were added. This runs the latest
 * cleanup first, so pi has stopped before its folders are removed.
 */
export function atTestEnd(cleanup: () => Promise<void>): void {
  cleanups.push(cleanup);
  after(async () => {
    await cleanups.pop()?.();
  });
}

async function writeJson(file: string, value: unknown): Promise<void> {
  await writeFile(file, JSON.stringify(value, null, 2));
}

/** Splits on line feeds only: `readline` also splits on characters JSON strings may hold. */
function readLines(stream: NodeJS.ReadableStream, onLine: (line: string) => void): void {
  let rest = "";
  stream.setEncoding("utf8");
  stream.on("data", (text: string) => {
    const lines = (rest + text).split("\n");
    rest = lines.pop() ?? "";
    lines.forEach(onLine);
  });
}

function readEvent(line: string): PiEvent {
  const record: unknown = JSON.parse(line);
  if (!isRecord(record)) throw new Error(`pi wrote no JSON object: ${line}`);
  return record;
}
