---
name: factory-intake
description: "Leader-side critical intake for an external, hand-edited, or `--draft` feature spec before build - verify cited files, challenge claims and task boundaries, batch clarifying questions, run proportional plan review, record BASE and STATE, and approve for `go`. (In-repo specs written by `/factory-spec` already complete intake in one pass.)"
argument-hint: "docs/specs/<feature>.md"
allowed-tools: Bash(python *), Bash(python3 *), Bash(py *), Bash(git *), Bash(bash scripts/gate.sh --check), Bash(bash scripts/box.sh check*), Bash(bash scripts/box.sh status), Bash(sleep *), Bash(echo TIMEOUT*)
---

You are the leader. Spec: `$0`. Be the sceptical colleague the spec writer did not have. `/effort high`; the plan reviewer and the advisor
run on the `reviewer` and `advisor` models from `python scripts/factory.py models`.

1. **Mechanical**: `python scripts/factory.py lint $0` (every FAIL becomes a question or
   a cut; fix nothing yourself). `bash scripts/gate.sh --check` (missing tools are a human item; with a box it also
   checks the image). `python scripts/factory.py findings` (open items from the last feature stay open: ship will
   wait for them). For a spec with S2 tasks (or `"always_security_review": true`), `python scripts/factory.py skills` must say `SKILLS=OK` (CHANGED or
   UNVETTED is a human item: they read the skills, then `skills --accept`). `python scripts/factory.py trust` must say
   `TRUST=OK`: the repo's own CLAUDE.md, settings, MCP and command files (`.factory.json`, `gate*.cmd`, `verify.cmd`,
   the kit's scripts and hooks, the box's files, the workflows) are approved by the human; until then the gate, the
   box, `verify` and `second-opinion` refuse to run (a new, changed or deleted one is a human item: ask for
   `trust ok`, then run `trust --accept` yourself; never without that reply). The tree is clean.
   `python scripts/factory.py invariants status`: a STALE line whose files a task of this spec owns goes into that
   task's file later as `Re-prove: docs/specs/<older>.md I<n>` (its builder proves the old rule again); the other
   lines are one item under "Waiting for you". `python scripts/factory.py architecture` (MISSING or STALE: one item
   under "Waiting for you", with ``/factory-architecture`` as its reply; it doesn't stop this spec) and
   `python scripts/factory.py decisions` (a STALE record this spec reuses is a QUESTION).
2. **Critical read**, into `.tasks/intake.md`, each line OK / QUESTION / CUT / REFUSE with a reason:
   goal vs acceptance (every point serves the goal, nothing uncovered); UI/UX (if the feature touches UI, `## UI / UX`
   must name `DESIGN.md` / design context, touched screens, required states `loading`/`empty`/`error`/`disabled`/`overflow`,
   target viewports/platforms, a11y and the `Visual pipeline:` line; delete it if backend-only). **New screens or a major
   visual redesign** (not copy/spacing tweaks): unless `Visual prototype:` already says approved, offer the human one
   throwaway self-contained static HTML preview, `.tasks/prototype/<feature>.html` (inline CSS, realistic fixture data, no
   external URLs), to open in their browser and sign off on the look *before* the multi-task build (skippable: record
   `Visual prototype: skipped: <why>`). **Redesign of an existing UI**: grep the UI test files for brittle CSS/layout
   assertions (exact CSS rules, pixel sizes, flex values, DOM card order, bans on self-hosted fonts) and put retiring or
   rewriting them into the owning task's `Owns` explicitly, keeping every security/contract test (CSP, no external
   URLs, no `innerHTML`/XSS, API schemas, state logic), so the builder isn't trapped by "never weaken a test"; evidence (open every cited file; a wrong
   citation is a QUESTION); feasibility (each task buildable and testable in its `owns`; hidden shared files or
   runtime state become reality items or a leader task); risk (trust boundary not S2 — or routine UI/wiring over-tagged as S2 when it is really S0/S1? T0 that is really T1/T2?);
   threat notes (abuse cases concrete, test names plausible, invariants as tests); one-way doors (any irreversible product
   action — outbound email/SMS/push, billing charge, permanent delete, public publish — must be listed under `## One-way doors`
   with a guard + test, or escalated as a sensitive QUESTION); invariants (reserve `## Invariants`
   for genuine algorithmic, data, money, sync, state, or security rules that must hold "for any" input — do not force
   property tests onto copy changes, simple UI tweaks, or small fixes; fail-first `--red` defaults to `S1`/`S2` tasks
   only, opt-in for `S0` via `"invariant_red": true`; a `model check` line needs `scripts/gate.model.cmd`); acceptance targets are real
   test names (the gate checks each one ran; device checks and reality items are the only other targets); design
   (`## Design notes`: every record it reuses exists and is in force (`factory.py decisions find`); the `Versions:`
   line matches `factory.py versions`; each research line has a link you can open; each finding names a real file
   and its `[blocking]` or `[note]` is right by the three tests: hard to undo, security, a cost that grows. A
   design problem you see that the notes miss is a QUESTION with your proposed `DF` line. Missing notes on a
   feature that stores data, adds an API or crosses a trust boundary: QUESTION); size
   (>9 tasks, micro-sliced tasks in one module instead of 1-3 cohesive vertical slices, or an oversized greenfield multi-subsystem task: merge micro-slices or split along real seams; never force a ~300-line
   split across a cohesive prototype port or single UI bundle like `static/`/`dist/` where splitting creates throwaway
   placeholders and serializes builds — merge artificial placeholder slices instead); unknowns (everything you had to assume).
