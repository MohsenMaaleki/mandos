# DEPENDENCY check: runs when a manifest or lockfile changed (and on every --full run and in CI), with network, after the install.
# One line, exit non-zero on a known vulnerability. Per stack: pnpm audit --prod --audit-level=high | npm audit --omit=dev --audit-level=high |
# pip-audit -r requirements.txt --strict | cargo audit | govulncheck ./... | osv-scanner scan source -r . (any ecosystem).
pnpm audit --prod --audit-level=high
