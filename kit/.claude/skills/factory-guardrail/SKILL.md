---
name: factory-guardrail
description: Turn a bug or human correction into a deterministic check (regression/property test, lint rule, type constraint, or diff-triggered review check) and log one line in docs/guardrails.md instead of adding prose rules to CLAUDE.md.
argument-hint: "<what went wrong or bug class>"
---

You are the leader. A mistake happened (`$ARGUMENTS`). Turn its whole **bug class** into a deterministic check so it fails automatically next time — never just append another `NEVER`/`ALWAYS` prose line to `CLAUDE.md`.

## Loop
1. **Classify** the cheapest check that catches the whole class (pick the highest rung that fits):
   - **Type / schema constraint**: makes the bad state unrepresentable at compile time.
   - **AST / import-boundary test in `tests/`** (e.g. `tests/test_layering.py` using Python `ast`, or `tests/architecture.test.ts`): enforces module layering or banned call patterns inside the normal test suite in milliseconds without touching protected root linter configs.
   - **Lint rule** (with an error message naming the right fix): bans the bad pattern everywhere in the repo (commit root config changes via `commit-protected`).
   - **Regression / property test**: fails on the broken behavior and passes on the fix.
   - **Diff-triggered review check** (`.factory/checks.md`): when no automated check can catch it — trial after **one sighting** in non-blocking shadow mode (`python scripts/factory.py checks add "<trigger regex>" "<what to verify>" "<sighting 1>" [--paths <regex>] --observe`), or enforce after **two sightings** (`checks add ... "<sighting 1>" "<sighting 2>"` or `checks promote C<n>`).
   - **Prose** (`REVIEW.md`, `CLAUDE.md`, `AGENTS.md`, or `GEMINI.md`): last resort only, and state why no runnable check can catch it.
2. **Implement & prove fail-first**:
   - Write the check (inline if `<=20` lines in 1 file, else one fresh `implementer` via a short `.tasks/FIX-01.md` task file).
   - Confirm the check **fails** on the broken pattern and **passes** on the fixed code (fix any pre-existing violations it flags, or report them).
3. **Log & gate**:
   - Append one line to `docs/guardrails.md`: `- <YYYY-MM-DD> <bug class> -> <check added> (<task or PR>)`.
   - Run `bash scripts/gate.sh <ID>` (or `bash scripts/gate.sh init` if outside a task). When the guardrail changed a protected file (`.factory/checks.md`, `REVIEW.md`, `CLAUDE.md`), don't run `gate.sh` first (it stops at `class=protected`): commit them directly with `python scripts/factory.py commit-protected "<msg>" --files <files>` (one human yes; it runs the gate itself), then `trust --accept` on the human's `trust ok`.
   - Report one line: check added, how it failed first, and commit sha.
