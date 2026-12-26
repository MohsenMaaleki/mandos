# Contributing to Mandos

Thank you for helping improve **mandos**.

## Core invariants

Every pull request must keep these guarantees green in CI (`.github/workflows/ci.yml`):

1. **Zero external Python dependencies:** `kit/scripts/factory.py` uses Python 3.9+ stdlib only (no third-party packages).
2. **Portable POSIX shell patterns:** Never use `\s` in `kit/scripts/gate.sh`, `kit/.githooks/commit-msg`, or `kit/.github/workflows/factory-gate.yml` (BSD `grep` on macOS treats `\s` as literal `s`; use `[[:space:]]` instead). Keep all shell scripts and git hooks LF-only (`\n`).
3. **Strict YAML frontmatter:** Every `kit/.claude/skills/*/SKILL.md` and `kit/.claude/agents/*.md` frontmatter block must parse cleanly under strict YAML (`yaml.safe_load`) — quote any `description:` containing `: ` or backticks.
4. **Prompt & context budgets:**
   - `kit/CLAUDE.factory.md`: exactly **8 lines**
   - `kit/.factory/leader.md`: **<= 28 lines**
   - `kit/REVIEW.md`: **< 40 lines**
5. **Manifest & self-tests:** Whenever any file under `kit/` or `mods/` changes, regenerate and check the manifest and run the full self-test suite:
   ```bash
   python3 -I -B kit/scripts/factory.py manifest
   python3 -I -B kit/scripts/factory.py manifest --check
   bash kit/scripts/selftest.sh
   ```
6. **Clean commits:** No AI attribution trailers (`Co-Authored-By`, `Generated with ...`), no secrets (`gitleaks`), and no private repository names, personal emails, or internal IP addresses.
