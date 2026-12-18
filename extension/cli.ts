import { spawn } from "node:child_process";
import { accessSync, constants, existsSync, statSync } from "node:fs";
import { delimiter, dirname, join, resolve } from "node:path";
import {
  DEFAULT_MAX_BYTES,
  DEFAULT_MAX_LINES,
  formatSize,
  truncateHead,
  type ExtensionAPI,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { PLUGIN_DIR } from "./plugin.ts";

const BIN_DIR = join(PLUGIN_DIR, "bin");
const LAUNCHER = join(BIN_DIR, "ai-team");
const SETTINGS_FILE = ".ai-team.toml";
const SETUP_NOTICE = "No ai-team project here. Run `/ai-team:setup` to start one.";
const UV_WARNING = "The ai-team CLI needs uv (https://docs.astral.sh/uv/), and no uvx is on the PATH.";

/** The `PATH` with `folder` first and nowhere else. */
export function pathWithFirst(path: string, folder: string): string {
  const others = path.split(delimiter).filter((entry) => entry !== "" && entry !== folder);
  return [folder, ...others].join(delimiter);
}

/** Whether a folder of `path` holds an executable file named `name`. */
export function isOnPath(name: string, path: string): boolean {
  return path.split(delimiter).some((folder) => folder !== "" && isExecutableFile(join(folder, name)));
}

function isExecutableFile(file: string): boolean {
  try {
    accessSync(file, constants.X_OK);
    return statSync(file).isFile();
  } catch {
    return false;
  }
}

/** Whether `folder` or a folder above it holds an entry named `name`. */
function hasEntryAbove(folder: string, name: string): boolean {
  for (let current = resolve(folder); ; current = dirname(current)) {
    if (existsSync(join(current, name))) return true;
    if (dirname(current) === current) return false;
  }
}

/** Whether `folder` or a folder above it holds an `.ai-team.toml`. */
export function isAiTeamProject(folder: string): boolean {
  return hasEntryAbove(folder, SETTINGS_FILE);
}

/** Whether `folder` or a folder above it holds a `.git`, a folder or, in a worktree, a file. */
export function isInGitRepository(folder: string): boolean {
  return hasEntryAbove(folder, ".git");
}

/** The output as the agent gets it, cut with a closing line when it is over pi's limit. */
export function limitOutput(text: string): string {
  const cut = truncateHead(text);
  if (!cut.truncated) return text;
  return (
    `${cut.content}\n\n[Output cut: showing ${cut.outputLines} of ${cut.totalLines} lines ` +
    `(limit ${DEFAULT_MAX_LINES} lines or ${formatSize(DEFAULT_MAX_BYTES)}).]`
  );
}

interface Finished {
  code: number | null;
  signal: NodeJS.Signals | null;
  stdout: string;
  stderr: string;
}

/** Why the command failed, with everything it printed. */
export function failureMessage(result: Finished): string {
  const printed = [result.stdout, result.stderr].filter((text) => text !== "").join("\n");
  const how = result.signal === null ? `exited with code ${result.code}` : `was ended by ${result.signal}`;
  return `ai-team ${how}:\n${limitOutput(printed)}`;
}

/** Runs the launcher with the arguments as they are, with no shell between. */
function runLauncher(
  args: string[],
  input: string | undefined,
  cwd: string,
  abort: AbortSignal | undefined,
): Promise<Finished> {
  return new Promise((done, fail) => {
    const child = spawn(LAUNCHER, args, { cwd, signal: abort, stdio: ["pipe", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf8").on("data", (text: string) => (stdout += text));
    child.stderr.setEncoding("utf8").on("data", (text: string) => (stderr += text));
    child.stdin.on("error", () => {});
    child.stdin.end(input);
    child.on("error", fail);
    child.on("close", (code, signal) => done({ code, signal, stdout, stderr }));
  });
}

/**
 * Runs the CLI in `cwd` and resolves with what it printed. A command that fails rejects with the
 * error line the CLI wrote, else the last line of its standard error.
 */
export async function runCli(args: string[], cwd: string): Promise<string> {
  const result = await runLauncher(args, undefined, cwd, undefined);
  if (result.code === 0) return result.stdout;
  const lines = result.stderr.split("\n").map((line) => line.trim()).filter((line) => line !== "");
  const line = lines.findLast((candidate) => /^error\b/i.test(candidate)) ?? lines.at(-1);
  throw new Error(line ?? failureMessage(result));
}

export function registerCli(pi: ExtensionAPI): void {
  process.env.PATH = pathWithFirst(process.env.PATH ?? "", BIN_DIR);

  pi.on("session_start", (event, ctx) => {
    const isProject = isAiTeamProject(ctx.cwd);
    if (isProject && !isOnPath("uvx", process.env.PATH ?? "")) {
      ctx.ui.notify(UV_WARNING, "warning");
    }
    if (event.reason === "startup" && !isProject && isInGitRepository(ctx.cwd)) {
      ctx.ui.notify(SETUP_NOTICE, "info");
    }
  });

  pi.registerTool({
    name: "ai_team",
    label: "ai-team",
    description:
      "Runs the ai-team CLI of this extension's version with the given arguments and returns its output. " +
      "Run it with `--help` to see the commands.",
    parameters: Type.Object({
      args: Type.Array(Type.String(), { description: "The arguments of the ai-team command, one per item." }),
      input: Type.Optional(Type.String({ description: "Text for the command's standard input." })),
    }),
    async execute(_id, params, signal, _onUpdate, ctx) {
      // The session has its own folder: pi never changes the one of its process.
      const result = await runLauncher(params.args, params.input, ctx.cwd, signal);
      if (result.code !== 0) throw new Error(failureMessage(result));
      return { content: [{ type: "text", text: limitOutput(result.stdout) }], details: undefined };
    },
  });
}
