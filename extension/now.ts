import { runCli } from "./cli.ts";

/** A task, bug, spec or change-request as the CLI lists it. */
export interface Item {
  id: string;
  title: string;
  /** The item's file. */
  path?: string | undefined;
  /** The spec or change-request a task names. */
  spec?: string | undefined;
  /** The spec or change-request whose plan a task belongs to. */
  plan?: string | undefined;
}

/** One line of Now that can be selected. */
export interface NowRow {
  text: string;
  /** The file the preview shows; none when the CLI lists no item with this ID. */
  file: string | undefined;
  /** 1 for the plan and the spec of the task above. */
  depth: 0 | 1;
}

/** Each task with its plan and its spec, then each bug. An ID is named once. */
export function nowRows(tasks: readonly Item[], bugs: readonly Item[], documents: readonly Item[]): NowRow[] {
  const named = new Set<string>();
  const rows: NowRow[] = [];
  const add = (id: string | undefined, depth: 0 | 1, item = documents.find((document) => document.id === id)) => {
    if (id === undefined || named.has(id)) return;
    named.add(id);
    rows.push({ text: item ? `${id} ${item.title}` : id, file: item?.path, depth });
  };
  for (const task of tasks) {
    add(task.id, 0, task);
    add(task.plan, 1);
    add(task.spec, 1);
  }
  for (const bug of bugs) add(bug.id, 0, bug);
  return rows;
}

/** The rows of the items in progress in the tracker of the project at `cwd`. Rejects with the CLI's error. */
export async function readNow(cwd: string): Promise<NowRow[]> {
  const list = async (...args: string[]) => readItems(await runCli(["list", ...args, "--json"], cwd));
  const [tasks, bugs] = await Promise.all([
    list("tasks", "--state", "in-progress"),
    list("bugs", "--state", "in-progress"),
  ]);
  const namesDocument = tasks.some((task) => task.spec !== undefined || task.plan !== undefined);
  const documents = namesDocument ? (await Promise.all([list("specs"), list("change-requests")])).flat() : [];
  return nowRows(tasks, bugs, documents);
}

function readItems(json: string): Item[] {
  const listed: unknown = JSON.parse(json);
  if (!Array.isArray(listed)) throw new Error("The ai-team CLI listed no items.");
  return listed.flatMap((entry: unknown) => {
    if (typeof entry !== "object" || entry === null) return [];
    const { id, title, path, spec, plan } = entry as Record<string, unknown>;
    if (typeof id !== "string") return [];
    return [{ id, title: text(title) ?? "", path: text(path), spec: text(spec), plan: text(plan) }];
  });
}

function text(value: unknown): string | undefined {
  return typeof value === "string" && value !== "" ? value : undefined;
}
