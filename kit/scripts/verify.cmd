# REAL-USER verification at ship (optional, for web/CLI/pipeline repos without a mobile device).
# One line of `&&`-joined commands; the first non-comment line is used by `python scripts/factory.py verify <feature>`.
# Proof artifacts may be written to `$FACTORY_VERIFY_DIR` (`.tasks/verify/<feature>/`).
# Examples:
#   Web (Playwright): npx playwright test --project=smoke
#   Python pipeline:  python scripts/verify_pipeline.py --out "$FACTORY_VERIFY_DIR"
# Runs inside the box when `.factory.json` sets `"box"` (set `"verify_host": true` in `.factory.json` only if it needs the host).
