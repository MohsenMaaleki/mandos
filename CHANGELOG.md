# Changelog

All notable changes to **mandos** are documented here. Versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

- **Architecture survey survives its turn limit:** the survey reviewer writes its file's headings first and each section as soon as it has read for it, so a run cut off at `maxTurns` still leaves a usable file. `/factory-architecture` splits a large repository into parts of about 250 source files, names each part's file (`.tasks/architecture-<part>.review.md`, a name the file guard accepts), and says how to recover a survey that returned without its `SURVEY=` line.
- **Leader memory, on the human's word:** `python scripts/factory.py memory --allow` (an ask rule, so the human approves; stored per user in `~/.factory`, not in the repository) opens this checkout's own Claude Code auto-memory folder to the leader, for direct `.md` files only; `memory --deny` closes it. It is closed by default because that folder is loaded into every later session. Agents, other projects' memory and the rest of `~/.claude` stay closed; the folder name is compared case-sensitively where the file system is.
- **Reading an external kit is no longer refused:** a command that names a kit path is refused when it runs a writing tool (sed -i, tee, cp, mv, rm, ln, dd, truncate, install, touch) or has any redirect except to `/dev/null`, a file descriptor or the temp dir. Redirect targets are read the way a shell splits words, so quotes, `\ `, variables and `..` don't hide a kit path. `grep <kit path> 2>/dev/null` passes. The refusal now names what triggered it.

## 0.1.0 (2026-12-14) — Initial public release

- **Harness-neutral core:** Stamped verification gate (`scripts/gate.sh`), RFC 2104 HMAC-SHA256 tree stamps (`.githooks/pre-commit`, `pre-merge-commit`), attribution/suppression/review-validity enforcement (`.githooks/commit-msg`), offline read-only Docker sandbox (`scripts/box.sh`), localhost-only Playwright web checks (`scripts/web.sh`), Android/iOS device runner (`scripts/device.sh`, `scripts/adb.sh`), single-file stdlib CLI (`scripts/factory.py`), `AGENTS.md` adapter generator, and base-branch-pinned GitHub Actions CI (`.github/workflows/factory-gate.yml`).
- **Verification & security:** Fail-first invariant checks (`--red`), acceptance test proof, escape-hatch & scanner-suppression blocking, `Owns:` file-scope enforcement, per-user signed `trust` lock, live API abuse probes, and clean client handover (`factory.py export`).
- **Claude Code adapter & UI mods:** 9 specialized subagent roles (builder, fresh-context reviewer, security reviewer, UI reviewer, web/device testers, advisor, researcher, blind challenger), `/factory-*` skills, fail-closed agent guard hooks, and optional `question-timeout` and `next-step` UI mods.
- **Self-tested:** Full cross-platform `scripts/selftest.sh` suite and mod unit tests.
