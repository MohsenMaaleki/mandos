# Mandos docs

Pages about one topic each. The full guide to how the kit works is [`docs/guide.md`](guide.md).

| Page | What it covers |
|---|---|
| [Cross-harness portability & Antigravity (`agy`)](harnesses.md) | Running mandos with Antigravity (`agy` CLI / IDE), side-by-side dual-harness repos (Claude Code + `agy`), `.agents/hooks.json` protojson hooks, Codex, Gemini CLI, Cursor, 3-tier adoption, and abstract model tiers |
| [Checks on the checks](verification.md) | Invariants and fail-first `--red`, the invariants ledger, TLA+ model checks, the lean review loop (`review-pack` blast-radius callers, `CARRY.md`, `review-waive`, `review-record`), shadow `--observe` checks, reviewer evals, and gate observe mode |
| [Design review](design-review.md) | The architecture report (`/factory-architecture`), design notes in a spec, which findings stop a build, `docs/decisions.md`, research from official docs, and settings |
| [A leader that disagrees](independence.md) | The topics the leader stays critical on, the blind challenger agent, what happens when you overrule it, quick fixes and their debt, kit notes, `tidy`, and testing the challenger |
| [Questions and the question timeout](questions.md) | How the leader asks you things in one batch, what happens when you don't answer, the `question-timeout` mod, and how to change the wait |
| [Runs nobody watches](unattended.md) | The three ways an overnight `/factory-auto` run can stop and wait for a person, auto mode, the unattended start line, the leader's stop check, and what you find when you are back |
| [Outside folders, read-only](outside-folders.md) | Data outside the repository that agents read and never write: `.factory.json` names, machine-local paths, `dirs --launch [--agy]`, write-blocking deny rules, read-only box mounts, and `dirs copy-in` |
| [The next-step buttons](next-step.md) | The optional `next-step` mod for Claude Code: prompt-filling buttons above the input box, `Freeze:` safety, where suggestions come from, and troubleshooting |
