# Using mandos with any harness (Gemini CLI, Antigravity `agy`, Codex, OpenCode, Cursor, Claude Code)

You don't need to clone Mandos manually or pass folder paths to install or upgrade it.

## Quick setup for any coding agent *(3 steps)*

### 1. Run `mandos init` inside your git repository
Pick either `uvx` or the zero-dependency `install.py` bootstrapper, passing `--harness <gemini|agy|codex|opencode|cursor|claude|all>` (or omit `--harness` to auto-detect):

```bash
# With uv (recommended):
uvx --from git+https://github.com/MohsenMaaleki/mandos mandos init --harness gemini

# Without uv (macOS / Linux / Git Bash):
curl -fsSL https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python3 - --harness gemini

# Without uv (Windows PowerShell):
$env:MANDOS_HARNESS="gemini"; irm https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python -
```
What `init` configures automatically:
- Detects your stack (`node`, `expo`, `python`, `rust`, `go`) and writes stack-matched `scripts/gate.cmd`, `scripts/gate.deps.cmd`, and `scripts/gate.full.cmd`.
- Writes `.factory.json` (`"box_mode": "ship"` by default when Docker applies; pass `--box-mode strict` or `--box-mode off` to override) and wires `git config core.hooksPath .githooks`.
- Generates the exact instruction, skill, and hook files your chosen harness reads:
  - **Gemini CLI (`--harness gemini`):** `GEMINI.md` (with `@AGENTS.md`), `AGENTS.md`, and `.agents/skills/factory-*/SKILL.md`.
  - **Antigravity (`--harness agy`):** `AGENTS.md`, `.agents/skills/factory-*/SKILL.md`, and `.agents/hooks.json` protojson hooks.
  - **Codex / OpenCode / Cursor (`--harness codex|opencode|cursor`):** `AGENTS.md` and `.agents/skills/factory-*/SKILL.md`.
  - **Side-by-side multi-agent repo (`--harness all`):** Full `.claude/` + `CLAUDE.md` + `AGENTS.md` + `GEMINI.md` + `.agents/skills/` + `.agents/hooks.json`.

### 2. Review, approve, and commit
```bash
python scripts/factory.py trust            # lists every command & instruction file
python scripts/factory.py trust --accept   # signs approval locally (outside git)
bash scripts/box.sh build && bash scripts/box.sh install   # skip if box_mode is "off"
bash scripts/gate.sh --check && python scripts/factory.py doctor
git add -A && FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
```

### 3. Upgrade later *(one command, no path)*
```bash
python scripts/factory.py upgrade --apply
```
*(Offline or testing a local Mandos checkout? `python scripts/factory.py upgrade ../mandos --apply` also works.)*

---

## Progressive 3-tier architecture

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

## Agent-specific tips (Gemini CLI, Antigravity `agy`, Codex, OpenCode, Cursor)

- **Gemini CLI:**
  - `mandos init --harness gemini` writes `@AGENTS.md` at the top of `GEMINI.md` so Gemini CLI always loads the Mandos protocol alongside your own `GEMINI.md` notes.
  - Optional live tool guard in `.gemini/settings.json`: wire `BeforeTool` to `python -I -B scripts/factory.py hook guard` and `SessionStart` to `python -I -B scripts/factory.py hook session_state` (`factory.py hook` speaks Gemini CLI's hook JSON natively).
- **Google Antigravity (`agy` CLI / IDE / App):**
  - Already using Claude Code and want `agy` side-by-side? Run `python scripts/factory.py adapter agy --write --hooks`, then `trust --accept`.
  - Launch `agy` with read-only external folders (`read_only_dirs`): `python scripts/factory.py dirs --launch --agy`.
- **Codex CLI, OpenCode & Cursor:**
  - Read `AGENTS.md` and `.agents/skills/factory-*/SKILL.md` natively at the repo root.
  - Cursor's `.cursor/hooks.json` (`beforeShellExecution`) and OpenCode's JSON hooks work directly with `python -I -B scripts/factory.py hook guard`.
  - When spawning sub-process workers (`codex exec`, `opencode run`, `gemini -p`), set `FACTORY_AGENT_ROLE=implementer` (or `reviewer`, `security-reviewer`, `ui-reviewer`) for automatic subagent isolation.
- **Sandboxed execution (`agy`, Codex `workspace-write`, Gemini CLI):**
  - Read-only workspace queries (`factory.py status | ready | next | lint | map | architecture | telemetry | trust`) run directly inside the sandbox.
  - Commands that touch Docker, `.git/`, `~/.factory/`, or network (`gate.sh`, `box.sh`, `web.sh`, `device.sh`, `trust --accept`, `commit-protected`, `upgrade --apply`, `git commit`) run outside the sandbox. `trust --accept` writes `~/.factory/trust/<hash>.sig` atomically before `.factory/trust.json`, so a blocked sandbox attempt never leaves `.factory/trust.json` dirty.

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
