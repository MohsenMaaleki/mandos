# Changelog

All notable changes to **mandos** are documented here. Versions follow [Semantic Versioning](https://semver.org/).

## 0.1.0 (2026-12-14) — Initial public release

- **Harness-neutral core:** Stamped verification gate (`scripts/gate.sh`), RFC 2104 HMAC-SHA256 tree stamps (`.githooks/pre-commit`, `pre-merge-commit`), attribution/suppression/review-validity enforcement (`.githooks/commit-msg`), offline read-only Docker sandbox (`scripts/box.sh`), localhost-only Playwright web checks (`scripts/web.sh`), Android/iOS device runner (`scripts/device.sh`, `scripts/adb.sh`), single-file stdlib CLI (`scripts/factory.py`), `AGENTS.md` adapter generator, and base-branch-pinned GitHub Actions CI (`.github/workflows/factory-gate.yml`).
- **Verification & security:** Fail-first invariant checks (`--red`), acceptance test proof, escape-hatch & scanner-suppression blocking, `Owns:` file-scope enforcement, per-user signed `trust` lock, live API abuse probes, and clean client handover (`factory.py export`).
- **Claude Code adapter & UI mods:** 9 specialized subagent roles (builder, fresh-context reviewer, security reviewer, UI reviewer, web/device testers, advisor, researcher, blind challenger), `/factory-*` skills, fail-closed agent guard hooks, and optional `question-timeout` and `next-step` UI mods.
- **Self-tested:** Full cross-platform `scripts/selftest.sh` suite and mod unit tests.
