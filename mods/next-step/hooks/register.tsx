import type { EngineInterface, Register } from 'claude-code'

/** One button of the row. */
export type Step = {
  /** What the button shows. */
  label: string
  /** What a press puts in the prompt box. The person presses Enter: no press sends anything by itself, `go` included,
   *  so a stray click never starts work. */
  text: string
}

/** What the leader stored as the next feature, and its alternatives (`.tasks/STATE.md`). */
export type Suggested = {
  /** Specs that exist and wait for intake: `docs/specs/<feature>.md`. */
  specs: string[]
  /** Features with no spec yet, as names `/factory-spec` takes. */
  names: string[]
}

const MAX_STEPS = 4
const MAX_NAMES = 3
const LABEL_MAX = 34
const NAME_MAX = 48

// Every press only fills the prompt box and waits for Enter: `go`, approvals (`trust ok`), commands that end something
// (`/clear`, `/factory-build ship`) and commands that need a path. A loop that answers its own `go` can't start here.
// The command whose blank the row fills from the leader's suggestions: its press opens the names.
const NAMED = '/factory-spec'

// A reply the leader asked for, in its own words: "Reply `go`", "reply `trust ok` / `skills ok`".
const ASKED =
  /\b(?:reply|answer|say|type)\b[^`\n]{0,24}`([^`\n]{1,40})`(?:\s*(?:or|\/|,)\s*`([^`\n]{1,40})`)?(?:\s*(?:or|\/|,)\s*`([^`\n]{1,40})`)?/gi
// A command the leader named: `/clear`, `/factory-spec <feature>`.
const COMMAND = /`(\/(?:clear|compact|factory-[a-z]+)(?: [^`\n]{0,60})?)`/g
const SPEC_PATH = /docs\/specs\/[^\s()|,;]+\.md/
const NOTHING = /^(?:none|nothing|n\/a|tbd)\b/i
// A backticked item on the leader's closing line: "`D2 1` build it in the kit | `D2 2` build it here"
const REPLY = /`([^`\n]{1,60})`/g
// What may stand between two replies of one option: "`/clear`, then `go`". Anything else makes the next item part of the
// description: "`drop ignore lines` removes the old lines from `.gitignore`" has one reply, not two.
const JOINS = /^[\s,;\/]*(?:(?:and then|or then|and|or|then)\b)?[\s,:]*$/i
// The closing line when no reply moves anything: "Next: nothing to reply; waiting for the phone"
const NOTHING_TO_REPLY = /\bnothing\b/i
// An answer to a question the leader numbered: `D2 1` is question D2, option 1.
const DECISION = /^D\d+ \d+$/
// The same answer as an item of a list: "- D2 1: build it in the kit"
const CHOICE = /^[ \t]*[-*][ \t]*`?(D\d+ \d+)`?[ \t]*[:=-][ \t]*([^\n]*)$/gm
// A pick the leader can't start: "Next feature: docs/specs/x.md (intake REFUSE: D2 parked)"
const STUCK = /\b(?:refused?|parked|blocked|waiting)\b/i
// A feature freeze in .tasks/STATE.md: no new feature (`go`) should be offered while frozen
const FROZEN = /^(?:freeze:.*|.*\bno new features\b.*)$/im

const shorten = (text: string): string => {
  // `/factory-intake docs/specs/login.md` reads as `/factory-intake login`
  const short = text.trim().replace(/(\s)\S*\/([^\s/]+?)(?:\.md)?$/, '$1$2')

  return short.length > LABEL_MAX ? `${short.slice(0, LABEL_MAX - 1)}…` : short
}

const clip = (label: string): string => (label.length > LABEL_MAX ? `${label.slice(0, LABEL_MAX - 1)}…` : label)

const toStep = (raw: string, hint = ''): Step | undefined => {
  // `<feature>` is a blank for the person to fill in: keep what stands before it
  const blank = raw.indexOf('<')
  const text = blank === -1 ? raw.trim() : `${raw.slice(0, blank).trim()} `

  if (text.trim() === '') {
    return undefined
  }

  // an answer says little by itself: `D2 1` reads as `D2 1: build it in the kit`
  const said = hint.replace(/^[\s:=(-]+/, '').replace(/[\s).,;:]+$/, '')
  const label = DECISION.test(text) && said !== '' ? clip(`${text}: ${said}`) : shorten(text)

  return { label, text }
}

const isStep = (step: Step | undefined): step is Step => step !== undefined

/** `better-auth 1.7.14 upgrade` as the name of a spec file: `better-auth-1-7-14-upgrade`. */
export const toName = (words: string): string => {
  const name = words
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')

  if (name.length <= NAME_MAX) {
    return name
  }

  // cut at a word where one ends in the second half; a name that is one long word is cut at the limit
  const cut = name.slice(0, NAME_MAX)
  const at = cut.lastIndexOf('-')

  return at >= NAME_MAX / 2 ? cut.slice(0, at) : cut
}

/**
 * The replies on the last `<name>:` line of `text`, the line the leader closes a message with:
 * "Next: `D2 1` build it in the kit | `D2 2` build it here". Undefined: there is no such line, or it names no
 * reply. Empty: the line says no reply moves anything.
 */
export const stepsNamed = (text: string, name = 'Next'): Step[] | undefined => {
  const lines = [...text.matchAll(new RegExp(`^[ \\t>*_]*${name}:[ \\t*_]*(.*)$`, 'gim'))]
  const line = lines[lines.length - 1]?.[1]

  if (line === undefined) {
    return undefined
  }

  const steps: Step[] = []

  // options are split by `|`: the first backticked item of each is its reply, and so is one joined to it ("then", "or")
  for (const option of line.split('|')) {
    let end = -1 // where this option's last reply ended; -1: none yet

    for (const match of option.matchAll(REPLY)) {
      if (end !== -1 && !JOINS.test(option.slice(end, match.index))) {
        break // a file or a name inside the description, not a reply
      }

      end = match.index + match[0].length
      const step = toStep(match[1] ?? '', option.slice(end).replace(/`/g, ''))

      if (step !== undefined) {
        steps.push(step)
      }
    }
  }

  if (steps.length > 0) {
    return steps
  }

  return NOTHING_TO_REPLY.test(line) ? [] : undefined
}

/** The replies and commands the leader's last message asked for, in the order it named them. */
export const stepsAsked = (answer: string): Step[] => {
  const found: { at: number; raw: string; hint?: string }[] = []

  for (const match of answer.matchAll(ASKED)) {
    let at = match.index

    for (const raw of match.slice(1)) {
      if (raw !== undefined) {
        found.push({ at, raw })
        at += 1
      }
    }
  }

  for (const match of answer.matchAll(COMMAND)) {
    found.push({ at: match.index, raw: match[1] ?? '' })
  }

  for (const match of answer.matchAll(CHOICE)) {
    found.push({ at: match.index, raw: match[1] ?? '', hint: match[2] })
  }

  return found
    .sort((a, b) => a.at - b.at)
    .map(({ raw, hint }) => toStep(raw, hint))
    .filter(isStep)
}

/** The leader's own pick of what comes next, and its alternatives: the `Next feature:` and `Alternatives:` lines. */
export const suggested = (state: string): Suggested => {
  const line = (name: string) => new RegExp(`^${name}:[ \\t]*(.*)$`, 'im').exec(state)?.[1] ?? ''
  const specs: string[] = []
  const names: string[] = []

  for (const item of [line('Next feature'), ...line('Alternatives').split('|')]) {
    const spec = SPEC_PATH.exec(item)?.[0]
    // "better-auth upgrade, no spec yet (suggested 2026-11-16)": the name ends where the remark starts
    const words = (item.split(/[,;(]| - /)[0] ?? '').trim()

    if (spec !== undefined) {
      specs.push(spec)
    } else if (/[a-z0-9]/i.test(words) && !NOTHING.test(words)) {
      names.push(toName(words))
    }
  }

  return { specs: [...new Set(specs)], names: [...new Set(names)].slice(0, MAX_NAMES) }
}

/** What fits the project's state when the leader asked for nothing: `.tasks/STATE.md` and the autopilot file. */
export const stepsForState = (state: string, autopilot: string): Step[] => {
  const phase = /^Phase:[ \t]*([a-z]+)/im.exec(state)?.[1]?.toLowerCase()
  const spec = /(?:^|[ \t])Spec:[ \t]*`?([^\s`()]+?\.md)`?/im.exec(state)?.[1]
  const rawFeature = /^Feature:[ \t]*`?([^\s`,;]+)`?/im.exec(state)?.[1]
  const cand =
    spec ??
    (rawFeature === undefined || /^(?:-|none|n\/a)$/i.test(rawFeature)
      ? undefined
      : rawFeature.endsWith('.md')
        ? rawFeature
        : `docs/specs/${rawFeature.split('/').at(-1)}.md`)
  const feature = cand !== undefined && !cand.includes('..') && !cand.startsWith('/') ? cand : undefined
  const pick = /^Next feature:[ \t]*(.*)$/im.exec(state)?.[1] ?? ''
  // the leader's own closing line, kept in the state file for a session that starts without a message. Undefined: no
  // such line, or one that names no reply (`Next step: -`), so the phase decides. Empty: the line says there is nothing
  // to reply (`Next step: nothing to reply; waiting for the phone`), and that stands as it does on the closing line.
  const named = stepsNamed(state, 'Next step')
  // no feature is open: `go` asks the leader for the next one, a suggested spec goes to intake, a new one is written
  let texts = ['go', ...suggested(state).specs.map(spec => `/factory-intake ${spec}`), `${NAMED} <feature>`]

  if (FROZEN.test(state)) {
    texts = texts.filter(text => text !== 'go')
  }

  if (STUCK.test(pick)) {
    // the pick waits for the person: `go` and its intake would only be refused again
    const stuck = SPEC_PATH.exec(pick)?.[0]

    texts = texts.filter(text => text !== 'go' && text !== `/factory-intake ${stuck}`)
  }

  if (/^Autopilot:[ \t]*on\b/im.test(autopilot)) {
    texts = ['/factory-auto']
  } else if (named !== undefined) {
    return named // its replies, or none: a line that says "nothing" gets no step made up for it
  } else if (phase === 'intake' && feature !== undefined) {
    texts = [`/factory-intake ${feature}`]
  } else if (phase === 'build') {
    texts = ['/factory-build']
  } else if (phase === 'ship') {
    texts = ['/factory-build ship']
  }

  return texts.map(text => toStep(text)).filter(isStep)
}

// A background task's end, as its notification reports it: `<task-id>b42</task-id> ... <status>completed</status>`
const NOTIFICATION = /<task-id>([^<\s]+)<\/task-id>[\s\S]*?<status>([^<\s]+)<\/status>/g
const ENDED = /^(?:completed|failed|killed|stopped|cancelled|canceled|error)$/i

/** The ids of the background tasks a notification text reports as ended (running and progress reports are not). */
export const endedTasks = (text: string): string[] =>
  [...text.matchAll(NOTIFICATION)].filter(m => ENDED.test(m[2] ?? '')).map(m => m[1] ?? '')

/** The id of the background work a tool call started: a command's task id, a background agent's or workflow's id. */
export const startedTask = (result: unknown): string | undefined => {
  if (typeof result !== 'object' || result === null) {
    return undefined
  }

  const r = result as { backgroundTaskId?: unknown; status?: unknown; agentId?: unknown; taskId?: unknown }

  if (typeof r.backgroundTaskId === 'string') {
    return r.backgroundTaskId
  }

  if (r.status === 'async_launched' || r.status === 'remote_launched') {
    return typeof r.agentId === 'string' ? r.agentId : typeof r.taskId === 'string' ? r.taskId : undefined
  }

  return undefined
}

/** The id of the background work a `TaskStop` call stopped: it ends with no notification. */
export const stoppedTask = (tool: string, result: unknown): string | undefined => {
  if (tool !== 'TaskStop' || typeof result !== 'object' || result === null) {
    return undefined
  }

  const id = (result as { task_id?: unknown }).task_id

  return typeof id === 'string' ? id : undefined
}

/** A stored row's text: its text blocks, and a tool result's text, joined. */
export const rowText = (content: readonly unknown[]): string =>
  content
    .map(block => {
      const b = block as { type?: unknown; text?: unknown; content?: unknown }

      if (typeof b.text === 'string') return b.text
      if (typeof b.content === 'string') return b.content
      if (Array.isArray(b.content)) return rowText(b.content)

      return ''
    })
    .join('\n')

const unique = (steps: Step[]): Step[] =>
  steps.filter((step, i) => steps.findIndex(other => other.text.trim() === step.text.trim()) === i).slice(0, MAX_STEPS)

/** Asks for the row to be drawn again. Never throws: a redraw that can't be asked for fails no hook and no press. */
const invalidate = ($: Pick<EngineInterface, 'ui'>): void => {
  try {
    $.ui.invalidate('ui.render')
  } catch {
    // no surface to redraw: the next drawing reads the row's state as it stands
  }
}

export const register: Register = on => {
  let steps: Step[] = []
  let names: string[] = []
  let isProject = false // the session's folder is a mandos project (it has a .factory.json)
  let isNaming = false // the row shows names for `/factory-spec`, not the steps
  const filled = new Set<string>() // what this row put in the prompt box: only that may be written over
  // The leader's background work still running (commands, agents, workflows): until it ends, a step is not the
  // person's to take, so the row says what it waits for instead of offering buttons.
  const running = new Map<string, number>() // id -> when it started
  // A notification can be lost (a crash, a format the row doesn't read): an agent the engine lists as ended is dropped
  // at the leader's next turn, and anything older than this is dropped too, so the note can't stay for good.
  const RUNNING_MAX_MS = 3 * 60 * 60 * 1000
  const prune = async (list: () => Promise<readonly { id: string; status: string }[]>): Promise<void> => {
    const now = Date.now()
    for (const [id, at] of running) {
      if (now - at > RUNNING_MAX_MS) running.delete(id)
    }
    try {
      const ended = new Set((await list()).filter(a => ['completed', 'failed', 'killed'].includes(a.status)).map(a => a.id))
      for (const id of [...running.keys()]) if (ended.has(id)) running.delete(id)
    } catch {
      // no list here: the age limit above still holds
    }
  }

  const refresh = async (
    read: (path: string) => Promise<unknown>,
    redraw: () => void,
    answer: string,
  ): Promise<void> => {
    const text = (path: string) => read(path).then(String, () => '')

    isProject = false
    isNaming = false
    filled.clear()

    // never throws: the hooks below call it after `next(e)` has run, and a failure there has nothing to fall back to
    try {
      await read('.factory.json') // rejects where there is none: not a mandos project, no row
      isProject = true
      const state = await text('.tasks/STATE.md')
      // the leader's closing `Next:` line decides; then a reply it asked for in its own words; then the state
      const named = stepsNamed(answer)
      const asked = named ?? stepsAsked(answer)
      const closed = named !== undefined && named.length === 0 // "Next: nothing to reply": no row
      steps = unique(asked.length > 0 || closed ? asked : stepsForState(state, await text('.tasks/AUTOPILOT.md')))
      names = suggested(state).names
    } catch {
      steps = []
      names = []
    }

    try {
      redraw()
    } catch {
      // no surface to redraw: the next drawing reads `steps` as it stands
    }
  }

  on('session.start', async ($, e, next) => {
    const started = await next(e)
    running.clear() // a new session (or a reload) waits on no notification from before
    await refresh(path => $.fs.read(path), () => invalidate($), '')

    return started
  })

  on('turn.complete', async ($, e, next) => {
    const completed = await next(e)

    // an agent's turn is not the leader's: only the main loop's last message asks the person for something
    if (e.agentId === undefined) {
      await prune(() => $.agent.list())
      await refresh(path => $.fs.read(path), () => invalidate($), e.isAborted ? '' : e.answer)
    }

    return completed
  })

  on('tool.call', async ($, e, next) => {
    const ran = await next(e)

    // only the leader's own background work: an agent's commands are the agent's to wait for
    if (e.agentId === undefined && ran.deny === undefined) {
      const id = startedTask(ran.result)

      if (id !== undefined) {
        running.set(id, Date.now())
        invalidate($)
      }

      // work the leader stopped sends no notification of its end
      const stopped = stoppedTask(e.tool, ran.result)

      if (stopped !== undefined && running.delete(stopped)) {
        invalidate($)
      }
    }

    return ran
  })

  const dropEnded = (text: string, redraw: () => void): void => {
    if (running.size > 0 && endedTasks(text).filter(id => running.delete(id)).length > 0) {
      redraw()
    }
  }

  // a notification that starts a turn of its own comes in as a prompt
  on('prompt.submit', async ($, e, next) => {
    if (e.origin.kind === 'task-notification') {
      dropEnded(e.text, () => invalidate($))
    }

    return next(e)
  })

  // one delivered into a running turn comes in as a row the engine attaches (`queued_command`), with no prompt
  on('session.append', async ($, e, next) => {
    if (e.agentId === undefined && running.size > 0) {
      dropEnded(rowText(e.message.content), () => invalidate($))
    }

    return next(e)
  })

  on('session.end', async ($, e, next) => {
    // a /clear: what the leader last asked for went with the conversation
    if (e.reason === 'clear') {
      running.clear()
      await refresh(path => $.fs.read(path), () => invalidate($), '')
    }

    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, ($, e, next) => {
    if (!isProject || e.props.hasSurvey || e.props.isWorking) {
      return next(e)
    }

    const { Box, Button, Text } = $.ui.resolve(e)

    // before the steps: the note says what the leader waits for also when there is nothing to reply
    if (running.size > 0) {
      return (
        <Box gap={1}>
          <Text dimColor>
            Next: after the background work ({running.size} running). Its result comes back to the leader by itself.
          </Text>
        </Box>
      )
    }

    if (steps.length === 0) {
      return next(e)
    }

    /** Puts `text` in the prompt box, unless the person typed something there. True when the box took it. */
    const fill = async (text: string, label: string): Promise<boolean> => {
      try {
        const draft = (await $.prompt.read()).text.trim()

        if (draft !== '' && !filled.has(draft)) {
          $.ui.toast(`The prompt box has text in it. Clear it, then press "${label}" again.`)

          return false
        }

        if ((await $.prompt.fill({ text })).isFilled) {
          filled.add(text.trim())

          return true
        }
      } catch {
        // the box was not written: say what to type, as below
      }

      try {
        $.ui.toast(`Type: ${text.trim()}`)
      } catch {
        // no toast either: the press did nothing, and it must not fail for that (nobody awaits it)
      }

      return false
    }

    const show = (naming: boolean): void => {
      isNaming = naming
      invalidate($)
    }

    const press = async (step: Step): Promise<void> => {
      // `/factory-spec` needs a name: the row offers the ones the leader suggested
      if ((await fill(step.text, step.label)) && step.text.trim() === NAMED) {
        show(true)
      }
    }

    if (isNaming) {
      return (
        <Box gap={1}>
          <Text dimColor>{NAMED}:</Text>
          {names.map(name => (
            <Button
              key={name}
              label={name.length > LABEL_MAX ? `${name.slice(0, LABEL_MAX - 1)}…` : name}
              onPress={() => void fill(`${NAMED} ${name}`, name)}
            />
          ))}
          {names.length === 0 ? <Text dimColor>type the feature's name (nothing is suggested yet)</Text> : null}
          <Button key="back" label="back" plain onPress={() => show(false)} />
        </Box>
      )
    }

    return (
      <Box gap={1}>
        <Text dimColor>Next:</Text>
        {steps.map(step => (
          <Button
            key={step.text.trim()}
            label={step.label}
            variant={step.text === 'go' ? 'primary' : 'secondary'}
            onPress={() => void press(step)}
          />
        ))}
      </Box>
    )
  })
}
