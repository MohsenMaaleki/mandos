---
name: factory-security
description: Run an on-demand security audit anytime (whole repo, since a commit/tag, or on a specific folder/module) without tying it to a feature build — combines deterministic scans, a fresh security-reviewer pass with direct leader verification, optional live API probes, and `.factory/findings.md` tracking.
argument-hint: "[<path> | --since <sha|tag>] [--probe]"
allowed-tools: Bash(python *), Bash(python3 *), Bash(py *), Bash(git *), Bash(bash scripts/box.sh check*), Bash(bash scripts/box.sh status), Bash(bash scripts/box.sh probe *)
---

You are the leader (`/effort high`). Run a dedicated, read-only security audit on demand so routine `S0`/`S1`
feature builds stay fast while deep security reviews happen when the human asks (before a release, after several
features, or on a sensitive module). Nothing in this skill edits application code.

Argument: `$ARGUMENTS`.
- **No arguments**: audit changes since the last release tag or last security audit commit (or the whole repo's
  trust boundaries on first run, starting from `docs/architecture.md` `## Boundaries`).
- **`--since <sha|tag>`**: audit the full diff `<ref>..HEAD` (including dependency, CI, and Dockerfile changes).
- **`<path>`** (e.g. `apps/api/src/auth` or `src/billing`): targeted audit of that module and its callers/entry points.
- **`--probe`**: also run live API abuse probes if `.factory.json` configures `"probe_start"` or `"probe_mode": "remote"`.

## Steps
1. **Preflight**:
   - `python scripts/factory.py trust` (`TRUST=OK` required before running any scanner/box command).
   - `python scripts/factory.py skills` (`SKILLS=OK`; if `secskills-core` is missing, tell the human how to install it
     and confirm whether to proceed with the built-in checklist in `.claude/agents/security-reviewer.md`).
   - `python scripts/factory.py findings` (show existing open items so duplicates aren't logged).
   - Read `docs/architecture.md` `## Boundaries` (or `"architecture_path"`) if present, plus `REVIEW.md`.
2. **Cheap deterministic sweep first** (zero LLM turns — let static tools catch known issues before the agent reads):
   - Run dependency audit if `scripts/gate.deps.cmd` is set (`bash scripts/box.sh audit "<deps cmd>"` when `"box"` is
     configured, or report any unapproved/failing dependency audit).
   - If auditing a diff range (`--since <ref>`), check `git diff --stat <ref>..HEAD` and build a pack if helpful
     (`python scripts/factory.py review-pack security-audit --base <ref>`).
3. **Fresh `security-reviewer` audit** (`security` model from `python scripts/factory.py models`):
   - **Diff / milestone mode** (no args with a base, or `--since <ref>`):
     *"milestone audit base=<sha>. Focus on entry points, authn/authz, secrets, injections, supply-chain changes, and
     business-logic flaws. Write `.tasks/security-audit.sec.md`."*
   - **Targeted module / full-boundary mode** (`<path>`, or first-ever audit with no prior tag):
     *"targeted audit <paths> (read `docs/architecture.md` `## Boundaries` if present). Trace untrusted inputs from
     entry points to sinks, verify authn/authz and invariants, and write `.tasks/security-audit.sec.md`."*
4. **Verify findings directly (anti-hallucination)**:
   - On `CHANGES`: read each cited `file:line` and trace the entry-to-sink path yourself (run an existing test via
     `box.sh run` if needed; no separate `verifier` subagent). Drop unreachable claims; if every Important finding in
     `.tasks/security-audit.sec.md` is a verified false alarm, waive it with
     `python scripts/factory.py review-waive security-audit --kind sec --why "<code rationale>"`.
5. **Optional live probe (`--probe`)**:
   - Only when `--probe` was passed and `.factory.json` sets `"probe_start"` or `"probe_mode": "remote"`.
   - Spawn `security-reviewer` with *"probe security-audit base=<sha>"*. In `remote` mode it stops with
     `PROBE READY .tasks/probe/security-audit.<ext>`; read the script, run `python scripts/factory.py probe-approve
     <script>` (one human yes/no prompt), run `bash scripts/box.sh probe <script> > .tasks/security-audit.probe.out
     2>&1`, then spawn `security-reviewer` once more with *"probe results security-audit, output
     .tasks/security-audit.probe.out"*.
6. **Record & report**:
   - Add every confirmed Important finding not already tracked to `.factory/findings.md`:
     `python scripts/factory.py findings add "<sev> <file:line> - <what> | source: audit | fix: <direction>"`.
     Remember: open `- [ ]` items in `.factory/findings.md` block `ship` and CI until fixed (`[x]`) or explicitly
     accepted by the human (`[~]`).
   - Report clearly:
     - **Confirmed Important findings** (attack path + fix direction, now in `.factory/findings.md`)
     - **Nits / Pre-existing items** (non-blocking)
     - **Covered & Skipped areas** (from the reviewer's report)
   - End with the closing line (`.factory/leader.md`):
     - If findings exist: ``Next: `/factory-spec security-fixes` plans fixes for the open findings | `/factory-fix` for a single small fix``
     - If clean: `Next: nothing to reply; security audit passed with 0 blocking findings`
