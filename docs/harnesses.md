# Using mandos with any harness (Codex, Gemini CLI, Cursor, generic)

Mandos splits into two layers recorded in `.factory/kit.json` (`layers`):

- **Core (harness-neutral):** `scripts/gate.sh`, `scripts/gate*.cmd`, `scripts/verify.cmd`, `scripts/box.sh`, `scripts/box/`,
  `scripts/web.sh`, `scripts/device.sh`, `scripts/adb.sh`, `scripts/factory.py`, `scripts/selftest.sh`,
  `.githooks/` (`pre-commit`, `pre-merge-commit`, `commit-msg`), `.github/workflows/factory-gate.yml`,
  `.factory/leader.md`, `AGENTS.factory.md`, `docs/specs/_TEMPLATE.md`, `docs/DESIGN.template.md`, `REVIEW.md`,
  and `.worktreeinclude`.
- **Claude Code adapter:** `.claude/` (`settings.factory.json`, `unattended.json`, `agents/`, `skills/`, `.gitignore`),
  `CLAUDE.factory.md`, `scripts/hook.sh`, and `scripts/launch-leader.sh`.

## Guarantees that hold in every harness

| Guarantee | Where it lives |
|---|---|
| Signed gate stamp before any commit | `scripts/gate.sh` + `.githooks/pre-commit` |
| Task `Owns:` scope enforcement | `scripts/gate.sh` (`class=owns` via `factory.py check-owns <ID>`) |
| Review validity on task commits | `.githooks/commit-msg` (`factory.py check-commit`) |
| No AI attribution trailers (Claude, Codex, Gemini, Cursor, Copilot) | `.githooks/commit-msg` |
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

Without them (any other harness) nothing is checked before a tool call; the gate, the git hooks and CI still are.

## Setup for Codex, Gemini CLI, Cursor, or a generic harness

1. Create `.factory.json` with your `"harness"` (`"codex"`, `"gemini"`, `"cursor"`, or `"generic"`) and `"box"` + `"box_mode"` (`"ship"` for fast host task gates + Docker at ship/deps/probes, `"strict"` for full container lockdown, or `"off"` when no container is used; legacy `"no_box": "<reason>"` also works):
   ```json
   { "harness": "codex", "box": "node", "box_mode": "ship", "models_preset": "balanced", "gate_attempts": 3 }
   ```
2. Install core files only (skips `.claude/`, `CLAUDE.factory.md`, `scripts/hook.sh`, `scripts/launch-leader.sh`):
   ```bash
   python "<path to mandos>/kit/scripts/factory.py" upgrade "<path to mandos>/kit" --core-only --apply
   git config core.hooksPath .githooks
   ```
   *(If you use both Claude Code and another harness in the same repo, omit `--core-only` so both layers stay installed.)*
3. Generate or update `AGENTS.md` (user text outside `<!-- mandos:start --> ... <!-- mandos:end -->` is preserved):
   ```bash
   python scripts/factory.py adapter --write
   ```
   - **Codex / Cursor:** read `AGENTS.md` natively at repo root.
   - **Gemini CLI:** reads `AGENTS.md` (or add `@AGENTS.md` to `GEMINI.md`).
   - **Claude Code + another harness:** keep `CLAUDE.md` and add `@AGENTS.md` if you share rules.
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
   FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
   ```
   On Windows, run `git add -A && git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh`
   before the last line: git there doesn't record the executable bit by itself, and macOS and Linux skip a hook without it.
   When `"harness"` is not `"claude"`, `doctor` skips Claude-only binary/settings/mod checks and verifies core files,
   `AGENTS.md`, git hooks, gate tools, Docker/box, and trust locks.

## Abstract model tiers (`frontier` / `strong` / `fast`)

Presets (`balanced`, `quality`, `economy`) assign every role an abstract capability tier, mapped per harness:

| Tier | `claude` | `codex` / `gemini` / `cursor` / `generic` |
|---|---|---|
| `frontier` | `fable` | `frontier` *(pin your preferred model ID in `.factory.json` `"models"`)* |
| `strong` | `opus` | `strong` |
| `fast` | `sonnet` | `fast` |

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
