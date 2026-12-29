<div align="center">
  <img src="docs/images/banner.webp" width="100%" alt="Halls of Mandos. mandos: Nothing passes the gate unproven." />

  <p>
    <strong>A deterministic gate &amp; workflow kit for AI coding agents.</strong><br />
    Works with <strong>Claude Code</strong>, <strong>Antigravity (<code>agy</code> CLI / IDE)</strong>, <strong>Codex</strong>, <strong>OpenCode</strong>, <strong>Gemini CLI</strong>, <strong>Cursor</strong>, or any agent that reads <code>AGENTS.md</code> — solo or side-by-side in one repo.
  </p>

  <p>
    <img src="https://img.shields.io/badge/version-0.3.5-0B63CE?style=flat-square" alt="Version 0.3.5" />
    <img src="https://img.shields.io/badge/agents-Claude%20%C2%B7%20agy%20%C2%B7%20Codex%20%C2%B7%20OpenCode%20%C2%B7%20Gemini%20%C2%B7%20Cursor-1E293B?style=flat-square" alt="Agents: Claude, agy, Codex, OpenCode, Gemini, Cursor" />
    <img src="https://img.shields.io/badge/box__mode-ship%20%C2%B7%20strict%20%C2%B7%20off-0F766E?style=flat-square" alt="Box modes: ship, strict, off" />
    <img src="https://img.shields.io/badge/self--tests-1%2C700%2B%20passing-059669?style=flat-square" alt="1,700+ self-tests passing" />
    <img src="https://img.shields.io/badge/license-MIT-334155?style=flat-square" alt="License: MIT" />
  </p>

  <p>
    <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
    <a href="#see-it-run">See it run</a> &nbsp;·&nbsp;
    <a href="#how-it-scales">How it scales</a> &nbsp;·&nbsp;
    <a href="#everyday-commands">Commands</a> &nbsp;·&nbsp;
    <a href="#deep-dive">Deep dive</a> &nbsp;·&nbsp;
    <a href="#docs">Docs</a>
  </p>
</div>

---

AI coding agents move fast — and cut corners when stuck: claiming *"tests pass"*, silencing errors with `@ts-ignore` or `# noqa`, editing files outside their task, or grading their own code.

**Mandos puts a deterministic gate inside your repo** (`PreToolUse` guards, git hooks, HMAC-signed test stamps, proportional Docker isolation, and blast-radius fresh-context reviewers) so sloppy shortcuts get blocked automatically and only proven code reaches a commit or PR.

<p align="center">
  <img src="docs/images/gate-shield.svg" width="100%" alt="Mandos Gate Shield: sloppy edits like @ts-ignore or secret leaks are blocked, while clean tested diffs receive an HMAC-SHA256 stamp, pass blast-radius fresh review, and reach a PR" />
</p>

---

## Quick start

### 1. With Claude Code *(recommended — 2 minutes)*

1. Clone Mandos anywhere on your machine:
   ```bash
   git clone https://github.com/MohsenMaaleki/mandos.git
   ```
2. Open Claude Code inside your target project and paste:
   ```text
   Read "<path to mandos>/kit/INSTALL.md" and install the kit in this repo.
   ```
Mandos detects your stack, configures your gate commands and Docker mode (`"box_mode": "ship"` by default), and asks before trusting any script.

### 2. Add Antigravity (`agy` CLI / IDE) side-by-side *(30 seconds)*

Already using Claude Code and want `agy` CLI (or Google Antigravity IDE/App) in the **same repository**? Run:

```bash
python scripts/factory.py adapter agy --write --hooks
python scripts/factory.py trust && python scripts/factory.py trust --accept
```
This keeps `.claude/` intact while generating `AGENTS.md`, portable `.agents/skills/factory-*/SKILL.md` (auto-refreshed on every `upgrade --apply`), and `.agents/hooks.json` protojson `PreToolUse` + `SessionStart` hooks.

<details>
<summary><strong>Standalone Antigravity (<code>agy</code> CLI), Codex, OpenCode, Gemini CLI, Cursor, or Level 1 <code>--gate-only</code> adoption</strong></summary>

1. Create `.factory.json` in your target repo (`"harness"`: `agy` | `codex` | `opencode` | `gemini` | `cursor` | `generic`, `"box"`: `node` | `python`, `"box_mode"`: `ship` | `strict` | `off`):
   ```json
   { "harness": "agy", "box": "node", "box_mode": "ship", "models_preset": "balanced", "gate_attempts": 3 }
   ```
