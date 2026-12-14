# REVIEW.md: what reviewers check in this repo

Every reviewer reads this before the diff. Keep it under 40 lines. When a bug escapes review, the leader adds
the line that would have caught it. (This file is part of the kit: an export leaves it out.)

## What "broken" means here
- <a screen that loses the user's data on rotate, background or restart>
- <an API route or backend function without an auth check on the object it touches>
- <anything that sends personal data to a third party not named in the spec>

## Important (blocking)
- A correctness bug with a concrete failing scenario, or a security issue with an attack path.
- An acceptance point the code doesn't meet, or a test that doesn't test its claim.
- An unguarded one-way door (hard delete, outbound email/blast, billing charge, or public publish without its guard and test).
- An edit outside the task's `Owns`.
- A new static test asserting exact CSS rules, pixel sizes, flex values, DOM card order or banning self-hosted fonts:
  static tests verify security/behavior contracts (CSP, no external URLs, no `innerHTML`, API schemas, state logic) only.

## Not worth a finding
- Style, naming and formatting (the linter owns them); "consider" refactors; speculative performance.
- Generated or vendored files: <paths>

## Limits
- At most 3 Nits per review, all non-blocking. Every finding cites `file:line` and a reason someone can check.
- Problems the diff didn't introduce are Pre-existing (non-blocking).
