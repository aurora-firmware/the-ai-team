import { expect, test } from 'claude-code/testing'

const STATUS = {
  counts: {
    specs_active: 2,
    tasks: { planned: 0, pending: 1, in_progress: 1, completed: 3, blocked: 1, cancelled: 1 },
    bugs: { open: 1, in_progress: 0, blocked: 1, resolved: 4 },
    adrs: 2,
  },
  in_progress_tasks: [
    { id: 'T-007', title: 'Add the export flag', status: 'in-progress', 'assigned-role': 'developer' },
  ],
  blocked_tasks: [{ id: 'T-008', title: 'Wire the hook', status: 'blocked' }],
  blocked_bugs: [{ id: 'B-003', title: 'Tracker lock', status: 'blocked' }],
  critical_high_unresolved_bugs: [{ id: 'B-003', title: 'Tracker lock', severity: 'high' }],
}
const TASKS = [
  { id: 'T-001', title: 'Done one', status: 'completed', spec: 'S-001', path: '/work/app/t1.md' },
  { id: 'T-002', title: 'Done two', status: 'completed', spec: 'S-001', path: '/work/app/t2.md' },
  { id: 'T-003', title: 'Done three', status: 'completed', spec: 'S-002', path: '/work/app/t3.md' },
  { id: 'T-007', title: 'Add the export flag', status: 'in-progress', spec: 'S-002', path: '/work/app/t7.md' },
  { id: 'T-008', title: 'Wire the hook', status: 'blocked', spec: 'S-002', path: '/work/app/t8.md' },
  { id: 'T-009', title: 'Docs', status: 'pending', priority: 'medium', spec: 'S-002', path: '/work/app/t9.md' },
  { id: 'T-010', title: 'Dropped', status: 'cancelled', spec: 'S-002', path: '/work/app/t10.md' },
]
const BUGS = [
  { id: 'B-003', title: 'Tracker lock', status: 'blocked', severity: 'high', path: '/work/app/b3.md' },
  { id: 'B-004', title: 'Typo', status: 'open', severity: 'low', path: '/work/app/b4.md' },
]
const CRS = [
  { id: 'CR-002', title: 'Rename a flag', status: 'pending', path: '/work/app/cr2.md' },
  { id: 'CR-001', title: 'Dropped', status: 'rejected', path: '/work/app/cr1.md' },
]
const SPECS = [
  { id: 'S-001', title: 'Login', status: 'approved', path: '/work/app/specs/s1.md' },
  { id: 'S-002', title: 'Export', status: 'approved', path: '/work/app/specs/s2.md' },
  { id: 'S-003', title: 'Search', status: 'review', path: '/work/app/specs/s3.md' },
]

const PANE = {
  plugin: 'ai-team',
  component: 'Pane',
  requestId: 'ai-team-board',
  props: {
    title: 'ai-team board',
    isFocused: false,
    bodyColumns: 100,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 80 },
    view: {},
  },
} as const

const BAND = { plugin: 'ai-team', component: 'AbovePrompt', props: {} as any } as const
const START = { cwd: '/work/app', surface: 'terminal', isInteractive: true } as const

type Data = { tasks: unknown[]; status: unknown }

function engine(on: any, hasConfig: boolean, data: Data = { tasks: TASKS, status: STATUS }) {
  const toasts: string[] = []
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.toast', (_: unknown, e: any) => {
    toasts.push(String(e.text))
    return { value: undefined }
  })
  on('clock.every', () => ({ value: undefined }))
  on('tool.call', () => ({ result: {} }))
  on('clock.now', () => ({ value: 0 }))
  on('session.cwd', () => ({ value: '/work/app' }))
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('fs.exists', () => ({ value: hasConfig }))
  on('fs.read', (_: unknown, e: any) => ({ value: `# File ${e.path}` }))
  on('process.run', (_: unknown, e: any) => {
    const argv: string[] = e.argv
    const out = (value: unknown) => ({
      value: { exitCode: 0, stdout: JSON.stringify(value), stderr: '' },
    })
    if (argv[0] === 'git') return { value: { exitCode: 0, stdout: '/work/app\n', stderr: '' } }
    const args = argv.slice(1).join(' ')
    if (args.startsWith('status')) return out(data.status)
    if (args.startsWith('list tasks')) return out(data.tasks)
    if (args.startsWith('list bugs')) return out(BUGS)
    if (args.startsWith('list change-requests')) return out(CRS)
    if (args.startsWith('list specs')) return out(SPECS)
    return { value: { exitCode: 2, stdout: '', stderr: 'unknown' } }
  })
  return toasts
}

