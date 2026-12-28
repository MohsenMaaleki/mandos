# Checks on the checks

A green test run says the tests passed. It doesn't say the tests could have failed, or that a review read the
code that was merged. This page covers the parts of mandos that check those things. Each part is small, and
each one runs by itself: you don't start any of them.

## Invariants: rules for every input

Some rules must hold for any input, not only for the examples in a spec: "the due date shown is the date the
alarm is set for", "a total is never negative". A spec lists them under `## Invariants`, and each line names the
test that proves the rule and the task that writes it:

```
- I1: for any reminder and any current time, the due date shown equals the date the alarm is set for -> property test `due date matches the scheduled alarm` (T03)
- I2: for every plan and every billing period, the price shown is the price charged -> exhaustive test `price shown is the price charged` (T03)
```

| Kind | What the test does | Use it for |
|---|---|---|
| `property test` | Draws generated inputs: fast-check, hypothesis, or a seeded generator in the same test file. | Dates, money, lists, anything with too many cases to list. |
| `exhaustive test` | Loops over every case and asserts how many cases it went through. | A small, closed set: every pair of two flags, every plan. |
| `model check` | Checks a TLA+ model of the rule. Optional. | Order and timing: a retry that lands twice, a double press, two devices that sync. |

**The gate reads the test.** When a task's gate runs, it finds each test by name and looks at it. A test that
only loops over a few values written in the test fails the gate with `class=invariant`, and the log names the
test, its file and the fix. A name that matches no test, or two tests, fails too.

The check reads text. It can tell generated inputs from written ones, not a good generator from a poor one. That
judgment stays with the reviewer.

## Fail first

A test that can't fail proves nothing, and a test written after the code often can't. For `S1`/`S2` security-critical
tasks and explicit `Re-prove:` tasks (or every task with `"invariant_red": true`), an invariant's test counts only
after it was seen failing:

1. The builder writes the test before the protection, or takes the protection out for a moment.
2. It runs `bash scripts/gate.sh --red <ID>`. The gate strips fail-fast flags (`pytest -x` / `--exitfirst` / `--maxfail`,
   `--bail`) so an earlier unit test doesn't hide the invariant test. The run must fail, and the log must show those tests failing.
3. The gate writes a signed line for each test it saw fail, and prints `GATE=RED`.
4. The builder puts the protection in and runs the normal gate, which asks for that line.

The red run writes no pass stamp and uses none of the task's three attempts. The line is signed with the same key
as the pass stamp, which agents can't read. For routine `S0` tasks, fail-first is opt-in (`"invariant_red": true`) so
low-risk features don't pay extra cycles while the invariant form check still runs.

## The invariants ledger

At ship, `python scripts/factory.py invariants record <feature>` writes one line per rule to `docs/invariants.md`:

```
- reminders I1 | property | `due date matches the scheduled alarm` @ src/lib/dates.test.ts | covers: src/lib/ | red: 2026-03-04 | confirmed: 8b1b74a3f2a9
```

`covers` is the code the rule protects: the paths after `covers:` on the spec line, or the task's `owns`.
`python scripts/factory.py invariants status` marks a line STALE when those files, or the test, changed since the
confirmed commit. A stale line means the old proof no longer says much, so the task that changes those files
proves the rule again: its task file gets `Re-prove: docs/specs/<feature>.md I1`, and its gate asks for a new
fail-first run. `doctor` shows the count.

## Model checks (optional)

A property test runs code with many inputs. It can't show that two things never happen in the wrong order. For
one such rule a spec can name a model:

```
- I3: a retried request is never applied twice -> model check `models/retry.tla` (T05)
```

Put the checker's command in `scripts/gate.model.cmd`, pinned to a `tla2tools.jar` you keep in the repo or the
box image (it needs Java):

```
java -XX:+UseParallelGC -cp "$MODEL_UP/tools/tla2tools.jar" tlc2.TLC -coverage 1 -workers 1 -metadir "$MODEL_UP/.tasks/tlc"
```

The gate runs it inside the model's folder, because TLC finds a module only there, and `$MODEL_UP` leads back to
the repository root. The model's settings go in `<name>.cfg` beside it. Then:

