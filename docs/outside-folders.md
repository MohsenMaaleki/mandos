# Outside folders, read-only

Some projects need data that doesn't belong in the repository: model weights, test video, a large dataset, often
on another drive. The agents must be able to read it and must never change it. This page shows how the kit sets
that up.

## Names in the repo, paths per machine

The repository says which folders the project needs and what each holds. `.factory.json` is committed, so every
checkout knows:

```json
"read_only_dirs": { "models": "model weights", "video": "test video" }
```

Where each folder is depends on the machine, so the paths live in `.factory.local.json`, which git never sees.
You don't write it yourself. When `python scripts/factory.py doctor` reports a name with no path, the leader asks
you for it and runs:

```
python scripts/factory.py dirs set models "D:\models"          # Windows
python scripts/factory.py dirs set models "/data/models"       # macOS, Linux
```

That command needs your yes (one prompt). It writes the path, adds a rule that blocks writes to the folder, and
keeps both local files out of git through `.git/info/exclude`. `dirs` lists the state, `dirs unset <name>` removes a
path, and `dirs sync` writes the rules again (a new worktree needs that; the launcher runs it).

## Reading

Claude Code lets a session read a folder outside the repository only when that folder is one of its working
directories. Start sessions that need the data with an `--add-dir` for each folder:

```
python scripts/factory.py dirs --launch                                          # starts claude (or agy when "harness": "agy")
python scripts/factory.py dirs --launch --agy                                    # explicitly starts Antigravity `agy` CLI
python scripts/factory.py dirs --launch --settings .claude/unattended.json       # a Claude run nobody watches
```

`dirs --launch` passes each path to `claude` as one real argument, so it works the same in bash, Git Bash, zsh and
PowerShell, also for paths with spaces. Don't write `claude $(python scripts/factory.py dirs --args)`: in bash the
quotes become part of the path and a space splits it, and zsh doesn't split at all. A script that needs the words
takes them NUL-delimited: `python scripts/factory.py dirs --args0 | xargs -0 <program>`. `scripts/launch-leader.sh`
adds the folders by itself. Two things that look like they should work and don't:

- An allow rule such as `Read(//d/models/**)` doesn't open a folder outside the working directories.
- `additionalDirectories` in the repository's own settings counts only after the folder is trusted.

## Writing

A folder added with `--add-dir` is writable like the repository; in `acceptEdits` mode Claude writes there without
asking. The rule `dirs set` writes, `Edit(//d/models/**)` in `.claude/settings.local.json`, is what makes it
read-only for Claude's file tools. The spelling matters: Claude Code matches Windows paths as
`//<drive letter in lower case>/...`, and a rule written as `//D:/models/**` never matches. Shell commands are
covered separately: the guard refuses an agent's shell write outside the repository. When you genuinely need to
copy one built artifact or fixture from the repository into a mapped folder, use the human-gated command
`python scripts/factory.py dirs copy-in <name> <src> [<dest-rel>] [--overwrite]` (prompts once for approval).

## Tests

The gate gives the tests each folder as `FACTORY_DIR_<NAME>` (`FACTORY_DIR_MODELS`). In the box the folder is
mounted read-only at `/ro/<name>`, so even code that tries can't write there. A test that needs a folder reads that
variable, never a path written into the code, and skips with a reason when it's unset. On CI, or a machine without
the folder, those tests skip, and the gate says so on its result line: `GATE=PASS ... missing_dirs=video`. A pass
with `missing_dirs` didn't run the tests that need that data.

## What doctor checks

| Line | Meaning |
|---|---|
| WARN, no path on this machine | a name in `.factory.json` with no path here: the leader asks you for one |
| FAIL, mapped but not on disk | the folder moved or the drive isn't connected |
| FAIL, no write block | the deny rule is missing: `python scripts/factory.py dirs sync` |
| FAIL, would be committed | a local file is not ignored by git |
| FAIL, unusable path | a quote, shell character, trailing separator or whole drive in a path that was edited by hand |

The `Edit(//...)` deny rule written by `dirs set` in `.claude/settings.local.json` is automatically exempted from
the trust hash so mapping a read-only folder does not trigger `TRUST=CHANGED` churn (broad or risky rules in
`.claude/settings.local.json` still require `trust ok`).
