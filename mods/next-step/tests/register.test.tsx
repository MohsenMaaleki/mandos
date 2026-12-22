import { describe, expect, test, tier } from 'claude-code/testing'
import type { TestBody } from 'claude-code/testing'

import { endedTasks, register, rowText, startedTask, stepsForState, stoppedTask, toName } from '../hooks/register'

tier('user')

const BAND = {
  plugin: 'next-step',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 100,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

type Files = Record<string, string>
type On = Parameters<TestBody>[1]

/** Stands for the engine: a project folder, a prompt box, and what was sent or said. */
const project = (on: On, files: Files, draft = '') => {
  const seen = { sent: [] as string[], filled: [] as string[], toasts: [] as string[], box: draft, redraws: 0 }

  on('fs.read', (_, e) => {
    // the engine hands the path on absolute, against the session's folder
    const path = e.path.replaceAll('\\', '/')
    const text = Object.entries(files).find(([name]) => path.endsWith(`/${name}`))?.[1]

    if (text === undefined) {
      throw new Error('ENOENT')
    }

    return { value: text }
  })
  on('ui.invalidate', () => {
    seen.redraws += 1

    return { value: undefined }
  })
  on('ui.toast', (_, e) => {
    seen.toasts.push(e.text)

    return { value: undefined }
  })
  on('prompt.read', () => ({ value: { text: seen.box, cursor: seen.box.length } }))
  on('prompt.fill', (_, e) => {
    seen.filled.push(e.text)
    seen.box = e.text

    return { isFilled: true, text: e.text, cursor: e.text.length }
  })
  on('prompt.submit', (_, e) => {
    seen.sent.push(e.text)

    return { text: e.text, origin: e.origin }
  })
  on('turn.complete', (_, e) => ({ text: e.answer }))
  // a Bash call answers as the engine does for one sent to the background
  on('tool.call', () => ({
    result: { stdout: '', stderr: '', interrupted: false, backgroundTaskId: 'b42' },
  }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.end', (_, e) => ({ sessionId: e.sessionId }))

  return seen
}

const MANDOS = { '.factory.json': '{}' }
const state = (phase: string): Files => ({
  ...MANDOS,
  '.tasks/STATE.md': `Feature: docs/specs/login.md      BASE: abc\nPhase: ${phase}\nNext step: -\n`,
})
const leaderSays = (answer: string) =>
  ({ answer, durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' }) as const

describe('the reply the leader asked for', () => {
  test('`go` fills the prompt box and waits for Enter, on every surface', async ($, on) => {
    const seen = project(on, MANDOS)
    await $.turn.complete(leaderSays('Next: docs/specs/login.md. Reply `go` to start intake on it, or name another.'))

    for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
      const ui = await $.ui.mount({ ...BAND, surface })
      await ui.press({ key: 'go' })
      await ui.unmount()
    }

    expect(seen.filled).toEqual(['go', 'go', 'go', 'go'])
    expect(seen.sent).toEqual([])
  })

  test('`/clear`, then `go`: in the order named, and /clear only fills the box', async ($, on) => {
    const seen = project(on, state('done'))
    await $.turn.complete(leaderSays('Shipped, PR #12. `/clear`, then reply `go` and I start intake on it.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    const labels = (await ui.findAll({ type: 'Button' })).map(button => button.text)
    await ui.press({ key: '/clear' })

    expect(labels).toEqual(['/clear', 'go'])
    expect(seen.filled).toEqual(['/clear'])
    expect(seen.sent).toEqual([])
    await ui.unmount()
  })

  test('an approval is never sent by a press', async ($, on) => {
    const seen = project(on, MANDOS)
    await $.turn.complete(leaderSays('These files steer every session. Reply `trust ok` / `skills ok` after reading.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: 'trust ok' })
    await ui.press({ key: 'skills ok' })

    expect(seen.filled).toEqual(['trust ok', 'skills ok'])
    expect(seen.sent).toEqual([])
    await ui.unmount()
  })

  test('a blank in a command is left for the person to fill', async ($, on) => {
    const seen = project(on, MANDOS)
    await $.turn.complete(leaderSays('Installed. Run `/clear`, then `/factory-spec <feature>` to write the first spec.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: '/factory-spec' })

    expect(seen.filled).toEqual(['/factory-spec '])
    await ui.unmount()
  })

  test('what the person typed is not written over', async ($, on) => {
    const seen = project(on, MANDOS, 'half a thought')
    await $.turn.complete(leaderSays('Done. `/clear` when you are ready.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: '/clear' })

    expect(seen.filled).toEqual([])
    expect(seen.toasts.length).toBe(1)
    await ui.unmount()
  })

  test("an agent's last message changes nothing", async ($, on) => {
    project(on, state('build'))
    await $.turn.complete(leaderSays('Working on T03.'))
    await $.turn.complete({ ...leaderSays('Reply `go`.'), agentId: 'a1' })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.findAll({ type: 'Button' })).map(button => button.text)).toEqual(['/factory-build'])
    await ui.unmount()
  })
})

describe("the leader's closing line", () => {
  const refused = {
    ...MANDOS,
    '.tasks/STATE.md':
      'Feature: docs/specs/login.md      BASE: abc\nPhase: done\nNext feature: docs/specs/rooms.md (intake REFUSE 2026-11-23: D2 parked)\n',
  }
  const drawn = async (ui: { findAll: (query: { type: 'Button' }) => Promise<readonly { text: string }[]> }) =>
    (await ui.findAll({ type: 'Button' })).map(button => button.text)

  test('its replies are the buttons, and an answer waits in the prompt box', async ($, on) => {
    const seen = project(on, refused)
    await $.turn.complete(
      leaderSays(
        'VERDICT: REFUSE. D2 is still parked. `go` starts nothing yet.\n\nNext: `D2 1` build it in the kit | `D2 2` build it here',
      ),
    )

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    const labels = await drawn(ui)
    await ui.press({ key: 'D2 1' })

    expect(labels).toEqual(['D2 1: build it in the kit', 'D2 2: build it here'])
    expect(seen.filled).toEqual(['D2 1'])
    expect(seen.sent).toEqual([])
    await ui.unmount()
  })

  test('answers written as a list are found without the line', async ($, on) => {
    project(on, refused)
    await $.turn.complete(
      leaderSays(
        "go can't start anything yet. To unblock it, reply with one of:\n\n- D2 1: build it in the kit, in a session opened there.\n- `D2 2`: waive the no-code rule and build it here.\n\nThe phone still doesn't show up.",
      ),
    )

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await drawn(ui)).toEqual(['D2 1: build it in the kit, in a s…', 'D2 2: waive the no-code rule and …'])
    await ui.unmount()
  })

  test('a file named in the description is not a button', async ($, on) => {
    project(on, refused)
    await $.turn.complete(
      leaderSays(
        'Done.\n\nNext: `drop ignore lines` removes the old kit lines from `.gitignore`/`.gitattributes` | otherwise waiting for the phone and the API token',
      ),
    )

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await drawn(ui)).toEqual(['drop ignore lines'])
    await ui.unmount()
  })

  test('two replies joined by "then" are both buttons', async ($, on) => {
    project(on, refused)
    await $.turn.complete(leaderSays('Shipped.\n\nNext: `/clear`, then `go` starts intake on `rooms` | `/factory-spec <feature>` writes a new spec'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await drawn(ui)).toEqual(['/clear', 'go', '/factory-spec'])
    await ui.unmount()
  })

  test('"nothing to reply" shows no row', async ($, on) => {
    project(on, refused)
    await $.turn.complete(leaderSays('The checks wait for the phone.\n\nNext: nothing to reply; waiting for the phone.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    await ui.unmount()
  })

  test('a pick that waits for the person offers no `go` and no intake', async ($, on) => {
    project(on, refused)
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await drawn(ui)).toEqual(['/factory-spec'])
    await ui.unmount()
  })

  test('the same line in the state file gives the buttons of a new session', async ($, on) => {
    project(on, {
      ...MANDOS,
      '.tasks/STATE.md': `${refused['.tasks/STATE.md']}Next step: \`D2 1\` build it in the kit | \`D2 2\` build it here\n`,
    })
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await drawn(ui)).toEqual(['D2 1: build it in the kit', 'D2 2: build it here'])
    await ui.unmount()
  })

  test('"nothing to reply" in the state file shows no row in a new session', async ($, on) => {
    project(on, {
      ...MANDOS,
      '.tasks/STATE.md':
        'Feature: docs/specs/login.md      BASE: abc\nPhase: build\nNext step: nothing to reply; waiting for the phone\n',
    })
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    await ui.unmount()
  })
})

describe('the step that fits the state', () => {
  const cases = [
    ['intake', ['/factory-intake login'], '/factory-intake docs/specs/login.md'],
    ['build', ['/factory-build'], '/factory-build'],
    ['ship', ['/factory-build ship'], '/factory-build ship'],
    ['done', ['go', '/factory-spec'], '/factory-spec '],
  ] as const

  for (const [phase, labels, filled] of cases) {
    test(`Phase: ${phase}`, async ($, on) => {
      const seen = project(on, state(phase))
      await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

      const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
      const drawn = (await ui.findAll({ type: 'Button' })).map(button => button.text)
      await ui.press({ key: filled.trim() })

      expect(drawn).toEqual([...labels])
      expect(seen.filled).toEqual([filled])
      expect(seen.sent).toEqual([])
      await ui.unmount()
    })
  }

  test('autopilot on: continue the run', async ($, on) => {
    project(on, { ...state('build'), '.tasks/AUTOPILOT.md': 'Autopilot: on\nQueue: a, b\n' })
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.findAll({ type: 'Button' })).map(button => button.text)).toEqual(['/factory-auto'])
    await ui.unmount()
  })

  test('after a /clear the old ask is gone and the state decides', async ($, on) => {
    project(on, state('done'))
    await $.turn.complete(leaderSays('Shipped. `/clear`, then reply `go`.'))
    await $.session.end({ reason: 'clear', sessionId: 's1', resume: { id: 's1' } })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.findAll({ type: 'Button' })).map(button => button.text)).toEqual(['go', '/factory-spec'])
    await ui.unmount()
  })

  test('`Next step: nothing` is an answer of its own: no step is made up from the phase', () => {
    const texts = (state: string, autopilot = '') => stepsForState(state, autopilot).map(step => step.text)

    for (const phase of ['intake', 'build', 'ship', 'done']) {
      expect(stepsForState(`Feature: docs/specs/login.md\nPhase: ${phase}\nNext step: nothing\n`, '')).toEqual([])
    }

    expect(stepsForState('Next step: nothing to reply; waiting for the phone\n', '')).toEqual([])
    // a line that names no reply, and no line at all, are not that: the phase decides
    expect(texts('Phase: build\nNext step: -\n')).toEqual(['/factory-build'])
    expect(texts('Phase: build\n')).toEqual(['/factory-build'])
    expect(texts('Phase: done\n')).toEqual(['go', '/factory-spec '])
    // and an autopilot run still comes first
    expect(texts('Phase: build\nNext step: nothing\n', 'Autopilot: on\n')).toEqual(['/factory-auto'])
  })

  test('inline STATE.md headers (`Feature: <slug>   Spec: docs/specs/<slug>.md`) resolve in intake', () => {
    const inline = 'Feature: login   Spec: docs/specs/login.md   Branch: feat/login\nPhase: intake\nNext step: -\n'
    expect(stepsForState(inline, '')).toEqual([{ label: '/factory-intake login', text: '/factory-intake docs/specs/login.md' }])
    expect(stepsForState('Feature: login\nPhase: intake\n', '')).toEqual([
      { label: '/factory-intake login', text: '/factory-intake docs/specs/login.md' },
    ])
    expect(stepsForState('Feature: -\nPhase: intake\n', '').map(step => step.text)).not.toContain('/factory-intake -.md')
  })
})

describe('names for /factory-spec', () => {
  const done = (lines: string): Files => ({
    ...MANDOS,
    '.tasks/STATE.md': `Feature: docs/specs/login.md      BASE: abc\nPhase: done\n${lines}\n`,
  })
  const buttons = async (ui: { findAll: (query: { type: 'Button' }) => Promise<readonly { text: string }[]> }) =>
    (await ui.findAll({ type: 'Button' })).map(button => button.text)

  test("the leader's pick and its alternatives become buttons, and a press fills the whole command", async ($, on) => {
    const seen = project(
      on,
      done(
        'Next feature: better-auth 1.7.14 upgrade, no spec yet (suggested 2026-11-16)\nAlternatives: Offline maps | docs/specs/rooms.md',
      ),
    )
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    let ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    const first = await buttons(ui)
    const before = seen.redraws
    await ui.press({ key: '/factory-spec' })
    const asked = seen.redraws - before
    await ui.unmount()

    // the redraw the press asked for, as the engine would run it
    ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    const named = await buttons(ui)
    await ui.press({ key: 'offline-maps' })

    expect(first).toEqual(['go', '/factory-intake rooms', '/factory-spec'])
    expect(asked).toBe(1)
    expect(named).toEqual(['better-auth-1-7-14-upgrade', 'offline-maps', 'back'])
    expect(seen.filled).toEqual(['/factory-spec ', '/factory-spec offline-maps'])
    expect(seen.sent).toEqual([])
    await ui.unmount()
  })

  test('back returns to the steps', async ($, on) => {
    project(on, done('Next feature: Offline maps (suggested 2026-11-16)'))
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    let ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: '/factory-spec' })
    await ui.unmount()
    ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: 'back' })
    await ui.unmount()
    ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await buttons(ui)).toEqual(['go', '/factory-spec'])
    await ui.unmount()
  })

  test('nothing suggested: no name is made up', async ($, on) => {
    project(on, done('Next feature: none buildable by the factory; the open items are yours (suggested 2026-11-20)'))
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    let ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: '/factory-spec' })
    await ui.unmount()
    ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await buttons(ui)).toEqual(['back'])
    expect((await ui.find({ type: 'Text', text: /nothing is suggested/ }))?.text).toContain('type the feature')
    await ui.unmount()
  })

  test('a long name is cut at a word, and one long word at the limit', () => {
    expect(toName('Offline maps')).toBe('offline-maps')
    expect(toName('a'.repeat(60))).toBe('a'.repeat(48))
    expect(toName(`x ${'b'.repeat(60)}`)).toBe(`x-${'b'.repeat(46)}`)
    expect(toName('sync every open document with the server when the phone is online')).toBe('sync-every-open-document-with-the-server-when')
  })

  test('the names also open from a command the leader named', async ($, on) => {
    project(on, done('Next feature: Offline maps (suggested 2026-11-16)'))
    await $.turn.complete(leaderSays('No spec for it yet. Run `/factory-spec <feature>` to write one.'))

    let ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
    await ui.press({ key: '/factory-spec' })
    await ui.unmount()
    ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await buttons(ui)).toEqual(['offline-maps', 'back'])
    await ui.unmount()
  })
})