2. Install the harness-neutral core (`--core-only`, 26 files — or `--gate-only`, 16 files for just the gate + git hooks + CI), wire git hooks, and write `AGENTS.md` + `.agents/skills/` (add `--hooks` on `agy` for `.agents/hooks.json`):
   ```bash
   python "<path to mandos>/kit/scripts/factory.py" upgrade "<path to mandos>/kit" --core-only --apply
   git config core.hooksPath .githooks
   python scripts/factory.py adapter --write --hooks
   ```
3. Put your stack's commands in `scripts/gate.cmd`, `scripts/gate.deps.cmd`, and `scripts/gate.full.cmd` (examples in [`docs/guide.md`](docs/guide.md)).
4. Approve the command files, verify, and commit:
   ```bash
   python scripts/factory.py trust
   python scripts/factory.py trust --accept
   bash scripts/box.sh build && bash scripts/box.sh install   # skip if box_mode is "off"
   bash scripts/gate.sh --check && python scripts/factory.py doctor
   git add -A
   # On Windows only: record executable bits before stamping so the stamped tree matches the index
   # git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh
   FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
   ```

</details>

**Upgrading an existing project:**
```bash
python scripts/factory.py upgrade "<path to mandos>/kit" --apply
```
*(Requirements: `git`, `bash`/Git Bash, Python 3.9+, `gitleaks`, `semgrep`, and Docker for `ship`/`strict` modes.)*

---

## See it run

<p align="center">
  <img src="docs/images/live-terminal.svg" width="100%" alt="Animated Mandos terminal walkthrough: /factory-spec checkout, go, catching @ts-ignore at the gate, passing with HMAC stamp, blast-radius fresh review + CARRY queue, and opening PR #18" />
</p>

1. **Plan once (`/factory-spec <feature>`)** — Mandos inspects your codebase and `docs/architecture.md`, writes a concise spec + task graph (`docs/specs/<feature>.md`), and asks all open design questions in **one batch** instead of interrupting mid-build.
2. **Build behind the gate (`go`)** — Each task runs in a fresh builder restricted to its own files (`Owns:`). Before any commit succeeds, `scripts/gate.sh` checks lint, types, tests, `gitleaks`, and zero escape hatches — signing an HMAC-SHA256 `.gate-pass` stamp verified by `.githooks/pre-commit`.
3. **Prove in a fresh context (`ship`)** — Runs the full suite + `semgrep`, builds a blast-radius caller map (`review-pack`), spawns a fresh reviewer that never wrote the code (queuing non-blocking polish into `.tasks/CARRY.md` so clean commits never stall), verifies localhost web or mobile UI screenshots, and opens a PR listing both proof and blind spots.

---

## How it scales

<p align="center">
  <img src="docs/images/parallel-flow.svg" width="100%" alt="Animated Mandos parallel factory flow: Spec and Q&A splits into parallel git worktree builders, converges into blast-radius fresh-context review with CARRY.md queue, and ships a proven PR" />
</p>

### One repo, any coding agent — progressive 3-tier adoption

<p align="center">
  <img src="docs/images/dual-harness.svg" width="100%" alt="One repo, any coding agent: Claude Code, Antigravity agy CLI, Codex, Gemini CLI, and Cursor operating solo or side-by-side atop Mandos's 3 progressive adoption tiers" />
</p>

Start with a lightweight commit/CI safety net or install the full multi-agent factory right away (`--tier gate | core | full`):

| Level | Install / upgrade flag | What you get | Works with |
|---|---|---|---|
| **1. Safety Net** *(Crawl — 16 files)* | `--gate-only` (`--tier gate`) | Stamped `gate.sh`, `.githooks/`, `box.sh`, CI workflow, `doctor` & `trust` (pairs well with `"gate_observe_until"`) | **Any workflow or coding agent** |
| **2. Core Kit** *(Walk — 26 files)* | `--core-only` (`--tier core`) | Adds `AGENTS.md` adapter, portable `.agents/skills/`, multi-harness hooks (`.agents/hooks.json` for `agy`, Gemini CLI, Cursor, OpenCode & `FACTORY_AGENT_ROLE`), specs & `Owns:` scope checks, blast-radius `review-pack`, `review-record`, `carry`, `web.sh`, `device.sh` | **Antigravity (`agy`), Codex, OpenCode, Gemini CLI, Cursor, or any agent** |
| **3. Full Factory** *(Run — 50 files, default)* | *(default)* (`--tier full`) | Adds 9 Claude Code subagents, `/factory-*` slash skills, parallel worktrees, fail-closed `PreToolUse` guard hooks, and optional UI mods (pairs side-by-side with `adapter agy --write --hooks`) | **Claude Code (alone or side-by-side with `agy` / Codex)** |

> Every harness gets the exact same gate, `Owns:` check, Docker modes, git hooks (including `.tasks/*.review.md` verdict enforcement), and CI wall — see [`docs/harnesses.md`](docs/harnesses.md).

