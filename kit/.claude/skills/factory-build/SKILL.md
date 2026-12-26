---
name: factory-build
description: "The factory's build loop for an approved spec - per task (ready set, task file, fresh builder, gate, T2 review, commit; two independent tasks at once in worktrees), on-device checks by the device-tester, and with `ship` the feature end (full gate, triage, one feature review, device test, PR). Use to start or continue a feature after intake said BUILD, after a /clear, or to finish/ship a feature."
argument-hint: "[next | all | <ID> | ship <feature> [--base <branch>] [--milestone]]"
---

You are the leader (`/effort high`). Models per role: `python scripts/factory.py models` (the human's choice); pass the
right one as `model:` on every agent you spawn. Each new task spawns a fresh `implementer` agent (`builder` for T0/T1,
`builder_risky` for T2/S2), never forked from your context; for a same-task fix round, resume that task's builder
(`SendMessage`) so it retains its warm file context.
State: `python scripts/factory.py status`. Argument: `$ARGUMENTS`. If the target spec is still `Status: draft`, run
`/factory-intake` on it first instead of bouncing the human between commands.

## Rules that keep it fast (from measured sessions: reviews and the leader's own context were the time sinks)
- **Never drive the device yourself** (no `adb`, taps, screenshots or `metro.log` in your context). Spawn the
  `device-tester` agent: *"device test <name> on <backend>: checks in .tasks/<name>.checks.md"*. It drives the
  device with `scripts/device.sh` and returns one line; screenshots stay in its context. Backends are the project's
  `"devices"` (`bash scripts/device.sh platforms`): `android-local` (emulator or phone), `ios-local` (a Mac's
  simulator), `ios-cloud` / `android-cloud` (EAS Simulator: paid, so ship only). A cloud backend needs a session
  you open and close: `bash scripts/device.sh --on <backend> session start` before the tester, `session stop` after,
  always, also when the run fails. No session possible (no account access, no Expo project) -> those checks go to
  REALITY.md for the human, with the reason.
- **Never drive a browser yourself** either (no Playwright, screenshots or page HTML in your context). For a web UI,
  start the app's dev server yourself (background), then spawn `web-tester`: *"web test <name> at
  http://127.0.0.1:<port>/: checks in .tasks/<feature>.checks.md"*. It renders through `scripts/web.sh` (localhost
  only, headless, external requests blocked), saves desktop + mobile shots to `.tasks/web/` and returns one line.
- **One reviewer per review, never a fan-out.** No "five reviewers" passes.
- **Task size**: greenfield multi-subsystem tasks >~400 changed lines -> split along real module seams before building,
  **except** cohesive prototype ports or UI files sharing one generated bundle (`static/`, `dist/`), which stay as one
  vertical task (up to ~1,000 lines) rather than inventing throwaway stubs and serializing redundant bundle builds. A
  builder past ~80 tool calls on a multi-subsystem task means it was too broad: stop at the next FAIL and split.
- **Mid-build questions** follow the leader protocol question rule (`.factory/leader.md`; option 1 = Park / Advisor). Only the leader asks. Spawn the next ready builder in the background first, then ask, so the wait costs
  nothing; the builder's result and the reply or TIMEOUT each wake you. Log every park and advisor pick in `.tasks/DECISIONS.md`.
  The `advisor` gets `docs/decisions.md` and `docs/architecture.md` (or `architecture_path`) in `Context:`; apply its
  pick only when `sensitive=no`, `confidence=high` and `ADVICE` is not `PARK`, else park it under `Waiting for you` with its `why=`.
  A sensitive question gets no timer: park it at once and go on; ask it only when nothing else is left to do.
- **Never hand the human chores**: no `!` commands to type, no stash or manual terminal `copy` of protected files, no
  copy-paste. For `Edit`-denied protected files (`scripts/box/*.Dockerfile`, `.github/workflows/*`, `.claude/settings.json`),
  write the candidate under `.tasks/staged/<path>` and run `python scripts/factory.py commit-protected "<msg>" --from
  .tasks/staged --files <paths>` (one yes/no prompt). The human answers questions and does only what needs hands (a
  second device, a console click).
