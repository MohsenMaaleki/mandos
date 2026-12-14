# next-step

A Claude Code mod for [mandos](../../README.md) projects. It draws a row of buttons above the prompt box with
the next step of the build, so you click instead of typing:

```
Next: [ /clear ] [ go ]
```

## What it does

When the leader finishes a turn, the mod looks for the next step in three places, in this order:

1. **The leader's closing line.** A mandos leader ends a message that waits for you with a line such as
   ``Next: `D2 1` build it in the kit | `D2 2` build it here``. The reply in backticks at the start of each option becomes a button. When the
   line says "nothing to reply", the row is hidden.
2. **What the leader asked for in its own words.** If its last message says "Reply `go`", "reply `trust ok`",
   names a command such as `/clear`, or lists answers (`- D2 1: ...`), those become the buttons, in the order the
   leader named them.
3. **The project's state.** If the leader asked for nothing, the mod reads `.tasks/STATE.md`. A `Next step:` line
   with replies in backticks gives the buttons, and one that says "nothing to reply" hides the row, as the closing
   line does. Without either the phase decides:

   | State | Button |
   |---|---|
   | Autopilot is on | `/factory-auto` |
   | `Phase: intake` | `/factory-intake <the feature's spec>` |
   | `Phase: build` | `/factory-build` |
   | `Phase: ship` | `/factory-build ship` |
   | `Phase: done`, or no feature yet | `go`, `/factory-intake <a suggested spec>` and `/factory-spec` |

`go` is left out when the leader's pick waits for you (its `Next feature:` line says refused, parked or
blocked), because it would only be refused again.

The row shows at most four buttons. It is hidden while a turn is running. While the leader's background work
runs (a builder agent, a background command), the row shows only a dim "after the background work" note: the
result goes back to the leader by itself, so no step is yours to take yet. In a folder without a
`.factory.json` file the mod does nothing.

**Names for `/factory-spec`.** That command needs the name of the feature. When you press its button, the row
changes to the features the leader suggested and that have no spec yet:

```
/factory-spec: [ better-auth-upgrade ] [ offline-maps ] back
```

A press fills in the whole command, for example `/factory-spec offline-maps`. The names come from the
`Next feature:` and `Alternatives:` lines the leader writes in `.tasks/STATE.md`. With nothing suggested the row
says so, and you type the name. `back` returns to the steps.

## What a press does

- **Every button puts its text in the prompt box** and waits for you to press Enter, `go` included: nothing
  starts work without your Enter, so the leader can't loop on its own suggestions. That covers approvals
  (`trust ok`), commands that end something (`/clear`, `/factory-build ship`) and commands that need a name or a
  path after them. A stray click can't approve or clear anything.
- If you have already typed something in the prompt box, a press leaves it alone and tells you so.

## Mouse and keyboard

A mouse click works in Claude Code's fullscreen layout (`"tui": "fullscreen"` in `~/.claude/settings.json`). In
any layout, press ctrl+x then tab to move to the row, then Tab and Enter. The desktop app, the VS Code extension
and the mobile app draw the same row with their own buttons.

## Install

```
claude plugin install next-step --marketplace <path to the mandos folder, or owner/repo>
```

Then start a new Claude Code session, or run `/reload-plugins`. It was built and tested on Claude Code 2.1.330.
Mods are an early-access feature of Claude Code, so an older version may not load it.

## What it can reach

A mod runs with your rights, so check before you install. This one is a single file,
[`hooks/register.tsx`](hooks/register.tsx). It reads three files in the session's folder (`.factory.json`,
`.tasks/STATE.md`, `.tasks/AUTOPILOT.md`), reads the leader's last message when a turn ends, and reads the prompt
box before it writes to it. It sends no prompt by itself: every press only fills the prompt box. It makes no network
requests and writes no files. `claude plugin validate mods/next-step` lists the same.

## Tests

```
claude plugin test mods/next-step
```

More: [docs/next-step.md](../../docs/next-step.md).
