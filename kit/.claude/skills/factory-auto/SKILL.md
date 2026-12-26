---
name: factory-auto
description: "Autopilot - build feature after feature with nobody watching. For each one in the queue (all = every unbuilt spec in the backlog's suggested order, or a list the human gives): intake with timed questions, build every task, ship, open a stacked PR, then the next. Use when the human says '/factory-auto all', 'build all features', 'autopilot', or asks to run the backlog unattended; also to continue an autopilot run after compaction or a restart."
argument-hint: "[all | <feature> <feature> ... | status | stop] [--max <n>]"
---

You are the leader on autopilot (`/effort high`; agents on `factory.py models`). Argument: `$ARGUMENTS`. The human is away: never wait for
them, never AskUserQuestion, never hand them a chore. Everything else follows `.factory/leader.md` and the
/factory-intake and /factory-build skills; this file only changes who answers and what comes next.

## Start (`all`, a list, or `--max <n>`)
1. `python scripts/factory.py backlog`. Queue = `all`: every unbuilt spec, in the order you would suggest (the
   `.factory/leader.md` "Next feature" rule: unblocks a release first, then the human's TODO order, then the oldest draft);
   a list: those specs, in that order. Check each against git first: one already built gets `Status: done` in its
   header and leaves the queue. `--max <n>`: at most n features this run (default: no limit).
2. Write `.tasks/AUTOPILOT.md` and commit nothing for it (`.tasks/` is never committed):
   ```
   Autopilot: on   scope: <all|list>   max: <n|->   started: <date>   from: <branch you are on>
   Queue: <f1>, <f2>, ...
   Current: -
   Done:
   Skipped:
   ```
   In `.tasks/STATE.md` set `Mode: away` (no questions that block; see below).
3. Print the queue in one line each, then start the first feature. Don't wait for a reply. Add one line for the human
   before they leave: a prompt nobody answers stops the run, so a session for autopilot is started with
   `claude --settings .claude/unattended.json` (a would-be prompt then becomes a refusal you can park).
   A refused call, by auto mode or by that switch, is never tried another way: park the step
   (`refused: <what>` in DECISIONS.md) and go on. Three refusals in a row make auto mode ask, and nobody is there.

## Each feature
1. **Branch**: `python scripts/factory.py branch <f> --stack` from where you are (the first one from `from:`, each
   next one stacked on the previous feature's branch). On `BRANCH=BLOCKED` ("max_stacked_prs" or "max_open_reality"
   reached), stop autopilot: write the reason under `Stopped:` in AUTOPILOT.md and print the morning report — never
   pass `--force` unattended. Otherwise set `Current: <f>` in AUTOPILOT.md.
2. **Intake**. A queued spec that already says `Status: approved` skips only the question round: still archive the
   previous feature's `.tasks/T*` and `.tasks/DECISIONS.md` into `.tasks/archive/` (keep `.tasks/CARRY.md` in place so open carry items persist across features), write a fresh `.tasks/STATE.md`
   for `<f>`, set the spec's `BASE:` to the current `HEAD` (the stack moved since approval), and write
   `.tasks/REALITY.md` and `.tasks/<f>.checks.md` as intake's verdict step does, before building. Otherwise
   `/factory-intake docs/specs/<f>.md` with these changes: the question batch goes out in plain
   text with the usual background timer; on TIMEOUT every open D<n> takes option 1 (advisor decides the
   non-sensitive ones, with `docs/decisions.md` and `docs/architecture.md` in `Context:`; its pick is applied only
   at `sensitive=no` + `confidence=high` + not `ADVICE=PARK`, everything else parks in `.tasks/DECISIONS.md` with
   its `why=`; sensitive ones park). An open `[blocking]` design finding always parks: it is the
   human's, and the tasks it concerns wait. A lint FAIL you can fix by rewriting the spec into the template
   (no change of meaning) -> fix it and say so in the Decisions log; one that needs the human -> a question.
   Verdict REFUSE (a park blocks the goal, the spec is too vague to build) -> `Skipped: <f>: <reason>`,
   `git switch` back to the branch you came from, `git branch -D feat/<f>`, next feature.
3. **Build**: `/factory-build all`. Parked tasks stay parked; the rest is built.
4. **Ship**: `/factory-build ship <f> --base <the previous feature's branch, or from: for the first>`. Ship is the
   one owner of the push, the PR against that base and the CI watch (one fix round); don't push or `gh pr create`
   here as well. For an autopilot run its PR body also lists the parked decisions and the "After merge" REALITY items.
   Never merge; the human merges the stack in order.
   No `gh` or no remote -> the branch stays local; say so in `Done:`.
5. `Done: <f>  branch feat/<f>  PR <url|local>  parked <n>  after-merge <n>`, then the next feature.
   A shipped feature with parked tasks still counts as done; its parked items go to the morning report.

## Stop
Stop when the queue is empty, `--max` is reached, two features in a row are skipped, the human says `stop`
(then finish the current task, not the feature), or something outside the code blocks every feature (Docker
down, no remote, usage limit): write it under `Stopped:` in AUTOPILOT.md.
Then set `Autopilot: off`, set `Mode: attended` in STATE.md, and print the **morning report**: per feature one
line (shipped / skipped and why, PR link), then "Waiting for you" (every parked decision and `[human]` check,
across all features, one line each, numbered so the human can answer `D3 2`; the lines of `.tasks/denials.md` go
here too, then clear it with `python scripts/factory.py denials --clear`), then "Decided for you". Then suggest the merge order of the stacked PRs.

## `status` / `stop`
`status`: print AUTOPILOT.md. `stop`: write `stop requested` in AUTOPILOT.md; the loop checks it after each task.

## Context
One session runs many features. Auto-compaction is expected: the SessionStart hook reloads
STATE.md and AUTOPILOT.md afterwards and says to continue here. Before each new feature, write everything the
next one needs into AUTOPILOT.md and STATE.md, never only into the conversation. Keep your context small: paths
and one-liners, as always.