test('the band shows progress and what needs the product owner on every surface', async ($, on) => {
  engine(on, true)
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)

  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const band = await $.ui.mount({ ...BAND, surface })
    const line = await band.find({ type: 'Text', text: /specs/ })
    // S-001 has 2/2 tasks done; S-002 has 1/4 (the cancelled one is left out).
    expect(line?.text).toContain('specs 1/2 done')
    expect(line?.text).toContain('tasks 3/6')
    // Two blocked items, one change-request to approve, one spec in review.
    expect((await band.find({ type: 'Text', text: /need you/ }))?.text).toContain('4 need you')
    await band.unmount()
  }
})

test('the pane lists what needs you, the progress and the work in flight', async ($, on) => {
  engine(on, true)
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)

  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const pane = await $.ui.mount({ ...PANE, surface })
    expect((await pane.find({ type: 'Text', text: /Needs you/ }))?.text).toContain('(4)')
    expect(await pane.find({ key: 'open-CR-002' })).toBeDefined()
    expect(await pane.find({ key: 'open-S-003' })).toBeDefined()
    expect(await pane.find({ key: 'open-T-009' })).toBeDefined()
    expect(await pane.find({ key: 'open-CR-001' })).toBeUndefined()
    expect(await pane.find({ text: /S-001 Login 2\/2/ })).toBeDefined()
    expect(await pane.find({ text: /S-002 Export 1\/4/ })).toBeDefined()
    await pane.unmount()
  }
})

test('pressing an item shows its file, and Back returns to the board', async ($, on) => {
  engine(on, true)
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)

  const pane = await $.ui.mount({ ...PANE, surface: 'terminal' })
  await pane.press({ key: 'open-S-003' })
  expect(await pane.find({ key: 'file-S-003' })).toBeDefined()
  await pane.press({ key: 'back' })
  expect(await pane.find({ key: 'file-S-003' })).toBeUndefined()
  expect(await pane.find({ key: 'open-S-003' })).toBeDefined()
  await pane.unmount()
})

test('a status change raises a toast, and recap lists it', async ($, on) => {
  const data: Data = { tasks: TASKS, status: STATUS }
  const toasts = engine(on, true, data)
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)
  // changes waits for the board's first read to finish.
  await $.command.run({ command: 'ai-team:changes' } as any)
  expect(toasts).toEqual([])

  data.tasks = TASKS.map(t => (t.id === 'T-007' ? { ...t, status: 'completed' } : t))
  await $.tool.call({ tool: 'Bash', command: 'ai-team task complete T-007' } as any)
  const recap = await $.command.run({ command: 'ai-team:changes' } as any)

  expect(toasts.some(t => t.includes('Task T-007: in-progress → completed'))).toBe(true)
  expect(recap.text).toContain('Task T-007: in-progress → completed')
})

test('a role subagent shows in the band while it works', async ($, on) => {
  engine(on, true)
  on('agent.spawn', () => ({ model: 'm', agentId: 'a1' }))
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)
  await $.agent.spawn({
    subagentType: 'developer',
    description: 'Implement T-007',
    prompt: 'Work on T-007',
  } as any)

  const band = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await band.find({ type: 'Text', text: /Developer/ }))?.text).toContain('Developer on T-007')
  await band.unmount()
})

test('outside an ai-team project the band draws nothing of its own', async ($, on) => {
  engine(on, false)
  on('ui.render', ($: any, e: any) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  await $.session.start(START)
  await $.command.run({ command: 'ai-team:board' } as any)

  const band = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await band.find({ type: 'Text' }))?.text).toBe('engine')
  await band.unmount()
})
