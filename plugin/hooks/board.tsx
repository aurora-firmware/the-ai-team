import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Activity, Board, Item, Progress, View } from '../types'

// The ai-team work board, drawn from the ai-team CLI's --json output in a
// project with .ai-team.toml at its git root:
// - a line above the prompt: progress, what needs the product owner, and the
//   role at work;
// - /ai-team:board, a pane with the progress by spec, what needs you, the work
//   in flight, and each item's file one press away;
// - toasts when items change state, and /ai-team:changes for this session.

const PANE = 'ai-team-board'
const REFRESH_MS = 60_000
const TICK_MS = 30_000
const MAX_TOASTS = 3
// Bash commands after which the board is read again at once.
const CHANGES_STATE = /\bai-team\s+(init|task|bug|change-request|spec|adr)\b/
const ITEM_ID = /\b(?:T|B|CR|S|ADR)-\d+\b/
const ROLES = ['planner', 'architect', 'developer', 'reviewer'] as const
const ROLE_COLOR: Record<string, string> = {
  planner: 'planMode',
  architect: 'merged',
  developer: 'suggestion',
  reviewer: 'autoAccept',
}

const EMPTY: Board = {
  root: null,
  counts: null,
  progress: [],
  needsYou: [],
  inProgress: [],
  pending: [],
  criticalBugs: [],
  openBugs: [],
  changeRequests: [],
  statuses: {},
  titles: {},
  paths: {},
  updatedAt: null,
  error: null,
}

// Change a tag when its value's fields change: it declines what an earlier
// version stored, which outlives a reload.
const board = atom({ plugin: 'ai-team', key: 'board' } as const, EMPTY, {
  shape: 'board-2',
})
const baseline = atom({ plugin: 'ai-team', key: 'baseline' } as const, null, {
  shape: 'baseline-1',
})
const activity = atom({ plugin: 'ai-team', key: 'activity' } as const, [], {
  shape: 'activity-1',
})
const view = atom({ plugin: 'ai-team', key: 'view' } as const, null, {
  shape: 'view-1',
})
const tick = atom({ plugin: 'ai-team', key: 'tick' } as const, 0)

type Raw = Record<string, unknown>

const text = (value: unknown): string => (typeof value === 'string' ? value : '')

const toItem = (raw: Raw, detail?: string): Item => ({
  id: text(raw.id),
  title: text(raw.title),
  status: text(raw.status),
  detail,
})

const asList = (value: unknown): Raw[] => (Array.isArray(value) ? (value as Raw[]) : [])

const asCounts = (value: unknown): Record<string, number> => {
  const out: Record<string, number> = {}
  if (value && typeof value === 'object') {
    for (const [key, n] of Object.entries(value as Raw)) {
      if (typeof n === 'number') out[key] = n
    }
  }
  return out
}

const kind = (id: string): string =>
  id.startsWith('T-')
    ? 'task'
    : id.startsWith('B-')
      ? 'bug'
      : id.startsWith('CR-')
        ? 'change-request'
        : id.startsWith('ADR-')
          ? 'ADR'
          : 'spec'

const roleOf = (subagentType: string): string | null => {
  const name = subagentType.split(':').pop() ?? ''
  return (ROLES as readonly string[]).includes(name) ? name : null
}

const capital = (word: string): string => word.charAt(0).toUpperCase() + word.slice(1)

const minutes = (ms: number): string => `${Math.max(0, Math.round(ms / 60_000))}m`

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

