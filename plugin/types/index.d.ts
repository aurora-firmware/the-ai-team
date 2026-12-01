export type Item = { id: string; title: string; status: string; detail?: string }

export type Board = {
  /** null while the session is not in an ai-team project. */
  root: string | null
  counts: {
    specs: number
    adrs: number
    tasks: Record<string, number>
    bugs: Record<string, number>
  } | null
  inProgress: Item[]
  blocked: Item[]
  pending: Item[]
  criticalBugs: Item[]
  openBugs: Item[]
  changeRequests: Item[]
  updatedAt: number | null
  error: string | null
}

declare module 'claude-code' {
  interface PluginState {
    'ai-team': { board: Shaped<Board> }
  }
}
