<div align="center">
  <img src="docs/images/banner.webp" width="100%" alt="Halls of Mandos. mandos: Nothing passes the gate unproven." />

  <p>
    <strong>A repo-native software factory for AI coding agents — fast on tokens, strict on proof and security.</strong><br />
    Works with <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Gemini CLI</strong>, <strong>Cursor</strong>, or any agent that reads <code>AGENTS.md</code>.
  </p>

  <p>
    <img src="https://img.shields.io/badge/version-0.2.0-0B63CE?style=flat-square" alt="Version 0.2.0" />
    <img src="https://img.shields.io/badge/agents-Claude%20%C2%B7%20Codex%20%C2%B7%20Gemini%20%C2%B7%20Cursor-1E293B?style=flat-square" alt="Agents: Claude, Codex, Gemini, Cursor" />
    <img src="https://img.shields.io/badge/sandbox-Docker%20%2B%20Gitleaks%20%2B%20Semgrep-0F766E?style=flat-square" alt="Sandbox: Docker + Gitleaks + Semgrep" />
    <img src="https://img.shields.io/badge/license-MIT-334155?style=flat-square" alt="License: MIT" />
  </p>

  <p>
    <a href="#why-mandos">Why Mandos</a> &nbsp;·&nbsp;
    <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
    <a href="#daily-commands">Commands</a> &nbsp;·&nbsp;
    <a href="#works-with-any-coding-agent">Any agent</a> &nbsp;·&nbsp;
    <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
    <a href="#docs">Docs</a> &nbsp;·&nbsp;
    <a href="#testing-status--roadmap">Roadmap</a>
  </p>
</div>

---

Named after the **Halls of Mandos**, where nothing passes the gate unproven.

## Why Mandos?

Most AI coding setups live in prompt files and *hope* the model behaves. **Mandos moves the rules into deterministic infrastructure inside your repo** — an offline Docker sandbox, cryptographically signed git-hook gates, and CI — so agents can build fast without cutting corners.

| What goes wrong with prompt-only agents | How Mandos prevents it |
|---|---|
| Untrusted code & package installs run directly on your laptop | **Offline, read-only Docker box** (`scripts/box.sh`) with non-root execution, signed dependency installs, and fast cached startup |
| Agent claims *"tests pass"* or silences errors with `@ts-ignore` / `# noqa` | **HMAC-signed gate stamp** required by `.githooks/pre-commit`, automatic escape-hatch & scanner-suppression blocking, and fail-first `--red` proof |
| Agent drifts outside its task or commits edits after review | **Strict `Owns:` file scope** per task + `.githooks/commit-msg` refuses commits if code changed after review |
| Same model grades its own homework in the same context | **Fresh-context reviewers** (`reviewer`, `security-reviewer`, `ui-reviewer`) + live Playwright web & mobile device checks |
| Locked into one coding tool or prompt framework | **Harness-neutral core** (`gate.sh`, Docker, git hooks, CI, `AGENTS.md`) + optional Claude Code orchestration adapter |

---

## How it works

You answer design questions and merge PRs. Mandos handles planning, isolated builds, verification, reviews, and clean git commits:

1. **Spec & Q&A** — Describe a feature. Mandos writes a short spec (`docs/specs/<feature>.md`) with acceptance checks, invariants, and a task graph, then asks all open design questions in one batch.
2. **Build & Gate** — Each task runs in a fresh builder inside an offline Docker box. Every commit requires a signed `.gate-pass` stamp proving lint, types, tests, `gitleaks`, and `Owns:` scope passed. Independent tasks build in parallel git worktrees.
3. **Ship & Prove** — Runs the full test suite + `semgrep` once, dispatches a fresh code reviewer (plus `security-reviewer` on trust boundaries/deps/CI and real web/mobile screenshots when UI changed), and opens a PR backed by evidence.
4. **Keep going** — Picks the next backlog item, tracks bottlenecks in `.tasks/telemetry.jsonl`, and can run unattended across a stack of PRs while you're away.

<p align="center">
  <img src="docs/images/workflow-loop.webp" width="100%" alt="Mandos end-to-end workflow: 1. Plan & Spec -> 2. Build & Gate per task in offline Docker box with HMAC stamp -> 3. Ship & Prove with fresh reviewer, screenshots, and CI" />
</p>

---

## Daily commands

With Claude Code (other agents follow the same steps via `AGENTS.md`):