async function runJson($: EngineInterface, root: string, args: string[]): Promise<unknown> {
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

  const [status, tasksRaw, bugsRaw, crsRaw, specsRaw] = await Promise.all([
    runJson($, root, ['status']),
    runJson($, root, ['list', 'tasks']),
    runJson($, root, ['list', 'bugs']),
    runJson($, root, ['list', 'change-requests']),
    runJson($, root, ['list', 'specs']),
  ])
  const s = (status ?? {}) as Raw
  const counts = (s.counts ?? {}) as Raw
  const tasks = asList(tasksRaw)
  const bugs = asList(bugsRaw)
  const crs = asList(crsRaw)
  const specs = asList(specsRaw)

  const statuses: Record<string, string> = {}
  const titles: Record<string, string> = {}
  const paths: Record<string, string> = {}
  for (const raw of [...tasks, ...bugs, ...crs, ...specs]) {
    const id = text(raw.id)
    if (id === '') continue
    statuses[id] = text(raw.status)
    titles[id] = text(raw.title)
    if (text(raw.path) !== '') paths[id] = text(raw.path)
  }

  // Progress: tasks done out of tasks planned, per approved spec or change-request.
  const progress: Progress[] = [...specs, ...crs]
    .filter(raw => raw.status === 'approved')
    .map(raw => {
      const id = text(raw.id)
      const own = tasks.filter(t => t.spec === id && t.status !== 'cancelled')
      return {
        id,
        title: text(raw.title),
        done: own.filter(t => t.status === 'completed').length,
        total: own.length,
      }
    })

  const needsYou: Item[] = [
    ...asList(s.blocked_tasks).map(t => toItem(t, 'task blocked')),
    ...asList(s.blocked_bugs).map(b => toItem(b, 'bug blocked')),
    ...crs.filter(c => c.status === 'pending').map(c => toItem(c, 'change-request to approve')),
    ...specs.filter(x => x.status === 'review').map(x => toItem(x, 'spec waiting for Gate 1')),
  ]

  return {
    root,
    counts: {
      specs: typeof counts.specs_active === 'number' ? counts.specs_active : 0,
      adrs: typeof counts.adrs === 'number' ? counts.adrs : 0,
      tasks: asCounts(counts.tasks),
      bugs: asCounts(counts.bugs),
    },
    progress,
    needsYou,
    inProgress: asList(s.in_progress_tasks).map(t => toItem(t, text(t['assigned-role']))),
    pending: tasks.filter(t => t.status === 'pending').map(t => toItem(t, text(t.priority))),
    // 1.x names it critical_high_unresolved_bugs; earlier releases, critical_high_open_bugs.
    criticalBugs: asList(s.critical_high_unresolved_bugs ?? s.critical_high_open_bugs).map(b =>
      toItem(b, text(b.severity)),
    ),
    openBugs: bugs
      .filter(b => b.status === 'open' || b.status === 'in-progress')
      .map(b => toItem(b, text(b.severity))),
    changeRequests: crs
      .filter(c => c.status === 'pending' || c.status === 'approved')
      .map(c => toItem(c)),
    statuses,
    titles,
    paths,
    updatedAt: await $.clock.now(),
    error: null,
  }
}

// What changed between two reads, one line each, as toasts say it.
function changes(before: Board, after: Board): string[] {
  const lines: string[] = []
  for (const [id, status] of Object.entries(after.statuses)) {
    const was = before.statuses[id]
    if (was === status) continue
    const what = `${kind(id)} ${id}`
    if (was === undefined) {
      lines.push(`New ${what}: ${after.titles[id] ?? ''}`)
    } else if (status === 'blocked') {
      lines.push(`${capital(what)} is blocked and needs you`)
    } else if (status === 'pending' && id.startsWith('CR-')) {
      lines.push(`${capital(what)} waits for your approval`)
    } else if (status === 'review') {
      lines.push(`${capital(what)} waits for Gate 1`)
    } else {
      lines.push(`${capital(what)}: ${was} → ${status}`)
    }
  }
  return lines
}

let running: Promise<void> | null = null

