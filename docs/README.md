# Mandos docs

Pages about one topic each. The full guide to how the kit works is [`docs/guide.md`](guide.md).

| Page | What it covers |
|---|---|
| [Questions and the question timeout](questions.md) | How the leader asks you things, what happens when you don't answer, the `question-timeout` mod, and how to change the wait |
| [Runs nobody watches](unattended.md) | The three ways a run can stop and wait for a person, auto mode, the start line for an unattended run, the leader's stop check, and what you find when you are back |
| [The next-step buttons](next-step.md) | The `next-step` mod: buttons above the prompt box for the next step of a build, where they come from, and what a press does |
| [Design review](design-review.md) | The architecture report, design notes in a spec, which findings stop a build, the decisions file, research from official docs, and the settings |
| [A leader that disagrees](independence.md) | The topics the leader stays critical on, the challenger agent, what happens when you overrule it, quick fixes and their debt, kit notes, the tidy command, and how to test the challenger |
| [Outside folders, read-only](outside-folders.md) | Data outside the repository that agents read and never write: the `.factory.json` names, each machine's paths, how a session gets read access, the deny rule that blocks writes, the box mount, and tests that skip without the data |
| [Checks on the checks](verification.md) | Invariants and the tests behind them, the fail-first run, the invariants ledger, model checks, reviews tied to the code they read, review checks, reviewer evals, and observe mode |
| [Cross-harness portability](harnesses.md) | Running mandos core with Codex, Gemini CLI, Cursor, or any generic harness: core vs. Claude adapter split, `AGENTS.md` generator, abstract model tiers, and pluggable session logs |
