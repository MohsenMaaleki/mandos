# question-timeout

A Claude Code mod for [mandos](../../README.md) projects. Claude Code's question dialog waits forever for an
answer; this mod closes it after a set time, so a build doesn't stop overnight because someone asked a question
and nobody was there.

## What it does

When Claude opens a question dialog in a folder that has a `.factory.json` file, the mod starts a timer. If you
answer, nothing changes. If the time runs out, the mod closes the dialog and tells Claude that nobody answered:
apply the safe first option, park anything sensitive, and continue.

In a folder without `.factory.json` the mod does nothing.

## Install

```
claude plugin install question-timeout --marketplace <path to the mandos folder, or owner/repo>
```

Then start a new Claude Code session, or run `/reload-plugins`. It needs Claude Code 2.1.287 or later.

## Settings

One setting, in the project's `.factory.json`:

```json
{ "question_timeout_min": 15 }
```

The value is in minutes. Leave it out for 15. Set `0` to turn the timeout off for that project.

## What it can reach

A mod runs with your rights, so check before you install. This one is a single file,
[`hooks/register.ts`](hooks/register.ts). It hooks one event, the question dialog's tool call, reads one file,
`.factory.json` in the session's folder, and starts one timer. It makes no network requests and writes no files.
`claude plugin validate mods/question-timeout` lists the same.

## Tests

```
claude plugin test mods/question-timeout
```

More about how mandos asks questions: [docs/questions.md](../../docs/questions.md).
