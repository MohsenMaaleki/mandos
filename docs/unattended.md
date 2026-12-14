# Runs nobody watches

A mandos build can run for hours while you are away: one feature with `/factory-build all`, or the whole backlog
with `/factory-auto`. This page lists the ways such a run can stop and wait for a person, and what closes each
one.

## Three ways a run waits for you

| What waits | Why | What closes it |
|---|---|---|
| A question dialog | Claude Code's question dialog has no time limit. | The `question-timeout` mod closes it after `question_timeout_min`. Without the mod the leader asks in plain text with a timer. See [questions.md](questions.md). |
| A permission prompt | A command no rule allows asks "allow this?" and stays open. | Start the leader with `claude --settings .claude/unattended.json`. A would-be prompt becomes a refusal, and the leader parks that step and goes on. |
| Auto mode, after several refusals | Auto mode stops deciding by itself after 3 refusals in a row or 20 in a session, and asks you instead. | The same start line. Each refusal is also written to `.tasks/denials.md`, so the leader parks a step that is refused and doesn't try it another way. |

## Auto mode in one paragraph

Since Claude Code 2.1.283 a new session starts in auto mode: a classifier (a second model) approves or refuses
each tool call that no permission rule decides. The kit's deny rules and its guard hook are checked before the
classifier, so the classifier never loosens the kit: it can only refuse more. It is a filter, not a wall, the
same as the guard. The gate and CI are the walls.

Two things about it live in your personal settings (`~/.claude/settings.json`), not in the project, because
Claude Code reads them only from there:

- **`autoMode`**: the text that tells the classifier what is trusted (your repositories, your remotes) and your own
  allow and deny hints. Most people never need to touch it. If auto mode does refuse a push or a pull request
  here, `python scripts/factory.py doctor` says so on its "permission mode" line and checks whether that text
  names this repository; `claude auto-mode config` shows what applies.
- **`permissions.denyInsteadOfPrompting`**: the switch that turns prompts into refusals. In a project's
  `.claude/settings.json` it does nothing. The kit ships it in `.claude/unattended.json` for the start line above.

## Starting an unattended run

```
claude --settings .claude/unattended.json
```

A project that reads folders outside the repository (`"read_only_dirs"`, see [outside-folders.md](outside-folders.md))
starts it with `python scripts/factory.py dirs --launch --settings .claude/unattended.json` instead: it runs
`claude` with an `--add-dir` for each folder, the same in bash, Git Bash, zsh and PowerShell, also for paths with
spaces. Without them, every read there is refused in this mode.

Then give the leader its work (`/factory-auto all`, or `/factory-build all`). Use this start line only when you
leave: with the switch on, the kit's own approval prompts (accepting changed instruction files, a protected
commit) may be refused too, and those steps then wait for you in the "Waiting for you" list.

## What you find when you are back

- **"Waiting for you" and "Decided for you"**, printed at the end of the run and kept in `.tasks/DECISIONS.md`.
- **`.tasks/denials.md`**, one line for each call auto mode refused: the time, the tool, the reason and the start
  of the command. The leader lists these lines in its report and then clears them with
  `python scripts/factory.py denials --clear`.
- **The pull requests.** After it opens one, the leader watches CI and makes one fix round if the run goes red.
  A second red run, or a failure outside the code, is a line under "Waiting for you".

## The leader's stop check

When the leader ends its turn, a hook checks three things and sends it back once if one is open:

| Check | Why |
|---|---|
| A cloud device session is still open | It costs money while it runs. |
| This checkout holds the device lock and no feature is open | No other project can test until it is freed. |
| Autopilot is on and `.tasks/AUTOPILOT.md` has no `Stopped:` line | The morning report should say why the run ended. |

The hook never holds a session open: it speaks once, and each reason names the one command that fixes it.

## If something looks wrong

| What you see | Check |
|---|---|
| The run stopped at a prompt overnight | The session was not started with `--settings .claude/unattended.json`. |
| Pushes or pull requests are refused | `.tasks/denials.md` has the classifier's reason. Then `python scripts/factory.py doctor`, the "permission mode" line: your personal `autoMode` text may not name this repository. |
| The leader keeps being sent back at the end of a turn | Read the reason it prints: it names the open item. It can happen once for each reason, not more. |
| `doctor` warns about the "unattended switch" | The key sits in the project's settings, where it does nothing, or in your personal settings, where it applies to all your work. |