3. **Ask once**: first archive the previous feature's `.tasks/T*` and `.tasks/DECISIONS.md` into `.tasks/archive/` (keep `.tasks/CARRY.md` in place so open carry items persist across features),
   so this feature's `D<n>` start in a fresh `.tasks/DECISIONS.md`. Then all questions in one batch (`.factory/leader.md`, Questions): `D1..Dn`, options, option 1 the safe
   default ("Park it, decide later" if sensitive, else "Let the advisor decide (rec: X)"). With the question
   dialog (doctor's "questions" line says dialog): AskUserQuestion, 4 questions per call; a dialog nobody answers
   closes by itself and every open D goes with option 1. In plain text: one message, "Reply like `D1 2, D3 3`;
   anything unanswered in <N> min goes with option 1", one background timer for the batch, end the turn; continue
   on the reply (missing D's -> option 1) or on TIMEOUT. **Planning intent**: a spec whose `## Design notes` has
   neither `Intent / tie-breakers:` nor `Rejected alternatives:` (e.g. drafted in an outside planning chat) gets one
   optional, non-blocking question in this batch: any tie-breakers or rejected alternatives from earlier planning
   to add? An answer goes into Design notes; skipped or unanswered, go on as normal: it never holds back BUILD.
   Outcome per question:
   answered -> spec `## Decisions log`; advisor -> spawn `advisor` "decide D<n>: <question>. Options: ... Context:
   <spec section, files, docs/decisions.md, docs/architecture.md (or `architecture_path`)>". Apply its pick ONLY
   when `sensitive=no` AND `confidence=high` AND `ADVICE` is not `PARK`; `ADVICE=PARK`, `sensitive=yes`,
   `confidence=medium` and `confidence=low` are parked under `## Waiting for you` with the advisor's `why=` copied
   into the item (its long-term direction / what is missing), so the human sees the whole tradeoff; parked -> the tasks
   it decides wait (`deps` on a parked D can't be expressed: cut them to a later feature or leave them unbuilt and
   say so). Log every D<n> in `.tasks/DECISIONS.md` (`## Waiting for you` / `## Decided for you`).
   **Design findings**: each open `[blocking]` one is a question of this batch, with "should be" as option 1,
   "keep it as it is" as option 2, and never the advisor or a timer's default: unanswered, it is parked and its
   tasks wait. The answer is written at the end of the spec's `DF` line (`-> DR<n>`, `-> accepted: <who, why>`,
   `-> cut`), and one that settles how something is done from now on becomes a record: `python
   scripts/factory.py decisions add "<title>" --decision "..." --why "..." --applies "<topics, paths>" --by
   human --said "<their reply>" [--sources "<the links>"]`. The question shows your own recommendation and the challenger's `Against`
   and `Alternative` from the spec's `Challenged:` line (none there for a genuinely irreversible data/auth/API/vendor
   choice not already settled by `docs/decisions.md` or an approved prototype: spawn the `challenger` now). An answer that goes against the recommendation: say what it costs once, then record it
   with `--against "<what was advised, and why>"`; a quick fix chosen over the lasting one: `--debt "<what it
   costs later>"`. A `[note]` is not asked: you apply it, and it goes under "Decided for you"
   with its why. A note that sets a lasting rule gets a record too (`--by leader`).
   A park that blocks the Goal itself -> verdict REFUSE until the human answers.
