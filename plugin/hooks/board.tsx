import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Board, Item } from '../types'

// The ai-team work board: a band above the prompt and a pane opened with
// /ai-team:board, drawn from the ai-team CLI's --json output. Shown only in a
// project with .ai-team.toml at its git root.

const PANE = 'ai-team-board'
const REFRESH_MS = 60_000
// Bash commands after which the board is read again at once.
const CHANGES_STATE =
  /\bai-team\s+(init|task|bug|change-request|spec|adr)\b/

const EMPTY: Board = {
  root: null,
  counts: null,
  inProgress: [],
  blocked: [],
  pending: [],
  criticalBugs: [],
  openBugs: [],
  changeRequests: [],
  updatedAt: null,
  error: null,
}

// Change the tag when Board's fields change: it declines what an earlier
// version stored, which outlives a reload.
const board = atom({ plugin: 'ai-team', key: 'board' } as const, EMPTY, {
  shape: 'board-1',
})

type Raw = Record<string, unknown>

const text = (value: unknown): string =>
  typeof value === 'string' ? value : ''

const toItem = (raw: Raw, detail?: string): Item => ({
  id: text(raw.id),
  title: text(raw.title),
  status: text(raw.status),
  detail,
})

const asList = (value: unknown): Raw[] =>
  Array.isArray(value) ? (value as Raw[]) : []

const asCounts = (value: unknown): Record<string, number> => {
  const out: Record<string, number> = {}
  if (value && typeof value === 'object') {
    for (const [key, n] of Object.entries(value as Raw)) {
      if (typeof n === 'number') out[key] = n
    }
  }
  return out
}

async function projectRoot($: EngineInterface): Promise<string | null> {
  const cwd = await $.session.cwd()
  let root = cwd
  try {
    const git = await $.process.run(['git', 'rev-parse', '--show-toplevel'], {
      cwd,
      timeoutMs: 5_000,
    })
    if (git.exitCode === 0 && git.stdout.trim() !== '') root = git.stdout.trim()
  } catch {
    // No git: the session folder is the root.
  }
  return (await $.fs.exists(`${root}/.ai-team.toml`)) ? root : null
}

// The CLI Claude's Bash tool runs: an ai-team on the user's PATH comes first,
// as Claude Code puts the plugin's bin/ after the user's own entries.
async function runCli(
  $: EngineInterface,
  root: string,
  argv: string[],
): Promise<{ exitCode: number; stdout: string; stderr: string }> {
  const init = { cwd: root, timeoutMs: 120_000 }
  try {
    return await $.process.run(['ai-team', ...argv], init)
  } catch {
    // No ai-team on PATH: the plugin's own launcher.
    return await $.process.run([`${$.plugin.root}/bin/ai-team`, ...argv], init)
  }
}

async function runJson(
  $: EngineInterface,
  root: string,
  args: string[],
): Promise<unknown> {
  const ran = await runCli($, root, [...args, '--json'])
  if (ran.exitCode !== 0) {
    const lines = ran.stderr.trim().split('\n')
    throw new Error(`ai-team ${args.join(' ')}: ${lines[lines.length - 1] ?? 'failed'}`)
  }
  return JSON.parse(ran.stdout)
}

async function load($: EngineInterface): Promise<Board> {
  const root = await projectRoot($)
  if (root === null) return EMPTY

  const [status, tasks, bugs, crs] = await Promise.all([
    runJson($, root, ['status']),
    runJson($, root, ['list', 'tasks']),
    runJson($, root, ['list', 'bugs']),
    runJson($, root, ['list', 'change-requests']),
  ])
  const s = (status ?? {}) as Raw
  const counts = (s.counts ?? {}) as Raw
  const bugList = asList(bugs)

  return {
    root,
    counts: {
      specs: typeof counts.specs_active === 'number' ? counts.specs_active : 0,
      adrs: typeof counts.adrs === 'number' ? counts.adrs : 0,
      tasks: asCounts(counts.tasks),
      bugs: asCounts(counts.bugs),
    },
    inProgress: asList(s.in_progress_tasks).map(t =>
      toItem(t, text(t['assigned-role'])),
    ),
    blocked: [
      ...asList(s.blocked_tasks).map(t => toItem(t, 'task')),
      ...asList(s.blocked_bugs).map(b => toItem(b, 'bug')),
    ],
    pending: asList(tasks)
      .filter(t => t.status === 'pending')
      .map(t => toItem(t, text(t.priority))),
    criticalBugs: asList(s.critical_high_unresolved_bugs).map(b =>
      toItem(b, text(b.severity)),
    ),
    openBugs: bugList
      .filter(b => b.status === 'open' || b.status === 'in-progress' || b.status === 'in_progress')
      .map(b => toItem(b, text(b.severity))),
    changeRequests: asList(crs)
      .filter(c => c.status === 'pending' || c.status === 'approved')
      .map(c => toItem(c)),
    updatedAt: await $.clock.now(),
    error: null,
  }
}

