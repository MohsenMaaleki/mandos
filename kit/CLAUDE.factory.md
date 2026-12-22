## Factory (mandos)
- **Commands:** `/factory-fix` (small `S0` fixes, `<=50` prod lines, `<=2` files) | `/factory-spec <feature>` (one pass: spec, questions, approval) -> `go` (`/factory-build`) -> `/factory-build ship` (full feature) | `/factory-intake` only for a spec written elsewhere or with `--draft` | `/factory-architecture` (project map & design audit) | `/factory-security` (on-demand security audit).
- **Leader vs subagents:** The leader protocol lives in `.factory/leader.md` (loaded automatically on `SessionStart`). Spawned subagents (`implementer`, `reviewer`, `security-reviewer`, `device-tester`, `web-tester`, `ui-reviewer`, `researcher`, `advisor`, `challenger`) follow their own agent files in `.claude/agents/`.
- **Universal rules (all sessions):**
  - Keep code, comments, and test names free of kit metadata (no task IDs, spec paths, `.tasks/`, or agent names).
  - With `"box"` in `"strict"` mode (`.factory.json` `"box"` set and `"box_mode"` omitted or `"strict"`), run project code only via `bash scripts/gate.sh` or `bash scripts/box.sh run "<cmd>"` — never host toolchain, `docker`, or network tools directly. Under `"box_mode": "ship"` or `"off"`, fast local checks run on the host (Docker is reserved for deps/probes and `--full` in `"ship"` mode).
  - No silent scanner suppressions or source escape hatches (`eslint-disable`, `@ts-ignore`, `as any`, `noqa`, `HACK`/`FIXME`/`XXX`/`WORKAROUND` comments); fix the root cause.
  - One commit per task (`type(scope): <ID> subject`, no attribution). Only the leader commits, switches branches, or installs dependencies.