```text
/factory-architecture       # Once per repo: map the codebase & rank real design issues
/factory-spec <feature>     # Write spec + task graph + ask all open questions in one batch
go                          # Build tasks in parallel, run gated Docker checks, commit cleanly
/factory-build ship <feat>  # Full gate + Semgrep + fresh review + web/device proof + PR
/factory-fix                # Fast track for small fixes (<=50 lines, <=2 files)
/factory-security           # On-demand security audit (whole repo, diff, module, or live probe)
/factory-guardrail          # Turn any recurring mistake into a permanent lint/test check
```

Useful CLI utilities (`python scripts/factory.py ...`):

```bash
python scripts/factory.py doctor          # Full health check (hooks, Docker, trust, gate speed)
python scripts/factory.py telemetry       # Gate/box timings, hook friction & auto-flagged hotspots
python scripts/factory.py tidy --apply    # Prune old logs, screenshots, APKs & closed notes
python scripts/factory.py export <dir>    # Clean client handover with zero kit files or leaks
```

---

## Works with any coding agent

<p align="center">
  <img src="docs/images/architecture.webp" width="100%" alt="Mandos 3-tier architecture: AI Coding Agents (Claude Code, Codex, Gemini CLI, Cursor) -> Deterministic Core (Docker Box, Stamped Gate, Git Hooks, Web/Device Runners) -> Unbypassable CI Wall" />
</p>

Mandos splits cleanly into two layers. Every hard safety and verification guarantee lives in the **Core** — enforced by scripts, git hooks, Docker, and CI regardless of which agent edits the code.

| Layer | What you get | Works with |
|---|---|---|
| **Core** *(harness-neutral)* | `scripts/gate.sh`, `box.sh` + Dockerfiles, `web.sh`, `device.sh`, `factory.py`, `.githooks/` (`pre-commit`, `commit-msg`, `pre-merge-commit`), `AGENTS.md` generator, `REVIEW.md`, CI workflow, spec templates | **Claude Code, Codex, Gemini CLI, Cursor, or any agent** |
| **Claude Code adapter** *(optional)* | 9 specialized subagents, `/factory-*` slash skills, fail-closed `PreToolUse` guard hooks, and optional UI mods (`question-timeout`, `next-step`) | **Claude Code** |

> **Honest note on non-Claude harnesses:** Orchestration (subagents, `/factory-*` skills, pre-tool guard hooks, and UI mods) is built for Claude Code first. With Codex, Gemini CLI, or Cursor you still get the exact same Docker box, stamped gate, `Owns:` check, git hooks, CI wall, and protocol in `AGENTS.md` — any slip is caught at the gate or commit rather than before the tool call. See [`docs/harnesses.md`](docs/harnesses.md).

---

## Five layers of verification

Cheapest and most deterministic checks run first — each layer catches what the previous one cannot:

| Layer | What it proves | Enforced by |
|---|---|---|
| **1. Static & scope** | Lint, types, formatting, `Owns:` file boundaries, secret scan, zero escape hatches (`@ts-ignore`, `noqa`, `HACK`) or silent suppressions | `scripts/gate.sh`, `gitleaks`, `semgrep` |
| **2. Tests & invariants** | Unit tests, property/exhaustive invariants (proved failing first via `--red`), acceptance test proof | Offline Docker box (`scripts/box.sh`) |
| **3. Real execution** | Headless localhost web checks (`web.sh`), Android/iOS runs (`device.sh`), live API abuse probes, custom `verify.cmd` | Host runners + isolated dev targets |
| **4. Independent review** | Fresh-context code review, finding verifier, optional cross-model `second-opinion`, security & visual UI review | Separate reviewer sessions + commit hooks |
| **5. Human sign-off** | PR summary with explicit blind spots (`What checks did NOT cover`), `ASSUMPTION:` notes, one-way door guards, and optional evidence report | You |

---

## Quick start

### Requirements
- **Agent:** Claude Code (`2.1.319+`), Codex, Gemini CLI, Cursor, or any agent reading `AGENTS.md`
- **Core tools:** `git`, `bash` (Git Bash on Windows), Python 3.9+, Docker (Desktop or Engine), `gitleaks`, `semgrep`
- **Optional:** `gh` (PRs), Playwright (auto-uses bundled Chromium or installed Chrome/Edge via `web.sh`), Android SDK / Xcode / Expo EAS (`device.sh`)

### Option A — Claude Code (guided install, recommended)