- **End of every run** (nothing ready, or ship done): print `.tasks/DECISIONS.md` as two lists, "Waiting for you"
  and "Decided for you (review)", one line each, then the closing line (`.factory/leader.md`): `Next:` with the replies that
  move something now, or "nothing to reply; waiting for ...".
- **One session per feature**: after `ship`, rewrite STATE.md and tell the human to `/clear`.
- Paths and one-liners in prompts, never pasted logs or diffs.
- **Box** (`.factory.json` `"box"` and `"box_mode"`): `"ship"` runs fast per-task/`--red` gates on the host and uses
  Docker for `box.sh install`/`audit`/`probe` and `gate.sh --full`; `"strict"` (default when `"box"` is set without
  `"box_mode"`) runs all gates and agent commands inside offline Docker; `"off"` runs host-only (no Docker required).
  You build the image once (`bash scripts/box.sh build`) and own dependencies (`class=deps`). Reviewers and web/device
  testers always run in the main checkout (never `isolation: worktree`).

## Per task (`next` = one, `all` = until nothing is ready, `<ID>` = that task)
1. **Pick** the first ready task (`python scripts/factory.py next`). Rewrite `.tasks/STATE.md`. On the main line
   (`git branch --show-current` is main or master): `python scripts/factory.py branch <feature>` first.
2. **Task file** `.tasks/<ID>.md` (~15 lines: `# <ID> - <title>  tier: T1  sec: S0  deps: -`, `Goal:`, `Spec:`, `Read first:`, `Design:`, `Owns:`, `Build:`, `Acceptance:`); first check `python scripts/factory.py carry` and fold any open `.tasks/CARRY.md` items touching `<ID>`'s module/files into `Build:` (widening `Owns:` slightly if needed, then marking `python scripts/factory.py carry done C<n> --in <ID>` after commit); `Spec:` = this feature's spec (the gate
   finds the invariants through it, also in a worktree); Read first = spec section + the `owns` of its deps; `Design:` = the decision records and design findings of the spec's `## Design notes` this task must follow (`DR7; DF1: integer cents`), so the builder reads those and nothing else of it. UI elements a device check must find get a `testID` (say so in Build).
   A task that adds or changes a screen: add `DESIGN.md` (if present) + `## UI / UX` to `Read first:`, and put
   "update its entry in docs/feature-map.md" in Build (the map is exempt from `Owns`). An invariant of the spec this task implements: its test is an `Acceptance -> check`
   line in the spec's words (`property test`: `fast-check` / `hypothesis`, which you install when missing, or a
   seeded generator; `exhaustive test`: every case, counted); for `S1`/`S2` tasks (or `"invariant_red": true`),
   Build adds "fail first: `bash scripts/gate.sh --red <ID>` before the protection goes in". A STALE invariant
   from intake whose files this task owns: add `Re-prove: docs/specs/<older>.md I<n>`.
   **No map yet** (`python scripts/factory.py map` says MISSING and the app has screens): before the first task,
   one `implementer`: *"Write docs/feature-map.md for every screen `factory.py map` lists, from the code (how to
   reach it, elements/testIDs, input rules, data seeding). No code changes."* Gate, commit `docs: feature map`.
   Inline (<=20 lines, one file, T0): do it yourself, gate, commit, step 6. For small standalone `S0` fixes
   (`<=50` prod lines, `<=2` files), use `/factory-fix` instead of a full feature loop.
