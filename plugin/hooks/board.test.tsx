import { expect, test } from 'claude-code/testing'

const STATUS = {
  counts: {
    specs_active: 3,
    tasks: { planned: 0, pending: 2, in_progress: 1, completed: 9, blocked: 1, cancelled: 0 },
    bugs: { open: 1, in_progress: 0, blocked: 1, resolved: 4 },
    adrs: 2,
  },
  in_progress_tasks: [{ id: 'T-007', title: 'Add the export flag', status: 'in-progress', 'assigned-role': 'developer' }],
  blocked_tasks: [{ id: 'T-008', title: 'Wire the hook', status: 'blocked' }],
  blocked_bugs: [{ id: 'B-003', title: 'Tracker lock', status: 'blocked' }],
  critical_high_unresolved_bugs: [{ id: 'B-003', title: 'Tracker lock', severity: 'high' }],
}
const TASKS = [
  { id: 'T-009', title: 'Docs', status: 'pending', priority: 'medium' },
  { id: 'T-001', title: 'Old', status: 'completed', priority: 'low' },
]
const BUGS = [{ id: 'B-004', title: 'Typo', status: 'open', severity: 'low' }]
const CRS = [
  { id: 'CR-002', title: 'Rename a flag', status: 'approved' },
  { id: 'CR-001', title: 'Dropped', status: 'rejected' },
]

const PANE = {
  plugin: 'ai-team',
  component: 'Pane',
  requestId: 'ai-team-board',
  props: {
    title: 'ai-team board',
    isFocused: false,
    bodyColumns: 80,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 },
    view: {},
  },
} as const

const BAND = { plugin: 'ai-team', component: 'AbovePrompt', props: {} } as const

function engine(on: any, hasConfig: boolean) {
  on('command.register', () => ({ value: { command: 'board' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ value: undefined }))
  on('clock.now', () => ({ value: 0 }))
  on('session.cwd', () => ({ value: '/work/app' }))
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('fs.exists', () => ({ value: hasConfig }))
  on('process.run', (_: unknown, e: any) => {
    const argv: string[] = e.argv
    const out = (value: unknown) => ({
      value: { exitCode: 0, stdout: JSON.stringify(value), stderr: '' },
    })
    if (argv[0] === 'git') {
      return { value: { exitCode: 0, stdout: '/work/app\n', stderr: '' } }
    }
    const args = argv.slice(1).join(' ')
    if (args.startsWith('status')) return out(STATUS)
    if (args.startsWith('list tasks')) return out(TASKS)
    if (args.startsWith('list bugs')) return out(BUGS)
    if (args.startsWith('list change-requests')) return out(CRS)
    return { value: { exitCode: 2, stdout: '', stderr: 'unknown' } }
  })
}

test('the band and the pane show the work state on every surface', async ($, on) => {
  engine(on, true)
  await $.session.start({ cwd: '/work/app', surface: 'terminal', isInteractive: true })
  await $.command.run({ command: 'board' })

  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const band = await $.ui.mount({ ...BAND, surface })
    expect((await band.find({ type: 'Text', text: /in progress/ }))?.text).toContain('1 in progress')
    expect((await band.find({ type: 'Text', text: /now/ }))?.text).toContain('T-007')
    await band.unmount()

    const pane = await $.ui.mount({ ...PANE, surface })
    expect(await pane.find({ type: 'Text', text: /T-008 Wire the hook/ })).toBeDefined()
    expect(await pane.find({ type: 'Text', text: /T-009 Docs/ })).toBeDefined()
    expect(await pane.find({ type: 'Text', text: /CR-002 Rename a flag/ })).toBeDefined()
    expect(await pane.find({ type: 'Text', text: /CR-001/ })).toBeUndefined()
    expect(await pane.find({ type: 'Text', text: /T-001/ })).toBeUndefined()
    await pane.unmount()
  }
})

test('outside an ai-team project the band draws nothing of its own', async ($, on) => {
  engine(on, false)
  on('ui.render', ($: any, e: any) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  await $.session.start({ cwd: '/work/app', surface: 'terminal', isInteractive: true })
  await $.command.run({ command: 'board' })

  const band = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await band.find({ type: 'Text' }))?.text).toBe('engine')
  await band.unmount()
})
