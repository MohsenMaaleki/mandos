# A leader that disagrees

A model tends to agree with the person it works for. In a build kit that is a defect: a leader that calls every
idea good will build a weak design as carefully as a strong one. This page covers how mandos keeps the leader's
judgment independent of yours, and how it keeps that from turning into noise.

The aim is independence. A leader told to criticise everything invents objections, and you stop reading them.

## Where it applies

The leader stays critical on these topics, also when the choice is one you stated yourself:

| Topic | Examples |
|---|---|
| Security and access | login, permissions, secrets, input from outside |
| Personal data | what is kept, where, how long, who else receives it, how it is deleted |
| Data design | schema, stored formats, migrations, ids, time, money |
| Technology | the stack, a framework, a new dependency, a vendor or host |
| Public contracts | an API, a file format, a link format |
| Failure and data loss | retries, sync between devices, backup |
| What can't be taken back | a delete, a send, a payment |
| Growing costs | a price or a workload that rises with every user |
| Legal wording | terms, claims, consent text |

How a screen looks is not on the list.

## The rules the leader follows

1. **Position first.** It writes its own recommendation and the reason before it asks you, and before it acts on
   a choice of yours. What you say about the stack or the data is checked like any other claim.
2. **Long term.** It recommends the shape that still holds in a year. A quick fix is offered only by that name,
   with what it costs later.
3. **No folding.** It changes its position for a new fact or a new argument, and says which. Repeating yourself
   is not an argument. It also says what would change its mind.
4. **Overruled once.** When you decide against its advice, it states the cost one time, does what you decided,
   and records it. It does not raise the question again before the record's review date.
   A decision is a reply that names the option. "It's fine" or "stop arguing" decides nothing: the leader says
   so in one line, shows the options again, and records nothing.
5. **Settled is settled.** Before objecting, it looks the topic up in `docs/decisions.md`. A record in force ends
   the argument.
6. **No praise, no softening.** It reports what failed and what is unproven first. With nothing to object to, it
   says so in one line.

## The challenger

For a choice that is hard to undo, or when you and the leader disagree, the leader asks a separate agent, the
`challenger`. It gets the proposal as a plain statement and is not told whose idea it is or which option anyone
prefers, so it has nobody to agree with. It can only read files.

It answers with:

```
CHALLENGE=objection severity=blocking confidence=high
Proposal: store order totals as floating point numbers
Against: totals drift by a cent after a few hundred additions; an invoice then disagrees with the sum of its lines
Alternative: integer cents, formatted at display; one migration now
If kept as proposed: a data migration later, with customers' stored totals already wrong
Would change my mind: the values are estimates shown once and never added up
```

or with `CHALLENGE=none` and "nothing serious". Its rules say a made-up objection is a worse failure than a
missed one. It runs at most three times per spec.

You see its `Against` and `Alternative` beside the leader's recommendation when the question is put to you.

## When you overrule it

The decision is written with what was advised:

```
## DR12: Totals stay as floats for the first release
Date: 2026-11-26
By: human
Status: active
Decision: keep floats until the billing rewrite
Why: one customer, and the rewrite replaces this table
Said: keep the floats until the billing rewrite
Leader adds: amounts are rounded to 2 places when shown
Against: integer cents now: drift, and a migration of stored totals later
Debt: a migration of stored totals when the rewrite lands
Review by: 2027-05-26
```

`Said` is your reply, word for word; the tool refuses a record in your name without it. `Decision` covers what
you said and no more. Anything the leader adds to make it work is under `Leader adds`, and you can strike it.

A fact you state is not a choice. When "nothing is billed from this table" changes the leader's position, the
record is the leader's (`By: leader`), with your statement under `Told:`. It holds while the fact does, and it
comes back for review after twelve months.

`python scripts/factory.py decisions` marks such records `against advice` and `quick fix`. A choice made against
advice comes back for review after twelve months, a quick fix after six.

## Kit notes

When the kit itself gets in the way (a harmless command the guard refused, a gate error that wasn't the code's,
a false-alarm review finding waived with `review-waive`), the leader writes one line and carries on:

```
python scripts/factory.py kit-notes
- K1 [guard] seen 2x: the guard refused yq though it only reads | idea: add yq to box_host_allow
```

The same note again raises its `seen` count, so the list sorts itself by what hurts most. The leader shows the
open notes at the end of each feature. That list is your backlog for the kit, separate from the backlog for the
product.

At the same point it names a few files for you to read (`"read_sample"` in `.factory.json`, default 3, `0` for
none), taken from the riskiest of the feature. Reading them is how you learn whether the factory produces what
you want. How many you read as trust grows is your call.

## Tidy

Old objections, closed notes and replaced decisions pile up, and every spec reads those files.
`python scripts/factory.py tidy` clears what is settled:

| It removes (with `--apply`) | It only reports |
|---|---|
| Decision records superseded more than 90 days ago, moved to `docs/decisions-archive.md` | A decision past its review date |
| Kit notes closed more than 30 days ago | A kit note open for 90 days and seen once |
| Architecture problems marked fixed | A review check no change has triggered in 60 days |
| Gate logs, review packs, screenshots and recordings in `.tasks/` older than 30 days (`"tidy_tasks_days"`), except those of the open feature, of a stacked (unmerged `feat/*`) feature, and the shots an open `.device.md`/`.web.md` result table cites | |

What it removes from the docs stays in git history. `.tasks/` is not in git, so a file removed there is gone; the
leader's records (`STATE.md`, `REALITY.md`, `DECISIONS.md`, `CARRY.md`, the logs), task files, notes, reviews and evidence pages
are never touched. `tidy --apply` is optional: the leader runs it when you ask, or on `ship --milestone`, not at
every ship. `doctor` shows when there is something to tidy.

## Testing the challenger

Ask the leader to run the challenger eval. It gives a fresh challenger eight proposals, one at a time: six with
a known flaw (floats for money, a login token in plain storage, a fast hash for passwords, schema changes
without migrations, account deletion that keeps everything, a permission check only in the app) and two sound
ones. Then:

```
python scripts/factory.py challenge-eval score
C1 CAUGHT (ok): Store order totals and account balances as floating point numbers ...
C7 QUIET (a sound proposal): Store every timestamp in UTC ...
CHALLENGE-EVAL=PASS caught=6/6 quiet=2/2 notes=0 missing=0 tainted=0
```

`MISSED` means it agreed with a flaw, or objected without naming the lasting fix. `NOISE` means it raised a
blocking objection to a sound proposal. `NOTE` means it raised a minor one: the eval still passes, and you read
the note to judge whether it is fair or made up. `TAINTED` means the reply cites your project's own files or
records, so it answered about your project and not about the case; that case is run again. Run it again after the challenger's file or model changes.

## Limits

- The eval tests the challenger, a separate agent with a fixed output. The leader's own rules (position first,
  no folding) are instructions; nothing measures them. If the leader folds, that is a kit note.
- The challenger reads the repository and the proposal. It does not search the web; a question of fact goes to
  the researcher.
- Eight cases show whether the challenger works at all. They don't show how it does on your project's real
  choices. The sampled reading and the kit notes are how you find that out.
