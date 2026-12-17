import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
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
const UV_WARNING = "The ai-team CLI needs uv (https://docs.astral.sh/uv/), and no uvx is on the PATH.";

/** The `PATH` with `folder` first and nowhere else. */
export function pathWithFirst(path: string, folder: string): string {
  const others = path.split(delimiter).filter((entry) => entry !== "" && entry !== folder);
  return [folder, ...others].join(delimiter);
}

/** Whether a folder of `path` holds an executable named `name`. */
export function isOnPath(name: string, path: string): boolean {
  return path
    .split(delimiter)
    .some((folder) => folder !== "" && existsSync(join(folder, name)));
}

/** Whether `folder` or a folder above it holds an `.ai-team.toml`. */
export function isAiTeamProject(folder: string): boolean {
  const start = resolve(folder);
  for (let current = start; ; current = dirname(current)) {
    if (existsSync(join(current, SETTINGS_FILE))) return true;
    if (dirname(current) === current) return false;
  }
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
  stdout: string;
  stderr: string;
}

/** Runs the launcher with the arguments as they are, with no shell between. */
function runLauncher(args: string[], input: string | undefined, signal?: AbortSignal): Promise<Finished> {
  return new Promise((done, fail) => {
    const child = spawn(LAUNCHER, args, { signal, stdio: ["pipe", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf8").on("data", (text: string) => (stdout += text));
    child.stderr.setEncoding("utf8").on("data", (text: string) => (stderr += text));
    child.stdin.on("error", () => {});
    child.stdin.end(input);
    child.on("error", fail);
    child.on("close", (code) => done({ code, stdout, stderr }));
  });
}

export function registerCli(pi: ExtensionAPI): void {
  process.env.PATH = pathWithFirst(process.env.PATH ?? "", BIN_DIR);

  pi.on("session_start", (_event, ctx) => {
    if (isAiTeamProject(ctx.cwd) && !isOnPath("uvx", process.env.PATH ?? "")) {
      ctx.ui.notify(UV_WARNING, "warning");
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
    async execute(_id, params, signal) {
      const result = await runLauncher(params.args, params.input, signal);
      if (result.code !== 0) {
        const printed = [result.stdout, result.stderr].filter((text) => text !== "").join("\n");
        throw new Error(`ai-team exited with ${result.code}:\n${limitOutput(printed)}`);
      }
      return { content: [{ type: "text", text: limitOutput(result.stdout) }], details: undefined };
    },
  });
}
