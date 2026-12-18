import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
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

/** The folders of `folder`, then its files, each by name. `.git` is left out; what git ignores is listed. */
export function listFolder(folder: string): Entry[] {
  return readNames(folder)
    .filter((name) => name !== ".git")
    .map((name) => ({ name, path: join(folder, name) }))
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
