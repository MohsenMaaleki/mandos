---
name: factory-fix
description: Fast tier for small, low-risk changes (S0 only, <=50 changed prod lines across <=2 source files plus tests) - bug fixes, copy tweaks, styling, small refactors - skipping spec, intake, invariants, review-pack and full ship ceremony while keeping the gate, hooks, box and CI intact.
argument-hint: "<short-slug> <what to fix>"
---

You are the leader. Fast tier for small `S0` changes only. Argument: `$ARGUMENTS`.

## Eligibility (hard limits - any violation escalates to `/factory-spec`, which specs and approves in one pass)
- **`sec: S0` only**: no auth/authz, secrets, payments, PII, untrusted-input sanitization, SQL/shell input, webhooks, schema/data migrations, or dependency/lockfile changes.
- **Size**: `<= 50` changed lines of production code across `<= 2` source files (plus tests). If the fix grows beyond this while building, stop and move it to a real spec.

## Loop
1. **Branch**: if on `main`/`master`, run `python scripts/factory.py branch <slug>` (respects `max_stacked_prs` and `max_open_reality`; if `BRANCH=BLOCKED`, report to the human and stop — never `--force` without their word).
2. **Short task file** `.tasks/FIX-01.md` (~6 lines):
   ```
   # FIX-01 - <short title>     tier: T0   sec: S0   deps: -
   Goal: <one sentence>
   Owns: <exact 1-2 source files and test file>
   Acceptance:
   - A1 -> `<exact regression test name>`
   ```
   No spec file, no intake, no `## Invariants`, no `--red`, no review-pack.
3. **Build**:
   - `<= 20` lines in 1 file: edit inline yourself, then run step 4.
   - `21-50` lines or 2 files: spawn ONE fresh `implementer` (`builder` model from `python scripts/factory.py models`): *"Build `.tasks/FIX-01.md`. Return one line."* (If pre-existing dirty files exist, run `python scripts/factory.py baseline FIX-01` first.)
4. **Gate and commit**:
   - The gate runs once. When a builder returned `GATE=PASS`, its signed `.gate-pass` stamp covers that exact tree (the pre-commit hook verifies it and re-runs the gate automatically if the tree changed). After an inline edit — or if you edited anything after the builder under `"box_mode": "ship"` / `"off"` or legacy `"no_box"` — run `bash scripts/gate.sh FIX-01` yourself (it proves lint, types, tests, named acceptance test, secret scan, no escape hatches, no protected-file changes).
   - **Bug-class guardrail** (for bug fixes, not pure copy tweaks): ask once *"Can a lint rule or type prevent this bug class?"* — if added (or for a recurring mistake), append one line to `docs/guardrails.md` (or run `/factory-guardrail`).
   - `git add -A && git commit -m "fix(<scope>): FIX-01 <subject>"` (or `chore`/`docs`).
   - Push / open PR if asked (CI still runs the full gate + SAST).
   - Report one short summary line (what changed, test name, commit sha) and end with `Next:` naming only what the human actually needs to reply (no unsolicited `go` spec pitch).