3. **Builder**: spawn a fresh `implementer` (Agent tool, `model:` = `builder`, or `builder_risky` for T2/S2), foreground:
   *"Build `.tasks/<ID>.md`. Return one line."* It gets CLAUDE.md (short shared block) and the task file, never your context.
   Changes already in the tree that are not this task's (the human's edits): `python scripts/factory.py baseline <ID>`
   first, so they don't count as outside `Owns` (one the builder changes again still does).
   **Two at once** (ready T0/T1 tasks with disjoint `owns`, max 2): spawn each in the background with
   `isolation: worktree` (worktrees start from this branch; give the task file a `Setup:` line that installs
   dependencies). On its PASS: `python scripts/factory.py take <ID> <worktree path>` -> `TAKE=OK` (the change is
   staged here) -> `bash scripts/gate.sh <ID>` -> step 5. `TAKE=CONFLICT` -> rebuild that task here, alone.
   Device checks and reviews run here, after the take.
4. **Result** (a hook checked it against the stamp and `Owns`): PASS -> step 5. ERROR -> fix the environment,
   `rm .tasks/<ID>.attempts`, re-spawn. NOT RUN -> park it (rule above). FAIL -> escalation below.
5. **Before the commit: task device check and task review.** Both run before step 6, so a fix lands in the task's
   one commit.
   **Task device check** (any tier, when `.tasks/<feature>.checks.md` has checks for this task's A#s and a device is
   free): spawn `device-tester` *"device test <ID> on <first local backend>: checks in .tasks/<feature>.checks.md,
   only <A#s>"* (at most 5, no `[human]` ones; local backends only, cloud waits for ship). It can run while the review
   does. Metro serves this tree, so it runs before the next builder edits here; a next builder in a worktree can run
   at the same time. DEVICE=FAIL -> the fix round below. ERROR (busy, no device) -> leave them for the ship test and go
   on. A check that passed here is not repeated at ship.
   **Task review (`S2`, and foundational `T2` tasks that downstream tasks build on)**: leaf/UI `T2` tasks
   skip per-task review and are reviewed once at `ship` alongside `ui-reviewer` instead of reviewing the same diff twice.
   When a task review applies: `python scripts/factory.py review-pack <ID>` (after "max_review_rounds" CHANGES rounds,
   default 2, both `review-pack` and the guard on reviewer spawns answer REVIEW=CAP_REACHED: stop and escalate as `.factory/leader.md` "Budgets" says), then one fresh reviewer: S2 tasks get the
   `security-reviewer` ("security review task <ID>, pack .tasks/<ID>.pack.md"); foundational T2 tasks the `reviewer`
   ("review task <ID>, pack .tasks/<ID>.pack.md"). (Outside Claude Code's `SubagentHandback` hook — e.g. in `agy`, Codex, Gemini CLI, or Cursor — run `python scripts/factory.py review-record .tasks/<ID>.<review|sec>.md` after each review round.)
   - On `APPROVE`: queue any items under `## Carry-forward` with `python scripts/factory.py carry add "<file:line - fix>" --from <ID>`
     so this task commits cleanly now and the next task folds them in.
   - On `CHANGES`: read the cited `file:line` directly yourself (no separate `verifier` subagent). If **every** Important
     finding is a false alarm (verified unreachable or already guarded in code), run
     `python scripts/factory.py review-waive <ID> --why "<file:line rationale>"` and proceed to step 6 (no wasted fix round or
     cap slot). If any non-blocking items belong in the next task, queue them with `factory.py carry add` and send only genuine
     blocking bugs to the fix round.
   Confirmed blocking findings or DEVICE=FAIL -> note `R1=$(awk '{print $1}' .tasks/.gate-pass)` (the tree hash only; the
   stamp's signature is never passed on) -> **proportional guardrail**: for a recurring or structural bug class, add a
   `Guardrail:` line to `.tasks/<ID>.md` that stays inside `Owns` (`type <...>` | `test <name>` | `property test <name>` |
   in-`tests/` AST/import check; use `Guardrail: none` for one-off logic slips, and never put protected root lint/gate
   configs in builder `Owns` — apply repo-wide lint config rules yourself later via `/factory-guardrail` + `commit-protected`)
   -> **resume this task's builder** (`SendMessage`, or spawn fresh only if context is exhausted) *"Fix round: read
   `.tasks/<ID>.review.md` / `.sec.md` / `.device.md` and the Guardrail lines"* -> gate -> one line per non-`none` guardrail
   in `docs/guardrails.md` (`- <date> <bug class> -> <check> (<ID>)`) -> one re-check, diff-only, with the `recheck` model on
   the same reviewer type: `"re-check <ID> since=<R1>"`. Still failing -> escalate to the human (`decisions add` / `findings add`);
   a security finding still open -> `python scripts/factory.py findings add "<sev> <file> - <what> | source: review | fix: <plan>"` (ship waits).
6. **Commit.** Commit directly (`git add -A && git commit -m "type(scope): <ID> subject"`) when the builder's signed `.gate-pass`
   stamp covers the tree: `.githooks/pre-commit` verifies it for the exact `git write-tree` in milliseconds and re-runs `gate.sh`
   automatically if the tree changed (e.g. after `take` or a leader edit; under `"box_mode": "ship"` / `"off"` or legacy `"no_box"`,
   re-run `bash scripts/gate.sh <ID>` yourself before committing if you edited anything after the builder). Mark any folded carry
   items `python scripts/factory.py carry done C<n> --in <ID>`. Update STATE.md. Next task.
   The commit is refused while a task review has unfixed `CHANGES` or code changed after the review (`python scripts/factory.py review-status <ID>`
   says `REVIEW=CHANGES` or `REVIEW=VOID`): fix & re-check (or `review-waive` if all findings are false alarms), then commit. Docs may change after a review.
   `GATE=ERROR class=deps`: a dependency install or audit failed, or a manifest, lockfile or package-manager config
   differs from the last commit and you have not installed that set (the log names the files). The gate installs
   only what is committed. Read the change like code, then `bash scripts/box.sh install` and the gate again; a new
   package is yours to add, never a builder's.
   `GATE=ERROR class=trust`: a command or instruction file is new, changed or deleted since the human approved them
   (`python scripts/factory.py trust` lists it). The box, `verify` and `second-opinion` refuse too. Read it, ask for
   `trust ok` (a human item), then `trust --accept`; never work around it.
   `GATE=FAIL class=invariant`: an invariant's test loops over values written in it, was never seen failing, or
   its model check failed; the log says which and the fix. It is the builder's and uses an attempt.
   `GATE=FAIL class=escape`: the diff adds `eslint-disable`, `@ts-ignore`, `as any`, `noqa`, or a `HACK`/`FIXME`/`XXX`/`WORKAROUND` comment: the builder removes
   it and fixes the cause. Only when the hatch is truly right (generated code, a library's wrong types): add a
   regex for it to `.factory/escape-allow.txt` and commit that with `commit-protected`.

**Escalation** (never a loop): builder budget (3 gate attempts, `maxTurns`) -> on FAIL read the notes; a wrong
assumption -> fix the task file, `rm .tasks/<ID>.attempts`, **one fresh** builder -> otherwise park it as blocked
and add it to the end-of-run question batch. Never re-spawn with the same prompt or edit the code yourself.

## `ship <feature>` (every task of the graph is committed)
1. **Carry-forward sweep & full gate**: first check `python scripts/factory.py carry` — if open `.tasks/CARRY.md` items remain,
   fold worthwhile ones into one small pre-ship cleanup commit (and mark `carry done C<n>` or `carry drop C<n> --why "..."`).
   Then run the full gate in the background: `GATE_BASE=<BASE> bash scripts/gate.sh --full <feature>`. FAIL -> 30-line tail:
   build break -> one fix builder; SAST finding -> you triage (exploitable: fix + abuse test; not reachable:
   suppression with `suppression: not reachable <why>` in the commit message + `GATE_ALLOW_SUPPRESSION=1`; false
   positive: rule tuning). `class=deps` -> the dependency audit: patch or replace the package yourself.
   `class=findings` -> `.factory/findings.md` has open items: fix each one (a task, then `[x] fixed in <sha>`) or
   ask the human to accept it (sensitive question; only the human writes `[~]`). ERROR -> fix the environment.
1b. **Next feature in parallel** (optional): if the human queued one (STATE.md `Next feature:` or they said so) and
   `docs/specs/<next>.md` is committed: `bash scripts/launch-leader.sh <next>` -> `LAUNCH=OK|MANUAL|ERROR` (MANUAL:
   give the human the printed command; ERROR: tell them the reason, ship as usual). It opens a new window with its own leader in `../<repo>-<next>` on
   `feat/<next>`, stacked on this branch. It builds while you ship; you keep the device. Its `FEATURE=BUILT`
   message just goes into STATE.md. After any commit here (fix round): send it `UPSTREAM-MOVED`.
2. **Device test** on every backend in `"devices"`, in batches of at most 12 checks, one after the other (it can
   run while the review does): spawn `device-tester` *"device test <feature>-<backend>-1 on <backend>: checks in
   .tasks/<feature>.checks.md, only A1..A12"*, then `-2` with the next 12, and so on (each batch has its own
   `.tasks/<feature>-<backend>-<k>.device.md`). Cloud backends: open the session first, close it after the last
   batch. On a local backend, only the checks not already passed in a task device check; on every other backend,
   all of them (that platform hasn't seen them). Never `[human]` ones. Add to the prompt: *"evidence:
   a screenshot per check and one recording of the main flow"* (the human and `ui-reviewer` inspect rendered pictures, not just code).
   DEVICE=ERROR (busy, no device, wrong bundle) -> those checks become REALITY items; say once what would let them
   run, and continue. Don't wait for the device unless `"device_blocks_merge": true`.
2b. **Real-user verification** (optional, for web/CLI/pipeline repos): if `.factory.json` sets `"verify_cmd"` or
   `scripts/verify.cmd` has an active command, run `python scripts/factory.py verify <feature>` (proof goes to
   `.tasks/verify/<feature>.log` and `.tasks/verify/<feature>/`). `VERIFY=FAIL` -> fix round as in step 3.
   **Web UI with `## UI / UX`**: start the dev server, then spawn `web-tester` *"web test <feature> at
   http://127.0.0.1:<port>/: checks in .tasks/<feature>.checks.md, pages <paths>"* so desktop + mobile screenshots land
   in `.tasks/web/` and feed `ui-reviewer` (never drive a browser in your own context). `WEB=FAIL` -> fix round as in
   step 3; `WEB=ERROR` (no Playwright: `bash scripts/web.sh check` prints the install hint) -> say so once, and the
   visual checks go to REALITY.md. Stop the server after the last run.
3. **One feature review**: `python scripts/factory.py review-pack <feature> --base <BASE>`, then `reviewer`
   "review feature docs/specs/<feature>.md base=<BASE>, pack .tasks/<feature>.pack.md" (covers correctness, plus routine
   `S1` threat notes & abuse tests when no separate `security-reviewer` runs). **Plus**, spawn one `security-reviewer`
   "security review feature docs/specs/<feature>.md base=<BASE>, pack .tasks/<feature>.pack.md" when any task is **`S2`**,
   or the feature diff touches dependencies/lockfiles/CI/Dockerfiles, or a live probe is configured, or `.factory.json`
   sets `"always_security_review": true` (it can run while the device/web test does). **Plus, when the spec has `## UI / UX` and
   screenshots exist** (in `.tasks/device/`, `.tasks/web/` or `.tasks/verify/<feature>/`), spawn ONE fresh `ui-reviewer`
   (`ui_reviewer` model, ship-only by default, max 8 key screenshots): *"ui review <feature> base=<BASE>
   shots=<paths>"*. If `.factory.json` sets `"second_opinion_cmd"`,
   run `python scripts/factory.py second-opinion <feature> --base <BASE>` whenever the feature matches
   `"second_opinion_scope"` (`"s1_s2"` default, `"t2_plus"`, or `"all"`; it bundles `.pack.md` + the unified diff automatically).
   On `CHANGES` from any reviewer: read the cited `file:line` directly yourself (no separate `verifier` subagent). If every
   Important finding of a review is a verified false alarm, run `python scripts/factory.py review-waive <feature> --kind <review|sec|ui> --why "<code rationale>"`.
   **Live probe**: when `.factory.json` has a probe
   target (`"probe_start"`, or `"probe_mode": "remote"`) and any task is S1/S2, the `security-reviewer` also runs "probe <feature> base=<BASE>" (remote mode: it only writes the
   script; you read it, run `python scripts/factory.py probe-approve <script>` (the human gets one yes/no prompt naming the script and the address), then `bash scripts/box.sh probe <script> > .tasks/<feature>.probe.out 2>&1` yourself, and spawn it
   again with "probe results <feature>, output .tasks/<feature>.probe.out") (the API
   started in the box, the abuse cases sent for real). Confirmed findings, probe FAILs it explains, or a device FAIL
   -> proportional in-`Owns` guardrail lines first (step 5 of the task loop) -> one fix builder -> gate -> commit (**always** use a feature-level subject like `fix(<scope>): <what>`, never an already-committed task ID) -> one diff-only re-check per feature reviewer that said `CHANGES`, with the `recheck`
   model: `"re-check <feature> since=<sha before the fix>"` (never re-check already-committed task IDs at ship; an approved feature review automatically covers earlier task reviews). After `ui-reviewer` CHANGES, `WEB=FAIL` or `DEVICE=FAIL`,
   first re-run `web-tester` / `device-tester` / `python scripts/factory.py verify <feature>` (whichever made the
   screenshots) on the fix commit, so the `ui-reviewer` re-check judges fresh shots of the fixed UI, not the old ones.
   Still failing -> escalate to the human (`decisions add` / `findings add`);
   an unfixed security finding -> `factory.py findings add ...` (the full gate and CI then block until it is fixed or the human accepts it).
   The pull request is refused while a feature review has open `CHANGES` or is `VOID` (code changed after it): `python scripts/factory.py
   review-status <feature>` names the open review, re-check, or `CAP_REACHED`.
4. **Reality**: mark every `.tasks/REALITY.md` item the device test passed as `[x] (device-test)`. Ask the human
   only for what can't be scripted (camera quality, real network, feel, `[human]` checks), as one batched list.
   Done = no device FAIL, no open finding, the reviews approved. Open REALITY items (human checks, checks a busy
   device couldn't run) go into the PR under "After merge" and don't hold it, unless `.factory.json` has
   `"device_blocks_merge": true`. Merge, deploy as the spec says, and leave them in REALITY.md for the human.
5. `--milestone`: `security-reviewer` "milestone audit base=<last milestone sha>" (whole-diff audit plus the
   supply-chain pass over every dependency and CI change); `bash scripts/gate.sh --full` already ran the dependency
   audit; each escaped bug -> a guardrail (lint rule, type or test for its class; prose only when no check can) and
   a line in docs/guardrails.md; count suppressions (`git log -i --grep suppression:`) and the lines of
   `.factory/escape-allow.txt`; `python scripts/factory.py findings` must say 0 open. Tag the release (`v*`): CI
   then attaches an SBOM of what ships. With a probe target: `security-reviewer` "probe milestone base=<sha>" over
   every S1/S2 task since the last milestone. Optional: run `review-eval` / `checks` if this repo maintains them.
   Then one explore run (step 6b) if a device is available.
6. **Close**:
   - If the app has screens, `python scripts/factory.py map` must say OK (STALE: one builder brings the map up to date).
   - If the spec defines `## Invariants`, run `python scripts/factory.py invariants record <feature>` (goes into the closing commit).
   - If the feature added a part, a data store, an outside service or a trust boundary: update those lines of
     `docs/architecture.md` and mark fixed problems `-> fixed <sha>` (`factory.py architecture` STALE goes under "Waiting for you").
   - Name `"read_sample"` files (.factory.json, default 3; 0 = none) from the top of the review pack's risk ranking,
     each with `path:lines` and **one concrete failure mode or invariant to verify when reading it** (not a generic summary).
   - Write the feature cost report so `cost-trend` tracks progress over time: `python scripts/factory.py report --since base --out .tasks/<feature>.cost.md`.
   - Optional (only if requested or on `--milestone`): `.tasks/<feature>.states.mmd` + `factory.py evidence <feature>`,
     `telemetry --since base`, `cost-trend`, `review-stats`, `tidy --apply`.
   - Set STATE.md -> `Phase: done` and spec header -> `Status: done, shipped <date>`; push and open the PR. Its base is the
     branch given with `--base <branch>` on `ship` (autopilot's stacked features pass the previous feature's branch),
     else the main line; ship is the one owner of the push, `gh pr create` and the CI watch. The PR body has:
     the acceptance list, `## What checks did NOT cover` (2-3 concrete bullets from the reviewer's `## Unchecked / Blind spots`
     plus any mocked/unrun boundaries), and `## Decisions & defaults` (combining `Decided for you` and any `ASSUMPTION:`
     lines from `.tasks/*.notes.md`). CI repeats the gate + SAST + merge-blocker check.
     **Local-only / read-only remote (`"ship_mode": "local"`):** when `.factory.json` sets `"ship_mode": "local"` — or
     when `origin` is missing or read-only (push rejected with 403 / permission denied) — skip `git push`, `gh pr create`,
     and `gh pr checks`, write the full PR body above to `.tasks/<feature>.pr.md`, set spec header `Status: done, shipped <date> (local)`,
     and report the branch name and `.tasks/<feature>.pr.md` cleanly.
   - **Watch CI**: wait for checks to register after push (poll `gh pr checks <number>` up to 3 times, 10 s apart, until at
     least one check appears), then run `gh pr checks <number> --watch --fail-fast` in the background. Treat
     `"no checks reported"` (or 0 checks after waiting) as **not green** — report it under "Waiting for you" (`CI did not start: no checks reported`).
     Treat a `cancelled` run (e.g. after pushing to a base branch on a stacked PR) as needing a rerun (`gh run rerun <id>` or wait for the newer run), not a code failure.
     Red: read the failing job (`gh run view <run id> --log-failed | tail -40`), one fix round (builder, gate, push), watch once more; still red
     or env failure: one line under "Waiting for you" with the job name and last error line.
   - Always `bash scripts/adb.sh unlock` and `session stop` on any cloud backend still open. If a parallel leader runs,
     send `DEVICE=FREE branch=<this branch> pr=<url>`. Print the DECISIONS lists, open `factory.py kit-notes` (if any),
     and `python scripts/factory.py denials` (then clear with `python scripts/factory.py denials --clear`).
6b. **Explore run** (opt-in: `--milestone` or when requested by the human; never auto-run on every feature and never
   while a builder edits this tree): spawn `device-tester` *"device explore explore-<date> on <first local backend>:
   20 minutes"*. Walk `docs/feature-map.md` and report crashes, errors and dead ends in `.tasks/explore-<date>.device.md`.
   Each FAIL row -> `.tasks/TODO.md` under an actionable section; a crash on a shipped flow -> fix now.
7. **Suggest the next feature** (`.factory/leader.md` "Next feature" rule: `factory.py backlog`, one pick with a reason,
   written to STATE.md as `Next feature:`, its alternatives as `Alternatives:`). Only when an actionable item was
   picked, tell the human: "`/clear`, then reply `go` and I start intake on it." No unbuilt spec and no open TODO
   item outside the deferred sections, or `freeze=yes`: say nothing release-blocking is queued, ask what they want
   next, no `go`.