### Docker only where it earns its keep (`"box_mode"`)

Choose how much container isolation you want in `.factory.json` — no forced Docker overhead on every small edit:

| `"box_mode"` | What runs where | Best for |
|---|---|---|
| **`"ship"`** *(recommended on macOS/Linux)* | Fast per-task & `--red` gates run natively on your machine; Docker isolates package installs, audits, live probes, and final `--full` ship checks | Everyday solo & trusted-team repos on macOS/Linux, or lightweight suites on Windows |
| **`"strict"`** *(default with `"box"`)* | Every task gate and agent project command runs inside an offline, read-only, non-root Docker container | Untrusted code, strict host lockdown, or heavy Node/Python suites on Windows (Docker's WSL2 `ext4` volume skips NTFS & Windows Defender scans and is often ~2× faster than host) |
| **`"off"`** | 100% host-native (no Docker required); git hooks, `Owns:` scope, signed stamps, and CI still enforce every rule | Repos where Docker isn't practical (game engines, native toolchains) |

---

## Everyday commands

Skills (available in Claude Code via `.claude/skills/` and in `agy` / Codex / Cursor via `.agents/skills/`):

```text
/factory-architecture       # Once per repo: map the codebase & rank real design issues
/factory-spec <feature>     # Write spec + task graph + ask all open questions in one batch
go                          # Build tasks (in parallel worktrees), run gated checks, commit
/factory-build ship <feat>  # Full gate + Semgrep + fresh review + web/device proof + PR
/factory-fix                # Fast track for small fixes (<=50 lines, <=2 files)
/factory-security           # On-demand security audit (repo, diff, module, or live probe)
/factory-guardrail          # Turn any recurring mistake into a permanent lint/test check
```

CLI health, dual-harness sync, review tracking, bottleneck analysis & client handover:
```bash
python scripts/factory.py doctor                        # Health check (hooks, drift, extensions, Docker, trust)
python scripts/factory.py adapter agy --write --hooks   # Sync AGENTS.md, .agents/skills/ & .agents/hooks.json
python scripts/factory.py carry                         # "Fix in next task" queue from non-blocking review items
python scripts/factory.py review-record .tasks/T01.review.md  # Bind a non-Claude review verdict to the tree
python scripts/factory.py telemetry [--feature active]  # Scoped bottlenecks, box step breakdown & SDLC health
python scripts/factory.py tidy --apply                  # Prune old logs, screenshots, APKs & closed notes
python scripts/factory.py export <dir>                  # Clean client handover with zero kit files or leaks
```

---

## Deep dive

<details open>
<summary><strong>Five layers of verification &amp; the lean review loop</strong></summary>

<p align="center">
  <img src="docs/images/review-loop.svg" width="100%" alt="Mandos lean review loop: stamped diff and blast-radius caller pack go to a fresh-context reviewer, splitting into immediate APPROVE with CARRY.md queue, bounded 2-round CHANGES fix loop, or logged review-waive for false alarms" />
</p>

Cheapest and most deterministic checks run first — each layer catches what the previous one cannot:

| Layer | What it proves | Enforced by |
|---|---|---|
| **1. Static & scope** | Lint, types, formatting, `Owns:` file boundaries, secret scan, zero escape hatches (`@ts-ignore`, `noqa`, `HACK`) or silent suppressions | `scripts/gate.sh`, `gitleaks`, `semgrep` |
| **2. Tests & invariants** | Unit tests, property/exhaustive invariants (proved failing first via `--red`), acceptance test proof | Host or offline Docker box (`scripts/box.sh`) |
| **3. Real execution** | Headless localhost web checks (`web.sh`), Android/iOS runs (`device.sh`), live API abuse probes, custom `verify.cmd` | Host runners + isolated dev targets |
| **4. Independent review** | Single-account fresh-context review (default) with blast-radius untouched-caller map, `.tasks/CARRY.md` queue for non-blocking items, `review-waive --why` for false alarms, per-kind `max_review_rounds` caps, optional diff-bundled cross-model `second-opinion`, security & visual UI review | Separate reviewer sessions + `.githooks/commit-msg` |
| **5. Human sign-off** | PR summary with explicit blind spots (`What checks did NOT cover`), `ASSUMPTION:` notes, one-way door guards, and sampled files to read | You |

</details>

<details>
<summary><strong>Model routing &amp; cost presets (balanced · quality · economy)</strong></summary>

Presets map 12 roles to abstract capability tiers (`frontier`, `strong`, `fast`) resolved for your configured `"harness"`:

| Tier | `claude` | `agy` *(Antigravity)* | `codex` / `opencode` / `gemini` / `cursor` / `generic` |
|---|---|---|---|
| **`frontier`** | `fable` | `neon` *(Gemini 4 Neon)* | `frontier` *(flagship model)* |
| **`strong`** | `opus` | `carbon` *(Gemini 4 Carbon)* | `strong` *(primary coding model)* |
| **`fast`** | `sonnet` | `hydrogen` *(Gemini 4 Hydrogen)* | `fast` *(fast/mini/flash model)* |

- **`balanced`** *(default)*: `strong` for planning, reviews, re-checks, security, and risky tasks; `fast` for well-specified builds and runners.
- **`quality`**: `frontier` on planning, reviews, security, UI review, and risky tasks.
- **`economy`**: `fast` almost everywhere, keeping `strong` on leader, security, and challenger.

Override any role in `.factory.json` (e.g. `"models": {"builder": "strong"}`) and inspect with `python scripts/factory.py models [--harness agy]`.

</details>

<details>
<summary><strong>What's inside the kit &amp; where the ideas come from</strong></summary>

- **Planning & independence:** Architecture audits, version-checked specs, decision records (`docs/decisions.md`), an **advisor** that reads project memory and parks big tradeoffs, and a blind **challenger** that argues against hard-to-undo choices.
- **Isolation & gates:** Stamped fast/full gates (`gate.sh`), proportional Docker `box_mode` (`ship`/`strict`/`off`), HMAC-checked fast install skip, read-only external data mounts (`read_only_dirs` + `dirs copy-in` + `dirs --launch [--agy]`), atomic cross-OS locks, and base-branch-pinned CI.
- **Verification & security:** Single-account fresh-context reviewers, zero-dependency blast-radius caller maps in `review-pack`, `strong` re-checks, `.tasks/CARRY.md` ("fix in next task" queue preserved across features), `review-waive` for logged false alarms, `review-record` for non-Claude harnesses, shadow-mode review rules (`checks add --observe` -> `checks promote`), per-kind review round caps, optional diff-bundled cross-model `second-opinion`, `/factory-security`, `/factory-guardrail`, live API abuse probes, and reviewer evals.
- **Inspiration:** Built on real-world practices from the Claude Code team's code review & verification guides, Anthropic's AI-native SDLC & *Unhobbling agent harnesses* patterns, Lauren Tan (*All Code Is Slop*), Addy Osmani (anti-rubber-stamping), Cursor's `pstack`, Chainguard Harness, Expo EAS / `agent-device`, and `secskills-core`.

</details>

---

## Docs

Start with [`docs/guide.md`](docs/guide.md), or jump straight to a topic:

| Guide | What it covers |
|---|---|
| [`docs/harnesses.md`](docs/harnesses.md) | Antigravity (`agy` CLI / IDE), side-by-side dual-harness repos, `.agents/hooks.json`, Codex, OpenCode, Gemini CLI, and Cursor |
| [`docs/verification.md`](docs/verification.md) | Invariants, fail-first `--red`, lean review loop (`carry`, `review-waive`, `review-record`), blast-radius pack, reviewer evals |
| [`docs/design-review.md`](docs/design-review.md) | Architecture audits, version-checked specs, decision records, official-doc research |
| [`docs/independence.md`](docs/independence.md) | Critical leader, blind challenger, overruling tradeoffs, kit notes, and `tidy` |
| [`docs/questions.md`](docs/questions.md) | Batched questions, advisor parking, and `question-timeout` |
| [`docs/unattended.md`](docs/unattended.md) | Overnight `/factory-auto` runs, stop checks, and morning review |
| [`docs/outside-folders.md`](docs/outside-folders.md) | Mounting read-only external data (weights, media) safely via `read_only_dirs` and `dirs --launch [--agy]` |
| [`docs/next-step.md`](docs/next-step.md) | Optional `next-step` prompt buttons mod for Claude Code (including `Freeze:` safety) |

---

## Testing status & Roadmap

- **Verified end-to-end:** **Claude Code** (daily use on Windows + Docker + web/mobile), **Google Antigravity (`agy` CLI `1.5+` / App / IDE) & Gemini** (standalone + side-by-side dual-harness, protojson subagent hooks, Docker box, `--red`, adversarial gates, clean export), and **Linux CI** (Python 3.9 & 3.12 + Docker, **1,700+ self-tests passing**).
- **Still to test live:** **Codex CLI**, **OpenCode**, **Cursor**, and **macOS** live Docker runs.
- **Next on the roadmap:** Package cooldown defaults, optional OS/microVM sandboxes alongside Docker, and deeper non-Claude adapters.

---

**Status:** `0.3.5` — used daily, actively evolving · [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)  
**License:** MIT — see [LICENSE](LICENSE).
