import { extname } from "node:path";

export type OpenDecision = { kind: "markdown" } | { kind: "html" } | { kind: "refusal"; message: string };

const MARKDOWN_EXTENSIONS = [".md", ".markdown"];
const HTML_EXTENSIONS = [".html", ".htm"];
const DEFAULT_EDITOR = "nano";

/** The message that refuses a path with no file. */
export function noFile(file: string): string {
  return `${file}: there is no file at this path.`;
}

/** How `/open` shows the file at `file`, or why it does not. */
export function decideOpen(file: string, isFile: boolean): OpenDecision {
  if (!isFile) return { kind: "refusal", message: noFile(file) };
  const extension = extname(file).toLowerCase();
  if (MARKDOWN_EXTENSIONS.includes(extension)) return { kind: "markdown" };
  if (HTML_EXTENSIONS.includes(extension)) return { kind: "html" };
  return { kind: "refusal", message: `${file}: it is neither Markdown nor HTML, so /open cannot show it. Use /edit to change it.` };
}

/** The editor to run: `VISUAL`, else `EDITOR`, else `nano`. */
export function editorCommand(env: { VISUAL?: string | undefined; EDITOR?: string | undefined }): string {
  return env.VISUAL || env.EDITOR || DEFAULT_EDITOR;
}
