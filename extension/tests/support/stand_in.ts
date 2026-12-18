import { execFileSync } from "node:child_process";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { atTestEnd } from "./pi.ts";

/** A program that runs in place of an editor or an opener. It reports what `report` prints, then waits to be released. */
export interface StandIn {
  /** The folder that holds the program, for a `PATH`. */
  readonly folder: string;
  readonly file: string;
  /** Resolves with what the program reported, once it has. */
  started(): Promise<string>;
  release(): Promise<void>;
}

/** `report` is shell code; the program's arguments are its `$1`, `$2` and so on. */
export async function standIn(name: string, report: string, { waits = true } = {}): Promise<StandIn> {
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
