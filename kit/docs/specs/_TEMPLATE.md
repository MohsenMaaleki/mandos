# <feature title>

Status: draft | intake | approved        BASE: <sha, written by intake>

## Goal
<One paragraph: what exists when this is done, for whom, and the one thing it must never do.>

## Non-goals
- <explicitly out of scope>

## Evidence
<Claims about the current code cite files so intake can check them: `src/api/auth.ts:42`.>
- Current behaviour: `path/to/file.ts:12` does X

## Acceptance
<Each line is checkable; the task graph maps every one to a test, a gate step, or a reality item.>
- A1: <user does X> -> <observable result>

## UI / UX                 (required when the feature changes screens/UI; delete if backend-only)
Design context: DESIGN.md (or docs/design-system.md)    Surface mode: Operate | Persuade | Read | Experience
Screens / routes: <list from docs/feature-map.md>
Required states: loading, empty, error (with recovery), disabled, long-text / overflow
Viewports / platforms: <e.g. Web 1440x900 + 390x844 | Android + iOS safe-area/keyboard>
Accessibility: <contrast >= 4.5:1, keyboard/focus, tap targets >= 44px, labels/testIDs>
Visual pipeline: <every layer that draws pixels, end to end: components/CSS, self-hosted fonts, server-rendered overlays / video or image annotators, media endpoints (thumbnails, crops)>
Visual prototype: <approved (.tasks/prototype/<feature>.html or note) | skipped: <minor tweak>>   (new screens / redesigns: one throwaway static HTML preview the human signs off before the build)

## Design notes
<What this design rests on, so nobody researches or argues it twice. `none: <why>` when nothing applies.>
Decisions reused: DR3, DR7                       (docs/decisions.md; `factory.py decisions find <topic>`)
Versions: react 19.1.0, zod 4.0.5                (`factory.py versions <package>`: the versions this design is for)
Intent / tie-breakers: <optional: how to break tradeoffs, e.g. long-term modularity > small diff, future compatibility>
Rejected alternatives: <optional: approaches already ruled out in planning and why>
Research: <question> -> <answer in one line> (<link>, read <date>)
Challenged: <a hard-to-undo choice> -> <the strongest case against it, and the alternative | no serious objection>
- DF1 [blocking] src/db/schema.ts: totals are stored as floats | why: rounding drifts and a later fix is a data migration | should be: integer cents, formatted at display | cost: one migration now, 3 files | source: DR7
- DF2 [note] src/api/orders.ts: a retried request creates a second order | why: users on a bad network get charged twice | should be: an idempotency key per request | cost: small | source: https://stripe.com/blog/idempotency
<[blocking] = hard to undo later, a security problem, or a cost that grows with every feature built on it. Intake
asks the human about each one and writes its outcome at the end of the line: `-> DR<n>`, `-> accepted: <who, why>`
or `-> cut`. A [note] is applied as written and listed for the human after the build.>

## Invariants            (rules that hold for every input, not just the examples above; delete if none)
<Anything the feature says is true "for any", "always" or "never" over data, dates, money, sync or state, and any
two parts of the app that must agree. Each one names its test and its task. The gate reads the test and wants it
seen failing once with the protection removed. Three kinds:
`property test`: generated inputs (fast-check, hypothesis, or a seeded generator in the test file).
`exhaustive test`: every case of a small, closed set, with the number of cases asserted.
`model check`: a TLA+ model for a rule about order or timing; optional, needs scripts/gate.model.cmd.
`covers: <paths>` at the end of a line names the files the rule protects (default: the task's owns).>
- I1: for any reminder and any current time, the due date shown equals the date the alarm is set for -> property test `due date matches the scheduled alarm` (T03)
- I2: for every plan and every billing period, the price shown is the price charged -> exhaustive test `price shown is the price charged` (T03)

## Threat notes            (required when any task is S1 or S2; delete otherwise)
Assets: <what an attacker wants>
Entry points: <endpoints, uploads, webhooks, CLI args, files read, env>
Trust boundaries: <where untrusted becomes trusted; who may call what>
- T02 (S2): replayed webhook -> verify signature + timestamp window -> test_webhook_replay_rejected
Invariants: <"user A can never read user B's rows"> -> <test that asserts it>

## One-way doors           (irreversible product actions: emails/notifications, billing, hard deletes, publishing; delete if none)
<Each line names the action, its guard (`soft-delete`, `human confirmation`, `dry-run/staging flag`, `hard block in non-prod`), and the test proving the guard holds.>
- O1: bulk email send -> dry-run default + explicit confirm + non-prod sink -> `test_bulk_email_blocks_in_non_prod` (T02)

## Task graph
<deps = what a task reads; owns = the only paths its builder may touch; shared files in a leader-owned first task; S2 => T2; T2 needs a reality item.>

| ID  | title            | deps | tier | sec | owns                 | reality items |
|-----|------------------|------|------|-----|----------------------|---------------|
| T01 | shared contracts | -    | T1   | S0  | src/types/, src/api/ | - |
| T02 | webhook receiver | T01  | T2   | S2  | src/webhooks/in/     | replay + bad-signature attempts on staging |

## Reality items
- [ ] <item> (task)

## Open questions
- [ ] <question> -> <answer>

## Decisions log
- <date> <decision> (why)