- the fail-first run must show a violation, so a model that can't fail doesn't count;
- a normal run must exit 0;
- a model with an action that never fired fails, because a check can pass only because nothing happened.

This part was run against TLC 1.7.4 on a small model: a pass, a violation, and an action that never fires. The
selftest covers it with a stand-in checker. With a box, Java and the jar have to be in the box image. Setting it
up is a question the leader asks you first.

## A review counts for the code it read

![Mandos lean review loop](images/review-loop.svg)

When a reviewer hands back its verdict, mandos binds it to the tree its review pack showed (so edits made while the
reviewer read don't slip past). In Claude Code, the `SubagentHandback` hook records this automatically; in Antigravity (`agy`),
Codex, Gemini CLI, or Cursor, run `python scripts/factory.py review-record .tasks/<ID|feature>.<review|sec|ui>.md` (and
`review-status` / `.githooks/commit-msg` also auto-sync unrecorded `.tasks/<name>.{review,sec,ui}.md` files for the active
feature as a fallback). If a review ends with `VERDICT: CHANGES` (`REVIEW=CHANGES`), or if code changes after an
approved review (`REVIEW=VOID`), the review does not approve what lands, so:

- the commit of that task is refused (`.githooks/commit-msg` in every harness, plus the Claude Code guard), and
- `gh pr create` on that feature's branch is refused,

until the blocking findings are fixed and one re-check approves the fix (`python scripts/factory.py review-status <ID or feature>`
names the open review or re-check), **or** — when the leader inspects the cited `file:line` and confirms every Important
finding is a false alarm — the leader records a rationale with `python scripts/factory.py review-waive <ID or feature> [--kind review|sec|ui] --why "<code rationale>"`
(which logs `VERDICT: APPROVE` in the review file and `WAIVED` on the current tree without burning a `max_review_rounds`
slot; any later code edit voids it again). Task reviews are scoped to that task's `Owns` paths (so unrelated later tasks
don't void them) and are automatically covered once the feature's own approved review of the same kind covers the current
tree (so `ship` fix rounds only re-check `<feature>`, never already-committed task IDs). Changes to docs don't void a review.

**Carry-forward queue ("fix in next task"):** Reviewers separate blocking defects (`## Findings (Important, blocking)`)
from worthwhile non-blocking tightenings (`## Carry-forward`). When zero blocking defects exist, the reviewer returns
`VERDICT: APPROVE`, the task commits immediately, and the leader queues follow-ups in `.tasks/CARRY.md` via
`python scripts/factory.py carry add "<file:line - fix>" --from <ID>` (`carry done C<n> --in <next-ID>` once folded into
the next task or a pre-ship sweep).

**Blast-radius caller map in `review-pack`:** When generating `.tasks/<name>.pack.md`, `factory.py review-pack` extracts
changed function, class, type, and exported symbol definitions from non-test, non-doc diff hunks and runs one bounded
`git grep` to list `## Untouched callers of changed symbols (blast radius)`, giving fresh-context reviewers immediate
visibility into untouched call sites that could break without adding AST or external graph dependencies.

**Review round cap:** `"max_review_rounds"` (default `2`, `0` = unlimited) caps `CHANGES` rounds per reviewer kind
(`reviewer`, `security-reviewer`, and `ui-reviewer` track their initial budgets independently so two code-review rounds
never block `ui-reviewer`'s first pass, while `re-check` respects any capped kind on that task). Both `factory.py review-pack`
and the guard hook on reviewer spawns refuse a third round with `REVIEW=CAP_REACHED`, forcing escalation to the human
(`decisions add` / `findings add`) unless explicitly unlocked with `review-pack --force`.

## One-way doors, real-user verify, UI review, and second opinion

- **One-way doors (`## One-way doors`):** Specs touching irreversible product actions (outbound email/SMS/push, billing
  charge, permanent delete, public publish) declare each action with its guard (confirm/dry-run/soft-delete/rate-limit)
  and test. `factory.py lint` fails entries missing a guard or test and warns if targeted at a `T0`/`S0` task; reviewers
  block missing guards.
- **Real-user verification (`scripts/verify.cmd` or `"verify_cmd"`):** For web, CLI, or pipeline repos without a mobile
  device, `python scripts/factory.py verify <feature>` runs a smoke/E2E script at ship and stores logs/screenshots in
  `.tasks/verify/<feature>/` (cleared before each run so stale artifacts never carry over). With a box it runs inside
  it (`box.sh run`; the proof is copied back); `"verify_host": true` in `.factory.json` runs it on this machine
  instead, for tools the box lacks (a browser, a device). It refuses to run while `trust` is not `TRUST=OK`.
- **Rendered web checks (`scripts/web.sh` + `web-tester`):** For a web UI the leader starts the dev server and spawns
  `web-tester` against it. `bash scripts/web.sh check | shot <url> <name> | audit <url> <name>` runs an ephemeral,
  extension-free headless Chromium (Python or Node Playwright, whichever the host has; no Node needed in a Python box)
  on strict loopback URLs only (`http://127.0.0.1|localhost|[::1][:port]/...`, enforced by `web.sh` and by the guard).
  Declarative flags handle sign-in, session reuse, themes, UI states, and multi-route sweeps with zero custom host scripts:
  `--login-url <loopback-url>`, `--fill "<sel>=<val>"`, `--click "<sel>"`, `--press <Key>`, `--save-auth <id>` / `--auth <id>`
  (loopback-verified cookies + `localStorage` under `.tasks/web/.auth-<id>.json`), `--theme light|dark`, and `--paths /a,/b,...`
  (audits up to 12 routes in one browser launch into `<slug>-<vp>.png`). Every non-loopback request is aborted, a dead
  proxy catches redirects away, and output stays inside `.tasks/web/` (`audit` clears its folder first). `audit` ends with
  `WEB=PASS|FAIL|ERROR name=<n> shots=<n> errors=<n> overflow=<n> broken_imgs=<n> dir=.tasks/web/<n>`; the tester's `WEB=`
  hand-back is checked against `.tasks/<name>.web.md` (PASS/FAIL need `checked > 0`, PASS needs `shots > 0`). The shots feed
  `ui-reviewer` and the evidence page.
- **Contracts, not pixels:** static unit tests verify security and behavioral contracts (CSP, no external URLs, no
  `innerHTML`/XSS, API schemas, state logic), never exact CSS rules, pixel sizes, flex values, DOM card order or bans on
  self-hosted fonts; reviewers flag new ones as Important, and intake puts retiring old ones into a redesign's `Owns`.
- **Ship-only UI review (`ui-reviewer`):** When a spec has `## UI / UX` and screenshots exist (`.tasks/device/`,
  `.tasks/web/` or `.tasks/verify/<feature>/`), ship spawns one multimodal `ui-reviewer` (max 8 screenshots, bounded by `max_review_rounds`)
  to check visual/UX craft against `DESIGN.md` and `factory-ui`. Backend-only specs pay zero tokens.
- **Cross-model second opinion (`"second_opinion_cmd"`):** Single-account fresh-context review is the default everywhere
  (zero extra subscriptions required). When you also have another model CLI installed (e.g. Antigravity `agy --disable-slash-commands -p < "$FACTORY_PROMPT"`,
  Codex, or Gemini CLI), the optional leader-only hook (`python scripts/factory.py second-opinion <name> [--base <sha>]`) bundles `.tasks/<name>.pack.md`
  plus up to 40 KB of unified `git diff` into `$FACTORY_PROMPT` so both headless stdin CLIs and tool-using CLIs can audit
  the exact diff immediately. `"second_opinion_scope"` (`"s1_s2"` default, `"t2_plus"`, or `"all"`) is the leader's policy
  for which features get one: `doctor` checks the value and the ship step decides whether to call the command. Like `verify`,
  it refuses to run while `trust` is not `TRUST=OK`.
- **Guardrails (`/factory-guardrail`):** Turns any recurring mistake or review finding into a deterministic lint rule,
  type check, or bug-class test rather than adding prose that agents can ignore.
- **Anti-rubber-stamping:** Reviewers include `## Unchecked / Blind spots`, builders log non-obvious choices as
  `ASSUMPTION:` notes, and PRs surface both alongside concrete failure-mode verification questions on `"read_sample"` files.

## Review checks

`REVIEW.md` holds the few rules every review follows. Rules about one kind of code go in `.factory/checks.md`,
one per line, each with a trigger:

```
- C1 | trigger: dangerouslySetInnerHTML | paths: \.tsx$ | check: the value passes through sanitize() first | source: PR 41; E3 | added: 2026-03-04
```

A check reaches a reviewer only when a line the diff adds matches its trigger. The review pack lists the
triggered checks with the lines that matched, and the reviewer answers each one. A review that skips one is sent
back.

The list stays short on purpose:

- **Two sightings (or `--observe` shadow mode first).** `python scripts/factory.py checks add "<trigger>" "<what to verify>" "<sighting 1>" "<sighting 2>"`
  refuses an enforced rule seen once. To trial a candidate rule after a single sighting without blocking reviewer hand-backs,
  add `--observe`: `python scripts/factory.py checks add "<trigger>" "<what to verify>" "<sighting 1>" [--paths <regex>] --observe`.
  Shadow checks log hits to `.tasks/checks.log` and appear as `- C<n> [observe] ...` in `review-pack`, but do not reject a review
  that leaves them unanswered. Once a shadow rule proves useful, promote it with `python scripts/factory.py checks promote C<n>`.
- **Your approval.** The file is protected, so a new or promoted line is committed with `commit-protected` and its one
  yes/no prompt.
- **Pruning.** `python scripts/factory.py checks` shows how often each check triggered and marks one that nothing
  triggered for 60 days `PRUNE?`. The limit is 20 lines.

## Reviewer evals

Every bug a review missed becomes a case in `docs/review-evals.md`, and the reviewer is run against the cases at
each milestone. Two additions keep the score honest:

- **Clean cases.** `python scripts/factory.py review-eval add-clean <base>..<head> "<why it has no bug>"` adds a
  change that has no bug. A reviewer that flags it is over-flagging. Keep one clean case for every two bug cases.
- **Optional `.verify.md` scoring.** If a secondary verification pass wrote `.tasks/eval-<E#>.verify.md`, `review-eval`
  scores it too (`dropped_by_verify`: real bugs the review found that a second pass rejected). `factory.py review-stats`
  also tracks `CONTEST:` lines in builder notes and `WAIVED` false-alarm rounds.

## Observe mode

A repo that just got the kit may have code the gate would block on every commit. Observe mode lets you see what
the gate catches before it enforces:

```json
{ "gate_observe_until": "2026-12-15" }
```

Until that day a commit the gate would block goes through, and the reason is logged in `.tasks/observe.md`.

- The date is at most 31 days ahead. A later date is ignored.
- It counts only once the key is committed, which takes your yes (`commit-protected`).
- `doctor` warns while it is on, and CI blocks as always.

## Switches

| Key in `.factory.json` | Effect |
|---|---|
| `"invariant_check": false` | The gate doesn't read invariant tests. `doctor` warns. |
| `"red_setup": "<cmd>"` (or a list) | What `--red` runs before the targeted test. Default: the parts of `gate.cmd` in front of the test runner that prepare something (`prisma generate`, `rm -rf src/generated`, a build), without lint, type and scanner steps. `""` runs nothing first. |
| `"invariant_red": true \| false` | Default (unset): fail-first `--red` runs for `S1`/`S2` and `Re-prove:` tasks only. `true` enables it for `S0` tasks too; `false` disables it everywhere. |
| `"max_review_rounds": 2` | Max `CHANGES` rounds per task/feature before `REVIEW=CAP_REACHED` (`0` = unlimited). |
| `"verify_cmd": "<cmd>"` | Real-user E2E/smoke verification command run by `factory.py verify <feature>` (fallback: `scripts/verify.cmd`). |
| `"second_opinion_cmd": "<cmd>"` | Optional cross-model review CLI run by `factory.py second-opinion <name>` (`"second_opinion_scope"`: `"s1_s2"` \| `"t2_plus"` \| `"all"`). |
| `"spec_max_kb": 40` | `factory.py lint` warns (`SPEC=WARN`) when a spec exceeds this size in KB (`0` = disabled) so oversized specs don't bloat builder context. |
| `"adoption_tier": "gate" \| "core" \| "full"` | Optional explicit adoption tier for `upgrade` and `doctor` (auto-detected when installed with `--gate-only` or `--core-only`). |
| `"gate_observe_until": "YYYY-MM-DD"` | Observe mode until that day. |
