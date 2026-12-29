# Using mandos with any harness (Antigravity `agy` CLI, Codex, OpenCode, Gemini CLI, Cursor, generic)

Mandos splits into three progressive layers recorded in `.factory/kit.json` (`layers`):

- **Level 1 — Gate safety net (`gate`, 16 files, `--gate-only` / `--tier gate`):** `scripts/gate.sh`, `scripts/gate*.cmd`,
  `scripts/verify.cmd`, `scripts/box.sh`, `scripts/box/`, `scripts/factory.py`, `scripts/.gitattributes`, `.githooks/`
  (`pre-commit`, `pre-merge-commit`, `commit-msg`, `.gitattributes`), and `.github/workflows/factory-gate.yml`.
- **Level 2 — Harness-neutral core (`core`, 26 files, `--core-only` / `--tier core`):** everything in `gate`, plus
  `scripts/web.sh`, `scripts/device.sh`, `scripts/adb.sh`, `scripts/selftest.sh`, `.factory/leader.md`,
  `AGENTS.factory.md`, `docs/specs/_TEMPLATE.md`, `docs/DESIGN.template.md`, `REVIEW.md`, and `.worktreeinclude`.
- **Level 3 — Claude Code adapter (`claude`, +24 files = 50 total, `--tier full` default):** `.claude/`
  (`settings.factory.json`, `unattended.json`, `agents/`, `skills/`, `.gitignore`), `CLAUDE.factory.md`,
  `scripts/hook.sh`, and `scripts/launch-leader.sh`.

![One repo, any coding agent: side-by-side harnesses and 3 progressive adoption tiers](images/dual-harness.svg)

## Guarantees that hold in every harness

| Guarantee | Where it lives |
|---|---|
| Signed gate stamp before any commit | `scripts/gate.sh` + `.githooks/pre-commit` |
| Task `Owns:` scope enforcement | `scripts/gate.sh` (`class=owns` via `factory.py check-owns <ID>`) |
| Review validity on task commits (including `.tasks/*.review.md` on disk) | `.githooks/commit-msg` (`factory.py check-commit` + `review-record`) |
| No AI attribution trailers (Claude, Antigravity/`agy`, Codex, OpenCode, Gemini, Cursor, Copilot) | `.githooks/commit-msg` |
| No silent scanner suppressions or source escape hatches | `scripts/gate.sh` + `.githooks/commit-msg` + CI |
| Offline container execution & signed dependency installs | `scripts/box.sh` + `scripts/gate.sh` |
| Localhost-only headless web UI & mobile checks | `scripts/web.sh` + `scripts/device.sh` |
| Acceptance proof, invariant checks, fail-first `--red`, CI base-branch gate | `scripts/gate.sh` + `.github/workflows/factory-gate.yml` |
| Command and instruction files run only after you approved them (signed per user) | `factory.py trust`, enforced by `scripts/gate.sh`, `scripts/box.sh`, `verify`, `second-opinion` |

Claude Code adds fast feedback and optional UI mods on top of the same core guarantees, through five hook events
(`.claude/settings.factory.json`):

| Hook event | What it does |
|---|---|
| `PreToolUse` | The guard: refuses a bad edit or command before it runs. It also sees the `SubagentHandback` tool, so a builder's or reviewer's result line is checked against the files on disk. Fails closed for agents. |
| `SubagentStop` | The same result check for an agent that ends without handing back. |
| `SessionStart` | Loads `.factory/leader.md` and the project state for the leader, and reports unapproved instruction and command files (the gate, the box, `verify` and `second-opinion` refuse to run until they are approved). |
| `Stop` | Sends the leader back once when a cloud session, the device lock or an autopilot run was left open. |
| `PermissionDenied` | Logs each call auto mode refused to `.tasks/denials.md`. |

