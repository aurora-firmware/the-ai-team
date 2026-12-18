import { execFile, execFileSync } from "node:child_process";
import { chmod, mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { delimiter, join } from "node:path";
import { after } from "node:test";
import { promisify } from "node:util";

const REPOSITORY = join(import.meta.dirname, "../../..");
const CHECKOUT_CLI = join(REPOSITORY, "cli");

/** Which `ai-team` a stand-in `uvx` runs: the checkout's own CLI, or none (it prints the release asked for and the arguments, one per line). */
export type UvxMode = "checkout" | "release";

/** The four settings of `.ai-team.toml`; a key left out is left out of the file. */
export interface FixtureSettings {
  projectDir?: string;
  trackerDir?: string;
  integrationBranch?: string;
  releaseBranch?: string;
}

const ALL_SETTINGS: FixtureSettings = {
  projectDir: "docs/ai-team",
  trackerDir: ".ai-team/tracker",
  integrationBranch: "dev",
  releaseBranch: "main",
};

/** The version of the plugin, read from its manifest. */
export async function pluginVersion(): Promise<string> {
  const manifest: unknown = JSON.parse(
    await readFile(join(REPOSITORY, "plugin/.claude-plugin/plugin.json"), "utf8"),
  );
  if (typeof manifest !== "object" || manifest === null || !("version" in manifest)) {
    throw new Error("plugin.json has no version");
  }
  return String(manifest.version);
}

/**
 * A folder with a stand-in `uvx`. The launcher calls `uvx --quiet --from <wheel url> ai-team <arguments>`.
 * The folder is removed when the running test ends.
 */
export async function standInUvx(mode: UvxMode): Promise<string> {
  const folder = await createFolder("uvx");
  const body =
    mode === "checkout"
      ? `shift 4\nexec uv run --no-sync --quiet --project '${CHECKOUT_CLI}' ai-team "$@"`
      : `echo "released from $3"\nshift 4\nprintf '%s\\n' "$@"`;
  await writeScript(join(folder, "uvx"), body);
  return folder;
}

/** A folder with an `ai-team` that is not the launcher, as a user's own install would be. */
export async function usersAiTeam(): Promise<string> {
  const folder = await createFolder("user-bin");
  await writeScript(join(folder, "ai-team"), "echo the-users-own-ai-team");
  return folder;
}

/** A `PATH` of these folders, then the test's own `PATH`. */
export function pathWith(...folders: string[]): string {
  return [...folders, process.env.PATH ?? ""].join(delimiter);
}

/** An empty folder: alone as a `PATH` no program is found in it, and as a project it has no settings. */
export function emptyFolder(): Promise<string> {
  return createFolder("empty-path");
}

/** A project with its own git repository and the settings of `.ai-team.toml`. */
export async function fixtureProject(settings: FixtureSettings = ALL_SETTINGS): Promise<string> {
  const project = await createFolder("fixture");
  execFileSync("git", ["init", "--quiet"], { cwd: project });
  const lines: string[] = [];
  const table = (name: string, key: string, value: string | undefined) => {
    if (value !== undefined) lines.push(`[${name}]`, `${key} = "${value}"`, "");
  };
  table("project", "dir", settings.projectDir);
  table("tracker", "dir", settings.trackerDir);
  lines.push(...(settings.integrationBranch || settings.releaseBranch ? ["[git]"] : []));
  if (settings.integrationBranch) lines.push(`integration_branch = "${settings.integrationBranch}"`);
  if (settings.releaseBranch) lines.push(`release_branch = "${settings.releaseBranch}"`);
  await writeFile(join(project, ".ai-team.toml"), `${lines.join("\n")}\n`);
  return project;
}

/** A git repository with no ai-team settings. */
export async function bareRepository(): Promise<string> {
  const folder = await createFolder("repository");
  execFileSync("git", ["init", "--quiet"], { cwd: folder });
  return folder;
}

/** What `git status --porcelain` prints in `folder`. */
export function gitStatus(folder: string): string {
  return execFileSync("git", ["status", "--porcelain"], { cwd: folder, encoding: "utf8" });
}

/** Runs the CLI of this checkout in `project` and returns its standard output. */
export async function runCheckoutCli(project: string, args: string[]): Promise<string> {
  const { stdout } = await promisify(execFile)(
    "uv",
    ["run", "--no-sync", "--quiet", "--project", CHECKOUT_CLI, "ai-team", ...args],
    { cwd: project },
  );
  return stdout;
}

async function createFolder(name: string): Promise<string> {
  const folder = await mkdtemp(join(tmpdir(), `ai-team-${name}-`));
  after(() => rm(folder, { recursive: true, force: true }));
  await mkdir(folder, { recursive: true });
  return folder;
}

async function writeScript(file: string, body: string): Promise<void> {
  await writeFile(file, `#!/bin/sh\n${body}\n`);
  await chmod(file, 0o755);
}
