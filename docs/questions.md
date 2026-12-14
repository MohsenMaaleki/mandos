# Questions and the question timeout

The leader asks you things: an unclear point in a spec, a choice between two designs, whether to accept a review
finding. This page explains how those questions reach you, what happens when you're not there to answer, and how
to change the wait.

## The problem this solves

Claude Code's question dialog has no time limit. Once it opens, the whole session stops until someone clicks an
answer. If the leader asks at 21:30 and you've gone to bed, nothing is built until the morning.

Mandos's rule is that a question never blocks a build. An unanswered question gets a safe answer after a set
time, and the work goes on.

## What happens to an unanswered question

Every question the leader asks has a safe first option:

| Kind of question | Option 1 | What it means |
|---|---|---|
| Sensitive: security, money, personal data, a data migration or deletion, a paid service, a public API, legal wording, cutting an acceptance point, accepting a finding, anything hard to undo | Park it, decide later | The tasks that depend on it wait. Everything else is built. |
| Everything else | Let the advisor decide | A fresh advisor agent reads the project's decisions, architecture, product and design docs and the spec's stated intent, then picks. Its pick is used only when it is highly confident and the choice is easy to undo and settled by the repo. A medium or low confidence pick, a question it finds sensitive or architectural after all, or an `ADVICE=PARK` (neither option is a sound long-term approach) is parked instead, with its reason and the better direction it sees. |

When the time runs out, each open question takes option 1. Nothing sensitive is ever decided without you.

Every question and its outcome is written to `.tasks/DECISIONS.md`. At the end of each run the leader lists two
things: "Waiting for you" (parked questions) and "Decided for you" (what the advisor or the timeout chose), so
you can overrule a choice when you're back.

## Two ways of asking

Which one a project uses depends on whether the `question-timeout` mod is installed on your machine.
`python scripts/factory.py doctor` tells you on its "questions" line.

### With the mod: the click dialog

The leader opens Claude Code's normal dialog with clickable options. If nobody answers within the wait, the mod
closes the dialog and tells the leader that you're away; the leader then applies option 1 to each open question.
Answer in time and nothing is different from a normal dialog.

### Without the mod: plain text and a timer

The leader writes the questions as text with numbered options, starts a background timer and ends its turn. You
answer by typing, for example `D1 2, D3 1`. If the timer fires first, each open question takes option 1.

Without the mod, the guard refuses the dialog, because it would wait forever.

## Installing the mod

Once per machine, from a terminal:

```
claude plugin install question-timeout --marketplace <path to the mandos folder, or owner/repo>
```

The kit's installer offers to run this for you. Start a new Claude Code session afterwards, or run
`/reload-plugins` in an open one.

A mod is code that runs inside Claude Code with your rights, so read it before installing: it is one short file,
[`mods/question-timeout/hooks/register.ts`](../mods/question-timeout/hooks/register.ts). It does one thing: it
watches the question dialog and closes it when the wait is over. It only acts in a folder that has a
`.factory.json` file, so your other projects are untouched.

Nobody can install a mod for you without your approval, and that includes this kit. If you'd rather not install
it, the plain-text way works the same, minus the clicks.

## Changing the wait

The wait is `question_timeout_min` in the project's `.factory.json`, in minutes:

```json
{ "question_timeout_min": 15 }
```

| Value | Effect |
|---|---|
| not set | 15 minutes |
| any number above 0 | that many minutes; decimals work, so `0.5` is 30 seconds |
| `0` | the mod never closes the dialog, and the guard then refuses the dialog; questions go out as plain text and wait until you answer |

It applies to both ways of asking, and each project has its own value. The mod reads the file every time a
question is asked, so a change takes effect at the next question.

### Picking a value

15 minutes is the default because it covers stepping away for a coffee without throwing away a question you
meant to answer, and it costs little when you're really gone: the build loses a quarter of an hour once, then
continues.

- Use a shorter wait, 5 minutes, if you usually answer at once or not at all.
- Use a longer one, 30 to 60 minutes, if your questions tend to need thought or a second person, and you'd
  rather the build waited than have the advisor decide.

A timeout never decides anything sensitive, so a short wait is safe; it only means more small choices are made
for you and listed under "Decided for you".

## Why not Claude Code's own setting

Claude Code has a setting called `askUserQuestionTimeout`. Mandos doesn't rely on it, for three reasons:

- It is a personal setting, so a project can't set it, and it would apply to all your other work too.
- It never starts while Remote Control is connected.
- It doesn't count down while the terminal window has focus, so walking away from an open window stops it.

## If something looks wrong

- **The dialog never closes.** Run `python scripts/factory.py doctor` and read the "questions" line. Then run
  `/plugin` in Claude Code: the line of active mods under the tabs should name `question-timeout`.
- **The leader asks in plain text although the mod is installed.** `question_timeout_min` is `0`, or the mod was
  installed after the session started; start a new session.
- **You want to change an answer the timeout gave.** Tell the leader; the choice is in `.tasks/DECISIONS.md`,
  marked as made on timeout.