Without Claude Code hooks, the gate, git hooks, and CI still enforce every guarantee — and `factory.py hook` also speaks **Google Antigravity (`agy` CLI / IDE / App)** protojson hooks (`.agents/hooks.json` via `adapter agy --write --hooks`), **Gemini CLI** hooks (`BeforeTool` / `SessionStart` / `AfterAgent`), **Cursor** shell hooks (`beforeShellExecution`), **OpenCode** / Claude-compatible JSON hooks, and CLI sub-process isolation via `FACTORY_AGENT_ROLE`:

| Antigravity `.agents/hooks.json` event | What it does |
|---|---|
| `PreToolUse` | Translates camelCase `toolCall` payloads (`run_command`, `write_file`, `edit_file`, `invoke_subagent`, `send_message`, `ask_question`, etc.) into the Mandos guard check and emits strict protojson (`{"decision": "deny", "reason": "..."}` or `{}`). Automatically resolves subagent identity and role (`implementer`, `reviewer`, `security-reviewer`, ...) from Antigravity's subagent descriptor (`<brain>/<parent>/.system_generated/subagents/<conversationId>.json`), enforces read-only repo protection on reviewers, tracks `.tasks/.active-builder` and review round caps on `invoke_subagent`, and validates `GATE=PASS` / `VERDICT=` evidence + records `.tasks/reviews.log` on `send_message`. |
| `SessionStart` | Injects `.factory/leader.md`, active feature/task state, open `.tasks/CARRY.md` count, and any `TRUST=CHANGED` warning via `{"injectSteps": [{"systemMessage": ...}]}` on the **leader** conversation only (subagent sessions receive `{}` so leader backlog/state never leaks into subagent context). |

### Universal subagent isolation across Codex, OpenCode, Gemini CLI, and Cursor

- **Hook protocols normalized automatically:** `python -I -B scripts/factory.py hook <guard|session_state|subagent_stop|stop>` auto-detects Claude Code / OpenCode JSON (`hookSpecificOutput`), Antigravity protojson (`decision` / `injectSteps`), Gemini CLI (`BeforeTool` / `SessionStart` / `AfterAgent`), and Cursor (`beforeShellExecution`: `{"permission": "allow"|"deny"}`).
- **CLI sub-process subagents (`FACTORY_AGENT_ROLE`):** When a leader spawns a fresh CLI worker (`codex exec`, `opencode run`, `gemini -p`, or a shell runner), set `FACTORY_AGENT_ROLE=implementer` (or `reviewer`, `security-reviewer`, `ui-reviewer`, `web-tester`, `device-tester`, `researcher`, `challenger`, `advisor`) and optional `FACTORY_AGENT_ID=<id>` in its environment so `factory.py hook` enforces subagent `Owns:`, protected-file blocks, read-only reviewer guarantees, and `SessionStart` isolation automatically.

### Recording review verdicts outside Claude Code

In Claude Code (`SubagentHandback`) and Antigravity with `.agents/hooks.json` (`send_message`), reviewer verdicts are verified and recorded into `.tasks/reviews.log` automatically. In Codex, OpenCode, Gemini CLI, Cursor, or `agy` without hooks:

- Run `python scripts/factory.py review-record .tasks/<ID|feature>.<review|sec|ui>.md` right after a fresh reviewer writes its report (verifies `VERDICT: APPROVE|CHANGES` and any triggered `.factory/checks.md` items, then binds the verdict to the `.pack.md` or current tree).
- As a safety net, `factory.py review-status`, `review-waive`, and `.githooks/commit-msg` also auto-sync unrecorded `.tasks/<name>.{review,sec,ui}.md` files from disk (scoped to the active feature in `.tasks/STATE.md`), so an unfixed `VERDICT: CHANGES` still blocks commits even if `review-record` was forgotten.

## Google Antigravity (`agy` CLI, IDE & App) — standalone or side-by-side with Claude Code

Antigravity discovers `AGENTS.md` and `GEMINI.md` (capped at 24 KB per file), portable skills under `.agents/skills/*/SKILL.md` (requiring strict YAML frontmatter), and lifecycle hooks in `.agents/hooks.json`.

