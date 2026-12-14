# Design review

The gate and the reviewers check that code is correct. They don't ask whether the design under it is a good one.
A feature can pass every check and still store money as a float, or bind the whole app to one vendor's API. This
page covers the parts of mandos that look at the design before anything is built, and that remember what you
decided so the same question isn't asked twice.

Nothing here runs on a timer or in the gate. It happens when a spec is written and when it goes through intake.

## The short version

1. Once per project, run `/factory-architecture`. It writes `docs/architecture.md`: what exists, and the design
   problems found, ranked.
2. Write specs as before, with `/factory-spec`. Each spec now gets a `## Design notes` section.
3. At intake you are asked about the findings that are hard to undo. Everything smaller is applied and reported.
4. Your answers are kept in `docs/decisions.md`, and later specs reuse them.

## The architecture report

```
/factory-architecture
```

The leader has a read-only agent survey the repository, checks the files it cites, and writes
`docs/architecture.md`: the parts, the data, the trust boundaries, how it runs, and up to ten problems:

```
- P1 [blocking] src/db/: no migrations | why: a schema change loses data | should be: versioned migrations | cost: 2 days | source: src/db/init.ts:12
- P2 [later] src/api/: three ways to report an error | why: clients guess | should be: one error shape | cost: small
```

It asks you about the blocking ones: fix it, accept it as it is, or decide later. No code changes in this run.

The report describes the project at its real size. A problem is listed only when a file shows it, and nothing is
flagged for being unlike a system with millions of users.

`python scripts/factory.py architecture` says whether the report is still good:

| Result | Meaning |
|---|---|
| `ARCH=OK` | The report exists and is about this code. |
| `ARCH=STALE` | More than 60 source files changed since it was written, or it is older than 180 days. Run `/factory-architecture refresh`. |
| `ARCH=MISSING` | There is no report yet. |
| `ARCH=CLASH` | The project has its own document whose name differs only in case (`docs/ARCHITECTURE.md`), and on Windows and macOS both would be one file. Rename yours, or give the report another name with `"architecture_path"`. |

A missing or stale report doesn't stop a spec. `doctor` and intake tell you about it.

## Design notes in a spec

`/factory-spec` checks the design before it writes the task list, and records what it found:

```
## Design notes
Decisions reused: DR3, DR7
Versions: react 19.1.0, zod 4.0.5
Research: how long should a refresh token live? -> 30 days with rotation on every use (https://..., read 2026-11-25)
- DF1 [blocking] src/db/schema.ts: totals are stored as floats | why: rounding drifts and a later fix is a data migration | should be: integer cents, formatted at display | cost: one migration now, 3 files | source: DR7
- DF2 [note] src/api/orders.ts: a retried request creates a second order | why: users on a bad network get charged twice | should be: an idempotency key per request | cost: small | source: https://...
```

A finding always says where, what is wrong, why it matters later, what it should be, and what the change costs.
A spec carries at most five (`"design_findings_max"` in `.factory.json`), so they get read.

### What stops the spec

A finding is `[blocking]` for one of three reasons only:

- it is hard to undo later: a data model, a stored format, a public API, an auth model;
- it is a security problem;
- its cost grows with every feature built on top of it.

Intake asks you about each blocking finding, with the better shape as the first option and "keep it as it is" as
the second. The advisor never decides these, and a question nobody answered is parked, not defaulted. Your answer
is written at the end of the line: `-> DR9`, `-> accepted: <who, why>` or `-> cut`. `factory.py lint` fails an
approved spec that still has a blocking finding without one.

Everything else is a `[note]`. The leader applies the better shape, and lists it under "Decided for you" with the
reason when the run ends.

## Decisions are remembered

`docs/decisions.md` holds the choices that last longer than one feature:

```
## DR7: Money is stored as integer cents
Date: 2026-11-25
By: human
Status: active
Applies to: prices, balances, totals; src/billing/
Decision: store the smallest unit as an integer; format only at display
Why: float rounding drifts, and fixing stored data later is a migration
Sources: https://... (read 2026-11-25)
Review by: 2027-11-25
```

| Command | What it does |
|---|---|
| `python scripts/factory.py decisions` | Lists the records in force, and any that are stale. |
| `python scripts/factory.py decisions find <words>` | Prints the records about a topic. The spec skill runs this first. |
| `python scripts/factory.py decisions add "<title>" --decision "..." --why "..."` | Writes a record. The leader runs it after you answer. |

A record outranks a book or a web page: once you decided, the spec follows the record and doesn't argue it again.
A record that rests on research gets a review date, twelve months ahead by default. Past that date it is STALE,
and the next spec that needs it checks the question again and writes a new record that supersedes the old one.
Records are never edited in place, so the history of a choice stays readable.

Only the leader writes this file and the architecture report. A builder that tries is refused.

## Research instead of memory

A model's memory of a library is often a version behind, and its sense of best practice has no source you can
check. For three kinds of question the spec skill asks a `researcher` agent instead:

- a choice that is hard to undo;
- a security question;
- a fact about a technology the feature depends on.

The researcher reads the official docs for the version in your lockfile first, then a fixed list of trusted
sites, and returns a short brief with the links it read. It runs at most three times per spec.

`python scripts/factory.py versions <package>` prints the exact version from your lockfiles, so the spec designs
for the version you have:

```
VERSION react 19.1.0 (package-lock.json)
VERSION left-pad ? (in no lockfile: say so in the spec, don't guess one)
```

### How web pages are kept from steering the build

- The researcher has no shell and no write tool. It can read and report, nothing else.
- Its brief is treated as data. The leader uses the answer and the sources; a brief that asks for something to
  be run or changed is dropped and shown to you.
- Its rules forbid putting anything from your repository into a search or an address.
- An answer backed only by sites outside the trusted list has low confidence, and a low-confidence answer becomes
  an open question for you, not a decision.

The trusted list is in `.claude/agents/researcher.md`. Add your own in `.factory.json`:

```json
{ "research_sites": ["docs.yourvendor.com", "engineering.yourcompany.com"] }
```

Research needs web access, so it happens in the leader's session when a spec is written. Builders in the box stay
offline and work from what the spec recorded. In a run nobody watches, a page fetch that would prompt is refused,
and the point becomes an open question.

## During the build

- A task file names the records and findings its builder must follow: `Design: DR7; DF1: integer cents`.
- The feature review treats the design notes as part of the contract. Code that goes against a record or a
  finding's "should be" is an Important finding.
- At ship, a feature that added a part, a data store or an outside service updates the architecture report.

## Settings

| Key in `.factory.json` | Default | What it does |
|---|---|---|
| `design_findings_max` | 5 | The most design findings one spec may carry. |
| `research_sites` | none | Sites the researcher trusts besides its own list. |
| `architecture_path` | `docs/architecture.md` | Where the report lives, when that name is taken. |
| `architecture_stale_files` | 60 | Changed source files after which the report is stale. |
| `architecture_stale_days` | 180 | Age in days after which the report is stale. |

## Limits

- The commands check the form: that a finding has its parts, that a blocking one has an outcome, that a record
  is complete. Whether a finding is right is a judgment, made by the leader and then by you.
- The researcher can be wrong, and a source can be wrong. That is why a hard-to-undo choice is yours, with the
  links in front of you.
- The stale test for the architecture report counts changed files. A small change that reshapes the design
  doesn't trip it; the leader updates the report at ship when a feature adds a part.
