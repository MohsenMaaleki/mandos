# The next-step buttons

A mandos build moves forward on a few short replies: `go`, `trust ok`, `/clear`, `/factory-build`. The
`next-step` mod shows the ones that fit right now as buttons above the prompt box. This page explains where the
buttons come from, what a press does, and what to check when the row doesn't appear.

```
Next: [ /clear ] [ go ]
```

The mod is optional. Without it nothing changes: you type the same replies.

## Where the buttons come from

The mod decides when the leader finishes a turn, when a session starts, and after a `/clear`.

**First, the leader's closing line.** The leader ends a message that waits for you with one line that names
every reply which moves something now:

```
Next: `D2 1` build it in the kit | `D2 2` build it here
```

Options are separated by ` | `, and the reply in backticks at the start of each one becomes a button (two
replies joined by "then" both do). A file or a name later in the same option is not a button. An answer to a
numbered question shows what it means, for example
`D2 1: build it in the kit`. When no reply can move anything, the leader writes
`Next: nothing to reply; waiting for the phone`, and the row is hidden.

**Then, a reply the leader asked for in its own words.** "Reply `go` to start intake on it", "Reply `trust ok`
after reading them", "`/clear`, then reply `go`", or answers written as a list (`- D2 1: ...`). The mod turns
those into buttons, in the order the leader named them. A command with a blank, such as
`/factory-spec <feature>`, becomes a button that fills in `/factory-spec ` and leaves the rest to you.

**Otherwise, the project's state.** When the last message asks for nothing, or the session is new, the mod reads
`.tasks/STATE.md`. The leader keeps its closing line there as `Next step:`, so a new session shows the same
buttons. Without that line the phase decides:

| State | Button | Why |
|---|---|---|
| `Autopilot: on` in `.tasks/AUTOPILOT.md` | `/factory-auto` | An unattended run was interrupted; this continues it. |
| `Phase: intake` | `/factory-intake <the feature's spec>` | Intake hasn't finished. |
| `Phase: build` | `/factory-build` | Continues with the next ready task. |
| `Phase: ship` | `/factory-build ship` | The tasks are built; the feature end is left. |
| `Phase: done`, or no state file | `go`, `/factory-intake <a suggested spec>`, `/factory-spec` | No feature is open. `go` asks the leader to suggest the next one; a spec the leader already suggested goes to intake; `/factory-spec` writes a new spec. |

`go` is offered only when it can start something. When `.tasks/STATE.md` contains an active `Freeze:` line, or when the
leader's pick waits for you (for example `Next feature: docs/specs/rooms.md (intake REFUSE: D2 parked)`), the row leaves
out `go` (and that refused spec's intake) so a click doesn't start a new feature during a freeze or re-trigger a refusal.

At most four buttons are shown. The row is hidden while a turn is running, because the next step isn't known
until the leader stops. While the leader's own background work runs (a builder agent, a background command or
workflow), the row shows only `Next: after the background work (N running)`: that result comes back to the
leader by itself, and the buttons return once every piece has ended.

## Names for `/factory-spec`

`/factory-spec` needs the name of the feature to write a spec for. When you press its button, the command goes
into the prompt box and the row changes to names you can pick:

```
/factory-spec: [ better-auth-upgrade ] [ offline-maps ] back
```

A press fills in the whole command, for example `/factory-spec offline-maps`, and you press Enter. `back`
returns to the steps.

The names are the leader's own suggestions. When no feature is open, the leader picks what to build next and
writes it in `.tasks/STATE.md`, with up to two alternatives:

```
Next feature: better-auth upgrade, no spec yet (suggested 2026-11-16)
Alternatives: offline maps | docs/specs/rooms.md
```

An entry with a spec path already has a spec, so it becomes a `/factory-intake` button on the first row. An entry
without one becomes a name for `/factory-spec`. The mod doesn't invent names: the to-do list mixes features with
things only you can do, and only the leader has sorted them. If nothing is suggested yet, the row says so. Type
the name, or press `go` first and the leader suggests one.

## What a press does

| Button | A press |
|---|---|
| Every button (`go` included) | Puts the text in the prompt box. You press Enter to send it. |

No button sends a prompt by itself, `go` included. That stops a stray click from approving, clearing, or starting work
before you press Enter, and prevents a loop from answering its own suggestions. You always see the exact text before it
is sent.

If the prompt box already holds something you typed, a press doesn't write over it. A short notice tells you to
clear the box first.

## Mouse, keyboard and other screens

- **Mouse:** a click presses a button in Claude Code's fullscreen layout. Turn it on with
  `"tui": "fullscreen"` in `~/.claude/settings.json`. In the classic layout Claude Code doesn't get the click.
- **Keyboard:** ctrl+x, then tab, moves to the row. Tab moves between buttons and Enter presses one.
- **Desktop app, VS Code, mobile app:** the same row, drawn with that app's own buttons.

## Install

Once per machine, from the mandos folder or repository:

```
claude plugin install next-step --marketplace <path to the mandos folder, or owner/repo>
```

Then start a new session or run `/reload-plugins`. To update an existing install after upgrading Mandos:

```
claude plugin marketplace update mandos
claude plugin update next-step@mandos
```

To remove it: `claude plugin uninstall next-step`. The mod (`v0.1.2`) was built and tested on Claude Code 2.1.330+. Mods are an early-access feature of Claude Code, so an older
version may not load it.

## When the row doesn't appear

| What you see | Check |
|---|---|
| No row at all | The session's folder has a `.factory.json` file (the mod only works in mandos projects). `claude plugin list` shows `next-step` as enabled. |
| No row while the leader is working | That's intended. It comes back when the turn ends. |
| "after the background work" instead of buttons | The leader started work in the background (a builder, a gate run). The buttons come back when its last piece reports that it ended. After a `/clear` or a restart the note is gone. |
| The row is there but a click does nothing | The terminal is in the classic layout. Switch to fullscreen, or use ctrl+x tab. |
| A button you expected is missing | The leader didn't put the reply in backticks, so the mod fell back to the state. Type the reply as before. |
| No row after the leader stopped | Its closing line says "nothing to reply": it waits for something only you can do, and the line says what. |
| No names after pressing `/factory-spec` | `.tasks/STATE.md` has no `Next feature:` line with a feature that lacks a spec. Press `go` and the leader suggests one. |
| The row is collapsed to one line | Press ctrl+x ctrl+a, or click `[-]`, to open the band again. |

## What the mod can reach

It is one file, [`mods/next-step/hooks/register.tsx`](../mods/next-step/hooks/register.tsx). It reads
`.factory.json`, `.tasks/STATE.md` and `.tasks/AUTOPILOT.md` in the session's folder, the leader's last message
when a turn ends, and the prompt box before it writes to it. It sends no prompt by itself: every press only fills the
prompt box. It makes no network requests and writes no files.