### Option A: Side-by-side in the same repository (Claude Code + `agy` CLI)
Keep the full 50-file install so Claude Code keeps `.claude/` while `agy` CLI gets `AGENTS.md`, portable `.agents/skills/factory-*/SKILL.md` (with `$0` / `$ARGUMENTS` and `allowed-tools` cleaned automatically), and optional `.agents/hooks.json`:

```bash
python scripts/factory.py adapter agy --write --hooks
python scripts/factory.py trust
python scripts/factory.py trust --accept
```
- Claude Code reads `CLAUDE.md` + `.claude/skills/` and ignores `.agents/`; `agy` CLI reads `AGENTS.md` + `.agents/skills/` (and `.agents/hooks.json` if `--hooks` was passed).
- Future `python scripts/factory.py upgrade "<path to mandos>/kit" --apply` runs automatically refresh `.agents/skills/factory-*/SKILL.md` whenever `.agents/skills/` is present.
- To launch `agy` with all mapped `read_only_dirs` passed as `--add-dir`: `python scripts/factory.py dirs --launch --agy`.
- To use `agy` CLI as an automated cross-model reviewer from Claude Code (or vice versa), set `"second_opinion_cmd": "agy --disable-slash-commands -p < \"$FACTORY_PROMPT\""` in `.factory.json`.
- **Sandboxed execution note (`agy`, Codex `workspace-write`, Gemini CLI):** Commands that access Docker, `.git/`, `~/.factory/`, or external directories (`gate.sh`, `box.sh`, `web.sh`, `device.sh`, `trust --accept`, `commit-protected`, `upgrade <external-dir>`, and `git commit`) require host/unsandboxed execution. `trust --accept` writes `~/.factory/trust/<hash>.sig` atomically before touching `.factory/trust.json` (and rolls back cleanly if `.git/` is read-only), so a blocked sandbox attempt never leaves `.factory/trust.json` dirty. On Windows under `agy --sandbox`, MSYS2 Git Bash (`usr\bin\bash.exe`) also requires unsandboxed execution (`0xC0000022`); PowerShell full-path invocations (`& "C:\Program Files\Git\bin\bash.exe" scripts/gate.sh ...`) are supported natively by the guard.

### Option B: Standalone `agy` CLI (`--core-only`)
Follow the steps below with `"harness": "agy"` (or `"antigravity"`) and `python scripts/factory.py adapter agy --write --hooks`.

## Setup for Antigravity (`agy`), Codex, OpenCode, Gemini CLI, Cursor, or a generic harness

1. Create `.factory.json` with your `"harness"` (`"agy"`, `"codex"`, `"opencode"`, `"gemini"`, `"cursor"`, or `"generic"`) and `"box"` + `"box_mode"` (`"ship"` for fast host task gates + Docker at ship/deps/probes, `"strict"` for full container lockdown, or `"off"` when no container is used; legacy `"no_box": "<reason>"` also works):
   ```json
   { "harness": "agy", "box": "node", "box_mode": "ship", "models_preset": "balanced", "gate_attempts": 3 }
   ```
2. Install core files only (skips `.claude/`, `CLAUDE.factory.md`, `scripts/hook.sh`, `scripts/launch-leader.sh`):
   ```bash
   python "<path to mandos>/kit/scripts/factory.py" upgrade "<path to mandos>/kit" --core-only --apply
   git config core.hooksPath .githooks
   ```
   *(If you use both Claude Code and another harness in the same repo, omit `--core-only` so both layers stay installed.)*
