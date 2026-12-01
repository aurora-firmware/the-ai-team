export type Item = { id: string; title: string; status: string; detail?: string }

/** Tasks done out of tasks planned for one approved spec or change-request. */
export type Progress = { id: string; title: string; done: number; total: number }

export type Board = {
  /** null while the session is not in an ai-team project. */
  root: string | null
  counts: {
    specs: number
    adrs: number
    tasks: Record<string, number>
    bugs: Record<string, number>
  } | null
  /** Approved specs and change-requests with their task progress. */
  progress: Progress[]
  /** Everything waiting on the product owner. */
  needsYou: Item[]
  inProgress: Item[]
  pending: Item[]
  criticalBugs: Item[]
  openBugs: Item[]
  changeRequests: Item[]
  /** The status, title and file of every task, bug, change-request and spec, by id. */
  statuses: Record<string, string>
  titles: Record<string, string>
  paths: Record<string, string>
  updatedAt: number | null
  error: string | null
}

/** A role subagent at work. */
export type Activity = {
  agentId: string
  role: string
  item: string | null
  startedAt: number
}

/** The item whose file the pane shows, or null for the board. */
export type View = { id: string; text: string } | null

declare module 'claude-code' {
  interface PluginState {
    'ai-team': {
      board: Shaped<Board>
      baseline: Shaped<Record<string, string> | null>
      activity: Shaped<Activity[]>
      view: Shaped<View>
      tick: number
    }
  }
}
