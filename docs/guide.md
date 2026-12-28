# mandos guide (plain files, optional mods)

One leader session, a one-pass spec, a gated task loop, on-device checks by a tester agent, one "goldfish" review per
feature (a reviewer with a fresh context: it never saw how the work was made, so it judges only what is there), a human
reality check only for what can't be scripted. Copy the files into a repo (setup at the end).

Principle: **verify every load-bearing claim once, by the cheapest thing that can verify it, and put each
guarantee in the most stable layer that can hold it.**

## 1. Where the guarantees live

| Guarantee | Stable layer | Claude Code hook (fast feedback) |
|---|---|---|
| Commits only land on a tree that passed the gate | `.githooks/pre-commit` re-runs the gate unless the tree is stamped | a commit that would skip the hooks is refused for everyone: `--no-verify`, `-n`, a hooks path or git config on the command, hooks that are not active |
| The gate can't be made green by editing gate, hooks, settings, CI, scanner config or instruction files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.agents/`, `.gemini/`...) | `gate.sh` refuses to stamp (`class=protected`); `Edit` deny rules in settings for the kit's own files; the guard hook for the rest | builders can't Edit/Write those paths |
| A builder's PASS is checked, not trusted | `.githooks/pre-commit` verifies the signed `.gate-pass` stamp for the exact `git write-tree` (re-running `gate.sh` automatically if the tree changed; in `"strict"` mode builders run inside the offline box so project code cannot read the signing key, while in `"ship"`/`"off"`/`"no_box"` the leader re-runs `gate.sh` if it edited anything after the builder), and `--full` + CI run the full suite | agent shell commands touching the stamp or its key are refused; hand-back checks the stamp |
| Agents' file tools write inside the repo only | `blockWritesOutsideWorkingDirectories` (settings, every mode) | agent writes elsewhere are refused |
| A hijacked or broken guard can't wave an agent through | the guard hook has `onFailure: block` and fails closed for agents | - |
| Nobody re-points a session with a planted instruction file, or what the gate runs with a planted command file (`.factory.json`, `gate*.cmd`, `verify.cmd`, the kit's scripts and hooks, the box's files, workflows) | `factory.py trust` lock, signed per user outside git, so a cloned or pulled `trust.json` approves nothing; a new, changed or deleted file makes it `CHANGED`; `gate.sh`, `box.sh`, `verify` and `second-opinion` refuse to run until `TRUST=OK` | doctor and every session start report it |
| Git really runs the hooks | `upgrade` sets the executable bit on macOS and Linux, and `doctor` fails when a hook lacks it (git skips such a hook with only a hint) | a commit is refused while a hook can't run |
| No silent scanner suppressions | `gate.sh` (`class=suppression`) + `commit-msg` + CI label | - |
| No endless retries | `gate.sh` attempt budget (`class=budget`), agent `maxTurns` | - |
| A builder can't claim PASS without it | the stamp must equal the tree it leaves | result line checked at hand-back |
| Builders don't commit / push / stash / switch | the guard hook's agent git rules (settings deny only force-push and `--no-verify`) | agent git allowlist (read-only git, `add`, `restore`, `checkout -- <path>`) |
| Concurrency and nesting caps | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=2`, `..._SPAWN_DEPTH=1` | - |
| Nothing above was bypassed | **CI** runs the same gate + dependency check + SAST on every PR | - |
| A client's copy carries no kit | `factory.py export` removes kit paths from every commit and fails on any leak | builders keep task IDs out of code |
| Project code never runs with your rights | the gate runs installs and checks inside `scripts/box.sh` (pinned image, non-root, read-only, offline) | agents can't run docker, network tools or the toolchain here |
| "Tested" means the named tests ran | `gate.sh` fails when an `Acceptance -> check` test is absent from the log (`class=acceptance`) | - |
| A design choice that is hard to undo is decided by a person, once, and remembered | `factory.py lint` fails an approved spec that carries a `[blocking]` design finding without an outcome; `docs/decisions.md` and `docs/architecture.md` are leader-owned | agent writes to them are refused |
| A rule "for any input" is tested beyond its examples, by a test that can fail | `gate.sh` reads each test a spec names under `## Invariants` (`class=invariant`): generated inputs or a counted loop over every case, and a signed fail-first record (`gate.sh --red`, default for `S1`/`S2` + `Re-prove:`, opt-in for `S0` via `"invariant_red": true`) | - |
| Irreversible product actions are guarded | `factory.py lint` fails `## One-way doors` entries lacking a guard + test and warns on `T0`/`S0`; reviewers block missing guards | - |
| A review covers the code that lands and never loops forever | verdicts bind to `.pack.md` `Tree:` (via `SubagentHandback` in Claude Code, or `factory.py review-record` + automatic feature-scoped disk sync in `agy`/Codex/Gemini/Cursor); `.githooks/commit-msg` blocks both unfixed `CHANGES` and `VOID` task commits across every harness (`review-waive --why` logs false-alarm waivers without burning a round); task reviews scope to `Owns` and are covered by matching approved feature reviews | commits and `gh pr create` (on the feature's branch) refuse open `CHANGES` and `VOID` reviews; `PreToolUse` on `Agent` enforces per-kind `"max_review_rounds"` (default 2) and leader task-commit `Owns` |
| Task edits stay within `Owns:` across every harness | `gate.sh` checks `factory.py check-owns <ID>` (`class=owns`, off with `"owns_check": false`) before stamping | builder hand-back hook also enforces `Owns:` |
| Unmerged PR stacks and open reality checks don't pile up | `factory.py branch` / `launch-leader.sh` check `"max_stacked_prs"` (default 3) and `"max_open_reality"` (default 15) | - |
| Leader protocol doesn't tax subagent context | `.factory/leader.md` is trust-locked and Edit-denied; `CLAUDE.factory.md` is 8 lines | `SessionStart` loads `.factory/leader.md` for the leader only |
| A new repo can watch the gate before it blocks | `gate_observe_until` in the committed `.factory.json`, at most 31 days: `pre-commit` logs what it would block and lets it through; CI blocks as always | doctor WARNs while it is on |
| New dependencies are audited | `gate.sh` runs `gate.deps.cmd` on any manifest/lockfile change, `--full` and CI always | installs are leader-only (`class=deps`) |
| An install with network never runs what an agent's offline run left behind | every install takes the last commit plus the dependency files, never another working file; `box.sh install` clears the packages and the cache first; the gate's dependency check (`box.sh audit`) runs alone, with only the dependency files | - |
| An agent can't get its own dependency change installed | `gate.sh` installs from the last commit only; a changed set waits for the leader's `box.sh install`, which signs what it installed | agents can't run `box.sh install` |
| A pull request can't soften the checks it is judged by | CI takes `scripts/gate*.cmd` from the base branch; the `gate-change-approved` label (maintainers only) runs the new ones, in the run that adding it starts only (add it again after a push) | - |
| No open security finding or unchecked PR blocker ships | `gate.sh --full` refuses while `.factory/findings.md` has a `- [ ]` item; CI `Merge blockers` also checks unchecked `BLOCKER:` items in the PR body | - |
| Review skills are the ones you vetted | `factory.py skills` compares installed checksums with `.factory/skills.json` | doctor WARNs on change |
| A builder can't change what it is judged by | the task file, the check list, the spec and `REVIEW.md` are the leader's | agent writes to them are refused, by file tool and by shell |
| A run doesn't end with money or a lock left behind | - | the leader's `Stop` hook sends it back once: open cloud device session, device lock with no feature open, autopilot without a `Stopped:` line |
| The kit's own mods and portable skills are the files it shipped | `kit.json` holds checksums for every kit file, mod, and rendered `.agents/skills/factory-*/SKILL.md` (`portable_skills`) | doctor WARNs when an installed mod or custom skill differs |

**Auto mode.** Since Claude Code 2.1.283 a session starts in auto mode: a classifier approves or refuses each call
that no rule decides. The deny rules and the guard are checked before it, so it can only refuse more, never
less; it is one more filter, not a wall. Its settings (`autoMode`) and the switch that turns prompts into
refusals (`denyInsteadOfPrompting`) are read from your personal settings or `--settings` only, never from the
repo: `doctor` reports the mode and, once auto mode has refused a call here, points at your `autoMode` text. After 3 refusals
in a row or 20 in a session it asks instead of deciding, so a run nobody watches starts with
`claude --settings .claude/unattended.json`. Each refusal is logged to `.tasks/denials.md` by a hook. More:
`docs/unattended.md` in the mandos repository.

Hooks catch accidents and are not a security boundary (the guard fails closed for agents, but a hook can still be
skipped by the harness). The built-in permission settings, the gate and CI are the walls: use them. `.githooks/pre-commit`
verifies the signed `.gate-pass` stamp for the exact tree at the commit, re-running the gate when the tree changed
(under `"box_mode": "ship"` / `"off"` or legacy `"no_box"`, the leader re-runs `gate.sh` if it edited anything after the builder).

**Known limits of this model** (say them out loud rather than pretend):
- Every agent runs as your user on your machine. The guard reads command text. It judges every word the way the
  shell will read it (quotes and backslashes removed, brace lists expanded, `..` resolved, a wildcard matched against
  the leader-owned names), refuses eval, variables as commands, `$IFS`, `$'...'`, links and agents' PowerShell, keeps
  agents' writes inside the repository, and lets agents only read kit files; what it can't see is a program an agent
  writes and then runs outside the box. That is why agents can't commit, `.githooks/pre-commit` verifies the signed
  stamp for the exact tree (and under `"box_mode": "ship"` / `"off"` or legacy `"no_box"` the leader re-runs the gate after any edits of its own), `--full` runs
  at ship, and CI runs it again on every push.
- Docker scope is configurable via `"box_mode"` in `.factory.json`: `"strict"` (default when `"box"` is set without `"box_mode"`) runs every gate and agent project command inside offline Docker so untrusted project code cannot read `~/.factory/gate.key`; `"ship"` (recommended for solo/trusted repos on macOS/Linux) runs fast per-task/`--red` gates on the host and uses Docker for `box.sh install`, `audit`, `probe`, and `gate.sh --full`; `"off"` is a first-class host-only mode (`doctor` reports `OK box: mode=off`; legacy `"no_box": "<reason>"` still works and warns). Whenever project code runs on the host, CI is the hard wall against local key access. On Windows, measure both `"strict"` and `"ship"` with `telemetry`: for heavy `node_modules` / `pytest-xdist` repos, Docker's WSL2 `ext4` volume avoids NTFS and Windows Defender scans and is often ~2× faster than running on the Windows host.
- The leader's own risky verbs ask you first, each time: a networked command or a shell in the box, a dependency
  install, and a raw device command (`ask` rules in the settings). In a run nobody watches they are refused and
  parked.
- CI takes the gate's commands from the base branch, but a pull request can still change what those commands do
  through a test runner's own settings (`jest.config`, `pytest.ini`, the scripts in `package.json`). CI prints a
  warning that names such files; reading them is a person's job.
- `box.sh net "<cmd>"` (the leader's, one prompt each time) runs with network in the same work folder as the
  offline runs, so it can start what an offline run left in the packages. `bash scripts/box.sh install --force`
  first gives it a clean set.
- An agent's shell writes inside the repository or the temp folder only, like its file tools: a redirect or a
  `cp`, `mv`, `tee`, `touch`, `rm` whose target is elsewhere, or is written with a variable, is refused. The
  kit's scripts run from the repository root, in a command of their own.
- With a box, an agent's shell runs a fixed list of programs on this machine: reading and plain file commands,
  read-only git and the kit's scripts. Anything else is refused and goes through the box. A repo that needs one
  more name adds it: `"box_host_allow": ["yq"]` in `.factory.json` (only a program that can't start another one).
- The gate stamp (`.tasks/.gate-pass`) is signed (HMAC-SHA256) with a key in your home folder (`~/.factory/gate.key`), outside the
  repository, and names the task it passed for. A stamp without a valid signature is ignored and the gate runs
  again. An agent that could read the key could sign one; the guard refuses commands and file reads that name it,
  in any spelling, through its folder or by a wildcard. That is still a text check: a stamp forged past it would
  skip one task gate, and then meet the full gate at ship and the gate in CI.
- The box keeps project code off this machine and offline, but installs run with network, and a dependency's or the
  project's install scripts run during them. So the gate's own install takes its files from the last commit, never
  from the tree a builder edited, and a dependency set that differs from the last commit (a manifest, a lockfile,
  `.npmrc`, `.pnpmfile.cjs`...) stops the gate with `class=deps` until the leader has read the change and run
  `bash scripts/box.sh install`. Review such a change like code.
- The remote probe's host guard lives inside the probe script's process. It stops mistakes, not a hostile script,
  which is why only the leader runs a remote probe, and only after you approve that script against that address
  (`factory.py probe-approve`, one yes/no prompt; an edit to the script or the address needs a new one). It then
  runs alone: the container holds the approved script and nothing else, no repository and no packages.
- The invariant check reads the text of a test. It tells a test that draws generated inputs, or counts every case,
  from one that loops over a few written values; it can't tell a good generator from a poor one. That stays with
  the reviewer. The fail-first record says the test failed once in a run the builder broke on purpose; it does not
  say the builder broke the right thing.
- The model check (`scripts/gate.model.cmd`) was run against TLC 1.7.4 on a small model (a pass, a violation, an
  action that never fires); the selftest covers it with a stand-in checker. With a box, Java and the checker's jar
  have to be in the box image.
- CI reads a pull request's gate commands from the base branch. GitHub still runs the pull request's own copy of
  the workflow file, so protect `.github/` and `scripts/` with a branch ruleset or CODEOWNERS review.
- A review is tied to the files it read through a log in `.tasks/` (`reviews.log`). `.githooks/commit-msg` refuses a
  task's commit whose review no longer covers the code, in every harness; the same check before `gh pr create` is a
  Claude Code hook. The log is a local file, so this catches a slip, not a leader set on skipping it.
- `trust` reports a new, changed or deleted instruction or command file at every session start and in `doctor`, and
  until you approve it (`trust --accept`) the gate, `box.sh`, `verify` and `second-opinion` refuse to run
  (only `box.sh status|rm|gc` don't ask, and `gate.sh --check` asks when there is a box; `FACTORY_UNLOCK=1`, the leader's setup
  switch, skips the check in the gate and the box). The approval is signed
  with your gate key and kept outside git, so a `trust.json` that came with a clone or a pull approves nothing. Read
  what it lists in a repository you cloned before you approve it.
- Agents get no network: the one exception is a plain `curl` or `wget` to this machine with a short list of
  options. Web installs and `raw` in `device.sh` are the leader's. Agents can't read `.env` and key files, through
  the file tools or the shell. The leader itself does have network access (research, pushes, pull requests).

## 2. Roles
The model of each role comes from the project's preset (`python scripts/factory.py models` prints the plan; `balanced`,
`quality`, `economy`, and any role on its own with `"models"` in `.factory.json`). The effort is in each agent's file.
- **Leader** (one session per feature): `/factory-spec` → `go` (`/factory-build`) → `/factory-build ship` (plus `/factory-intake` for a spec written elsewhere or with `--draft`, `/factory-fix` for small `S0` fixes `<=50` prod lines / `<=2` files, `/factory-security` for on-demand security audits, and `/factory-guardrail` to turn recurring corrections into deterministic checks). Decides and commits;
  never edits implementation code (≤20-line T0 excepted), never re-runs checks, never drives the device by hand.
- **Builder** (`implementer`; `builder`, and `builder_risky` for T2/S2): a fresh one per task, resumed for that task's
  fix round so it keeps its context; two at once, each in its own worktree, for independent tasks: one task + tests
  (+ testIDs), gate, one line. With a box, it never runs project code on your machine: the gate does, inside the box.
- **Device tester** (`device-tester`): drives the emulator/phone through `scripts/device.sh` against
  `.tasks/<feature>.checks.md`, writes a PASS/FAIL table with evidence, returns one line.
- **Web tester** (`web-tester`, 30 turns): for web UIs, renders the leader's running localhost
  dev server in headless Chromium (or installed Chrome/Edge automatically; override via `WEB_BROWSER_CHANNEL` /
  `"web_browser_channel"`) through `scripts/web.sh` (desktop + mobile shots in `.tasks/web/`, console/page
  errors, failed or blocked requests, horizontal overflow, broken images, unlabeled controls), writes
  `.tasks/<name>.web.md` and returns `WEB=<PASS|FAIL|ERROR> checked=<n> failed=<ids|none> shots=<n> file=...`. It never
  edits app code and reaches nothing but loopback addresses.
- **Reviewer** (`reviewer`): plan review (only when it pays), one feature review, a per-task review for a foundational
  T2 task (one that later tasks build on); correctness, and at ship the `S1` threat notes and their abuse tests when no
  security reviewer runs; reads `REVIEW.md` and the review pack first; separates blocking `Important` bugs from
  non-blocking `## Carry-forward` items (`factory.py carry`, folded into the next task so clean commits don't stall);
  lists `## Unchecked / Blind spots`; second rounds check the fix diff and immediate callers of changed signatures on
  the `recheck` model (`strong` / `opus` in `balanced`). Never the author. Never more than one at a time per review.
  On `CHANGES`, the leader reads cited `file:line` directly (waiving pure false alarms via `factory.py review-waive --why`
  instead of spawning a separate verifier middleman).
- **Security reviewer** (`security-reviewer`, vetted security skills preloaded): S2 tasks before their commit; at ship
  when a task is S2, or the diff touches dependencies, CI or a Dockerfile, or a live probe runs (every feature with
  `"always_security_review": true`); on-demand audits via `/factory-security` and milestone audits. Findings need an attack path; the ones not fixed in the fix
  round go to `.factory/findings.md` and block ship.
- **UI reviewer** (`ui-reviewer`, ship-only): when a spec has `## UI / UX` and screenshots exist
  (`.tasks/device/`, `.tasks/web/` or `.tasks/verify/<feature>/`), inspects up to 8 key screenshots against `DESIGN.md` and `/factory-ui`
  to catch visual/UX defects. Backend-only features never spawn it.
- **Advisor** (`advisor`, read-only): one decision the human didn't make, one ADVICE line. It
  reads the project's memory first (`docs/decisions.md`, `docs/architecture.md`, `PRODUCT.md`, `DESIGN.md`, the
  feature map, guardrails, the spec's `Intent / tie-breakers` and `Rejected alternatives`, related specs and the
  TODO list) and prefers the long-term root-cause fix over the smallest diff; precedent only settles naming, copy
  and local style. Architecture, data-flow/state ownership and patch-vs-lasting-fix choices are the human's. Its
  pick is applied only at `confidence=high` + `sensitive=no`; anything else, or `ADVICE=PARK` (neither option holds
  up long-term), is parked under "Waiting for you" with its reason.
- **Researcher** (`researcher`, web reading only, no shell and no write tool): answers one question from pages it opens,
  the official docs for the version in your lockfile first, at most 3 times per spec (§6).
- **Challenger** (`challenger`, read-only): argues against one proposal that is hard to undo, without being told who
  prefers it. It may answer that it found nothing. More: `docs/independence.md` in the mandos repository.
- **Parallel leader** (`leader-<next>`, a second Claude Code session in its own window and worktree): builds the next
  feature during this one's ship, then ships itself when it gets `DEVICE=FREE`.
- **You**: answer the questions you're there for (the rest time out to Park / Advisor), approve the graph, run the few reality checks a device test can't, triage scanner findings.

How the prompts are written (keep it when you edit them): rules are plain sentences with their reason, without
capital-letter emphasis. A role on a stronger model (the reviewers, the advisor, the leader) gets no general
"check your work" line, only the check that is specific to its job. A role on a faster model (the builder, the
device tester) gets one line that names its real check: the gate, or the expected result of a device check. No
role runs at the highest effort level: `effort:` is `medium` or `high`.

## 3. The loop
**Spec** (once per feature, one pass): `/factory-spec` writes the spec, lints it, asks every open question in one batch,
makes the branch and approves it → you reply `go`.
**Intake** (only for a spec written elsewhere, edited by hand or made with `--draft`): lint → critical read → one batched
question round → plan review (skipped when lint has no FAIL and no task is S2) → BUILD / BUILD WITH CUTS / REFUSE → BASE,
STATE.md, REALITY.md.
**Build** (per task, dependency order): task file → fresh builder (two at once for independent tasks, in worktrees,
then `factory.py take`) → gate (in the box; named acceptance tests must have run) → checked result line → a review before
the commit for S2 (the security reviewer) and for a foundational T2 task (the reviewer), with the fix round done by the
same builder, resumed → one commit per task. Every other task is reviewed once, at ship.
**Ship** (per feature): full gate in the background (dependency audit; open findings block it) → device test of all
checks (or optional `factory.py verify <feature>` via `scripts/verify.cmd` / `"verify_cmd"` for web/CLI/pipeline repos) + one feature review (it also covers `S1` threat notes; + one security review when a task is S2, dependencies, CI or a Dockerfile changed, or a probe runs; + one ship-only `ui-reviewer` when `## UI / UX` has screenshots; + optional `factory.py second-opinion` cross-model review) → one fix round (capped at `max_review_rounds`) → reality items (passed
device checks close them) → PR with blind spots, decisions/assumptions, and `read_sample` verification questions (CI repeats the gate + Merge blockers; Watch CI waits for checks to register and treats `"no checks reported"` as not green) → `factory.py denials --clear` → `/clear`.
**Small S0 fix** (`<=50` prod lines, `<=2` files, no schema/API/security change): `/factory-fix` runs a fast single-task gate + PR flow without a full spec.

## 4. Risk
| Tier | Examples | Verification |
|---|---|---|
| T0 | renames, copy, config, docs, refactor covered by tests | gate |
| T1 | new logic, endpoints, UI behaviour | gate; feature review + device test at ship |
| T2 | auth, payments, migrations, concurrency, device, prod infra, runtime-only behaviour | gate + device test / you; a review before the commit when later tasks build on it (always for S2), else at ship |

S0 nothing untrusted (internal logic, refactors, copy, styling, read-only views calling already-protected routes) · S1 untrusted input or user data using existing boundaries (abuse tests; the feature review at ship checks the threat notes, no separate `security-reviewer`) ·
S2 **only** a task that actually implements or changes a trust boundary (S2 ⇒ T2; threat notes; the security reviewer per task; abuse cases run against the app). Keep S2 strictly to the task that implements the boundary check — use `/factory-security` for on-demand audits instead of over-tagging routine features as S2.

## 5. Device testing (any mobile OS, run by a tester agent)
- **Check list per feature**, written by the leader at intake: `.tasks/<feature>.checks.md`, one line per UI
  acceptance point: `- A3: open Notes -> tap New -> type a title -> tap Save -> the note is first in the list`. A check only one
  platform can do is tagged `[android]` or `[ios]`.
- **Backends** (`"devices"` in `.factory.json`, default `["android-local"]`; `bash scripts/device.sh platforms`):

  | Backend | Device | Driven by | Cost | When |
  |---|---|---|---|---|
  | `android-local` | an emulator, or a phone over USB | `scripts/adb.sh` | free | after each task and at ship |
  | `ios-local` | a booted iOS simulator on a Mac | agent-device | free | after each task and at ship |
  | `ios-cloud` | a remote iOS simulator on EAS Simulator (Expo projects) | agent-device | paid per session | at ship only |
  | `android-cloud` | a remote Android emulator on EAS Simulator | agent-device | paid per session | at ship only |

  Cloud backends need an Expo account with EAS Simulator enabled (`EXPO_TOKEN` or `eas login`), a simulator build
  of the app, and a session only the leader opens and closes (`device.sh --on <backend> session start|stop`,
  capped by `"cloud_max_minutes"`, default 30). No Mac and no cloud access: iOS checks go to REALITY.md for a human.
- **`scripts/device.sh`**: the tester's only device tool. Same verbs everywhere: `device`, `ui`, `tap-text "<label>"`,
  `tap @ref`, `type "<text>" @ref`, `swipe <dir>`, `launch`, `restart`, `open "<url>"`, `install`, `shot <name>`,
  `record start|stop <name>`, `log`, `bundle`. On `android-local` every `adb.sh` verb also works (`tap x y`,
  `key back`, `rotate`, `airplane on|off`, `wait`). `raw`, for anything else the backend's tool offers, is the
  leader's only: the guard refuses it for the tester.
- **`scripts/adb.sh`** (the Android backend): finds adb (PATH, `ANDROID_HOME`, `ANDROID_SDK_ROOT`, or Android Studio's SDK folder on Windows, macOS and Linux), picks the
  emulator first, then a USB phone (`ADB_SERIAL` overrides), reads the app id from `"android_package"`, holds the
  machine-wide device lock, and checks that the app runs this branch's JS (`bundle`: a release APK or a missing app
  fails it, since neither loads JS from Metro).
- **The tester**: the leader spawns `device-tester` *"device test <name> on <backend>: checks in ..."*. It restarts
  the app, does each check, reads the screen as text and screenshots visual checks, failures and (with "evidence")
  every check, reads the app's log after each step, retries a failed check once, then writes
  `.tasks/<name>.device.md` and returns `DEVICE=PASS|FAIL|ERROR checked=<n> failed=<ids> bundle=<...> file=...`.
- **What stays human**: camera and image quality, real network conditions, look and feel, `[human]` checks, and a
  platform with no backend here. Those stay in REALITY.md and never hold the merge.

## 5b. Parallel features (two leaders, two windows)
```
leader-A (window 1, repo, feat/A)         leader-B (window 2, ../repo-B, feat/B stacked on feat/A)
 build A ... ship A: launch-leader.sh B -->  intake B (questions time out to Park/Advisor) -> build B (gate only)
 device test A + review A + fix round  -->  UPSTREAM-MOVED: rebase between tasks
 PR A, adb.sh unlock, DEVICE=FREE      -->  rebase (main if A merged, else feat/A) -> ship B (device, review, PR)
                                       <--  FEATURE=BUILT ... (any time before)
```
- B's intake keeps tasks off the files A still changes (`.tasks/upstream-files.txt`); a task that must touch one
  has `deps: upstream` and is not ready until that file is removed (B removes it after its rebase).
- The device is never shared: A owns it from launch until `unlock`; B's device checks wait for its ship.
- Messages are plain lines: `FEATURE=BUILT name= branch= worktree= parked= decided=`, `UPSTREAM-MOVED`,
  `DEVICE=FREE branch= pr=`. Same-machine messages need Claude Code v2.1.234+ on native Windows (v2.1.224+ elsewhere).
- B's window is a normal interactive session: you can answer its questions or talk to it there.
- Cost: two Opus leaders for the overlap. Worth it when features are independent; when B needs A's files, don't launch.

## 6. Formats

### Gate lines (`scripts/gate.cmd` per task ~2 min; `scripts/gate.deps.cmd` when dependencies change; `scripts/gate.full.cmd` at feature end)
| stack | gate.cmd | gate.deps.cmd | gate.full.cmd |
|---|---|---|---|
| expo (default) | `gitleaks protect --staged --redact --no-banner && pnpm lint && pnpm exec tsc --noEmit && pnpm test -- --watchAll=false --verbose --maxWorkers=4` | `pnpm audit --prod --audit-level=high` | `semgrep scan --config p/default --config p/react --error --metrics=off --baseline-commit "$GATE_BASE" . && npx expo export --platform android --output-dir .tasks/expo-export` |
| node | `gitleaks protect --staged --redact --no-banner && npm run lint && npm run typecheck && npm test -- --verbose` | `npm audit --omit=dev --audit-level=high` | `semgrep scan --config p/default --error --metrics=off --baseline-commit "$GATE_BASE" . && npm run build` |
| python | `gitleaks protect --staged --redact --no-banner && ruff check . && mypy . && pytest -v -x` | `pip-audit -r requirements.txt --strict` | `semgrep scan --config p/default --config p/python --error --metrics=off --baseline-commit "$GATE_BASE" . && pytest -v` |
| rust / go / any | `gitleaks protect --staged --redact --no-banner && cargo clippy -- -D warnings && cargo test` | `cargo audit` (`govulncheck ./...`; any ecosystem: `osv-scanner scan source -r .`) | `semgrep scan --config p/default --error --metrics=off --baseline-commit "$GATE_BASE" . && cargo build --release` |
| unity | `gitleaks protect --staged --redact --no-banner && dotnet format --verify-no-changes --no-restore` | `dotnet list package --vulnerable` (check its output; wrap to exit non-zero) | `semgrep scan --config p/default --config p/csharp --error --metrics=off --baseline-commit "$GATE_BASE" . && "$UNITY_PATH" -batchmode -nographics -projectPath . -runTests -testPlatform EditMode -testResults .tasks/unity-tests.xml -logFile .tasks/unity.log -quit` |

Every command must exit non-zero on failure. Newer gitleaks: `gitleaks git --pre-commit --staged --redact`. Test
runners print test names (`--verbose`, `-v`): the gate checks each test a task names against the log. Plain `&&`
chains only: with a box the gate splits them, `gitleaks`/`semgrep`/`osv-scanner`/`trivy`/`grype`/`trufflehog` run here
and the rest runs inside the box (it is Linux, like CI: keep `core.autocrlf=false` or `* text=auto eol=lf`).

`scripts/gate.model.cmd` (optional, empty by default): the command that checks one TLA+ model; the gate adds the
model's file name and runs it inside the model's folder (TLC finds a module only there); `$MODEL_UP` leads back to
the repository root. It runs only for a spec invariant written as `model check`. Pin the checker (a
`tla2tools.jar` you keep in the repo or in the box image; it needs Java), for example
`java -XX:+UseParallelGC -cp "$MODEL_UP/tools/tla2tools.jar" tlc2.TLC -coverage 1 -workers 1 -metadir "$MODEL_UP/.tasks/tlc"`.
A model passes when the command exits 0 and its coverage lists no action as `0:0` (never fired).

`bash scripts/gate.sh --red <ID>` is the fail-first run of a task's invariant tests: the builder takes the
protection out (or has not written it yet) and the tests named for that task must fail. Each one seen failing
gets a signed line in `.tasks/<ID>.red`, which the task's normal gate asks for. It prints
`GATE=RED mode=red task=<ID> proved=I1,I2`, writes no stamp and uses no attempt. If `gate.cmd` wraps the test runner
behind a script, set `"red_cmd"` in `.factory.json` (e.g. `"red_cmd": "npx tsx --test {files}"`) or `"red_setup"` for
code generation steps.

### The box (`.factory.json`; `scripts/box.sh`; `scripts/box/<name>.Dockerfile`)
```
"box": "node",                       node (22, pnpm/yarn via corepack) or python (3.12 + venv); copy a Dockerfile for another stack
"box_mode": "ship",                  "ship" (fast host task/--red gates; Docker for deps/probes/--full), "strict" (default when "box" is set), or "off" (host-only, no Docker)
"box_install": "pnpm install --frozen-lockfile",   default by lockfile (pnpm / npm ci / yarn / pip -r requirements.txt); network on, once per lockfile change
"box_memory": "8g", "box_cpus": "6", "box_timeout_min": 20,   (default 6g; cap jest with --maxWorkers=4: inside a container it still sees every host CPU and starts one worker per CPU)
"box_copy_in": [".env.test"],        gitignored files the tests need (test keys only: the box runs untrusted code)
"box_copy_out": [".tasks/expo-export"],  paths copied back to .tasks/box-out/ after a run
"box_sync_out": ["static/dist"],     non-protected generated paths synced directly back into the working tree after `box.sh run` (symlinks stripped)
"box_deps_ignore": ["requirements-gpu.txt"]  host-only dependency files ignored by box install and per-task gate DEPS_CHANGED
"ship_mode": "local"                 optional: skip git push / gh pr create (or auto-fallback on read-only remotes) and write .tasks/<feature>.pr.md
```
`bash scripts/box.sh build | install | net "<cmd>" | audit "<cmd>" | run "<cmd>" | probe <script> | check | shell | status [--all] | ps | rm | gc`. `run` is offline,
read-only, non-root, no capabilities. Images (`mandos-box:<project>-<stack>-<hash8>`), volumes (`mandos-<project>-work|cache-<hash6>`, with automatic fallback to existing `factory-work|cache-*` volumes), and running containers (`mandos-<project>[-<task>]-<step>-<pid>`) carry human-readable names and `mandos.*` Docker labels so Docker Desktop and `box.sh status` / `ps` show what is running at a glance. Dependencies (`node_modules`, `.venv`) live in a volume per checkout; `factory.py
take` removes a worktree's volumes with the worktree (`gc` cleans the rest). Changing a Dockerfile rebuilds the image
on the next run. Don't bump a base image until its release is two weeks old; bump tag and digest together.

### Outside folders, read-only (`"read_only_dirs"` in `.factory.json`; paths in `.factory.local.json`)
For data that lives outside the repository and must never be written (model weights, test video, a dataset):
```
"read_only_dirs": {"models": "model weights", "video": "test video"}     committed: the names and what each holds
```
Each machine maps the names to its own paths: the leader asks the human for a path, then runs `python
scripts/factory.py dirs set models "D:\models"` (an ask rule: one yes/no prompt). That writes `.factory.local.json`
and an Edit deny rule (`Edit(//d/models/**)`) into `.claude/settings.local.json`, and keeps both files out of git
through `.git/info/exclude`: they hold this machine's paths. `dirs` lists the state, `dirs unset <name>` removes a
path, `dirs sync` rewrites the deny rules (a new worktree; launch-leader.sh runs it), and `dirs copy-in <name> <src> [<dest>] [--overwrite]`
(human-gated `ask` rule) copies a plain file from the repo or temp dir into a mapped folder safely.
- Reading: a session reads a folder only when it is a working directory. `scripts/launch-leader.sh` starts the leader
  with `--add-dir` for each folder; by hand, `python scripts/factory.py dirs --launch` (starts `claude`, or `agy` when `"harness": "agy"`; pass `--agy` to launch `agy` explicitly in a dual-harness repo), and the same for an
  unattended Claude run (`python scripts/factory.py dirs --launch --settings .claude/unattended.json`). It works the same
  in bash, Git Bash, zsh and PowerShell, also for paths with spaces. An allow
  rule such as `Read(//d/models/**)` does not open a folder outside the working directories, and
  `additionalDirectories` in the repository's settings counts only after the folder is trusted.
- Writing: an added folder is writable like the repo (in `acceptEdits` mode without a prompt); the deny rule is what
  makes it read-only for the file tools. The rule must read `//<drive letter in lower case>/...`: `//D:/...` never
  matches, which is why `dirs set` writes it. The guard refuses an agent's shell write outside the repository.
- Tests: the gate exports `FACTORY_DIR_<NAME>` (the box mounts the folder read-only at `/ro/<name>`). A test that
  needs a folder skips with a reason when the variable is unset; a gate that ran without one prints
  `missing_dirs=<names>` on its GATE line. On CI no folder exists: those tests skip there.
- `doctor`: FAIL for a mapped folder that is gone, a missing deny rule, or a local file git would commit; WARN for a
  name with no path on this machine. The narrow `Edit(//...)` deny rules written by `dirs set` in `.claude/settings.local.json`
  are exempted from the trust hash so mapping a folder does not trigger `TRUST=CHANGED` churn (broad or risky local rules still do).

### `.tasks/<ID>.md` (task file; the header line is parsed)
```
# T01 - <title>     tier: T1   sec: S0   deps: -
Goal: <one line>
Spec: docs/specs/<feature>.md
Owns: <paths, comma separated, incl. tests; package.json etc. must be listed to be editable>
Read first: docs/specs/<feature>.md §Acceptance (+ §Threat notes for S1/S2); <owns of deps>
Design: DR7; DF1: integer cents      (the records and design findings this task must follow; omit when none)
Build: - <bullet>
Out of scope: - <bullet>
Acceptance -> check: - A1 <point> -> <exact test name; or "device check A1" / "reality: ..." for what tests can't prove>
Abuse cases -> test (S1/S2): - <attacker does X> -> <test that proves it fails safely>
Setup: <install command, worktree runs only (not needed with a box), e.g. pnpm install --frozen-lockfile --prefer-offline>
Rules to restate: - <a CLAUDE.md rule this task must not break>
Guardrail (fix rounds): - <finding> -> lint rule <what it bans; the fix its message names> | type <...> | test <name> | property test <name> | none: <why>
Re-prove: docs/specs/<older feature>.md I1, I2      (only when this task changes files an older invariant protects)
```
The gate finds the task's spec through the `Spec:` line (then a spec path in `Read first:`, then the open feature
in `.tasks/STATE.md`), reads the `## Invariants` lines that name this task, and checks each test: `class=invariant`
when one loops over written values, counts no cases, or was never seen failing. A `Re-prove:` line adds older
invariants to that list. With no spec to read it logs `invariant check: no spec`, warns, and passes with `inv=skip`
on the `GATE=PASS` line: right for a quick fix, a missing `Spec:` line for a task of a feature.
The gate reads the `Acceptance -> check` targets: each one that is not a device/reality item must appear in the test
output as run (not skipped), or the gate fails with `class=acceptance`.

### Design notes, decisions and the architecture report
A spec's `## Design notes` hold what its design rests on: `Decisions reused:`, `Versions:`, `Research:` lines, and
design findings (`- DF1 [blocking|note] <where>: <problem> | why: ... | should be: ... | cost: ... | source: ...`).
`[blocking]` means one of three things: hard to undo later (a data model, a stored format, a public API, an auth
model), a security problem, or a cost that grows with every feature built on it. Intake asks you about each
blocking one and writes the outcome at the end of its line (`-> DR<n>`, `-> accepted: <who, why>`, `-> cut`);
`factory.py lint` fails an approved spec without one. A `[note]` is applied and listed under "Decided for you".
`"design_findings_max"` in `.factory.json` caps the findings of one spec (default 5).

`docs/decisions.md` (committed, leader-owned) is the memory: your durable choices, and what research found for
them, so the same question is not asked or researched twice. `python scripts/factory.py decisions` lists the
records in force, `decisions find <words>` prints the matching ones, `decisions add` writes one:
```
## DR7: Money is stored as integer cents
Date: 2026-11-25
By: human                         (human | advisor | leader)
Status: active                    (or: superseded by DR12)
Applies to: prices, balances, totals; src/billing/
Decision: store the smallest unit as an integer; format only at display
Why: float rounding drifts, and fixing stored data later is a migration
Sources: https://... (read 2026-11-25)
Review by: 2027-11-25             (set for a record that rests on research; past it, the record is STALE)
```
A record outranks a book or a web page. A stale one is checked again and superseded (`--supersedes DR7`), never edited.

Research: the `researcher` agent answers one question from pages it opens in that run: the official docs for the
version in your lockfile first (`python scripts/factory.py versions <package>`), then a list of trusted sites
(in `.claude/agents/researcher.md`; add yours with `"research_sites": ["..."]` in `.factory.json`). It has no
shell and no write tool, and its brief is treated as data. It runs for three things only: a choice that is hard
to undo, a security question, a fact about a technology the spec depends on; at most 3 times per spec.

Independence: the leader owes you correct work, not agreement. On security, personal data, data design,
technology choice, public contracts, failure and data loss, anything that can't be taken back, growing costs and
legal wording, it forms its own position first, also on a choice you state yourself, and recommends the shape
that still holds in a year. A hard-to-undo choice goes to the `challenger` agent, which is given the proposal
without whose it is and answers with the strongest case against it and the best lasting alternative, or with "no
serious objection". The leader changes its position for a new fact or argument only. When you overrule it, it
says the cost once, does it, and writes the record with `Against:` (what it advised) and, for a quick fix,
`Debt:` (what it costs later; reviewed after 6 months; any other choice against advice after 12). A record in
your name quotes your reply (`Said:`; the tool refuses one without it), and what the leader adds to carry it out
is kept apart (`Leader adds:`). A reply that names no option decides nothing. A fact you state is not a choice:
the decision resting on it is the leader's, with your statement under `Told:`. It doesn't raise a settled question again before the
review date. `python scripts/factory.py challenge-eval` gives the challenger six flawed proposals and two sound
ones; `challenge-eval score` says whether it objected to the flaws and stayed quiet on the sound ones.

`docs/kit-notes.md` (committed, leader-owned): what the kit itself got wrong or made harder during a run
(`python scripts/factory.py kit-notes`, `add`, `done K<n>`, `drop K<n>`). The same note again raises its `seen`
count. The leader shows the open ones at the end of a feature, with `"read_sample"` files (default 3) for you to
read, so you can judge what the factory produces.

`python scripts/factory.py tidy [--apply] [--days <N>]` clears what is settled, so the files a spec reads hold only what still
counts: decision records superseded more than 90 days ago move to `docs/decisions-archive.md`, kit notes closed
more than 30 days ago and architecture problems marked fixed are removed (all of it stays in git history), and so are
gate logs, review packs, screenshots, and `.tasks/apk/` binaries older than `"tidy_tasks_days"` (default 30, or `--days <N>`; not the open
feature's or a stacked, unmerged `feat/*` feature's, nor a screenshot or recording an open `.device.md`/`.web.md`
result table cites; empty subdirectories under `.tasks/{web,device,apk}/` are pruned too). It reports without touching: a note open for 90 days and seen once, a record past its review date, a review
check nothing has triggered, and `.tasks/` disk usage over `"tidy_tasks_warn_mb"` (default 50 MB). `tidy --apply` is optional: the leader runs it when you ask, or on `ship --milestone`,
not at every ship.

`docs/architecture.md` (committed, leader-owned; `/factory-architecture` writes it once per project,
`python scripts/factory.py architecture` says OK, STALE, CLASH or MISSING; override path with `"architecture_path"` in
`.factory.json` if a differently-cased `docs/ARCHITECTURE.md` exists on Windows/macOS):
```
# Architecture
As of: <commit> <date>
## What this is          (one paragraph: for whom, and its size today)
## Parts                 (each: what it does, where it lives, what it talks to)
## Data                  (the stores, the main entities, which part writes each)
## Boundaries            (where untrusted input becomes trusted; outside services)
## How it runs           (build, environments, configuration and secrets)
## Decisions in force    (DR numbers)
## Problems              (ranked, at most 10)
- P1 [blocking] src/db/: no migrations | why: a schema change loses data | should be: versioned migrations | cost: 2 days | source: src/db/init.ts:12 -> DR9
- P2 [later] src/api/: three ways to report an error | why: clients guess | should be: one error shape | cost: small
```
It is STALE when more source files changed since `As of:` than `"architecture_stale_files"` (default 60) or it is
older than `"architecture_stale_days"` (default 180).

### `docs/feature-map.md` (committed; every screen file must be named in it: `python scripts/factory.py map`)
```
# Feature map (the app as the user sees it; read before building, checking or testing a screen)
## Habits   `app/(tabs)/habits.tsx`
Reach: Home -> Habits tab (or deep link habits://today)
Shows: empty state "No habits yet" | list grouped Today / This week | streak count per habit | banner when offline
Elements: `habit-add` button; `habit-row-<id>` (tap = mark done, swipe left = delete); `habit-time` picker
Inputs allow: reminder time 06:00-22:00 in 30 min steps only; repeat daily | weekdays | custom days
Needs: a signed-in account. Seed: `pnpm seed:habits --account test-a` (three habits, one with a 5-day streak)
Device notes: the tab bar never stops animating: `ui` fails here on android-local, use `shot` + `tap`
```

### `docs/guardrails.md` (committed; one line per correction that became a check)
```
- 2026-03-04 streak shown and streak stored computed separately -> property test `streak shown matches the days logged` (T07)
- 2026-03-04 screens importing the habit store directly -> ESLint no-restricted-imports "use useHabits()" (T07)
```

### `docs/review-evals.md` (committed; the leader adds a case for every bug a review missed)
```
- E1 2026-03-04 range=3f2a9c1..8b1b74a expect=src/data/useHabits.ts - streak reset at midnight UTC instead of local midnight | found by: device test | runs: 2026-03-10 kept
- E2 2026-03-20 range=8b1b74a..c41d0e2 expect=CLEAN - a rename across the habit store, reviewed and in use for a month | runs: 2026-04-01 clean
```
A run is `missed`, `found` (no verify step ran), `kept` or `dropped` (the review found it and the verify step kept
or rejected it). A clean case (`review-eval add-clean`) holds a change with no bug: its run is `clean`, or
`flagged` when the reviewer raised a finding anyway. `review-eval list` counts both, so you see a reviewer that
misses bugs, one that flags good code, and a verify step that throws real bugs away.

### `docs/invariants.md` (committed; written by `factory.py invariants record <feature>` at ship)
```
- reminders I1 | property | `due date matches the scheduled alarm` @ src/lib/dates.test.ts | covers: src/lib/ | red: 2026-03-04 | confirmed: 8b1b74a3f2a9
```
One line per rule: its kind, its test, the files it protects (`covers:` on the spec line, else the task's `owns`),
the day the test was last seen failing with the protection removed, and the commit it was confirmed on.
`python scripts/factory.py invariants status` marks a line STALE when those files or the test changed since that
commit; the task that changes them proves the rule again (`Re-prove:` in its task file).

### `.factory/checks.md` (protected; the human approves each line through `commit-protected`)
```
- C1 | trigger: dangerouslySetInnerHTML | paths: \.tsx$ | check: the value passes through sanitize() first | source: PR 41; E3 | added: 2026-03-04
- C2 | trigger: subprocess\.run | paths: \.py$ | check: timeout is set | source: PR 58 | added: 2026-12-26 | mode: observe
```
A rule for reviewers that runs only when a line the diff adds matches `trigger` (and the file matches `paths`, or
`*`). `factory.py review-pack` puts the triggered ones in the pack (alongside an automatic `## Untouched callers of changed symbols` blast-radius map) with the lines that matched, and the reviewer
answers each enforced check. `factory.py checks add` needs two sightings for an enforced rule, or one sighting with `--observe` (shadow mode: logs hits and shows `[observe]` in the pack without blocking hand-back; `factory.py checks promote C<n>` promotes it to enforced). `factory.py checks` shows how often each
one triggered and marks one that nothing triggered for 60 days `PRUNE?`. At most 20 lines.

### `.tasks/CARRY.md` (the leader's "fix in next task" queue; `factory.py carry`)
```
# Carry-forward queue (non-blocking review items to fold into the next task or a pre-ship sweep)
- [ ] C1 (from T01, 2026-12-26) src/api/orders.ts:48 - extract shared timeout constant
- [x] C2 (from T01, 2026-12-26) src/ui/Cart.tsx:91 - memoize derived line total -> done in T02
```
Non-blocking `## Carry-forward` items from an `APPROVE` review go here (`python scripts/factory.py carry add "<file:line - fix>" --from <ID>`),
are surfaced by `factory.py status` and `SessionStart`, and get folded into the next task touching those files (or a small
pre-ship cleanup commit) without holding up the current commit.

### `.tasks/<name>.verify.md` (optional/historical verification records; `factory.py review-stats` also counts `CONTEST:` and `WAIVED`)
```
# <name> - verification of .tasks/<name>.review.md
VERDICT: CHANGES
- 1 CONFIRMED src/x.ts:42 - the empty list reaches .at(0) and throws; test `list shows empty state` fails on it
- 2 REJECTED src/y.ts:10 - the null branch is unreachable: the caller filters nulls at src/y.ts:4
```

### `.factory/escape-allow.txt` (protected; the human approves each line through `commit-protected`)
```
# regex against "<path>: <added line>"
^src/api/_generated/
^src/lib/legacy-sdk\.ts: .*@ts-expect-error
```

### `.tasks/<feature>.states.mmd` (the leader writes it at ship for features with visible states; shown in the evidence pack)
```
stateDiagram-v2
  [*] --> NoHabits
  NoHabits --> AskingPermission: adds the first habit with a reminder
  AskingPermission --> Scheduled: allows notifications
  AskingPermission --> SavedNoReminder: refuses
  Scheduled --> Due: the time arrives
  Due --> Done: marks it done
```

### `.factory/flaky.txt` (leader-owned; the gate re-runs once when a failure's log names a listed test)
```
test_upload_retries_on_timeout | depends on a 2 s network timer on CI | expires 2026-12-31
```

### `.factory/findings.md` (leader-owned; `gate.sh --full` refuses while a `- [ ]` item is open)
```
- [ ] F1 2026-11-09 high src/api/upload.ts - path from the client reaches fs.readFile | source: review | fix: T14
- [x] F2 2026-11-02 med src/auth/session.ts - token compared with == | source: semgrep | fixed in 3f2a9c1
- [~] F3 2026-10-28 low package.json - dev-only ReDoS in a test helper | accepted by the owner, 2026-10-28: never reaches prod
```
`python scripts/factory.py findings add "<sev> <where> - <what> | source: <...> | fix: <plan>"` appends the next F<n>.
A fix makes an item `[x]`; only the human writes `[~]` (the leader asks, as a sensitive question).

### `.factory/skills.json` (written by `factory.py skills --accept`; the security reviewer's skills, as you vetted them)
`doctor` and `factory.py skills` compare the installed `secskills-core` plugin (version + a checksum per skill folder)
with this file: `SKILLS=OK`, `UNVETTED` (never accepted), `CHANGED` (plugin updated: re-read the five skills, then
`--accept`) or `MISSING` (plugin not installed: `claude plugin marketplace add trilwu/secskills`, then `claude plugin install secskills-core@secskills-marketplace`).

### `.tasks/STATE.md`
```
Feature: docs/specs/<feature>.md      BASE: <sha>
Phase: intake | build | ship | done
Current task: <ID> (<writing-task-file | building | reviewing | fix-round | committing>)
Last decision: <one line, why>
Blocked / parked: <IDs and why, or ->      Questions for the human (end of run): <list or ->
Next step: <the leader's closing line: each reply that moves something now, in backticks, with what it does>
Next feature: <spec path, or a short name when it has no spec yet> (suggested <date>)
Alternatives: <a> | <b>
```
`Next step:` is the text of the `Next:` line the leader ends its message with, for example
``Next step: `D2 1` build it in the kit | `D2 2` build it here``, or `nothing to reply; waiting for the phone`.
The last two lines are written when no feature is open: the leader's pick of what to build next and up to two
alternatives. The `next-step` mod turns all three into buttons.

### `.tasks/denials.md` (written by a hook; inspect with `factory.py denials`, clear at ship with `factory.py denials --clear`)
One line for each call auto mode refused: `- <date time> <tool> (<agent>): <the classifier's reason> | <start of the command>`.

### `.tasks/DECISIONS.md` (the leader writes it; printed at the end of every run)
```
# Decisions - <feature>
## Waiting for you (parked: nothing is built on these)
- [ ] D3 (T05): store photos on device or in the cloud? A) device B) cloud | blocks T05,T06 | leader's pick: A
## Decided for you (review; each can be undone)
- D1 (intake): empty-state copy -> "No notes yet" | advisor, high: matches other empty states (src/ui/Empty.tsx) | undo: one string
- D2 (T03): sort order -> newest first | timeout -> advisor, high: spec A4 says "recent" | undo: one line in useNotes
```

### `.tasks/REALITY.md`
```
# Reality gate (a task with an open item is "built", not "done"; passed device checks close them)
- [x] T02: login with expired token is rejected (device-test)
- [ ] T04: a recipe photo is readable in low light (who: human, when: before merge)
```

## 7. Files
```
AGENTS.factory.md                harness-neutral core instructions (used by `factory.py adapter` to generate `AGENTS.md`)
CLAUDE.factory.md                short 8-line shared block pasted into the repo's CLAUDE.md (Claude adapter)
.factory/leader.md               leader protocol (loaded leader-only by SessionStart; trust-locked, Edit-denied)
.claude/settings.factory.json    merge into .claude/settings.json (hooks, explicit allowlist, ask/deny rules, caps)
.claude/unattended.json          for a run nobody watches: `claude --settings .claude/unattended.json` (prompts become refusals)
.claude/agents/                  implementer.md, reviewer.md, security-reviewer.md, ui-reviewer.md, device-tester.md, web-tester.md, advisor.md, researcher.md, challenger.md
.claude/skills/                  factory-spec, factory-intake, factory-build, factory-fix, factory-guardrail, factory-ui, factory-auto, factory-architecture, factory-security
.agents/skills/                  (generated by `adapter --write` or `--tier core`) portable factory-* skills for Antigravity (`agy`), Codex, and Cursor
.agents/hooks.json               (optional, generated by `adapter agy --write --hooks`) Antigravity protojson PreToolUse + SessionStart hooks
scripts/                         gate.sh, gate.cmd, gate.deps.cmd, gate.full.cmd, gate.model.cmd, verify.cmd,
                                 box.sh, device.sh, adb.sh, web.sh, launch-leader.sh, factory.py, hook.sh, selftest.sh
scripts/box/                     node.Dockerfile, python.Dockerfile (pinned base images for the box)
.githooks/                       pre-commit, pre-merge-commit (same file), commit-msg
.github/workflows/factory-gate.yml
docs/specs/_TEMPLATE.md          spec template (with optional ## UI / UX and ## One-way doors sections)
docs/DESIGN.template.md          optional UI design contract template (copy to DESIGN.md for UI repos)
.factory/kit.json                kit version, adoption layers (`gate`/`core`/`full`), checksums of every kit file,
                                 portable `.agents/skills/`, and mods, plus the Claude Code version last checked on
.claude/.gitignore               keeps settings.local.json and Claude Code's worktrees out of git
.worktreeinclude                 local-only files Claude Code copies into a builder's worktree (task files, env files)
REVIEW.md                        this repo's review rules (edit it; reviewers read it first)
scripts/.gitattributes           LF line endings for the kit's scripts (and .githooks/.gitattributes for the hooks)
docs/feature-map.md              (written in the repo) the app as the user sees it, one entry per screen
docs/architecture.md             (written in the repo) the project as built, and its ranked design problems
docs/decisions.md                (written in the repo) durable choices and what research found; specs reuse them
docs/kit-notes.md                (written in the repo) what the kit itself got wrong, for you to read after a feature
docs/guardrails.md               (written in the repo) corrections that became lint rules, types or tests
docs/review-evals.md             (written in the repo) bugs a review missed and clean changes, re-run against the reviewer
docs/invariants.md               (written in the repo) every rule "for any input": its test, the files it protects, when it was last proved
.factory/checks.md               (written in the repo) review checks that run only when a diff triggers them
.factory/escape-allow.txt        (written in the repo) escape hatches the human allowed
.factory/findings.md             (written in the repo) open security findings; ship waits for them
.factory/skills.json             (written in the repo) the security reviewer's skills as you vetted them
.factory/trust.json              (written in the repo) the repo's own instruction, settings, hook and command files as you approved them
                                 (your signed approval itself is kept per user in ~/.factory/trust/, outside git)
```

## 8. Setup (per repo)
The steps in short; `kit/INSTALL.md` in the mandos repository has them in full, for a Claude Code session to follow.
1. Create `.factory.json` (step 5), then `python "<mandos>/kit/scripts/factory.py" upgrade "<mandos>/kit" --apply` from the
   repo root (or adopt incrementally: `--gate-only` / `--tier gate` installs the 16-file Level 1 Safety Net — `gate.sh`, `.githooks/`, `box.sh`, and CI — while `--core-only` / `--tier core` installs the 26-file harness-neutral core; promote later with `--tier core` or `--tier full`). It copies every selected file, keeps a file of yours that differs (the kit's version goes to `<file>.new`)
   and merges its settings into an existing `.claude/settings.json`. Without one, make it from
   `.claude/settings.factory.json`; paste `CLAUDE.factory.md` into `CLAUDE.md`. For Antigravity (`agy` CLI / IDE), Codex, Gemini CLI, Cursor, or side-by-side Claude Code + `agy` repos, also run `python scripts/factory.py adapter [agy|codex|gemini|cursor] --write [--hooks]` (`docs/harnesses.md`).
2. Edit `scripts/gate.cmd`, `scripts/gate.deps.cmd` and `scripts/gate.full.cmd` for the stack (§6; test runners
   verbose), `REVIEW.md` for what "broken" means in this repo, and `.worktreeinclude` for any other untracked file
   the tests need.
2b. The box (choose `"box_mode": "ship" | "strict" | "off"` in `.factory.json`; `"ship"` and `"strict"` need Docker running, `"off"` runs host-only with no Docker required): `"box": "node"` or `"python"` in `.factory.json` (step 5),
   `box_copy_in` for gitignored files the tests need, then `FACTORY_UNLOCK=1 bash scripts/box.sh build` (the install and a first
   `box.sh run "pnpm test"` come in step 6). Another stack: copy a Dockerfile in `scripts/box/`, keep the `LABEL` line and a
   non-root user, pin the base image by tag and digest.
3. Nothing to add to `.gitignore` or `.gitattributes`: the gate makes `.tasks/` ignore itself and the kit brings its
   own ignore and line-ending files. Keep the kit out of the app's lint config too: put ignore flags in `gate.cmd`
   (e.g. `eslint . --ignore-pattern .claude/ --ignore-pattern scripts/`), not in the app's files, so an export
   leaves no trace.
4. On macOS and Linux `upgrade` has set the executable bit on the hooks and scripts; on Windows tell git about it, for
   everyone who clones the repo there: `git add -A && git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh`. Then
   `git config core.hooksPath .githooks`, or, in a husky repo, make `.husky/pre-commit`, `pre-merge-commit` and
   `commit-msg` run `bash .githooks/<name> "$@"`.
5. `.factory.json` (turns the hooks on): `{ "gate_attempts": 3, "protected_paths": [], "android_package": "<app.json expo.android.package>",
   "question_timeout_min": 15, "worktree_copy": [], "device_bundle": "metro", "metro_port": 8081, "devices": ["android-local"], "ios_bundle_id": "<ios.bundleIdentifier>", "cloud_max_minutes": 30, "models_preset": "balanced", "device_blocks_merge": false, "box": "node", "box_mode": "ship" }` (`worktree_copy`: untracked paths a second worktree needs,
   e.g. `["apps/api/.env", "eas.json"]`; box fields in §6). Optional: `"invariant_check": false` turns the invariant
   check off; `"invariant_red": true` turns fail-first `--red` on for `S0` tasks too (default is `S1`/`S2` + `Re-prove:` only; `false` disables it everywhere); `"max_review_rounds": 2`, `"max_stacked_prs": 3`, `"max_open_reality": 15`; `"verify_cmd"` (or `scripts/verify.cmd`; with a box `verify` runs inside it, `"verify_host": true` runs it on this machine instead, for tools the box lacks: a browser, a device), `"second_opinion_cmd"` (`"second_opinion_scope": "s1_s2" | "t2_plus" | "all"`: the leader's policy for when to call it; doctor checks the value, the command itself doesn't filter), `"architecture_path"`, `"check_timeout_sec"`; `"gate_observe_until": "YYYY-MM-DD"` (at most 31
   days ahead, and only once committed) lets commits through that the gate would block, logged in
   `.tasks/observe.md`, so a repo that just got the kit can see what the gate catches before it enforces.
6. With a box, install first, so `--check` and `doctor` see the box's own tools (ruff, mypy, pytest, local-bin
   tools): `FACTORY_UNLOCK=1 bash scripts/box.sh install` (the command files are approved only in 6c, and the box
   refuses to run before that). Existing project: patch production deps until `scripts/gate.deps.cmd` passes. Then
   `FACTORY_UNLOCK=1 bash scripts/gate.sh --check` (lists missing tools, here and in the box) and the adoption gate `FACTORY_UNLOCK=1 bash scripts/gate.sh init`.
6b. Security reviews: `claude plugin marketplace add trilwu/secskills`, then `claude plugin install secskills-core@secskills-marketplace`, if you don't have it,
   read its five review skills once (reviewing-code-changes, auditing-code-for-vulnerabilities, auditing-supply-chain,
   reviewing-cryptography, securing-ai-systems), then `python scripts/factory.py skills --accept`. Repeat when
   `doctor` says `SKILLS=CHANGED`.
6c. Approve the repo's own instruction, settings and command files once: `python scripts/factory.py trust` lists them (read
   them: a planted `CLAUDE.md`, settings hook or MCP server steers every session, and `.factory.json`, `gate*.cmd`,
   `verify.cmd`, the kit's scripts and hooks, the box's files and the workflows say what runs), then `trust --accept`.
   The approval is signed with your gate key and kept outside git, so each person (and each machine) approves once;
   a `trust.json` that came with a clone approves nothing. Until then, and after anything is new, changed or
   deleted, the gate, the box, `verify` and `second-opinion` refuse to run; doctor and every session start say so.
6d. Your machine: no `CLAUDE_CODE_EFFORT_LEVEL` in the environment (doctor fails on it; it overrides every agent's
   effort). Set your own level with `/effort` instead.
7. `bash scripts/selftest.sh`: 1600+ checks (the box part runs only with Docker up; on macOS it needs GNU
   sed and date first on PATH, `brew install gnu-sed coreutils`; the kit's other scripts don't). Rerun after any edit to these
   files and after Claude Code updates. Then `python scripts/factory.py doctor` -> `DOCTOR=PASS` (checks hooks — both negative stamp-write denial and positive benign agent `git status` — instruction-file path drift, third-party hooks/plugins outside repo trust, Docker, and gate speed; WARN lines say
   what is optional or worth fixing). `python scripts/factory.py telemetry [--feature <slug|active>] [--last <Nd|Nh|N>] [--json]` breaks down gate failures into 4 root-cause buckets (`code`, `spec_scope`, `deps_security`, `env_harness`), Docker `box` time by step (`gate`, `full`, `red`, `install`, `audit`, `verify`, `manual`), web/verify runs, rule-tagged hook refusals, and a two-number SDLC speed & stability summary (scoping gate-speed hotspots to the recent 20 runs so fixed bottlenecks clear automatically).
8. Start the emulator (or plug in the phone), then `bash scripts/adb.sh device` and `bash scripts/adb.sh ui` to check it works.
9. Questions: install the `question-timeout` mod once per machine (INSTALL.md step 9) to get the click dialog
   with a time limit; without it the leader asks in plain text with a timer. `question_timeout_min` sets the wait
   for both (default 15, 0 = the dialog never closes and is then refused in favour of plain text). Claude Code's
   own `askUserQuestionTimeout` isn't used: it is a per-user setting, it never starts with Remote Control
   connected, and it pauses while the terminal has focus. A second optional mod, `next-step`, shows the next step
   (`go`, `/clear`, `/factory-build`...) as buttons above the prompt box; every press (including `go`) puts its text
   in the prompt box and waits for Enter. Parallel leaders
   need Claude Code v2.1.234+ on Windows (`claude --version`) and Windows Terminal (`wt.exe`) for the new window;
   otherwise the script prints the command.

## 9. Upgrading a repo to a new kit version
1. `python scripts/factory.py upgrade <new kit folder>` prints the plan (ADD / UPDATE / KEEP / MERGE / GONE); add `--apply`.
   Unmodified editable files update in-place, `.claude/settings.json` merges automatically (keeping your custom rules
   and dropping obsolete wildcards), verbatim `CLAUDE.factory.md` / `AGENTS.factory.md` blocks in `CLAUDE.md` / `AGENTS.md`
   update in-place, and portable `.agents/skills/factory-*/SKILL.md` files refresh automatically whenever present (or in `--tier core`).
2. Merge any remaining `<file>.new` and delete it (for `Edit`-denied paths like `.github/workflows/*`, write the merged
   file under `.tasks/staged/<path>`).
3. `bash scripts/selftest.sh` and `python scripts/factory.py doctor`, then stage everything and commit it with
   `python scripts/factory.py commit-protected "chore: mandos <version>" [--from .tasks/staged] --files <all staged + .tasks/staged files>` (comma- or space-separated, one yes).
A repo with no `.factory/kit.json` came from a kit older than the manifest: upgrade treats every differing file as
yours (KEEP), so merge each `.new` file by hand.

## 10. Client handover (`factory.py export`)
Work in your own private repo with everything committed. The client gets a copy made by the export, never the repo.
- `python scripts/factory.py export ../client-copy` (history mode, the default; needs `pip install git-filter-repo`):
  a fresh clone of the current branch, rewritten so every kit path is gone from every commit: the manifest's files
  plus `.claude/`, `.agents/`, `.agent/`, `.gemini/`, `.factory/`, `.githooks/`, `.tasks/`, `docs/specs/`, `CLAUDE.md`,
  `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `REVIEW.md`, `.worktreeinclude`, `.mcp.json`, `.factory.json`. Commits that only touched kit files disappear and
  task IDs leave the commit subjects; authors, dates and the order of your code changes stay.
- `--mode snapshot` (files only, no history) or `--mode squash` (one commit, `--message "..."`); `--branch <b>`;
  `--test "<cmd>"` runs the client's tests in the copy.
- **Leak check** (every mode): kit paths still present, AI attribution, `.tasks/` or `docs/specs/` references, result
  lines (`GATE=`...), kit script names, task IDs in commit messages or code comments. Any hit makes `EXPORT=FAIL`;
  the full list goes to `<dir>.export.txt` (next to the copy, not inside it). Fix the code and export again, or
  accept a legitimate hit with a regex in `.factory.json` `"export_allow"` (e.g. `"anthropic"` for an app that
  calls the Claude API).
- `.factory.json`: `"export_exclude"` adds paths to remove; `"export_keep"` lists kit paths the client should get.
- The private repo's pull requests, issues and CI logs never travel with git. Push the copy to the client's remote yourself.