3. Generate or update `AGENTS.md` and portable `.agents/skills/factory-*/SKILL.md` (user text outside `<!-- mandos:start --> ... <!-- mandos:end -->` is preserved; add `--hooks` on `agy` to also write `.agents/hooks.json`):
   ```bash
   python scripts/factory.py adapter --write
   ```
   - **Antigravity (`agy` CLI / IDE / App):** reads `AGENTS.md`, `GEMINI.md`, `.agents/skills/factory-*/SKILL.md`, and optional `.agents/hooks.json` (`adapter agy --write --hooks`).
   - **Codex / OpenCode / Cursor:** read `AGENTS.md` and `.agents/skills/factory-*/SKILL.md` natively at repo root.
   - **Gemini CLI:** reads `AGENTS.md` (or add `@AGENTS.md` to `GEMINI.md`).
   - **Claude Code + another harness:** keep `CLAUDE.md` (add `@AGENTS.md` only if you put custom project rules outside the `<!-- mandos:start -->` block in `AGENTS.md`).
4. Put your stack's commands in `scripts/gate.cmd`, `scripts/gate.deps.cmd` and `scripts/gate.full.cmd`: one line each,
   `&&`-joined, with a test runner that prints test names ([guide.md](guide.md) §6 has a line per stack). As shipped they
   hold an Expo/pnpm example.
5. Read and approve the files that decide what runs here, then build the box image (only with `"box"` set). The gate,
   `verify` and `second-opinion` run what the command files say, so `.factory.json`, `scripts/gate*.cmd`,
   `scripts/verify.cmd`, the kit's own scripts and hooks, the box's files and the workflows are on this list next to
   the instruction files. The approval is signed with your own key and kept outside git (a `trust.json` that came
   with a clone approves nothing), and until it is given, or after a listed file is new, changed or deleted, the
   gate, the box, `verify` and `second-opinion` refuse to run:
   ```bash
   python scripts/factory.py trust            # lists them
   python scripts/factory.py trust --accept   # after you have read them; it commits its own lock file
   bash scripts/box.sh build
   ```
6. Install the box's dependencies (only with `"box"` set, so `--check` and `doctor` see the box's own tools), check
   the setup, then run the adoption gate and commit:
   ```bash
   bash scripts/box.sh install
   bash scripts/gate.sh --check
   python scripts/factory.py doctor
   git add -A
   # On Windows only: record executable bits before stamping so the stamped tree matches the index
   # git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh
   FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
   ```
   When `"harness"` is not `"claude"`, `doctor` skips Claude-only binary/settings/mod checks (unless the full Claude layer is also installed side-by-side) and verifies core files,
   `AGENTS.md`, git hooks, gate tools, Docker/box, extensions, and trust locks.

## Abstract model tiers (`frontier` / `strong` / `fast`)

Presets (`balanced`, `quality`, `economy`) assign every role an abstract capability tier, mapped per harness:

| Tier | `claude` | `agy` (`antigravity`) | `codex` / `opencode` / `gemini` / `cursor` / `generic` |
|---|---|---|---|
| `frontier` | `fable` | `neon` *(Gemini 4 Neon)* | `frontier` *(pin your preferred model ID in `.factory.json` `"models"`)* |
| `strong` | `opus` | `carbon` *(Gemini 4 Carbon)* | `strong` |
| `fast` | `sonnet` | `hydrogen` *(Gemini 4 Hydrogen)* | `fast` |

`fable` is Claude Code's alias for the most capable Claude model, a tier above `opus`. Only the `quality` preset uses it;
without access to it, stay on `balanced` or give the role another model.

Inspect your resolved mapping with `python scripts/factory.py models [--harness <name>]`. Override any role in
`.factory.json` `"models"` using either an abstract tier (`"builder": "strong"`) or a harness-specific model ID.

## Cross-harness cost & session reporting

Outside Claude Code (which has `~/.claude/projects/` JSONL transcripts), log each agent run into `.tasks/sessions.jsonl`:

```bash
python scripts/factory.py log-session --role builder --task T03 --model gpt-5.4-mini --in 18000 --out 2400 --wall 95
```

`python scripts/factory.py report` and `cost-trend` automatically ingest `.tasks/sessions.jsonl` alongside (or instead of)
Claude Code transcripts.
