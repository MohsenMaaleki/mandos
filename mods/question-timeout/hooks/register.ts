import type { Register } from 'claude-code'

// A question dialog has no time limit of its own: the session waits until someone answers.
// In a mandos project (a folder with .factory.json) this closes the dialog after
// "question_timeout_min" (15 when the key is absent, 0 turns it off) and tells Claude to go on
// with the safe option. Any other project is left alone.

const DEFAULT_MINUTES = 15
const TIMED_OUT = Symbol('timed out')

const minutesFor = async (read: (path: string) => Promise<unknown>): Promise<number> => {
  let text: unknown
  try {
    text = await read('.factory.json')
  } catch {
    return 0 // not a mandos project
  }
  try {
    // a number only: `null`, `""` or `false` is a mistake, not a 0 (the same rule as scripts/factory.py)
    const set = (JSON.parse(String(text)) as Record<string, unknown>).question_timeout_min
    return typeof set === 'number' && Number.isFinite(set) && set >= 0 ? set : DEFAULT_MINUTES
  } catch {
    return DEFAULT_MINUTES
  }
}

export const register: Register = on => {
  on('tool.call', { tool: 'AskUserQuestion' }, async ($, e, next) => {
    const minutes = await minutesFor(path => $.fs.read(path))
    if (minutes === 0) return next(e)

    let stop = () => {}
    const timedOut = new Promise<typeof TIMED_OUT>(resolve => {
      try {
        // a timer longer than 2^31-1 ms (about 24.8 days) would fire at once: a huge value means "almost never"
        const timer = $.clock.after(Math.min(Math.round(minutes * 60_000), 2_147_483_647), () => resolve(TIMED_OUT))
        // called on the timer: `cancel` taken off it would run without its `this`
        stop = () => timer.cancel()
      } catch {
        // no timer: the dialog waits for an answer, as it does without the mod
      }
    })

    // The wait is inside next(e), the dialog itself, so it does not count against this hook's own time. It is opened here
    // and nowhere else: a failure of the dialog goes on as it is, and the `.catch` below does not ask for a second one.
    const dialog = next(e)
    let first: Awaited<typeof dialog> | typeof TIMED_OUT
    try {
      first = await Promise.race([dialog, timedOut])
    } finally {
      // answered, failed or timed out: the timer has nothing left to do
      try {
        stop()
      } catch {
        // the timer fires into a race that is over
      }
    }
    if (first !== TIMED_OUT) return first
    dialog.catch(() => {}) // closed below while still pending: its rejection has nobody left to handle it

    const asked = e.questions?.length ?? 0
    const wait = minutes >= 1 ? `${minutes} min` : `${Math.round(minutes * 60)} s`
    try {
      $.ui.log(`no answer in ${wait}: the question was closed and the work goes on`)
    } catch {
      // no log here: the answer below still goes back
    }
    // Returning while next(e) is still pending closes the dialog.
    return {
      deny:
        `Nobody answered within ${wait}, so the dialog was closed (${asked} question${asked === 1 ? '' : 's'}). ` +
        'The person is away. Do not ask again now. For each question: if it is sensitive (money, security, ' +
        'privacy, legal, data loss, anything hard to undo), park it in .tasks/DECISIONS.md and work on what does ' +
        'not depend on it; otherwise apply option 1, the safe default, and record that choice as made on timeout. ' +
        'Then continue.',
    }
    // If this hook ever fails, the dialog simply behaves as it does without the mod. Before the dialog was opened, it is
    // opened here, once. After that it is never opened again: answering nothing leaves this hook out, and what its one
    // dialog settled to (an answer, or the error it failed with) stands.
  }).catch(($, e, next) => (next.called ? undefined : next(e)))
}
