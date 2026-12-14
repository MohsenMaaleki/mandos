# PER-TASK fast gate (target <=45s). One line of `&&`-joined commands; the first non-comment line is used.
# Examples: Node/Expo (below); Python: gitleaks protect --staged --redact --no-banner && ruff check . && mypy . && pytest -v -x -n auto -m "not slow and not gpu"
# Put slow/full-suite runs in scripts/gate.full.cmd — `gate.sh --full` automatically deduplicates overlapping test runners (or add `# standalone` to gate.full.cmd).
# Test runners must print test names (jest --verbose, pytest -v, vitest --reporter=verbose): the gate checks that every test a task names ran.
# Jest: cap workers (--maxWorkers=4 locally; CI caps >2 to --maxWorkers=2 to avoid runner OOM).
# Dependency audits go in scripts/gate.deps.cmd. With a box (.factory.json "box"), gitleaks/semgrep run here and everything else inside the box.
gitleaks protect --staged --redact --no-banner && pnpm lint && pnpm exec tsc --noEmit && pnpm test -- --watchAll=false --verbose --maxWorkers=4
