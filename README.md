<div align="center">
  <img src="docs/images/banner.webp" width="100%" alt="Halls of Mandos. mandos: Nothing passes the gate unproven." />

  <p>
    <strong>A careful software factory for coding agents: efficient with time and tokens, strict on security.</strong><br />
    Harness-neutral core for <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Gemini CLI</strong>, <strong>Cursor</strong>, or any agent that reads <code>AGENTS.md</code>.
  </p>

  <p>
    <img src="https://img.shields.io/badge/version-0.1.1-0B63CE?style=flat-square" alt="Version 0.1.1" />
    <img src="https://img.shields.io/badge/agents-Claude%20%C2%B7%20Codex%20%C2%B7%20Gemini%20%C2%B7%20Cursor-1E293B?style=flat-square" alt="Agents: Claude, Codex, Gemini, Cursor" />
    <img src="https://img.shields.io/badge/sandbox-Docker%20%2B%20Gitleaks%20%2B%20Semgrep-0F766E?style=flat-square" alt="Sandbox: Docker + Gitleaks + Semgrep" />
    <img src="https://img.shields.io/badge/license-MIT-334155?style=flat-square" alt="License: MIT" />
  </p>

  <p>
    <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
    <a href="#works-with-any-coding-agent">Any agent</a> &nbsp;·&nbsp;
    <a href="#verification-layers">Verification</a> &nbsp;·&nbsp;
    <a href="#whats-inside">What's inside</a> &nbsp;·&nbsp;
    <a href="#model-routing">Models</a> &nbsp;·&nbsp;
    <a href="#install">Install</a> &nbsp;·&nbsp;
    <a href="#docs">Docs</a> &nbsp;·&nbsp;
    <a href="#roadmap">Roadmap</a>
  </p>
</div>

---

Named after the **Halls of Mandos**, where nothing passes the gate unproven.

Most AI coding setups live in prompts and hope the model obeys. **Mandos is a repo-native software factory kit** that pushes hard guarantees down into deterministic infrastructure (an offline Docker box, RFC 2104 HMAC-signed git-hook stamps, and base-branch-pinned CI) while keeping the multi-agent workflow lean and auditable.

You write a short spec. Agents plan the work, build it task by task inside a locked-down container, check each other's output, run real web/device tests, and open a pull request backed by evidence. None of these ideas are new; they come from teams shipping seriously with coding agents, assembled into one repo and kept only when they earn their keep.

| Token & time discipline | Proof over claims | Security by default |
|---|---|---|
| Cohesive vertical tasks, resumed fix builders, proportional reviews (one fresh reviewer at ship; `security-reviewer` for `S2`/deps/CI), and persistent box caches. | Every commit requires an HMAC-signed gate stamp (`.githooks/pre-commit`), `--full` runs the full suite once, and screenshots/recordings prove UI & device behavior. | Code runs in an offline, read-only Docker box. Secret & SAST scans run on every commit/PR, plus live API abuse probes on trust boundaries. |

---

## How it works

Once per project, generate an architecture report ranking existing design issues. Then, for each feature:

1. **Spec & Q&A**: One pass writes `docs/specs/<feature>.md` (goal, invariants, one-way doors, cohesive task graph grounded in recorded decisions, lockfile versions, and official docs), asks all open questions in one batch, and approves it ready for `go`. *(External or `--draft` specs run through `/factory-intake`.)*
2. **Build & Gate**: Each cohesive task runs in a fresh builder (resumed on fix rounds) against the fast offline container gate (`lint`, cached `types`, `tests`, `gitleaks`, `Owns:`, targeted 3s `--red`). `.githooks/pre-commit` verifies the signed `.gate-pass` stamp without redundant re-runs.
3. **Ship**: Runs `gate.sh --full` once (deduplicated full test suite + `semgrep`), one fresh feature `reviewer`, `security-reviewer` on `S2`/deps/CI/probes, live web/device checks + `ui-reviewer` on screenshots, and opens a PR with evidence.
4. **Next**: Picks the next backlog spec and can run unattended across a full stack of PRs while you're away.

You answer design questions and merge PRs. Everything else, including verification, protected commits (`--from .tasks/staged`, one yes/no click), and git commits, is handled for you.

<p align="center">
  <img src="docs/images/workflow-loop.webp" width="100%" alt="Mandos end-to-end workflow: Human writes spec, answers batched Q&A, merges PR; 1. Plan & Spec (Spec + Task DAG, Advisor & Blind Challenger, Decision Records) -> 2. Build & Gate per task (Fresh Builder in Git Worktree, Offline Docker Box, Fast Gate, HMAC Stamp -> pre-commit) -> 3. Ship & Prove (Full Gate + Semgrep, Fresh Reviewer & Security Review, Playwright Web / Mobile Screenshots, PR + Evidence + CI Gate) with finding -> fix round loop" />
