## Factory (mandos — harness-neutral core)

This repository uses the **mandos** build kit. Core guarantees live in `scripts/gate.sh`, `.githooks/` (`pre-commit`,
`pre-merge-commit`, `commit-msg`), `scripts/box.sh`, `scripts/web.sh`, `scripts/device.sh`, `scripts/factory.py`, and CI
(`.github/workflows/factory-gate.yml`) — they hold in every harness (Claude Code, Google Antigravity `agy` CLI / IDE / App, Codex, OpenCode, Gemini CLI, Cursor, or terminal).

- **Roles & protocol:** Read `.factory/leader.md` (plus any repo-specific rules in `CLAUDE.md` when present) when coordinating a feature (spec -> intake -> task build -> review -> ship).
  Role briefs (builder, reviewer, security-reviewer, ui-reviewer, web-tester, device-tester, advisor, researcher, challenger)
  live in `.claude/agents/*.md` when installed, or follow the same fresh-context separation in your harness: never review
  your own code in the same session that wrote it.
- **Portable skills (`.agents/skills/`):** `/factory-spec`, `/factory-intake`, `/factory-build`, `/factory-fix`,
  `/factory-guardrail`, `/factory-security`, `/factory-architecture`, `/factory-ui`, and `/factory-auto` are synced as
  portable `SKILL.md` files into `.agents/skills/` by `python scripts/factory.py adapter [<harness>] --write` (and
  follow the same steps by hand if your harness doesn't load skills):
  - Spec: write `docs/specs/<f>.md` from `docs/specs/_TEMPLATE.md`, `python scripts/factory.py lint docs/specs/<f>.md`,
    `python scripts/factory.py branch <f>`, then `Status: approved` and `BASE: <git rev-parse HEAD>` in the spec.
  - Build, per task: `python scripts/factory.py ready` / `next`, a task file `.tasks/<ID>.md` with `Owns:`, a fresh session
    builds it, `bash scripts/gate.sh <ID>` (`--red <ID>` first for an invariant), one commit per task.
  - Review: `python scripts/factory.py review-pack <ID|feature> [--base <sha>]`, a fresh session as reviewer writes
    `.tasks/<name>.review.md`, then record & verify with `python scripts/factory.py review-record .tasks/<name>.review.md`
    and `python scripts/factory.py review-status <ID|feature>`.
  - Ship: `GATE_BASE=<BASE> bash scripts/gate.sh --full <f>`, `python scripts/factory.py verify <f>` if configured, push, PR.
- **Core commands:**
  - State & planning: `python scripts/factory.py status | ready | next | lint <spec> | backlog | models | doctor`
  - Task verification: `bash scripts/gate.sh <ID>` (targeted fail-first invariants: `--red <ID>`; full deduplicated ship suite: `GATE_BASE=<sha> bash scripts/gate.sh --full <feature>`)
  - Scope, review validity & carry queue: `python scripts/factory.py check-owns <ID>`, `review-pack <ID|feature> [--base <sha>]`, `review-record .tasks/<name>.<review|sec|ui>.md`, `review-status <ID|feature>`, `review-waive <ID|feature> [--kind review|sec|ui] --why "<reason>"`, `carry [list | add "<file:line - fix>" [--from <ID>] | done <C#> [--in <ID>] | drop <C#> --why "<reason>"]`
  - Isolated execution (`.factory.json` `"box"` + `"box_mode": "ship" | "strict" | "off"`): in `"strict"` mode run project code via `bash scripts/box.sh run "<cmd>"`; in `"ship"` mode task gates run on the host and `--full`/deps/probes run in Docker; `"off"` runs host-only with git hooks + CI. `"box_sync_out"` syncs committed generated dirs back directly.
  - Rendered UI & E2E proof: `bash scripts/web.sh check|shot|audit` (localhost only), `bash scripts/device.sh`, `python scripts/factory.py verify <feature>`, `second-opinion <name>`
  - Protected commits & approvals: `python scripts/factory.py commit-protected "<msg>" [--from .tasks/staged] --files <files>`, `trust [--accept]`, `denials [--clear]`, `telemetry [--since base | --clear]`
  - Cross-harness session logging: `python scripts/factory.py log-session --role <role> --in <n> --out <n> [--task <ID>] [--model <m>] [--wall <sec>]` (feeds `factory.py report` and `cost-trend`)
- **Subagent isolation & sandboxed execution:**
  - Hook-enabled harnesses (`claude`, `agy` with `.agents/hooks.json`, `opencode`, `gemini`, `cursor`) isolate subagents automatically (skipping leader `SessionStart` state/backlog injection, enforcing `PreToolUse` scope + read-only reviewer protection, capping review rounds on spawn, and verifying handback evidence). When spawning CLI sub-processes (`codex`, `opencode`, `gemini`, `generic`), set `FACTORY_AGENT_ROLE=<implementer|reviewer|security-reviewer|ui-reviewer|web-tester|device-tester|researcher|challenger|advisor>` (and optional `FACTORY_AGENT_ID`) for the same guard isolation.
  - In sandboxed harnesses (`agy`, Codex `workspace-write`, Gemini CLI), run commands that touch Docker, `.git/`, `~/.factory/`, or external folders (`gate.sh`, `box.sh`, `web.sh`, `device.sh`, `trust --accept`, `commit-protected`, `upgrade <external-dir>`, `git commit`) outside the sandbox / with host permissions; read-only workspace checks (`factory.py status | ready | next | lint | map | architecture | telemetry | trust`) work directly inside the sandbox.
- **Universal rules (every agent & session):**
  - Keep code, comments, and test names free of kit metadata (no task IDs, spec paths, `.tasks/`, or agent names).
  - Edit only files listed under the task's `Owns:` (`gate.sh` enforces `class=owns` on counted tasks; `docs/feature-map.md` on screen tasks and `docs/guardrails.md` in fix rounds are always editable).
  - Never add silent scanner suppressions or source escape hatches (`eslint-disable`, `@ts-ignore`, `as any`, `noqa`, `HACK`/`FIXME`/`XXX`/`WORKAROUND`); fix the root cause.
  - Static UI tests verify security and behavioral contracts (CSP, no external URLs, no `innerHTML`, API shapes, state logic) — never exact CSS rules, pixel sizes, or DOM card order.
  - One commit per task (`type(scope): <ID> subject`, zero AI attribution lines). `.githooks/pre-commit` enforces the signed gate stamp and `.githooks/commit-msg` enforces attribution, suppression, and review validity.
