import { describe, expect, mock, test, tier } from 'claude-code/testing'

import { register } from '../hooks/register'

tier('user')

const ASK = {
  tool: 'AskUserQuestion' as const,
  questions: [
    {
      question: 'Which one?',
      header: 'Pick',
      multiSelect: false,
      options: [
        { label: 'Safe', description: 'the safe default' },
        { label: 'Other', description: 'something else' },
      ],
    },
  ],
}

describe('register', () => {
  test('an unanswered dialog is closed after the project timeout', async ($, on) => {
    const clock = mock.clock(on)
    on('fs.read', () => ({ value: '{"question_timeout_min": 2}' }))
    on('tool.call', () => new Promise(() => {})) // the dialog: nobody answers

    const asking = $.tool.call(ASK)
    await clock.settle()
    await clock.advance(2 * 60_000)
    const result = await asking

    expect(result.deny).toContain('Nobody answered within 2 min')
    expect(result.deny).toContain('option 1')
  })

  test('an answer in time passes through unchanged', async ($, on) => {
    mock.clock(on)
    on('fs.read', () => ({ value: '{}' }))
    on('tool.call', () => ({ result: { answers: { 'Which one?': 'Safe' } } }))

    const result = await $.tool.call(ASK)

    expect(result.deny).toBe(undefined)
  })

  test('outside a mandos project the dialog is left alone', async ($, on) => {
    let waits = 0
    on('fs.read', () => {
      throw new Error('ENOENT')
    })
    on('clock.after', () => {
      waits += 1
      return { value: undefined }
    })
    on('tool.call', () => ({ result: { answers: {} } }))

    await $.tool.call(ASK)

    expect(waits).toBe(0)
  })

  for (const value of ['null', '""', 'false', '"5"', '-1']) {
    test(`question_timeout_min ${value} is not a number of minutes: the default applies`, async ($, on) => {
      const clock = mock.clock(on)
      on('fs.read', () => ({ value: `{"question_timeout_min": ${value}}` }))
      on('tool.call', () => new Promise(() => {}))

      const asking = $.tool.call(ASK)
      await clock.settle()
      await clock.advance(15 * 60_000)

      expect((await asking).deny).toContain('Nobody answered within 15 min')
    })
  }

  test('a dialog that fails after it was closed is asked once and breaks nothing', async ($, on) => {
    const clock = mock.clock(on)
    let opened = 0
    let fail = (_: Error) => {}
    on('fs.read', () => ({ value: '{"question_timeout_min": 1}' }))
    on('ui.log', () => {
      throw new Error('no log')
    })
    on('tool.call', () => {
      opened += 1

      return new Promise((_, reject) => {
        fail = reject
      })
    })

    const asking = $.tool.call(ASK)
    await clock.settle()
    await clock.advance(60_000)
    const result = await asking
    fail(new Error('the dialog was closed'))
    await clock.settle()

    expect(result.deny).toContain('Nobody answered within 1 min')
    expect(opened).toBe(1)
  })

  test('question_timeout_min 0 turns the timeout off', async ($, on) => {
    let waits = 0
    on('fs.read', () => ({ value: '{"question_timeout_min": 0}' }))
    on('clock.after', () => {
      waits += 1
      return { value: undefined }
    })
    on('tool.call', () => ({ result: { answers: {} } }))

    await $.tool.call(ASK)

    expect(waits).toBe(0)
  })

  test('a dialog that fails before the timeout is asked once, and its timer is stopped', async ($, on) => {
    let opened = 0
    let stopped = 0
    on('fs.read', () => ({ value: '{"question_timeout_min": 1}' }))
    // the timer's wait: it is held until the timeout, and the engine aborts it when the mod cancels the timer
    on(
      'clock.after',
      (_, _e, next) =>
        new Promise<never>(() => {
          next.signal.addEventListener('abort', () => {
            stopped += 1
          })
        }),
    )
    on('tool.call', () => {
      opened += 1

      return Promise.reject(new Error('the dialog broke'))
    })

    await expect($.tool.call(ASK)).rejects.toThrow()

    expect(opened).toBe(1)
    expect(stopped).toBe(1)
  })
})

// What the engine of a test never hands a hook is made here: a `next` that replays nothing, so each call of it is one
// more dialog, and a timer whose `cancel` needs its `this`. The hook and its `.catch` handler are the ones `register`
// gives to `on`, run by hand.
describe('the hook, run by hand', () => {
  type Hook = ($: unknown, e: unknown, next: unknown) => unknown

  const registered = (): { hook: Hook; fallback: Hook } => {
    const found: { hook?: Hook; fallback?: Hook } = {}

    register(
      ((...args: unknown[]) => {
        found.hook = args.at(-1) as Hook

        return {
          catch: (handler: Hook) => {
            found.fallback = handler
          },
        }
      }) as never,
      {} as never,
    )

    if (found.hook === undefined || found.fallback === undefined) {
      throw new Error('the mod registered no hook, or one without a `.catch` handler')
    }

    return { hook: found.hook, fallback: found.fallback }
  }

  /** A timer as a class makes one: `cancel` reads `this`, so taken off its timer and called bare it throws. */
  class Timer {
    stopped = 0

    cancel(): void {
      if (!(this instanceof Timer)) {
        throw new TypeError('cancel was called without its timer')
      }

      this.stopped += 1
    }
  }

  /** A mandos project with a timeout of one minute, and the timer its `clock.after` hands out. */
  const engine = (timer: Timer) => ({
    fs: { read: async () => '{"question_timeout_min": 1}' },
    clock: { after: () => timer },
    ui: { log: () => {} },
  })

  /** What `next` carries into a `.catch` handler: whether the hook had opened the dialog, and why it failed. */
  const caught = <N extends object>(next: N, called: boolean) =>
    Object.assign(next, { called, error: { kind: 'throw', message: 'the hook failed', budget: 1_000 } })

  test('a dialog that failed is not opened again, by the hook or by its `.catch` handler', async () => {
    const { hook, fallback } = registered()
    const timer = new Timer()
    let opened = 0
    const next = () => {
      opened += 1

      // the first dialog breaks; a second call would put a second one in front of the person, and that one answers
      return opened === 1 ? Promise.reject(new Error('the dialog broke')) : Promise.resolve({ result: { answers: {} } })
    }

    // the dialog's own error goes on as it is
    await expect(hook(engine(timer), ASK, next)).rejects.toThrow('the dialog broke')
    // the hook failed after it opened the dialog: the engine asks its `.catch` handler, and says so
    const answer = await fallback(engine(timer), ASK, caught(next, true))

    expect(opened).toBe(1)
    expect(answer).toBeUndefined() // the hook is left out: what its one dialog settled to stands
    expect(timer.stopped).toBe(1)
  })

  test('a failure before the dialog was opened still opens it, once', async () => {
    const { fallback } = registered()
    const answer = { result: { answers: { 'Which one?': 'Safe' } } }
    let opened = 0
    const next = () => {
      opened += 1

      return Promise.resolve(answer)
    }

    expect(await fallback(engine(new Timer()), ASK, caught(next, false))).toBe(answer)
    expect(opened).toBe(1)
  })

  test('the timer is stopped by a call on the timer itself: `cancel` keeps its `this`', async () => {
    const { hook } = registered()
    const timer = new Timer()
    const answer = { result: { answers: { 'Which one?': 'Safe' } } }

    expect(await hook(engine(timer), ASK, () => Promise.resolve(answer))).toBe(answer)
    expect(timer.stopped).toBe(1)
  })
})