</p>

### Parallel task execution

Every spec defines a task graph (dependencies + allowed `Owns:` file paths). Independent tasks with non-overlapping files build concurrently in separate git worktrees and merge back only after their gates pass. At ship time, device/web checks and independent reviews also run in parallel.

---

## Works with any coding agent

<p align="center">
  <img src="docs/images/architecture.webp" width="100%" alt="Mandos 3-tier architecture: AI Coding Agents (Claude Code Full Adapter; Codex, Gemini CLI, Cursor via AGENTS.md) -> Mandos Deterministic Core (Offline Docker Box, Stamped Gate, Git Hooks, Real Execution) -> Unbypassable CI Wall (GitHub Actions factory-gate.yml)" />
</p>

Mandos splits cleanly into a **harness-neutral core** and an **optional Claude Code adapter** (tracked under `layers` in `.factory/kit.json`). Every hard safety and quality guarantee lives in the core, enforced by `scripts/gate.sh`, `.githooks/`, Docker, and CI regardless of which agent writes the code.

What is *not* harness-neutral yet: the orchestration. The nine specialised subagents, the `/factory-*` skills, the guard hook that refuses a bad call before it runs, and the UI mods are built for Claude Code first. With Codex, Gemini CLI, or Cursor you get the same gate, box, git hooks, and CI plus the leader protocol as text in `AGENTS.md`; your agent follows that protocol itself, and a slip is caught at the gate or the commit instead of at the tool call.

| Layer | What it includes | Enforced for |
|---|---|---|
| **Core** *(harness-neutral)* | `scripts/gate.sh`, `box.sh` + Dockerfiles, `web.sh`, `device.sh`, `factory.py`, `.githooks/` (`pre-commit`, `commit-msg`, `pre-merge-commit`), `AGENTS.factory.md`, `REVIEW.md`, CI workflow, spec & design templates | **Claude Code, Codex, Gemini CLI, Cursor, or any agent** |
| **Claude Code adapter** *(optional)* | `.claude/` subagents, `/factory-*` slash skills, `PreToolUse` / `SessionStart` fast-feedback hooks, `CLAUDE.factory.md`, and optional UI mods (`question-timeout`, `next-step`) | **Claude Code** |

**Guarantees that hold in every harness:**
- Signed gate stamp required before any commit (`.githooks/pre-commit`)
- Task `Owns:` file-scope enforcement (`scripts/gate.sh` -> `factory.py check-owns`)
- Review validity tied to the exact reviewed diff & AI attribution trailer blocking (`.githooks/commit-msg`)
- Offline, non-root, read-only container execution with signed dependency installs (`scripts/box.sh`)
- Zero silent scanner suppressions or source escape hatches (`@ts-ignore`, `noqa`, `HACK`/`FIXME`)
- Pluggable cost/session tracking via `.tasks/sessions.jsonl` (`factory.py log-session`)

See [`docs/harnesses.md`](docs/harnesses.md) for the full Codex, Gemini CLI, Cursor, and generic setup guide.

---

## Verification layers

Every change passes through five layers, cheapest and most deterministic first, each catching what the previous layer cannot:

| Stage | What it checks | Enforced by |
|---|---|---|
| **1. Static & scope** | Lint, types, formatting, `Owns:` file boundaries, secret scan, no escape hatches or silent suppressions | `scripts/gate.sh`, `gitleaks`, `semgrep` |
| **2. Tests & invariants** | Unit tests, property/exhaustive invariant tests (verified failing once via `--red`), acceptance proofs | Offline Docker box (`scripts/box.sh`) |
| **3. Real execution** | Headless localhost web checks (`web.sh`), Android/iOS runs (`device.sh`), live API abuse probes, custom `verify.cmd` | Host runners + isolated dev targets |
| **4. Independent judgment** | Fresh-context code review, finding verification, optional cross-model `second-opinion`, security & visual UI review | Dedicated reviewer roles + commit hooks |
| **5. Human sign-off** | Optional evidence page (acceptance list, state diagram, device/web result tables, screenshots, recordings) + pull request body (acceptance list, `## What checks did NOT cover` blind spots, `## Decisions & defaults` with `ASSUMPTION:` notes) + the spec's `## One-way doors` (guard + test each) | You |

---

## What's inside