describe('no row', () => {
  test('outside a mandos project', async ($, on) => {
    project(on, {})
    await $.turn.complete(leaderSays('Reply `go`.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    await ui.unmount()
  })

  test('while the leader waits on background work: a note, no buttons', async ($, on) => {
    project(on, MANDOS)
    await $.turn.complete(leaderSays('The builder runs in the background. Reply `go` when it is back.'))
    await $.tool.call({ tool: 'Bash', command: 'bash scripts/gate.sh T01', run_in_background: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    expect((await ui.find({ type: 'Text', text: /background work \(1 running\)/ }))?.text).toContain('after the background work')
    await ui.unmount()
  })

  test('the note also stands where the leader has nothing to ask', async ($, on) => {
    project(on, MANDOS)
    await $.turn.complete(leaderSays('The builder runs.\n\nNext: nothing to reply; waiting for the builder.'))
    await $.tool.call({ tool: 'Bash', command: 'bash scripts/gate.sh T01', run_in_background: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.find({ type: 'Text', text: /background work \(1 running\)/ }))?.text).toContain('after the background work')
    await ui.unmount()
  })

  test('outside a mandos project background work shows no note', async ($, on) => {
    project(on, {})
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
    await $.tool.call({ tool: 'Bash', command: 'npm run dev', run_in_background: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect(await ui.find({ type: 'Text', text: /background work/ })).toBeUndefined()
    await ui.unmount()
  })

  test('work the engine lists as ended no longer holds the row, even without its notification', async ($, on) => {
    project(on, MANDOS)
    on('agent.list', () => ({ value: [{ id: 'b42', description: 'build', type: 'implementer', status: 'completed' }] }))
    await $.tool.call({ tool: 'Bash', command: 'bash scripts/gate.sh T01', run_in_background: true })
    await $.turn.complete(leaderSays('The builder is back. Reply `go`.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.find({ type: 'Button' }))?.text).toBe('go')
    await ui.unmount()
  })

  test('an end notification delivered into a running turn frees the row', async ($, on) => {
    project(on, MANDOS)
    await $.tool.call({ tool: 'Bash', command: 'grep -rl x .', run_in_background: true })
    // the engine attaches it to the running turn as a `queued_command` row: no prompt.submit
    await $.session.append({
      message: {
        type: 'attachment',
        name: 'queued_command',
        role: 'user',
        isMeta: true,
        content: [
          {
            type: 'text',
            text: '<task-notification>\n<task-id>b42</task-id>\n<status>completed</status>\n<summary>x</summary>\n</task-notification>',
          },
        ],
      },
      door: 'attachment',
      origin: { kind: 'engine' },
      uuid: 'u1',
    })
    await $.turn.complete(leaderSays('Done. Reply `go`.'))

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.find({ type: 'Button' }))?.text).toBe('go')
    await ui.unmount()
  })

  test("an agent's background command is not the leader's: the buttons stay", async ($, on) => {
    project(on, MANDOS)
    await $.turn.complete(leaderSays('Reply `go`.'))
    await $.tool.call({ tool: 'Bash', command: 'sleep 5', run_in_background: true, agentId: 'a1' })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })

    expect((await ui.find({ type: 'Button' }))?.text).toBe('go')
    await ui.unmount()
  })

  test('which background work started, and which ended', () => {
    expect(startedTask({ stdout: '', backgroundTaskId: 'b42' })).toBe('b42')
    expect(startedTask({ status: 'async_launched', agentId: 'a7', description: 'build' })).toBe('a7')
    expect(startedTask({ status: 'async_launched', taskId: 'w1' })).toBe('w1')
    expect(startedTask({ stdout: 'done', interrupted: false })).toBeUndefined()
    expect(startedTask(undefined)).toBeUndefined()

    const note = (id: string, status: string) =>
      `<task-notification>\n<task-id>${id}</task-id>\n<status>${status}</status>\n<summary>x</summary>\n</task-notification>`
    expect(endedTasks(note('b42', 'completed') + note('a7', 'killed') + note('m1', 'running'))).toEqual(['b42', 'a7'])
    expect(endedTasks('Reply `go`.')).toEqual([])

    expect(stoppedTask('TaskStop', { message: 'stopped', task_id: 'b42', task_type: 'local_bash' })).toBe('b42')
    expect(stoppedTask('Bash', { task_id: 'b42' })).toBeUndefined()
    expect(rowText([{ type: 'text', text: 'a' }, { type: 'tool_result', content: [{ type: 'text', text: 'b' }] }])).toBe('a\nb')
  })

  test('while a turn is running', async ($, on) => {
    project(on, state('build'))
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface: 'terminal', props: { ...BAND.props, isWorking: true } })

    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    await ui.unmount()
  })
})

// What the engine of a test never does is made here: a `$` whose `ui.invalidate` and `ui.toast` throw at the call (a
// hook of the test's that throws beneath them never reaches the mod). The hooks are the ones `register` gives to `on`,
// run by hand, and the row is read off the tree the render hook returns.
describe('a surface that takes no redraw and no toast', () => {
  type Hook = ($: unknown, e: unknown, next: (e: unknown) => unknown) => unknown
  type Drawn = { type?: unknown; props?: { label?: unknown; onPress?: unknown }; children?: unknown; onPress?: unknown }

  /** One registration of the mod, with a state of its own: runs its hook on `event`. */
  const hooks = () => {
    const found = new Map<string, Hook>()

    register(
      ((event: string, ...rest: unknown[]) => {
        found.set(event, rest.at(-1) as Hook)

        return { catch: () => {} }
      }) as never,
      {} as never,
    )

    return async (event: string, $: unknown, e: unknown, beneath: unknown = undefined): Promise<unknown> => {
      const hook = found.get(event)

      if (hook === undefined) {
        throw new Error(`the mod has no hook on ${event}`)
      }

      return hook($, e, async () => beneath)
    }
  }

  /** A project folder and a prompt box behind a `$` that refuses every redraw and every toast by throwing. */
  const surface = (files: Files, box: { isBroken?: boolean } = {}) => {
    const seen = { redraws: 0, toasts: [] as string[], filled: [] as string[] }
    const $ = {
      fs: {
        read: async (path: string) => {
          const text = Object.entries(files).find(([name]) => path === name || path.endsWith(`/${name}`))?.[1]

          if (text === undefined) {
            throw new Error('ENOENT')
          }

          return text
        },
      },
      prompt: {
        read: async () => ({ text: '', cursor: 0 }),
        fill: async (e: { text: string }) => {
          if (box.isBroken === true) {
            throw new Error('no prompt box')
          }

          seen.filled.push(e.text)

          return { isFilled: true, text: e.text, cursor: e.text.length }
        },
      },
      ui: {
        invalidate: () => {
          seen.redraws += 1
          throw new Error('no surface')
        },
        toast: (text: string) => {
          seen.toasts.push(text)
          throw new Error('no toast')
        },
        resolve: () => ({ Box: 'Box', Button: 'Button', Text: 'Text' }),
      },
    }

    return { $, seen }
  }

  type Run = ReturnType<typeof hooks>

  const buttonsOf = (node: unknown): Drawn[] => {
    if (Array.isArray(node)) {
      return node.flatMap(buttonsOf)
    }

    if (typeof node !== 'object' || node === null) {
      return []
    }

    const element = node as Drawn

    return element.type === 'Button' ? [element] : buttonsOf(element.children)
  }

  /** What the render hook draws now: its tree, or what is beneath it where it draws no row. */
  const drawn = (run: Run, $: unknown) =>
    run('ui.render', $, { props: { hasSurvey: false, isWorking: false } }, 'no row')

  /** The row's Buttons as the render hook draws them now. */
  const row = async (run: Run, $: unknown) => buttonsOf(await drawn(run, $))

  const labels = (buttons: Drawn[]) => buttons.map(button => button.props?.label)

  /** Presses the Button labelled `label`, as its `onPress` is called: synchronously, awaited by nobody. */
  const press = (buttons: Drawn[], label: string): void => {
    const button = buttons.find(one => one.props?.label === label)
    const onPress = button?.onPress ?? button?.props?.onPress

    if (typeof onPress !== 'function') {
      throw new Error(`no Button "${label}" in the row: ${labels(buttons).join(', ')}`)
    }

    onPress({})
  }

  /** Lets what a press left running end: nothing here waits on a clock. */
  const settled = async (): Promise<void> => {
    for (let turn = 0; turn < 100; turn += 1) {
      await Promise.resolve()
    }
  }

  const start = { cwd: '/', surface: 'terminal', isInteractive: true }
  const bash = { tool: 'Bash', command: 'bash scripts/gate.sh T01', run_in_background: true }
  const background = (id: string) => ({ result: { stdout: '', stderr: '', interrupted: false, backgroundTaskId: id } })
  const ended = (id: string) =>
    `<task-notification>\n<task-id>${id}</task-id>\n<status>completed</status>\n<summary>x</summary>\n</task-notification>`
  const append = (text: string) => ({ message: { content: [{ type: 'text', text }] } })

  test('a redraw that fails breaks no hook: each one still answers with what ran beneath it', async () => {
    const run = hooks()
    const { $, seen } = surface(state('build'))
    await run('session.start', $, start, { cwd: '/' })

    // tool.call: background work starts, then the leader stops it
    const started = background('b1')
    const stopped = { result: { message: 'stopped', task_id: 'b1', task_type: 'local_bash' } }
    expect(await run('tool.call', $, bash, started)).toBe(started)
    expect(JSON.stringify(await drawn(run, $))).toContain('after the background work') // counted all the same
    expect(await run('tool.call', $, { tool: 'TaskStop', task_id: 'b1' }, stopped)).toBe(stopped)
    expect(labels(await row(run, $))).toEqual(['/factory-build'])

    // prompt.submit: the end of the work comes as a notification that starts a turn
    await run('tool.call', $, bash, background('b2'))
    const sent = { text: ended('b2'), origin: { kind: 'task-notification' } }
    expect(await run('prompt.submit', $, sent, sent)).toBe(sent)
    expect(labels(await row(run, $))).toEqual(['/factory-build'])

    // session.append: it comes as a row attached to a running turn
    await run('tool.call', $, bash, background('b3'))
    const appended = { uuid: 'u1' }
    expect(await run('session.append', $, append(ended('b3')), appended)).toBe(appended)
    expect(labels(await row(run, $))).toEqual(['/factory-build'])

    // one at the start of the session, one for each piece of work started, one for each ended
    expect(seen.redraws).toBe(7)
  })

  test('a press that can ask for no redraw still opens the names, and `back` closes them', async () => {
    const run = hooks()
    const { $, seen } = surface({
      ...MANDOS,
      '.tasks/STATE.md': 'Phase: done\nNext feature: Offline maps (suggested 2026-11-16)\n',
    })
    await run('session.start', $, start, { cwd: '/' })

    press(await row(run, $), '/factory-spec')
    await settled()
    const named = await row(run, $)
    press(named, 'back')

    expect(seen.filled).toEqual(['/factory-spec '])
    expect(labels(named)).toEqual(['offline-maps', 'back'])
    expect(labels(await row(run, $))).toEqual(['go', '/factory-spec'])
    expect(seen.redraws).toBe(3) // the start of the session, the names opened, the names closed
  })

  // A press is awaited by nobody: one that failed here would end the file with "a rejection nothing handled".
  test('a press that can neither fill the prompt box nor toast fails nothing', async () => {
    const run = hooks()
    const { $, seen } = surface(state('build'), { isBroken: true })
    await run('session.start', $, start, { cwd: '/' })

    press(await row(run, $), '/factory-build')
    await settled()

    expect(seen.filled).toEqual([])
    expect(seen.toasts).toEqual(['Type: /factory-build'])
    expect(labels(await row(run, $))).toEqual(['/factory-build'])
  })
})