1. Clone this repo anywhere on your machine.
2. Open Claude Code inside your target project and paste:
   ```text
   Read "<path to mandos>/kit/INSTALL.md" and install the kit in this repo.
   ```
3. Follow the prompts to set up your gate commands, Docker box, model preset, and optional UI mods (`question-timeout`, `next-step`).

### Option B — Codex, Gemini CLI, Cursor, or any harness (core only)

1. Create `.factory.json` in your target repo (set `"harness"` to `codex`, `gemini`, `cursor`, or `generic`, `"box"` to `node` or `python`, and `"box_mode"` to `"ship"`, `"strict"`, or `"off"`):
   ```json
   { "harness": "codex", "box": "node", "box_mode": "ship", "models_preset": "balanced", "gate_attempts": 3 }
   ```
   - **`"box_mode": "ship"`** *(recommended)* — fast per-task & `--red` gates run on the host; Docker isolates `box.sh install`, `audit`, `probe`, and `gate.sh --full`.
   - **`"box_mode": "strict"`** *(default when `"box"` is set)* — every task gate and agent project command runs inside offline Docker.
   - **`"box_mode": "off"`** — host-only mode with zero Docker overhead; git hooks, `Owns:`, signed stamps, and CI still enforce the rules.
2. Install the core, wire git hooks, and generate `AGENTS.md`:
   ```bash
   python "<path to mandos>/kit/scripts/factory.py" upgrade "<path to mandos>/kit" --core-only --apply
   git config core.hooksPath .githooks
   python scripts/factory.py adapter --write
   ```
3. Configure your stack's commands in `scripts/gate.cmd`, `scripts/gate.deps.cmd`, and `scripts/gate.full.cmd` (examples in [`docs/guide.md`](docs/guide.md)).
4. Review and approve the command files, then build the box, install deps, verify, and commit:
   ```bash
   python scripts/factory.py trust
   python scripts/factory.py trust --accept
   bash scripts/box.sh build && bash scripts/box.sh install
   bash scripts/gate.sh --check && python scripts/factory.py doctor
   FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
   ```
   *(On Windows, run `git add -A && git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh` before committing so hooks stay executable for macOS/Linux teammates.)*

### Updating an existing project

```bash
python scripts/factory.py upgrade "<path to mandos>/kit" --apply
```
*(Add `--core-only` for non-Claude repos.)*

---

## Deep dive

<details>
<summary><strong>What's inside the kit</strong></summary>

| Area | Highlights |
|---|---|
| **Planning & independence** | Architecture audits, version-checked specs, decision records (`docs/decisions.md`), an **advisor** that reads project memory and parks big tradeoffs, and a blind **challenger** that argues against hard-to-undo choices. |
| **Isolation & gates** | Stamped fast/full gates (`gate.sh`), pinned non-root read-only offline Docker box (`box.sh`) with HMAC-checked fast install skip, read-only external data mounts (`read_only_dirs`), atomic checkout locks, and base-branch-pinned CI. |
| **Verification & security** | Fresh-context reviewers, finding verifier before fix rounds, feature-scoped review round caps, optional cross-model `second-opinion`, `/factory-security` on-demand audits, `/factory-guardrail`, live API abuse probes, and reviewer evals. |
| **UI, devices & ergonomics** | `DESIGN.md` tokens, HTML prototypes, headless loopback Playwright checks (`web.sh` with Chrome/Edge fallback), ship-only multimodal `ui-reviewer`, Android/iOS `device.sh`, `AGENTS.md` generator, and optional Claude Code mods. |

</details>

<details>
<summary><strong>Model routing & cost presets (13 roles)</strong></summary>

Presets map each role to an abstract capability tier (`frontier`, `strong`, `fast`) resolved for your configured `"harness"`:

| Tier | `claude` | `codex` / `gemini` / `cursor` / `generic` |
|---|---|---|
| **`frontier`** | `fable` | `frontier` *(flagship model)* |
| **`strong`** | `opus` | `strong` *(primary coding model)* |
| **`fast`** | `sonnet` | `fast` *(fast/mini/flash model)* |

- **`balanced`** *(default)*: `strong` for planning, reviews, security, and risky tasks; `fast` for well-specified builds and runners.
- **`quality`**: `frontier` on planning, reviews, security, UI review, and risky tasks.
- **`economy`**: `fast` almost everywhere, keeping `strong` on leader, security, and challenger.

