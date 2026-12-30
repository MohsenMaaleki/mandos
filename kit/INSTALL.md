# Install the factory kit into this repository (any coding agent: Claude Code, Antigravity `agy`, Gemini CLI, Codex, OpenCode, or Cursor)

You are running inside the project repository. You can bootstrap Mandos in one command without needing a local clone path (`uvx --from git+https://github.com/MohsenMaaleki/mandos mandos init` or `curl -fsSL https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python3 -`), or if the human gave you a local kit folder (call it KIT; it contains this file), run `python "KIT/scripts/factory.py" init`. Do every step below in order, without asking, except the optional Claude mod installs in step 9 and the human approvals in step 10.
Report one line per step. Use `bash` and `python` commands: Git Bash on Windows, the normal shell on macOS and Linux
(`python3` where `python` is not a command there). Never edit files inside KIT.

Read this whole file first. KIT is outside this repo, so every Read of a file in KIT asks the human for permission,
before step 7 and after it (the kit's settings don't block reads outside the repo, and don't allow them either), and
a session started with `--settings .claude/unattended.json` refuses it. One read of this file up front saves a prompt
per step. The kit's files are copied by `factory.py upgrade` (a script), which needs no Read.

No inline code in shell commands (`python -c "..."`, `node -e "..."`, heredocs): the permission check cannot analyse
it and asks the human every time. Write helper code to a file under `.tasks/` (for example `.tasks/merge.py`) and
run that file; `.tasks/` is never committed.

## 1. Check the ground
- `git rev-parse --show-toplevel` must be this folder, the tree clean (`git status --porcelain` empty). Dirty tree:
  stop and tell the human to commit or stash first.
- `claude --version` is 2.1.319 or newer; `docker info` works (if not, ask the human: start Docker for `"box_mode": "ship"` | `"strict"`,
  or choose host-only `"box_mode": "off"` in `.factory.json`).
- Note whether `.factory.json`, `.factory/kit.json` or `scripts/gate.sh` already exist (an older kit: this is an upgrade).

## 2. Detect the stack
Look at the root: `app.json` with `expo` + `pnpm-lock.yaml` = **expo**; `package.json` = **node**; `requirements.txt`
or `pyproject.toml` = **python**; `Cargo.toml` = **rust**; `*.sln`/Unity `ProjectSettings/` = **unity**. Read the
package manifest's scripts to learn the lint, typecheck and test commands and the test runner. Expo/React Native:
read `app.json` for `expo.android.package`.

## 3. Create `.factory.json` (before copying: the kit's tools need it to find the repo root)
Choose `"box_mode"` to match the repo's threat model and speed budget:
- `"ship"` (recommended for solo/trusted repos): fast per-task & `--red` gates run on the host; Docker isolates `box.sh install`, `audit`, `probe`, and `gate.sh --full`.
- `"strict"` (default when `"box"` is set without `"box_mode"`): every task gate and agent project command runs inside offline Docker.
- `"off"`: host-only mode with zero Docker overhead (git hooks, `Owns:`, signed stamps, and CI still enforce the rules; no `"no_box"` excuse needed).
```json
{ "gate_attempts": 3, "protected_paths": [], "question_timeout_min": 15, "worktree_copy": [],
  "android_package": "<expo.android.package, or omit>", "device_bundle": "metro", "metro_port": 8081,
  "box": "node", "box_mode": "ship" }
```
`box`: `node` for expo/node, `python` for python (omit `box` and set `"box_mode": "off"` if Docker is not used). Another stack: after step 4 (before step 7 locks `Edit`, or later via `.tasks/staged/scripts/box/<name>.Dockerfile` + `commit-protected --from .tasks/staged`), copy the closest Dockerfile in
`scripts/box/` and adapt it. For repos that commit generated bundles (e.g. `static/`), add
`"box_sync_out": ["<path>"]` in `.factory.json` so `box.sh run` syncs sanitized plain files back directly.

## 4. Copy or upgrade the kit
For a brand-new install, `init` creates `.factory.json`, copies the right tier of files, wires `.githooks`, writes stack-matched `scripts/gate*.cmd`, and syncs `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` / `.agents/skills/` / hooks in one step:
```
python "KIT/scripts/factory.py" init [--harness auto|claude|agy|gemini|codex|opencode|cursor|all] [--box-mode ship|strict|off]
```
For an already-installed repo, upgrade in-place (omit `"KIT"` to fetch the latest release from GitHub automatically, or pass `"KIT"` / the Mandos root folder):
```
python scripts/factory.py upgrade --apply
```
*(Progressive adoption & other harnesses: pass `--gate-only` / `--tier gate` to install only the 16-file Level 1 Safety Net — `gate.sh`, `.githooks/`, `box.sh`, and CI, optionally paired with `"gate_observe_until"` — and later promote to `--core-only` or `--tier full`. For Antigravity (`agy` CLI), Codex, Gemini CLI, Cursor, or another non-Claude harness alone: set `"harness": "<name>"` in `.factory.json` (`"agy"`, `"codex"`, `"gemini"`, `"cursor"`), pass `--core-only` to skip `.claude/` files, and run `python scripts/factory.py adapter --write [--hooks]`. If the user uses **both Claude Code and `agy` CLI** in the same repo, keep the full install and run `python scripts/factory.py adapter agy --write [--hooks]` so `AGENTS.md` and portable `.agents/skills/` stay synced side-by-side. See `docs/harnesses.md` in the mandos repository, next to KIT: it is not copied here.)*
It prints ADD/UPDATE/KEEP per file. KEEP means a file of the same name already exists here and differs: the kit's
version is next to it as `<file>.new`. Merge each `.new` (keep the repo's customizations in `gate*.cmd`,
`REVIEW.md`, `.worktreeinclude`, the workflow; for `Edit`-denied paths on an already-installed repo, write the merged
result under `.tasks/staged/<path>` and pass `--from .tasks/staged` to `commit-protected`), then delete the `.new`.
Then `git config core.hooksPath .githooks` (husky repos: make `.husky/pre-commit`, `pre-merge-commit`, `commit-msg`
run `bash .githooks/<name> "$@"` instead).

## 5. Gate commands for the stack
Edit `scripts/gate.cmd`, `scripts/gate.deps.cmd`, `scripts/gate.full.cmd`: one command line each, `&&`-joined, using
the repo's real scripts (keep `gate.cmd` fast <=45s — e.g. `pytest -v -x -n auto -m "not slow"` — and put the full
suite + `semgrep` in `gate.full.cmd`; `gate.sh --full` deduplicates overlapping test runners automatically, or add
`# standalone` to `gate.full.cmd`). The test runner must print test names
(`jest --verbose`, `pytest -v`, `vitest --reporter=verbose`). Keep `gitleaks protect --staged --redact --no-banner`
first in `gate.cmd`. Fill `REVIEW.md` "What broken means here" with three lines that fit this app (keep it short).
For apps with a Web or Mobile UI, optionally copy `docs/DESIGN.template.md` to `DESIGN.md` and fill in the repo's
tokens, primitives, viewports, and anti-patterns so `/factory-spec`, `implementer`, and `ui-reviewer` share one contract.
Leave `scripts/gate.model.cmd` as it is (no command): it is only for a spec that names a TLA+ model.
Optional real-user verification (web/CLI/pipeline repos without a mobile device): put one smoke/E2E command in
`scripts/verify.cmd` (or `"verify_cmd"` in `.factory.json`), run at ship via `python scripts/factory.py verify <feature>`
(with a box it runs inside it; `"verify_host": true` runs it on this machine, for tools the box lacks: a browser, a device).
Optional rendered web checks (web UIs): install Playwright (`pip install playwright && python -m playwright install chromium`,
or `npm i -g playwright && npx playwright install chromium`; in `"box_mode": "ship"` or `"off"`, `npm i -D playwright` in
the repo also works, whereas `"strict"` box mode ignores repo `node_modules` on the host). Then `bash scripts/web.sh
check` should print `WEB=OK runner=...`; the `web-tester` agent uses it against your localhost dev server only.
Optional cross-model second opinion at ship: set `"second_opinion_cmd"` in `.factory.json` (e.g.
`"agy --disable-slash-commands -p < \"$FACTORY_PROMPT\""`, `"codex exec --sandbox read-only - < \"$FACTORY_PROMPT\""`, or `"gemini -p \"$(cat \"$FACTORY_PROMPT\")\""`, optional
`"second_opinion_scope": "s1_s2" | "t2_plus" | "all"`). Leave both unset if not needed.

