# Security

If you find a security problem in mandos (for example a way for an agent to get past the guard hook, the gate or
the box), please report it privately: open a
[private vulnerability report](https://github.com/MohsenMaaleki/mandos/security/advisories/new) instead of a public
issue. Say which version you use (`.factory/kit.json`), your system, and the steps or the command that shows it.

## Supported versions

| Version | Security fixes |
|---|---|
| latest `0.3.x` | yes |
| anything older | no: update with `python scripts/factory.py upgrade "<path to mandos>/kit" --apply` |

## What to expect

This is a one-person project. You get a first answer within 7 days, and an assessment with a plan within 14. A
confirmed problem is fixed in a new release and named in its notes, with credit if you want it. Please give the fix
up to 90 days before you publish details.

## What counts

The walls are the signed gate stamp and the git hooks, the box, and CI; a way past one of those is a vulnerability.
The guard hooks (`scripts/hook.sh` in Claude Code and `.agents/hooks.json` in Antigravity `agy`) read command text and
are fast-feedback filters, not walls: a bypass is worth reporting and gets fixed, but the limits listed in
[docs/guide.md](docs/guide.md) ("Known limits of this model") are known.