let running: Promise<void> | null = null

// Reads the board again; a call while a read runs joins it.
function refresh($: EngineInterface): Promise<void> {
  running ??= (async () => {
    try {
      const fresh = await load($)
      await update($, board, () => fresh)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      await update($, board, current => ({ ...current, error: message }))
    } finally {
      running = null
    }
  })()
  return running
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await $.command.register({
      name: 'board',
      description: 'Show the ai-team work board: tasks, bugs and change-requests',
    })
    void refresh($)
    $.clock.every(REFRESH_MS, () => void refresh($))
    return started
  })

  on('command.run', { command: 'board' }, async $ => {
    void refresh($)
    await $.ui.open({ id: PANE, title: 'ai-team board' })
    return { text: 'ai-team board opened.' }
  })

  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    if (CHANGES_STATE.test(e.command)) void refresh($)
    return ran
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const b = await read($, board)
    if (e.props.hasSurvey || b.root === null || b.counts === null) return next(e)

    const { Box, Text } = $.ui.resolve(e)
    const t = b.counts.tasks
    const openBugs = (b.counts.bugs.open ?? 0) + (b.counts.bugs.in_progress ?? 0)
    const current = b.inProgress[0]

    return (
      <Box>
        <Text dimColor>
          ai-team · {t.in_progress ?? 0} in progress · {t.pending ?? 0} pending ·{' '}
        </Text>
        <Text color={b.blocked.length > 0 ? 'warning' : undefined} dimColor={b.blocked.length === 0}>
          {b.blocked.length} blocked
        </Text>
        <Text dimColor> · {openBugs} open bugs</Text>
        {current && <Text dimColor> · now {current.id}</Text>}
        {b.error && <Text color="error"> · board error</Text>}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const b = await read($, board)

    if (b.root === null) {
      return <Text dimColor>No .ai-team.toml in this project.</Text>
    }

    const section = (title: string, items: Item[], empty = 'none') => (
      <Box flexDirection="column" marginTop={1}>
        <Text bold>{title} ({items.length})</Text>
        {items.length === 0 && <Text dimColor>  {empty}</Text>}
        {items.slice(0, 8).map(item => (
          <Text wrap="truncate-end">
            {'  '}
            {item.id} {item.title}
            {item.detail ? <Text dimColor> · {item.detail}</Text> : null}
          </Text>
        ))}
        {items.length > 8 && <Text dimColor>  and {items.length - 8} more</Text>}
      </Box>
    )

    const c = b.counts
    const time =
      b.updatedAt === null ? 'never' : new Date(b.updatedAt).toLocaleTimeString()

    return (
      <Box flexDirection="column">
        {c && (
          <Text>
            Tasks: {c.tasks.in_progress ?? 0} in progress, {c.tasks.pending ?? 0} pending,{' '}
            {c.tasks.planned ?? 0} planned, {c.tasks.completed ?? 0} done
          </Text>
        )}
        {c && (
          <Text>
            Bugs: {c.bugs.open ?? 0} open, {c.bugs.in_progress ?? 0} in progress,{' '}
            {c.bugs.resolved ?? 0} resolved · Specs {c.specs} · ADRs {c.adrs}
          </Text>
        )}
        {section('In progress', b.inProgress)}
        {section('Blocked', b.blocked)}
        {section('Critical and high bugs', b.criticalBugs)}
        {section('Open bugs', b.openBugs)}
        {section('Next pending tasks', b.pending)}
        {section('Change-requests in flight', b.changeRequests)}
        <Box marginTop={1}>
          <Button key="refresh" label="Refresh" onPress={() => refresh($)} />
          <Text dimColor> updated {time}</Text>
        </Box>
        {b.error && <Text color="error">{b.error}</Text>}
      </Box>
    )
  })
}