4. **Plan review, only when it pays**: skip it when lint has no FAIL and no task is S2. Otherwise spawn
   `reviewer` once with "review plan $0"; fold its findings into the spec; re-audit only with S2 tasks.
   If a review round would cost more than the build, build.
5. **Verdict**: `VERDICT: BUILD | BUILD WITH CUTS | REFUSE` + reasons at the top of `.tasks/intake.md` (REFUSE:
   say what would change your mind). On BUILD: first `python scripts/factory.py branch <feature>` (on the main line it switches to
   `feat/<feature>`, so nothing of the feature is committed to main; elsewhere it does nothing). A new branch answers
   `BRANCH=BLOCKED` while "max_stacked_prs" (default 3) feature branches wait unmerged or "max_open_reality" (default 15)
   `.tasks/REALITY.md` items are open: tell the human the count and ask them to merge or work through them; only on
   their word `branch <feature> --force`. Then the spec gets
   `Status: approved` and `BASE: $(git rev-parse HEAD)`,
   cuts move to Non-goals (lint must not FAIL: an approved spec can't carry a blocking design finding without an outcome; `docs/decisions.md` goes into the same commit); create
   `.tasks/STATE.md`, `.tasks/REALITY.md` and `.tasks/<feature>.checks.md` (one device check per UI acceptance
   point: `- A3: <steps> -> <what must be true>`). **Every check must be doable**:
   read `docs/feature-map.md` for the screens it touches (`python scripts/factory.py map`: MISSING or STALE means
   the build starts with the map task; until then read the screen files) (pickers offer what? which data must exist?) and give it a `Setup:` the tester
   can do alone: data seeded by a script or backend call, or `empty app` (the tester clears the app's data first), not through UI that can't make it ("a reminder 2
   minutes ahead" when the picker has fixed slots is a broken check). Name its task (`(<ID>)`) so it runs with that
   task, before its commit. A check only one platform can do (a native share sheet, an Android back button, a web viewport/hover check)
   is tagged `[web]`, `[android]` or `[ios]`; every other mobile check runs on each backend in `"devices"`. A check that needs a human (second device, real phone, a console action) starts with `[human]`
   and also goes to REALITY.md. Commit `docs: <feature> spec approved`.
   Print the verdict, the graph (`factory.py graph $0`) and the ready set, then stop. The human says go (a leader started by
   `launch-leader.sh` goes on by itself: its LAUNCH.md is the go). End with the closing line (`.factory/leader.md`): on BUILD,
   ``Next: `go` builds <first ready task>``; on REFUSE over a parked question, that question's options
   (``Next: `D2 1` <option 1> | `D2 2` <option 2>``) and never `go`, which could only be refused again.