| Area | Highlights |
|---|---|
| **Planning & independence** | Architecture audits, design review grounded in lockfile versions & official docs, an **advisor** that reads full project memory and parks big tradeoffs instead of patching them, a blind **challenger** arguing against hard-to-undo choices, and recorded decision tradeoffs. |
| **Isolation & gates** | Single stamped gate (`gate.sh`), pinned non-root read-only offline Docker box (`box.sh`), read-only outside-folder mounts for local datasets/weights, atomic per-checkout locks, fail-first `--red` checks, and CI merge-blocker enforcement. |
| **Verification & security** | Separate builder vs. reviewer contexts, finding verifier before edits, optional cross-model `second-opinion`, `## One-way doors` guard + test enforcement, `/factory-security` (on-demand security audits so routine features stay fast), `/factory-guardrail` (turn any correction into a permanent check), live API abuse probes, and reviewer evals. |
| **UI, devices & ergonomics** | `DESIGN.md` tokens, pre-build HTML visual prototypes, headless loopback Playwright checks (`web.sh` + `web-tester`), ship-only multimodal `ui-reviewer` on real screenshots, Android/iOS `device.sh`, `AGENTS.md` generator, and optional Claude Code UI mods (`question-timeout`, `next-step`). |

---

## Model routing

Presets assign every role an abstract capability tier (`frontier`, `strong`, `fast`) that resolves automatically for your configured `"harness"`:

| Tier | `claude` | `codex` / `gemini` / `cursor` / `generic` |
|---|---|---|
| **`frontier`** | `fable` | `frontier` *(map to your agent's flagship model)* |
| **`strong`** | `opus` | `strong` *(map to your agent's primary coding model)* |
| **`fast`** | `sonnet` | `fast` *(map to your agent's fast/mini/flash model)* |

- **`balanced`** *(default)*: `strong` where judgment matters (planning, reviews, security, risky tasks) and `fast` on well-specified builds and runners.
- **`quality`**: `frontier` on planning, reviews, security, UI review, and risky tasks; slower and higher cost.
- **`economy`**: `fast` almost everywhere, keeping `strong` on leader, security, and challenger.

`fable` is Claude Code's alias for the most capable Claude model, a tier above `opus`; only the `quality` preset uses it. If your plan doesn't include it, stay on `balanced`, or map that role to something else.

Override any role in `.factory.json` with a tier or model ID (e.g. `"models": {"builder": "strong"}`) and inspect the resolved plan with `python scripts/factory.py models`.

<details>
<summary>Per-role preset breakdown (13 roles)</summary>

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
| Device tester | `fast` | `fast` | `fast` |
| Web tester | `fast` | `fast` | `fast` |
| Advisor | `strong` | `frontier` | `fast` |
| Researcher | `strong` | `strong` | `fast` |
| Challenger | `strong` | `frontier` | `strong` |

</details>

---

## Install

### Requirements

- **Any coding agent**: Claude Code, Codex, Gemini CLI, Cursor, or another agent that reads `AGENTS.md`
- **Core tools**: `git`, `bash` (Git Bash on Windows), Python 3.9+, Docker (Desktop, or Docker Engine on Linux), `gitleaks`, and `semgrep`
- **Optional**: `gh` (pull requests), Playwright + Chromium (`web.sh` visual checks), Android SDK / Xcode / Expo EAS (`device.sh`), or `secskills-core` plugin for Claude Code security reviews

### Option A: Codex, Gemini CLI, Cursor, or any harness (core only)

1. Clone this repository locally, then create `.factory.json` in your target repo:
   ```json
   { "harness": "codex", "box": "node", "models_preset": "balanced", "gate_attempts": 3 }
   ```
   *(Set `"harness"` to `"codex"`, `"gemini"`, `"cursor"`, or `"generic"`, and `"box"` to `"node"` or `"python"`. A repo that can't run in a container leaves `"box"` out and says why instead: `"no_box": "<reason>"`. Project code then runs on your machine, as you.)*
2. Install the harness-neutral core, wire git hooks, and generate `AGENTS.md`:
   ```bash
   python "<path to mandos>/kit/scripts/factory.py" upgrade "<path to mandos>/kit" --core-only --apply
   git config core.hooksPath .githooks
   python scripts/factory.py adapter --write
   ```
3. Put your stack's commands in `scripts/gate.cmd` (fast: lint, types, tests that print their names), `scripts/gate.deps.cmd` (dependency audit), and `scripts/gate.full.cmd` (full suite, `semgrep`, build). The files ship with an Expo/pnpm example; [`docs/guide.md`](docs/guide.md) §6 has a line for each common stack.
4. Read and approve the files that decide what runs in this repo, then build the box image (only with `"box"` set):
   ```bash
   python scripts/factory.py trust            # lists them: instruction files, settings, .factory.json, gate*.cmd, verify.cmd,
                                              # the kit's scripts and hooks, the box's files, workflows
   python scripts/factory.py trust --accept   # after you have read them
   bash scripts/box.sh build
   ```
   *(The approval is signed with your own key and kept outside git, so a clone approves nothing; until you approve, and after any of these files is new, changed or deleted, the gate, the box, `verify` and `second-opinion` refuse to run.)*
5. Install the box's dependencies (only with `"box"` set), verify your setup, run the adoption gate, and commit:
   ```bash
   bash scripts/box.sh install
   bash scripts/gate.sh --check
   python scripts/factory.py doctor
   FACTORY_UNLOCK=1 bash scripts/gate.sh init && git add -A && git commit -m "chore: add mandos"
   ```
   *(`python` is `python3` on most macOS and Linux systems. On Windows, run `git add -A && git update-index --chmod=+x .githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh` before the last line, so the hooks also run for teammates on macOS and Linux.)*

### Option B: Claude Code (core + subagents, skills, hooks & optional mods)

1. Clone this repository locally. You need Claude Code 2.1.319+ (`claude --version`).
2. Open Claude Code in your target project and run:
   ```text
   Read "<path to mandos>/kit/INSTALL.md" and install the kit in this repo.
   ```
3. Answer the setup prompts to configure your stack gate, Docker box, model preset, and optional UI mods (`question-timeout` and `next-step`).

### Updating an existing project

```bash
python scripts/factory.py upgrade "<path to mandos>/kit" --apply
```
*(Add `--core-only` if you maintain a non-Claude repo without `.claude/`.)*

---

## Docs

Start with the full walkthrough in [`docs/guide.md`](docs/guide.md), or jump to a single topic in [`docs/`](docs/README.md):

| Guide | Topic |
|---|---|
| [`docs/harnesses.md`](docs/harnesses.md) | Running mandos with Codex, Gemini CLI, Cursor, or any generic harness |
| [`docs/verification.md`](docs/verification.md) | Invariants, fail-first `--red`, review validity, reviewer evals, observe mode |
| [`docs/design-review.md`](docs/design-review.md) | Architecture audits, version-checked specs, decision records, official-doc research |
| [`docs/independence.md`](docs/independence.md) | Critical leader, blind challenger, overruling tradeoffs, kit notes |
| [`docs/questions.md`](docs/questions.md) | Batched questions, advisor parking, and `question-timeout` |
| [`docs/unattended.md`](docs/unattended.md) | Overnight `/factory-auto` runs, stop checks, and morning review |
| [`docs/outside-folders.md`](docs/outside-folders.md) | Mounting read-only external data (weights, media) safely into the box |
| [`docs/next-step.md`](docs/next-step.md) | Optional `next-step` prompt buttons mod for Claude Code |

<details>
<summary>Where the ideas come from</summary>

- **The Claude Code team**: [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/) (tiered findings, per-project `REVIEW.md`, targeted re-checks, finding verification, risk-sized human review) and [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) (property tests, observe mode, reviewer evals).
- **Anthropic**: [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) (separate builder and fresh-context reviewer).
- **Lauren Tan**: *All Code Is Slop (Except Mine)* (turn every correction into a deterministic check, no escape hatches, feature maps, evidence-first review, property tests, user-like exploration).
- **Addy Osmani**: Critical thinking & anti-rubber-stamping practices (blind spots, explicit assumptions, comprehension checks).
- **Cursor's [pstack](https://github.com/cursor/plugins)**: Model checking for order/timing rules and guarding against vacuous passes.
- **Chainguard Harness**: Probing the running app instead of only reading static code.
- **Expo EAS Simulator & agent-device**: Mobile E2E testing across Android and iOS.
- **`secskills-core`**: Security review skills for the security reviewer role.

</details>

---

## Testing status & TODO

- **Verified end-to-end:** **Claude Code** (daily use on Windows + Docker + web/mobile), **Antigravity / Gemini** (core install, Docker box, fail-first `--red`, adversarial gates, clean export), and **Linux CI** (Python 3.9 & 3.12 + Docker).
- **Still to test live:** **Codex CLI**, **Cursor** (and newer editor rebrands), and **macOS** live Docker runs.

---

## Roadmap

Planned for the next versions, roughly in this order:

- **Adopt it in steps**: three levels instead of all at once: *Safety Net* (gate, git hooks, CI), *Structured Delivery* (specs, task files, reviews), *Full Factory* (parallel builders, device tests, autopilot).
- **Package cooldown by default**: new dependency versions wait before they can be installed, and build scripts need an allowlist (`pnpm` `minimumReleaseAge` and `strictDepBuilds`, and the equivalents elsewhere).
- **Other sandboxes than Docker**: optional OS-level and microVM backends for the box (`sbx`, `srt`, `nono`).
- **Deeper adapters for other agents**: native hooks, roles, and session reports for Codex, Gemini CLI, and Cursor, so more than the core carries over.
- **A modular `factory.py`**: split into modules for development, still shipped as the single standard-library file you can read and vendor.

---

**Status:** Early (`0.1.1`), used daily, still evolving.  
**License:** MIT. See [LICENSE](LICENSE).