// Reads the board again and toasts what changed; a call while a read runs joins it.
function refresh($: EngineInterface): Promise<void> {
  running ??= (async () => {
    try {
      const before = await read($, board)
      const after = await load($)
      await update($, board, () => after)
      if (after.root !== null && (await read($, baseline)) === null) {
        await update($, baseline, () => after.statuses)
      }
      if (before.root !== null && before.root === after.root) {
        const lines = changes(before, after)
        for (const line of lines.slice(0, MAX_TOASTS)) $.ui.toast(`ai-team: ${line}`)
        if (lines.length > MAX_TOASTS) {
          $.ui.toast(`ai-team: and ${lines.length - MAX_TOASTS} more changes (/ai-team:changes)`)
        }
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      await update($, board, current => ({ ...current, error: message }))
    } finally {
      running = null
    }
  })()
  return running
}

// Opens an item's file in the pane, or goes back to the board with null.
async function show($: EngineInterface, id: string | null): Promise<void> {
  if (id === null) {
    await update($, view, () => null)
    return
  }
  const b = await read($, board)
  const path = b.paths[id]
  let body = `No file found for ${id}.`
  if (path !== undefined) {
    try {
      body = await $.fs.read(path)
    } catch (error) {
      body = `Could not read ${path}: ${error instanceof Error ? error.message : String(error)}`
    }
  }
  await update($, view, () => ({ id, text: body }))
}

// What this session changed, from the statuses at its first read.
async function recap($: EngineInterface): Promise<string> {
  await refresh($)
  const b = await read($, board)
  if (b.root === null) return 'Not an ai-team project: no .ai-team.toml.'
  const start = (await read($, baseline)) ?? {}
  const lines = changes({ ...EMPTY, root: b.root, statuses: start }, b)
  if (lines.length === 0) return 'ai-team: nothing changed in this session yet.'
  return ['ai-team changes in this session:', ...lines.map(line => `- ${line}`)].join('\n')
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await $.command.register({
      name: 'board',
      description: 'Show the ai-team work board: progress, what needs you, work in flight',
    })
    await $.command.register({
      name: 'changes',
      description: 'List the ai-team items this session changed',
    })
    void refresh($)
    $.clock.every(REFRESH_MS, () => void refresh($))
    $.clock.every(TICK_MS, () => void update($, tick, n => n + 1))
    return started
  })

  on('command.run', { command: 'board' }, async $ => {
    void refresh($)
    await update($, view, () => null)
    await $.ui.open({ id: PANE, title: 'ai-team board' })
    return { text: 'ai-team board opened.' }
  })

  on('command.run', { command: 'changes' }, async $ => ({ text: await recap($) }))

  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    if (CHANGES_STATE.test(e.command)) void refresh($)
    return ran
  })

  on('agent.spawn', async ($, e, next) => {
    const started = await next(e)
    const role = roleOf(e.subagentType)
    const agentId = started.agentId
    if (role !== null && agentId !== undefined) {
      const found = ITEM_ID.exec(`${e.description} ${e.prompt}`)
      const entry: Activity = {
        agentId,
        role,
        item: found ? found[0] : null,
        startedAt: await $.clock.now(),
      }
      await update($, activity, list => [...list.filter(a => a.agentId !== agentId), entry])
    }
    return started
  })

  on('agent.report', async ($, e, next) => {
    await update($, activity, list => list.filter(a => a.agentId !== e.agentId))
    void refresh($)
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const b = await read($, board)
    if (e.props.hasSurvey || b.root === null || b.counts === null) return next(e)

    const { Box, Text } = $.ui.resolve(e)
    await read($, tick)
    const now = await $.clock.now()
    const working = await read($, activity)
    const t = b.counts.tasks
    const tracked = b.progress.filter(p => p.total > 0)
    const implemented = tracked.filter(p => p.done === p.total).length
    const tasksTotal = Object.entries(t)
      .filter(([state]) => state !== 'cancelled')
      .reduce((sum, [, n]) => sum + n, 0)
    const openBugs = (b.counts.bugs.open ?? 0) + (b.counts.bugs.in_progress ?? 0)

    return (
      <Box>
        <Text dimColor wrap="truncate-end">
          ai-team · specs {implemented}/{b.progress.length} done · tasks {t.completed ?? 0}/
          {tasksTotal} · {t.in_progress ?? 0} in progress · {openBugs} open bugs
        </Text>
        {b.needsYou.length > 0 && (
          <Text color="warning" bold>
            {' '}
            · ⚑ {b.needsYou.length} need you
          </Text>
        )}
        {working.map(a => (
          <Text color={ROLE_COLOR[a.role] ?? 'suggestion'}>
            {' '}
            · {capital(a.role)}
            {a.item ? ` on ${a.item}` : ''} {minutes(now - a.startedAt)}
          </Text>
        ))}
        {b.error && <Text color="error"> · board error</Text>}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button, Markdown, Progress } = $.ui.resolve(e)
    const b = await read($, board)
    const shown = await read($, view)

    if (b.root === null) {
      return <Text dimColor>No .ai-team.toml in this project.</Text>
    }

    if (shown !== null) {
      return (
        <Box flexDirection="column">
          <Box>
            <Button key="back" label="Back to the board" onPress={() => show($, null)} />
            <Text dimColor> {shown.id} · {b.statuses[shown.id] ?? ''}</Text>
          </Box>
          <Markdown key={`file-${shown.id}`} text={shown.text} />
        </Box>
      )
    }

    const row = (item: Item, color?: string) => (
      <Button key={`open-${item.id}`} plain onPress={() => show($, item.id)}>
        {item.id} <Text color={color}>{item.title}</Text>
        {item.detail ? <Text dimColor> · {item.detail}</Text> : ''}
      </Button>
    )

    const section = (title: string, items: Item[], color?: string) =>
      items.length === 0 ? null : (
        <Box flexDirection="column" marginTop={1}>
          <Text bold color={color}>
            {title} ({items.length})
          </Text>
          {items.slice(0, 8).map(item => row(item, color))}
          {items.length > 8 && <Text dimColor>and {items.length - 8} more</Text>}
        </Box>
      )

    const now = await $.clock.now()
    const working = await read($, activity)
    const c = b.counts
    const time = b.updatedAt === null ? 'never' : new Date(b.updatedAt).toLocaleTimeString()

    return (
      <Box flexDirection="column">
        {c && (
          <Text>
            Tasks: {c.tasks.in_progress ?? 0} in progress, {c.tasks.pending ?? 0} pending,{' '}
            {c.tasks.planned ?? 0} planned, {c.tasks.completed ?? 0} done · Bugs: {c.bugs.open ?? 0}{' '}
            open, {c.bugs.resolved ?? 0} resolved · ADRs {c.adrs}
          </Text>
        )}

        {section('⚑ Needs you', b.needsYou, 'warning')}

        {working.length > 0 && (
          <Box flexDirection="column" marginTop={1}>
            <Text bold>Working now</Text>
            {working.map(a => (
              <Text color={ROLE_COLOR[a.role] ?? 'suggestion'}>
                {capital(a.role)}
                {a.item ? ` on ${a.item}` : ''} · {minutes(now - a.startedAt)}
              </Text>
            ))}
          </Box>
        )}

        <Box flexDirection="column" marginTop={1}>
          <Text bold>Progress by spec and change-request</Text>
          {b.progress.length === 0 && <Text dimColor>No approved specs.</Text>}
          {b.progress.map(p =>
            p.total === 0 ? (
              <Text dimColor>
                {p.id} {p.title} · no tracked tasks
              </Text>
            ) : (
              <Progress
                label={`${p.id} ${p.title}`}
                value={p.done}
                max={p.total}
                valueText={`${p.done}/${p.total}`}
                color={p.done === p.total ? 'success' : 'suggestion'}
              />
            ),
          )}
        </Box>

        {section('In progress', b.inProgress, 'suggestion')}
        {section('Critical and high bugs', b.criticalBugs, 'error')}
        {section('Open bugs', b.openBugs)}
        {section('Next pending tasks', b.pending)}
        {section('Change-requests in flight', b.changeRequests)}

        <Box marginTop={1}>
          <Button key="refresh" label="Refresh" onPress={() => refresh($)} />
          <Text dimColor> updated {time} · press an item to read its file</Text>
        </Box>
        {b.error && <Text color="error">{b.error}</Text>}
      </Box>
    )
  })
}