## 6. CLAUDE.md
If upgrading and the old `CLAUDE.factory.md` block appeared verbatim in `CLAUDE.md`, `upgrade --apply` already updated it in-place (keeping your project rules). Otherwise append the short `CLAUDE.factory.md` block to the repo's `CLAUDE.md` (create it if missing) without changing the repo's own lines.
The full leader protocol stays in `.factory/leader.md` (loaded automatically by the `SessionStart` hook for the leader only, so subagents don't pay tokens for it).
If the repo also has an `AGENTS.md` and `CLAUDE.md` has no `@AGENTS.md` line: Claude Code reads `CLAUDE.md` and skips
`AGENTS.md` when both exist, so that file's rules never reach the agents. Propose one line, `@AGENTS.md`, at the top
of `CLAUDE.md` (or, when the two files say the same, deleting the copy), and do what the human picks.

## 7. Settings (last file step: after this, Edit is denied on the kit's own files and the file tools write only inside the repo)
If `.claude/settings.json` already existed before step 4, `upgrade --apply` already merged `.claude/settings.factory.json`
into it (keeping your custom rules and dropping obsolete wildcards). Otherwise create `.claude/settings.json` from
`.claude/settings.factory.json` (omitting `$comment`) with a small Python script saved as `.tasks/merge.py` and validate
that the result is valid JSON.

## 8. Build and check
```
FACTORY_UNLOCK=1 bash scripts/box.sh build      # only with "box" set; prints BOX=OK image=...
FACTORY_UNLOCK=1 bash scripts/box.sh install    # only with "box" set, before --check so it sees the box's own tools;
                                                # FACTORY_UNLOCK=1 because the command files are approved only in step 10
FACTORY_UNLOCK=1 bash scripts/gate.sh --check   # every tool found (here and in the box); fix gate*.cmd until GATE=CHECK ok
FACTORY_UNLOCK=1 bash scripts/gate.sh init      # the adoption gate; must print GATE=PASS
bash scripts/selftest.sh                        # full-tier install only (skip on --gate-only / --core-only); must end "0 failed"
python scripts/factory.py doctor                # DOCTOR=PASS or WARN; no FAIL lines
```
If the gate fails on existing code (lint, types, tests, a vulnerable dependency), fix the project until it passes;
don't weaken the commands. When that is more than this session can fix, tell the human about observe mode
(`"gate_observe_until": "<a date within 31 days>"` in `.factory.json`: commits go through and what the gate would
have blocked is logged) and add it only on their yes. A FAIL from doctor: fix it; it tells you how. A WARN on its "permission mode" or
"unattended switch" line is about the human's personal Claude Code settings, which the kit never edits: read the
line to them in your final report.

## 9. The question dialog (optional, recommended)
Claude Code's question dialog has no time limit: an unanswered one stops the session until someone clicks. The
`question-timeout` mod closes it after `question_timeout_min` (15 by default; any number of minutes; 0 = never),
and the leader then goes on with the safe option. Install it once per machine, from the mandos folder or repository:
```
claude plugin install question-timeout --marketplace <path to the mandos folder, or owner/repo>
```
Run it for the user (they approve one command). A mod is code that runs with the user's rights, so say what it
does first; it is one short file, `mods/question-timeout/hooks/register.ts`. If they decline or it can't install,
nothing breaks: `doctor` shows a WARN on its "questions" line and the leader asks in plain text with a timer.

A second mod, `next-step`, is a convenience: it shows the next step of the build (`go`, `/clear`,
`/factory-build`...) as buttons above the prompt box. Every button (including `go`) fills the prompt box and waits for
Enter so a stray click never starts work. Offer it together with the first one, and install it if they agree:
```
claude plugin install next-step --marketplace <path to the mandos folder, or owner/repo>
```
It is one file too, `mods/next-step/hooks/register.tsx`. Nothing depends on it.

## 10. Three questions only the human answers (models and skills first, then trust)
- **Models.** Run `python scripts/factory.py models --preset balanced` (it prints all three presets side by side)
  and ask which one this project should use:
  - `balanced` (recommended): the strongest model where judgment matters (the leader, risky tasks, reviews, re-checks,
    security), a faster one for normal building and web/device tests.
  - `quality`: the newest top model for the leader, reviews, security and risky tasks; slower and more expensive.
  - `economy`: the faster model almost everywhere; only the leader, security and the challenger keep the strong one.
  Any role can be changed on its own later (`"models": {"builder": "opus"}` in `.factory.json`). Write the answer as
  `"models_preset": "<name>"` into `.factory.json`, and say which model to pick with `/model` for the leader session.
- `python scripts/factory.py skills` prints the paths of five security review skills from the `secskills-core`
  plugin (plus the optional `impeccable` UI/UX skill if installed on this machine). Print them and ask: "Read these skills once and reply `skills ok`." On `skills ok`, run
  `python scripts/factory.py skills --accept`. If the plugin is missing, say `claude plugin marketplace add trilwu/secskills`, then `claude plugin install
  secskills-core@secskills-marketplace`, and skip (the built-in `factory-ui` skill works standalone without `impeccable`).
Ask these two in one message, then wait. On the reply, write `"models_preset": "<name>"` into `.factory.json` and run
`skills --accept` (on `skills ok`). Only then the third, so the human reads `.factory.json` as it will stay:
- `python scripts/factory.py trust` lists the repo's own instruction, settings, MCP and hook files, and the command files
  (`.factory.json`, `scripts/gate*.cmd`, `scripts/verify.cmd`, the kit's own scripts and hooks, the box's files, the
  workflows). Print them and ask: "These files steer every session in this repo and decide what the gate, the box,
  `verify` and `second-opinion` run; until you approve them, those refuse to run. Reply `trust ok` after reading
  them." On `trust ok`, run `python scripts/factory.py trust --accept`. The approval is signed with this user's key
  and kept outside git, so every teammate (and every machine) approves once for themselves.
Each `--accept` commits its own lock file; the user clicks yes once per command.

## 11. Commit and report
```
git add -A
git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh     # on Windows: macOS and Linux skip a hook without it
python scripts/factory.py commit-protected "chore: add the mandos kit" --files <every staged file, comma-separated>
```
(`git diff --cached --name-only | paste -sd,` gives the list. The user clicks yes once; it runs the gate and commits.)
Report: kit version, stack, box image (or "no box"), the gate commands chosen, the doctor line, the selftest line,
anything skipped and why.

Then explain `/factory-architecture` clearly and ask if the human wants to run it right away (a project with almost
no code yet can skip it):
> **Recommended first step — `/factory-architecture` (read-only, changes no code):**
> It surveys the codebase once, writes `docs/architecture.md` (its parts, data stores, trust boundaries, and how it
> runs), ranks any hard-to-undo design problems, and asks you once how you want to handle the blocking ones. Every
> future `/factory-spec` reads that report so agents design against real facts instead of guessing. (You only refresh
> it later if `docs/architecture.md` goes stale after 60+ changed source files or 180 days.)
>
> Want me to run `/factory-architecture` now? *(Tip: `/clear` first gives it a fresh context window; or jump straight
> to `/factory-spec <feature>` / `/factory-intake docs/specs/<feature>.md`.)*

End with the closing line (`.factory/leader.md`):
``Next: `/factory-architecture` maps this repo now | `/clear`, then `/factory-architecture` for a fresh context | `/factory-spec <feature>` skips straight to a feature``

Research at spec time reads web pages: `WebSearch` is allowed by the merged settings, and the first fetch of a
site asks the human once.
