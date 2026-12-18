import { spawnSync } from "node:child_process";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, sep } from "node:path";
import { fileKind } from "./files.ts";

/** The largest file the preview reads. */
export const PREVIEW_LIMIT_BYTES = 1_048_576;
const TAB = "    ";

/** A file or a folder of a listed folder. */
export interface Entry {
  name: string;
  path: string;
  isFolder: boolean;
}

/** What the preview shows of a file: its text, or the one line that says why it shows none. */
export type Preview = { kind: "markdown" | "text"; text: string } | { kind: "reason"; message: string };

/**
 * The folders of `folder`, then its files, each by name. `.git` is left out, and so is what git
 * ignores, except `tracker`, the folders that lead to it and what it holds.
 */
export function listFolder(folder: string, tracker?: string): Entry[] {
  const names = readNames(folder).filter((name) => name !== ".git");
  const ignored = ignoredNames(folder, names);
  return names
    .map((name) => ({ name, path: join(folder, name) }))
    .filter(({ name, path }) => !ignored.has(name) || isOnTrackerPath(path, tracker))
    .map((entry) => ({ ...entry, isFolder: statSync(entry.path, { throwIfNoEntry: false })?.isDirectory() === true }))
    .sort((a, b) => Number(b.isFolder) - Number(a.isFolder) || (a.name < b.name ? -1 : 1));
}

function readNames(folder: string): string[] {
  try {
    return readdirSync(folder);
  } catch {
    return [];
  }
}

/** The names git ignores in `folder`. None outside a repository, or with no git to run. */
function ignoredNames(folder: string, names: string[]): Set<string> {
  if (names.length === 0) return new Set();
  const input = names.map((name) => `${name}\0`).join("");
  const result = spawnSync("git", ["check-ignore", "-z", "--stdin"], { cwd: folder, input, encoding: "utf8" });
  // 0: some are ignored; 1: none is.
  if (result.status !== 0) return new Set();
  return new Set(result.stdout.split("\0").filter((name) => name !== ""));
}

function isOnTrackerPath(path: string, tracker: string | undefined): boolean {
  if (tracker === undefined) return false;
  return path === tracker || tracker.startsWith(path + sep) || path.startsWith(tracker + sep);
}

/** The text of a file, or nothing when it is not text: it holds a NUL byte or is not UTF-8. */
export function textOf(bytes: Uint8Array): string | undefined {
  if (bytes.includes(0)) return undefined;
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return undefined;
  }
}

/** What the preview shows of the file. */
export function previewOf(file: string): Preview {
  try {
    if (statSync(file).size > PREVIEW_LIMIT_BYTES) {
      return { kind: "reason", message: "This file is larger than 1 MB, so it is not previewed." };
    }
    const text = textOf(readFileSync(file));
    if (text === undefined) return { kind: "reason", message: "This is not a text file, so it is not previewed." };
    return { kind: fileKind(file) === "markdown" ? "markdown" : "text", text };
  } catch (error) {
    return { kind: "reason", message: `This file cannot be read: ${error instanceof Error ? error.message : error}` };
  }
}

/** The lines of a text as they are in the file, with nothing the terminal would act on. */
export function plainLines(text: string): string[] {
  const lines = text.split(/\r?\n/);
  if (lines.at(-1) === "") lines.pop();
  return lines.map((line) => line.replaceAll("\t", TAB).replace(/[\u0000-\u001f\u007f-\u009f]/g, "\ufffd"));
}