Override any role in `.factory.json` (e.g. `"models": {"builder": "strong"}`) and inspect with `python scripts/factory.py models`.

| Role | `balanced` | `quality` | `economy` |
|---|---|---|---|
| Leader | `strong` | `frontier` | `strong` |
| Builder (T0/T1) | `fast` | `strong` | `fast` |
| Builder, risky (T2/S2) | `strong` | `frontier` | `fast` |
| Reviewer | `strong` | `frontier` | `fast` |
| Second-round re-check | `fast` | `strong` | `fast` |
| Verifier | `fast` | `strong` | `fast` |
| Security reviewer | `strong` | `frontier` | `strong` |
| UI reviewer *(ship-only)* | `strong` | `frontier` | `fast` |
| Device / Web tester | `fast` | `fast` | `fast` |
| Advisor | `strong` | `frontier` | `fast` |
| Researcher | `strong` | `strong` | `fast` |
| Challenger | `strong` | `frontier` | `strong` |

</details>

<details>
<summary><strong>Where the ideas come from</strong></summary>

None of these ideas were invented in a vacuum — they come from teams shipping seriously with coding agents, assembled into one repo and kept only when they earn their keep:

- **The Claude Code team**: [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/) and [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/).
- **Anthropic**: [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) (separate builder and fresh-context reviewer).
- **Lauren Tan**: *All Code Is Slop (Except Mine)* (turn corrections into deterministic checks, no escape hatches, feature maps, property tests).
- **Addy Osmani**: Anti-rubber-stamping practices (blind spots, explicit assumptions, comprehension checks).
- **Cursor's [pstack](https://github.com/cursor/plugins)**: Model checking for order/timing rules and guarding against vacuous passes.
- **Chainguard Harness**: Probing the running app instead of only reading static code.
- **Expo EAS Simulator & agent-device**: Mobile E2E testing across Android and iOS.
- **`secskills-core`**: Security review skills for the security reviewer role.

</details>

---

## Docs

Start with the full walkthrough in [`docs/guide.md`](docs/guide.md), or jump straight to a topic:

| Guide | What it covers |
|---|---|
| [`docs/harnesses.md`](docs/harnesses.md) | Setup for Codex, Gemini CLI, Cursor, and generic harnesses |
| [`docs/verification.md`](docs/verification.md) | Invariants, fail-first `--red`, review validity, reviewer evals, observe mode |
| [`docs/design-review.md`](docs/design-review.md) | Architecture audits, version-checked specs, decision records, official-doc research |
| [`docs/independence.md`](docs/independence.md) | Critical leader, blind challenger, overruling tradeoffs, kit notes |
| [`docs/questions.md`](docs/questions.md) | Batched questions, advisor parking, and `question-timeout` |
| [`docs/unattended.md`](docs/unattended.md) | Overnight `/factory-auto` runs, stop checks, and morning review |
| [`docs/outside-folders.md`](docs/outside-folders.md) | Mounting read-only external data (weights, media) safely into the box |
| [`docs/next-step.md`](docs/next-step.md) | Optional `next-step` prompt buttons mod for Claude Code |

---

## Testing status & Roadmap

- **Verified end-to-end:** **Claude Code** (daily use on Windows + Docker + web/mobile), **Antigravity / Gemini** (core install, Docker box, `--red`, adversarial gates, clean export), and **Linux CI** (Python 3.9 & 3.12 + Docker, 1,430+ self-tests).
- **Still to test live:** **Codex CLI**, **Cursor**, and **macOS** live Docker runs.

**Next on the roadmap:**
- **Progressive 3-level adoption:** *Safety Net* (gate, hooks, CI) → *Structured Delivery* (specs, task files, reviews) → *Full Factory* (parallel builders, device tests, autopilot).
- **Package cooldown defaults:** Wait periods for newly published packages + build-script allowlists (`pnpm minimumReleaseAge` / `strictDepBuilds`).
- **Additional sandboxes:** Optional OS-level and microVM backends alongside Docker (`sbx`, `srt`, `nono`).
- **Deeper non-Claude adapters:** Native hooks, roles, and session reports for Codex, Gemini CLI, and Cursor.
- **Modular `factory.py`:** Split into development modules while still shipping as a single zero-dependency stdlib file.

---

**Status:** Early (`0.1.3`), used daily, actively evolving.  
**License:** MIT — see [LICENSE](LICENSE).  
**Security:** See [SECURITY.md](SECURITY.md) for responsible disclosure.
