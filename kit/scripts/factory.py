#!/usr/bin/env python3
"""The factory's one Python file: task-graph state, spec lint, and the Claude Code hooks. Stdlib, 3.9+.

  python factory.py status | ready | next [--json]   task graph: done / ready / waiting / blocked
  python factory.py graph <spec.md>                  parse a spec's ## Task graph table
  python factory.py lint <spec.md> [--json]          SPEC=OK|WARN|FAIL (exit 1 on FAIL)
  python factory.py hook <guard|subagent_stop|session_state|stop|permission_denied>   (called by hook.sh; JSON on stdin)
  python factory.py doctor                           DOCTOR=PASS|WARN|FAIL: kit files, Claude Code version, hooks, tools
  python factory.py upgrade <new-kit-dir> [--apply] [--gate-only | --core-only | --tier <gate|core|full>] [--harness <name>]
                                                     update unchanged kit files; locally changed ones get <file>.new
  python factory.py adapter [<harness>] [--write] [--hooks]
                                                     render or write AGENTS.md + portable .agents/skills/ (+ optional .agents/hooks.json; claude|agy|codex|opencode|gemini|cursor|generic)
  python factory.py check-owns <ID>                  OWNS=OK|FAIL: verify dirty files match .tasks/<ID>.md Owns (used by gate.sh)
  python factory.py check-commit <msg-file>          verify review validity for a commit message carrying a task ID (used by commit-msg hook)
  python factory.py log-session --role <r> --in <n> --out <n> [--task <ID>] [--model <m>] [--wall <sec>] [--fix]
                                                     append a harness-neutral session record to .tasks/sessions.jsonl for `report`
  python factory.py export <dir> [--mode history|snapshot|squash] [--branch <b>] [--test "<cmd>"]
                                                     the client's copy: kit files and task IDs removed, then a leak check
  python factory.py report [--since <date|base>] [--until <date>] [--project-dir <dir>]... [--out <file>]
                                                     tokens, requests and minutes per role and task, from session transcripts
  python factory.py manifest [--check] [--set-version <v>]   (kit folder only) write/verify .factory/kit.json
  python factory.py take <ID> <worktree>             bring a worktree builder's gated change into this checkout
  python factory.py branch <feature> [--stack] [--force] | --check [<feature>]
                                                     on the main line (or any branch with --stack): switch to feat/<feature>. A new
                                                     branch waits while "max_stacked_prs" / "max_open_reality" are reached
  python factory.py baseline <ID>                    .tasks/<ID>.baseline: the files already changed before the builder starts
  python factory.py review-pack <ID|feature> [--base <sha>] [--force]   .tasks/<name>.pack.md: risk-ranked files, contract,
                                                     tests; refused (REVIEW=CAP_REACHED) after "max_review_rounds" CHANGES rounds
  python factory.py findings [add "<sev> <where> - <what> | source: ..."]   .factory/findings.md: open items block ship
  python factory.py skills [--accept]                 the security-reviewer's skills: vetted versions in .factory/skills.json
  python factory.py trust [--accept]                  the repo's own instruction, settings, hook and command files, approved by you (.factory/trust.json,
                                                     signed with your key outside the repo: a clone's own lock never approves itself)
  python factory.py backlog                          what to build next: unbuilt specs, open TODO and REALITY items
  python factory.py commit-protected "<msg>" [--from <dir|file>] --files a,b
                                                     apply optional staged files from .tasks/, then commit protected files after one human yes
  python factory.py merge-full-cmd "<gate>" "<full>" (gate.sh --full) combine gate.cmd + gate.full.cmd without running duplicate test suites
  python factory.py map                              MAP=OK|STALE|MISSING|NONE: is every screen file in docs/feature-map.md?
  python factory.py decisions [find <words> | add "<title>" --decision .. --why .. [--applies ..] [--by human|advisor|leader] [--said ..] [--told ..] [--adds ..] [--sources ..] [--review-months N] [--supersedes DR<n>]]
                                                     docs/decisions.md: the project's durable choices and what research found; a spec reuses them
  python factory.py kit-notes [add "<what>" [--kind ..] [--task <ID>] [--idea ".."] | done K<n> "<how>" | drop K<n> "<why>"]
                                                     docs/kit-notes.md: what the kit itself got wrong, for the human to read at the end of a feature
  python factory.py denials [--clear]                list or safely clear .tasks/denials.md (auto-mode refusal log)
  python factory.py telemetry [--since <date|base>] [--until <date>] [--feature <slug|active>] [--last <Nd|Nh|N>] [--json] [--clear]
                                                     bottlenecks & kit friction from .tasks/telemetry.jsonl (gates, box, hooks, web, reviews)
  python factory.py tidy [--apply]                   clear what is settled: superseded decisions, closed kit notes, fixed architecture problems, old bulk in .tasks/
  python factory.py challenge-eval [score]           does the challenger object to known flaws and stay quiet on sound proposals?
  python factory.py architecture                     ARCH=OK|STALE|MISSING|CLASH: is docs/architecture.md (or architecture_path) there and current?
  python factory.py versions [<package> ...]         the exact version of a package from the lockfiles (a spec designs for that one)
  python factory.py review-stats                     reviewer noise: contested/waived findings and historical .verify.md records
  python factory.py review-eval [add <base>..<head> "<file> - <what>" ["<found by>"] | add-clean <base>..<head> "<why it has no bug>" | list | score <E#>]
                                                     reviewer evals (docs/review-evals.md): missed bugs, and clean changes the reviewer must not flag
  python factory.py review-status <ID|feature>       REVIEW=VALID|CHANGES|VOID|NONE: does an approved review cover the current code?
  python factory.py review-waive <ID|feature> [--kind review|sec|ui] --why "<reason>"
                                                     waive an open false-alarm CHANGES review with a logged code rationale
  python factory.py review-record <.tasks/name.{review,sec,ui}.md>
                                                     record a review file's verdict into .tasks/reviews.log (for non-Claude harnesses)
  python factory.py carry [list [--all] | add "<file:line - fix>" [--from <ID>] | done <C#> [--in <ID>] | drop <C#> --why "<reason>"]
                                                     .tasks/CARRY.md: non-blocking review items folded into the next task or pre-ship sweep
  python factory.py second-opinion <name> [--base <sha>]  run optional .factory.json "second_opinion_cmd" on .tasks/<name>.pack.md + diff; refused while `trust` is not OK
  python factory.py verify <name>                    run optional .factory.json "verify_cmd" (or the first line of scripts/verify.cmd) real-user
                                                     verification (proof -> .tasks/verify/); refused while `trust` is not OK
  python factory.py checks [add "<trigger regex>" "<what to verify>" "<sighting 1>" ["<sighting 2>"] [--paths <regex>] [--observe] | promote <C#>]
                                                     .factory/checks.md: review rules that reach a reviewer only when the diff triggers them
  python factory.py invariants <spec.md> [--task <ID>] | record <feature> | status
                                                     does each `## Invariants` test draw generated inputs (or count its cases)? the ledger docs/invariants.md
  python factory.py cost-trend                       one row per shipped feature from its .cost.md: minutes and output per task over time
  python factory.py models [--preset <name>] [--harness <name>]   the model each role runs on ("models_preset" + "models" in .factory.json)
  python factory.py dirs [--env | --args | --args0 | --launch [--agy] [<args>...] | set <name> "<path>" | unset <name> | sync | copy-in <name> <src> [<dest>] [--overwrite]]
                                                     outside folders the project reads ("read_only_dirs"): this machine's paths, their write block,
                                                     and `--launch`: start `claude` (or `agy`) with an --add-dir for each (works in bash, Git Bash, zsh, PowerShell)
  python factory.py probe-approve .tasks/probe/<name>.mjs|.js|.py   the human's yes for one remote probe script against "probe_url"
  python factory.py evidence <feature>               .tasks/evidence/<feature>/index.html: device results, screenshots, recordings, state diagram

Design rule for the hooks: they catch ACCIDENTS (a builder committing, editing the gate or hooks, claiming
GATE=PASS without a passing gate, touching files outside its task). They are not a security boundary: they depend
on Claude Code's hook payload. `guard` fails closed for agents (no Python, a crash, a timeout or input it can't read
refuses the agent's call); the leader's own calls and every other hook fail open. The guarantees live in stable layers: scripts/gate.sh
(protected files, suppressions, attempt budget, stamp), .githooks/pre-commit (re-runs the gate on any
unstamped tree) and CI (the same gate on every PR). A repo is a factory repo iff .factory.json exists.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the repo when run without -I

ID_RE = re.compile(r"\b((?:T\d{2,}|[A-Za-z][A-Za-z0-9]*-\d+))\b")
TASK_COMMIT_RE = re.compile(r"^(?:[a-z]+(?:\([^)]*\))?!?:\s*)?(T\d{2,}|[A-Za-z][A-Za-z0-9]*-\d+)\b")
ROW_RE = re.compile(r"^\s*\|?\s*((?:T\d{2,}|[A-Za-z][A-Za-z0-9]*-\d+))\s*\|")
# A task, feature or proof name that becomes part of a path under .tasks/: never `.`, `..`, a slash or a backslash
NAME_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]*$")
RESERVED_TASK_IDS = {"adhoc", "precommit", "premerge", "init"}
_NON_TASK_MDS = {"AUTOPILOT", "STATE", "DECISIONS", "REALITY", "TODO", "LAUNCH", "CARRY", "ADHOC", "PRECOMMIT", "PREMERGE", "INIT"}


def is_task_id(root, tid):
    """True when `tid` names a real task: matches `T01` / `FIX-01`, or has `.tasks/<tid>.md` on disk (and is not a spec slug or reserved gate ID)."""
    s = str(tid or "").strip()
    if not NAME_OK.match(s) or s.lower() in RESERVED_TASK_IDS or s.upper() in _NON_TASK_MDS:
        return False
    if re.fullmatch(r"T\d{2,}[A-Za-z0-9]*|[A-Za-z][A-Za-z0-9]*-\d+[A-Za-z0-9]*", s):
        return True
    if root is not None:
        tf = Path(root) / ".tasks" / f"{s}.md"
        sf = Path(root) / "docs" / "specs" / f"{s}.md"
        return tf.is_file() and not sf.is_file()
    return False


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def section(text, name):
    m = re.search(r"^##\s+" + re.escape(name) + r"\b[^\n]*$(.*?)(?=^##\s+|\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def git(root, *args, env=None):
    try:
        r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, timeout=20, env=env)
        return r.returncode, r.stdout.decode("utf-8", "replace")
    except Exception:
        return 1, ""


def find_root(cwd):
    try:
        d = Path(cwd or os.getcwd()).resolve()
    except Exception:
        return None
    for cand in [d, *d.parents]:
        if (cand / ".factory.json").is_file():
            return cand
    return None


def guard_root(cwd):
    """The root the guard judges a call by: the outermost folder with .factory.json, or a folder inside it that is that
    repository's own worktree. A .factory.json in a sub-folder doesn't make that folder a root, with or without a .git."""
    try:
        d = Path(cwd).resolve()
    except Exception:
        return None
    cands = [c for c in [d, *d.parents] if (c / ".factory.json").is_file()]
    for i, c in enumerate(cands[:-1]):
        # a folder inside another root counts only as that repository's own worktree: its .git is a file that points into
        # the outer .git/worktrees/. A folder somebody ran `git init` in, or copied a config into, is not a root.
        g = c / ".git"
        try:
            m = re.match(r"gitdir:\s*(.+)", g.read_text(encoding="utf-8", errors="replace").strip()) if g.is_file() else None
            target = (c / m.group(1).strip()).resolve() if m else None
        except Exception:
            target = None
        if target and any(target.parent == (o / ".git" / "worktrees").resolve() for o in cands[i + 1:]):
            return c
    return cands[-1] if cands else None


# ------------------------------------------------------------------ task graph

def parse_graph(spec_text):
    tasks = []
    for line in (section(spec_text, "Task graph") or spec_text).splitlines():
        if not ROW_RE.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5:
            tasks.append({"id": cells[0], "title": cells[1], "deps": ID_RE.findall(cells[2]), "upstream": "upstream" in cells[2].lower(), "tier": cells[3], "sec": cells[4],
                          "owns": cells[5] if len(cells) > 5 else "", "reality": cells[6] if len(cells) > 6 else "", "cells": len(cells)})
    return tasks


def state_feature(root):
    """(slug, spec_rel, branch) from `.tasks/STATE.md`, tolerating both `Feature: docs/specs/<f>.md` and
    `Feature: <f>   Spec: docs/specs/<f>.md   Branch: feat/<f>` layouts."""
    sp = root / ".tasks" / "STATE.md"
    if not sp.is_file():
        return "", "", ""
    text = read(sp)
    spec_rel = ""
    sm = re.search(r"(?:^|[ \t])Spec:\s*`?([^\s`()]+?\.md)`?", text, re.M)
    if sm:
        cand = norm(sm.group(1))
        if ".." not in cand and not os.path.isabs(cand):
            spec_rel = cand
    slug = ""
    fm = re.search(r"^Feature:\s*`?([^\s`]+)`?", text, re.M)
    if fm:
        raw = fm.group(1).strip().rstrip(",;")
        if raw and raw.lower() not in ("-", "none", "n/a"):
            if raw.endswith(".md"):
                cand = norm(raw)
                if not spec_rel and ".." not in cand and not os.path.isabs(cand):
                    spec_rel = cand
                slug = cand.rsplit("/", 1)[-1][:-3]
            else:
                slug = raw.rsplit("/", 1)[-1]
    if spec_rel and not slug:
        slug = spec_rel.rsplit("/", 1)[-1][:-3]
    if slug and not spec_rel:
        guess = f"docs/specs/{slug}.md"
        if (root / guess).is_file():
            spec_rel = guess
    bm = re.search(r"(?:^|[ \t])Branch:\s*`?([^\s`()]+)`?", text, re.M)
    branch = bm.group(1).strip().rstrip(",;") if bm else ""
    if branch.lower() in ("-", "none", "n/a"):
        branch = ""
    return slug, spec_rel, branch


def active_spec(root):
    _, spec_rel, _ = state_feature(root)
    if spec_rel and (root / spec_rel).is_file():
        return root / spec_rel
    d = root / "docs" / "specs"
    specs = [p for p in d.glob("*.md") if not p.name.startswith("_")] if d.is_dir() else []
    pool = [p for p in specs if re.search(r"^Status:\s*approved", read(p), re.M)] or specs
    return max(pool, key=lambda p: p.stat().st_mtime) if pool else None


def status(root):
    spec = active_spec(root)
    tasks, base = {}, None
    if spec:
        tasks = {t["id"]: t for t in parse_graph(read(spec))}
        m = re.search(r"\bBASE\s*[:=]\s*([0-9a-fA-F]{7,40})\b", read(spec))
        base = m.group(1) if m else None
    ok = bool(base) and git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")[0] == 0
    log = git(root, "log", "--format=%s", f"{base}..HEAD" if ok else "-n800")[1]
    # a task is done when a commit is its own (`feat(x): T03 ...`, `T03: ...`), not when a subject mentions it (`docs: merge T01..T03`)
    done = {m.group(1) for m in map(TASK_COMMIT_RE.match, log.splitlines()) if m} & set(tasks)
    blocked = set()
    for tid in tasks:  # blocked: a notes file newer than the task file that says NOT RUN / ERROR
        n, t = root / ".tasks" / f"{tid}.notes.md", root / ".tasks" / f"{tid}.md"
        if n.is_file() and n.stat().st_mtime >= (t.stat().st_mtime if t.is_file() else 0) and re.search(r"GATE=(NOT RUN|ERROR)", read(n)[:3000]):
            blocked.add(tid)
    up = (root / ".tasks" / "upstream-files.txt").is_file()  # parallel leader: `deps: upstream` waits until it is removed
    ready = [t for k, t in sorted(tasks.items()) if k not in done | blocked and all(d in done for d in t["deps"])
             and not (up and t.get("upstream"))]
    waiting = [t for k, t in sorted(tasks.items()) if k not in done | blocked and t not in ready]
    rp = root / ".tasks" / "REALITY.md"
    cp = root / ".tasks" / "CARRY.md"
    return {"spec": str(spec.relative_to(root)).replace("\\", "/") if spec else None, "base": base, "tasks": tasks,
            "done": sorted(done), "ready": ready, "waiting": waiting, "blocked": sorted(blocked),
            "reality_open": len(re.findall(r"^\s*-\s*\[ \]", read(rp), re.M)) if rp.is_file() else 0,
            "carry_open": len(re.findall(r"^\s*-\s*\[ \]\s+C\d+\b", read(cp), re.M)) if cp.is_file() else 0,
            "log": git(root, "log", "--oneline", "-n", "8")[1].strip()}


def render_state(root):
    lines = []
    sp = root / ".tasks" / "STATE.md"
    if sp.is_file():
        lines += read(sp).splitlines()[:60]
    dn = root / ".tasks" / "denials.md"
    refused = sum(1 for l in read(dn).splitlines() if l.startswith("- ")) if dn.is_file() else 0
    if refused:
        lines += ["", f"Auto mode refused {refused} call(s) in this repo (.tasks/denials.md, newest last). A step that keeps being "
                      "refused is a question for the human, not something to try another way."]
    st = status(root)
    if st["tasks"]:
        lines += ["", f"Task graph (spec {st['spec']}, BASE {st['base'] or '?'}):",
                  "  done:    " + (", ".join(st["done"]) or "-"),
                  "  ready:   " + (", ".join(f"{t['id']}({t['tier']}/{t['sec']})" for t in st["ready"]) or "-"),
                  "  waiting: " + (", ".join(t["id"] for t in st["waiting"]) or "-"),
                  "  blocked: " + (", ".join(st["blocked"]) or "-"),
                  f"  open reality items: {st['reality_open']}"]
        if st.get("carry_open"):
            lines.append(f"  open carry-forward items: {st['carry_open']} (.tasks/CARRY.md — fold into next task or pre-ship sweep)")
    elif st.get("carry_open"):
        lines += ["", f"Carry-forward queue (.tasks/CARRY.md): {st['carry_open']} open item(s) — run `python scripts/factory.py carry`."]
    if st["log"]:
        lines += ["", "Recent commits:"] + ["  " + l for l in st["log"].splitlines()]
    return "\n".join(lines)


# ------------------------------------------------------------------ spec lint

ABUSE_RE = re.compile(r"^\s*-\s*\**`?((?:T\d{2,}|[A-Za-z][A-Za-z0-9]*-\d+))`?\**\s*\((S[12])\)\**\s*:\s*(.+?)\s*(?:->|→)\s*(.+?)\s*(?:->|→)\s*(.+?)\s*$", re.M)
CITE_RE = re.compile(r"`([\w./\-]+\.\w+)(?::(\d+))?`")


def parse_owns(text, strip_slash=False):
    """Paths from an Owns field (inline comma/semicolon list or multi-line bullets): strips parenthetical notes like
    `config.py (defaults only)` and trailing ` — note` comments while keeping route groups like `app/(tabs)/home.tsx`."""
    cleaned = re.sub(r"[ \t]+\([^()\n]*\)", "", text or "")
    out = []
    for o in re.split(r"[,;\n][ \t]*|[ \t]{2,}", cleaned):
        o = re.sub(r"^(?:[-*+][ \t]+|\d+\.[ \t]+)", "", o.strip())
        o = re.split(r"[ \t]+(?:—|--)[ \t]+", o, maxsplit=1)[0].strip().strip("`").strip()
        if strip_slash:
            o = o.rstrip("/")
        if o and o not in ("-", "—", "(none)", "none"):
            out.append(o)
    return out


def is_protected_own(path, extra=()):
    """True when an Owns entry names a leader-protected path that builders cannot edit."""
    low = re.sub(r"^(?:\./)+", "", re.sub(r"/+", "/", (path or "").replace("\\", "/"))).rstrip("/").lower()
    if not low:
        return False
    if low.rsplit("/", 1)[-1] in STEER_NAMES or ".git" in low.split("/"):
        return True
    for p in PROTECTED + tuple(extra):
        pl = p.lower().rstrip("/")
        if low == pl or (p.endswith("/") and low.startswith(pl + "/")):
            return True
    return False


def lint(path):
    path, fails, warns = Path(path), [], []
    try:
        text = read(path)
    except Exception as e:
        return {"status": "FAIL", "fails": [f"cannot read {path}: {e}"], "warns": [], "tasks": 0, "s2": 0}
    if not re.search(r"^#\s+\S", text, re.M):
        fails.append("missing `# <feature title>`")
    fails += [f"missing section `## {n}`" for n in ("Goal", "Acceptance", "Task graph", "Open questions") if section(text, n) is None]
    tasks = {}
    for t in parse_graph(section(text, "Task graph") or ""):
        if t["cells"] < 7:
            fails.append(f"{t['id']}: task row needs 7 columns (ID | title | deps | tier | sec | owns | reality items)")
        elif t["id"] in tasks:
            fails.append(f"duplicate task id {t['id']}")
        else:
            tasks[t["id"]] = t
    if not tasks:
        fails.append("task graph has no rows")
    for tid, t in tasks.items():
        if t["tier"] not in ("T0", "T1", "T2"):
            fails.append(f"{tid}: tier must be T0|T1|T2")
        if t["sec"] not in ("S0", "S1", "S2"):
            fails.append(f"{tid}: sec must be S0|S1|S2")
        if t["sec"] == "S2" and t["tier"] != "T2":
            fails.append(f"{tid}: S2 implies T2")
        fails += [f"{tid}: dep {d} is not in the graph" for d in t["deps"] if d not in tasks]
        if t["owns"] in ("", "-", "—") and "leader" not in t["title"].lower():
            fails.append(f"{tid}: `owns` is empty (shared files go in a leader-owned first task)")
        if t["tier"] == "T2" and not t["reality"]:
            fails.append(f"{tid}: T2 task needs a reality item (or an explicit `-`)")
    done = set()

    def visit(n, stack):
        if n in stack:
            fails.append("dependency cycle: " + " -> ".join(stack + [n]))
        elif n not in done:
            for d in tasks.get(n, {}).get("deps", []):
                visit(d, stack + [n])
            done.add(n)
    for tid in tasks:
        visit(tid, [])
    ids = sorted(tasks)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if b in tasks[a]["deps"] or a in tasks[b]["deps"]:
                continue
            oa = parse_owns(tasks[a]["owns"])
            ob = parse_owns(tasks[b]["owns"])
            if any(x == y or x.startswith(y) or y.startswith(x) for x in oa for y in ob):
                warns.append(f"{a} and {b} share owned paths but neither depends on the other: add a dep or split `owns`")
    sec_tasks = sorted(t for t in tasks if tasks[t]["sec"] in ("S1", "S2"))
    threat = section(text, "Threat notes")
    if sec_tasks and threat is None:
        fails.append("S1/S2 tasks present but no `## Threat notes` section")
    elif sec_tasks:
        fails += [f"Threat notes: missing `{k}:` line" for k in ("Assets", "Entry points", "Trust boundaries")
                  if not re.search(r"^\s*(?:\*\*)?" + k + r"(?:\*\*)?\s*:", threat, re.M | re.I)]
        covered = {m.group(1) for m in ABUSE_RE.finditer(threat)}
        fails += [f"{t}: no abuse line `- {t} ({tasks[t]['sec']}): <attack> -> <mitigation> -> <test_name>`" for t in sec_tasks if t not in covered]
    for m in re.finditer(r"^\s*-\s*\**(I\d+)\**\s*:\s*(.+)$", section(text, "Invariants") or "", re.M):
        if not re.search(r"(?:->|→)[^`]*`[^`]+`", m.group(2)):  # a rule that must hold for every input is checked by a property test, not by examples
            fails.append(f"invariant {m.group(1)} names no property test: `- {m.group(1)}: for any <input>, <what holds> -> property test `<test name>` (<task>)`")
        elif not re.search(r"(?i)(?:->|→)[^`]*\b(?:property test|exhaustive test|model check)\s*`", m.group(2)):
            warns.append(f"invariant {m.group(1)} doesn't say which kind its test is: `- {m.group(1)}: for any <input>, <what holds> -> property test "
                         "`<test name>` (<task>)` (generated inputs), or `exhaustive test` (every case, with the case count asserted)")
    for m in re.finditer(r"^\s*-\s*\**(O\d+)\**\s*:\s*(.+)$", section(text, "One-way doors") or "", re.M):
        parts = [p.strip() for p in re.split(r"->|→", m.group(2))]
        if len(parts) < 3 or not parts[1] or not parts[2]:
            fails.append(f"one-way door {m.group(1)} needs both a guard and a test: `- {m.group(1)}: <action> -> <guard> -> `<test name>` (<task>)`")
        else:
            par = re.search(r"\(([^)]*)\)\s*$", parts[-1])
            tid = ID_RE.search(par.group(1)) if par else None
            if tid and tid.group(1) in tasks and tasks[tid.group(1)]["tier"] == "T0" and tasks[tid.group(1)]["sec"] == "S0":
                warns.append(f"one-way door {m.group(1)} targets {tid.group(1)} (T0/S0): raise to at least T1/S1 or confirm the guard makes it reversible")
    droot = find_root(path.resolve().parent)
    dcfg = factory_cfg(droot) if droot else {}
    extra_prot = tuple(str(p) for p in (dcfg.get("protected_paths") or []) if isinstance(p, str))
    for tid, t in tasks.items():
        if "leader" in t["title"].lower():
            continue
        prot = [o for o in parse_owns(t["owns"]) if is_protected_own(o, extra_prot)]
        if prot:
            warns.append(f"{tid}: owns leader-protected path(s): {', '.join(prot)} (builders cannot edit these; mark the task leader-owned or move them to ship)")
    dmax = dcfg.get("design_findings_max")
    design_lint(text, fails, warns, dmax if isinstance(dmax, int) and dmax > 0 else 5)
    s2 = sum(1 for t in tasks.values() if t["sec"] == "S2")
    if s2 >= 2 and s2 > len(tasks) / 3:
        warns.append(f"{s2}/{len(tasks)} tasks are S2: make the boundary check one small task with its own owns")
    ev = section(text, "Evidence")
    if ev:
        root = path.resolve().parent
        while root != root.parent and not (root / ".git").exists():
            root = root.parent
        warns += [f"evidence cites `{m.group(1)}` which does not exist" for m in CITE_RE.finditer(ev) if not (root / m.group(1)).exists()]
    if re.search(r"^\s*-\s*\[ \]", section(text, "Open questions") or "", re.M):
        warns.append("open questions remain unchecked; intake must resolve them before BUILD")
    if not re.search(r"\bBASE\s*[:=]\s*[0-9a-fA-F]{7,}", text):
        warns.append("no `BASE: <sha>` line yet (intake writes it)")
    smax_raw = dcfg.get("spec_max_kb", 40)
    smax_kb = smax_raw if isinstance(smax_raw, (int, float)) and not isinstance(smax_raw, bool) else 40
    spec_kb = len(text.encode("utf-8")) / 1024.0
    if smax_kb > 0 and spec_kb > smax_kb:
        warns.append(f"spec is {spec_kb:.1f} KB (limit {smax_kb:g} KB, \"spec_max_kb\"): trim prose or split into smaller features so builder context stays sharp")
    return {"status": "FAIL" if fails else ("WARN" if warns else "OK"), "fails": fails, "warns": warns, "tasks": len(tasks), "s2": s2}


# ------------------------------------------------------------------ hooks

PROTECTED = (".githooks/", ".husky/", ".github/", ".claude/", ".agents/", ".agent/", ".gemini/", ".cursor/", ".opencode/", ".codex/", ".factory/", ".impeccable/", ".mcp.json", ".gitignore", ".gitattributes", ".factory.json",
             ".factory.local.json",
             "scripts/gate.sh", "scripts/gate.cmd", "scripts/gate.full.cmd", "scripts/gate.deps.cmd", "scripts/gate.model.cmd", "scripts/verify.cmd", "scripts/box.sh", "scripts/box/",
             "scripts/factory.py", "scripts/hook.sh", "scripts/adb.sh", "scripts/device.sh", "scripts/web.sh", "scripts/launch-leader.sh", "scripts/selftest.sh", ".git/", ".semgrepignore", ".gitleaksignore",
             ".gitleaks.toml", "semgrep.yml", ".semgrep.yml", ".semgrep.yaml", ".semgrep/", ".pre-commit-config.yaml", "osv-scanner.toml",
             # the files that steer every session (the trust list's own files): an agent that could write them could instruct the leader
             "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".cursorrules", ".vscode/settings.json", ".vscode/tasks.json", "REVIEW.md",
             # the spec holds the acceptance checks a builder is judged by
             "docs/specs/",
             # the project's durable decisions and its architecture report: specs are written from them
             "docs/decisions.md", "docs/decisions-archive.md", "docs/architecture.md", "docs/kit-notes.md")
# The same kind of file anywhere in the tree: Claude Code and Antigravity also read instruction files in sub-folders.
# A .factory.json in a sub-folder would look like a second repository root to the kit's tools.
STEER_NAMES = {".gitattributes", "claude.md", "claude.local.md", "agents.md", "gemini.md", ".cursorrules", ".factory.json"}
STAMP = ".tasks/.gate-pass"
_HOOK_AGENT = False  # set by hook(): was the current hook call made by an agent (fail closed) or the leader (fail open)
# Agents' shell commands: no network tools, no containers; with a box, project code runs only through the kit's scripts.
NET_HEADS = {"curl", "wget", "iwr", "irm", "invoke-webrequest", "invoke-restmethod", "ssh", "scp", "sftp", "nc", "ncat", "netcat", "telnet", "ftp", "socat"}
CONTAINER_HEADS = {"docker", "docker-compose", "podman", "nerdctl", "wsl"}
TOOLCHAIN_HEADS = {"node", "nodejs", "npm", "pnpm", "yarn", "bun", "bunx", "npx", "deno", "tsx", "ts-node", "python", "python3", "py", "pip", "pip3",
                   "pipx", "uv", "poetry", "pytest", "cargo", "rustc", "go", "dotnet", "java", "javac", "gradle", "gradlew", "mvn", "make", "cmake",
                   "ninja", "ruby", "gem", "bundle", "php", "composer", "dart", "flutter", "swift", "zig", "bash", "sh", "zsh", "dash", "pwsh", "powershell",
                   "perl", "awk", "gawk", "mawk", "nawk", "lua", "luajit", "tclsh", "rscript", "julia", "osascript", "busybox", "ksh", "fish", "cmd"}
# Programs that only start another program: what they start is what counts.
WRAPPER_HEADS = {"timeout", "xargs", "nice", "ionice", "nohup", "stdbuf", "watch", "time", "env", "exec", "command", "setsid", "chrt", "unbuffer", "script", "parallel", "start"}
KIT_SCRIPTS = ("scripts/gate.sh", "scripts/box.sh", "scripts/adb.sh", "scripts/device.sh", "scripts/web.sh", "scripts/factory.py", "scripts/hook.sh")
# What an agent may run of the kit's own scripts: the per-task gate, offline box runs, device verbs, localhost web checks, read-only state.
# Everything else (--full, box.sh net/shell/install/rm, factory.py export/take/upgrade/findings add, hook.sh) is the leader's.
KIT_AGENT_OK = {"scripts/gate.sh": re.compile(r"^(?!--)[A-Za-z0-9._-]+$"), "scripts/box.sh": re.compile(r"^(run|check|status|probe)$"),
                "scripts/adb.sh": re.compile(r"^(?!unlock$)[a-z-]+$"), "scripts/device.sh": re.compile(r"^(--on|[a-z-]+)$"),
                "scripts/web.sh": re.compile(r"^(check|shot|audit)$"),
                "scripts/factory.py": re.compile(r"^(status|ready|next|graph|lint|findings|skills|trust|map|review-stats|cost-trend|check-owns|decisions)$")}
# What may name a kit file on an agent's command line: programs that only read, git (its own allowlist applies), and
# the interpreters that run the kit's tools (which tool and which verb is checked further down).
KIT_READ_HEADS = {"cat", "grep", "egrep", "fgrep", "rg", "head", "tail", "less", "more", "wc", "ls", "dir", "diff", "stat", "file", "sha256sum",
                  "md5sum", "git", "bash", "sh", "python", "python3", "py", "get-content", "select-string", "type", "test", "["}
AGENT_FILE_RE = re.compile(r"^\.tasks/[\w.\-]+\.(notes|review|sec|ui|device|web|verify|recheck)\.md$|^\.tasks/plan\.review\.md$"
                           r"|^\.tasks/(?:probe|web)/[\w.\-]+\.(mjs|js|py)$")
AGENT_FILES_TEXT = (".tasks/<name>.notes.md, .review.md, .sec.md, .ui.md, .device.md, .web.md, .verify.md, .recheck.md, "
                    ".tasks/plan.review.md, .tasks/web/<name>.mjs|.js|.py and probe scripts .tasks/probe/<name>.mjs|.js|.py")
# What an agent may run as `git <sub>`: reading, plus staging and putting files back. Everything else is the leader's.
AGENT_GIT_READ = {"status", "diff", "log", "show", "blame", "ls-files", "ls-tree", "rev-parse", "rev-list", "merge-base",
                  "grep", "describe", "shortlog", "cat-file", "name-rev", "help", "version", "whatchanged", "add", "restore",
                  "check-ignore", "check-attr"}
AGENT_GIT_BRANCH_LIST = {"-a", "--all", "-r", "--remotes", "-l", "--list", "-v", "-vv", "--verbose", "--show-current",
                         "--no-color", "--color", "--merged", "--no-merged", "--contains", "--no-contains", "--sort", "--format"}


_OWN_TREES = {}  # root -> its registered worktrees, asked of git once per process


def own_tree(root, target, base=None):
    """True when a folder git would run in (a `git -C` target, or where a `cd` on the line led) is this repository, a
    folder inside it, or one of its registered worktrees. A relative target is read from `base`: the folder the command
    is in when git starts, not the repository root."""
    if root is None:
        return False
    try:
        p = _host_path(str(target), base or root)  # `git -C /c/repo` (Git Bash) is C:/repo
        if not p or p == "OUTSIDE":
            return False
        t = Path(p).resolve()
        here = Path(root).resolve()
        if t == here or here in t.parents:
            return True
        key = str(here)
        if key not in _OWN_TREES:
            out = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True, timeout=10).stdout
            _OWN_TREES[key] = [Path(l[9:].strip()).resolve() for l in out.splitlines() if l.startswith("worktree ")]
        return any(t == w or w in t.parents for w in _OWN_TREES[key])
    except Exception:
        return False


def git_dirs(root, cmd, cwd=None):
    """The folders a git on this line could start in: the call's own folder, then wherever each `cd` / `pushd` in front of
    it led. None stands for a folder the guard can't read (a variable, `cd -`, `cd` alone): git from there is refused."""
    try:
        start = Path(cwd).resolve() if cwd else Path(root).resolve()
    except Exception:
        start = None
    dirs = [start]
    for head, args, _ in segments(cmd):
        if head not in CD_HEADS and head != "popd":
            continue
        plain = [x for x in args if x.strip("'\"") and not x.strip("'\"").startswith("-")]
        if head == "popd" or not plain or dirs[-1] is None:
            dirs.append(None)
            continue
        p = _host_path(plain[0], dirs[-1])
        dirs.append(Path(p) if p and p != "OUTSIDE" else None)
    return dirs


def git_cwd_refusal(root, dirs):
    """Why git may not start from one of `dirs` (git_dirs), or None: every folder must be this repository or one of its
    own worktrees. Another folder's git config can name programs to run (a pager, fsmonitor, an alias)."""
    for d in dirs:
        if d is None:
            return "outside: after a `cd` the guard can't read"
        if not own_tree(root, str(d)):
            return f"outside: in {norm(d)}"
    return None


_BOX_RUN_PFX_RE = re.compile(
    r"(?:(?:\"[A-Za-z0-9_ ./:\\()-]*?[/\\](?:bash|sh)(?:\.exe)?\""
    r"|'[A-Za-z0-9_ ./:\\()-]*?[/\\](?:bash|sh)(?:\.exe)?'"
    r"|(?:[A-Za-z0-9_./:\\-]+[/\\])?(?:bash|sh)(?:\.exe)?)[ \t]+)?"
    r"(?:\./)?scripts/box\.sh[ \t]+run(?=[ \t])",
    re.I,
)


def mask_box_run(cmd):
    """Replace the inert quoted command argument of a top-level `[bash|sh] [./]scripts/box.sh run "<inner>"` with `Q` so
    host segment/path checks don't misread commands that execute inside the offline container (e.g. `box.sh run "a && pytest"`).
    Fail-closed: only masks a fully closed `'...'` or `"..."` argument with no `$'` quoting and no host expansion (`$(`, `` ` ``,
    `${`), and leaves everything outside that argument (chained host commands, redirects, preceding wrappers) untouched."""
    if "$'" in cmd or "box.sh" not in cmd:
        return cmd
    out, i, n, q, at_start, word_start = [], 0, len(cmd), "", True, True
    while i < n:
        c = cmd[i]
        if q:
            if c == "\\" and q == '"' and i + 1 < n:
                out.append(cmd[i:i + 2])
                i += 2
                continue
            if c == q:
                q = ""
            out.append(c)
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            out.append(cmd[i:] if j < 0 else cmd[i:j])
            i = n if j < 0 else j
            continue
        if at_start and c not in " \t":
            m = _BOX_RUN_PFX_RE.match(cmd[i:])
            if m:
                out.append(m.group(0))
                i += m.end()
                at_start = False
                while i < n and cmd[i] in " \t":
                    out.append(cmd[i])
                    i += 1
                if i < n and cmd[i] in "'\"":
                    qc, j, safe = cmd[i], i + 1, True
                    while j < n:
                        if qc == '"' and cmd[j] == "\\" and j + 1 < n:
                            j += 2
                            continue
                        if qc == '"' and (cmd[j] == "`" or cmd[j:j + 2] in ("$(", "${")):
                            safe = False
                            break
                        if cmd[j] == qc:
                            break
                        j += 1
                    if safe and j < n and cmd[j] == qc:
                        nxt = cmd[j + 1] if j + 1 < n else ""
                        if not nxt or nxt in " \t;|&)\n<>":
                            out.append("Q")
                            i = j + 1
                            word_start = False
                            continue
                word_start = True
                continue
        if c in "'\"":
            q = c
            out.append(c)
            i += 1
            at_start = word_start = False
            continue
        if c == "\\" and i + 1 < n:
            out.append(cmd[i:i + 2])
            i += 2
            at_start = word_start = False
            continue
        out.append(c)
        if c in ";|&(\n":
            at_start = word_start = True
        elif c in " \t":
            word_start = True
        else:
            at_start = word_start = False
        i += 1
    return "".join(out)


def agent_git_refusal(cmd, root=None, cwd=None):
    """The refused git subcommand (as text) for an agent's command, or None. One allowlist for git at the head of a command and
    inside a command that starts programs (bash -c "git ...", xargs git ..., find -exec git ...). git runs in this repository
    and its own worktrees only: the call's folder (`cwd`) and every `cd` on the line are followed, and `-C <dir>` is read
    from there (a refusal that starts with `outside:` says so)."""
    if root and factory_cfg(root).get("box"):
        cmd = mask_box_run(cmd)
    segs = segments(cmd)
    dirs = git_dirs(root, cmd, cwd) if root else [None]
    seen_git = False
    for head, args, _ in segs:
        if head == "git":
            seen_git = True
            r = _git_args_refusal([x.strip("'\"") for x in args], root, dirs)
            if r:
                return r
    if not all(text_only(h, args) for h, args, _ in segs):
        # any command but a text one (bash -c, xargs, node -e, awk, flock...) can start git from its words: read the line as words
        # split at shell punctuation and quotes (g\it is git), each command apart, and judge every git in it.
        for part in re.split(r"[;&|()\n`]+", cmd.replace("\\", "")):
            words = [x for x in re.split(r"[\s'\"]+", part) if x]
            for k, x in enumerate(words):
                if re.fullmatch(r"(?i)git(?:\.exe)?", x.rsplit("/", 1)[-1]):
                    seen_git = True
                    r = _git_args_refusal(words[k + 1:], root, dirs)
                    if r:
                        return r
    if seen_git and root:
        return git_cwd_refusal(root, dirs)
    return None


# Commands whose words are only text (they start no program), so `grep -rn "git push" src` is a search, not a push. Every
# other command is read for git in its words. git itself is judged on its own words above.
GIT_TEXT_HEADS = {"git", "grep", "egrep", "fgrep", "rg", "echo", "printf", "cat", "head", "tail", "less", "more", "wc", "ls", "cd",
                  "sort", "uniq", "diff", "test", "[", "true", "false", "write-output", "write-host", "select-string"}


def text_only(head, args):
    """True when this command only prints or reads text: a GIT_TEXT_HEADS command without an option that starts a program
    (`rg --pre`, `rg --hostname-bin`, `sort --compress-program`)."""
    if head not in GIT_TEXT_HEADS:
        return False
    a = [x.strip("'\"") for x in args]
    if head == "rg" and any(x.startswith(("--pre", "--hostname-bin")) for x in a):
        return False
    return not (head == "sort" and any(x.startswith("--co") for x in a))


def _git_args_refusal(a, root, dirs=None):
    """The refused part of one `git <args>` (args unquoted), or None when an agent may run it. `dirs`: the folders the
    command could be in when git starts (git_dirs); a relative `-C` is read from each of them."""
    i = 0
    bases = dirs if dirs else [None]
    while i < len(a) and a[i].startswith("-"):
        f = a[i]
        if f in ("-c", "--config-env") or f.startswith(("--config-env=", "--exec-path", "-c")):
            return "-c"  # a config value on the line can name a program git runs (pager, fsmonitor, alias)
        if f in ("--version", "--help", "-h"):
            return None  # this git prints and exits; the rest of the line is judged on its own
        if f == "-C":  # only this repository and its own worktrees: another folder's git config can name programs to run
            if i + 1 >= len(a) or (dirs and any(b is None for b in bases)) or not all(own_tree(root, a[i + 1], b) for b in bases):
                return "-C " + (a[i + 1] if i + 1 < len(a) else "")
            # `-C <dir>` moves git for the rest of this command: later relative targets are read from there
            bases = [Path(_host_path(a[i + 1], b or root)) for b in bases]
            i += 2
            continue
        if f.startswith(("--git-dir", "--work-tree")):
            return f
        if f in ("--no-pager", "-P", "-p", "--paginate", "--no-optional-locks", "--literal-pathspecs", "--no-replace-objects"):
            i += 1
            continue
        return f
    if i >= len(a):
        return None
    sub, rest = a[i], a[i + 1:]
    if any(r.startswith(("--output", "-O", "--open-files-in-pager")) for r in rest):
        return sub + " " + next(r for r in rest if r.startswith(("--output", "-O", "--open-files-in-pager")))
    if sub == "restore" and any(r == "-s" or r.startswith(("--source", "-s")) and r not in ("-S", "--staged") for r in rest):
        return "restore --source"
    if sub in ("restore", "checkout") and any(reaches(f, protected_targets(root)) for r in rest if not r.startswith("-")
                                              for _, forms in shell_words(r) for f in forms) if root else False:
        return sub + " <a leader-owned file>"
    if sub in AGENT_GIT_READ:
        return None
    if sub == "checkout" and rest[:1] == ["--"]:
        return None
    if sub == "stash" and rest[:1] in (["list"], ["show"]):
        return None
    if sub == "worktree" and rest[:1] == ["list"]:
        return None
    if sub == "branch" and all(r.split("=", 1)[0] in AGENT_GIT_BRANCH_LIST or not r.startswith("-") and
                               (j := rest.index(r)) > 0 and rest[j - 1] in ("--contains", "--no-contains", "--merged",
                                                                           "--no-merged", "--sort", "--format", "--list", "-l")
                               for r in rest):
        return None
    if sub == "config" and rest[:1] and rest[0] in ("--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin"):
        return None
    return (sub + " " + " ".join(rest[:1])).strip()


_TRAIL_NOTE = r"(?:\s+(?:—|--)\s.*)?$"
GATE_LINE = re.compile(r"^GATE=(PASS|FAIL|ERROR|NOT RUN) files=\d+ deviations=(none|\.tasks/[\w.\-]+\.notes\.md) task=([\w.\-]+)" + _TRAIL_NOTE)
VERDICT_LINE = re.compile(r"^VERDICT=(APPROVE|CHANGES) findings=(\d+) file=(\.tasks/[\w.\-]+\.md)" + _TRAIL_NOTE)
DEVICE_LINE = re.compile(r"^DEVICE=(PASS|FAIL|ERROR) checked=(\d+) failed=\S+ bundle=(\S+) file=(\.tasks/[\w.\-]+\.device\.md)" + _TRAIL_NOTE)
WEB_LINE = re.compile(r"^WEB=(PASS|FAIL|ERROR) checked=(\d+) failed=\S+ shots=(\d+) file=(\.tasks/[\w.\-]+\.web\.md)" + _TRAIL_NOTE)
SURVEY_LINE = re.compile(r"^SURVEY=DONE file=(\.tasks/[\w.\-]+\.md)" + _TRAIL_NOTE)
# a security reviewer's handback in remote probe mode: the script is written, the leader approves and runs it. Not a verdict.
PROBE_LINE = re.compile(r"^PROBE READY (\.tasks/probe/([\w.\-]+)\.(?:mjs|js|py))$")
ADVICE_LINE = re.compile(r"^ADVICE=\S.* confidence=(high|medium|low) sensitive=(yes|no) why=\S.*$")
FILE_VERDICT = re.compile(r"^VERDICT:\s*(APPROVE|CHANGES|BUILD WITH CUTS|BUILD|REFUSE)\b", re.M)
MAPPED = {"APPROVE": "APPROVE", "BUILD": "APPROVE", "CHANGES": "CHANGES", "BUILD WITH CUTS": "CHANGES", "REFUSE": "CHANGES"}


def last_file_verdict(text):
    """Return the last `^VERDICT: ...` match in a review file so multi-round files reflect the latest round."""
    ms = list(FILE_VERDICT.finditer(text or ""))
    return ms[-1] if ms else None


def norm(p):
    return str(p).replace("\\", "/")


def rel_path(root, file_path):
    """Repo-relative '/' path, or 'OUTSIDE:<abs>'."""
    s = norm(os.path.expanduser(norm(file_path or "")))
    # realpath: a link inside the repo that points at a protected file (or out of the repo) is judged by where it leads
    a = norm(os.path.realpath(s if os.path.isabs(s) else str(root / s)))
    b = norm(os.path.realpath(str(root))).rstrip("/") + "/"
    if a.lower().startswith(b.lower()):
        return a[len(b):]
    return "" if a.lower() == b.lower().rstrip("/") else "OUTSIDE:" + a


def mac_hex(key, msg):
    """HMAC-SHA256 (RFC 2104) of msg as hex: the value gate.sh, box.sh and the git hooks compute with their own hmac_hex."""
    import hashlib
    import hmac
    return hmac.new(key.encode("utf-8"), msg if isinstance(msg, bytes) else msg.encode("utf-8"), hashlib.sha256).hexdigest()


def mac_ok(want, got):
    import hmac
    return hmac.compare_digest(want.encode("utf-8"), str(got or "").encode("utf-8", "replace"))


def gate_stamp(root):
    """(tree, task, mode) of a gate stamp whose signature is valid, else None. gate.sh signs with a key outside the repo."""
    parts = read(root / STAMP).split() if (root / STAMP).is_file() else []
    key = gate_key()
    if len(parts) != 4 or not key:
        return None
    tree, task, mode, mac = parts
    return (tree, task, mode) if mac_ok(mac_hex(key, f"{tree} {task} {mode}"), mac) else None


def current_tree(root):
    """Tree id of the working dir as gate.sh stages it (`git add -A`), via a temporary index."""
    rc, idx = git(root, "rev-parse", "--git-path", "index")
    if rc != 0:
        return None
    idx = idx.strip() if os.path.isabs(idx.strip()) else os.path.join(str(root), idx.strip())
    fd, tmp = tempfile.mkstemp(prefix="factory-index-")
    os.close(fd)
    try:
        if os.path.exists(idx):
            with open(idx, "rb") as s, open(tmp, "wb") as d:
                d.write(s.read())
        else:
            os.remove(tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp)
        if git(root, "add", "-A", env=env)[0] != 0:
            return None
        rc, tree = git(root, "write-tree", env=env)
        return tree.strip() if rc == 0 and re.fullmatch(r"[0-9a-f]{40}", tree.strip()) else None
    finally:
        try:
            os.remove(tmp)
        except Exception:
            pass


def file_id(root, rel):
    """The content id git would give a working file, or "-" when it is gone."""
    if not (root / rel).is_file():
        return "-"
    rc, out = git(root, "hash-object", "--", rel)
    return out.strip() if rc == 0 and out.strip() else "?"


def read_baseline(root, tid):
    """`.tasks/<ID>.baseline`: path -> content id of each file that was already changed before the builder started."""
    f = root / ".tasks" / f"{tid}.baseline"
    out = {}
    for line in (read(f).splitlines() if f.is_file() else []):
        h, _, path = line.partition(" ")
        if path:
            out[path] = h
    return out


def baseline_cmd(root, tid):
    """Write .tasks/<ID>.baseline before a builder starts: every file already changed or new, with its content id, so a
    change the human left in the tree is not counted against the task's Owns (one changed again after this still is)."""
    if not NAME_OK.match(tid or "") or (tid or "").lower() in RESERVED_TASK_IDS or (tid or "").upper() in _NON_TASK_MDS:
        return "BASELINE=ERROR usage: baseline <ID>", 2
    rc, out = git(root, "status", "--porcelain", "--untracked-files=all", "-z")
    if rc != 0:
        return "BASELINE=ERROR git status failed", 1
    entries, paths, i = out.split("\0"), [], 0
    while i < len(entries):
        e = entries[i]
        if len(e) >= 4 and not e[3:].lower().startswith(".tasks/"):
            paths.append(e[3:])
        if len(e) >= 2 and e[0] in "RC":
            i += 1
        i += 1
    write_lf(root / ".tasks" / f"{tid}.baseline", "".join(f"{file_id(root, x)} {x}\n" for x in paths))
    return f"BASELINE=OK task={tid} changed_before={len(paths)} file=.tasks/{tid}.baseline", 0


def _owns_match(path, owns):
    p = path.lower()
    return any(fnmatch.fnmatch(p, o) or fnmatch.fnmatch(p, o + "/*") if "*" in o
               else p == o or p.startswith(o + "/") for o in owns)


def task_owns(root, tid, from_spec=False):
    """Normalized Owns patterns for `tid`, from `.tasks/<tid>.md` (inline `Owns: a, b` or multi-line/heading bullets)
    and optionally the active spec's task graph."""
    try:
        txt = read(root / ".tasks" / f"{tid}.md")
        m = re.search(r"(?m)^(?:#+[ \t]+)?\**Owns\**[ \t]*:?[ \t]*(.*)$", txt)
        if m:
            chunks = [m.group(1).strip()] if m.group(1).strip() else []
            for ln in txt[m.end():].splitlines():
                s = ln.strip()
                if not s:
                    if chunks:
                        break
                    continue
                if re.match(r"^(?:[-*+]|\d+\.)[ \t]+", s):
                    chunks.append(s)
                    continue
                break
            parsed = [o.lower() for o in parse_owns("\n".join(chunks), strip_slash=True)]
            if parsed:
                return parsed
    except Exception:
        pass
    if from_spec:
        sp = active_spec(root)
        if sp and sp.is_file():
            for t in parse_graph(read(sp)):
                if t["id"] == tid and t.get("owns"):
                    return [o.lower() for o in parse_owns(t["owns"], strip_slash=True)]
    return []


ACTIVE_BUILDER = ".tasks/.active-builder"


def active_in_tree_builder(root):
    """Task ID of an in-tree implementer currently running in `root`, or None (auto-expires after 2h so crashes never wedge)."""
    p = root / ACTIVE_BUILDER
    if not p.is_file():
        return None
    parts = read(p).strip().split()
    try:
        if len(parts) >= 2 and (time.time() - float(parts[1])) <= 7200:
            return parts[0]
    except ValueError:
        pass
    try:
        p.unlink(missing_ok=True)
    except OSError:
        pass
    return None


def clear_active_builder(root):
    try:
        (root / ACTIVE_BUILDER).unlink(missing_ok=True)
    except OSError:
        pass


def auto_baseline_leader_docs(root, ti):
    """When spawning an in-tree implementer, record `.tasks/.active-builder` (so the leader cannot edit repo files outside
    `.tasks/` mid-build and trip `Owns:` or pollute the builder's commit) and auto-baseline already-dirty leader metadata docs."""
    if str(ti.get("subagent_type") or "").split(":")[-1] != "implementer" or ti.get("isolation") == "worktree":
        return
    m = TASKFILE_RE.search(str(ti.get("prompt") or ""))
    tid = m.group(1) if m else "active"
    try:
        (root / ".tasks").mkdir(exist_ok=True)
        write_lf(root / ACTIVE_BUILDER, f"{tid} {int(time.time())}\n")
    except OSError:
        pass
    if not m:
        return
    bf = root / ".tasks" / f"{tid}.baseline"
    if bf.is_file():
        return
    rc, out = git(root, "status", "--porcelain", "--untracked-files=all", "-z")
    if rc != 0:
        return
    entries, dirty, i = out.split("\0"), [], 0
    while i < len(entries):
        e = entries[i]
        if len(e) >= 4:
            rel = e[3:]
            low = rel.lower()
            if low == KIT_NOTES.lower() or low.startswith(("docs/specs/", ".impeccable/")):
                dirty.append(rel)
            if e[0] in "RC":
                i += 1
        i += 1
    if dirty:
        write_lf(bf, "".join(f"{file_id(root, x)} {x}\n" for x in dirty))


def owns_violations(root, tid):
    """The changed files outside the task's Owns. Never counted: the feature map and docs/guardrails.md (a screen task and a
    fix round add their own line there), and docs/kit-notes.md as the leader's own `kit-notes` command last left it."""
    owns = task_owns(root, tid, from_spec=False)
    if not owns:
        return []
    rc, out = git(root, "status", "--porcelain", "--untracked-files=all", "-z")
    if rc != 0:
        return ["(git status failed, so what changed can't be checked)"]
    base = read_baseline(root, tid)
    entries, bad, i = out.split("\0"), [], 0
    while i < len(entries):
        e = entries[i]
        if len(e) >= 4:
            p = e[3:].lower()
            if not p.startswith(".tasks/") and p not in (MAP_FILE, GUARDRAILS) and not _owns_match(e[3:], owns):
                if p == KIT_NOTES and leader_wrote_notes(root):
                    pass  # the leader logs kit friction while a builder runs; any other edit of that file still counts
                elif not (e[3:] in base and base[e[3:]] == file_id(root, e[3:])):  # dirty before the task, and unchanged since
                    bad.append(e[3:])
            if e[0] in "RC":
                i += 1
        i += 1
    return bad


def check_owns_cmd(root, tid):
    """CLI / gate.sh check: verify changed files stay inside `.tasks/<tid>.md` `Owns` (harness-neutral)."""
    if not NAME_OK.match(tid or "") or (tid or "").lower() in RESERVED_TASK_IDS or (tid or "").upper() in _NON_TASK_MDS:
        return "OWNS=ERROR usage: check-owns <ID>", 2
    bad = owns_violations(root, tid)
    if bad:
        outside = ", ".join(bad[:8]).replace('"', "'")
        return f"files outside .tasks/{tid}.md Owns: {outside}\nOWNS=FAIL task={tid} outside=\"{outside}\"", 1
    return f"OWNS=OK task={tid}", 0


def message_subject(msg):
    """The subject of a commit message: its first line that is not empty and not a comment. A message written as
    `-m "$(cat <<'EOF' ... EOF)"` is the here-document's text."""
    lines = (msg or "").splitlines()
    if lines and re.match(r"^\$\(\s*cat\s*<<-?\s*['\"\\]?\w+['\"]?\s*$", lines[0].strip()):
        lines = lines[1:]
    return next((l.strip() for l in lines if l.strip() and not l.lstrip().startswith("#")), "")


def known_tasks(root):
    """The IDs that name a task or feature here: the open spec's task graph and every name with a review on record."""
    ids = set()
    try:
        sp = active_spec(root)
        if sp and sp.is_file():
            ids |= {t["id"] for t in parse_graph(read(sp))}
        f = root / REVIEW_LOG
        cur_feat = state_feature(root)[0]
        for l in (read(f).splitlines() if f.is_file() else []):
            row = parse_review_row(l)
            if not row:
                continue
            _, path, _, _, feat = row
            m = re.match(r"^\.tasks/([\w.\-]+)\.(?:review|sec|ui)\.md$", path)
            if not m:
                continue
            nm = m.group(1)
            if cur_feat and is_task_id(root, nm) and feat and feat != cur_feat:
                continue
            ids.add(nm)
    except Exception:
        pass
    return ids


def commit_task(root, message):
    """The task a commit message is for, or None. The same rule as the task graph's (TASK_COMMIT_RE): the ID that leads
    the subject, after an optional `type(scope):`. So `feat(oauth-2): T03 login` is T03, and a scope, a file name or a
    word such as `utf-8` never stands in for it. A subject without a leading task falls back to an ID that names a real
    task here (the open spec's graph, .tasks/<ID>.md, the review log), in the subject first and then in the body, and
    only when exactly one does."""
    subject = message_subject(message)
    m = TASK_COMMIT_RE.match(subject)
    lead = m.group(1) if m else None
    ids = known_tasks(root)

    def known(t):
        return (t in ids or (root / ".tasks" / f"{t}.md").is_file()
                or any((root / ".tasks" / f"{t}.{k}.md").is_file() for k in ("review", "sec", "ui")))
    if lead and known(lead):
        return lead
    lead_fallback = lead if (lead and re.fullmatch(r"T\d{2,}|[A-Z][A-Z0-9]*-\d+", lead)) else None
    for text in (subject, message or ""):
        found = []
        for t in ID_RE.findall(text):
            if t not in found and known(t):
                found.append(t)
        if len(found) == 1:
            return found[0]
        if found:
            return lead_fallback  # more than one real task named and none leads the subject: not this check's to guess
    return lead_fallback


def commit_message(root, cmd):
    """The message of the `git commit` on a command line: its `-m` / `--message` values, or the file `-F` names. None when
    the line has no `git commit`, or the commit gives no message on it (an editor, --amend --no-edit, -C)."""
    for words in shell_commands(cmd) or []:
        while words and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]) or words[0] in OPT_WRAPPERS):
            words = words[1:]
        if not words or re.sub(r"\.exe$", "", words[0].replace("\\", "/").rsplit("/", 1)[-1].lower()) != "git":
            continue
        i = 1
        while i < len(words) and words[i].startswith("-"):
            i += 2 if words[i] in GIT_VALUE_OPTS else 1
        if words[i:i + 1] != ["commit"]:
            continue
        msgs, files, k, a = [], [], i + 1, words
        while k < len(a) and a[k] != "--":
            x, nxt = a[k], (a[k + 1] if k + 1 < len(a) else None)
            name, eq, val = x.partition("=")
            if name in ("--message", "--file"):
                (msgs if name == "--message" else files).append(val if eq else (nxt or ""))
                k += 1 if eq else 2
            elif x.startswith("--"):
                k += 2 if x in COMMIT_VALUE_LONG else 1
            elif re.fullmatch(r"-[A-Za-z].*", x):
                step = 1
                for n, ch in enumerate(x[1:], 1):  # a group of short flags: m, F, C, c and t take the rest of it, or the next word
                    if ch in "mFCct":
                        rest = x[n + 1:]
                        if ch in "mF":
                            (msgs if ch == "m" else files).append(rest if rest else (nxt or ""))
                        step = 1 if rest else 2
                        break
                    if ch in "Su":  # an optional value, written against the letter
                        break
                k += step
            else:
                k += 1
        if msgs:
            return "\n\n".join(msgs)
        for f in files:
            try:
                fp = Path(f) if os.path.isabs(f) else Path(root) / f
                if fp.is_file():
                    return read(fp)
            except OSError:
                pass
        return None
    return None


def check_commit_cmd(root, msg_file):
    """CLI / `.githooks/commit-msg` check: if a commit message carries a task ID with a VOID review, block it."""
    if not msg_file or not Path(msg_file).is_file():
        return "COMMIT_CHECK=ERROR usage: check-commit <commit-msg-file>", 2
    text = "\n".join(l for l in read(msg_file).splitlines() if not l.lstrip().startswith("#"))
    tid = commit_task(root, text)
    if not tid:
        return "COMMIT_CHECK=OK (no task ID)", 0
    msg, rc = review_status(root, tid)
    return msg, rc


def last_match(text, rx):
    for line in reversed((text or "").splitlines()):
        m = rx.match(line.strip().strip("`*_ ").strip())
        if m:
            return m
    return None


def check_report(root, kind, text, require_line, agent_type=None):
    """The evidence check: a result line must match what is on disk. None = consistent, else the reason."""
    gm, vm, dm = last_match(text, GATE_LINE), last_match(text, VERDICT_LINE), last_match(text, DEVICE_LINE)
    pm = last_match(text, PROBE_LINE) if agent_type == "security-reviewer" else None
    if pm and not vm:
        # Remote probe: the security reviewer wrote the script and stops here; the leader reads it, has the human approve
        # it, runs it, and spawns the reviewer again for the verdict. Nothing is judged yet, so nothing goes on record.
        script, name = pm.group(1), pm.group(2)
        sec = f".tasks/{name}.sec.md"
        if not (root / script).is_file():
            return f"{script} does not exist. Write the probe script, then the PROBE READY line."
        if not (root / sec).is_file() or f"PROBE READY {script}" not in read(root / sec):
            return f"{sec} must exist and say `PROBE READY {script}` (the leader reads it there). Write that, then the PROBE READY line."
        return None
    if require_line and kind == "device-tester" and not dm:
        return "end with exactly one line: `DEVICE=<PASS|FAIL|ERROR> checked=<n> failed=<ids|none> bundle=<from adb.sh bundle> file=.tasks/<name>.device.md`."
    if dm and not (root / dm.group(4)).is_file():
        return f"{dm.group(4)} does not exist. Write the result table, then the DEVICE line."
    if dm and dm.group(1) in ("PASS", "FAIL") and dm.group(2) == "0":
        return f"DEVICE={dm.group(1)} with checked=0 tested nothing. Run the checks, or report DEVICE=ERROR with the reason."
    if dm and dm.group(1) in ("PASS", "FAIL") and not dm.group(3).startswith("ok"):
        return f"bundle={dm.group(3)}: the app was not running this branch's JS, so the results don't count. Report DEVICE=ERROR."
    wm = last_match(text, WEB_LINE)
    if require_line and kind == "web-tester" and not wm:
        return "end with exactly one line: `WEB=<PASS|FAIL|ERROR> checked=<n> failed=<ids|none> shots=<n> file=.tasks/<name>.web.md`."
    if wm and not (root / wm.group(4)).is_file():
        return f"{wm.group(4)} does not exist. Write the check table, then the WEB line."
    if wm and wm.group(1) in ("PASS", "FAIL") and wm.group(2) == "0":
        return f"WEB={wm.group(1)} with checked=0 tested nothing. Run the checks with `bash scripts/web.sh`, or report WEB=ERROR with the reason."
    if wm and wm.group(1) == "PASS" and wm.group(3) == "0":
        return "WEB=PASS with shots=0: a rendered check needs its screenshots in .tasks/web/ (`bash scripts/web.sh audit <url> <name>`)."
    if require_line and kind == "advisor" and not last_match(text, ADVICE_LINE):
        return "end with exactly one line: `ADVICE=<choice|PARK> confidence=<high|medium|low> sensitive=<yes|no> why=<one sentence>`."
    if require_line and kind == "implementer" and not gm:
        return "end with exactly one line: `GATE=<PASS|FAIL|ERROR|NOT RUN> files=<n> deviations=<none|.tasks/<ID>.notes.md> task=<ID>`."
    sv = last_match(text, SURVEY_LINE) if kind == "reviewer" else None
    if sv and not vm:   # an architecture survey reports what exists; it has no verdict
        return None if (root / sv.group(1)).is_file() else f"{sv.group(1)} does not exist. Write the survey, then the SURVEY line."
    if require_line and kind == "reviewer" and not vm:
        return ("end with exactly one line: `VERDICT=<APPROVE|CHANGES> findings=<n> file=.tasks/<name>.md` "
                "(an architecture survey: `SURVEY=DONE file=.tasks/architecture.review.md`"
                + ("; a remote probe script that waits for the leader: `PROBE READY .tasks/probe/<name>.mjs`" if agent_type == "security-reviewer" else "") + ").")
    if gm:
        st, dev, tid = gm.groups()
        if st == "PASS":
            signed = gate_stamp(root)
            if not signed:
                return f"GATE=PASS but there is no valid gate stamp. Run `bash scripts/gate.sh {tid}` and report its real result."
            stamp, stamp_task, _ = signed
            if stamp_task != tid:
                return f"GATE=PASS for {tid}, but the last gate that passed ran as `{stamp_task}`. Run `bash scripts/gate.sh {tid}`."
            tree = current_tree(root)
            if not tree:
                return f"GATE=PASS but the tree can't be read now (git failed: an index lock?). Rerun `bash scripts/gate.sh {tid}`."
            if tree != stamp:
                return f"GATE=PASS but files changed after the gate passed (scratch files count). Clean up, rerun `bash scripts/gate.sh {tid}`."
        elif dev == "none" or not (root / dev).is_file():
            return f"GATE={st} needs deviations=.tasks/{tid}.notes.md, and that file must exist (error, hypotheses tried, next idea)."
        bad = owns_violations(root, tid)
        if bad:
            return f"changed paths outside `Owns` of {tid}: {', '.join(bad[:8])}. Revert them (`git restore`) or explain in the notes and return GATE=NOT RUN."
    elif vm:
        verdict, n, path = vm.groups()
        if not (root / path).is_file():
            return f"{path} does not exist. Write the findings file, then the VERDICT line."
        fm = last_file_verdict(read(root / path))
        if MAPPED.get(fm.group(1) if fm else None) != verdict:
            return f"{path} and your VERDICT line disagree. Make them agree."
        if verdict == "CHANGES" and n == "0":
            return "VERDICT=CHANGES with findings=0 is contradictory."
        pack = root / re.sub(r"\.(?:review|sec)\.md$", ".pack.md", path)
        if pack != root / path and pack.is_file():
            body = read(root / path)
            lack = [c for c in re.findall(r"^- (C\d+) (?!\[observe\])", section(read(pack), "Checklist") or "", re.M)
                    if not re.search(r"\b" + c + r"\b", body)]
            if lack:
                return (f"{path} doesn't answer the pack's checklist: {', '.join(lack)}. Add a `## Checklist` section with one line "
                        "for each: `- C3: ok - <why>` or `- C3: finding <n>`.")
        try:
            review_note(root, path, verdict)
        except OSError:
            pass
    return None


OPT_WRAPPERS = {"env", "exec", "sudo", "time", "nice", "nohup", "command", "builtin"}


# every control operator starts a new command: ; && || | |& & newline, $( ` <( >( and a ( or { opening a group
SEG_SPLIT = re.compile(r"\|\||&&|\|&|(?<![<>])&(?![>&])|[;|\n]|\$\(|`|[<>]\(|(?:^|\s)[({](?=\s|\w)")


_HEREDOC_RE = re.compile(r"<<(-?)[ \t]*(?:(['\"])([^\s'\";|&<>()]+)\2|\\([^\s'\";|&<>()]+)|([^\s'\";|&<>()]+))")
SHELL_INTERP_HEADS = ("sh", "bash", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd")


def _extract_heredocs(cmd):
    """Return list of `(body, quoted)` for every heredoc in `cmd`, honoring quotes, escapes, comments, and FIFO order."""
    out, i, n, q, word_start, pending = [], 0, len(cmd), "", True, []
    while i < n:
        c = cmd[i]
        if q == "'":
            if c == "'":
                q = ""
            i += 1
            word_start = False
            continue
        if q == '"':
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c == '"':
                q = ""
            i += 1
            word_start = False
            continue
        if c == "\\" and i + 1 < n:
            i += 2
            word_start = False
            continue
        if c in "'\"":
            q = c
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<"):
            m = _HEREDOC_RE.match(cmd, i)
            if m:
                strip_t = bool(m.group(1))
                quoted_h = bool(m.group(2) or m.group(4))
                delim = m.group(3) or m.group(4) or m.group(5)
                pending.append((delim, quoted_h, strip_t))
                i = m.end()
                word_start = False
                continue
        if c == "\n" and pending:
            lines = cmd[i + 1:].split("\n")
            pos = 0
            for delim, quoted_h, strip_t in pending:
                end = next((k for k in range(pos, len(lines))
                            if (lines[k].lstrip("\t").rstrip("\r") if strip_t else lines[k].rstrip("\r")) == delim), None)
                if end is None:
                    out.append(("\n".join(lines[pos:]), quoted_h))
                    pos = len(lines)
                    break
                out.append(("\n".join(lines[pos:end]), quoted_h))
                pos = end + 1
            pending.clear()
            i += 1 + sum(len(l) + 1 for l in lines[:pos])
            word_start = True
            continue
        i += 1
        word_start = c in " \t\r\n|&;()<>"
    return out


def _extract_herestrings(cmd):
    """Return decoded bodies of `<<<` here-strings in `cmd`."""
    out, i, n, q, word_start = [], 0, len(cmd), "", True
    while i < n:
        c = cmd[i]
        if q == "'":
            if c == "'":
                q = ""
            i += 1
            continue
        if q == '"':
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c == '"':
                q = ""
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            i += 2
            word_start = False
            continue
        if c in "'\"":
            q = c
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if cmd.startswith("<<<", i):
            j = i + 3
            while j < n and cmd[j] in " \t":
                j += 1
            tok, tq = [], ""
            while j < n:
                ch = cmd[j]
                if tq == "'":
                    if ch == "'":
                        tq = ""
                    else:
                        tok.append(ch)
                    j += 1
                elif tq == '"':
                    if ch == "\\" and j + 1 < n:
                        tok.append(cmd[j + 1])
                        j += 2
                    elif ch == '"':
                        tq = ""
                        j += 1
                    else:
                        tok.append(ch)
                        j += 1
                else:
                    if ch == "\\" and j + 1 < n:
                        tok.append(cmd[j + 1])
                        j += 2
                    elif ch in "'\"":
                        tq = ch
                        j += 1
                    elif ch in " \t\r\n;|&()<>":
                        break
                    else:
                        tok.append(ch)
                        j += 1
            if tok:
                out.append("".join(tok))
            i = j
            word_start = False
            continue
        i += 1
        word_start = c in " \t\r\n|&;()<>"
    return out


def _bare_stdin_shell(head, args):
    """True when `head` (or a wrapped program under `WRAPPER_HEADS`) is a shell interpreter reading commands from stdin."""
    if head in WRAPPER_HEADS:
        for i, a in enumerate(args):
            w = re.sub(r"\.exe$", "", a.strip("'\"").replace("\\", "/").rsplit("/", 1)[-1].lower())
            if w in SHELL_INTERP_HEADS:
                return _bare_stdin_shell(w, args[i + 1:])
        return False
    if head not in SHELL_INTERP_HEADS:
        return False
    skip_next = False
    for a in args:
        ca = a.strip("'\"")
        if skip_next:
            skip_next = False
            continue
        if re.fullmatch(r"(?i)(?:-[a-z]*c|-command|/c)", ca):
            return False
        if ca in ("-o", "+o", "--rcfile", "--init-file"):
            skip_next = True
            continue
        if ca == "--" or ca.startswith(("-", "+")) or ca.startswith(("<", ">")):
            continue
        return False
    return True


def _shell_segments_tokens(cmd):
    """Split `cmd` into segments of raw tokens (preserving quotes and backslashes on each token), honoring single/double
    quotes, escapes, `#` comments and heredoc bodies, while still splitting unescaped `$(` and backticks inside double
    quotes. Fails closed to `SEG_SPLIT.split(cmd)` on unclosed quotes."""
    segs, cur_seg, cur_tok = [], [], []
    i, n, q, word_start = 0, len(cmd), "", True
    pending = []  # FIFO list of (delim, quoted, strip_tabs)

    def flush_tok():
        if cur_tok:
            cur_seg.append("".join(cur_tok))
            cur_tok.clear()

    def flush_seg():
        flush_tok()
        if cur_seg:
            segs.append(list(cur_seg))
            cur_seg.clear()

    while i < n:
        c = cmd[i]
        if q == "'":
            cur_tok.append(c)
            if c == "'":
                q = ""
            i += 1
            word_start = False
            continue
        if q == '"':
            if c == "\\" and i + 1 < n:
                cur_tok.append(cmd[i:i + 2])
                i += 2
                continue
            if c == "$" and cmd[i + 1:i + 2] == "(":
                flush_seg()
                j = _subst_end(cmd, i + 2)
                inner = cmd[i + 2:j - 1] if cmd[j - 1:j] == ")" else cmd[i + 2:]
                segs.extend(_shell_segments_tokens(inner))
                i = j
                continue
            if c == "`":
                flush_seg()
                j = i + 1
                while j < n and cmd[j] != "`":
                    j += 2 if cmd[j] == "\\" else 1
                segs.extend(_shell_segments_tokens(cmd[i + 1:j]))
                i = j + 1
                continue
            cur_tok.append(c)
            if c == '"':
                q = ""
            i += 1
            word_start = False
            continue
        if c == "\\" and i + 1 < n:
            cur_tok.append(cmd[i:i + 2])
            i += 2
            word_start = False
            continue
        if c in "'\"":
            q = c
            cur_tok.append(c)
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<"):
            m = _HEREDOC_RE.match(cmd, i)
            if m:
                strip_t = bool(m.group(1))
                quoted_h = bool(m.group(2) or m.group(4))
                delim = m.group(3) or m.group(4) or m.group(5)
                pending.append((delim, quoted_h, strip_t))
                cur_tok.append(m.group(0))
                i = m.end()
                word_start = False
                continue
        if c == "\n" and pending:
            flush_seg()
            lines = cmd[i + 1:].split("\n")
            pos = 0
            for delim, quoted_h, strip_t in pending:
                end = next((k for k in range(pos, len(lines))
                            if (lines[k].lstrip("\t").rstrip("\r") if strip_t else lines[k].rstrip("\r")) == delim), None)
                if end is None:
                    pos = -1
                    break
                body = "\n".join(lines[pos:end])
                if not quoted_h and ("$(" in body or "`" in body):
                    _, bodies = subst_mask(body)
                    for b in bodies:
                        segs.extend(_shell_segments_tokens(b))
                pos = end + 1
            pending.clear()
            if pos >= 0:
                i += 1 + sum(len(l) + 1 for l in lines[:pos])
                word_start = True
                continue
            i += 1
            word_start = True
            continue
        if c in " \t\r":
            flush_tok()
            i += 1
            word_start = True
            continue
        if c == "\n" or c == ";":
            flush_seg()
            i += 1
            word_start = True
            continue
        if cmd[i:i + 2] in ("||", "&&", "|&", "<(", ">("):
            flush_seg()
            i += 2
            word_start = True
            continue
        if c == "$" and cmd[i + 1:i + 2] == "(":
            flush_seg()
            j = _subst_end(cmd, i + 2)
            inner = cmd[i + 2:j - 1] if cmd[j - 1:j] == ")" else cmd[i + 2:]
            segs.extend(_shell_segments_tokens(inner))
            i = j
            word_start = False
            continue
        if c == "`":
            flush_seg()
            j = i + 1
            while j < n and cmd[j] != "`":
                j += 2 if cmd[j] == "\\" else 1
            segs.extend(_shell_segments_tokens(cmd[i + 1:j]))
            i = j + 1
            word_start = False
            continue
        if c == "|":
            flush_seg()
            i += 1
            word_start = True
            continue
        if c == "&":
            prev = cmd[i - 1] if i > 0 else ""
            nxt = cmd[i + 1] if i + 1 < n else ""
            if prev not in "<>" and nxt not in ">&":
                flush_seg()
                i += 1
                word_start = True
                continue
        if c in "({" and word_start and i + 1 < n and (cmd[i + 1].isspace() or cmd[i + 1].isalnum() or cmd[i + 1] in "_./'\""):
            flush_seg()
            i += 1
            word_start = True
            continue
        cur_tok.append(c)
        i += 1
        word_start = False
    if q:
        return [s.strip().split() for s in SEG_SPLIT.split(cmd) if s.strip()]
    flush_seg()
    return segs


def _unquoted_redirects(cmd):
    """Extract raw target tokens of unquoted `>` / `>>` / `>|` / `&>` / `2>` redirections, recursing into command
    substitutions (`$(...)`, backticks — including inside double quotes and unquoted heredocs), ignoring literal
    quotes, comments, quoted heredoc bodies, and fd-duplications (`2>&1`, `>&-`). Falls back to regex on unclosed quotes."""
    targets, i, n, q, word_start, pending = [], 0, len(cmd), "", True, []
    while i < n:
        c = cmd[i]
        if q == "'":
            if c == "'":
                q = ""
            i += 1
            word_start = False
            continue
        if q == '"':
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c == "$" and cmd[i + 1:i + 2] == "(":
                j = _subst_end(cmd, i + 2)
                inner = cmd[i + 2:j - 1] if cmd[j - 1:j] == ")" else cmd[i + 2:]
                targets.extend(_unquoted_redirects(inner))
                i = j
                continue
            if c == "`":
                j = i + 1
                while j < n and cmd[j] != "`":
                    j += 2 if cmd[j] == "\\" else 1
                targets.extend(_unquoted_redirects(cmd[i + 1:j]))
                i = j + 1
                continue
            if c == '"':
                q = ""
            i += 1
            word_start = False
            continue
        if c == "\\" and i + 1 < n:
            i += 2
            word_start = False
            continue
        if c in "'\"":
            q = c
            i += 1
            word_start = False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "$" and cmd[i + 1:i + 2] == "(":
            j = _subst_end(cmd, i + 2)
            inner = cmd[i + 2:j - 1] if cmd[j - 1:j] == ")" else cmd[i + 2:]
            targets.extend(_unquoted_redirects(inner))
            i = j
            word_start = False
            continue
        if c == "`":
            j = i + 1
            while j < n and cmd[j] != "`":
                j += 2 if cmd[j] == "\\" else 1
            targets.extend(_unquoted_redirects(cmd[i + 1:j]))
            i = j + 1
            word_start = False
            continue
        if cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<"):
            m = _HEREDOC_RE.match(cmd, i)
            if m:
                strip_t = bool(m.group(1))
                quoted_h = bool(m.group(2) or m.group(4))
                delim = m.group(3) or m.group(4) or m.group(5)
                pending.append((delim, quoted_h, strip_t))
                i = m.end()
                word_start = False
                continue
        if c == "\n" and pending:
            lines = cmd[i + 1:].split("\n")
            pos = 0
            for delim, quoted_h, strip_t in pending:
                end = next((k for k in range(pos, len(lines))
                            if (lines[k].lstrip("\t").rstrip("\r") if strip_t else lines[k].rstrip("\r")) == delim), None)
                if end is None:
                    pos = -1
                    break
                body = "\n".join(lines[pos:end])
                if not quoted_h and ("$(" in body or "`" in body):
                    _, bodies = subst_mask(body)
                    for b in bodies:
                        targets.extend(_unquoted_redirects(b))
                pos = end + 1
            pending.clear()
            if pos >= 0:
                i += 1 + sum(len(l) + 1 for l in lines[:pos])
                word_start = True
                continue
            i += 1
            word_start = True
            continue
        if c == ">":
            prev = cmd[i - 1] if i > 0 else ""
            if prev not in "<=-":
                j = i + 1
                if j < n and cmd[j] in ">|":
                    j += 1
                is_amp = False
                if j < n and cmd[j] == "&":
                    is_amp = True
                    j += 1
                while j < n and cmd[j] in " \t":
                    j += 1
                # read one shell target word (honoring quotes and backslash-escapes)
                tok, tq = [], ""
                while j < n:
                    ch = cmd[j]
                    if tq == "'":
                        tok.append(ch)
                        if ch == "'":
                            tq = ""
                        j += 1
                    elif tq == '"':
                        if ch == "\\" and j + 1 < n:
                            tok.append(cmd[j:j + 2])
                            j += 2
                        else:
                            tok.append(ch)
                            if ch == '"':
                                tq = ""
                            j += 1
                    else:
                        if ch == "\\" and j + 1 < n:
                            tok.append(cmd[j:j + 2])
                            j += 2
                        elif ch in "'\"":
                            tq = ch
                            tok.append(ch)
                            j += 1
                        elif ch in " \t\r\n;|&()<>":
                            break
                        else:
                            tok.append(ch)
                            j += 1
                raw_t = "".join(tok)
                if raw_t and not (is_amp and re.fullmatch(r"\d+|-", raw_t)):
                    targets.append(raw_t)
                i = j
                word_start = False
                continue
        i += 1
        word_start = c in " \t\r\n|&;()<>"
    if q:
        return [m.group(1) for m in re.finditer(r"(?<![<>=\-])(?:\d|&)?>{1,2}\|?[ \t]*([^\s;|&()<>]+)", cmd)]
    return targets


def _seg_words(seg):
    """The words of one shell segment from its program on: env assignments, sudo/env/exec and shell keywords in front taken off."""
    toks = list(seg) if isinstance(seg, list) else seg.strip().split()
    while toks and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0])
                    or toks[0].strip("'\"").lstrip("\\") in ("env", "exec", "sudo", "time", "nice", "nohup", "command", "builtin",
                                                               "then", "else", "elif", "do", "if", "while", "until", "!", "&")):
        if toks[0].strip("'\"").lstrip("\\") in OPT_WRAPPERS and len(toks) > 1 and toks[1].strip("'\"").startswith("-"):
            break  # `env -u cat docker`: an option's value would pass for the program, so the wrapper is the head
        toks = toks[1:]
    return toks


def segments(cmd):
    """(head, args, raw head) for every shell segment: head = basename, lower case, no .exe, env assignments and sudo/env/exec stripped."""
    out = []
    for seg in _shell_segments_tokens(cmd):
        toks = _seg_words(seg)
        if not toks:
            continue
        raw = re.sub(r"['\"]", "", toks[0].lstrip("({"))  # "g"it and 'git' are git
        head = re.sub(r"\.exe$", "", raw.replace("\\", "/").rsplit("/", 1)[-1].lower())
        if head:
            out.append((head, toks[1:], raw))
        if not re.fullmatch(r"[A-Za-z]:(?:\\[\w .()-]+)+", raw):
            plain = re.sub(r"\.exe$", "", raw.replace("\\", "").rsplit("/", 1)[-1].lower())  # g\it is git too, to a POSIX shell
            if plain and plain != head:
                out.append((plain, toks[1:], raw))
    return out


SUBST = "\x03"  # stands for a `$(...)` or backtick span: a word a command makes when the line runs, so the guard can't read it
# The commands that may take such a word: they print or compare text, or read the files they name. Never a command that
# writes, changes folder, runs a program or a kit script, or git (the word could be its subcommand, or `--output=<file>`).
SUBST_OK = {"echo", "printf", "test", "[", "[[", "true", "false", ":", "for", "case", "cat", "head", "tail", "wc", "ls", "dir",
            "grep", "egrep", "fgrep", "diff", "stat", "file", "basename", "dirname", "sleep", "date"}
SUBST_MSG = ("`$(...)` and backticks put a word on the line that the guard can't read: {0}. Agents use them only to set a variable, "
             "or as text for echo, printf, test and the commands that read files (cat, grep, head, tail, ls, wc, diff). Run the "
             "inner command on its own first, then write its output out on the line.")


def _subst_end(cmd, i):
    """The index just past the `)` that closes a `$(` whose text starts at `i` (quotes and nested parentheses followed);
    the end of the line when it never closes."""
    depth, n, q = 1, len(cmd), ""
    while i < n:
        c = cmd[i]
        if c == "\\" and q != "'":
            i += 2
            continue
        if q:
            if c == q:
                q = ""
        elif c in "'\"":
            q = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return n


def subst_mask(cmd):
    """(text, bodies): the line with every `$(...)` and backtick span outside single quotes replaced by SUBST, and the
    spans' own text. Read the way a shell reads it: nothing starts inside single quotes, a comment or a here-document
    with a quoted end word (that text is input, never run); inside double quotes a substitution still runs."""
    out, bodies, i, n, q, word_start, pending = [], [], 0, len(cmd), "", True, None
    while i < n:
        c = cmd[i]
        if q == "'":
            q = "" if c == "'" else q
            out.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            out.append(cmd[i:i + 2])
            i, word_start = i + 2, False
            continue
        if c == "`":
            j = i + 1
            while j < n and cmd[j] != "`":
                j += 2 if cmd[j] == "\\" else 1
            bodies.append(cmd[i + 1:j])
            out.append(SUBST)
            i, word_start = j + 1, False
            continue
        if c == "$" and cmd[i + 1:i + 2] == "(":
            j = _subst_end(cmd, i + 2)
            bodies.append(cmd[i + 2:j - 1] if cmd[j - 1:j] == ")" else cmd[i + 2:])
            out.append(SUBST)
            i, word_start = j, False
            continue
        if q == '"':
            q = "" if c == '"' else q
            out.append(c)
            i += 1
            continue
        if c in "'\"":
            q = c
            out.append(c)
            i, word_start = i + 1, False
            continue
        if c == "#" and word_start:  # a comment runs to the end of the line; a quote inside it opens nothing
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and cmd[i - 1:i] != "<" and (m := re.match(r"<<-?[ \t]*(?:(['\"])([^\s'\";|&<>()]+)\1|\\([^\s'\";|&<>()]+))", cmd[i:])):
            pending = m.group(2) or m.group(3)
            out.append("<<H")
            i, word_start = i + m.end(), False
            continue
        if c == "\n" and pending:
            lines = cmd[i + 1:].split("\n")
            end = next((k for k, l in enumerate(lines) if l.strip() == pending), None)
            pending = None
            if end is not None:  # no end line: nothing is skipped, and every line after is read as a command
                i += 1 + sum(len(l) + 1 for l in lines[:end + 1])
                out.append("\n")
                word_start = True
                continue
        out.append(c)
        i, word_start = i + 1, c in " \t\n|&;()<>"
    return "".join(out), bodies


def subst_refusal(cmd, depth=0):
    """Why an agent's command is refused for a command substitution, or None. The checks below read the words on the
    line; `tee $(printf "%s/gate.sh" scripts)` has none to read (the split at `$(` leaves `tee` without an argument). So
    the line is read once more before that split, each substitution standing in as one word: it may not be the program,
    a redirect target, or an argument of any command outside SUBST_OK. What runs inside a substitution is judged the
    same way, and by every other check as a command of its own."""
    if "$(" not in cmd and "`" not in cmd:
        return None
    text, bodies = subst_mask(cmd)
    if SUBST in text:
        if re.search(r"(?<![<=\-])(?:\d|&)?>{1,2}\|?[ \t]*[\"']?[^\s;|&()<>]*" + SUBST, text):
            return SUBST_MSG.format("here it names the file a redirect writes")
        for head, args, raw in segments(text):
            if SUBST in raw:
                return SUBST_MSG.format("here it is the program itself")
            if head not in SUBST_OK and any(SUBST in a for a in args):
                return SUBST_MSG.format(f"here it is an argument of `{raw}`, which writes, changes folder, or runs a program")
    for b in bodies:
        r = SUBST_MSG.format("nested too deep to follow") if depth >= 4 else subst_refusal(b, depth + 1)
        if r:
            return r
    return None


_PLAIN_WIN_EXE_RE = re.compile(
    r'^(?:"[A-Za-z]:(?:[/\\][\w .()-]+)+"|\'[A-Za-z]:(?:[/\\][\w .()-]+)+\'|[A-Za-z]:(?:\\[\w.()-]+)+)$'
)


def obscured_heads(cmd):
    """The programs on a line whose name is written with a quote or a backslash in it (`s""ed`, `g\\it`): what a shell
    still runs under its plain name, as written."""
    out = []
    for seg in _shell_segments_tokens(cmd):
        toks = _seg_words(seg)
        w = toks[0].lstrip("({") if toks else ""
        if w and re.search(r"['\"\\]", w) and re.search(r"[A-Za-z]", w) and not _PLAIN_WIN_EXE_RE.match(w):
            out.append(w)
    return out


LOCAL_URL = re.compile(r"^https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|host\.docker\.internal)(?::\d{1,5})?(?:[/?#]\S*)?$", re.I)
# What an agent's curl or wget may carry besides one or more local URLs. Anything else is refused: an option that
# is not on these lists may redirect the request, read a config file, or write a file.
NET_PLAIN = {"curl": {"--silent", "--show-error", "--include", "--head", "--fail", "--verbose", "--insecure", "--compressed", "--get", "--no-progress-meter"},
             "wget": {"--quiet", "--spider", "--server-response", "--no-verbose"}}
NET_SHORT = {"curl": "sSiIfvkG", "wget": "qS"}
NET_VALUE = {"curl": {"-X", "--request", "-H", "--header", "-d", "--data", "--data-raw", "--json", "-m", "--max-time", "--connect-timeout",
                      "--retry", "-w", "--write-out", "-u", "--user", "-A", "--user-agent", "-o", "--output"},
             "wget": {"-O", "--output-document", "-T", "--timeout", "-t", "--tries", "--header", "--post-data", "--method"}}
NET_SINK = {"-o", "--output", "-O", "--output-document"}  # may only discard: `-o /dev/null`, `-O -`
# curl's write-out format: plain text and these fields only
WRITE_OUT_OK = re.compile(r"(?:%\{(?:http_code|response_code|http_version|time_total|time_connect|time_starttransfer|time_namelookup"
                          r"|size_download|size_upload|size_header|speed_download|content_type|num_redirects|exitcode|method)\}"
                          r"|\\[nrt]|[\w :,.=/|\-\[\]])*")


def local_only(args, head="curl"):
    """True when an agent's curl/wget line is a plain request to this machine: local URLs only, and only options
    from the short allowlist above. Every other network tool, option or argument is refused."""
    if head not in NET_PLAIN:
        return False
    if any(c in " ".join(args) for c in "$`"):
        return False  # a variable or a command could turn one local address into two words
    try:
        import shlex
        toks = shlex.split(" ".join(args), posix=True)
    except ValueError:
        return False  # quoting the guard can't follow
    urls, i = 0, 0
    while i < len(toks):
        t = toks[i]
        i += 1
        if not t.startswith("-") or t == "-":
            if not LOCAL_URL.match(t):
                return False
            urls += 1
            continue
        name, eq, val = t.partition("=")
        if name in NET_PLAIN[head] and not eq:
            continue
        if re.fullmatch("-[" + NET_SHORT[head] + "]+", t):
            continue
        if head == "wget" and t in ("-qO-", "-O-"):
            continue
        if name in NET_VALUE[head]:
            if not eq:
                if i >= len(toks):
                    return False
                val = toks[i]
                i += 1
            if name in NET_SINK and val.lower() not in ("/dev/null", "-", "nul", "$null"):
                return False
            if name not in NET_SINK and val.startswith("@"):
                return False  # @file reads a file into the request
            if name in ("-w", "--write-out") and not WRITE_OUT_OK.fullmatch(val):
                return False  # a write-out format can name a file to write (%output{...}) or dump headers
            continue
        return False
    return urls > 0


SECRET_FILES = re.compile(r"(?:^|[\s'\"=/<(:{,])(?:\.env(?!\.(?:example|sample|template|dist)\b)(?:\.[\w.-]+)?(?=$|[\s'\";|&)<>},])"
                          r"|\.ssh/|\.aws/|\.npmrc\b|\.netrc\b|id_(?:rsa|ed25519|ecdsa)\b|[\w.-]+\.pem\b|credentials\.json\b)")


# The gate stamp, its key and the approval locks, as an agent's command might name them.
STATE_NAMED = re.compile(r"(?i)gate\.key|\.gate-pass|\.attempts\b|\.tasks/edits-|\.factory/(?:trust|skills)\.json|\.tasks/probe/\.approved"
                         r"|\.tasks/[\w.\-]+\.red\b|\.tasks/reviews\.log|\.tasks/telemetry\.jsonl|\.tasks/\.kit-notes\b|\.deps-ok\b")
# The per-user folder that holds the key (`~/.factory`), however the home folder is spelled.
HOME_STATE = re.compile(r"(?i)(?:~[\w.-]*|\$\{?(?:HOME|USERPROFILE|HOMEPATH)\}?|%(?:USERPROFILE|HOMEPATH)%|\$env:(?:USERPROFILE|HOMEPATH)"
                        r"|(?:[a-z]:|/[a-z]|/mnt/[a-z])?/+(?:users|home)/+[^/\s]+|/root)/+\.factory(?=$|[/\s;|&)<>}'\",])")
STATE_DOT_NAMES = (".factory", ".gate-pass", ".attempts", ".approved", ".deps-ok", ".kit-notes")


def brace_forms(token, cap=32):
    """What a shell's brace expansion makes of `token`: a{b,c}d -> abd, acd."""
    todo, done = [token], []
    while todo and len(done) + len(todo) <= cap:
        t = todo.pop()
        m = re.search(r"\{([^{}]*,[^{}]*)\}", t)
        if m:
            todo += [t[:m.start()] + alt + t[m.end():] for alt in m.group(1).split(",")]
        else:
            done.append(t)
    return done + todo


def state_reached(cmd):
    """True when an agent's command reaches the gate stamp, its key or an approval lock: named in any spelling a shell
    accepts (quoted, escaped, either path style, a brace list), through the per-user folder that holds the key, or by a
    wildcard that could expand to them. A text check: a strong filter, not a wall (docs/guide.md in the mandos repo)."""
    if re.search(r"(?i)FACTORY_LOCK_DIR|\bdotglob\b|\bglobdots\b|\bglob_dots\b", cmd):
        return True  # where the key lives, and the shell options that let `*` match a hidden name
    bare = re.sub(r"['\"^`]", "", cmd)
    for text in (cmd, bare.replace("\\", ""), re.sub(r"\\+", "/", bare)):
        for token in re.split(r"[\s;&|()<>=]+", text):
            for form in (brace_forms(token) if token else ()):
                if STATE_NAMED.search(form) or HOME_STATE.search(form):
                    return True
                comps = [c.lower() for c in form.split("/") if c]
                for i, c in enumerate(comps):
                    if not re.search(r"[*?\[]", c):
                        continue
                    if c.startswith("."):
                        # a wildcard matches a hidden name only with the dot spelled out, and only where the folders before
                        # it can lead there: none, the repo's .tasks, steps up, the home folder, an absolute path. That
                        # keeps `sed s/.*=//` and `grep foo.*bar` out of it.
                        leads = form.startswith(("/", "~")) or re.match(r"(?i)^[a-z]:", form) or all(
                            b in (".", "..", ".tasks") or b.startswith(("~", "$", "%")) for b in comps[:i])
                        if leads and any(fnmatch.fnmatchcase(n, c) for n in STATE_DOT_NAMES):
                            return True
                    elif fnmatch.fnmatchcase("gate.key", c) and (".factory" in comps or re.search(r"gate|key", c)
                                                                  or ("." in c and c not in ("*.*", ".*"))):
                        return True
    return False


# `device.sh open` and `adb.sh open`: a web address makes the test device fetch it, so for an agent it has to be on
# this machine or this network. Any other scheme is the app's own deep link.
OPEN_NEVER = {"intent", "file", "content", "javascript", "data", "market", "blob", "ftp", "about", "view-source"}


def opens_local(target):
    """True when opening `target` on the test device stays off the internet: an app id, the app's own deep link
    (`myapp://settings`), or a web address on this machine or this network. A link that carries a web address inside it
    (a dev client's `?url=`) is judged by that address too; a variable can't be judged and counts as remote."""
    from urllib.parse import unquote
    t = target.strip("'\"")
    if "$" in t or "`" in t:
        return False
    m = re.match(r"^([a-z][a-z0-9+.-]*):", t, re.I)
    if not m:
        return True
    if m.group(1).lower() in OPEN_NEVER:
        return False
    from urllib.parse import urlsplit
    for url in re.findall(r"(?i)\b(?:https?|wss?|exps?|ftp)://[^\s&]*", unquote(unquote(t)).replace("\\", "/")):
        try:
            parts = urlsplit(url)
            parts.port  # a port that is not a number raises
        except ValueError:
            return False
        if not local_host(parts.hostname):
            return False
    return True


WEB_URL = re.compile(r"^http://(127\.0\.0\.1|localhost|\[::1\])(?::(\d{1,5}))?(?:[/?#][^\s\"'<>`{}|\\^\[\]@]*)?$")


def web_local(url):
    """True only for a loopback web address that `scripts/web.sh` may open: http on 127.0.0.1, localhost or [::1], an
    optional port 1-65535, no user part. The same rule web.sh enforces itself."""
    m = WEB_URL.match(url.strip("'\""))
    return bool(m) and not ("$" in url or "`" in url) and (m.group(2) is None or 1 <= int(m.group(2)) <= 65535)


def _has_top_eq(s):
    """True when `s` contains an `=` outside `[...]` attribute brackets and quotes."""
    d, q, i, n = 0, "", 0, len(s)
    while i < n:
        c = s[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = ""
        elif c in "'\"":
            q = c
        elif c == "[":
            d += 1
        elif c == "]" and d > 0:
            d -= 1
        elif c == "=" and d == 0:
            return i > 0
        i += 1
    return False


def web_args_local(args):
    """True when `scripts/web.sh shot|audit <args...>` opens only explicit loopback URLs and safe relative `--paths`."""
    if len(args) < 4 or not web_local(args[2]):
        return False
    i = 3
    while i < len(args):
        tok = args[i]
        clean = tok.strip("'\"")
        if clean == "--login-url":
            if i + 1 >= len(args) or not web_local(args[i + 1]):
                return False
            i += 2
            continue
        if clean.startswith("--login-url="):
            if not web_local(clean.split("=", 1)[1]):
                return False
            i += 1
            continue
        if clean in ("--paths",):
            if i + 1 >= len(args):
                return False
            raw_p = args[i + 1].strip("'\"")
            if not raw_p or "$" in raw_p or "`" in raw_p:
                return False
            if any(not p.startswith("/") or p.startswith("//") or "@" in p or "\\" in p for p in raw_p.split(",")):
                return False
            i += 2
            continue
        if clean.startswith("--paths="):
            raw_p = clean.split("=", 1)[1]
            if not raw_p or "$" in raw_p or "`" in raw_p:
                return False
            if any(not p.startswith("/") or p.startswith("//") or "@" in p or "\\" in p for p in raw_p.split(",")):
                return False
            i += 1
            continue
        if clean == "--fill":
            if i + 1 >= len(args):
                return False
            v1 = args[i + 1].strip("'\"")
            i += 2 if _has_top_eq(v1) else 3
            if i > len(args):
                return False
            continue
        if clean in ("--click", "--press", "--theme", "--viewport", "--viewports", "--wait-ms", "--save-auth", "--auth"):
            if i + 1 >= len(args):
                return False
            if clean in ("--save-auth", "--auth") and not NAME_OK.match(args[i + 1].strip("'\"")):
                return False
            i += 2
            continue
        if clean.startswith(("--fill=", "--click=", "--press=", "--theme=", "--viewport=", "--viewports=", "--wait-ms=")):
            i += 1
            continue
        if clean.startswith(("--save-auth=", "--auth=")):
            if not NAME_OK.match(clean.split("=", 1)[1]):
                return False
            i += 1
            continue
        if re.match(r"^[a-z][a-z0-9+.-]*:", clean, re.I) and not web_local(tok):
            return False
        i += 1
    return True


def local_host(host):
    """True for this machine and this network: localhost, a loopback or private address. A name, a public address, a
    link-local one (169.254.x.x) or a number in another notation is not."""
    import ipaddress
    h = (host or "").strip("[]").lower()
    if h in ("localhost", "host.docker.internal"):
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    return (ip.is_loopback or ip.is_private or ip.is_unspecified) and not ip.is_link_local


# The documents in `.tasks/` are the leader's, except an agent's own (AGENT_FILE_RE, the list the file tools use): the
# task file, the device check list and the review pack are what an agent is judged by, and `.tasks/` is not in git, so
# a change there would never show in a diff. For an agent's shell they are read-only. Scratch output (.out, .log) is free.
TASK_READERS = KIT_READ_HEADS - {"bash", "sh", "python", "python3", "py"}
TASK_REMOVERS = {"rm", "mv", "rmdir", "del", "rd", "erase", "remove-item", "move-item", "ri", "mi", "rename-item"}


def leader_task_paths(text):
    """The leader's documents in `.tasks/` that `text` names: every .md and .mmd there that is not an agent's own file,
    and a wildcard that could reach one."""
    plain = re.sub(r"\\+", "/", re.sub(r"['\"^`]", "", text))
    out = []
    for m in re.finditer(r"(?i)(?:^|[\s=(:<>/])(\.tasks/[^\s;|&)<>]+)", plain):
        p = ".tasks/" + re.sub(r"/+", "/", m.group(1)[7:])
        name = p[7:]
        if "/" not in name and (name.lower().endswith((".md", ".mmd")) or re.search(r"[*?\[{]", name)) and not AGENT_FILE_RE.match(p):
            out.append(p)
    return out


GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix", "--config-env"}
COMMIT_VALUE_LONG = {"--message", "--file", "--author", "--date", "--template", "--reuse-message", "--reedit-message", "--fixup",
                     "--squash", "--cleanup", "--trailer", "--pathspec-from-file"}


GIT_REDIRECT_ENV = re.compile(r"(?:^|[\s;&|(`])(?:export\s+|env\s+(?:-\S+\s+)*)?(?:GIT_CONFIG_[A-Z0-9_]+|GIT_DIR|GIT_WORK_TREE|GIT_EXEC_PATH)=")
SHELL_HEADS = {"sh", "bash", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd"}


def commit_skips_hooks(cmd, depth=0):
    """True when a git command in `cmd` would run without this repository's hooks, and so without the gate: `git commit`
    with --no-verify (any prefix git accepts) or -n, alone or inside a group of short flags (`-nm`, `-an`); git given a
    hooks path or other config on its command line or through its environment; `git config` pointing core.hooksPath
    anywhere but .githooks; or any of those inside a shell started with -c. The words of a commit message are not
    flags: the command is read the way a shell splits it."""
    import shlex
    if GIT_REDIRECT_ENV.search(cmd):
        return True
    try:
        toks = shlex.split(cmd, posix=True)
    except ValueError:
        toks = cmd.split()
    for i, t in enumerate(toks):
        base = re.sub(r"\.exe$", "", t.replace("\\", "/").rsplit("/", 1)[-1].lower())
        if base in SHELL_HEADS and depth < 3:  # bash -c "git commit -n": read the inner command the same way
            for k in range(i + 1, min(i + 5, len(toks) - 1)):
                if re.fullmatch(r"(?i)-[a-z]*c|-command|/c", toks[k]) and commit_skips_hooks(toks[k + 1], depth + 1):
                    return True
        if base != "git":
            continue
        j = i + 1
        while j < len(toks) and toks[j].startswith("-"):
            nxt = toks[j + 1] if j + 1 < len(toks) else ""
            if re.match(r"(?i)^(-c|--config-env)", toks[j]) and re.search(r"(?i)core\.hookspath", toks[j] + " " + nxt):
                return True
            j += 2 if toks[j] in GIT_VALUE_OPTS else 1
        if j < len(toks) and toks[j] == "config":
            rest = toks[j + 1:]
            at = next((n for n, a in enumerate(rest) if a.lower() == "core.hookspath"), None)
            reads = any(a in ("--get", "--get-all", "--get-regexp", "--show-origin", "--list", "-l") for a in rest)
            if at is not None and not reads and (rest[at + 1:at + 2] != [".githooks"] or "--unset" in rest):
                return True
        if j >= len(toks) or toks[j] != "commit":
            continue
        k = j + 1
        while k < len(toks) and toks[k] not in ("--", "&&", "||", ";", "|", "&"):
            a = toks[k]
            if re.fullmatch(r"--no-veri[a-z]*", a):
                return True
            if a.startswith("--") or not re.fullmatch(r"-[A-Za-z].*", a):
                k += 2 if a in COMMIT_VALUE_LONG else 1
                continue
            step = 1
            for n, ch in enumerate(a[1:], 1):
                if ch == "n":
                    return True
                if ch in "mFCct":  # this option takes a value: the rest of the group, or the next word
                    step = 2 if n == len(a) - 1 else 1
                    break
                if ch in "Su":     # an optional value, written against the letter
                    break
            k += step
    return False


def hooks_path_ok(root, hp):
    """core.hooksPath points at this repository's .githooks: `.githooks`, or the same folder written out in full."""
    hp = (hp or "").strip()
    if hp == ".githooks":
        return True
    if not hp:
        return False
    try:
        return Path(os.path.realpath(hp if os.path.isabs(hp) else str(Path(root) / hp))) == Path(os.path.realpath(str(Path(root) / ".githooks")))
    except OSError:
        return False


REQUIRED_HOOKS = ("pre-commit", "commit-msg")  # without the first no commit is gated, without the second no message is checked


def hooks_missing(root):
    """The kit's git hooks that are not there: git runs nothing for a hook it can't find, and says nothing."""
    d = Path(root) / ".githooks"
    return [h for h in REQUIRED_HOOKS if not (d / h).is_file()]


def hooks_not_executable(root, husky=False):
    """The git hooks that git would skip: on macOS and Linux it ignores a hook without the executable bit, with only a hint.
    husky=True: the repo's own .husky/pre-commit and .husky/commit-msg, which git starts itself when core.hooksPath is .husky."""
    if os.name == "nt":
        return []
    d = Path(root) / (".husky" if husky else ".githooks")
    names = REQUIRED_HOOKS if husky else ("pre-commit", "pre-merge-commit", "commit-msg")
    return [h for h in names if (d / h).is_file() and not os.access(str(d / h), os.X_OK)]


def husky_not_executable(root, hp):
    """A husky repo's own hook files without the executable bit. husky 9 points core.hooksPath at `.husky/_`, whose
    wrappers start the files with sh: there the bit doesn't matter, and nothing is listed."""
    if re.search(r"(?:^|[/\\])\.husky[/\\]_[/\\]?$", (hp or "").strip()):
        return []
    return hooks_not_executable(root, husky=True)


def hooks_problem(root):
    """Why a commit now would skip the gate, or None when git runs this repository's hooks: core.hooksPath points at
    .githooks, the hooks are there and each can be executed; or the repo uses husky and its hook files can be (as doctor checks)."""
    hp = git(root, "config", "--get", "core.hooksPath")[1].strip()
    direct = hooks_path_ok(root, hp)
    if not direct and not (Path(root) / ".husky").is_dir():
        return ("This repository's git hooks are not active (core.hooksPath is not .githooks), so a commit now would skip "
                "the gate. Run `git config core.hooksPath .githooks` first.")
    miss = hooks_missing(root)
    if miss:
        return (f"the kit's git hook(s) {', '.join('.githooks/' + h for h in miss)} are missing, so a commit now would skip the gate or "
                "the message check. Put them back first (`git checkout -- .githooks`, or `python scripts/factory.py upgrade <kit folder> --apply`).")
    nx = hooks_not_executable(root) if direct else husky_not_executable(root, hp)
    if nx:
        d = ".githooks" if direct else ".husky"
        return (f"git skips hooks without the executable bit ({', '.join(nx)}), so a commit now would skip the gate. Run "
                f"`chmod +x {' '.join(d + '/' + h for h in nx)}` first.")
    return None


def hooks_active(root):
    return hooks_problem(root) is None


# With a box, an agent runs a fixed set of programs on this machine: reading, plain file handling, read-only git and the
# kit's own scripts. Everything else goes through the box. A list of what is allowed, because a list of what is refused
# always misses a program that can start another one. More names for one repo: "box_host_allow" in .factory.json.
BOX_HOST_OK = {
    "cat", "head", "tail", "wc", "ls", "dir", "stat", "file", "diff", "cmp", "comm", "sha256sum", "md5sum", "grep", "egrep", "fgrep", "rg",
    "find", "sort", "uniq", "cut", "tr", "nl", "tac", "rev", "paste", "column", "fold", "expand", "unexpand", "fmt", "strings",
    "seq", "tee", "echo", "printf", "true", "false", "test", "[", "[[",
    "pwd", "cd", "pushd", "popd", "which", "where", "type", "basename", "dirname", "realpath", "readlink", "date", "sleep", "wait", "mkdir",
    "touch", "cp", "mv", "rm", "rmdir", "chmod", "sed", "git", "jq", "curl", "wget", "du", "df", "tree", "od", "xxd", "hexdump",
    "base64", "uname", "whoami", "id", "hostname", "exit", "return", "break", "continue", "shift", "set", "unset", "read", ":", "expr",
    "for", "case", "esac", "fi", "done", "in", "}", "]]",
    # PowerShell and cmd
    "get-content", "gc", "select-string", "sls", "get-childitem", "gci", "test-path", "set-location", "sl", "get-location", "write-output",
    "write-host", "select-object", "select", "measure-object", "measure", "sort-object", "where-object", "foreach-object", "get-item",
    "out-null", "out-string", "new-item", "ni", "remove-item", "ri", "copy-item", "move-item", "mi", "rename-item", "set-content",
    "add-content", "out-file", "join-path", "split-path", "resolve-path", "get-date", "start-sleep", "compare-object", "get-filehash",
    "convertfrom-json", "convertto-json", "format-list", "format-table", "findstr", "copy", "move", "del", "md", "rd", "erase"}
BOX_WRAPPERS = {"timeout"}  # xargs and stdbuf are not: their option values hide which program runs (`xargs -I cat curl ...`)
BOX_MSG = ("`{0}` isn't one of the programs an agent runs on this machine in a repo with a box (reading and plain file commands, "
           "read-only git, the kit's scripts). Run it in the box: `bash scripts/box.sh run \"<cmd>\"`, or use the Read, Edit and Write tools.")


def mask_quotes(cmd):
    """The command with quoted text replaced by a placeholder, so `grep "a|b" f` is one command and not two. Text a shell
    could still run stays visible: a double-quoted string holding unescaped `$(`, and everything when the quoting is of a kind this
    scanner doesn't follow exactly (then the whole command is judged as written, which refuses more, never less)."""
    if "`" in cmd or "<#" in cmd:
        return cmd
    out, i, n, pending, word_start = [], 0, len(cmd), None, True
    while i < n:
        c = cmd[i]
        if c == "\\" and i + 1 < n:
            out.append(cmd[i:i + 2])
            i, word_start = i + 2, False
        elif c == "'":
            j = cmd.find("'", i + 1)
            if j < 0:
                return cmd
            tok_q = cmd[i:j + 1]
            out.append(re.sub(r"[\\/]+", "/", cmd[i + 1:j]).replace(" ", "_") if _PLAIN_WIN_EXE_RE.match(tok_q) else "Q")
            i, word_start = j + 1, False
        elif c == '"':
            j, has_subst = i + 1, False
            while j < n:
                if cmd[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if cmd[j] == '"':
                    break
                if cmd[j] == "$" and cmd[j + 1:j + 2] == "(":
                    has_subst = True
                j += 1
            if j >= n or cmd[j] != '"':
                return cmd
            inner = cmd[i + 1:j]
            tok_q = cmd[i:j + 1]
            out.append(" " + inner + " " if has_subst else
                       re.sub(r"[\\/]+", "/", inner).replace(" ", "_") if _PLAIN_WIN_EXE_RE.match(tok_q) else "Q")
            i, word_start = j + 1, False
        elif c == "#" and word_start:  # a comment runs to the end of the line; a quote inside it opens nothing
            j = cmd.find("\n", i)
            i = n if j < 0 else j
        elif cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<") and (m := _HEREDOC_RE.match(cmd, i)):
            pending = (m.group(3) or m.group(4) or m.group(5), bool(m.group(2) or m.group(4)), bool(m.group(1)))
            out.append("<<H")
            i, word_start = m.end(), False
        elif c == "\n" and pending:
            delim, quoted_h, strip_t = pending
            pending = None
            lines = cmd[i + 1:].split("\n")
            end = next((k for k, l in enumerate(lines)
                        if (l.lstrip("\t").rstrip("\r") if strip_t else l.rstrip("\r")) == delim), None)
            if end is not None:
                body = "\n".join(lines[:end])
                if quoted_h or ("$(" not in body and "`" not in body):
                    i += 1 + sum(len(l) + 1 for l in lines[:end + 1])
                    out.append("\n")
                    word_start = True
                    continue
            out.append("\n")
            i, word_start = i + 1, True
        else:
            out.append(c)
            i, word_start = i + 1, c in " \t\n|&;()<>"
    return "".join(out)


def box_host_check(cmd, extra=(), root=None):
    """Why an agent's command is refused in a repo with a box, or None: every program it starts must be on the list."""
    if "$'" in cmd:
        return "`$'...'` quoting hides where a command ends. Write the text in plain single or double quotes."
    allowed = BOX_HOST_OK | {str(x).lower() for x in extra}
    masked = mask_quotes(cmd)
    if masked == cmd:
        # The scanner didn't follow this line's quoting (a backtick, `\\"`, `\\'`), so it is judged as written. As written,
        # `s""ed` and `g\\it` are not names on the list: only the shell turns them into `sed` and `git`. A program whose name
        # carries a quote or a backslash is refused here; with the quoting followed, the placeholder already refuses it.
        odd = obscured_heads(cmd)
        if odd:
            return (f"`{odd[0]}` writes a program's name with quotes or a backslash in it, on a line whose quoting the guard "
                    "can't follow. Write the program's name plainly.")
    for head, args, raw in segments(masked):
        r = _box_head(head, args, raw, allowed, 0, cmd, root)
        if r:
            return r
    return None


def _box_head(head, args, raw, allowed, depth, rawcmd, root=None):
    head = head.rstrip(")};")
    a = [x.strip("'\"") for x in args]
    if not head:
        return None
    if head in BOX_WRAPPERS:  # a wrapper whose options can't stand for a program
        i = 0
        while i < len(a) and (a[i].startswith("-") or re.fullmatch(r"\d+(?:\.\d+)?[smhd]?|\{\}|Q|KILL|TERM|INT|HUP", a[i])):
            i += 1
        if i >= len(a):
            return None
        if depth > 3:
            return BOX_MSG.format(raw)
        inner = re.sub(r"\.exe$", "", a[i].replace("\\", "/").rsplit("/", 1)[-1].lower())
        return _box_head(inner, args[i + 1:], a[i], allowed, depth + 1, rawcmd, root)
    if re.sub(r"/+", "/", norm(raw)).lstrip("./") in KIT_SCRIPTS:
        return None
    if head in ("bash", "sh", "python", "python3", "py"):  # only in front of one of the kit's scripts (the rules above judged which verb)
        pos = next((x for x in a if not x.startswith("-")), "")
        if re.sub(r"/+", "/", norm(pos)).lstrip("./") in KIT_SCRIPTS:
            return None
    if head not in allowed:
        return BOX_MSG.format(raw)
    if head == "find" and any(x in ("-exec", "-execdir", "-ok", "-okdir") for x in a):
        return ("`find -exec` runs a program for every file it finds. This repo has a box: list the files with `find` alone, "
                "and run what you need through `bash scripts/box.sh run \"<cmd>\"`.")
    if head == "git" and depth:  # behind a wrapper: the same rules as git at the start of a command, for this repository only
        m = agent_git_refusal("git " + " ".join(args), root)
        if m:
            return f"`git {m.replace('outside:', '').strip()}` behind a wrapper is refused: agents run read-only git, written at the start of the command."
    if head in ("curl", "wget") and depth and not local_only(args, head):
        return f"`{head}` behind a wrapper reaches the network. Agents reach only this machine, with a plain `curl` or `wget`."
    if head == "rg" and any(x.startswith(("--pre=", "--hostname-bin")) or x == "--pre" for x in a):
        return "`rg --pre` runs a program on every file it searches. Search without it."
    if head == "sort" and any(x.startswith("--co") for x in a):
        return "`sort --compress-program` runs a program. Sort without it."
    if head == "git" and any(x.startswith(("--ext", "--textconv")) for x in a):
        return "`git --ext-diff` and `--textconv` run a program for each file. Use the plain diff."
    return None


CD_HEADS = {"cd", "pushd", "chdir", "set-location", "sl", "push-location"}
WRITE_HEADS = {"cp", "mv", "tee", "touch", "mkdir", "rm", "rmdir", "chmod", "chown", "install", "truncate", "rsync", "unlink", "copy", "move",
               "del", "md", "rd", "erase", "out-file", "set-content", "add-content", "new-item", "ni", "copy-item", "move-item", "mi",
               "remove-item", "ri", "rename-item"}
DEV_SINKS = ("/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty", "nul", "$null", "-")
OUTSIDE_MSG = ("Agents write inside the repository (or the temp folder) only, in the shell too: `{0}` {1}. A file outside it (a git "
               "config, a shell start file) would run later with the leader's rights. Write the path out in full, inside the repository.")


def _host_path(token, base):
    """An absolute path for a shell word, or None when it can't be known (a variable, another user's home)."""
    t = token.strip("'\"")
    if not t or "$" in t or "`" in t or "%" in t:
        return None
    if t == "~" or t.startswith(("~/", "~\\")):
        t = str(Path.home()) + t[1:]
    elif t.startswith("~"):
        return None
    t = norm(t)
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/.*)?$", t)  # Git Bash spells C:\x as /c/x
        if m:
            t = m.group(1) + ":" + (m.group(2) or "/")
        elif t.startswith("/tmp/") or t == "/tmp":
            t = norm(tempfile.gettempdir()) + t[4:]
        elif t.startswith("/") and not t.startswith("//"):
            return "OUTSIDE"  # another root of the POSIX layer (/etc, /usr, /home): never the repository
    return t if os.path.isabs(t) or re.match(r"^[a-zA-Z]:/", t) else norm(os.path.join(str(base), t))


def shell_commands(cmd):
    """Every simple command on a line as its words, quotes and escapes removed the way a POSIX shell removes them, split at
    ; & | ( ) < > and newlines outside quotes. None when the quoting doesn't close."""
    import shlex
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        lex.commenters = ""  # `#` inside a word is text to the shell; a script must not hide behind it
        out, cur, has_shell_prog = [], [], [False]
        for t in lex:
            if t and all(c in ";&|()<>\n" for c in t):
                out, cur = out + [cur] * bool(cur), []
            else:
                cur.append(t)
        return out + [cur] * bool(cur)
    except ValueError:
        return None


SED_PLAIN_LONG = {"--quiet", "--silent", "--regexp-extended", "--posix", "--separate", "--null-data", "--zero-terminated",
                  "--unbuffered", "--debug", "--sandbox"}
SED_MSG = ("On this machine agents use sed to read: no `-i`, no script file, and no `w`, `W` or `e` in the script (they write "
           "files and run programs). Change files with the Edit tool, or run sed in the box: `bash scripts/box.sh run \"<cmd>\"`.")


EXPANDS = "\x01"  # marks a shell expansion: what sed gets there is not on the line
GLOBS = "\x02"  # marks a glob outside quotes: it can become any file names, `-i` among them


def mark_expansions(cmd):
    """The line with EXPANDS before every `$` and backtick outside single quotes and every brace and tilde outside quotes,
    and GLOBS before every glob character outside quotes: `sed -n "$X"`, `sed $'\\x77 f'`, `sed {-i,} ...`, `sed -n 1p *`
    and an unquoted `s/a/b/?` hand sed words the guard can't read."""
    out, q, i = [], "", 0
    while i < len(cmd):
        c = cmd[i]
        if c == "\\" and q != "'":
            out.append(cmd[i:i + 2])
            i += 2
            continue
        if q != "'" and c in "$`" or not q and c in "{~":
            out.append(EXPANDS)
        elif not q and c in "*?[":
            out.append(GLOBS)
        elif c in "'\"" and q in ("", c):
            q = "" if q else c
        out.append(c)
        i += 1
    return "".join(out)


def sed_refusal(cmd, depth=0):
    """Why an agent's sed is refused, or None. Host sed is a reader: scripts are judged by their letters, not parsed. Every
    sed the line can start is judged: at the head of a command, behind a command that starts programs (timeout, xargs,
    find -exec...), and inside the script such a command is given (`bash -c "sed ..."`)."""
    if not re.search(r"(?i)sed", re.sub(r"['\"\\]", "", cmd)):  # s""ed, s\\ed and 's'ed are sed to a shell
        return None
    cmds = shell_commands(mark_expansions(cmd).replace("`", ";").replace("$(", ";"))
    if cmds is None:
        return SED_MSG
    base = lambda w: re.sub(r"\.exe$", "", w.replace("\\", "/").rsplit("/", 1)[-1].lower())
    for words in cmds:
        while words and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]) or words[0] in OPT_WRAPPERS and words[1:2] and
                         not words[1].startswith("-")):
            words = words[1:]
        if not words:
            continue
        if text_only(base(words[0]), words[1:]):
            continue  # grep, echo...: the word sed in their text runs nothing
        if (base(words[0]) in ("bash", "sh") and re.sub(r"^(\./)+", "", words[1:2][0].replace("\\", "/") if words[1:2] else "")
                == "scripts/box.sh" and words[2:3] == ["run"] and not any(EXPANDS in w for w in words)):
            continue  # `bash scripts/box.sh run "sed ..."`: that sed runs in the throwaway box, where it may write
        starts = [i for i, w in enumerate(words) if base(w) == "sed"]
        for st in starts:
            r = _sed_words_refusal(words[st:])
            if r:
                return r
        if depth < 3:
            for w in words[1:]:
                if re.search(r"\s", w) and re.search(r"(?i)sed", re.sub(r"['\"\\]", "", w)):
                    r = sed_refusal(w, depth + 1)
                    if r:
                        return r
    return None


SED_PRINT = re.compile(r"(?:\d+|\$)(?:,(?:\d+|\$|\+\d+))?p")


def sed_prints(head, args):
    """True for `sed -n '<line>[,<line>]p' <file>...` and nothing more: it shows lines of the files it names, like head and
    tail, so it may read what they may read. sed_refusal still judges the whole line afterwards."""
    a = [x.strip("'\"") for x in args if x.lower() not in ("2>/dev/null", "2>$null", "2>nul", "2>&1")]
    return (head == "sed" and len(a) >= 3 and a[0] == "-n" and bool(SED_PRINT.fullmatch(a[1]))
            and all(re.fullmatch(r"[\w.][\w./@+-]*", x) for x in a[2:]))


def _sed_words_refusal(t):
    """Why one sed command (its words, from `sed` on) is refused, or None."""
    if any(EXPANDS in w for w in t[:t.index("--") if "--" in t else len(t)]):
        return ("sed's script and options must be plain text on the line: no $variables, $(...), backticks, globs or braces "
                "before `--` (the shell would change them). Quote the script in single quotes; put file globs after `--`.")
    scripts, plain, i, after = [], [], 1, None
    while i < len(t):
        x = t[i]
        i += 1
        if x == "--":
            after = len(plain)
            plain += t[i:]
            break
        if x.startswith("--"):
            name, eq, val = x.partition("=")
            if name == "--expression":
                scripts.append(val if eq else (t[i] if i < len(t) else ""))
                i += 0 if eq else 1
            elif name == "--line-length":
                i += 0 if eq else 1
            elif name not in SED_PLAIN_LONG:
                return SED_MSG  # --in-place, --file, and anything unknown
        elif x.startswith("-") and x != "-":
            for k, c in enumerate(x[1:]):
                if c in "nrEsuz":
                    continue
                if c in "el":
                    rest = x[k + 2:]
                    if c == "e":
                        scripts.append(rest or (t[i] if i < len(t) else ""))
                    i += 0 if rest else 1
                    break
                return SED_MSG  # -i, -f, and anything unknown, also inside a group (-ni, -nf)
        else:
            plain.append(x)
    # a glob may name files after the script, never be the script or an option, nor start a word before `--` (`*` -> `-i`)
    nf = 0 if scripts else 1
    if (any(GLOBS in w for w in t[:t.index("--") if "--" in t else len(t)] if w.startswith("-"))
            or any(GLOBS in sc for sc in (scripts or plain[:1]))
            or any(w.startswith(GLOBS) for k, w in enumerate(plain) if k >= nf and (after is None or k < after))):
        return ("A glob in sed's script or options, or one that starts a file name before `--`, becomes whatever files match "
                "(`-i` among them). Quote the script in single quotes; write file globs as `src/*.ts` or after `--`.")
    if any(c in sc for sc in (scripts or plain[:1]) for c in "wWe"):
        return SED_MSG
    return None


def outside_write(root, cmd, cwd=None):
    """Why an agent's command is refused for where it writes, or None. Every redirect target and every argument of a program
    that creates, moves or removes files must lie inside the repository or the temp folder, from every folder the command
    could be in when it runs (so a `cd` on the line can't move the target)."""
    tmp = norm(os.path.realpath(tempfile.gettempdir())).lower().rstrip("/") + "/"

    def inside(path):
        rel = rel_path(root, path)
        return not rel.startswith("OUTSIDE:") or rel[8:].lower().startswith(tmp) or rel[8:].startswith("/tmp/")

    try:
        start = Path(cwd).resolve() if cwd else root
    except Exception:
        start = root
    dirs, targets = [start], []
    for head, args, raw in segments(cmd):
        plain = [x for x in args if x.strip("'\"") and not x.strip("'\"").startswith("-") or x.strip("'\"") == "-"]
        if head in CD_HEADS:
            if not plain or plain[0].strip("'\"") == "-":
                return OUTSIDE_MSG.format(raw, "without a folder goes to your home folder or the previous one")
            p = _host_path(plain[0], dirs[-1])
            if not p or p == "OUTSIDE" or not inside(p):
                return OUTSIDE_MSG.format(raw + " " + plain[0], "leaves the repository, or can't be read")
            dirs.append(Path(p))
        elif head in WRITE_HEADS or (head == "sed" and any(re.match(r"^-\w*i|^--in-place", x.strip("'\"")) for x in args)):
            targets += [(head, x) for x in plain if not (head == "sed" and x is plain[0])]
        targets += [(head, x) for x in args if re.match(r"^(?:of|--output|--target-directory|-t)=", x.strip("'\""))]
        if head in MAY_WRITE:
            sep = sort_sep_indices(head, args)
            targets += [(head, x) for idx, x in enumerate(args) if idx not in sep and (re.match(r"^['\"]?(?:/|~|\\|[A-Za-z]:|\.\.)", x) or "/" in x.strip("'\"").lstrip("./")[:1])]
    targets += [(">", t) for t in _unquoted_redirects(cmd)]
    for head, t in targets:
        word = t.strip("'\"").split("=", 1)[-1] if re.match(r"^(?:of|--output|--target-directory|-t)=", t.strip("'\"")) else t.strip("'\"")
        if word.lower() in DEV_SINKS or re.fullmatch(r"\d+", word) or not word:
            continue
        for d in dirs:
            p = _host_path(word, d)
            if not p:
                return OUTSIDE_MSG.format(word, "is written with a variable, so where it lands can't be read")
            if p == "OUTSIDE" or not inside(p):
                return OUTSIDE_MSG.format(word, "is outside the repository")
    return None


def shell_words(cmd):
    """(word, forms) for every word of a command: the forms are what a shell may make of it, quotes and escapes removed,
    either slash, a brace list expanded."""
    out = []
    for token in re.split(r"[\s;&|()<>=]+", cmd):
        if not token:
            continue
        bare = re.sub(r"['\"^`]", "", token)
        forms = set()
        for text in (token, bare.replace("\\", ""), re.sub(r"\\+", "/", bare)):
            forms.update(brace_forms(text) if text else ())
        out.append((token, forms))
    return out


def path_comps(form):
    """A word as lower-case path parts, `.` and `..` resolved as far as the word allows."""
    import posixpath
    f = form.lower().replace("\\", "/")
    if not f:
        return []
    return [c for c in posixpath.normpath(f).split("/") if c and c != "."]


def protected_targets(root):
    """The leader-owned paths as part lists, with whether each is a folder: PROTECTED, the repo's own protected_paths,
    and .git."""
    extra = tuple(str(p) for p in (factory_cfg(root).get("protected_paths") or []) if isinstance(p, str))
    extra += (arch_file(root),)  # a custom "architecture_path" is the leader's in the shell too, as it is for Edit and Write
    return [([c for c in p.lower().strip().strip("/").split("/") if c], p.endswith("/")) for p in PROTECTED + extra + (".git/",)]


def reaches(form, targets, pattern=False):
    """True when a word could name a leader-owned path or something inside one, wildcards included: `.gi?/config`,
    `scripts/factory.p?`, `.task?/STATE.md`, `sub/CLAUDE.md`. pattern=True: the word is a sed/grep pattern, so its
    wildcards are not file names (literal names still count)."""
    comps = path_comps(form)
    if not comps:
        return False
    if pattern and re.search(r"[*?\[]", form):
        return False
    last = comps[-1]
    if any(fnmatch.fnmatchcase(n, last) for n in STEER_NAMES):
        return True
    if comps[0] in ("..",) and len(comps) == 1:
        return False
    for tc, is_dir in targets:
        n = len(tc)
        if not n:
            continue
        for s in range(len(comps)):
            sub = comps[s:]
            if (len(sub) >= n if is_dir else len(sub) == n) and all(fnmatch.fnmatchcase(t, c) for t, c in zip(tc, sub)):
                return True
    # the leader's documents in .tasks/, by a wildcard or an escape that hides the name
    if len(comps) >= 2 and fnmatch.fnmatchcase(".tasks", comps[-2]) and re.search(r"[*?\[]", "/".join(comps[-2:])):
        return True
    return False


def pattern_arg_positions(head, args):
    """`(pat_indices, pat_inline)` for sed / grep / rg: indices in `args` whose whole argument is positively the script or
    pattern (`pat_indices`), plus inline flag-pattern args `{idx: pat_text}` (`-ePAT`, `--regexp=PAT`). Returns `(set(), {})`
    (every word judged as a path) whenever option parsing is ambiguous (an abbreviated long option, or `sed -i`).
    Positional tracking prevents `grep -e / /` from exempting the path operand just because its text equals the pattern."""
    if head not in ("sed", "grep", "egrep", "fgrep", "rg"):
        return set(), {}
    longs = {"--expression": "e", "--regexp": "e", "--file": "f", "--in-place": "i"}
    val_longs = {
        "grep": {"--after-context", "--before-context", "--context", "--max-count", "--directories", "--devices",
                 "--binary-files", "--label", "--include", "--exclude", "--exclude-from", "--exclude-dir"},
        "egrep": {"--after-context", "--before-context", "--context", "--max-count", "--directories", "--devices",
                  "--binary-files", "--label", "--include", "--exclude", "--exclude-from", "--exclude-dir"},
        "fgrep": {"--after-context", "--before-context", "--context", "--max-count", "--directories", "--devices",
                  "--binary-files", "--label", "--include", "--exclude", "--exclude-from", "--exclude-dir"},
        "rg": {"--after-context", "--before-context", "--context", "--max-count", "--glob", "--iglob", "--type",
               "--type-not", "--max-depth", "--max-filesize", "--max-columns", "--threads", "--encoding", "--replace"},
    }.get(head, set())
    val_shorts = {"grep": "ABCmdD", "egrep": "ABCmdD", "fgrep": "ABCmdD", "rg": "ABCmMgtTjdEr"}.get(head, "")
    pat_idx, pat_inline, operands, explicit, from_file, in_place, i = set(), {}, [], False, False, False, 0
    while i < len(args):
        a = args[i].strip("'\"")
        nxt = args[i + 1] if i + 1 < len(args) else None
        if a == "--":
            operands += list(range(i + 1, len(args)))
            break
        if a.startswith("--"):
            name, eq, val = a.partition("=")
            kind = longs.get(name)
            if kind is None and any(full.startswith(name) for full in longs) and len(name) > 2:
                return set(), {}  # an abbreviation (`--expr=`): GNU takes it, so this guard can't be sure which word is what
            if kind == "e":
                explicit = True
                if eq:
                    pat_inline[i] = val
                elif nxt is not None:
                    pat_idx.add(i + 1)
                    i += 1
            elif kind == "f":
                from_file = True
                if not eq and nxt is not None:
                    i += 1
            elif kind == "i":
                in_place = True
            elif name in val_longs:
                if not eq and nxt is not None:
                    i += 1
            i += 1
            continue
        if a.startswith("-") and len(a) > 1:
            # a short cluster, letter by letter: `e`, `f` and value-taking options take the rest of the word or the next word
            j, took_next = 1, False
            while j < len(a):
                ch = a[j]
                if ch in "ef":
                    rest = a[j + 1:]
                    if ch == "e":
                        explicit = True
                        if rest:
                            pat_inline[i] = rest
                        elif nxt is not None:
                            pat_idx.add(i + 1)
                    else:
                        from_file = True
                    took_next = not rest and nxt is not None
                    break
                if ch == "i" and head == "sed":
                    in_place = True  # sed's -i takes an optional suffix glued to it: the rest of the word is that
                    break
                if ch in val_shorts:
                    rest = a[j + 1:]
                    took_next = not rest and nxt is not None
                    break
                j += 1
            i += 2 if took_next else 1
            continue
        operands.append(i)
        i += 1
    if in_place and head == "sed":
        return set(), {}  # sed -i writes every file it names: no word of it is exempt from the path checks
    if not explicit and not from_file and operands:
        pat_idx.add(operands[0])
    return pat_idx, pat_inline


def sort_sep_indices(head, args):
    """For `sort`, argument indices holding `-t <sep>` (a field separator like `/`, never a directory path)."""
    if head != "sort":
        return set()
    sep_idx, i = set(), 0
    while i < len(args):
        a = args[i].strip("'\"")
        if a == "--":
            break
        if a == "-t" or a == "--field-separator":
            if i + 1 < len(args):
                sep_idx.add(i + 1)
                i += 2
                continue
        elif a.startswith("-t") or a.startswith("--field-separator="):
            sep_idx.add(i)
        i += 1
    return sep_idx


PURE_READERS = {"cat", "grep", "egrep", "fgrep", "rg", "head", "tail", "less", "more", "wc", "ls", "dir", "diff", "stat", "file",
                "sha256sum", "md5sum", "get-content", "select-string", "type", "test", "[", "echo", "printf"}
SEARCHERS = {"find", "grep", "egrep", "fgrep", "rg", "ls", "dir", "du", "tree", "tar", "zip", "7z", "cp", "rsync", "xargs", "sort",
             "uniq", "xxd", "cat", "head", "tail", "less", "more", "wc", "get-childitem", "gci", "select-string", "od", "strings"}
# Programs that can write a file named anywhere on their line (an output option, a script's `w` command, a second operand).
MAY_WRITE = {"sort", "uniq", "find", "xxd", "split", "csplit", "tar", "unzip", "zip", "gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz",
             "7z", "cpio", "base64", "sed", "patch", "convert", "magick", "ffmpeg", "iconv", "shuf", "comm", "join", "paste", "fold"}


def home_roots():
    """The home folder and every folder above it, in the spellings an agent's command may use."""
    home = norm(Path.home()).rstrip("/").lower()
    out = {"~", "$home", "${home}", "%userprofile%", "$env:userprofile", "/", "//"}
    m = re.match(r"^([a-z]):(/.*)?$", home)
    variants = [home] + ([f"/{m.group(1)}{m.group(2) or ''}", f"/mnt/{m.group(1)}{m.group(2) or ''}"] if m else [])
    for v in variants:
        parts = v.split("/")
        for i in range(1, len(parts) + 1):
            out.add("/".join(parts[:i]).rstrip("/") or "/")
        if m:
            out.add(m.group(1) + ":")
            out.add(m.group(1) + ":/")
    return out


def word_refusal(root, cmd):
    """Why an agent's command is refused for a word in it, or None: a word that names a leader-owned path in any form
    the shell reads (a wildcard, quotes, an escape) on a line that can write; `.git` or a secret file through a wildcard
    or an escape; a search of the home folder or a drive root; the shell tricks that hide a word from this check."""
    import posixpath
    if re.search(r"\$'|\$\"|\$\{?IFS\b|\$\{[^}]*[:#%/^,~@]", cmd):
        return ("`$'...'`, `$IFS` and `${...}` with an operator rewrite a word after the guard read it. Write the words "
                "plainly.")
    targets = protected_targets(root)
    roots = home_roots()
    kit_msg = ("The kit's own files, the instruction files (CLAUDE.md, AGENTS.md...), the spec folder and the leader's "
               "documents in .tasks/ are the leader's, however they are spelled (a wildcard, quotes, an escape). Agents read "
               "them by their full name (cat, grep, head, tail, ls, diff, git show); what you need changed goes in your notes.")
    # redirect targets: written whatever the program is (unquoted `>` only, so `grep "a > b"` is never treated as a redirect)
    for raw_t in _unquoted_redirects(cmd):
        for _, forms in shell_words(raw_t):
            if any(reaches(f, targets) for f in forms):
                return kit_msg
    for head, args, raw in segments(cmd):
        pat_idx, pat_inline = pattern_arg_positions(head, args)
        sep_idx = sort_sep_indices(head, args)
        tagged = [(w, f, False, False) for w, f in shell_words(raw)]
        for idx, arg in enumerate(args):
            if idx in pat_idx:
                tagged += [(w, f, True, False) for w, f in shell_words(arg)]
            elif idx in pat_inline:
                tagged += [(w, f, True, False) for w, f in shell_words(pat_inline[idx])]
            else:
                is_sep = idx in sep_idx
                tagged += [(w, f, False, is_sep) for w, f in shell_words(arg)]
        runs_kit = head in ("bash", "sh", "python", "python3", "py") or re.sub(r"/+", "/", norm(raw)).lstrip("./") in KIT_SCRIPTS
        for word, forms, is_pattern, is_sep in tagged:
            clean = word.strip("'\"")
            hidden = any(re.search(r"[*?\[{]", f) or f != clean for f in forms)
            comps = [path_comps(f) for f in forms]
            if hidden and not (is_pattern and re.search(r"[*?\[]", word)) and \
                    any(any(fnmatch.fnmatchcase(".git", x) for x in c) for c in comps):
                return ("Agents never touch `.git/` (a config or hook there runs later with the leader's rights), "
                        "however it is spelled.")
            if hidden and not (is_pattern and re.search(r"[*?\[]", word)) and any(c and (fnmatch.fnmatchcase(".env", c[-1]) or fnmatch.fnmatchcase(".env.local", c[-1])) for c in comps):
                return "Agents don't read secret files (.env...), by a wildcard or an escape either. Use .env.example for names."
            if head in SEARCHERS and not is_pattern and not is_sep and any(posixpath.normpath(f.lower().replace("\\", "/")) in roots for f in forms if f):
                return ("Agents don't search or list the home folder or a drive root: the kit's key and your keys live "
                        "there. Name the folder in the repository you need.")
            if not any(reaches(f, targets, is_pattern) for f in forms):
                continue
            if head in PURE_READERS or head == "git" or sed_prints(head, args):
                continue  # reading is fine; git has its own rules (agent_git_refusal)
            if runs_kit and not hidden and re.sub(r"/+", "/", norm(clean)).lstrip("./") in KIT_SCRIPTS:
                continue  # running one of the kit's tools by its plain name
            return kit_msg
    return None


def shell_check(root, cmd, cwd=None, depth=0):
    """Why an agent's command is refused, or None. Network and container tools always; in strict box mode, anything that runs project code here."""
    # A kit script is named by a path relative to the repository root. From another folder, or after a `cd` on the same
    # line, that path could reach a file an agent put there under the same name.
    try:
        off_root = bool(cwd) and norm(Path(cwd).resolve()).lower().rstrip("/") != norm(Path(root).resolve()).lower().rstrip("/")
    except Exception:
        off_root = True
    cfg = factory_cfg(root)
    has_box = bool(str(cfg.get("box") or "").strip())
    box_strict = effective_box_mode(cfg) == "strict"
    host_cmd = mask_box_run(cmd) if has_box else cmd
    moved = any(h in CD_HEADS for h, _, _ in segments(host_cmd))
    if re.search(r"(?:^|[\s;&|(`])(?:export\s+|env\s+(?:-\S+\s+)*)?(?:FACTORY_[A-Z_]+|GATE_ALLOW_SUPPRESSION|GATE_BASE|GIT_[A-Z_]+"
                 r"|AGENT_DEVICE_CMD|WEB_PLAYWRIGHT_CMD|EAS_CMD|ADB_SERIAL|ANDROID_HOME|ANDROID_SDK_ROOT|BOX_START_WAIT|NODE_OPTIONS|NODE_PATH|PYTHONPATH|PYTHONSTARTUP"
                 r"|PATH|HOME|BASH_ENV|ENV|LD_[A-Z_]+|DYLD_[A-Z_]+|EXTRA_FILES|EXTRA_ENV|PAGER|MANPAGER|LESS|LESSOPEN|LESSCLOSE|EDITOR|VISUAL"
                 r"|BROWSER|SHELL|IFS|PS4|PROMPT_COMMAND|RIPGREP_CONFIG_PATH|XDG_CONFIG_HOME|TAR_OPTIONS|GREP_OPTIONS|SSH_ASKPASS|PYTHONHOME"
                 r"|PERL5LIB|PERL5OPT|RUBYOPT|JAVA_TOOL_OPTIONS|npm_config_\w+|APP_PACKAGE|BOX_TREE|BOX_VERIFY_OUT|TREE|DEPS_OVER|ALONE|ALONE_CACHE|LOCALAPPDATA|APPDATA|ProgramW6432|ProgramFiles|TMPDIR|TEMP|TMP)=", host_cmd):
        return ("FACTORY_UNLOCK, GATE_ALLOW_SUPPRESSION, GATE_BASE, GIT_* and the kit tools' overrides (AGENT_DEVICE_CMD, "
                "WEB_PLAYWRIGHT_CMD, EAS_CMD, ADB_SERIAL...), PATH, HOME, the loader variables and the ones that name a program to start (PAGER, EDITOR, LESSOPEN...) are the leader's. Run the tool plainly, e.g. `bash scripts/gate.sh <ID>`; anything "
                "you need beyond that goes in your notes.")
    why = subst_refusal(cmd)
    if why:
        return why
    if cfg.get("probe_mode") == "remote" and re.search(r"box\.sh[\"']?\s+[\"']?probe", re.sub(r"[/\\]+", "/", cmd)):
        return ("A remote probe reaches a real deployment with test credentials, so the leader runs it. Write the probe "
                "script, say in your findings file that it is ready, and stop; the leader runs it and hands you the output.")
    # The kit's own files run with the leader's rights (hooks, the gate, this guard): agents may read them, never write them.
    kit = (r"(?:\./)?(?:scripts/(?:gate\.sh|gate\.cmd|gate\.full\.cmd|gate\.deps\.cmd|gate\.model\.cmd|verify\.cmd|box\.sh|box/\S*|factory\.py|hook\.sh|adb\.sh|"
           r"device\.sh|web\.sh|launch-leader\.sh|selftest\.sh)|\.githooks(?:/\S*)?|\.husky(?:/\S*)?|\.claude(?:/\S*)?|\.agents(?:/\S*)?|\.agent(?:/\S*)?|\.gemini(?:/\S*)?|\.cursor(?:/\S*)?|\.opencode(?:/\S*)?|\.codex(?:/\S*)?|\.github(?:/\S*)?|\.factory(?:/\S*)?|\.factory\.json|\.mcp\.json"
           r"|CLAUDE\.md|CLAUDE\.local\.md|AGENTS\.md|GEMINI\.md|\.cursorrules|REVIEW\.md|\.vscode/(?:settings|tasks)\.json|docs/specs(?:/\S*)?)")
    writes = (r">{1,2}\s*[\"']?(?:[^\s\"';|&]*/)?" + kit + r"|\btee\s+(?:-\w+\s+)*[\"']?(?:[^\s\"';|&]*/)?" + kit + r"|\bsed\s+(?:-\w+\s+)*-\w*i|\bperl\s+-\w*i"
              r"|(?:^|[;&|(`]|\bsudo\s|\bxargs\s)\s*(?:cp|mv|ln|rm|chmod|chown|truncate|install|dd|touch|patch|unlink|rsync)\b")
    kit_named = re.compile(r"(?:^|[\s'\"=/(:<>{,])" + kit + r"(?:$|[\s'\";|&)},])", re.I)  # no case on Windows and macOS disks
    kit_msg = ("The kit's own files (scripts/gate.sh, factory.py, hook.sh, .githooks/, .claude/, .github/, .factory...) and "
               "the instruction files (CLAUDE.md, AGENTS.md, REVIEW.md, docs/specs/...) are the leader's: agents read them (cat, grep, "
               "head, tail, ls, diff, git) and run the gate and device tools, nothing else. What you need changed goes in your notes.")
    if kit_named.search(host_cmd) and re.search(writes, host_cmd):
        return kit_msg
    why = word_refusal(root, host_cmd)
    if why:
        return why
    for head, args, raw in segments(host_cmd):
        if head in ("ln", "mklink", "junction") or re.search(r"(?i)symboliclink|-itemtype\s+junction", " ".join(args)):
            return "Links are blocked for agents: a link can point at a file the leader owns. Copy the file, or note the need."
        if head in ("eval", "source", ".") or "$" in raw or "`" in raw:
            return (f"`{raw}` hides which program runs (eval, source, or a variable as the command). Write the command "
                    "itself, so the guard can read it.")
        if kit_named.search(" ".join([raw] + args)) and head not in KIT_READ_HEADS and not sed_prints(head, args) \
                and re.sub(r"/+", "/", norm(raw)).lstrip("./") not in KIT_SCRIPTS:
            return kit_msg
    if re.search(r"(?:^|[\s'\"=/(:<>{,])\.git(?:$|[\s/\\'\";|&)},])", host_cmd):
        return ("Agents never touch `.git/` directly (a hook, config or alias there runs later with the leader's rights). "
                "Read history with `git log`, `git diff` or `git show`.")
    if any(SECRET_FILES.search(t) for t in (cmd, re.sub(r"['\"^`\\]", "", cmd))):
        return ("Agents don't read secret files (.env, keys, .npmrc, credentials) in the shell either. Use the example file "
                "(.env.example) for names, and say in your notes which value you need.")
    if state_reached(cmd):
        return ("The gate stamp, its key, attempt counters, edit logs and approval locks are written only by scripts/gate.sh, "
                "the hooks and the human's `trust --accept` / `skills --accept`; the per-user folder that holds the key is off "
                "limits, by name or by wildcard. Run `bash scripts/gate.sh <ID>`, and name a file in full where a `.*` pattern was refused.")
    for head, args, raw in segments(host_cmd):
        if head in ("cd", "pushd", "chdir", "set-location", "push-location", "sl") and any(
                re.search(r"(?:^|[/\\])\.factory[/\\]?$", a.strip("'\"")) for a in args):
            return "Agents don't change into a `.factory` folder (it holds the kit's state). Read a file there by its full path."
        # .tasks/ is guarded by its path as written (`.tasks/T01.md`, `.tasks/reviews.log`, `.tasks/probe/.approved`): from
        # inside it those names lose the prefix the checks read, so agents stay out of it, however the folder is spelled
        # (a glob reaches a dot folder only when it starts with a dot).
        if head in CD_HEADS and any(c.startswith(".") and fnmatch.fnmatchcase(".tasks", c) for a in args for _, forms in shell_words(a)
                                    for f in forms for c in path_comps(f)):
            return ("Agents don't change into `.tasks` (the task files, review log and approvals are checked by their full "
                    "path). Name the file in full from the repository root, e.g. `.tasks/<ID>.notes.md`.")
    # The leader's own files: the SessionStart hook loads STATE.md and AUTOPILOT.md into the leader's context, so a
    # builder that could write them could switch autopilot on or slip in instructions. Agents read them with Read only.
    if re.search(r"(?i)(?:^|[^\w.-])\.tasks[/\\]+(?:AUTOPILOT|STATE|DECISIONS|REALITY|TODO|LAUNCH|CARRY)\.md", cmd) or \
       re.search(r"(?i)\b(?:AUTOPILOT|STATE|DECISIONS|REALITY|TODO|LAUNCH|CARRY)\.md\b", cmd) and re.search(r"\.tasks\b", cmd):
        return ("The leader's state files (.tasks/STATE.md, AUTOPILOT.md, DECISIONS.md, REALITY.md, TODO.md, LAUNCH.md, CARRY.md) are "
                "written only by the leader; read them with the Read tool. Put your notes in .tasks/<ID>.notes.md.")
    for head, args, raw in segments(host_cmd):
        seg = " ".join([raw] + args)
        if head in TASK_REMOVERS and re.search(r"(?i)(?:^|[\s'\"/])\.tasks[/\\]?(?:['\"]?(?:\s|$))", seg):
            return "The `.tasks/` folder holds the leader's state and every agent's notes: an agent removes its own files by name, never the folder."
        if not leader_task_paths(seg):
            continue
        targets = re.findall(r">{1,2}\s*([^\s;|&)<>]+)", re.sub(r"['\"^`]", "", seg))
        if any(leader_task_paths(t) for t in targets) or (head not in TASK_READERS and not sed_prints(head, args) and not any(k in seg for k in KIT_SCRIPTS)):
            return (f"The documents in .tasks/ are the leader's, except your own ({AGENT_FILES_TEXT}): read the task file and "
                    "the check list (cat, grep, the Read tool) and put what should change in your notes. Scratch output goes "
                    "in a file that is not .md, such as .tasks/<ID>.out.")
    out = outside_write(root, host_cmd, cwd) or sed_refusal(cmd)
    if out:
        return out
    for head, args, raw in segments(host_cmd):
        if head in ("ssh", "scp", "sftp"):
            return f"`{head}` is blocked for agents: its options can run any program, and nothing here needs it."
        if head in NET_HEADS and not local_only(args, head):
            return (f"`{head}` is blocked for agents: nothing on the network from this machine (dependencies arrive through the gate's "
                    "install step). The one exception is a plain `curl` or `wget` to http://localhost or 127.0.0.1 with simple "
                    "options (-s -S -i -f -X -H -d -m, `-o /dev/null`).")
        if head in CONTAINER_HEADS:
            return f"`{head}` is blocked for agents: project code runs through `bash scripts/gate.sh <ID>` or `bash scripts/box.sh run \"<cmd>\"`."
        # The script is the first argument that isn't an interpreter flag (`python -I scripts/factory.py`, `bash -e scripts/gate.sh`).
        pos = next((i for i, a in enumerate(args) if not a.startswith("-")), None)
        script = re.sub(r"/+", "/", norm(args[pos])).lstrip("./") if pos is not None else ""
        named = [k for k in KIT_SCRIPTS if re.search(r"(?:^|[\s/'\"])" + re.escape(k) + r"(?:$|[\s'\"])", " ".join([head] + args))]
        runs = head in ("bash", "sh", "zsh", "dash", "ksh", "python", "python3", "py", "env", "exec", "sudo", "xargs", "nohup", "timeout")
        direct = re.sub(r"/+", "/", norm(raw)).lstrip("./")
        if direct in KIT_SCRIPTS:  # `scripts/factory.py trust --accept` run as a program: the same rules as with its interpreter
            runs, script, pos, args = True, direct, 0, [direct] + args
        if runs and named and script not in KIT_SCRIPTS:  # a kit script run some other way (sh -c, a wrapper, an odd path)
            return (f"Run `{named[0]}` directly (`bash {named[0]} ...` or `python {named[0]} ...`), not through another "
                    "command or with interpreter flags, so the guard can see what it does.")
        if script in KIT_SCRIPTS and runs and (off_root or moved):
            return (f"Run `{script}` from the repository root, in a command of its own with no `cd` on the line: its path is "
                    "relative, and from another folder it could name a different file.")
        if script in KIT_SCRIPTS and runs:  # reading a kit script (cat, grep, less) is fine; running it follows KIT_AGENT_OK
            if pos:  # interpreter flags in front of a kit script: refused, as above
                return f"Run `{script}` without interpreter flags (`bash {script} ...` / `python {script} ...`)."
            args = args[pos:]
            sub = args[1] if len(args) > 1 else ""
            if script == "scripts/gate.sh" and sub == "--red" and len(args) > 2:  # the fail-first run of a task's own invariant tests
                sub = args[2]
            if script in ("scripts/device.sh", "scripts/adb.sh"):
                on = script == "scripts/device.sh" and sub == "--on"
                verb = args[3] if on and len(args) > 3 else sub
                if verb == "open" and not all(opens_local(x) for x in args[(4 if on else 2):]):
                    return ("`open` with a web address makes the test device fetch it, so that is the leader's. Agents open the "
                            "app's own links (`myapp://...`) or an address on this machine or this network (localhost, "
                            "10.0.2.2, 192.168.x.x), written out in full, not as a variable.")
            if script == "scripts/web.sh" and sub in ("shot", "audit") and not web_args_local(args):
                return ("`scripts/web.sh` opens only this machine's loopback addresses, written out in full: http://127.0.0.1:<port>/..., "
                        "http://localhost:<port>/... or http://[::1]:<port>/... (no other host, file://, javascript:, data: or //host in --paths).")
            if script == "scripts/device.sh":  # agents get every verb on every backend, but cloud sessions (money) and the lock are the leader's
                fetches = verb == "raw" or (verb == "install" and any(re.match(r"^['\"]?[a-z][a-z0-9+.-]*://", x, re.I) for x in args))
                sub = "session" if verb in ("session", "unlock") or fetches else verb
            ok = KIT_AGENT_OK.get(script)
            agent_ro_block = (script == "scripts/factory.py" and (
                (sub in ("findings", "skills", "trust") and len(args) > 2)
                or (sub == "decisions" and len(args) > 2 and args[2] != "find")))
            if ok and ok.match(sub) and sub != "session" and not agent_ro_block:
                continue
            return (f"`{script} {sub}` is the leader's. Agents run only `bash scripts/gate.sh [--red] <ID>`, `bash scripts/box.sh run \"<cmd>\"`, "
                    "`bash scripts/device.sh [--on <backend>] <verb>` (no `session`), `bash scripts/adb.sh <verb>`, `bash scripts/web.sh check|shot|audit` and `python scripts/factory.py status|ready|next|graph|lint`.")
        inner = [re.sub(r"\.exe$", "", a.strip("'\"").replace("\\", "/").rsplit("/", 1)[-1].lower()) for a in args]
        if head in WRAPPER_HEADS and not (head == "command" and args[:1] in (["-v"], ["-V"])):
            for i, w in enumerate(inner):
                if w in CONTAINER_HEADS or w in ("ssh", "scp", "sftp") or w in NET_HEADS and not local_only(args[i + 1:], w):
                    return (f"`{raw}` would start `{w}`: agents run no containers and reach nothing on the network but this "
                            "machine, through a wrapper or not.")
        if depth < 3:
            eval_scripts = []
            if head in ("sh", "bash", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd"):
                for idx, a in enumerate(args[:-1]):
                    if re.fullmatch(r"(?i)(?:-[a-z]*c|-command|/c)", a.strip("'\"")):
                        eval_scripts.append(args[idx + 1])
            elif head in ("watch", "parallel"):
                eval_scripts = [a for a in args if not a.strip("'\"").startswith("-")]
            elif head == "env":
                for idx, a in enumerate(args):
                    ca = a.strip("'\"")
                    if ca in ("-S", "--split-string") and idx + 1 < len(args):
                        eval_scripts.append(args[idx + 1])
                    elif ca.startswith("--split-string="):
                        eval_scripts.append(ca.split("=", 1)[1])
            for sc in eval_scripts:
                s = sc.strip()
                if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
                    s = s[1:-1]
                r = shell_check(root, s, cwd=cwd, depth=depth + 1)
                if r:
                    return r
        if not box_strict:
            continue
        scripty = (".sh", ".py", ".js", ".mjs", ".ts", ".cmd", ".bat", ".ps1")
        if (head in WRAPPER_HEADS or head.startswith("-")) and any(  # "-n": what is left of `nice -n 5 <program>`
                w in TOOLCHAIN_HEADS or w.endswith(scripty) or a.strip("'\"").startswith(("./", "../"))
                                         for w, a in zip(inner, args)):
            return (f"`{raw}` only starts another program, and that one would run project code on this machine. This repo has a "
                    "box: use `bash scripts/box.sh run \"<cmd>\"` or `bash scripts/gate.sh <ID>`.")
        if head == "find" and any(a in ("-exec", "-execdir", "-ok", "-okdir") for a in args):
            return ("`find -exec` runs a program for every file it finds. This repo has a box: list the files with `find` alone, "
                    "and run what you need through `bash scripts/box.sh run \"<cmd>\"`.")
        if head in TOOLCHAIN_HEADS or raw.startswith(("./", "../")) or raw.lower().endswith(scripty):
            return (f"`{raw}` would run project code on this machine. This repo has a box: use `bash scripts/box.sh run \"<cmd>\"` "
                    "(tests, scripts, builds; offline) or `bash scripts/gate.sh <ID>`.")
    # Shell interpreters reading commands from heredocs, here-strings, or piped stdin (every box_mode, incl. ship/off)
    segs_all = segments(host_cmd)
    has_shell_interp = any(
        h in SHELL_INTERP_HEADS or (h in WRAPPER_HEADS and any(
            re.sub(r"\.exe$", "", a.strip("'\"").replace("\\", "/").rsplit("/", 1)[-1].lower()) in SHELL_INTERP_HEADS for a in a_list))
        for h, a_list, _ in segs_all)
    if has_shell_interp:
        heredocs = _extract_heredocs(host_cmd)
        herestrings = _extract_herestrings(host_cmd)
        if heredocs or herestrings:
            if depth >= 3:
                return "Nested shell script or heredoc is too deep for the guard to inspect safely."
            for body, _ in heredocs:
                r = shell_check(root, body, cwd=cwd, depth=depth + 1)
                if r:
                    return r
            for hs in herestrings:
                r = shell_check(root, hs, cwd=cwd, depth=depth + 1)
                if r:
                    return r
        # Refuse piping arbitrary stdout into a bare stdin-reading shell interpreter (`echo "..." | bash`, `printf ... | sh`)
        masked_pipe = mask_quotes(host_cmd)
        for pipeline in re.split(r"(?:&&|\|\||[;\n])", masked_pipe):
            if re.search(r"(?<!\|)\|(?!\|)", pipeline) and "<<H" not in pipeline:
                for h, a_list, raw_h in segments(pipeline):
                    if _bare_stdin_shell(h, a_list):
                        return (f"Piping commands into `{raw_h}` hides what will run. Write the commands directly "
                                "so the guard can inspect them.")
    if box_strict:
        extra = cfg.get("box_host_allow")
        return box_host_check(host_cmd, extra if isinstance(extra, list) else (), root)
    return None


def edit_log(root, agent_id):
    return root / ".tasks" / ("edits-" + (re.sub(r"[^\w-]", "", str(agent_id or ""))[:40] or "agent") + ".json")


def thrash_check(root, agent_id, rel, tool, ti):
    """A builder about to re-patch lines it changed before the last failed gate must first write its hypothesis.
    Edits are logged per agent in .tasks/edits-<agent>.json; a failed gate = a newer .tasks/<ID>.attempts file."""
    tdir = root / ".tasks"
    if not tdir.is_dir():
        return None
    f = root / rel
    try:
        text = read(f) if f.is_file() else None
    except Exception:
        return None
    if tool == "Edit":
        old = str(ti.get("old_string") or "")
        if text is None or not old or old not in text:
            return None
        i = text.index(old)
        a = text.count("\n", 0, i) + 1
        b = a + old.count("\n")
    else:  # Write: the whole file
        a, b = 1, max(1, (text if text is not None else str(ti.get("content") or "")).count("\n") + 1)
    last_fail = max([p.stat().st_mtime for p in tdir.glob("*.attempts")] or [0])
    logp = edit_log(root, agent_id)
    log = load_json(logp) or {"edits": []}
    again = last_fail and any(e.get("file") == rel and e.get("t", 0) < last_fail and not (e.get("b", 0) < a or e.get("a", 0) > b)
                              for e in log["edits"])
    if again and not any(p.stat().st_mtime > last_fail for p in tdir.glob("*.notes.md")):
        return (f"{rel} lines {a}-{b} were already changed before the last failed gate. Before editing them again, write your "
                f"hypothesis and the diagnostic that would disprove it in .tasks/<ID>.notes.md (a retry without new evidence wastes an attempt).")
    log["edits"] = (log["edits"] + [{"file": rel, "a": a, "b": b, "t": time.time()}])[-400:]
    try:
        write_lf(logp, json.dumps(log))
    except Exception:
        pass
    return None


def leader_external_kit_block(root, cmd, allow_ps_null=False, extra_allow=None):
    """Keep a target-repo leader's shell writes inside this repository, so it can't change an external kit repository (or
    any other folder) behind the file guard's back: the same rule the guard holds for Edit/Write. Every place the command
    writes (a redirect, the files of a writing program, `find -delete`, `git -C`) must be plainly inside this repository, the
    temp dir or the memory folder the human opened; a target built from a variable, a `$(...)`, `~`, `..` or after a `cd`
    the guard can't follow is refused. Best effort: a program that writes by its own means (python -c, node -e) isn't seen."""
    if not cmd or (root / "kit" / ".factory" / "kit.json").is_file():
        return None  # inside the kit repo itself, manifest and kit edits are allowed
    if re.search(r"(?:^|[\s;&|(`])(?:python3?|py)\s+[^\n;&|]*factory\.py\s+manifest\b", cmd, re.I):
        return ("Never run `factory.py manifest` on an external kit folder from inside a target repository; "
                "log a kit note (`python scripts/factory.py kit-notes add`) instead.")
    what = shell_write_outside(root, cmd, allow_ps_null=allow_ps_null, extra_allow=extra_allow)
    if what:
        return (f"This session's shell writes inside this repository or the temp dir only, with plain paths (this command has {what}). "
                "Reading an outside folder, such as the kit, is fine in a command that writes nowhere else. Never edit an external kit "
                "repository from here: log a kit note (`python scripts/factory.py kit-notes add`) and fix the kit in its own repo.")
    return None


LW_OPS = set(";&|()<>")
LW_MUTATORS = {"tee", "cp", "mv", "rm", "rmdir", "ln", "dd", "truncate", "install", "touch", "rsync", "chmod", "chown",
                "patch", "mkdir", "unlink", "shred"}
LW_RUNNERS = {"sh", "bash", "zsh", "dash", "ksh", "eval", "exec", "env", "xargs", "sudo", "nohup", "timeout", "nice",
                 "command", "builtin", "time", "watch", "parallel"}
LW_SHELL_EVALS = {"sh", "bash", "zsh", "dash", "ksh", "eval", "watch", "parallel", "cmd", "pwsh", "powershell"}
LW_PASS_WRAPPERS = LW_RUNNERS - LW_SHELL_EVALS


def _strip_unquoted_heredocs(cmd):
    """Collapse closed unquoted heredoc bodies `<<EOF ... EOF` before `shlex` parsing, returning `(cleaned, extra_subst_bodies)`
    so plain text/apostrophes/`>` inside heredoc bodies don't break `lw_words` while any `$(...)`/backtick inside them is still checked."""
    out, bodies, i, n, q, word_start, pending = [], [], 0, len(cmd), "", True, None
    while i < n:
        c = cmd[i]
        if q == "'":
            q = "" if c == "'" else q
            out.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            out.append(cmd[i:i + 2])
            i, word_start = i + 2, False
            continue
        if q == '"':
            q = "" if c == '"' else q
            out.append(c)
            i += 1
            continue
        if c in "'\"":
            q = c
            out.append(c)
            i, word_start = i + 1, False
            continue
        if c == "#" and word_start:
            j = cmd.find("\n", i)
            out.append(cmd[i:] if j < 0 else cmd[i:j])
            i = n if j < 0 else j
            continue
        if cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<"):
            m = re.match(r"<<(-?)[ \t]*(\w+)", cmd[i:])
            if m:
                pending = (m.group(2), bool(m.group(1)))
                out.append("<<H")
                i, word_start = i + m.end(), False
                continue
        if c == "\n" and pending is not None:
            delim, strip_t = pending
            pending = None
            lines = cmd[i + 1:].split("\n")
            end = next((k for k, l in enumerate(lines)
                        if (l.lstrip("\t").rstrip("\r") if strip_t else l.rstrip("\r")) == delim), None)
            if end is not None:
                body = "\n".join(lines[:end])
                if "$(" in body or "`" in body:
                    _, sb = subst_mask(body)
                    bodies.extend(sb)
                i += 1 + sum(len(l) + 1 for l in lines[:end + 1])
                out.append("\n")
                word_start = True
                continue
        out.append(c)
        i, word_start = i + 1, c in " \t\n|&;()<>"
    return "".join(out), bodies


def lw_words(cmd):
    """cmd split the way a shell splits words (quotes and `\\ ` removed), operators as their own tokens; None when it can't be."""
    import shlex
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return None


def lw_commands(cmd, depth=0):
    """The simple commands in cmd, each a list of words, with the redirect operators kept as words. Recurses into
    command substitutions (`$(...)`, backticks) and shell-evaluator script arguments (`bash -c`, `eval`, `env -S`, etc.),
    but NOT into non-shell data arguments (`awk`, `grep`, `python -c`, `node -e`). None when some part can't be split."""
    if depth > 3:
        return None
    masked, subst_bodies = subst_mask(cmd)
    cleaned, hd_bodies = _strip_unquoted_heredocs(masked)
    subst_bodies = subst_bodies + hd_bodies
    words = lw_words(cleaned)
    if words is None:
        return None
    out, cur, has_shell_prog = [], [], [False]

    def finish_cmd(cwords):
        if not cwords:
            return True
        out.append(cwords)
        args = [w for j, w in enumerate(cwords) if not (set(w) <= LW_OPS and w)
                and not (j and ">" in cwords[j - 1] and set(cwords[j - 1]) <= LW_OPS)]
        k = 0
        env_s_scripts = []
        while k < len(args):
            nm = re.sub(r"\.exe$", "", norm(args[k]).rsplit("/", 1)[-1].lower())
            if nm == "env":
                j = k + 1
                while j < len(args) and (args[j].startswith("-") or re.match(r"^[A-Za-z_]\w*=", args[j])):
                    if args[j] in ("-S", "--split-string") and j + 1 < len(args):
                        env_s_scripts.append(args[j + 1])
                        j += 2
                        continue
                    if args[j].startswith("--split-string="):
                        env_s_scripts.append(args[j].split("=", 1)[1])
                    j += 1
                k = j
                continue
            if re.match(r"^[A-Za-z_]\w*=", args[k]) or nm in LW_PASS_WRAPPERS or (k and args[k].startswith("-")) or (k and re.fullmatch(r"\d+[smhd]?", args[k])):
                k += 1
                continue
            break
        for sc in env_s_scripts:
            inner = lw_commands(sc, depth + 1)
            if inner is None:
                return False
            out.extend(inner)
        if k >= len(args):
            return True
        prog = re.sub(r"\.exe$", "", norm(args[k]).rsplit("/", 1)[-1].lower())
        rest = args[k + 1:]
        scripts = []
        if prog == "eval":
            if rest:
                scripts.append(" ".join(rest))
        elif prog in ("watch", "parallel"):
            scripts.extend(a for a in rest if not a.startswith("-"))
        elif prog in SHELL_INTERP_HEADS:
            has_shell_prog[0] = True
            for idx, a in enumerate(rest[:-1]):
                if re.fullmatch(r"(?i)(?:-[a-z]*c|-command|/c)", a):
                    scripts.append(rest[idx + 1])
        for sc in scripts:
            inner = lw_commands(sc, depth + 1)
            if inner is None:
                return False
            out.extend(inner)
        return True

    for w in words:
        if w and set(w) <= LW_OPS and ">" not in w and "<" not in w:
            if not finish_cmd(cur):
                return None
            cur = []
            continue
        cur.append(w)
    if not finish_cmd(cur):
        return None
    for b in subst_bodies:
        inner = lw_commands(b, depth + 1)
        if inner is None:
            return None
        out.extend(inner)
    # If any command invokes a shell interpreter, also inspect heredoc and here-string bodies for outside writes
    if has_shell_prog[0]:
        for body, _ in _extract_heredocs(cmd):
            inner = lw_commands(body, depth + 1)
            if inner is None:
                return None
            out.extend(inner)
        for hs in _extract_herestrings(cmd):
            inner = lw_commands(hs, depth + 1)
            if inner is None:
                return None
            out.extend(inner)
    return out


def plain_inside(root, t, cwd_moved, allow_ps_null=False, extra_allow=None):
    """True when the path word t plainly names a place this session may write: /dev/null (plus PowerShell `$null` when
    `allow_ps_null` is set), the temp dir, this repository (relative, or absolute under it), the memory folder the human
    opened, or this session's validated Antigravity artifact dir. Never with a variable, `$(...)`, backtick, `~`, `..`
    (or a glob that could match it), or a relative path after a `cd` the guard can't follow."""
    t = norm(t)
    low = t.lower()
    if low in ("/dev/null", "nul", "/dev/stdout", "/dev/stderr") or (allow_ps_null and low == "$null"):
        return True
    if not t or SUBST in t or re.search(r"\$[{(\w]|`", t) or t.startswith("~"):
        return False
    comps = [c for c in t.split("/") if c]
    if any(fnmatch.fnmatchcase("..", c) for c in comps):
        return False
    if re.match(r"^[A-Za-z]:", t) and os.name != "nt":
        return False  # `C:/x` off Windows is a relative path that only looks like an outside one: never meant as a repo file
    if re.match(r"^(?:[A-Za-z]:/|/)", t):
        if re.search(r"[*?\[]", t):
            return False
        hp = _host_path(t, root)  # Git Bash spells C:\x as /c/x, and /tmp as the temp dir
        if not hp or hp == "OUTSIDE":
            return os.name != "nt" and low.startswith("/tmp/")
        a = norm(os.path.realpath(hp))
        tmp = norm(os.path.realpath(tempfile.gettempdir())).rstrip("/") + "/"
        cmp = (lambda x: x.lower()) if FOLD_CASE else (lambda x: x)
        return own_tree(root, a) or cmp(a).startswith(cmp(tmp)) or leader_memory_file(root, a) or bool(extra_allow and extra_allow(a))
    return not cwd_moved and ":" not in t


def shell_write_outside(root, cmd, allow_ps_null=False, extra_allow=None):
    """The first write in cmd to a place plain_inside doesn't accept, as text for a refusal; None when there is none."""
    cmds = lw_commands(cmd)
    if cmds is None:
        return "shell text the guard can't split into words" if re.search(r">|\b(?:" + "|".join(LW_MUTATORS) + r"|sed|perl)\b", cmd) else None
    moved = False
    for words in cmds:
        # redirects: any token holding `>` (`>`, `>>`, `>|`, `&>`, `>&`, `<>`, `;>`), except a copy of a file descriptor
        for i, tk in enumerate(words):
            if ">" in tk and set(tk) <= LW_OPS:
                tgt = words[i + 1] if i + 1 < len(words) else ""
                if tk.endswith("&") and re.fullmatch(r"\d+|-", tgt):
                    continue
                if not plain_inside(root, tgt, moved, allow_ps_null=allow_ps_null, extra_allow=extra_allow):
                    return f"a redirect to `{tgt or '?'}`"
        args = [w for j, w in enumerate(words) if not (set(w) <= LW_OPS and w)
                and not (j and ">" in words[j - 1] and set(words[j - 1]) <= LW_OPS)]
        # skip leading assignments and wrappers (env X=1, sudo, timeout 5, xargs -0 ...) to the program that runs
        k = 0
        while k < len(args):
            nm = re.sub(r"\.exe$", "", norm(args[k]).rsplit("/", 1)[-1].lower())
            if re.match(r"^[A-Za-z_]\w*=", args[k]) or nm in LW_RUNNERS or (k and args[k].startswith("-")) or (k and re.fullmatch(r"\d+[smhd]?", args[k])):
                k += 1
                continue
            break
        if k >= len(args):
            continue
        prog = re.sub(r"\.exe$", "", norm(args[k]).rsplit("/", 1)[-1].lower())
        rest = args[k + 1:]
        if "xargs" in [re.sub(r"\.exe$", "", norm(a).rsplit("/", 1)[-1].lower()) for a in args[:k]] and (
                prog in LW_MUTATORS or prog in ("sed", "perl")):
            return f"`xargs {prog}`, whose files come from its input"
        if prog in ("cd", "pushd", "popd"):
            dest = next((a for a in rest if not a.startswith("-") or a == "-"), "")
            if prog != "cd" or not dest or dest == "-" or not plain_inside(root, dest, moved, allow_ps_null=allow_ps_null, extra_allow=extra_allow) or dest.startswith("/") or re.match(r"^[A-Za-z]:", dest):
                moved = True
            continue
        files = []
        if prog in LW_MUTATORS:
            files = [re.sub(r"^(?:of|if)=", "", a) for a in rest if not a.startswith("-") and not (prog in ("chmod", "chown") and a is rest[0])]
        elif prog in ("sed", "perl") and any(re.match(r"^-[A-Za-z]*i", a) or a.startswith("--in-place") for a in rest):
            files = [a for a in rest if not a.startswith("-")][1:] if not any(a in ("-e", "--expression") for a in rest) else \
                [a for j, a in enumerate(rest) if not a.startswith("-") and not (j and rest[j - 1] in ("-e", "--expression"))]
        elif prog == "find" and any(a in ("-delete", "-exec", "-execdir", "-ok", "-fprint", "-fls", "-fprintf") for a in rest):
            files = [a for a in rest if not a.startswith("-")][:1] or ["."]
        elif prog == "git":
            for j, a in enumerate(rest):
                if a in ("-C", "--git-dir", "--work-tree") and j + 1 < len(rest):
                    files.append(rest[j + 1])
                elif a.startswith(("--git-dir=", "--work-tree=")):
                    files.append(a.split("=", 1)[1])
        for f in files:
            if not plain_inside(root, f, moved, allow_ps_null=allow_ps_null, extra_allow=extra_allow):
                return f"`{prog}` on `{f}`"
    return None


_AGY_ARTIFACT_DIR_RE = re.compile(
    r"/(?:\.gemini/)?antigravity(?:-[a-z0-9]+)?/(?:brain(?:/([A-Za-z0-9][A-Za-z0-9._-]{2,}))?|artifacts(?:/([A-Za-z0-9][A-Za-z0-9._-]{2,}))?)$",
    re.I,
)


def agy_artifact_file(inp, abs_path, root):
    """True when abs_path (already realpath-normalized) is a plain file under this Antigravity session's own
    `artifactDirectoryPath` (or `~/.gemini/antigravity*/brain/<conversationId>/`), never `.system_generated/` and never overlapping a repo."""
    if not isinstance(inp, dict) or not abs_path:
        return False
    cid = str(inp.get("conversationId") or "").strip()
    if cid and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,}", cid):
        return False
    bases = []
    ad_raw = str(inp.get("artifactDirectoryPath") or "").strip()
    if ad_raw:
        ad = norm(os.path.realpath(os.path.expanduser(norm(ad_raw)))).rstrip("/")
        m = _AGY_ARTIFACT_DIR_RE.search(ad)
        seg_id = (m.group(1) or m.group(2) or "") if m else ""
        if m and (not cid or not seg_id or (seg_id.lower() == cid.lower() if FOLD_CASE else seg_id == cid)):
            bases.append(ad)
    elif cid:
        ghome = norm(os.path.realpath(os.path.expanduser("~/.gemini"))).rstrip("/")
        for prod in ("antigravity", "antigravity-cli", "antigravity-ide"):
            bases.append(f"{ghome}/{prod}/brain/{cid}")
    if not bases:
        return False
    root_real = norm(os.path.realpath(str(root))).rstrip("/")
    cmp = (lambda x: x.lower()) if FOLD_CASE else (lambda x: x)
    a_cmp = cmp(norm(abs_path))
    for b in bases:
        b_cmp = cmp(b)
        if b_cmp == cmp(root_real) or b_cmp.startswith(cmp(root_real) + "/") or cmp(root_real).startswith(b_cmp + "/"):
            continue
        if not a_cmp.startswith(b_cmp + "/"):
            continue
        rest = norm(abs_path)[len(b) + 1:]
        parts = [c for c in rest.split("/") if c]
        if not parts or any(c in (".", "..") or ":" in c or c != c.rstrip(". ") or c.lower() == ".system_generated" for c in parts):
            return False
        return True
    return False


def leader_plan_file(abs_path):
    """True when abs_path (already realpath-normalized) is a direct `.md` file inside `<claude_home>/plans/`."""
    plans = norm(os.path.realpath(os.path.expanduser(str(claude_home() / "plans")))).rstrip("/")
    low_a, low_p = abs_path.lower(), plans.lower() + "/"
    if not low_a.startswith(low_p):
        return False
    rest = low_a[len(low_p):]
    return len(rest) > 3 and "/" not in rest and rest.endswith(".md") and rest == rest.rstrip(". ") and ":" not in rest


FOLD_CASE = os.name == "nt" or sys.platform == "darwin"  # where the file system ignores case, so must a path compare


def memory_folder_name(root):
    """Claude Code's auto-memory folder name for this checkout: its path, each character that is not a letter or digit as `-`."""
    return re.sub(r"[^A-Za-z0-9]", "-", norm(os.path.realpath(str(root))).rstrip("/"))


def memory_store(root):
    """The per-user switch (outside every repository, like a trust approval) that opens this checkout's memory folder."""
    import hashlib
    return lock_dir() / "memory" / (hashlib.sha256(memory_folder_name(root).encode("utf-8")).hexdigest()[:32] + ".on")


def memory_allowed(root):
    try:
        return memory_store(root).read_text(encoding="utf-8").strip() == memory_folder_name(root)
    except OSError:
        return False


def memory_cmd(root, argv):
    """`memory` shows the switch; `memory --allow` (the ask rule: the human's yes) opens this checkout's Claude Code
    memory folder to the leader; `memory --deny` closes it."""
    p, name = memory_store(root), memory_folder_name(root)
    if argv == ["memory", "--allow"]:
        p.parent.mkdir(parents=True, exist_ok=True)
        write_lf(p, name + "\n")
        return f"MEMORY=ALLOWED folder={name}", 0
    if argv == ["memory", "--deny"]:
        p.unlink(missing_ok=True)
        return f"MEMORY=CLOSED folder={name}", 0
    if len(argv) > 1:
        return "MEMORY=ERROR use exactly `python scripts/factory.py memory --allow` (the human approves) or `memory --deny`", 2
    return f"MEMORY={'ALLOWED' if memory_allowed(root) else 'CLOSED'} folder={name}", 0


def leader_memory_file(root, abs_path):
    """True when abs_path (already realpath-normalized) is a direct `.md` file in Claude Code's auto-memory folder of
    this checkout (`<claude_home>/projects/<memory_folder_name>/memory/`) and the human opened it (`memory --allow`).
    That folder is loaded into every later session, so it stays closed by default. Another project's stays closed."""
    if not memory_allowed(root):
        return False
    home = norm(os.path.realpath(os.path.expanduser(str(claude_home())))).rstrip("/")
    want = home + "/projects/" + memory_folder_name(root) + "/memory/"
    a, w = (abs_path.lower(), want.lower()) if FOLD_CASE else (abs_path, want)
    if not a.startswith(w):
        return False
    name = abs_path[len(want):]
    return len(name) > 3 and "/" not in name and name.lower().endswith(".md") and name == name.rstrip(". ") and ":" not in name


AGENT_KEY = re.compile(
    r'"(?:agent_id|agentId|subagent_id|subagentId|parent_session_id|parentSessionId|parent_conversation_id|parentConversationId)"\s*:\s*(?:"[^"]|[-0-9\[{t])'
    r'|"(?:is_subagent|isSubagent)"\s*:\s*true'
)  # the key with a value; inside a text its quotes are escaped

MANDOS_SUBAGENT_ROLES = {
    "implementer", "reviewer", "security-reviewer", "ui-reviewer",
    "device-tester", "web-tester", "advisor", "researcher", "challenger",
}
READONLY_SUBAGENT_ROLES = {"reviewer", "security-reviewer", "ui-reviewer", "researcher", "challenger", "advisor"}
SUBAGENT_CACHE = ".tasks/.subagents-cache.json"


def _normalize_agent_role(raw_type, raw_role=""):
    """Map a harness-specific subagent typeName / role title to a canonical Mandos subagent role."""
    t = str(raw_type or "").split(":")[-1].strip().lower().replace("_", "-")
    if t == "builder" or t == "builder-risky":
        return "implementer"
    if t == "security":
        return "security-reviewer"
    if t == "ui":
        return "ui-reviewer"
    if t == "device":
        return "device-tester"
    if t == "web":
        return "web-tester"
    if t in MANDOS_SUBAGENT_ROLES:
        return t
    rl = str(raw_role or "").strip().lower()
    if rl:
        if "security" in rl and ("review" in rl or "audit" in rl or "probe" in rl):
            return "security-reviewer"
        if ("ui" in rl or "visual" in rl or "ux" in rl) and "review" in rl:
            return "ui-reviewer"
        if any(w in rl for w in ("review", "recheck", "re-check", "survey", "auditor")):
            return "reviewer"
        if "web" in rl and ("test" in rl or "check" in rl or "audit" in rl):
            return "web-tester"
        if ("device" in rl or "mobile" in rl or "android" in rl or "ios" in rl) and "test" in rl:
            return "device-tester"
        if any(w in rl for w in ("implement", "builder", "fix", "patch", "task ")):
            return "implementer"
        if "advis" in rl:
            return "advisor"
        if "challeng" in rl:
            return "challenger"
        if "research" in rl:
            return "researcher"
    if t == "research":
        return "researcher"
    return t or "subagent"


def _agy_brain_dirs(inp, cid):
    """Candidate Antigravity `brain/` parent folders for `cid`."""
    dirs = []
    for key in ("artifactDirectoryPath", "transcriptPath"):
        raw = str(inp.get(key) or "").strip()
        if not raw:
            continue
        p = Path(os.path.expanduser(norm(raw)))
        for cand in [p, *p.parents]:
            if cand.name == cid and cand.parent.name.lower() == "brain" and cand.parent.is_dir():
                if cand.parent not in dirs:
                    dirs.append(cand.parent)
                break
    ghome = Path(os.path.expanduser("~/.gemini"))
    if ghome.is_dir():
        for prod in ("antigravity-cli", "antigravity", "antigravity-ide"):
            bd = ghome / prod / "brain"
            if bd.is_dir() and bd not in dirs:
                dirs.append(bd)
    return dirs


def _agy_subagent_info(inp, root):
    """Return `(True, cid, norm_role)` when `inp['conversationId']` is an Antigravity subagent, else `(False, '', '')`.
    Checks `<brain>/<parent>/.system_generated/subagents/<cid>.json` with a positive cache in `.tasks/.subagents-cache.json`."""
    cid = str(inp.get("conversationId") or "").strip()
    if not cid or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,}", cid):
        return False, "", ""
    cache_p = (Path(root) / SUBAGENT_CACHE) if root and (Path(root) / ".tasks").is_dir() else None
    cache = (load_json(cache_p) if cache_p and cache_p.is_file() else None) or {}
    hit = cache.get(cid)
    if isinstance(hit, dict) and hit.get("is_subagent") is True:
        return True, cid, str(hit.get("type") or "subagent")
    for bdir in _agy_brain_dirs(inp, cid):
        try:
            entries = list(os.scandir(str(bdir)))
        except OSError:
            continue
        for ent in entries:
            if not ent.is_dir(follow_symlinks=False) or ent.name == cid:
                continue
            desc_p = Path(ent.path) / ".system_generated" / "subagents" / f"{cid}.json"
            if not desc_p.is_file():
                continue
            meta = load_json(desc_p) or {}
            sd = meta.get("subagentDescriptor") if isinstance(meta.get("subagentDescriptor"), dict) else {}
            norm_t = _normalize_agent_role(sd.get("typeName"), sd.get("role"))
            if cache_p and _no_symlink_under(Path(root), cache_p):
                cache[cid] = {"is_subagent": True, "type": norm_t, "role": str(sd.get("role") or ""), "t": int(time.time())}
                if len(cache) > 200:
                    oldest = sorted(cache.items(), key=lambda kv: int((kv[1] if isinstance(kv[1], dict) else {}).get("t") or 0))
                    cache = dict(oldest[-150:])
                try:
                    write_lf(cache_p, json.dumps(cache))
                except OSError:
                    pass
            return True, cid, norm_t
    return False, "", ""


def _hook_protocol(inp):
    """Detect hook wire protocol: `'agy'` (Antigravity protojson), `'gemini'` (Gemini CLI), `'cursor'` (Cursor), or `'claude'`."""
    if not isinstance(inp, dict):
        return "claude"
    if ("toolCall" in inp
            or ("hookEventName" in inp and "hook_event_name" not in inp)
            or ("workspacePaths" in inp and "tool_name" not in inp)):
        return "agy"
    ev = str(inp.get("hook_event_name") or "")
    if ev in ("BeforeTool", "AfterTool", "AfterAgent", "BeforeAgent"):
        return "gemini"
    if ev in ("beforeShellExecution", "beforeMCPExecution", "beforeReadFile", "afterFileEdit") or "workspace_roots" in inp:
        return "cursor"
    return "claude"


def _env_agent_override():
    role_raw = (os.environ.get("FACTORY_AGENT_ROLE") or os.environ.get("MANDOS_AGENT_ROLE") or "").strip()
    aid_raw = (os.environ.get("FACTORY_AGENT_ID") or os.environ.get("MANDOS_AGENT_ID") or "").strip()
    if role_raw and role_raw.lower() not in ("leader", "main", "coordinator", "0", "false"):
        nt = _normalize_agent_role(role_raw, "")
        return True, (aid_raw or f"env-{nt}"), nt
    if aid_raw:
        return True, aid_raw, "subagent"
    return False, "", ""


def _resolve_hook_agent(inp, root, proto):
    """Universal subagent identity `(is_agent, agent_id, agent_type)` across Claude Code, Antigravity, Codex, OpenCode, Gemini CLI, and Cursor."""
    env_is, env_id, env_t = _env_agent_override()
    if env_is:
        return True, env_id, env_t
    if not isinstance(inp, dict):
        return False, "", ""
    raw_aid = str(inp.get("agent_id") or inp.get("agentId") or inp.get("subagent_id") or inp.get("subagentId") or "").strip()
    parent_id = str(inp.get("parent_session_id") or inp.get("parentSessionId")
                    or inp.get("parent_conversation_id") or inp.get("parentConversationId") or "").strip()
    flag_sub = bool(inp.get("is_subagent") is True or inp.get("isSubagent") is True)
    raw_t = str(inp.get("agent_type") or inp.get("agentType") or inp.get("subagent_type") or inp.get("subagentType") or "").strip()
    raw_role = str(inp.get("agent_role") or inp.get("agentRole") or inp.get("role") or "").strip()
    has_non_leader_t = bool(raw_t and raw_t.lower() not in ("leader", "main", "coordinator", "primary"))
    if raw_aid or parent_id or flag_sub or has_non_leader_t:
        eff_id = raw_aid or str(inp.get("conversationId") or inp.get("session_id") or parent_id or "subagent")
        return True, eff_id, _normalize_agent_role(raw_t, raw_role)
    if proto == "agy":
        return _agy_subagent_info(inp, root)
    return False, "", ""


def _extract_edit_old_string(args):
    """Extract edited target snippet across single-target and multi-chunk edit tools for `thrash_check`."""
    for k in ("old_string", "Target", "TargetContent", "old_str", "search"):
        v = args.get(k)
        if isinstance(v, str) and v:
            return v
    for lk in ("Edits", "edits", "ReplacementChunks", "chunks"):
        arr = args.get(lk)
        if isinstance(arr, list):
            for item in arr:
                if isinstance(item, dict):
                    for k in ("Target", "TargetContent", "old_string", "old_str"):
                        v = item.get(k)
                        if isinstance(v, str) and v:
                            return v
    return ""


def _normalize_hook_call(inp, proto):
    """Normalize `(canonical_tool, tool_input_dict, raw_tool_name)` across Claude Code, Antigravity, Codex, OpenCode, Gemini CLI, and Cursor."""
    if proto == "agy":
        tc = inp.get("toolCall") if isinstance(inp.get("toolCall"), dict) else {}
        raw_name = str(tc.get("name") or "").strip()
        args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
    elif proto == "cursor" and str(inp.get("hook_event_name") or "") == "beforeShellExecution" and "tool_name" not in inp:
        raw_name = "beforeShellExecution"
        args = {"command": str(inp.get("command") or "")}
    else:
        raw_name = str(inp.get("tool_name") or inp.get("toolName") or "").strip()
        ti_raw = inp.get("tool_input") if "tool_input" in inp else inp.get("toolInput")
        args = ti_raw if isinstance(ti_raw, dict) else {}
    low = raw_name.lower()
    if raw_name == "PowerShell" and proto == "claude":
        return "PowerShell", {"command": str(args.get("command") or args.get("CommandLine") or "")}, raw_name
    if low in ("bash", "run_command", "run_shell_command", "shell", "exec_command", "execute_command", "terminal", "beforeshellexecution", "powershell"):
        cmd_s = str(args.get("CommandLine") or args.get("command") or args.get("Command") or args.get("cmd") or args.get("script") or "")
        return "Bash", {"command": cmd_s}, (raw_name or "Bash")
    if low in ("write", "write_file", "write_to_file", "create_file", "save_file"):
        fp = str(args.get("file_path") or args.get("Path") or args.get("TargetFile") or args.get("path") or args.get("target_file") or "")
        ct = str(args.get("content") or args.get("Content") or args.get("CodeContent") or args.get("file_text") or "")
        return "Write", {"file_path": fp, "content": ct}, (raw_name or "Write")
    if low in ("edit", "multiedit", "edit_file", "replace", "replace_file_content", "multi_replace_file_content", "str_replace_editor", "patch_file"):
        fp = str(args.get("file_path") or args.get("Path") or args.get("TargetFile") or args.get("path") or args.get("target_file") or "")
        return "Edit", {"file_path": fp, "old_string": _extract_edit_old_string(args)}, (raw_name or "Edit")
    if low == "notebookedit":
        fp = str(args.get("notebook_path") or args.get("file_path") or args.get("Path") or "")
        return "NotebookEdit", {"notebook_path": fp}, (raw_name or "NotebookEdit")
    if low in ("agent", "task", "invoke_subagent", "spawn_agent", "delegate", "subagent"):
        raw_st = args.get("subagent_type") or args.get("TypeName") or args.get("agent_type") or args.get("type") or ""
        raw_rl = args.get("Role") or args.get("role") or args.get("description") or ""
        ws = str(args.get("isolation") or args.get("Workspace") or args.get("workspace") or "").strip().lower()
        iso = "worktree" if ws in ("worktree", "branch", "share") else ""
        pr = str(args.get("prompt") or args.get("Prompt") or args.get("task") or "")
        return "Agent", {"subagent_type": _normalize_agent_role(raw_st, raw_rl), "prompt": pr, "isolation": iso}, (raw_name or "Agent")
    if low in ("askuserquestion", "ask_question", "ask_user"):
        return "AskUserQuestion", args, (raw_name or "AskUserQuestion")
    if low == "subagenthandback":
        return "SubagentHandback", args, raw_name
    if low == "send_message":
        msg_s = str(args.get("Message") or args.get("message") or args.get("content") or "")
        return "SendMessage", {"message": msg_s, "recipient": str(args.get("Recipient") or args.get("recipient") or "")}, raw_name
    return raw_name, args, (raw_name or "?")


def hook(name):
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    try:
        inp = json.loads(raw or "{}")
    except Exception:
        inp = None
    env_agent, _, _ = _env_agent_override()
    bad = None
    if not isinstance(inp, dict):
        bad = "is not a JSON object"
    elif (inp.get("agent_id") or env_agent) and name == "guard":
        ti_chk = inp.get("tool_input", {}) if "tool_input" in inp else (inp.get("toolCall", {}).get("args", {}) if isinstance(inp.get("toolCall"), dict) else {})
        if not isinstance(ti_chk, dict):
            bad = "has a tool_input that is not an object"
    if bad:
        # An agent's guard call is refused (a changed hook format must not open every tool to it); the leader's goes
        # through with a warning, so a harness update never locks the human out.
        agent_call = env_agent or (bool(inp.get("agent_id") or inp.get("agentId") or inp.get("subagent_id")) if isinstance(inp, dict) else bool(AGENT_KEY.search(raw)))
        sys.stderr.write(f"[factory hook warning] the {name or '?'} hook's input {bad}; "
                         f"{'the agent call is refused' if agent_call else 'not checked'}\n")
        if name == "guard" and agent_call:
            print(json.dumps({"decision": "deny", "reason": f"[factory] the hook input {bad}, so the guard can't check this agent call and refuses it",
                              "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": f"[factory] the hook input {bad}, so the guard can't check this "
                                                                                 "agent call and refuses it; the leader runs `python scripts/factory.py doctor`"}}))
        return
    # The call's own folder first (a worktree is its own checkout), then the session's project, then the repository this
    # script is installed in: an agent that changed into another folder is still judged by this repository's rules.
    global _HOOK_AGENT
    proto = _hook_protocol(inp)
    is_agy = proto == "agy"
    json_always = proto in ("agy", "gemini", "cursor")
    ws_paths = inp.get("workspacePaths") if is_agy else inp.get("workspace_roots")
    eff_cwd = inp.get("cwd") or (ws_paths[0] if isinstance(ws_paths, list) and ws_paths and isinstance(ws_paths[0], str) else None)
    here = Path(__file__).resolve().parent.parent
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("GEMINI_PROJECT_DIR")
    root = ((guard_root(eff_cwd) if eff_cwd else None) or (guard_root(proj) if proj else None)
            or (here if (here / ".factory.json").is_file() else None))
    agent, agent_id_val, t = _resolve_hook_agent(inp, root, proto)
    _HOOK_AGENT = agent  # set before anything below can raise: an agent's call fails closed
    if not root:
        if json_always:
            sys.stdout.buffer.write(b"{}")
        return
    kind = "reviewer" if t in ("reviewer", "security-reviewer", "ui-reviewer") else t
    out = None
    log_tool = str(inp.get("tool_name") or "?")

    def deny(reason):
        msg_r = "[factory] " + reason
        if proto in ("agy", "gemini"):
            return {"decision": "deny", "reason": msg_r}
        if proto == "cursor":
            return {"permission": "deny", "user_message": msg_r, "agent_message": msg_r}
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": msg_r}}

    if name == "guard":
        tool, ti, log_tool = _normalize_hook_call(inp, proto)
        if tool in ("Edit", "Write", "NotebookEdit"):
            raw_fp = norm(ti.get("file_path") or ti.get("notebook_path") or "")
            rel = rel_path(root, raw_fp)
            low = rel.lower()
            parts = [c for c in re.sub(r"^[A-Za-z]:", "", raw_fp).split("/") if c not in ("", ".", "..")]
            bad_win_path = ":" in re.sub(r"^[A-Za-z]:", "", raw_fp) or any(c != c.rstrip(". ") for c in parts)
            if agent and bad_win_path:
                out = deny("A path with `:` after the drive or a part ending in a dot or space names a different file on "
                           "Windows than it seems. Write the plain path.")
            elif low == STAMP:
                out = deny("The gate stamp is written only by scripts/gate.sh, and signed: a line written by hand is not a stamp, so the "
                           "commit would run the gate anyway. Run `bash scripts/gate.sh <ID>`" + ("." if agent else
                           "; to commit leader-owned files use `python scripts/factory.py commit-protected \"<msg>\" --files <a,b>`; "
                           "to drop an old stamp, `rm .tasks/.gate-pass`."))
            elif not agent and not low.startswith(".tasks/") and not rel.startswith("OUTSIDE:"):
                ab = active_in_tree_builder(root)
                if ab:
                    out = deny(f"An in-tree builder ({ab}) is running in this checkout. Wait for it to return before "
                               f"editing {rel} so you don't trip Owns or sweep extra files into its gate/commit "
                               "(writes under .tasks/ are still allowed).")
            elif rel.startswith("OUTSIDE:"):
                tmp = norm(os.path.realpath(tempfile.gettempdir())).lower().rstrip("/") + "/"
                plan_ok = (not agent and not bad_win_path and tool in ("Edit", "Write")
                           and (leader_plan_file(rel[8:]) or leader_memory_file(root, rel[8:])
                                or (is_agy and agy_artifact_file(inp, rel[8:], root))))
                if not (rel[8:].lower().startswith(tmp) or rel[8:].startswith("/tmp/") or plan_ok):
                    who = "Agents" if agent else "This session"
                    where = "the temp dir" if agent else (
                        "the temp dir, this session's Antigravity artifact directory, a Plan Mode file, or this repository's Claude memory folder "
                        "once the human approves `python scripts/factory.py memory --allow`" if is_agy else
                        "the temp dir, a Plan Mode file, or this repository's Claude memory folder "
                        "once the human approves `python scripts/factory.py memory --allow`")
                    out = deny(f"{who} may write inside this repository (or {where}) only, not {rel[8:]} "
                               "(never edit an external kit repo or another project from here; log a kit note with `factory.py kit-notes add`).")
            elif agent and low.startswith(".tasks/") and not AGENT_FILE_RE.match(rel):
                out = deny(f"Agents write only their own files in .tasks/ ({AGENT_FILES_TEXT}), not {rel}.")
            elif agent and t in READONLY_SUBAGENT_ROLES and not low.startswith(".tasks/"):
                out = deny(f"Role `{t}` is read-only on repository files (cannot modify {rel}). Write findings or notes only in your `.tasks/` report ({AGENT_FILES_TEXT}).")
            elif agent:
                af = arch_file(root)
                extra = tuple(json.loads(read(root / ".factory.json") or "{}").get("protected_paths") or []) + ((af,) if af != ARCH_FILE else ())
                if low.rsplit("/", 1)[-1] in STEER_NAMES or ".git" in low.split("/") or any(low.endswith("/" + k) for k in KIT_SCRIPTS) or any(low == p.lower().rstrip("/") or low.startswith(p.lower()) for p in PROTECTED + extra):
                    out = deny(f"{rel} is leader-owned (hooks, gate, settings, CI, scanner config, instruction files). Note the need in .tasks/<ID>.notes.md, return GATE=NOT RUN.")
                elif tool in ("Edit", "Write") and not low.startswith(".tasks/"):
                    reason = thrash_check(root, agent_id_val, rel, tool, ti)
                    out = deny(reason) if reason else None
        elif tool == "PowerShell" and agent:
            out = deny("Agents use the Bash tool (Git Bash): a PowerShell script block inside an allowed command can run "
                       "anything, and the guard can't read it.")
        elif tool in ("Bash", "PowerShell"):
            cmd = str(ti.get("command") or "")
            m = agent_git_refusal(cmd, root, eff_cwd) if agent else None
            if agent and m is None and t in READONLY_SUBAGENT_ROLES:
                for gh, ga, _ in segments(mask_box_run(cmd) if factory_cfg(root).get("box") else cmd):
                    if gh == "git":
                        gclean = [x.strip("'\"") for x in ga]
                        gi = 0
                        while gi < len(gclean) and gclean[gi].startswith("-"):
                            gi += 2 if gclean[gi] in GIT_VALUE_OPTS else 1
                        if gi < len(gclean) and gclean[gi] in ("add", "restore", "checkout"):
                            m = gclean[gi]
                            break
            if re.search(r"--no-veri[a-z]*\b", cmd) or commit_skips_hooks(cmd):
                out = deny("--no-verify, its short form -n on `git commit`, and anything that points git away from this repository's "
                           "hooks (a hooks path, GIT_CONFIG_* or GIT_DIR on the command) are blocked: the gate is the evidence.")
            elif re.search(r"(?:^|[\s;&|(`'\"/])git(?:\.exe)?\s[^;&|]*\b(?:commit|merge)\b", cmd) and not hooks_active(root):
                out = deny(hooks_problem(root) or "This repository's git hooks are not active, so a commit now would skip the gate.")
            elif m and m.startswith("outside:"):
                out = deny(f"git {m[8:].strip()} is outside this repository. Agents run git in this repository and its own worktrees only "
                           "(another folder's git config can name programs to run): run it from the repository, with no `cd` out of it on the line.")
            elif m:
                ro_note = f"Role `{t}` is read-only: use read-only git (status, diff, log, show...)." if t in READONLY_SUBAGENT_ROLES else \
                          "Agents run read-only git (status, diff, log, show...), `git add`, `git restore` and `git checkout -- <path>`; return your one-line result."
                out = deny(f"`git {m}` is not allowed here. {ro_note}")
            elif agent:
                reason = shell_check(root, cmd, eff_cwd)
                out = deny(reason) if reason else None
            else:
                ps_null_ok = bool((proto in ("agy", "gemini", "cursor") or tool == "PowerShell" or os.name == "nt")
                                  and (proto != "claude" or tool == "PowerShell")
                                  and not re.search(r"(?i)(?:^|[\s;&|(])(?:\$env:)?null\s*=", cmd))
                agy_allow = (lambda a: agy_artifact_file(inp, a, root)) if is_agy else None
                reason = (review_block(root, cmd) or leader_owns_block(root, cmd)
                          or leader_external_kit_block(root, cmd, allow_ps_null=ps_null_ok, extra_allow=agy_allow))
                out = deny(reason) if reason else None
                if not out and re.search(r"(?:^|[\s;&|(`'\"/])git(?:\.exe)?\s[^;&|]*\bcommit\b", cmd):
                    clear_active_builder(root)
        elif tool == "AskUserQuestion":
            if agent:
                out = deny("Only the leader asks the human. Put the question in your notes and return your one-line result.")
            elif proto == "claude" and (not question_mod() or question_minutes(root) == 0):
                no_timer = question_minutes(root) == 0
                out = deny("The question dialog has no time limit here ("
                           + ("question_timeout_min is 0" if no_timer else "the question-timeout mod is not installed")
                           + "), so it would stop the session until someone answers. Ask in plain text instead"
                           + ("" if no_timer else " and start the background timer")
                           + " (.factory/leader.md, Questions; `python scripts/factory.py doctor` says which on its `questions` line).")
        elif tool == "Agent" and not agent:
            reason = review_cap_block(root, ti)
            if reason:
                out = deny(reason)
            else:
                auto_baseline_leader_docs(root, ti)
        elif tool == "SubagentHandback":
            reason = check_report(root, kind, str(ti.get("message") or ""), True, t)
            out = deny("evidence check: " + reason) if reason else None
            if not out and t == "implementer":
                clear_active_builder(root)
        elif tool == "SendMessage" and agent:
            msg_s = str(ti.get("message") or "")
            if any(l.strip().strip("`*_ ").startswith(("GATE=", "VERDICT=", "DEVICE=", "WEB=", "ADVICE=", "SURVEY=", "PROBE READY ")) for l in msg_s.splitlines()):
                reason = check_report(root, kind, msg_s, False, t)
                out = deny("evidence check: " + reason) if reason else None
                if not out:
                    if t == "implementer":
                        clear_active_builder(root)
                    gm = last_match(msg_s, GATE_LINE)
                    if gm and gm.group(1) == "PASS":
                        try:
                            edit_log(root, agent_id_val).unlink(missing_ok=True)
                        except OSError:
                            pass
            elif t == "implementer":
                clear_active_builder(root)
    elif name == "subagent_stop" and not (inp.get("stop_hook_active") or inp.get("continuationActive")):
        msg = str(inp.get("last_assistant_message") or inp.get("prompt_response") or "")
        if any(l.strip().strip("`*_ ").startswith(("GATE=", "VERDICT=", "DEVICE=", "WEB=", "ADVICE=", "SURVEY=", "PROBE READY ")) for l in msg.splitlines()):
            reason = check_report(root, kind, msg, False, t)
            if reason:
                blk_msg = "[factory evidence check] " + reason
                out = {"decision": "continue" if is_agy else "block", "reason": blk_msg}
        if not out and t == "implementer":
            clear_active_builder(root)
        gm = last_match(msg, GATE_LINE)
        # Only a builder that passed is done with its log. One that failed, hit its turn limit or stopped without a GATE line
        # may be resumed: the log stops a blind second patch (`tidy` clears logs older than a day).
        if not out and gm and gm.group(1) == "PASS":
            try:
                edit_log(root, agent_id_val).unlink(missing_ok=True)
            except OSError:
                pass
    elif name == "session_state" and not agent:
        if inp.get("source") in ("startup", "clear", None):
            clear_active_builder(root)
        text = render_state(root)
        leader_doc = root / ".factory" / "leader.md"
        if leader_doc.is_file():
            text = read(leader_doc).strip() + "\n\n" + text
        tstate, tdetail, _ = trust_status(root)
        if tstate != "OK":
            text = (f"TRUST={tstate} {tdetail}\n(instruction, settings or command files in this repo changed, went missing or were never approved "
                    "on this machine. gate.sh, box.sh, verify and second-opinion run what the command files say, so they refuse to run until "
                    "the human has read the files `python scripts/factory.py trust` lists and replied `trust ok`; then run `trust --accept`)\n\n") + text
        ap = root / ".tasks" / "AUTOPILOT.md"
        auto = ap.is_file() and re.search(r"(?im)^Autopilot:\s*on\b", read(ap))
        nxt = "Continue with /factory-build."
        if auto:
            nxt = "AUTOPILOT IS ON: continue with /factory-auto (the human is away; never wait for them)."
            text = read(ap)[:2500] + "\n\n" + text
        elif not feature_open(root):
            bl, _ = backlog(root, top=5)
            last_bl = bl.splitlines()[-1] if bl else ""
            if re.search(r"\bfreeze=yes\b", last_bl) or re.search(r"\bspecs=0\s+todo=0\b", last_bl):
                text += ("\n\nNo feature is open, and nothing release-blocking is queued (or a freeze is on). "
                         "Tell the human so, ask what they want next, and put no `go` in `Next:`.\n" + bl)
            else:
                text += ("\n\nNo feature is open. Suggest the next one now (leader protocol, \"Next feature\"): pick from the actionable "
                         "items below (never deferred/nit sections), say why in one line, write `Next feature:` and `Alternatives:` "
                         "in .tasks/STATE.md, and ask the human to reply `go`.\n" + bl)
        if text.strip():
            msg_body = f"[factory] State recovered from disk after {inp.get('source', 'startup')}. {nxt}\n" + text[:12000]
            if is_agy:
                out = {"injectSteps": [{"systemMessage": {"systemMessage": msg_body}}]}
            else:
                out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg_body}}
    elif name == "permission_denied":  # auto mode refused a call: keep a line, so the leader and the human can see what and why
        ti = inp.get("tool_input") or {}
        what = str(ti.get("command") or ti.get("file_path") or ti.get("url") or "").replace("\n", " ")[:120]
        try:
            (root / ".tasks").mkdir(exist_ok=True)
            with open(root / ".tasks" / "denials.md", "a", encoding="utf-8", newline="\n") as f:
                f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} {inp.get('tool_name') or '?'}{f' ({t})' if agent and t else ''}: "
                        f"{str(inp.get('reason') or 'no reason given').strip()[:200]} | {what}\n")
        except OSError:
            pass
        log_telemetry(root, "hook", hook="permission_denied", who=(t or ("agent" if agent else "leader")),
                      tool=str(inp.get("tool_name") or "?"), rule="auto_mode", harness=proto,
                      why=str(inp.get("reason") or "auto-mode refusal"))
    elif name == "stop" and not agent and not (inp.get("stop_hook_active") or inp.get("continuationActive")):
        reason = stop_check(root, inp)
        if reason:
            out = {"decision": "continue" if is_agy else "block", "reason": "[factory] " + reason}
    if out:
        if name == "guard":
            w_str = ""
            if isinstance(out.get("hookSpecificOutput"), dict) and out["hookSpecificOutput"].get("permissionDecision") == "deny":
                w_str = str(out["hookSpecificOutput"].get("permissionDecisionReason") or "")
            elif out.get("decision") == "deny":
                w_str = str(out.get("reason") or "")
            elif out.get("permission") == "deny":
                w_str = str(out.get("agent_message") or out.get("user_message") or "")
            if w_str:
                log_telemetry(root, "hook", hook="guard", who=(t or ("agent" if agent else "leader")),
                              tool=log_tool, rule=_classify_hook_rule("guard", w_str), harness=proto, why=w_str)
        elif name == "subagent_stop" and out.get("decision") in ("block", "continue"):
            w_str = str(out.get("reason") or "")
            log_telemetry(root, "hook", hook="subagent_stop", who=(t or "agent"), tool="SubagentStop",
                          rule="evidence_check", harness=proto, why=w_str)
        sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
    elif json_always:
        sys.stdout.buffer.write((b'{"permission": "allow"}' if proto == "cursor" and name == "guard" else b"{}"))


# ------------------------------------------------------------------ kit: manifest, doctor, upgrade

MANIFEST = ".factory/kit.json"
CLAUDE_ONLY_RE = re.compile(r"^(?:\.claude/|CLAUDE\.factory\.md$|scripts/hook\.sh$|scripts/launch-leader\.sh$)")
GATE_ONLY_RE = re.compile(
    r"^(?:scripts/(?:gate\.sh|gate(?:\.(?:full|deps|model))?\.cmd|verify\.cmd|factory\.py|box\.sh|\.gitattributes|box/[^/]+)$"
    r"|\.githooks/[^/]+$|\.github/workflows/factory-gate\.yml$)"
)
TIER_ALIASES = {
    "gate": "gate", "crawl": "gate", "safety-net": "gate", "1": "gate", "level1": "gate",
    "core": "core", "walk": "core", "structured": "core", "2": "core", "level2": "core",
    "full": "full", "run": "full", "factory": "full", "3": "full", "level3": "full",
}
KIT_SKIP = re.compile(r"(^|/)(\.git|__pycache__|\.tasks|node_modules)(/|$)|\.(zip|pyc|new)$|^\.factory/kit\.json$"
                      r"|^\.claude/(settings\.local\.json|worktrees/)|^INSTALL\.md$")  # INSTALL.md stays in the kit folder
EDITABLE = ["scripts/gate.cmd", "scripts/gate.full.cmd", "scripts/gate.deps.cmd", "scripts/gate.model.cmd", "scripts/verify.cmd", ".github/workflows/factory-gate.yml",
            "docs/specs/_TEMPLATE.md", "docs/DESIGN.template.md", "REVIEW.md", ".worktreeinclude", "scripts/box/node.Dockerfile", "scripts/box/python.Dockerfile"]
# Includes pre-rename kit filenames ("steward", "jeserac") so older repos upgrade cleanly to mandos.
LEGACY_KIT = ["agent-build-system.md", "steward.md", "jeserac.md", "CLAUDE.factory.md", ".claude/settings.factory.json", ".claude/agents/implementer.md",
              ".claude/agents/reviewer.md", ".claude/agents/device-tester.md", ".claude/agents/advisor.md",
              ".claude/skills/factory-spec/SKILL.md", ".claude/skills/factory-intake/SKILL.md",
              ".claude/skills/factory-build/SKILL.md", "scripts/gate.sh", "scripts/gate.cmd", "scripts/gate.full.cmd",
              "scripts/adb.sh", "scripts/launch-leader.sh", "scripts/factory.py", "scripts/hook.sh", "scripts/selftest.sh",
              ".githooks/pre-commit", ".githooks/pre-merge-commit", ".githooks/commit-msg",
              ".github/workflows/factory-gate.yml", "docs/specs/_TEMPLATE.md"]  # installs from before the manifest existed


def file_hash(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()  # line endings don't count


def load_json(p):
    try:
        v = json.loads(read(p))
        return v if isinstance(v, dict) else None
    except Exception:
        return None


BOX_MODES = ("strict", "ship", "off")


def factory_cfg(root):
    return load_json(root / ".factory.json") or {}


def effective_box_mode(cfg):
    """Resolve the effective Docker box mode: 'strict' (all gates + agent host lockdown), 'ship' (fast host task/--red
    gates + Docker for deps/probes/--full ship), or 'off' (first-class host-native mode). Unset with 'box' stays 'strict'
    for backward compatibility."""
    has_box = bool(str((cfg or {}).get("box") or "").strip())
    raw = (cfg or {}).get("box_mode")
    if isinstance(raw, str):
        m = raw.strip().lower()
        if m == "off":
            return "off"
        if m in ("ship", "strict"):
            return m if has_box else "off"
    return "strict" if has_box else "off"


def normalize_tier(raw):
    """Map an adoption tier name ('gate'/'crawl'/'safety-net', 'core'/'walk', 'full'/'run') to 'gate'|'core'|'full',
    '' when unset, or None when unknown."""
    if raw is None:
        return ""
    s = str(raw).strip().lower()
    if not s:
        return ""
    return TIER_ALIASES.get(s)


def has_claude_adapter_files(root):
    return (root / ".claude" / "settings.factory.json").is_file() or (root / "scripts" / "hook.sh").is_file()


def effective_adoption_tier(root, cfg=None):
    """Resolve the repo's adoption tier: 'gate' (Level 1 Safety Net), 'core' (Level 2 Structured Delivery), or 'full'
    (Level 3 Full Factory). Returns None when .factory.json 'adoption_tier' has an invalid value."""
    cfg = factory_cfg(root) if cfg is None else cfg
    if "adoption_tier" in cfg and str(cfg.get("adoption_tier") or "").strip():
        return normalize_tier(cfg.get("adoption_tier"))
    has_claude = has_claude_adapter_files(root)
    if (root / MANIFEST).is_file() and (root / "scripts" / "gate.sh").is_file() and not has_claude:
        if not (root / "AGENTS.factory.md").is_file() and not (root / ".factory" / "leader.md").is_file():
            return "gate"
        return "core"
    if harness_name(root) != "claude" and not has_claude:
        return "core"
    return "full"


def find_bash():
    import shutil
    cands = [os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")]
    if os.name == "nt":
        for base in (os.environ.get("ProgramW6432"), os.environ.get("ProgramFiles"), r"C:\Program Files",
                     os.path.join(os.environ.get("LOCALAPPDATA") or "", "Programs")):
            if base:
                cands += [os.path.join(base, "Git", "bin", "bash.exe"), os.path.join(base, "Git", "usr", "bin", "bash.exe")]
        git_exe = shutil.which("git")
        if git_exe:
            gd = Path(git_exe).resolve().parent.parent
            cands += [str(gd / "bin" / "bash.exe"), str(gd / "usr" / "bin" / "bash.exe")]
    cands.append(shutil.which("bash"))
    cands += [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"]
    for c in cands:
        if c and os.path.isfile(c) and not any(x in c.lower() for x in ("system32", "windowsapps")):  # skip WSL stubs
            return c
    return None


def run(args, cwd=None, timeout=60, stdin=None, env=None):
    """(returncode, stdout+stderr); 127 when the program is missing. env: variables added to this process's own."""
    import shutil
    exe = find_bash() if args[0] == "bash" else shutil.which(args[0])
    if not exe:
        return 127, ""
    try:
        r = subprocess.run([exe, *args[1:]], cwd=str(cwd) if cwd else None, input=stdin, capture_output=True, timeout=timeout,
                           env=dict(os.environ, **env) if env else None)
        return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")
    except Exception as e:
        return 1, f"{type(e).__name__}: {e}"


def git_long(root, *args, timeout=1800):
    try:
        r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, timeout=timeout)
        return r.returncode, r.stdout.decode("utf-8", "replace")
    except Exception:
        return 1, ""


def write_lf(p, text):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _sha256_text(text):
    import hashlib
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _render_portable_skill(text, skill_name=""):
    """Render `.claude/skills/<name>/SKILL.md` into a harness-neutral `.agents/skills/<name>/SKILL.md`."""
    s = text.replace("\r\n", "\n")
    fm = re.match(r"^(---\n)(.*?\n)(---\n)", s, re.S)
    if fm:
        hdr = re.sub(r"(?m)^allowed-tools:[ \t]*[^\n]*\n", "", fm.group(2))
        s = fm.group(1) + hdr + fm.group(3) + s[fm.end():]
    arg0 = "docs/specs/<feature>.md" if skill_name == "factory-intake" else "<feature>"
    s = s.replace("$ARGUMENTS", "<arguments>")
    s = re.sub(r"\$0\b", arg0, s)
    return s


def kit_manifest(kit, check=False, version=None):
    if (kit / ".factory.json").is_file():
        return "MANIFEST=ERROR this folder is a project (.factory.json); run it in the kit folder", 3
    files = {}
    for p in sorted(kit.rglob("*")):
        rel = norm(p.relative_to(kit))
        if p.is_file() and not KIT_SKIP.search(rel):
            files[rel] = file_hash(p)
    old = load_json(kit / MANIFEST) or {}
    mods = {}  # the kit's own Claude Code mods (../mods in the mandos repository): what runs, by checksum
    for m in sorted((kit.parent / "mods").glob("*/.claude-plugin/plugin.json")):
        d = m.parent.parent
        run_files = [m] + sorted(p for p in (d / "hooks").rglob("*") if p.is_file())
        mods[d.name] = {"version": str((load_json(m) or {}).get("version") or "0"),
                        "files": {norm(p.relative_to(d)): file_hash(p) for p in run_files}}
    mods = mods or old.get("mods") or {}
    layers = {"gate": sorted(p for p in files if GATE_ONLY_RE.match(p)),
              "core": sorted(p for p in files if not CLAUDE_ONLY_RE.match(p)),
              "claude": sorted(p for p in files if CLAUDE_ONLY_RE.match(p))}
    portable_skills = {
        f".agents/skills/{p.split('/')[2]}/SKILL.md": _sha256_text(_render_portable_skill(read(kit / p), p.split("/")[2]))
        for p in sorted(files) if re.match(r"^\.claude/skills/factory-[^/]+/SKILL\.md$", p)
    }
    if check:
        of = old.get("files") or {}
        diff = sorted(set(files) ^ set(of)) + sorted(p for p in files if of.get(p) not in (None, files[p]))
        diff += [] if mods == (old.get("mods") or {}) else ["mods"]
        diff += [] if layers == (old.get("layers") or {}) else ["layers"]
        diff += [] if portable_skills == (old.get("portable_skills") or {}) else ["portable_skills"]
        if old and not diff:
            return f"MANIFEST=OK version={old.get('version')} files={len(files)}", 0
        return f"MANIFEST=STALE {', '.join(diff[:10]) or 'no manifest'}: run `python scripts/factory.py manifest`", 1
    cc = version_tuple(run(["claude", "--version"], timeout=30)[1])
    data = {"kit": "mandos", "version": version or old.get("version") or "0",
            "tested_with": ".".join(map(str, cc)) if cc else old.get("tested_with") or "",
            "editable": EDITABLE, "layers": layers, "portable_skills": portable_skills, "files": files, "mods": mods}
    write_lf(kit / MANIFEST, json.dumps(data, indent=1) + "\n")
    return f"MANIFEST=WRITTEN version={data['version']} files={len(files)}", 0


def version_tuple(s):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def claude_home():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude"))


def probe_stamp(root, script):
    """What an approval covers: this exact probe script, against this exact address. That is everything a remote probe
    can run: box.sh starts it alone, in a container without the repository, its packages or any other probe file."""
    url = str(factory_cfg(root).get("probe_url") or "")
    key = gate_key(create=True)
    if not key:  # a signature under an empty key is one anybody can compute: no key, no approval
        return ""
    return mac_hex(key, b"probe\n" + (root / script).read_bytes().replace(b"\r", b"") + b"\n" + url.encode())


def lock_dir():
    """The per-user folder that holds the kit's state outside every repository: the signing key, the device lock."""
    raw = os.environ.get("FACTORY_LOCK_DIR")
    if raw:
        if os.name == "nt":
            s = norm(raw)
            m = re.match(r"^/([a-zA-Z])(/.*)?$", s)
            if m:
                raw = m.group(1) + ":" + (m.group(2) or "/")
            elif s == "/tmp" or s.startswith("/tmp/"):
                raw = norm(tempfile.gettempdir()).rstrip("/") + s[4:]
        return Path(raw)
    return Path(os.environ.get("HOME") or Path.home()) / ".factory"


def gate_key(create=False):
    """The per-user key the gate signs with (the same file gate.sh and box.sh use), made on first use when asked. It is
    written in full under another name and then linked into place, so two processes at once end up with one whole key."""
    f = lock_dir() / "gate.key"

    def size():  # 0 for a file that is not there (another process may remove an empty one at any moment)
        try:
            return f.stat().st_size
        except OSError:
            return 0

    def wait(tries):  # without hard links, the other process may still be writing its key
        for _ in range(tries):
            if size():
                return True
            time.sleep(0.05)
        return bool(size())
    if create and not size():
        try:
            f.parent.mkdir(mode=0o700, parents=True, exist_ok=True)  # the folder this call makes holds the key: its owner's only
            fd, tmp = tempfile.mkstemp(prefix=".gate.key.", dir=str(f.parent))  # readable by its owner only
        except OSError:
            return ""
        try:
            with os.fdopen(fd, "w") as h:
                h.write(os.urandom(32).hex())
            try:
                os.link(tmp, f)
            except FileExistsError:  # another process made it first: its key counts
                if not wait(6):  # still empty: a file an interrupted run left. Replaced, unless a key arrived meanwhile
                    try:
                        os.replace(tmp, f)
                    except OSError:
                        pass
            except OSError:  # a disk without hard links
                try:
                    with os.fdopen(os.open(str(f), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as h:
                        h.write(read(tmp))
                except FileExistsError:
                    if not wait(10):  # an empty key file that nobody is filling
                        try:
                            os.replace(tmp, f)
                        except OSError:
                            pass
                except OSError:
                    pass
        finally:
            Path(tmp).unlink(missing_ok=True)
        wait(20)
    try:
        return read(f).strip() if f.is_file() else ""
    except OSError:
        return ""


def probe_approve(root, script):
    """The human's yes for one remote probe run (an ask rule in settings shows this command as a yes/no prompt)."""
    script = norm(script)
    approved = root / ".tasks" / "probe" / ".approved"
    if not re.match(r"^\.tasks/probe/[\w.\-]+\.(mjs|js|py)$", script):
        return "PROBE-APPROVE=ERROR usage: python scripts/factory.py probe-approve .tasks/probe/<name>.mjs|.js|.py (exactly this form)", 2
    if not _no_symlink_under(root, root / script) or not _no_symlink_under(root, approved):
        # a link would have the approval cover a file elsewhere, or write the approval through to one
        return f"PROBE-APPROVE=ERROR {script}, .tasks/probe/.approved or a folder above them is a symlink: remove the link", 2
    if not (root / script).is_file():
        return "PROBE-APPROVE=ERROR usage: python scripts/factory.py probe-approve .tasks/probe/<name>.mjs|.js|.py (exactly this form)", 2
    cfg = factory_cfg(root)
    if cfg.get("probe_mode") != "remote":
        return "PROBE-APPROVE=NONE only a remote probe needs approval (probe_mode is not remote)", 0
    stamp = probe_stamp(root, script)
    if not stamp:
        return f"PROBE-APPROVE=ERROR the signing key can't be made or read ({norm(lock_dir())}/gate.key): no approval was recorded", 3
    write_lf(approved, stamp + "\n")
    lines = (root / script).read_text(encoding="utf-8", errors="replace").splitlines()
    return (f"PROBE-APPROVE=OK script={script} lines={len(lines)} target={cfg.get('probe_url')}\n"
            "approved for this script and this address only; an edit to either needs a new approval. The script runs alone: "
            "no repository files, no packages, no other probe file"), 0


def question_mod():
    """True when the question-timeout mod is installed for this user (FACTORY_QUESTION_MOD=0|1 overrides, for tests)."""
    forced = os.environ.get("FACTORY_QUESTION_MOD")
    if forced in ("0", "1"):
        return forced == "1"
    rec = load_json(claude_home() / "plugins" / "installed_plugins.json") or {}
    plugins = rec.get("plugins") if isinstance(rec.get("plugins"), dict) else rec
    return any(str(k).startswith("question-timeout@") and v for k, v in (plugins or {}).items())


def question_minutes(root):
    """Minutes before an unanswered question counts as "take the safe option": a number from 0 up, else 15 (the mod's rule too)."""
    import math
    m = factory_cfg(root).get("question_timeout_min", 15)
    return float(m) if isinstance(m, (int, float)) and not isinstance(m, bool) and math.isfinite(m) and m >= 0 else 15.0


def stop_check(root, inp):
    """Why the leader may not end its turn yet, or None. Cleanup only, each fixable in one step: an open cloud device
    session (it costs money), a device lock left behind when no feature is open, an autopilot run ending without a reason."""
    env = root / ".env.eas-simulator"
    if env.is_file() and "EAS_SIMULATOR_SESSION_ID" in read(env):
        on = next((str(d) for d in (factory_cfg(root).get("devices") or []) if str(d).endswith("-cloud")), "<the cloud backend>")
        return (f"A cloud device session is still open and costs money while it runs. Close it: `bash scripts/device.sh --on {on} "
                "session stop` (start it again when you need it).")
    lock = lock_dir() / "device.lock"
    try:
        held = lock.is_file() and time.time() - lock.stat().st_mtime < 7200 and (read(lock).splitlines() or [""])[0].strip() == root.name
    except OSError:
        held = False
    if held and not feature_open(root):
        return ("No feature is open, but this checkout still holds the device lock, so no other project can test. "
                "Free it: `bash scripts/adb.sh unlock`.")
    ap = root / ".tasks" / "AUTOPILOT.md"
    text = read(ap) if ap.is_file() else ""
    if re.search(r"(?im)^Autopilot:\s*on\b", text) and not re.search(r"(?im)^Stopped:\s*\S", text) \
            and not inp.get("background_tasks") and not inp.get("session_crons"):  # a timer or an agent still running: it is waiting, not stopping
        return ("Autopilot is on and .tasks/AUTOPILOT.md has no `Stopped:` line. Continue the queue (/factory-auto). If something "
                "outside the code blocks every feature, write `Stopped: <why>` there, set `Autopilot: off` and print the morning report.")
    return None


def permission_report(root, project, version):
    """Doctor lines on who decides a tool call here: the permission mode, auto mode's own settings, the unattended switch.
    Claude Code reads `autoMode` and `denyInsteadOfPrompting` from the user's settings or `--settings`, never from a repo."""
    out = []
    user = load_json(claude_home() / "settings.json") or {}
    up = user.get("permissions") if isinstance(user.get("permissions"), dict) else {}
    pp = project.get("permissions") if isinstance(project.get("permissions"), dict) else {}
    off = any(d.get("disableAutoMode") for d in (user, up, project, pp))
    mode = str(pp.get("defaultMode") or up.get("defaultMode") or "").strip()
    if not mode:
        mode = "auto" if not off and (version is None or version >= (2, 1, 283)) else "default"
    unattended = "for a run nobody watches, start the leader with `claude --settings .claude/unattended.json`"
    if mode == "bypassPermissions":
        out.append(("WARN", "permission mode", "bypassPermissions: nothing asks and nothing is classified; only the deny rules, the guard and the gate stand"))
    elif mode == "auto" and not off:
        am = user.get("autoMode") if isinstance(user.get("autoMode"), dict) else {}
        # Hints about the person's own autoMode settings are shown only once auto mode has refused a call here: the same
        # settings work fine for most people, and a warning on every run that nothing ever comes of is noise.
        dn = root / ".tasks" / "denials.md"
        refused = sum(1 for l in read(dn).splitlines() if l.startswith("- ")) if dn.is_file() else 0
        notes = []
        if refused:
            notes.append(f"auto mode refused {refused} call(s) here (.tasks/denials.md)")
            bare = [k for k in ("environment", "allow", "soft_deny", "hard_deny") if isinstance(am.get(k), list) and "$defaults" not in am[k]]
            if bare:
                notes.append(f'autoMode.{", autoMode.".join(bare)} in your personal settings has no "$defaults" entry, so it replaces the built-in rules')
            url = git(root, "config", "--get", "remote.origin.url")[1].strip()
            slug = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?/?$", url)
            env = json.dumps(am.get("environment") or "")
            if slug and len(env) > 4 and slug.group(1).lower() not in env.lower():
                notes.append(f"autoMode.environment in your personal settings describes what is trusted and does not name this repository "
                             f"({slug.group(1)}): if a push or a pull request was refused, add it there (`claude auto-mode config` shows what applies)")
        out.append(("WARN" if notes else "OK", "permission mode",
                    "auto: a classifier decides what no rule decides (the deny rules and the guard run before it); after 3 refusals in a row "
                    f"or 20 in a session it asks instead, so {unattended}" + ("; " + "; ".join(notes) if notes else "")))
    else:
        out.append(("OK", "permission mode", f"{mode}: every call that no allow rule covers asks you; {unattended}"))
    if "denyInsteadOfPrompting" in pp:
        out.append(("WARN", "unattended switch", "permissions.denyInsteadOfPrompting in .claude/settings.json does nothing: Claude Code reads it only from "
                    f"your personal settings or --settings. Remove it; {unattended}"))
    elif up.get("denyInsteadOfPrompting") is True:
        out.append(("WARN", "unattended switch", "permissions.denyInsteadOfPrompting is on in your personal settings: every prompt on this machine becomes "
                    "a refusal, which can include this kit's approval prompts (trust, protected commit). Keep it for unattended runs: " + unattended.split("start the leader with ")[1]))
    return out


def mod_drift(man):
    """Notes on installed mandos mods that are not the files this kit version shipped (kit.json "mods": name -> version, files)."""
    want = man.get("mods") if isinstance(man.get("mods"), dict) else {}
    if not want:
        return []
    rc, out = run(["claude", "plugin", "list", "--json"], timeout=40)
    try:
        listed = json.loads(out[out.index("["):]) if rc == 0 else []
    except ValueError:
        listed = []
    notes = []
    for p in listed if isinstance(listed, list) else []:
        name = str(p.get("id") or "").split("@")[0]
        w = want.get(name)
        if not isinstance(w, dict):
            continue
        folder = Path(str(p.get("readFromFolder") or p.get("installPath") or ""))
        bad = [f for f, h in (w.get("files") or {}).items() if not (folder / f).is_file() or file_hash(folder / f) != h]
        if bad:
            notes.append(f"{name} {p.get('version') or '?'} at {norm(folder)} differs from the {w.get('version')} this kit shipped ({', '.join(bad[:3])}): "
                         "read it before you trust it, or reinstall it from the mandos folder")
    return notes


_OPTIONAL_DOC_PATHS = {
    "docs/architecture.md", "docs/decisions.md", "docs/decisions-archive.md", "docs/feature-map.md",
    "docs/guardrails.md", "docs/invariants.md", "docs/kit-notes.md", "docs/review-evals.md",
    "docs/design-system.md", "docs/DESIGN.template.md", "docs/specs/_TEMPLATE.md",
    "docs/guide.md", "docs/harnesses.md", "docs/verification.md", "docs/design-review.md",
    "docs/independence.md", "docs/questions.md", "docs/unattended.md", "docs/outside-folders.md", "docs/next-step.md",
    ".factory/findings.md", ".factory/checks.md", ".factory/flaky.txt", ".factory/escape-allow.txt",
    ".factory/trust.json", ".factory/skills.json", ".factory/leader.md", ".factory/kit.json",
    ".factory.json", ".factory.local.json", ".claude/settings.json", ".claude/settings.local.json",
    ".claude/settings.factory.json", ".claude/unattended.json", ".agents/hooks.json", ".agent/hooks.json",
    ".gemini/settings.json", ".cursor/hooks.json", "scripts/verify.cmd", "scripts/gate.model.cmd",
    "DESIGN.md", "PRODUCT.md", "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", "REVIEW.md",
}
_DOC_PATH_PREFIXES = (
    "scripts/", "src/", "app/", "apps/", "lib/", "packages/", "services/", "server/", "client/",
    "backend/", "frontend/", "tools/", "bin/", "config/", "tests/", "test/", "docs/",
    ".githooks/", ".husky/", ".github/", ".claude/", ".agents/", ".agent/", ".gemini/", ".cursor/", ".opencode/", ".codex/",
)
_DOC_FILE_EXT_RE = re.compile(
    r"\.(?:py|ts|tsx|js|jsx|mjs|cjs|sh|cmd|ps1|rs|go|java|kt|swift|rb|php|c|cc|cpp|h|hpp|cs|sql|toml|yaml|yml|json|md|html|css|scss|vue|svelte)$",
    re.I,
)
_CMD_PATH_RE = re.compile(
    r"^(?:[A-Z_][A-Z0-9_]*=\S+\s+)*(?:bash|sh|python3?|py|node|tsx|npx)\s+(?:-[A-Za-z0-9]+\s+)*"
    r"[\"']?(?:\./)?((?:scripts|tools|bin|\.githooks|\.husky)/[A-Za-z0-9_./\-]+)"
)
KNOWN_CLAUDE_PLUGINS = {"question-timeout", "next-step", "secskills-core", "impeccable"}
_KIT_HOOK_CMD_RE = re.compile(r"(?:^|[\s\"'/$\\])(?:\.\./|\./)?scripts/(?:hook\.sh|factory\.py[ \t]+hook)\b")


def _portable_skill_map(root, man=None):
    man = (load_json(root / MANIFEST) or {}) if man is None else (man or {})
    ps = dict(man.get("portable_skills") or {})
    cs = root / ".claude" / "skills"
    kit_files = (man.get("files") or {}) if isinstance(man, dict) else {}
    if cs.is_dir():
        for sk in sorted(cs.glob("factory-*/SKILL.md")):
            rel_c = norm(sk.relative_to(root))
            if not kit_files or kit_files.get(rel_c) == file_hash(sk):
                ps.setdefault(f".agents/skills/{sk.parent.name}/SKILL.md",
                              _sha256_text(_render_portable_skill(read(sk), sk.parent.name)))
    return ps


def instruction_drift(root):
    """Return `(checked_docs, drift_warnings)` scanning CLAUDE.md, CLAUDE.local.md, AGENTS.md, GEMINI.md, and REVIEW.md
    for stale backticked repo-relative file/script references and untracked CLAUDE.local.md overrides."""
    notes, seen, docs = [], set(), []
    has_claude_dir = (root / ".claude").is_dir()
    has_agents_dir = (root / ".agents").is_dir()
    if (root / "CLAUDE.local.md").is_file() and git(root, "ls-files", "--error-unmatch", "--", "CLAUDE.local.md")[0] != 0:
        notes.append("CLAUDE.local.md is present and untracked (overrides CLAUDE.md locally)")
    for doc_name in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", "REVIEW.md"):
        fp = root / doc_name
        if not fp.is_file():
            continue
        docs.append(doc_name)
        for line in read(fp).splitlines():
            low_line = line.lower()
            if "in the kit" in low_line or "in the mandos" in low_line or "mandos repo" in low_line:
                continue
            for m in re.finditer(r"`([^`\n]{3,160})`", line):
                raw = m.group(1).strip()
                cands = []
                cm = _CMD_PATH_RE.match(raw)
                if cm:
                    cands.append(cm.group(1))
                elif (" " not in raw and "/" in raw and not raw.startswith("@")
                      and not re.match(r"^[^/]+@[^/]+:", raw)
                      and not any(ch in raw for ch in "<>*?${}|;=\"'\\")):
                    cleaned = re.sub(r"(?::\d+(?::\d+)?|#.*)?$", "", raw).lstrip("./")
                    cands.append(cleaned)
                for cand in cands:
                    cand = cand.rstrip("/")
                    if not cand or "/" not in cand or ".." in cand.split("/"):
                        continue
                    if cand.startswith(("http:", "https:", ".tasks/", ".worktrees/", "node_modules/",
                                        "feat/", "fix/", "chore/", "refs/", "origin/", "p/")):
                        continue
                    if not has_claude_dir and cand.startswith(".claude/"):
                        continue
                    if not has_agents_dir and cand.startswith(".agents/"):
                        continue
                    if cand in _OPTIONAL_DOC_PATHS:
                        continue
                    top = cand.split("/", 1)[0]
                    if not (cand.startswith(_DOC_PATH_PREFIXES)
                            or (_DOC_FILE_EXT_RE.search(cand) and (root / top).is_dir())):
                        continue
                    key = (doc_name, cand)
                    if key not in seen and not (root / cand).exists():
                        seen.add(key)
                        notes.append(f"{doc_name} references missing `{cand}`")
    return docs, notes


def third_party_extensions(root, man, tstate, include_claude_global=True):
    """Inspect repo settings/hooks files, custom repo skills, and installed global Claude plugins for active hooks outside kit trust."""
    warns, passive, custom_skills, hook_plugins = [], [], [], []

    def check_handler(rel, ev, h):
        if not isinstance(h, dict):
            return
        htype = str(h.get("type") or "command").strip()
        cmd = str(h.get("command") or "").strip()
        if htype != "command":
            warns.append(f"non-kit hook in {rel} ({ev}): type={htype}")
        elif cmd and not _KIT_HOOK_CMD_RE.search(cmd):
            warns.append(f"non-kit hook in {rel} ({ev}): {cmd[:60]}")

    for rel in (".claude/settings.json", ".claude/settings.local.json", ".gemini/settings.json", ".cursor/hooks.json"):
        s = load_json(root / rel)
        hooks = s.get("hooks") if isinstance(s, dict) and isinstance(s.get("hooks"), dict) else {}
        for ev, groups in hooks.items():
            for grp in (groups if isinstance(groups, list) else []):
                if not isinstance(grp, dict):
                    continue
                if isinstance(grp.get("hooks"), list):
                    for h in grp["hooks"]:
                        check_handler(rel, ev, h)
                elif "command" in grp or "type" in grp:
                    check_handler(rel, ev, grp)
    for rel in (".agents/hooks.json", ".agent/hooks.json"):
        s = load_json(root / rel)
        if not isinstance(s, dict):
            continue
        for hname, spec in s.items():
            if not isinstance(spec, dict) or spec.get("enabled") is False:
                continue
            for ev, entries in spec.items():
                if ev == "enabled" or not isinstance(entries, list):
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    if isinstance(entry.get("hooks"), list):
                        for h in entry["hooks"]:
                            check_handler(rel, f"{hname}.{ev}", h)
                    elif "command" in entry or "type" in entry:
                        check_handler(rel, f"{hname}.{ev}", entry)
    kit_files = (man or {}).get("files") or {}
    ps_map = _portable_skill_map(root, man)
    for base_rel in (".claude/skills", ".agents/skills", ".agent/skills", ".cursor/skills", ".opencode/skills", ".codex/skills"):
        sd = root / base_rel
        if not sd.is_dir():
            continue
        for sk in sorted(sd.glob("*/SKILL.md")):
            srel = norm(sk.relative_to(root))
            sh = file_hash(sk)
            if (srel in kit_files and kit_files[srel] == sh) or (srel in ps_map and ps_map[srel] == sh):
                continue
            if srel not in custom_skills:
                custom_skills.append(srel)
    if custom_skills and tstate != "OK":
        warns.append(f"unapproved custom repo skill(s): {', '.join(custom_skills[:5])}")
    if include_claude_global:
        rec = load_json(claude_home() / "plugins" / "installed_plugins.json") or {}
        plugins = rec.get("plugins") if isinstance(rec.get("plugins"), dict) else rec
        cache = claude_home() / "plugins" / "cache"
        for pid, val in (plugins.items() if isinstance(plugins, dict) else ()):
            if not val:
                continue
            pname = str(pid).split("@")[0].strip()
            if not pname or pname in KNOWN_CLAUDE_PLUGINS:
                continue
            entries = val if isinstance(val, list) else ([val] if isinstance(val, dict) else [])
            if entries and all(isinstance(e, dict) and e.get("enabled") is False for e in entries):
                continue
            folders = []
            for e in entries:
                if isinstance(e, dict):
                    p = e.get("installPath") or e.get("readFromFolder") or e.get("path")
                    if p and Path(str(p)).is_dir():
                        folders.append(Path(str(p)))
            if not folders and cache.is_dir():
                folders.extend(d for d in cache.glob(f"*/{pname}/*") if d.is_dir())
            has_hooks = False
            for f in folders:
                pj = load_json(f / ".claude-plugin" / "plugin.json") or {}
                if pj.get("hooks") or (f / "hooks" / "hooks.json").is_file() \
                        or ((f / "hooks").is_dir() and any(x.is_file() for x in (f / "hooks").rglob("*"))):
                    has_hooks = True
                    break
            (hook_plugins if has_hooks else passive).append(pname)
        if hook_plugins:
            warns.append("third-party global plugin(s) with hooks outside repo trust: "
                         + ", ".join(sorted(set(hook_plugins))[:6]))
    return warns, sorted(set(passive)), custom_skills


def doctor(root):
    res = []

    def add(level, what, detail=""):
        res.append((level, what, detail))

    cfg = factory_cfg(root)
    tier = effective_adoption_tier(root, cfg)
    if tier is None:
        add("FAIL", "adoption tier", f"unknown \"adoption_tier\": {cfg.get('adoption_tier')!r} in .factory.json (choose \"gate\", \"core\", or \"full\")")
        tier = "full"
    elif tier == "gate":
        add("OK", "adoption tier", "gate (Level 1 Safety Net: stamped gate, git hooks, box, and CI; upgrade with `--core-only` or `--tier full` when ready)")
    raw_h = harness_name(root)
    has_claude_layer = has_claude_adapter_files(root)
    is_claude = raw_h == "claude"
    is_claude_full = (is_claude or has_claude_layer) and tier == "full"
    if raw_h not in HARNESSES:
        add("FAIL", "harness", f"unknown harness '{raw_h}' in .factory.json (choose {', '.join(HARNESSES)})")
    elif not is_claude:
        dual_txt = "; Claude Code layer also installed" if has_claude_layer and tier == "full" else "; Claude-only hooks skipped"
        add("OK", "harness", f"{raw_h} (core guarantees enforced by gate.sh, .githooks/, box.sh, and CI{dual_txt})")

    man = load_json(root / MANIFEST)
    if not man:
        add("WARN", "kit manifest", f"no {MANIFEST} (an install from before the manifest): run `python scripts/factory.py upgrade <kit folder>`")
    else:
        all_files = man.get("files") or {}
        if tier == "gate":
            gate_set = set((man.get("layers") or {}).get("gate") or [p for p in all_files if GATE_ONLY_RE.match(p)])
            files = {p: h for p, h in all_files.items() if p in gate_set}
            layer_note = " (gate)"
        elif tier == "core" or (not is_claude and not has_claude_layer):
            core_set = set((man.get("layers") or {}).get("core") or [p for p in all_files if not CLAUDE_ONLY_RE.match(p)])
            files = {p: h for p, h in all_files.items() if p in core_set}
            layer_note = " (core)" if len(files) < len(all_files) else ""
        else:
            files = all_files
            layer_note = ""
        missing = [p for p in files if not (root / p).is_file()]
        changed = [p for p, h in files.items() if p not in missing and file_hash(root / p) != h]
        own = [p for p in changed if p in (man.get("editable") or [])]
        add("FAIL" if missing else "OK", "kit files", f"v{man.get('version')}, {len(files)} files"
            + layer_note
            + (f"; missing: {', '.join(missing[:6])}" if missing else ""))
        if own:
            add("OK", "customized for this repo", ", ".join(own))
        if len(changed) > len(own):
            add("WARN", "kit files changed here", ", ".join(p for p in changed if p not in own)[:300]
                + " (upgrade keeps them and writes <file>.new)")
    v = None
    if is_claude_full:
        rc, out = run(["claude", "--version"], timeout=30)
        v = version_tuple(out) if rc == 0 else None
        if not v:
            add("WARN", "Claude Code", "`claude --version` failed, so the version is unchecked")
        elif v < (2, 1, 311):
            add("FAIL", "Claude Code", f"{'.'.join(map(str, v))}: needs 2.1.311+ (SubagentStop hooks fired every 30 s per agent before); run `claude update`")
        elif v < (2, 1, 319):
            add("WARN", "Claude Code", f"{'.'.join(map(str, v))}: 2.1.319+ fixes a worktree sandbox escape and a Bash permission bypass and adds denyInsteadOfPrompting; run `claude update`")
        else:
            seen = version_tuple(str((man or {}).get("tested_with") or ""))
            vs = ".".join(map(str, v))
            if seen and v > seen:
                add("WARN", "Claude Code", f"{vs}: newer than the {'.'.join(map(str, seen))} this kit was last checked on. The selftest only "
                    "simulates its hooks, and a hook Claude Code no longer calls can refuse nothing, so watch the first task: an agent's write to scripts/gate.sh must be refused. Update the kit when a newer one is out")
            else:
                add("OK", "Claude Code", vs)
        for note in mod_drift(man or {}):
            add("WARN", "mods", note)
        eff = os.environ.get("CLAUDE_CODE_EFFORT_LEVEL")
        if eff:
            add("FAIL", "effort override", f"CLAUDE_CODE_EFFORT_LEVEL={eff} in the environment: it beats every agent's `effort:` line, so builders, reviewers and testers all run at {eff}. "
                "Remove it, then open a new terminal (macOS/Linux: delete the line that exports it in ~/.zshrc, ~/.bashrc or ~/.profile, and `unset CLAUDE_CODE_EFFORT_LEVEL` "
                "in this one; Windows PowerShell: [Environment]::SetEnvironmentVariable('CLAUDE_CODE_EFFORT_LEVEL', $null, 'User')); use /effort for yourself")
        elif os.name == "nt" and any(len(l.split()) >= 3 and l.split()[0] == "CLAUDE_CODE_EFFORT_LEVEL" for l in
                                     run(["reg", "query", r"HKCU\Environment", "/v", "CLAUDE_CODE_EFFORT_LEVEL"], timeout=15)[1].splitlines()):
            add("WARN", "effort override", "CLAUDE_CODE_EFFORT_LEVEL is still in the Windows user environment: new terminals will get it back; "
                "remove it: reg delete HKCU\\Environment /v CLAUDE_CODE_EFFORT_LEVEL /f")
        else:
            add("OK", "effort override", "no CLAUDE_CODE_EFFORT_LEVEL: each agent's effort: line applies")
    hp = git(root, "config", "--get", "core.hooksPath")[1].strip()
    direct = hooks_path_ok(root, hp)
    good = direct or (root / ".husky").is_dir()
    gone = hooks_missing(root) if good else []
    noexec = hooks_not_executable(root) if direct else husky_not_executable(root, hp) if good else []
    hdir = ".githooks" if direct else ".husky"
    add("OK" if good and not noexec and not gone else "FAIL", "git hooks", f"core.hooksPath={hp or '(unset)'}"
        + (f"; missing, so commits skip the gate or the message check: {', '.join('.githooks/' + h for h in gone)}. Put them back "
           "(`git checkout -- .githooks`, or `upgrade <kit folder> --apply`)" if gone
           else f"; not executable, so git skips them and commits skip the gate: {', '.join(noexec)}. Run `chmod +x {hdir}/*`, then commit the change" if noexec
           else "" if good else ": commits skip the gate; run `git config core.hooksPath .githooks`"))
    ign = git(root, "check-ignore", "-q", ".tasks/.probe")[0] == 0
    add("OK" if ign else "FAIL", ".tasks/ never committed", "" if ign else "run the gate once (it writes .tasks/.gitignore)")
    sp = root / ".claude" / "settings.json"
    if is_claude_full:
        st = read(sp) if sp.is_file() else ""
        miss = [h for h in ("guard", "subagent_stop", "session_state") if not re.search(r"hook\.sh\W+" + h, st)]
        extra = [h for h in ("stop", "permission_denied") if not re.search(r"hook\.sh\W+" + h, st)]
        if miss:
            add("FAIL", "hooks wired", f"missing in .claude/settings.json: {', '.join(miss)} (merge .claude/settings.factory.json)")
        elif extra:
            add("WARN", "hooks wired", f"not in .claude/settings.json yet: {', '.join(extra)} (the leader's stop check and the log of auto mode refusals; merge .claude/settings.factory.json)")
        else:
            add("OK", "hooks wired")
        sjs = load_json(sp) or {}
        perms = sjs.get("permissions") if isinstance(sjs.get("permissions"), dict) else {}
        guard_block = any(h.get("onFailure") == "block" for grp in (sjs.get("hooks") or {}).get("PreToolUse", []) if isinstance(grp, dict)
                          for h in grp.get("hooks", []) if isinstance(h, dict) and "guard" in str(h.get("command", "")))
        hard = [k for k in ("blockWritesOutsideWorkingDirectories",) if perms.get(k) is not True]
        if perms.get("blockReadsOutsideWorkingDirectories") is True:
            add("WARN", "read block", "permissions.blockReadsOutsideWorkingDirectories is on: every shell command with a cd, a computed path or inline code "
                "asks for permission, so builders stall; remove it from .claude/settings.json and restart the session")
        kit_deny = any(str(d).startswith("Edit(scripts/factory.py") for d in perms.get("deny", []))
        weak = hard + ([] if guard_block else ["guard hook without onFailure=block"]) + ([] if kit_deny else ["no Edit deny rules for the kit's files"])
        add("WARN" if weak else "OK", "built-in guards", ("missing in .claude/settings.json: " + ", ".join(weak) + " (merge .claude/settings.factory.json)") if weak
            else "file tools stay in the repo, kit files are read-only to Edit, the guard fails closed")
        for level, what, detail in permission_report(root, sjs, v):
            add(level, what, detail)
        if (root / "AGENTS.md").is_file() and (root / "CLAUDE.md").is_file() \
                and _text_outside_adapter(read(root / "AGENTS.md")) \
                and not re.search(r"@(?:\./)?AGENTS\.md\b", read(root / "CLAUDE.md")):
            add("WARN", "AGENTS.md", "Claude Code reads CLAUDE.md and skips AGENTS.md when both exist, so its rules don't reach the agents. Put a line "
                "`@AGENTS.md` in CLAUDE.md, or move what still matters into CLAUDE.md and delete the copy")
        probe_env = {"FACTORY_DOCTOR_PROBE": "1"}
        probe_deny = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": norm(root),
                                 "tool_input": {"file_path": norm(root / STAMP), "content": "x"}}).encode()
        rc_d, out_d = run(["bash", str(root / "scripts" / "hook.sh"), "guard"], cwd=root, stdin=probe_deny, timeout=30, env=probe_env)
        deny_ok = '"deny"' in out_d
        probe_allow = json.dumps({"hook_event_name": "PreToolUse", "agent_id": "doctor-probe", "tool_name": "Bash",
                                  "cwd": norm(root), "tool_input": {"command": "git status"}}).encode()
        rc_a, out_a = run(["bash", str(root / "scripts" / "hook.sh"), "guard"], cwd=root, stdin=probe_allow, timeout=30, env=probe_env)
        allow_ok = rc_a == 0 and '"deny"' not in out_a
        if deny_ok and allow_ok:
            add("OK", "hook script", "denies a stamp write and allows benign agent git status")
        elif not deny_ok:
            add("FAIL", "hook script", "did not deny a stamp write (bash or Python missing?)")
        else:
            add("FAIL", "hook script", f"fail-closed crash: denied benign agent `git status` ({out_a.strip()[:140]})")
    if (not is_claude or tier == "core") and tier != "gate":
        am = root / "AGENTS.md"
        # Accept pre-rename "jeserac" marker so repos upgrading from pre-public builds pass doctor until adapter --write runs.
        h_hint = f" {raw_h}" if not is_claude else ""
        am_ok = am.is_file() and (".factory/leader.md" in read(am) or "mandos" in read(am).lower() or "jeserac" in read(am).lower())
        add("OK" if am_ok else "WARN", "AGENTS.md", "present with mandos factory block" if am_ok
            else f"missing mandos instructions in AGENTS.md: run `python scripts/factory.py adapter{h_hint} --write`")
    if raw_h in ("agy", "gemini") and tier != "gate":
        for rdoc in ("AGENTS.md", "GEMINI.md"):
            rp = root / rdoc
            if rp.is_file() and rp.stat().st_size > 24576:
                add("WARN", rdoc, f"{rp.stat().st_size // 1024} KB (>24 KB per-file rule cap in Antigravity): trim or split into .agents/rules/*.md")
    checked_docs, drift_notes = instruction_drift(root)
    if drift_notes:
        add("WARN", "instruction drift", "; ".join(drift_notes[:6]))
    elif checked_docs:
        add("OK", "instruction drift", f"referenced repo paths exist ({', '.join(checked_docs)})")
    quick = {"BOX_START_WAIT": "0"}  # doctor only looks: it doesn't start Docker, and a Docker that is down is an answer within seconds
    tstate_pre, _, _ = trust_status(root)
    rc, out = run(["bash", "scripts/gate.sh", "--check"], cwd=root, timeout=180, env=quick)
    last = (out.strip().splitlines() or [""])[-1]
    has_host_miss = any(l.startswith("MISSING ") for l in out.splitlines())
    if "GATE=CHECK ok" in last:
        add("OK", "gate tools", "all found")
    elif ("blocked by trust" in last or tstate_pre != "OK") and not has_host_miss:
        add("WARN", "gate tools", "waiting on `python scripts/factory.py trust --accept` (box tool check refuses unapproved command files)")
    else:
        add("FAIL", "gate tools", "; ".join(l.strip() for l in out.splitlines() if l.startswith(("MISSING", "GATE=")))[:300])
    tf = root / TELEMETRY_LOG
    if tf.is_file():
        recent_g = []
        for tl in read(tf).splitlines()[-400:]:
            try:
                ev = json.loads(tl)
            except Exception:
                continue
            if isinstance(ev, dict) and ev.get("ev") == "gate" and ev.get("mode") == "task" and isinstance(ev.get("secs"), (int, float)):
                recent_g.append(int(ev["secs"]))
        recent_g = recent_g[-20:]
        if len(recent_g) >= 3:
            avg_s = sum(recent_g) / len(recent_g)
            if avg_s > 90:
                gcmd = first_cmd(root / "scripts" / "gate.cmd")
                hint = ("add `-n auto` (pytest-xdist) and `-m \"not slow\"` in scripts/gate.cmd"
                        if "pytest" in gcmd and not re.search(r"(?:^|\s)(?:-n\b|--numprocesses\b)", gcmd)
                        else "parallelize test workers in scripts/gate.cmd and move slow/full suites to scripts/gate.full.cmd")
                add("WARN", "gate speed", f"last {len(recent_g)} task gates averaged {avg_s:.0f}s (max {max(recent_g)}s; target <=45s) — {hint}")
    rc, out = run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=10)
    docker_ok = rc == 0
    cfg = factory_cfg(root)
    box = cfg.get("box")
    raw_bm = cfg.get("box_mode")
    bmode = effective_box_mode(cfg)
    bm_str = raw_bm.strip().lower() if isinstance(raw_bm, str) else ""
    if bm_str == "off":
        add("OK", "Docker", out.strip()[:40] if docker_ok else "not needed (box_mode=off)")
    else:
        add("OK" if docker_ok else "WARN", "Docker", out.strip()[:40] if docker_ok else "not running or not installed (the box needs it)")
    if raw_bm is not None and (not isinstance(raw_bm, str) or bm_str not in BOX_MODES):
        add("FAIL", "box", f'unknown "box_mode": {raw_bm!r} in .factory.json (choose "ship", "strict", or "off")')
    elif bm_str in ("ship", "strict") and not box:
        add("FAIL", "box", f'"box_mode": "{bm_str}" requires "box": "<name>" in .factory.json (or use "box_mode": "off")')
    elif bm_str == "off":
        add("OK", "box", "mode=off: host gates + git hooks + CI (no local Docker container)")
    elif not box:
        why = str(cfg.get("no_box") or "").strip()
        add("WARN" if why else "FAIL", "box", ('no box, by choice ("no_box": "' + why[:80] + '")' if why else 'no "box" in .factory.json')
            + ': installs and tests run on this machine as you, where project code can read the gate\'s signing key, so a gate stamp proves little. '
              'Set "box": "node" or "python" (add "box_mode": "ship" for fast host task gates + Docker at ship, or "box_mode": "off" for host-only)'
            + ("" if why else '. A repo that truly can\'t use one says why: "no_box": "<reason>" (or "box_mode": "off")'))
    elif not (root / "scripts" / "box" / f"{box}.Dockerfile").is_file():
        add("FAIL", "box", f"scripts/box/{box}.Dockerfile not found")
    elif not docker_ok:
        if bmode == "ship":
            add("WARN", "box", f'mode=ship ("box": "{box}"): fast host task gates work now; start Docker before `box.sh install` or `gate.sh --full`')
        else:
            add("FAIL", "box", f'"box": "{box}" but Docker is not running: every gate run will be class=env')
    else:
        rc, out = run(["bash", "scripts/box.sh", "status"], cwd=root, timeout=30, env=quick)
        pfx = "mode=ship (host task gates, Docker for deps & --full); " if bmode == "ship" else ""
        add("WARN" if "no image" in out or rc != 0 else "OK", "box", (pfx + out.strip().replace("\n", "; "))[:200])
    deps_cmd = first_cmd(root / "scripts" / "gate.deps.cmd")
    add("OK" if deps_cmd else "WARN", "dependency check", deps_cmd[:80] if deps_cmd else "scripts/gate.deps.cmd is empty: no audit of new dependencies")
    if cfg.get("acceptance_check") is False:
        add("WARN", "acceptance proof", "disabled in .factory.json: a task's named tests are not checked against the gate log")
    if cfg.get("invariant_check") is False:
        add("WARN", "invariants", "check disabled in .factory.json: an invariant's test may loop over hand-written values and never be seen failing")
    else:
        iline = invariants_status(root)[0].splitlines()[-1]
        rcfg = cfg.get("invariant_red")
        rnote = ("; fail-first proof off (\"invariant_red\": false)" if rcfg is False
                 else ("; fail-first proof on for all tasks (\"invariant_red\": true)" if rcfg is True
                       else "; fail-first proof: S1/S2 only (opt-in for S0 via \"invariant_red\": true)"))
        add("WARN" if iline.startswith("INVARIANTS=STALE") else "OK", "invariants", iline[:200]
            + (": `python scripts/factory.py invariants status` lists them" if iline.startswith("INVARIANTS=STALE") else "")
            + rnote)
    sd = root / "docs" / "specs"
    modeled = [p.name for p in (sd.glob("*.md") if sd.is_dir() else []) if any(i["form"] == "model" for i in spec_invariants(read(p)))]
    if modeled:
        mc = first_cmd(root / "scripts" / "gate.model.cmd")
        add("OK" if mc else "WARN", "model check", mc[:80] if mc else f"{', '.join(modeled[:3])} name a model, and scripts/gate.model.cmd is empty: "
            "put the pinned checker's command there (it needs Java), or the gate fails those invariants")
    obs = str(cfg.get("gate_observe_until") or "")
    if obs:
        import datetime
        try:
            day = datetime.date.fromisoformat(obs)
        except ValueError:
            day = None
        of = root / ".tasks" / "observe.md"
        seen = len([l for l in read(of).splitlines() if l.startswith("- ")]) if of.is_file() else 0
        today = datetime.date.today()
        if day is None or day > today + datetime.timedelta(days=31):
            add("FAIL", "observe mode", f"\"gate_observe_until\": \"{obs}\" is not a date within the next 31 days, so it is ignored: commits are blocked as usual")
        elif day < today:
            add("WARN", "observe mode", f"ended on {obs}: commits are blocked again. Remove \"gate_observe_until\" from .factory.json (commit-protected)")
        else:
            add("WARN", "observe mode", f"ON until {obs}: a commit that fails the gate goes through and is logged ({seen} so far, .tasks/observe.md). "
                "CI still blocks. It takes effect once the key is committed")
    cline = checks_cmd(root, ["checks"])[0].splitlines()[-1]
    add("WARN" if re.search(r"prune=[1-9]", cline) else "OK", "review checks", cline[:160])
    n_open = len(open_findings(root))
    add("WARN" if n_open else "OK", "findings", f"{n_open} open in {FINDINGS}: ship is blocked until fixed or accepted by the human" if n_open else "none open")
    mpreset, mplan, mprob = model_plan(root)
    mover = cfg.get("models") if isinstance(cfg.get("models"), dict) else {}
    heavy_ids = {"opus", "fable", "gpt-5.4", "gemini-2.5-pro", "strong", "frontier"}
    ptiers = ROLE_TIERS.get(mpreset) or {}
    shadowed = ([r for r in ("builder", "recheck") if ptiers.get(r) == "fast" and r in mover and str(mover[r]).strip().lower() in heavy_ids]
                if mpreset in ("economy", "balanced") else [])
    mwarn = (f"; WARNING: \"models\" overrides pin {', '.join(shadowed)} to strong/frontier despite preset {mpreset} — remove stale overrides in .factory.json to save cost/time"
             if shadowed else "")
    if tier != "gate":
        add("FAIL" if mprob else "WARN" if ("models_preset" not in cfg or shadowed) else "OK", "models",
            "; ".join(mprob) if mprob else (f"preset {mpreset}: " + ", ".join(f"{r} {m}" for r, m in mplan.items()))
            + mwarn + ("" if mprob or "models_preset" in cfg else " (default; the human picks one with `factory.py models --preset ...`)"))
    import shutil
    devs = cfg.get("devices") or ["android-local"]
    devs = [devs] if isinstance(devs, str) else list(devs)
    bad = [d for d in devs if d not in ("android-local", "ios-local", "ios-cloud", "android-cloud")]
    notes = []
    if any(d.startswith("ios-") for d in devs) and not cfg.get("ios_bundle_id"):
        notes.append("set \"ios_bundle_id\"")
    if "ios-local" in devs and sys.platform != "darwin":
        notes.append("ios-local needs a Mac (use ios-cloud on this machine)")
    if any(d.endswith("-cloud") for d in devs) and not shutil.which("npx"):
        notes.append("cloud devices need Node.js (npx)")
    if tier != "gate":
        add("FAIL" if bad else "WARN" if notes else "OK", "devices",
            f"unknown backend(s): {', '.join(bad)}" if bad else ", ".join(devs) + (f": {'; '.join(notes)}" if notes else ""))
    if is_claude_full:
        qmin = question_minutes(root)
        if question_mod() and qmin:
            add("OK", "questions", f"dialog, closed after {qmin:g} min without an answer (question-timeout mod)")
        else:
            add("WARN", "questions", ("question_timeout_min is 0: questions are asked in plain text with no time limit, and wait "
                                      "for your reply" if not qmin else "question-timeout mod not installed: questions are asked in plain "
                                      f"text, and option 1 is taken after {qmin:g} min without a reply")
                + ". For the click dialog: "
                  "`claude plugin install question-timeout --marketplace <mandos folder or owner/repo>`")
    if tier != "gate":
        mline = feature_map(root)[0].splitlines()[-1]
        add("OK" if mline.startswith(("MAP=OK", "MAP=NONE")) else "WARN", "feature map", mline[:200])
        aline = architecture(root)[0].splitlines()[-1]
        add("OK" if aline.startswith("ARCH=OK") and "open_blocking=0" in aline else "WARN", "architecture", aline[:220])
    dbad, dstale = decision_problems(decision_records(root))
    kn = [n for n in kit_notes(root) if n["state"] == " "]
    add("OK", "kit notes", f"{len(kn)} open in {KIT_NOTES}" + (f", {sum(1 for n in kn if n['seen'] > 1)} seen more than once" if kn else ""))
    tline = tidy(root)[0].splitlines()[-1]
    add("OK" if tline.startswith("TIDY=CLEAN") else "WARN", "tidy", tline[:200])
    add("WARN" if dbad or dstale else "OK", "decisions", (f"{len(dbad)} malformed, {len(dstale)} past their review date in {DECISIONS_FILE} "
        "(`python scripts/factory.py decisions`)") if dbad or dstale else f"{len(decision_records(root))} records")
    if cfg.get("escape_check") is False:
        add("WARN", "escape hatches", "check disabled in .factory.json: new eslint-disable / @ts-ignore / `as any` lines pass the gate")
    else:
        ea = root / ".factory" / "escape-allow.txt"
        n_allow = len([l for l in read(ea).splitlines() if l.strip() and not l.strip().startswith("#")]) if ea.is_file() else 0
        add("OK", "escape hatches", f"gate refuses new ones in source; {n_allow} allowed pattern(s) in .factory/escape-allow.txt")
    gr = root / "docs" / "guardrails.md"
    n_gr = len([l for l in read(gr).splitlines() if l.strip().startswith("-")]) if gr.is_file() else 0
    add("OK", "guardrails", f"{n_gr} correction(s) turned into checks (docs/guardrails.md)")
    v_cfg = str(cfg.get("verify_cmd") or "").strip()
    v_file = first_cmd(root / "scripts" / "verify.cmd")
    if v_cfg or v_file:
        add("OK", "verify", f"configured ({'.factory.json verify_cmd' if v_cfg else 'scripts/verify.cmd'})")
    else:
        add("OK", "verify", "not configured (optional for web/CLI/pipeline repos: set \"verify_cmd\" or scripts/verify.cmd)")
    so_cmd = str(cfg.get("second_opinion_cmd") or "").strip()
    so_scope = str(cfg.get("second_opinion_scope") or "s1_s2").strip().lower()
    if so_scope not in ("s1_s2", "t2_plus", "all"):
        add("WARN", "second opinion", f"unknown second_opinion_scope '{so_scope}' (use s1_s2, t2_plus, or all)")
    elif so_cmd:
        add("OK", "second opinion", f"configured (scope={so_scope})")
    else:
        add("OK", "second opinion", "not configured (optional: set \"second_opinion_cmd\" in .factory.json for cross-model review)")
    rc, out = run(["git", "filter-repo", "--version"], timeout=30)
    add("OK" if rc == 0 else "WARN", "git-filter-repo", "export --mode history works" if rc == 0
        else "missing: `pip install git-filter-repo` (export --mode history needs it)")
    if is_claude_full:
        state, detail, _ = skills_status(root)
        add("OK" if state == "OK" else "WARN", "security skills", detail)
    if tier != "gate":
        ds = next((p for p in ("DESIGN.md", "docs/design-system.md") if (root / p).is_file()), None)
        ui_dir = optional_ui_skill_dir()
        ui_parts = [f"design doc: {ds}" if ds else "no DESIGN.md yet (optional: copy docs/DESIGN.template.md for UI repos)",
                    f"optional impeccable detected ({norm(ui_dir)})" if ui_dir else "factory-ui built-in"]
        add("OK", "ui design", "; ".join(ui_parts))
        add("OK", "web checks", web_runner_note(root))
    tstate, tdetail, _ = trust_status(root)
    add("OK" if tstate == "OK" else "WARN", "trusted instruction files", tdetail
        + ("" if tstate == "OK" else " (until then gate.sh, box.sh, verify and second-opinion refuse to run)"))
    if is_claude_full or (tier != "gate" and any((root / d).exists() for d in (".agents", ".agent", ".gemini", ".cursor", ".opencode", ".codex"))):
        if is_claude_full:
            sj = load_json(sp) or {}
            base_ref = (sj.get("worktree") or {}).get("baseRef") if isinstance(sj.get("worktree"), dict) else None
            add("OK" if base_ref == "head" else "WARN", "worktree base", "worktree.baseRef=head" if base_ref == "head"
                else "set \"worktree\": {\"baseRef\": \"head\"} in .claude/settings.json, or parallel builders start from main, not this branch")
        ext_warns, passive_p, custom_sk = third_party_extensions(root, man, tstate, include_claude_global=is_claude_full)
        if ext_warns:
            add("WARN", "extensions", "; ".join(ext_warns[:5]))
        else:
            ext_ok = ([] if not passive_p else [f"passive global plugin(s): {', '.join(passive_p[:5])}"]) \
                     + ([] if not custom_sk else [f"approved custom skill(s): {', '.join(custom_sk[:5])}"])
            add("OK", "extensions", "; ".join(ext_ok) if ext_ok else "no third-party hooks or unvetted global plugins")
    fl = root / ".factory" / "flaky.txt"
    if fl.is_file():
        today = time.strftime("%Y-%m-%d")
        rows = [l for l in read(fl).splitlines() if l.strip() and not l.strip().startswith("#")]
        stale = [l.split("|")[0].strip() for l in rows if not re.search(r"\d{4}-\d{2}-\d{2}", l) or re.search(r"\d{4}-\d{2}-\d{2}", l).group(0) < today]
        add("WARN" if stale else "OK", "flaky list", f"{len(rows)} entries" + (f"; expired or no expiry date (ignored): {', '.join(stale[:5])}" if stale else ""))
    if bmode in ("strict", "ship") and box and docker_ok:
        add("OK", "install scripts", "dependencies install inside the box, not with your rights")
    elif (root / "pnpm-lock.yaml").is_file():
        rc, out = run(["pnpm", "--version"], timeout=30)
        pv = version_tuple(out) if rc == 0 else None
        add("OK" if pv and pv >= (10, 0, 0) else "WARN", "install scripts", f"pnpm {out.strip()} blocks dependency install scripts by default"
            if pv and pv >= (10, 0, 0) else "pnpm older than 10 runs every dependency's install scripts with your rights: upgrade pnpm")
    elif (root / "package-lock.json").is_file() or (root / "yarn.lock").is_file():
        add("WARN", "install scripts", "npm/yarn run every dependency's install scripts with your rights: prefer pnpm 10+, or set ignore-scripts for agent sessions")
    gi = read(root / ".gitignore") if (root / ".gitignore").is_file() else ""
    ga = read(root / ".gitattributes") if (root / ".gitattributes").is_file() else ""
    # only the line older kit versions asked for: a project's own .claude lines (other tools' folders, lock files) are its own
    kit_lines = ([l.strip() for l in gi.splitlines() if re.match(r"\s*/?\.tasks(?:/\**)?\s*$", l)]
                 + [l.strip() for l in ga.splitlines() if re.search(r"\.githooks|scripts/\*\.cmd|gate\.", l)])
    add("WARN" if kit_lines else "OK", "shared files", "kit lines in .gitignore/.gitattributes: " + ", ".join(kit_lines[:4])
        + " (the kit keeps its own ignore files now; remove these so an export leaves no trace)" if kit_lines else "no kit lines in .gitignore or .gitattributes")
    doctor_dirs(root, add)
    fails = sum(1 for r in res if r[0] == "FAIL")
    warns = sum(1 for r in res if r[0] == "WARN")
    lines = [f"{lvl:<4} {what}" + (f": {detail}" if detail else "") for lvl, what, detail in res]
    lines.append(f"DOCTOR={'FAIL' if fails else 'WARN' if warns else 'PASS'} checks={len(res)} warn={warns} fail={fails}")
    return "\n".join(lines), 1 if fails else 0


FORMAT_IGNORES = (".prettierignore",)
FORMATTED = (".md", ".json", ".yml", ".yaml")


def ignore_covers(lines, p):
    """True when an ignore-file line names kit path p, or a folder or glob that holds it."""
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith(("#", "!")):
            continue
        ln = ln.strip("/")
        if p == ln or p.startswith(ln + "/") or fnmatch.fnmatch(p, ln) or fnmatch.fnmatch(p, "*/" + ln):
            return True
    return False


def format_ignore_adds(root, kit_files, editable):
    """{ignore file: [kit paths to add]} for each formatter ignore file that already names a kit file: the project keeps
    kit files as shipped (a formatter that rewrites one turns it into a local change, and the next upgrade keeps it)."""
    out = {}
    text = [p for p in sorted(kit_files) if p.endswith(FORMATTED) and p not in editable]
    for name in FORMAT_IGNORES:
        f = root / name
        if not f.is_file():
            continue
        lines = read(f).splitlines()
        if not any(ignore_covers(lines, p) for p in kit_files):
            continue
        miss = [p for p in text if not ignore_covers(lines, p)]
        if miss:
            out[name] = miss
    return out


# ------------------------------------------------------------------ read-only folders outside the repository
# .factory.json "read_only_dirs" names the outside folders the project reads ({"models": "model weights"}); each machine
# maps a name to its own path in .factory.local.json, which git never sees. `dirs set` (the human's yes) writes the
# mapping and an Edit deny rule per folder into .claude/settings.local.json (per machine too), so Claude's file tools
# can't write there; sessions get read access with --add-dir (launch-leader.sh adds it); the box mounts each folder
# read-only; the gate gives the tests FACTORY_DIR_<NAME> and names the folders this machine lacks.
LOCAL_CFG = ".factory.local.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
DIR_NAME = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
# A path goes into generated launcher files (start-leader.cmd/.sh) inside double quotes: none of these may appear in it
UNSAFE_PATH = re.compile(r'["$`%!^&|<>;\x00-\x1f\x7f]')


def safe_dir_path(p):
    """A full path that can't break out of double quotes in cmd or sh: no quote or shell metacharacter, no control
    character, no trailing separator (`\"` would escape the quote), and not a whole drive or the filesystem root."""
    p = str(p or "")
    if not p or UNSAFE_PATH.search(p) or p.endswith(("\\", "/")):
        return False
    if not (os.path.isabs(p) or re.match(r"^[A-Za-z]:[\\/]", p)):
        return False
    return not re.match(r"^(?:[A-Za-z]:)?[\\/]*$", p)


def ro_names(root):
    v = factory_cfg(root).get("read_only_dirs")
    return {str(k): str(d) for k, d in v.items()} if isinstance(v, dict) else {}


def local_cfg_path(root):
    """This checkout's .factory.local.json; in a worktree that has none, the main checkout's (same machine, same paths)."""
    p = Path(root) / LOCAL_CFG
    if p.is_file():
        return p
    rc, common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    main = Path(common.strip()).parent if rc == 0 and common.strip() else None
    return main / LOCAL_CFG if main and (main / LOCAL_CFG).is_file() else p


def rule_path(p):
    r"""A folder the way Claude Code's permission rules match it: `//d/models` for D:\models (a lower-case drive letter;
    `//D:/models` never matches, tested on 2.1.333), `//mnt/data` for /mnt/data."""
    s = re.sub(r"/+", "/", str(p).replace("\\", "/")).rstrip("/")
    m = re.match(r"^([A-Za-z]):(/.*)?$", s) or (re.match(r"^/([A-Za-z])(/.*)?$", s) if os.name == "nt" else None)
    if m:
        return "//" + m.group(1).lower() + (m.group(2) or "")
    return "/" + s if s.startswith("/") else s


def deny_rule(p):
    return f"Edit({rule_path(p)}/**)"


def local_tracked(root, lp):
    """True when git tracks the local file: then it isn't this machine's alone, and its paths are not used."""
    try:
        rel = Path(lp).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        rel = LOCAL_CFG
    return git(root, "ls-files", "--error-unmatch", "--", rel)[0] == 0


def dirs_status(root):
    lp = local_cfg_path(root)
    paths = {} if local_tracked(root, lp) else (load_json(lp) or {}).get("read_only_dirs") or {}
    out = []
    for name, desc in ro_names(root).items():
        p = paths.get(name) if isinstance(paths, dict) else None
        p = p if isinstance(p, str) or p is None else str(p)
        state = "unset" if not p else "unsafe" if not safe_dir_path(p) else "ok" if Path(p).is_dir() else "missing"
        out.append({"name": name, "desc": desc, "path": p, "state": state})
    return out


def keep_out_of_git(root, rel):
    """Ignore a per-machine file through .git/info/exclude (this machine only; the project's .gitignore stays as it is)."""
    if git(root, "check-ignore", "-q", "--", rel)[0] == 0:
        return
    rc, ex = git(root, "rev-parse", "--git-path", "info/exclude")
    if rc != 0:
        return
    ex = Path(ex.strip()) if os.path.isabs(ex.strip()) else Path(root) / ex.strip()
    t = read(ex) if ex.is_file() else ""
    write_lf(ex, t + ("" if not t or t.endswith("\n") else "\n") + "/" + rel + "\n")


def write_denies(root, add=(), drop=()):
    sp = Path(root) / LOCAL_SETTINGS
    s = load_json(sp) if sp.is_file() else {}
    if s is None:
        return f"{LOCAL_SETTINGS} is not valid JSON: fix it, then `python scripts/factory.py dirs sync`"
    perms = s.setdefault("permissions", {})
    deny = [r for r in (perms.get("deny") or []) if r not in set(drop) or r in set(add)]
    deny += [r for r in add if r not in deny]
    perms["deny"] = deny
    write_lf(sp, json.dumps(s, indent=2) + "\n")
    keep_out_of_git(root, LOCAL_SETTINGS)
    return None


def dirs_sync(root):
    """Write the deny rule of every mapped folder into this checkout's local settings (a new worktree has none)."""
    rules = [deny_rule(d["path"]) for d in dirs_status(root) if d["state"] in ("ok", "missing")]
    err = write_denies(root, add=rules) if rules else None
    return (f"DIRS=ERROR {err}", 1) if err else (f"DIRS=SYNC rules={len(rules)}", 0)


def dirs_set(root, name, path):
    names = ro_names(root)
    if name not in names:
        return (f"DIRS=ERROR '{name}' is not in .factory.json \"read_only_dirs\" (names: {', '.join(names) or 'none'}); "
                "the names are committed, the paths are per machine"), 2
    path = path.rstrip("\\/") if re.match(r"^(?:[A-Za-z]:)?[\\/].*[^\\/:][\\/]+$", path) else path
    if not safe_dir_path(path):
        return ("DIRS=ERROR give one folder as a full path (not a whole drive), with none of these in it: "
                f"\" $ ` % ! ^ & | < > ; (got {path!r})"), 2
    if not Path(path).is_dir():
        return f"DIRS=ERROR {path} is not a folder on this machine", 2
    rp, rr = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(str(root)))
    rh = os.path.normcase(os.path.realpath(str(Path.home())))
    keys = [os.path.normcase(os.path.realpath(str(p))) for p in (Path.home() / ".factory", Path.home() / ".ssh", Path.home() / ".aws",
                                                                   Path(os.environ.get("FACTORY_LOCK_DIR") or Path.home() / ".factory"))]
    if rp == rh or rh.startswith(rp.rstrip(os.sep) + os.sep) or any(k == rp or k.startswith(rp.rstrip(os.sep) + os.sep) or
                                                                    rp.startswith(k.rstrip(os.sep) + os.sep) for k in keys):
        return (f"DIRS=ERROR {path} is your home folder, a folder above it, or one that holds keys (.factory, .ssh, .aws): "
                "the box would mount them for the tests. Name the data folder itself"), 2
    if rp == rr or rp.startswith(rr.rstrip(os.sep) + os.sep) or rr.startswith(rp.rstrip(os.sep) + os.sep):
        return f"DIRS=ERROR {path} is this repository or holds it: an outside folder must be outside it", 2
    lp = local_cfg_path(root)
    if local_tracked(root, lp):
        return f"DIRS=ERROR {LOCAL_CFG} is committed: `git rm --cached {LOCAL_CFG}` first (it holds this machine's paths)", 2
    loc = load_json(lp) or {}
    m = loc.get("read_only_dirs") if isinstance(loc.get("read_only_dirs"), dict) else {}
    old = m.get(name)
    m[name] = path
    loc["read_only_dirs"] = m
    write_lf(lp, json.dumps(loc, indent=2) + "\n")
    keep_out_of_git(root, LOCAL_CFG)
    still = {deny_rule(p) for n, p in m.items() if n != name}
    err = write_denies(root, add=[deny_rule(path)], drop=[deny_rule(old)] if old and deny_rule(old) not in still else [])
    if err:
        return f"DIRS=ERROR {err}", 1
    return (f"DIRS=SET {name} -> {path}; {deny_rule(path)} in {LOCAL_SETTINGS} keeps it read-only for the file tools. "
            f"Sessions read it when started with {' '.join(dirs_args(root))}: `python scripts/factory.py dirs --launch` starts "
            "claude that way (scripts/launch-leader.sh adds it itself)"), 0


def dirs_unset(root, name):
    lp = local_cfg_path(root)
    loc = load_json(lp) or {}
    m = loc.get("read_only_dirs") if isinstance(loc.get("read_only_dirs"), dict) else {}
    if name not in m:
        return f"DIRS=ERROR no path for '{name}' on this machine", 2
    old = m.pop(name)
    write_lf(lp, json.dumps(loc, indent=2) + "\n")
    still = {deny_rule(p) for p in m.values()}
    err = write_denies(root, drop=[deny_rule(old)] if deny_rule(old) not in still else [])
    return (f"DIRS=ERROR {err}", 1) if err else (f"DIRS=UNSET {name}", 0)


def dirs_copy_in(root, name, src_arg, dest_rel=None, overwrite=False):
    """Human-gated copy of one plain file from this repository or temp dir into a mapped read_only_dirs folder."""
    import shutil
    st = {d["name"]: d for d in dirs_status(root)}
    if name not in st:
        return f"DIRS=ERROR '{name}' is not in .factory.json \"read_only_dirs\"", 2
    if st[name]["state"] != "ok":
        return f"DIRS=ERROR '{name}' is not mapped to an existing folder on this machine (state={st[name]['state']})", 2
    dst_dir = Path(st[name]["path"])
    raw_src = norm(src_arg or "").strip()
    if not raw_src or SECRET_FILES.search(raw_src) or ".git" in [c.lower() for c in raw_src.split("/")]:
        return f"DIRS=ERROR refusing source '{src_arg}' (empty, secret, or .git path)", 2
    src_path = Path(raw_src) if (os.path.isabs(raw_src) or re.match(r"^[A-Za-z]:/", raw_src)) else (Path(root) / raw_src)
    if src_path.is_symlink() or not src_path.is_file():
        return f"DIRS=ERROR source '{src_arg}' must be an existing plain file (not a folder or symlink)", 2
    src_real = norm(os.path.realpath(str(src_path)))
    tmp_real = norm(os.path.realpath(tempfile.gettempdir())).rstrip("/") + "/"
    cmp = (lambda x: x.lower()) if FOLD_CASE else (lambda x: x)
    in_repo = own_tree(root, src_real) and _no_symlink_under(root, src_path)
    in_tmp = cmp(src_real).startswith(cmp(tmp_real)) or (os.name != "nt" and src_real.startswith("/tmp/"))
    if not (in_repo or in_tmp):
        return f"DIRS=ERROR source '{src_arg}' must lie inside this repository or the temp folder", 2
    rel_out = norm(dest_rel if dest_rel is not None else src_path.name).strip("/")
    parts = [p for p in rel_out.split("/") if p]
    if not rel_out or not parts or any(p in (".", "..") for p in parts) or ":" in rel_out or "\x00" in rel_out:
        return f"DIRS=ERROR invalid destination relative path '{dest_rel or ''}'", 2
    cur = dst_dir
    if cur.is_symlink():
        return f"DIRS=ERROR mapped folder '{norm(dst_dir)}' is a symlink", 2
    for p in parts:
        cur = cur / p
        if cur.is_symlink():
            return f"DIRS=ERROR destination '{norm(cur)}' is or lies under a symlink", 2
    dst_file = dst_dir / rel_out
    if dst_file.exists() and not overwrite:
        return f"DIRS=ERROR {norm(dst_file)} already exists (pass --overwrite to replace it)", 2
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, dst_file)
    return f"DIRS=COPIED name={name} src={raw_src} dst={norm(dst_file)} bytes={dst_file.stat().st_size}", 0


def dirs_args(root):
    """`--add-dir "<path>"` for each mapped folder, as text for a launcher FILE (scripts/launch-leader.sh writes it into
    start-leader.sh/.cmd, where the quotes are syntax). Not for `claude $(...)`: there the quotes would be part of the
    path and a space would split it; `dirs --launch` starts claude with the real arguments instead."""
    return [f'--add-dir "{d["path"]}"' for d in dirs_status(root) if d["state"] == "ok"]


def dirs_argv(root):
    """The same folders as real arguments, one word each: ["--add-dir", "<path>", ...]."""
    return [w for d in dirs_status(root) if d["state"] == "ok" for w in ("--add-dir", d["path"])]


def dirs_launch(root, rest):
    """`dirs --launch [--agy|--claude] [<args>...]`: start `claude` (or `agy`) in this repository with an --add-dir for
    every mapped folder. The paths go to it as arguments of their own, so the same line works in bash, Git Bash, zsh and
    PowerShell, with spaces in a path too. Returns the child's exit status."""
    import shutil
    args = list(rest)
    use_agy = harness_name(root) == "agy"
    if args[:1] == ["--agy"]:
        use_agy, args = True, args[1:]
    elif args[:1] == ["--claude"]:
        use_agy, args = False, args[1:]
    cmd_name = (os.environ.get("FACTORY_AGY_CMD") or "agy") if use_agy else (os.environ.get("FACTORY_CLAUDE_CMD") or "claude")
    exe = shutil.which(cmd_name)
    if not exe:
        return f"DIRS=ERROR `{cmd_name}` is not on PATH", 127
    try:
        return None, subprocess.call([exe, *dirs_argv(root), *args], cwd=str(root))
    except OSError as e:
        return f"DIRS=ERROR could not start {cmd_name}: {e}", 126


def dirs_show(root, how):
    st = dirs_status(root)
    absent = [d["name"] for d in st if d["state"] != "ok"]
    if how == "--args":
        return " ".join(dirs_args(root)), 0
    if how == "--args0":  # one NUL after every word: `... dirs --args0 | xargs -0 <program>` gets each path whole
        return "".join(w + "\0" for w in dirs_argv(root)), 0
    if how == "--env":
        lines = [f"FACTORY_DIR_{d['name'].upper()}={d['path']}" for d in st if d["state"] == "ok" and DIR_NAME.match(d["name"])]
        return "\n".join(lines + ([f"MISSING={','.join(absent)}"] if absent else [])), 0
    lines = [f"{d['name']:<12} {d['state']:<8} {d['path'] or '-'}   ({d['desc']})" for d in st]
    return "\n".join(lines + [f"DIRS={'OK' if not absent else 'MISSING'} names={len(st)}" + (f" absent={','.join(absent)}" if absent else "")]), 0


def doctor_dirs(root, add):
    raw = factory_cfg(root).get("read_only_dirs")
    if raw is None:
        return
    names = ro_names(root)
    if not isinstance(raw, dict) or any(not DIR_NAME.match(n) for n in names):
        add("FAIL", "outside folders", '"read_only_dirs" maps names (a-z, 0-9, _) to what each folder holds: '
            '{"models": "model weights"}; the paths go in .factory.local.json through `factory.py dirs set`')
        return
    st = dirs_status(root)
    have = set(((load_json(Path(root) / LOCAL_SETTINGS) or {}).get("permissions") or {}).get("deny") or [])
    gone = [f"{d['name']} ({d['path']})" for d in st if d["state"] == "missing"]
    unsafe = [d["name"] for d in st if d["state"] == "unsafe"]
    nodeny = [d["name"] for d in st if d["state"] == "ok" and deny_rule(d["path"]) not in have]
    shared = [f for f in (LOCAL_CFG, LOCAL_SETTINGS) if (Path(root) / f).exists() and git(root, "check-ignore", "-q", "--", f)[0] != 0]
    unset = [d["name"] for d in st if d["state"] == "unset"]
    if gone or nodeny or shared or unsafe:
        add("FAIL", "outside folders", "; ".join(
            ([f"unusable path for {', '.join(unsafe)} (a quote, shell character, trailing separator or whole drive): "
              "`dirs set <name> \"<path>\"` again"] if unsafe else []) +
            ([f"mapped but not on disk: {', '.join(gone)} (`factory.py dirs set <name> \"<path>\"` or `dirs unset <name>`)"] if gone else [])
            + ([f"no write block for {', '.join(nodeny)}: run `python scripts/factory.py dirs sync`"] if nodeny else [])
            + ([f"{', '.join(shared)} would be committed: they hold this machine's paths (`git rm --cached` it; `dirs set` keeps it out)"] if shared else [])))
    elif unset:
        add("WARN", "outside folders", f"no path on this machine for: {', '.join(unset)}. The leader asks you for each, then runs "
            "`python scripts/factory.py dirs set <name> \"<path>\"`; until then the tests that need one skip here")
    else:
        add("OK", "outside folders", f"{len(st)} mapped, read-only for the file tools; sessions read them when started with "
            f"{' '.join(dirs_args(root)) or '--add-dir'} (`python scripts/factory.py dirs --launch` starts claude that way; "
            "scripts/launch-leader.sh adds it itself)")


OBSOLETE_ALLOW = {
    "Bash(python scripts/factory.py *)",
    "Bash(python3 scripts/factory.py *)",
    "Bash(bash scripts/box.sh *)",
    "Bash(bash scripts/adb.sh *)",
    "Bash(bash scripts/device.sh *)",
    "Bash(bash scripts/device.sh --on *)",
    "Bash(bash scripts/web.sh *)",
}


def merge_settings_dict(cur, tpl):
    """Merge settings.factory.json into an existing .claude/settings.json without losing custom user rules or keys."""
    import copy
    out = copy.deepcopy(cur)
    tpl_hooks = tpl.get("hooks") if isinstance(tpl.get("hooks"), dict) else {}
    if tpl_hooks:
        hooks = dict(out.get("hooks") or {}) if isinstance(out.get("hooks"), dict) else {}
        for ev, groups in tpl_hooks.items():
            prev = hooks.get(ev) if isinstance(hooks.get(ev), list) else []
            custom = [g for g in prev if not any("scripts/hook.sh" in str(h.get("command") or "")
                                                 for h in (g.get("hooks") or []) if isinstance(h, dict))]
            hooks[ev] = copy.deepcopy(groups) + custom
        out["hooks"] = hooks
    tpl_perm = tpl.get("permissions") if isinstance(tpl.get("permissions"), dict) else {}
    if tpl_perm:
        perm = dict(out.get("permissions") or {}) if isinstance(out.get("permissions"), dict) else {}
        for k in ("allow", "ask", "deny"):
            existing = list(perm.get(k) or []) if isinstance(perm.get(k), list) else []
            if k == "allow":
                existing = [r for r in existing if r not in OBSOLETE_ALLOW]
            seen = set(existing)
            for r in (tpl_perm.get(k) or []):
                if r not in seen:
                    existing.append(r)
                    seen.add(r)
            perm[k] = existing
        if "blockWritesOutsideWorkingDirectories" in tpl_perm:
            perm["blockWritesOutsideWorkingDirectories"] = tpl_perm["blockWritesOutsideWorkingDirectories"]
        out["permissions"] = perm
    for sec in ("env", "worktree"):
        if isinstance(tpl.get(sec), dict):
            d = dict(out.get(sec) or {}) if isinstance(out.get(sec), dict) else {}
            for k, v in tpl[sec].items():
                d.setdefault(k, v)
            out[sec] = d
    if "attribution" in tpl and "attribution" not in out:
        out["attribution"] = copy.deepcopy(tpl["attribution"])
    return out


def runs_as_program(p):
    """A kit file that git or a shell starts by its name: it needs the executable bit on macOS and Linux."""
    return (p.startswith(".githooks/") and not p.endswith(".gitattributes")) or (p.startswith("scripts/") and p.endswith(".sh"))


def upgrade(root, src, apply=False, core_only=False, gate_only=False, tier=None):
    import shutil
    src = Path(src).resolve()
    new = load_json(src / MANIFEST)
    if not new:
        return f"UPGRADE=ERROR {norm(src / MANIFEST)} not found (point at a mandos kit folder: <mandos>/kit)", 3
    old = load_json(root / MANIFEST) or {"files": {}, "version": "?"}
    cfg = factory_cfg(root)
    if tier is not None:
        eff_tier = normalize_tier(tier)
        if not eff_tier:
            return f"UPGRADE=ERROR unknown --tier '{tier}' (choose gate, core, or full)", 2
    elif gate_only:
        eff_tier = "gate"
    elif core_only:
        eff_tier = "core"
    else:
        et = effective_adoption_tier(root, cfg)
        eff_tier = et if et in ("gate", "core", "full") else "full"
    core_only = eff_tier == "core"
    if eff_tier == "gate":
        gate_set = set((new.get("layers") or {}).get("gate") or [p for p in new["files"] if GATE_ONLY_RE.match(p)])
        target_files = {p: h for p, h in new["files"].items() if p in gate_set}
        in_scope = lambda p: p in gate_set or bool(GATE_ONLY_RE.match(p))
    elif eff_tier == "core":
        target_files = {p: h for p, h in new["files"].items() if not CLAUDE_ONLY_RE.match(p)}
        in_scope = lambda p: not CLAUDE_ONLY_RE.match(p)
    else:
        target_files = dict(new["files"])
        in_scope = lambda p: True
    old_files = old.get("files") or {}
    plan = []
    for p in sorted(target_files):
        dst = root / p
        cur = file_hash(dst) if dst.is_file() else None
        if cur is None:
            plan.append(("ADD", p))
        elif cur == target_files[p]:
            plan.append(("SAME", p))
        elif old_files.get(p) == cur:
            plan.append(("UPDATE", p))
        elif old_files.get(p) == target_files[p]:
            plan.append(("CUSTOM", p))  # customized locally, and the kit template did not change since `old`: keep without .new spam
        else:
            plan.append(("KEEP", p))  # changed here AND kit changed (or pre-manifest): the new version goes to <file>.new
    gone = [p for p in old_files if p not in target_files and in_scope(p)]
    lines = [f"{('KEEP' if a == 'CUSTOM' else a):<6} {p}"
             + (f"  (changed here; the kit's version goes to {p}.new)" if a == "KEEP"
                else "  (customized here; kit version unchanged)" if a == "CUSTOM" else "")
             for a, p in plan if a != "SAME"]
    lines += [f"GONE   {p}  (no longer in the kit; left in place)" for p in gone]
    touched = {p for a, p in plan if a not in ("SAME", "CUSTOM")}
    sp = root / ".claude" / "settings.json"
    tpl_s = load_json(src / ".claude" / "settings.factory.json") if eff_tier == "full" else None
    cur_s = load_json(sp) if (eff_tier == "full" and sp.is_file()) else None
    merged_s = merge_settings_dict(cur_s, tpl_s) if (cur_s is not None and tpl_s is not None) else None
    settings_will_merge = merged_s is not None and merged_s != cur_s
    if settings_will_merge:
        lines.append("MERGE  .claude/settings.json  (" + (
            "merged settings.factory.json; keeps your custom rules; review before trust --accept" if apply
            else "would merge settings.factory.json; keeps your custom rules") + ")")
    elif ".claude/settings.factory.json" in touched and not sp.is_file():
        lines.append("note: settings.factory.json changed: merge it into .claude/settings.json")
    elif ".claude/settings.factory.json" in touched and cur_s is None:
        lines.append("note: settings.factory.json changed: could not parse .claude/settings.json; merge manually")
    claude_will_merge, old_cf, new_cf = False, "", ""
    cm_path = root / "CLAUDE.md"
    if "CLAUDE.factory.md" in touched:
        old_cf = read(root / "CLAUDE.factory.md").replace("\r\n", "\n").strip() if (root / "CLAUDE.factory.md").is_file() else ""
        new_cf = read(src / "CLAUDE.factory.md").replace("\r\n", "\n").strip() if (src / "CLAUDE.factory.md").is_file() else ""
        if cm_path.is_file() and old_cf and new_cf and old_cf != new_cf and read(cm_path).replace("\r\n", "\n").count(old_cf) == 1:
            claude_will_merge = True
            lines.append("MERGE  CLAUDE.md  (" + (
                "replaced verbatim old CLAUDE.factory.md section; project rules untouched; review before trust --accept" if apply
                else "would replace verbatim old CLAUDE.factory.md section; project rules untouched") + ")")
        else:
            lines.append("note: CLAUDE.factory.md changed: update the factory section of CLAUDE.md")
    agents_will_merge, old_af, new_af = False, "", ""
    am_path = root / "AGENTS.md"
    if "AGENTS.factory.md" in touched and am_path.is_file():
        old_af = read(root / "AGENTS.factory.md").replace("\r\n", "\n").strip() if (root / "AGENTS.factory.md").is_file() else ""
        new_af = read(src / "AGENTS.factory.md").replace("\r\n", "\n").strip() if (src / "AGENTS.factory.md").is_file() else ""
        if old_af and new_af and old_af != new_af and read(am_path).replace("\r\n", "\n").count(old_af) == 1:
            agents_will_merge = True
            lines.append("MERGE  AGENTS.md  (" + (
                "replaced verbatim old AGENTS.factory.md section; project rules untouched; review before trust --accept" if apply
                else "would replace verbatim old AGENTS.factory.md section; project rules untouched") + ")")
        else:
            lines.append("note: AGENTS.factory.md changed: refresh AGENTS.md with `python scripts/factory.py adapter --write`")
    ign = format_ignore_adds(root, target_files, set(new.get("editable") or []))
    for name, miss in ign.items():
        lines.append(f"IGNORE {name}: {'adds' if apply else 'would add'} {', '.join(miss)} (it lists kit files, so they stay as shipped)")
    sync_portable_skills = (eff_tier == "core" or ((root / ".agents" / "skills").is_dir()
                            and any((root / ".agents" / "skills").glob("factory-*/SKILL.md")))) and (src / ".claude" / "skills").is_dir()
    # A link on the way to a file would send the write somewhere else, so nothing is written until every path is plain.
    dests = ([p + ".new" if a == "KEEP" else p for a, p in plan if a not in ("SAME", "CUSTOM")] + list(ign) + [MANIFEST]
             + ([".agents/skills"] if sync_portable_skills else [])
             + [n for n, w in ((".claude/settings.json", settings_will_merge), ("CLAUDE.md", claude_will_merge), ("AGENTS.md", agents_will_merge)) if w])
    linked = [p for p in dests if not _no_symlink_under(root, root / p)]
    if linked:
        lines.append(f"UPGRADE=ERROR {len(linked)} path(s) are, or lie under, a symlink: {', '.join(linked[:6])}. Nothing was changed: "
                     "replace the link with a real file or folder, then run it again")
        return "\n".join(lines), 3
    if apply:
        for name, miss in ign.items():
            f = root / name
            t = read(f)
            nl = "\r\n" if "\r\n" in t else "\n"
            t = t if not t or t.endswith(("\n", "\r\n")) else t + nl
            f.write_bytes((t + nl.join(["# mandos kit files, kept as shipped"] + miss) + nl).encode("utf-8"))
        for a, p in plan:
            if a in ("ADD", "UPDATE", "KEEP"):
                if os.path.isabs(p) or ".." in Path(p).parts or p.startswith(("/", "\\")):
                    lines.append(f"SKIP   {p}  (a kit path must stay inside the repo)")
                    continue
                dst = root / (p + ".new" if a == "KEEP" else p)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src / p, dst)
        if os.name != "nt":  # a copy has no executable bit of its own, and git skips a hook without one
            for p in target_files:
                if runs_as_program(p) and (root / p).is_file() and _no_symlink_under(root, root / p):
                    mode = (root / p).stat().st_mode
                    os.chmod(root / p, mode | (mode & 0o444) >> 2)  # whoever may read it may run it
        if settings_will_merge:
            write_lf(sp, json.dumps(merged_s, indent=2) + "\n")
        if claude_will_merge:
            raw_cm = read(cm_path)
            nl = "\r\n" if "\r\n" in raw_cm else "\n"
            updated_cm = raw_cm.replace("\r\n", "\n").replace(old_cf, new_cf, 1)
            cm_path.write_bytes((updated_cm.replace("\n", nl) if nl != "\n" else updated_cm).encode("utf-8"))
        if agents_will_merge:
            raw_am = read(am_path)
            nl = "\r\n" if "\r\n" in raw_am else "\n"
            updated_am = raw_am.replace("\r\n", "\n").replace(old_af, new_af, 1)
            am_path.write_bytes((updated_am.replace("\n", nl) if nl != "\n" else updated_am).encode("utf-8"))
        if sync_portable_skills:
            refreshed = 0
            for sk in sorted((src / ".claude" / "skills").glob("factory-*/SKILL.md")):
                dst_sk = root / ".agents" / "skills" / sk.parent.name / "SKILL.md"
                if _no_symlink_under(root, dst_sk):
                    dst_sk.parent.mkdir(parents=True, exist_ok=True)
                    write_lf(dst_sk, _render_portable_skill(read(sk), sk.parent.name))
                    refreshed += 1
            if refreshed:
                lines.append(f"SYNC   .agents/skills/  (refreshed {refreshed} portable factory-* skills)")
        (root / ".factory").mkdir(exist_ok=True)
        shutil.copyfile(src / MANIFEST, root / MANIFEST)
    n = {a: sum(1 for x, _ in plan if x == a) for a in ("ADD", "UPDATE", "KEEP", "CUSTOM", "SAME")}
    layer_txt = " layer=gate" if eff_tier == "gate" else (" layer=core" if eff_tier == "core" else "")
    lines.append(f"UPGRADE={'DONE' if apply else 'PLAN'} from={old.get('version')} to={new.get('version')} add={n['ADD']} "
                 f"update={n['UPDATE']} keep={n['KEEP'] + n['CUSTOM']} same={n['SAME']} gone={len(gone)}"
                 + layer_txt + ("" if apply else "  (dry run: add --apply)"))
    if apply:
        check_step = "bash scripts/gate.sh --check" if eff_tier in ("gate", "core") else "bash scripts/selftest.sh"
        lines.append("next: merge each <file>.new (for Edit-denied paths like .github/workflows/*, write the merged file under "
                     f".tasks/staged/<path>) and delete .new, run `{check_step}` and `python scripts/factory.py doctor`, "
                     "then `git add -A` and `python scripts/factory.py commit-protected \"chore: mandos <version>\" "
                     "[--from .tasks/staged] --files <all staged + .tasks/staged files>`")
        if os.name == "nt":
            lines.append("on Windows, also give git the executable bit for teammates on macOS and Linux: `git update-index --chmod=+x "
                         ".githooks/pre-commit .githooks/pre-merge-commit .githooks/commit-msg scripts/*.sh`")
    return "\n".join(lines), 0


def _resolve_kit_source(target_root, src_arg=None, ref=None, repo_url=None):
    """Locate a Mandos `kit/` folder: explicit path (`<mandos>` or `<mandos>/kit`), `MANDOS_KIT_DIR`, this script's own
    external kit bundle (`mandos` CLI package), or a shallow temporary `git clone` from GitHub.
    Returns `(kit_path, temp_dir_to_cleanup, error_message)`."""
    import shutil
    if src_arg:
        p = Path(src_arg).resolve()
        if not (p / MANIFEST).is_file() and (p / "kit" / MANIFEST).is_file():
            p = p / "kit"
        return p, None, None
    env_kit = (os.environ.get("MANDOS_KIT_DIR") or "").strip()
    if env_kit:
        p = Path(env_kit).resolve()
        if not (p / MANIFEST).is_file() and (p / "kit" / MANIFEST).is_file():
            p = p / "kit"
        return p, None, None
    self_kit = Path(__file__).resolve().parent.parent
    try:
        same_repo = target_root is not None and self_kit.resolve() == Path(target_root).resolve()
    except OSError:
        same_repo = False
    if not same_repo and (self_kit / MANIFEST).is_file():
        return self_kit, None, None
    cfg_url = str(factory_cfg(target_root).get("kit_repo") or "").strip() if target_root else ""
    url = (repo_url or os.environ.get("MANDOS_REPO_URL") or cfg_url or "https://github.com/MohsenMaaleki/mandos.git").strip()
    td = tempfile.mkdtemp(prefix="mandos-kit-")
    clone_cmd = ["git", "clone", "--depth", "1", "--quiet"]
    if ref:
        clone_cmd += ["--branch", ref]
    clone_cmd += [url, td]
    rc, out = run(clone_cmd, timeout=90)
    if rc != 0:
        shutil.rmtree(td, ignore_errors=True)
        detail = (out or "").strip().splitlines()[-1] if (out or "").strip() else "git clone failed"
        return None, None, (f"could not fetch {url} ({detail}; if offline or inside a sandbox, re-run outside the sandbox "
                            "or pass a local path: `python scripts/factory.py upgrade <path-to-mandos> --apply`)")
    kp = Path(td) / "kit" if (Path(td) / "kit" / MANIFEST).is_file() else Path(td)
    if not (kp / MANIFEST).is_file():
        shutil.rmtree(td, ignore_errors=True)
        return None, None, f"fetched {url}, but kit/.factory/kit.json was not found"
    return kp, td, None


def _detect_stack(repo_root):
    """Auto-detect project stack, Docker box template, and sensible initial `gate*.cmd` lines for `init_cmd`."""
    pkg = load_json(repo_root / "package.json")
    app_js = load_json(repo_root / "app.json")
    has_py = (repo_root / "pyproject.toml").is_file() or (repo_root / "requirements.txt").is_file()
    gl = "gitleaks protect --staged --redact --no-banner"
    if isinstance(pkg, dict):
        deps = {}
        for k in ("dependencies", "devDependencies"):
            if isinstance(pkg.get(k), dict):
                deps.update(pkg[k])
        expo_cfg = app_js.get("expo") if isinstance(app_js, dict) and isinstance(app_js.get("expo"), dict) else {}
        is_expo = "expo" in deps or bool(expo_cfg)
        android_pkg = str((expo_cfg.get("android") or {}).get("package") or "").strip() if isinstance(expo_cfg.get("android"), dict) else ""
        pm = "pnpm" if (repo_root / "pnpm-lock.yaml").is_file() else ("yarn" if (repo_root / "yarn.lock").is_file() else "npm")
        run_s = "pnpm" if pm == "pnpm" else ("yarn" if pm == "yarn" else "npm run")
        scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
        steps = [gl]
        for sname in ("format:check", "lint", "typecheck"):
            if sname in scripts:
                steps.append(f"{run_s} {sname}")
        if "typecheck" not in scripts and ((repo_root / "tsconfig.json").is_file() or "typescript" in deps):
            steps.append("pnpm exec tsc --noEmit" if pm == "pnpm" else "npx tsc --noEmit")
        if "test" in scripts:
            ts_val = str(scripts.get("test") or "")
            if "jest" in ts_val:
                steps.append(f"{pm} test -- --watchAll=false --verbose --maxWorkers=4")
            elif "vitest" in ts_val:
                steps.append(f"{pm} test -- --run --reporter=verbose")
            else:
                steps.append(f"{pm} test")
        audit = ("pnpm audit --prod --audit-level=high" if pm == "pnpm"
                 else "yarn npm audit --environment production --severity high" if pm == "yarn"
                 else "npm audit --omit=dev --audit-level=high")
        full = 'semgrep scan --config p/default --config p/react --error --metrics=off --baseline-commit "$GATE_BASE" .'
        if is_expo:
            full += " && npx expo export --platform android --output-dir .tasks/expo-export"
        return {"stack": "expo" if is_expo else "node", "box": "node", "android_package": android_pkg,
                "gate_cmd": " && ".join(steps), "deps_cmd": audit, "full_cmd": full}
    if has_py:
        py_txt = read(repo_root / "pyproject.toml") if (repo_root / "pyproject.toml").is_file() else ""
        req_txt = "\n".join(read(p) for p in repo_root.glob("requirements*.txt") if p.is_file())
        both = (py_txt + "\n" + req_txt).lower()
        steps = [gl]
        if "ruff" in both or (repo_root / "ruff.toml").is_file():
            steps.append("ruff check .")
        if "mypy" in both or (repo_root / "mypy.ini").is_file():
            steps.append("mypy .")
        steps.append("pytest -v")
        audit = "pip-audit -r requirements.txt --strict" if (repo_root / "requirements.txt").is_file() else "pip-audit --strict"
        full = 'semgrep scan --config p/default --config p/python --error --metrics=off --baseline-commit "$GATE_BASE" . && pytest -v'
        return {"stack": "python", "box": "python", "android_package": "",
                "gate_cmd": " && ".join(steps), "deps_cmd": audit, "full_cmd": full}
    if (repo_root / "Cargo.toml").is_file():
        return {"stack": "rust", "box": None, "android_package": "",
                "gate_cmd": f"{gl} && cargo clippy --all-targets -- -D warnings && cargo test",
                "deps_cmd": "cargo audit",
                "full_cmd": 'semgrep scan --config p/default --error --metrics=off --baseline-commit "$GATE_BASE" . && cargo test'}
    if (repo_root / "go.mod").is_file():
        return {"stack": "go", "box": None, "android_package": "",
                "gate_cmd": f"{gl} && go vet ./... && go test -v ./...",
                "deps_cmd": "govulncheck ./...",
                "full_cmd": 'semgrep scan --config p/default --error --metrics=off --baseline-commit "$GATE_BASE" . && go test -v ./...'}
    return {"stack": "generic", "box": None, "android_package": "",
            "gate_cmd": gl, "deps_cmd": "",
            "full_cmd": 'semgrep scan --config p/default --error --metrics=off --baseline-commit "$GATE_BASE" .'}


def _replace_cmd_line(cmd_path, new_line):
    """Replace the active command line at the bottom of a freshly copied `scripts/gate*.cmd` while keeping its comment header."""
    if not cmd_path.is_file():
        write_lf(cmd_path, (new_line or "# add your check command here") + "\n")
        return
    comments = [l for l in read(cmd_path).splitlines() if l.lstrip().startswith("#")]
    body = comments + ([new_line] if new_line else ["# (no command configured yet)"])
    write_lf(cmd_path, "\n".join(body) + "\n")


def upgrade_cmd(root, argv):
    """CLI wrapper for `upgrade`: accepts an explicit `<kit-path>` OR auto-resolves via `MANDOS_KIT_DIR` / bundled CLI / GitHub."""
    import shutil
    val_opts = {"--harness", "--tier", "--ref", "--repo"}
    src_arg = next((a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and argv[i - 1] not in val_opts), None)
    uh = opt(argv, "--harness")
    if uh:
        uh = HARNESS_ALIASES.get(uh.strip().lower(), uh.strip().lower())
    tier_opt = opt(argv, "--tier")
    gate_only = "--gate-only" in argv
    core_only = "--core-only" in argv or (bool(uh) and uh != "claude" and not gate_only and not tier_opt)
    kit_src, td, err = _resolve_kit_source(root, src_arg, ref=opt(argv, "--ref"), repo_url=opt(argv, "--repo"))
    if err:
        return f"UPGRADE=ERROR {err}", 3
    try:
        return upgrade(root, kit_src, "--apply" in argv, core_only=core_only, gate_only=gate_only, tier=tier_opt)
    finally:
        if td:
            shutil.rmtree(td, ignore_errors=True)


def init_cmd(cwd, argv):
    """One-command setup (`mandos init` / `factory.py init`) for any git repo and any harness (`claude`, `agy`, `gemini`,
    `codex`, `opencode`, `cursor`, `generic`, or `all`). Auto-detects stack & agent, writes `.factory.json`, copies kit
    files, wires `.githooks`, syncs `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` / `.agents/skills/` / hooks, and prints the
    human trust sign-off command."""
    import shutil
    rc_g, top = git(cwd, "rev-parse", "--show-toplevel")
    if rc_g != 0 or not top.strip():
        return "INIT=ERROR not inside a git repository (run `git init` first)", 3
    repo_root = Path(top.strip()).resolve()
    val_opts = {"--harness", "--tier", "--box-mode", "--preset", "--ref", "--repo"}
    src_arg = next((a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and argv[i - 1] not in val_opts), None)
    raw_h = (opt(argv, "--harness") or "auto").strip().lower()
    if raw_h not in ("auto", "all"):
        raw_h = HARNESS_ALIASES.get(raw_h, raw_h)
        if raw_h not in HARNESSES:
            return f"INIT=ERROR unknown --harness '{raw_h}' (choose auto, all, {', '.join(HARNESSES)})", 2
    tier_raw = opt(argv, "--tier")
    tier_opt = None
    if tier_raw is not None:
        tier_opt = normalize_tier(tier_raw)
        if not tier_opt:
            return f"INIT=ERROR unknown --tier '{tier_raw}' (choose gate, core, or full)", 2
    bm_opt = opt(argv, "--box-mode")
    if bm_opt is not None:
        bm_opt = bm_opt.strip().lower()
        if bm_opt not in BOX_MODES:
            return f"INIT=ERROR unknown --box-mode '{bm_opt}' (choose ship, strict, or off)", 2
    preset = (opt(argv, "--preset") or "balanced").strip().lower()
    if preset not in ROLE_TIERS:
        return f"INIT=ERROR unknown --preset '{preset}' (choose balanced, quality, or economy)", 2

    kit_src, td, err = _resolve_kit_source(repo_root, src_arg, ref=opt(argv, "--ref"), repo_url=opt(argv, "--repo"))
    if err:
        return f"INIT=ERROR {err}", 3
    try:
        st = _detect_stack(repo_root)
        gate_only = "--gate-only" in argv or tier_opt == "gate"
        core_flag = "--core-only" in argv or tier_opt == "core"
        has_claude_repo = (repo_root / ".claude").is_dir() or (repo_root / "CLAUDE.md").is_file()
        other_detected = next((
            x for x, cond in (
                ("agy", (repo_root / ".agents").is_dir() or bool(shutil.which("agy"))),
                ("gemini", (repo_root / ".gemini").is_dir() or (repo_root / "GEMINI.md").is_file() or bool(shutil.which("gemini"))),
                ("codex", (repo_root / ".codex").is_dir() or bool(shutil.which("codex"))),
                ("opencode", (repo_root / ".opencode").is_dir() or bool(shutil.which("opencode"))),
                ("cursor", (repo_root / ".cursor").is_dir() or (repo_root / ".cursorrules").is_file()),
            ) if cond
        ), None)
        if raw_h == "all":
            primary, also_adapter = "claude", "agy"
            eff_tier = tier_opt or ("gate" if gate_only else "core" if core_flag else "full")
            want_hooks, want_gemini_md = True, True
        elif raw_h == "auto":
            if has_claude_repo or bool(shutil.which("claude")):
                primary, also_adapter = "claude", other_detected
                eff_tier = tier_opt or ("gate" if gate_only else "core" if core_flag else "full")
            else:
                primary = other_detected or "generic"
                also_adapter = primary
                eff_tier = tier_opt or ("gate" if gate_only else "core")
            want_hooks = (also_adapter == "agy") or ("--hooks" in argv)
            want_gemini_md = (also_adapter == "gemini" or primary == "gemini")
        else:
            primary = raw_h
            if primary == "claude":
                also_adapter = "agy" if (repo_root / ".agents").is_dir() else None
                eff_tier = tier_opt or ("gate" if gate_only else "core" if core_flag else "full")
                want_hooks, want_gemini_md = ("--hooks" in argv), False
            else:
                also_adapter = primary
                if has_claude_repo and not gate_only and not core_flag and not tier_opt:
                    eff_tier = "full"
                else:
                    eff_tier = tier_opt or ("gate" if gate_only else "core")
                want_hooks = (primary == "agy") or ("--hooks" in argv)
                want_gemini_md = (primary == "gemini")

        had_gate_cmd = (repo_root / "scripts" / "gate.cmd").is_file()
        fjp = repo_root / ".factory.json"
        cfg = load_json(fjp) if fjp.is_file() else {}
        if not isinstance(cfg, dict):
            return "INIT=ERROR existing .factory.json is not valid JSON", 2
        bmode = bm_opt or str(cfg.get("box_mode") or ("ship" if st["box"] else "off")).strip().lower()
        if primary != "claude" or "harness" in cfg:
            cfg["harness"] = primary
        if bmode != "off" and st["box"] and "box" not in cfg:
            cfg["box"] = st["box"]
        if bmode == "off" and not st["box"]:
            cfg.pop("box", None)
        cfg["box_mode"] = bmode
        cfg.setdefault("models_preset", preset)
        if opt(argv, "--preset"):
            cfg["models_preset"] = preset
        cfg.setdefault("gate_attempts", 3)
        if st["android_package"] and "android_package" not in cfg:
            cfg["android_package"] = st["android_package"]
        write_lf(fjp, json.dumps(cfg, indent=2) + "\n")

        up_msg, up_rc = upgrade(repo_root, kit_src, apply=True, tier=eff_tier)
        if up_rc != 0:
            return up_msg, up_rc

        if not had_gate_cmd:
            _replace_cmd_line(repo_root / "scripts" / "gate.cmd", st["gate_cmd"])
            _replace_cmd_line(repo_root / "scripts" / "gate.deps.cmd", st["deps_cmd"])
            _replace_cmd_line(repo_root / "scripts" / "gate.full.cmd", st["full_cmd"])

        wrote_docs = []
        if eff_tier == "full":
            cf_tpl = repo_root / "CLAUDE.factory.md"
            cm_dest = repo_root / "CLAUDE.md"
            if cf_tpl.is_file():
                cf_txt = read(cf_tpl).strip()
                cur_cm = read(cm_dest) if cm_dest.is_file() else ""
                if cf_txt and cf_txt not in cur_cm.replace("\r\n", "\n"):
                    sep = "\n\n" if cur_cm.strip() else ""
                    write_lf(cm_dest, cur_cm.replace("\r\n", "\n").rstrip("\n") + sep + cf_txt + "\n")
                    wrote_docs.append("CLAUDE.md")
            sf_tpl = load_json(repo_root / ".claude" / "settings.factory.json")
            sp_dest = repo_root / ".claude" / "settings.json"
            if isinstance(sf_tpl, dict):
                tpl_clean = {k: v for k, v in sf_tpl.items() if k != "$comment"}
                cur_sp = load_json(sp_dest) if sp_dest.is_file() else {}
                merged_sp = merge_settings_dict(cur_sp if isinstance(cur_sp, dict) else {}, tpl_clean)
                write_lf(sp_dest, json.dumps(merged_sp, indent=2) + "\n")
                wrote_docs.append(".claude/settings.json")

        if eff_tier != "gate" and also_adapter:
            ad_msg, ad_rc = adapter_cmd(repo_root, also_adapter, write=True, hooks=want_hooks)
            if ad_rc == 0:
                wrote_docs.append("AGENTS.md + .agents/skills/" + (" + .agents/hooks.json" if want_hooks else ""))
            if want_gemini_md:
                gm_dest = repo_root / "GEMINI.md"
                cur_gm = read(gm_dest) if gm_dest.is_file() else ""
                if "AGENTS.md" not in cur_gm:
                    prefix = "@AGENTS.md\n" + ("\n" if cur_gm.strip() else "")
                    write_lf(gm_dest, prefix + cur_gm.replace("\r\n", "\n").lstrip("\n"))
                    wrote_docs.append("GEMINI.md (@AGENTS.md)")

        cur_hp = git(repo_root, "config", "--get", "core.hooksPath")[1].strip()
        if not (repo_root / ".husky").is_dir() and not hooks_path_ok(repo_root, cur_hp):
            git(repo_root, "config", "core.hooksPath", ".githooks")

        ver = str((load_json(repo_root / MANIFEST) or {}).get("version") or "?")
        notes = [
            f"Mandos v{ver} initialized in {norm(repo_root)} (stack={st['stack']}, harness={primary}, tier={eff_tier}, box_mode={bmode})",
            "  configured: .factory.json, .githooks" + (", " + ", ".join(wrote_docs) if wrote_docs else ""),
            "  next steps:",
            "    1. python scripts/factory.py trust            # review command & instruction files",
            "    2. python scripts/factory.py trust --accept   # sign local approval",
        ]
        if bmode != "off" and cfg.get("box"):
            notes.append("    3. bash scripts/box.sh build && bash scripts/box.sh install")
        notes.append(f"INIT=OK version={ver} stack={st['stack']} harness={primary} tier={eff_tier} box_mode={bmode}")
        return "\n".join(notes), 0
    finally:
        if td:
            shutil.rmtree(td, ignore_errors=True)


# ------------------------------------------------------------------ parallel builders: take a worktree's change

def take(root, tid, wt):
    """Bring a worktree builder's gate-passed change into this checkout (staged, not committed), then remove the worktree."""
    wt = Path(wt).resolve()
    if not (wt / ".git").exists() or wt == root.resolve():
        return f"TAKE=ERROR {norm(wt)} is not a separate git worktree", 3
    cw, cr = git(wt, "rev-parse", "--git-common-dir")[1].strip(), git(root, "rev-parse", "--git-common-dir")[1].strip()
    if not cw or (wt / cw).resolve() != (root / cr).resolve():
        return "TAKE=ERROR that worktree belongs to another repository", 3
    signed = gate_stamp(wt)
    if not signed or current_tree(wt) != signed[0] or signed[1] != tid:
        return f"TAKE=ERROR {tid}: no gate stamp for the worktree's current files (its builder must pass the gate there)", 3
    bad = owns_violations(wt, tid)
    if bad:
        return f"TAKE=ERROR {tid}: changes outside Owns: {', '.join(bad[:8])}", 3
    if git(root, "status", "--porcelain", "--untracked-files=no")[1].strip():
        return "TAKE=ERROR this checkout has uncommitted changes: commit or restore them first", 3
    branch = git(wt, "rev-parse", "--abbrev-ref", "HEAD")[1].strip()
    git(wt, "add", "-A")
    r = subprocess.run(["git", "diff", "--cached", "--binary", "HEAD"], cwd=str(wt), capture_output=True, timeout=120)
    patch = r.stdout
    if r.returncode != 0 or not patch.strip():
        return f"TAKE=ERROR {tid}: nothing to take from {norm(wt)}", 3
    a = subprocess.run(["git", "apply", "--3way", "--index", "-"], cwd=str(root), input=patch, capture_output=True, timeout=120)
    if a.returncode != 0:
        git(root, "reset", "-q", "--hard", "HEAD")  # the checkout was clean before: back to it
        why = (a.stdout + a.stderr).decode("utf-8", "replace").strip().splitlines()[-3:]
        log_telemetry(root, "take", task=tid, outcome="conflict")
        return f"TAKE=CONFLICT {tid}: the change doesn't apply on this branch ({' | '.join(why)}); rebuild it here, sequentially", 1
    notes = wt / ".tasks" / f"{tid}.notes.md"
    if notes.is_file():
        write_lf(root / ".tasks" / f"{tid}.notes.md", read(notes))
    red = wt / ".tasks" / f"{tid}.red"
    if red.is_file():  # the signed lines of its fail-first run: the gate here asks for them
        with open(root / ".tasks" / f"{tid}.red", "a", encoding="utf-8", newline="\n") as h:
            h.write(read(red))
    n = len([l for l in git(root, "diff", "--cached", "--name-only")[1].splitlines() if l.strip()])
    git(root, "worktree", "remove", "--force", "--force", str(wt))
    if branch.startswith("worktree-"):
        git(root, "branch", "-D", branch)
    if effective_box_mode(factory_cfg(root)) in ("strict", "ship") and (root / "scripts" / "box.sh").is_file():
        run(["bash", "scripts/box.sh", "gc"], cwd=root, timeout=120)  # the worktree's box volumes go with it
    log_telemetry(root, "take", task=tid, outcome="ok", files=n)
    return f"TAKE=OK task={tid} files={n} (staged here; now run `bash scripts/gate.sh {tid}`, then commit)", 0


# ------------------------------------------------------------------ review pack (what the reviewer reads first)

RISK_RE = re.compile(r"(?i)auth|login|session|token|crypt|secret|passw|payment|billing|admin|permission|role|acl|webhook|"
                     r"upload|migrat|sql|query|exec|shell|deserial|cors|csrf|middleware|route|server|firebase|convex|rules")
TEST_FILE_RE = re.compile(r"(?i)(^|/)(tests?|__tests__|spec)/|[._-](test|spec)\.\w+$|(^|/)test_\w+\.py$")
TEST_NAME_RE = re.compile(r"""^\+\s*(?:(?:it|test|describe)\s*\(\s*['"`](?P<js>[^'"`]+)|(?:async\s+)?def\s+(?P<py>test\w+)|"""
                          r"""fn\s+(?P<rs>test\w*)|func\s+(?P<go>Test\w+)|(?:public\s+)?void\s+(?P<java>\w+)\s*\(\s*\)\s*(?:throws|\{))""")
MANIFEST_FILES = re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|pyproject\.toml|Cargo\.toml|go\.mod|pubspec\.yaml|"
                            r"build\.gradle(\.kts)?|pom\.xml|[^/]+\.csproj|Gemfile|composer\.json)$")
SYM_DEF_RE = re.compile(
    r"(?:^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s*\*?|class|interface|type|enum)\s+([A-Za-z_]\w{2,})\b"
    r"|^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_]\w{2,})\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_]\w*)\s*=>"
    r"|^\s*export\s+(?:const|let|var)\s+([A-Za-z_]\w{2,})\b"
    r"|^\s*(?:(?:public|private|protected|static|readonly|override|virtual|abstract|async)\s+)+([A-Za-z_]\w{2,})\s*[<(]"
    r"|^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:fn|struct|enum|trait|type)\s+([A-Za-z_]\w{2,})\b"
    r"|^\s*(?:async\s+)?def\s+([A-Za-z_]\w{2,})\b"
    r"|^\s*func\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w{2,})\b)"
)
_NOISE_SYMS = {
    "main", "init", "__init__", "setup", "teardown", "run", "get", "set", "new", "default",
    "render", "App", "Props", "State", "Config", "Error", "Result", "Options", "Context",
    "if", "for", "while", "switch", "catch", "return", "throw", "typeof", "delete", "await", "yield", "super", "constructor",
}


def _untouched_callers(root, patch, changed_paths):
    """Find untouched repo files referencing function/class/type symbols modified in non-test, non-doc diff hunks."""
    sig_syms, ctx_syms, fname = {}, {}, ""
    for line in (patch or "").splitlines():
        if line.startswith("+++ "):
            fname = line[6:] if line.startswith("+++ b/") else line[4:]
            continue
        if not fname or fname == "/dev/null" or TEST_FILE_RE.search(fname) \
                or fname.endswith((".md", ".txt", ".json", ".lock", ".yml", ".yaml")) or "/docs/" in "/" + fname:
            continue
        if line.startswith("@@ "):
            parts = line.split("@@", 2)
            ctx = parts[2].strip() if len(parts) > 2 else ""
            m = SYM_DEF_RE.search(ctx) if ctx else None
            if m:
                sym = next((g for g in m.groups() if g), "")
                if sym and sym not in _NOISE_SYMS and not sym.lower().startswith("test"):
                    ctx_syms.setdefault(sym, fname)
        elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            m = SYM_DEF_RE.search(line[1:])
            if m:
                sym = next((g for g in m.groups() if g), "")
                if sym and sym not in _NOISE_SYMS and not sym.lower().startswith("test"):
                    sig_syms.setdefault(sym, fname)
    ordered = list(sig_syms.items()) + [(k, v) for k, v in ctx_syms.items() if k not in sig_syms]
    picked = dict(ordered[:12])
    if not picked:
        return []
    pat = "|".join(re.escape(s) for s in picked)
    try:
        r = subprocess.run(["git", "grep", "-n", "-w", "-I", "-E", pat], cwd=str(root), capture_output=True, timeout=5)
        if r.returncode != 0:
            return []
        out_txt = r.stdout.decode("utf-8", "replace")
    except Exception:
        return []
    sym_rxs = [(s, re.compile(r"\b" + re.escape(s) + r"\b")) for s in picked]
    prod_by_sym, test_by_sym = {}, {}
    for gl in out_txt.splitlines()[:800]:
        parts = gl.split(":", 2)
        if len(parts) < 3:
            continue
        gp, glno, gtxt = parts[0], parts[1], parts[2]
        if gp in changed_paths or gp.startswith((".tasks/", "docs/")) or gp.endswith((".md", ".lock", ".min.js", ".bundle.js")):
            continue
        bucket = test_by_sym if TEST_FILE_RE.search(gp) else prod_by_sym
        for s, rx in sym_rxs:
            if rx.search(gtxt):
                locs = bucket.setdefault(s, [])
                ref = f"`{gp}:{glno}`"
                if ref not in locs and len(locs) < 5:
                    locs.append(ref)
    lines = []
    for s, src in picked.items():
        locs = (prod_by_sym.get(s) or []) + [x for x in (test_by_sym.get(s) or []) if x not in (prod_by_sym.get(s) or [])]
        if locs:
            more = " ..." if len(locs) > 4 else ""
            lines.append(f"- `{s}` (changed in `{src}`): {', '.join(locs[:4])}{more}")
        if len(lines) >= 15:
            break
    return lines


def review_pack(root, name, base=None, force=False):
    if not NAME_OK.match(name or ""):  # the name becomes .tasks/<name>.pack.md
        return "REVIEW=ERROR usage: review-pack <ID|feature> [--base <sha>] [--force] (a name of letters, digits, . _ - only: no path)", 2
    if base is not None and (not str(base).strip() or str(base).startswith("-")):
        return "REVIEW=ERROR --base must be a commit or branch ref, not an option", 2
    _sync_disk_reviews(root, name)
    cap, rounds = cfg_int(root, "max_review_rounds", 2), review_rounds(root, name)
    if cap and rounds >= cap and not force:
        return (f"REVIEW=CAP_REACHED name={name} rounds={rounds} cap={cap}: {rounds} review rounds asked for changes, so no "
                f"further round starts. Escalate to the human: what is still open goes to `decisions add` (a choice to make) "
                f"or `findings add` (a defect to fix or accept). Only on their word: review-pack {name} --force"), 1
    task = (root / ".tasks" / f"{name}.md") if (not base and is_task_id(root, name)) else None
    rng = [base] if base else ["HEAD"]  # task mode: the uncommitted change; feature mode: base..working tree
    rc, numstat = git(root, "diff", "--numstat", *rng)
    rc2, status_out = git(root, "diff", "--name-status", *rng)
    added = {l.split("\t")[-1] for l in status_out.splitlines() if l.startswith("A")}
    rows = []
    for line in numstat.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        ins, dels, path = parts[0], parts[1], parts[-1]
        churn = (int(ins) if ins.isdigit() else 0) + (int(dels) if dels.isdigit() else 0)
        why, score = [], 0
        if RISK_RE.search(path):
            score += 3
            why.append("sensitive path")
        if path in added:
            score += 1
            why.append("new file")
        score += min(3, churn // 50)
        if TEST_FILE_RE.search(path):
            score -= 2
            why.append("test")
        if path.endswith((".md", ".txt")) or "/docs/" in "/" + path:
            score -= 3
        if MANIFEST_FILES.search(path):
            score += 2
            why.append("dependencies")
        rows.append((score, path, f"+{ins}/-{dels}", ", ".join(why) or "-"))
    rows.sort(key=lambda r: (-r[0], r[1]))
    _, patch = git_long(root, "diff", "-U0", "--no-color", *rng)
    tests, deps, fname = [], [], ""
    checks, hits, newno = load_checks(root), {}, 0
    for line in patch.splitlines():
        if line.startswith("+++ "):
            fname = line[6:] if line.startswith("+++ b/") else line[4:]
            continue
        hunk = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", line)
        if hunk:
            newno = int(hunk.group(1)) - 1
            continue
        if line.startswith("+"):
            newno += 1
            for c in checks:
                if (c["paths"] is None or c["paths"].search(fname)) and c["trigger"].search(line[1:501]):
                    hits.setdefault(c["id"], []).append(f"{fname}:{newno}")
        m = TEST_NAME_RE.match(line)
        if m and line.startswith("+") and (TEST_FILE_RE.search(fname) or m.group("py") or m.group("go")):
            tests.append(f"{fname}: {next(g for g in m.groups() if g)}")
        if MANIFEST_FILES.search(fname) and line.startswith("+") and not line.startswith("+++") and re.search(r"[\w@/.-]+\W+[\^~=><]*\d", line):
            deps.append(f"{fname}: {line[1:].strip()[:100]}")
    tree = current_tree(root)  # the code this pack shows: a verdict on it is bound to this tree, not to later edits
    hdr = [f"# Review pack: {name}   diff: {' '.join(rng)}"]
    if tree:
        hdr.append(f"Tree: {tree}")
    if force and cap and rounds >= cap:
        hdr.append(f"Forced-after-round: {rounds}")
    out = hdr + [""]
    if task and task.is_file():
        out += ["## Contract (task file)", "```", read(task).strip()[:3000], "```", ""]
    out += ["## Changed files, riskiest first", "| risk | file | +/- | why |", "|---|---|---|---|"]
    out += [f"| {s} | `{p}` | {c} | {w} |" for s, p, c, w in rows[:60]] + ([f"| | ... {len(rows) - 60} more | | |"] if len(rows) > 60 else [])
    out += ["", "## Tests added or changed"] + ([f"- {t}" for t in tests[:60]] or ["- none found (check that every acceptance point has one)"])
    out += ["", "## New or changed dependency lines"] + ([f"- {d}" for d in deps[:30]] or ["- none"])
    if task and task.is_file():
        bad = owns_violations(root, name)
        out += ["", "## Outside Owns"] + ([f"- {b}" for b in bad] or ["- none"])
    try:
        _, inv = gate_items(root, name, "task" if task else "full")
    except Exception:
        inv = []
    if inv:
        out += ["", "## Fail-first proof (from the gate's signed records; you can't open them, this is what they say)"]
        for it in inv:
            if it["form"] == "model":
                continue
            seen = red_seen(root, it["spec"], it["id"], it["test"], tid=name if task else None)
            out.append(f"- {it['id']} `{it['test']}`: " + (f"seen failing with the protection removed, {seen}" if seen else
                                                           "NOT seen failing: nothing proves this test can fail"))
    callers = _untouched_callers(root, patch, {p for _, p, _, _ in rows})
    out += ["", "## Untouched callers of changed symbols (blast radius)"] + (callers or ["- none found"])
    out += ["", "## Checklist (the repo's checks this diff triggers; answer each one in your file)"]
    out += [f"- {c['id']}{' [observe]' if c.get('mode') == 'observe' else ''} {c['check']} (matched: {', '.join(hits[c['id']][:4])}{' ...' if len(hits[c['id']]) > 4 else ''}; from: {c['source']})"
            for c in checks if c["id"] in hits] or ["none"]
    if hits:
        try:
            with open(root / CHECKS_LOG, "a", encoding="utf-8", newline="\n") as h:
                h.write("".join(f"{time.strftime('%Y-%m-%d')} {cid} {name}\n" for cid in hits))
        except OSError:
            pass
    rv = "REVIEW.md (this repo's rules)" if (root / "REVIEW.md").is_file() else "no REVIEW.md in this repo"
    out += ["", "## Read next", f"- {rv}", f"- the diff hunks in the order above: `git diff {' '.join(rng)} -- <file>`"]
    dest = root / ".tasks" / f"{name}.pack.md"
    write_lf(dest, "\n".join(out) + "\n")
    top = ", ".join(p for _, p, _, _ in rows[:3])
    return f"PACK=OK file=.tasks/{name}.pack.md files={len(rows)} tests={len(tests)} deps={len(deps)} checks={len(hits)} top={top or '-'}", 0


# ------------------------------------------------------------------ security track: findings list, vetted review skills

FINDINGS = ".factory/findings.md"
FINDINGS_HEAD = ("# Findings (leader-owned). Ship waits while any `- [ ]` item is open.\n"
                 "# - [ ] F<n> <date> <sev> <where> - <what> | source: <semgrep|audit|review|device> | fix: <task or plan>\n"
                 "# - [x] F<n> ... fixed in <sha>       - [~] F<n> ... accepted by <human>, <date>: <why>\n")
SEC_PLUGIN = "secskills-core"
SEC_SKILLS = ["reviewing-code-changes", "auditing-code-for-vulnerabilities", "auditing-supply-chain", "reviewing-cryptography", "securing-ai-systems"]
SKILLS_LOCK = ".factory/skills.json"


def first_cmd(p):
    return next((l.strip() for l in read(p).splitlines() if l.strip() and not l.strip().startswith("#")), "") if Path(p).is_file() else ""


def open_findings(root):
    p = root / FINDINGS
    return re.findall(r"^\s*[-*]\s*\[ \]\s*(.*)$", read(p), re.M) if p.is_file() else []


def findings(root, add=None):
    """List (and with `add`, append) findings. Only the human turns `[ ]` into `[~]` (accepted); a fix makes it `[x]`."""
    p = root / FINDINGS
    text = read(p) if p.is_file() else FINDINGS_HEAD
    if add:
        ids = [int(x) for x in re.findall(r"^\s*[-*]\s*\[[ x~]\]\s*F(\d+)", text, re.M)]
        text = text.rstrip("\n") + f"\n- [ ] F{(max(ids) + 1) if ids else 1} {time.strftime('%Y-%m-%d')} {add.strip()}\n"
        write_lf(p, text)
    rows = re.findall(r"^\s*[-*]\s*\[([ x~])\]\s*(.*)$", text, re.M)
    opn = [r[1] for r in rows if r[0] == " "]
    acc, fixed = sum(1 for r in rows if r[0] == "~"), sum(1 for r in rows if r[0] == "x")
    lines = [f"- [ ] {o}" for o in opn[:20]]
    lines.append(f"FINDINGS={len(opn)} open accepted={acc} fixed={fixed} file={FINDINGS}"
                 + (" (ship is blocked until each open item is fixed or accepted by the human)" if opn else ""))
    return "\n".join(lines), 0


def sec_plugin_dirs():
    cache = claude_home() / "plugins" / "cache"
    dirs = [d for d in cache.glob(f"*/{SEC_PLUGIN}/*") if (d / "skills").is_dir()] if cache.is_dir() else []
    return sorted(dirs, key=lambda d: version_tuple(d.name) or (0,))


def web_runner_note(root):
    """What `scripts/web.sh` (the web-tester's tool) would run on: informational only, never a failure for non-web repos."""
    import importlib.util
    import shutil
    if not (root / "scripts" / "web.sh").is_file():
        return "scripts/web.sh not installed (only web UIs need it)"
    boxed = effective_box_mode(factory_cfg(root)) == "strict"
    how = None
    if importlib.util.find_spec("playwright") is not None:
        how = "Python playwright found"
    elif shutil.which("node"):
        if boxed:
            rc, out = run(["npm", "root", "-g"], timeout=10)
            g = out.strip()
            if rc == 0 and g and (Path(g) / "playwright" / "package.json").is_file():
                how = "Node playwright found globally"
        elif (root / "node_modules" / "playwright").is_dir():
            how = "Node playwright found in node_modules"
    if not how:
        node_hint = "npm i -g playwright" if boxed else "npm i -D playwright"
        return (f"scripts/web.sh present; no Playwright yet (only web UIs need it: pip install playwright && python -m playwright "
                f"install chromium, or {node_hint} && npx playwright install chromium)")
    return f"scripts/web.sh present; {how} (`bash scripts/web.sh check` confirms Chromium launches)"


def optional_ui_skill_dir():
    """Find optional installed `impeccable` UI/UX skill (env override, Claude skills/plugin cache, shared ~/.agents or ~/.gemini)."""
    env_dir = os.environ.get("FACTORY_UI_SKILL_DIR")
    if env_dir:
        p = Path(env_dir)
        return p if (p / "SKILL.md").is_file() else None
    cands = [claude_home() / "skills" / "impeccable", Path.home() / ".agents" / "skills" / "impeccable",
             Path.home() / ".gemini" / "config" / "skills" / "impeccable"]
    cache = claude_home() / "plugins" / "cache"
    if cache.is_dir():
        cands += sorted(cache.glob("*/*impeccable*/*/skills/impeccable")) + sorted(cache.glob("*/*impeccable*/*"))
    return next((c for c in cands if (c / "SKILL.md").is_file()), None)


def skill_hash(d):
    """sha256 over every file of a skill folder (SKILL.md and its references), path-ordered, line endings ignored."""
    import hashlib
    h = hashlib.sha256()
    for f in sorted(p for p in Path(d).rglob("*") if p.is_file()):
        h.update(norm(f.relative_to(d)).encode()); h.update(file_hash(f).encode())
    return h.hexdigest()


def skills_status(root):
    """(state, detail, installed): OK = the installed skills are the ones you vetted; UNVETTED / CHANGED = read them, then `skills --accept`."""
    dirs = sec_plugin_dirs()
    if not dirs:
        return "MISSING", f"{SEC_PLUGIN} is not installed (the security-reviewer preloads its code-review skills)", None
    d = dirs[-1]
    cur = {"plugin": SEC_PLUGIN, "version": d.name, "skills": {s: (skill_hash(d / "skills" / s) if (d / "skills" / s).is_dir() else None) for s in SEC_SKILLS}}
    ui_dir = optional_ui_skill_dir()
    if ui_dir:
        cur["optional"] = {"impeccable": skill_hash(ui_dir)}
    absent = [s for s, h in cur["skills"].items() if h is None]
    if absent:
        return "MISSING", f"{SEC_PLUGIN} {d.name} lacks: {', '.join(absent)}", cur
    lock = load_json(root / SKILLS_LOCK)
    if not lock:
        return "UNVETTED", f"{SEC_PLUGIN} {d.name} installed; read its {len(SEC_SKILLS)} review skills once, then `python scripts/factory.py skills --accept`", cur
    changed = [s for s in SEC_SKILLS if (lock.get("skills") or {}).get(s) != cur["skills"][s]]
    opt_cur, opt_lock = cur.get("optional") or {}, lock.get("optional") or {}
    opt_changed = [k for k, v in opt_cur.items() if opt_lock.get(k) != v]
    if changed or opt_changed or lock.get("version") != d.name:
        what = ", ".join(changed + [f"{k} (UI)" for k in opt_changed]) or "version only"
        return "CHANGED", (f"{SEC_PLUGIN} {lock.get('version')} -> {d.name}; changed since you vetted them: {what}; "
                           "re-read them, then `skills --accept`"), cur
    extra = f" + impeccable UI skill" if opt_cur else ""
    return "OK", f"{SEC_PLUGIN} {d.name}, {len(SEC_SKILLS)} skills{extra} vetted on {lock.get('vetted', '?')}", cur


def commit_lock(root, rel, what):
    """Commit an approval lock on its own, right after the human approved it: no hand-typed FACTORY_UNLOCK commit.
    `--only` leaves every other staged or unstaged change alone; the pre-commit hook lets a lock-only commit through without the gate."""
    if run(["git", "rev-parse", "--git-dir"], root)[0] != 0:
        return ""
    if run(["git", "diff", "--quiet", "HEAD", "--", rel], root)[0] == 0 and run(["git", "ls-files", "--error-unmatch", rel], root)[0] == 0:
        return " (already committed)"
    run(["git", "add", "--", rel], root)
    env = dict(os.environ, FACTORY_UNLOCK="1")
    r = subprocess.run(["git", "commit", "-q", "--only", rel, "-m", f"chore(factory): approve {what}"], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return " (committed)" if r.returncode == 0 else f" (NOT committed: {(r.stdout + r.stderr).strip()[-200:]}; commit {rel} on its own)"


def default_branches(root):
    """The names this repo uses for its main line: the remote's HEAD, init.defaultBranch, main, master."""
    names = {"main", "master"}
    rc, out = git(root, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
    if rc == 0 and out.strip():
        names.add(out.strip().split("/", 1)[-1])
    rc, out = git(root, "config", "--get", "init.defaultBranch")
    if rc == 0 and out.strip():
        names.add(out.strip())
    return names


def branch_cap_block(root, feat=None, stack=False):
    """Why starting a new feature branch is blocked by max_stacked_prs or max_open_reality, or None."""
    cap_p, cap_r = cfg_int(root, "max_stacked_prs", 3), cfg_int(root, "max_open_reality", 15)
    stacked, ro = stacked_features(root), open_reality(root)
    base = main_line(root) or "main"
    target = f"feat/{feat}" if feat else "a new feature branch"
    flag = " --stack --force" if stack else " --force"
    hint = f"branch {feat}{flag}" if feat else f"branch <feature>{flag}"
    if cap_p and len(stacked) >= cap_p:
        return (f"BRANCH=BLOCKED stacked={len(stacked)} cap={cap_p}: {len(stacked)} feature branches are not merged into "
                f"{base} ({', '.join(stacked[:5])}). Ask the human to merge or drop them; start {target} only on their word: {hint}")
    if cap_r and ro >= cap_r:
        return (f"BRANCH=BLOCKED reality={ro} cap={cap_r}: {ro} open items in .tasks/REALITY.md wait for the human. "
                f"Ask them to work through them first; start {target} only on their word: {hint}")
    return None


def branch_cmd(root, argv):
    """`branch <feature> [--stack] [--force]` | `branch --check [<feature>]`: on the main line (or any branch with
    --stack), switch to feat/<feature> (made from here if it doesn't exist), respecting max_stacked_prs and max_open_reality."""
    force = "--force" in argv
    stack = "--stack" in argv
    check = "--check" in argv
    feat = next((a for a in argv if a not in ("--force", "--stack", "--check")), "")
    if check:
        if feat and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,60}", feat):
            return "BRANCH=ERROR usage: branch --check [<feature>] (letters, digits, . _ -)", 2
        if not force:
            blk = branch_cap_block(root, feat or None, stack=stack)
            if blk:
                return blk, 1
        cap_p, cap_r = cfg_int(root, "max_stacked_prs", 3), cfg_int(root, "max_open_reality", 15)
        return (f"BRANCH=OK stacked={len(stacked_features(root))}/{cap_p or 'unlimited'} "
                f"reality={open_reality(root)}/{cap_r or 'unlimited'}"), 0
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,60}", feat):
        return "BRANCH=ERROR usage: branch <feature> [--stack] [--force] (letters, digits, . _ -)", 2
    cur = git(root, "branch", "--show-current")[1].strip()
    if not cur:
        return "BRANCH=ERROR no branch checked out (detached HEAD): `git switch <branch>` first", 2
    name = f"feat/{feat}"
    if cur not in default_branches(root) and not stack:
        return f"BRANCH=OK {cur} (already off the main line)", 0
    if cur == name:
        return f"BRANCH=OK {cur} (already on {name})", 0
    exists = git(root, "rev-parse", "-q", "--verify", f"refs/heads/{name}")[0] == 0
    if not exists and not force:  # a new feature waits while too much already waits for the human
        blk = branch_cap_block(root, feat, stack=stack)
        if blk:
            return blk, 1
    rc, out = git(root, "switch", *([] if exists else ["-c"]), name)
    if rc != 0:
        return f"BRANCH=ERROR could not switch to {name}: {out.strip()[-200:]}", 1
    return f"BRANCH={'SWITCHED' if exists else 'NEW'} {name} from={cur}", 0


LOCK_ONLY_FILES = {".factory/trust.json", ".factory/skills.json", ".tasks/.gate-pass"}


def _no_symlink_under(base, target):
    """True when neither `target` nor any path component between `base` and `target` is a symlink."""
    cur = Path(target)
    base_res = Path(os.path.realpath(str(base)))
    while True:
        if cur.is_symlink():
            return False
        if cur == base or (cur.exists() and Path(os.path.realpath(str(cur))) == base_res):
            return True
        if cur.parent == cur:
            return True
        cur = cur.parent


def commit_protected(root, msg, files, from_dir=None):
    """Commit a change that touches protected files (CI, hooks, settings, .factory.json, gate scripts, box Dockerfiles), after
    the human's one yes/no prompt (an `ask` rule in settings). Optional `--from <dir|file>` (inside the repo, typically
    `.tasks/staged`) copies Edit-denied leader files into place inside the same approved run and rolls them back if the commit
    fails. `--files` must list exactly what is staged, so the prompt the human approves names every file; the gate still runs
    (pre-commit hook) with FACTORY_UNLOCK=1. Leader only: the hook refuses it for agents."""
    if not msg or not msg.strip():
        return "COMMIT=ERROR give a commit message: commit-protected \"<type(scope): subject>\" [--from .tasks/staged] --files a,b", 2
    raw_items = [files] if isinstance(files, str) else list(files or [])
    want = sorted({re.sub(r"^(?:\./)+", "", norm(f).strip()) for item in raw_items for f in str(item).split(",") if f.strip()})
    if len(raw_items) == 1 and re.search(r"\s", str(raw_items[0])) and not any(" " in f and (root / f).exists() for f in want):
        want = sorted({re.sub(r"^(?:\./)+", "", norm(f).strip()) for f in re.split(r"[\s,]+", str(raw_items[0])) if f.strip()})
    backups, consumed = [], []
    if from_dir:
        if not want:
            return "COMMIT=ERROR --from requires --files naming every destination path", 2
        fp = (root / from_dir) if not os.path.isabs(from_dir) else Path(from_dir)
        root_real = Path(os.path.realpath(str(root)))
        if fp.is_symlink() or not fp.exists():
            return f"COMMIT=ERROR --from '{from_dir}' does not exist or is a symlink", 2
        fp_real = Path(os.path.realpath(str(fp)))
        if root_real not in (fp_real, *fp_real.parents) or not _no_symlink_under(root, fp):
            return f"COMMIT=ERROR --from '{from_dir}' must stay inside this repository with no symlinks", 2
        if fp.is_file():
            if len(want) != 1:
                return f"COMMIT=ERROR --from '{from_dir}' is a single file, expected 1 --files entry (got {len(want)})", 2
            cand_pairs = [(want[0], fp)]
        else:
            found_files = []
            for dp, dns, fns in os.walk(fp):
                for dname in dns:
                    if (Path(dp) / dname).is_symlink():
                        return f"COMMIT=ERROR --from '{from_dir}' contains a symlink directory '{dname}'", 2
                for fname in fns:
                    sp_f = Path(dp) / fname
                    if sp_f.is_symlink():
                        return f"COMMIT=ERROR --from '{from_dir}' contains a symlink '{fname}'", 2
                    found_files.append(norm(sp_f.relative_to(fp)))
            if not found_files:
                return f"COMMIT=ERROR --from '{from_dir}' contains no files", 2
            if len(found_files) == 1 and len(want) == 1 and found_files[0] == Path(want[0]).name and found_files[0] != want[0]:
                cand_pairs = [(want[0], fp / found_files[0])]
            else:
                unlisted = sorted(rf for rf in found_files if rf not in want)
                if unlisted:
                    return (f"COMMIT=ERROR --from '{from_dir}' contains file(s) not listed in --files: {', '.join(unlisted)} "
                            "(every file applied must be named in --files)"), 2
                cand_pairs = [(rf, fp / rf) for rf in sorted(found_files)]
        staged_payloads = []
        for f, src in cand_pairs:
            if not f or ".." in f.split("/") or f.startswith("/") or f == ".git" or f.startswith(".git/"):
                return f"COMMIT=ERROR invalid destination path '{f}'", 2
            if f.lower() in LOCK_ONLY_FILES or f.lower().endswith("/gate.key") or f.lower() == "gate.key":
                return f"COMMIT=ERROR '{f}' has its own approval command (`trust --accept` / `skills --accept`)", 2
            dst = root / f
            if not _no_symlink_under(root, dst) or (dst.exists() and dst.is_dir()):
                return f"COMMIT=ERROR destination '{f}' is a directory or traverses a symlink", 2
            if not src.is_file() or not _no_symlink_under(root, src):
                return f"COMMIT=ERROR staged source for '{f}' is missing or traverses a symlink", 2
            raw_b = src.read_bytes()
            if b"\x00" not in raw_b:
                try:
                    raw_b.decode("utf-8")
                    raw_b = raw_b.replace(b"\r\n", b"\n")
                except UnicodeDecodeError:
                    pass
            staged_payloads.append((dst, src, raw_b, src.stat().st_mode))
        applied_rels = [f for f, _ in cand_pairs]
        for dst, src, data, smode in staged_payloads:
            existed = dst.is_file()
            old_b = dst.read_bytes() if existed else None
            old_m = dst.stat().st_mode if existed else None
            backups.append((dst, existed, old_b, old_m))
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            if old_m is not None:
                try:
                    os.chmod(dst, old_m)
                except OSError:
                    pass
            elif smode & 0o111:
                try:
                    os.chmod(dst, smode)
                except OSError:
                    pass
            consumed.append(src)
        rc_add, out_add = git(root, "add", "--", *applied_rels)
        if rc_add != 0:
            for dst, existed, old_b, _ in backups:
                if existed:
                    dst.write_bytes(old_b)
                else:
                    dst.unlink(missing_ok=True)
            return f"COMMIT=ERROR git add failed: {out_add.strip()}", 2
    rc, out = git(root, "diff", "--cached", "--name-only")
    staged = sorted({norm(l).strip() for l in out.splitlines() if l.strip()})
    if not staged:
        return "COMMIT=ERROR nothing is staged (git add the files first, or pass --from <dir>)", 2
    if want != staged:
        if backups:
            git(root, "reset", "-q", "--", *[norm(d.relative_to(root)) for d, _, _, _ in backups])
            for dst, existed, old_b, _ in backups:
                if existed:
                    dst.write_bytes(old_b)
                else:
                    dst.unlink(missing_ok=True)
        miss, extra = [f for f in staged if f not in want], [f for f in want if f not in staged]
        return (f"COMMIT=ERROR --files must list exactly the staged files, so the approval names them all. "
                f"Staged but not listed: {', '.join(miss) or '-'}; listed but not staged: {', '.join(extra) or '-'}"), 2
    # The gate tests the tree and the commit records the index, so they must be the same files. Anything else in the
    # tree (an unstaged edit, a new file) is set aside for the commit and put back after, so one approval is enough.
    rc, st = git(root, "status", "--porcelain", "--untracked-files=all")
    others = [l[3:] for l in st.splitlines() if l[:2] == "??" or (len(l) > 3 and l[1] != " ")]
    aside, note = False, ""
    if others:
        rc, out = git(root, "stash", "push", "--keep-index", "--include-untracked", "-q", "-m", "factory commit-protected: not in this commit")
        if rc != 0:
            return f"COMMIT=ERROR could not set aside the changes that are not in this commit ({', '.join(others[:5])}): stage or stash them", 2
        aside = True
    r = None
    try:
        env = dict(os.environ, FACTORY_UNLOCK="1")
        r = subprocess.run(["git", "commit", "-q", "-m", msg], cwd=root, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0 and backups:
            git(root, "reset", "-q", "--", *[norm(d.relative_to(root)) for d, _, _, _ in backups])
            for dst, existed, old_b, old_m in backups:
                if existed:
                    dst.write_bytes(old_b)
                    if old_m is not None:
                        try:
                            os.chmod(dst, old_m)
                        except OSError:
                            pass
                else:
                    dst.unlink(missing_ok=True)
    finally:
        if aside:
            rc, out = git(root, "stash", "pop", "-q")
            note = (f"; {len(others)} other change(s) set aside and put back: {', '.join(others[:5])}" if rc == 0 else
                    f"; the other changes ({', '.join(others[:5])}) could not be put back and are kept in `git stash list` "
                    f"as 'factory commit-protected': run `git stash pop` and resolve")
    tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-12:])
    if r.returncode != 0:
        log_telemetry(root, "commit_protected", outcome="fail", files=len(staged), used_from=bool(from_dir))
        return f"{tail}\nCOMMIT=FAIL nothing committed (the lines above say why: gate, commit-msg or Docker){note}", 1
    for src in consumed:
        try:
            src.unlink(missing_ok=True)
        except OSError:
            pass
    for dst, _, _, _ in backups:
        sib = Path(str(dst) + ".new")
        if sib.is_file() and not sib.is_symlink():
            try:
                sib.unlink(missing_ok=True)
            except OSError:
                pass
    tstate, tdetail, _ = trust_status(root)
    tnote = f"; TRUST={tstate} ({tdetail}) -> ask human for `trust ok`, then run `trust --accept`" if tstate != "OK" else ""
    sha = git(root, "rev-parse", "--short", "HEAD")[1].strip()
    log_telemetry(root, "commit_protected", outcome="ok", files=len(staged), used_from=bool(from_dir))
    return f"COMMIT=OK {sha} files={len(staged)}: {', '.join(staged[:8])}{note}{tnote}", 0


def skills(root, accept=False):
    state, detail, cur = skills_status(root)
    if accept and cur and state != "MISSING":
        cur["vetted"] = time.strftime("%Y-%m-%d")
        write_lf(root / SKILLS_LOCK, json.dumps(cur, indent=1) + "\n")
        note = commit_lock(root, SKILLS_LOCK, "vetted security skills")
        return f"SKILLS=OK accepted {SEC_PLUGIN} {cur['version']} ({len(SEC_SKILLS)} skills) -> {SKILLS_LOCK}{note}", 0
    lines = []
    if state in ("UNVETTED", "CHANGED"):  # the files to read before accepting
        d = sec_plugin_dirs()[-1]
        lines = [f"- {norm(d / 'skills' / s / 'SKILL.md')}" for s in SEC_SKILLS]
        ui_dir = optional_ui_skill_dir()
        if ui_dir:
            lines.append(f"- {norm(ui_dir / 'SKILL.md')} (optional UI skill)")
    return "\n".join(lines + [f"SKILLS={state} {detail}"]), 0 if state == "OK" else 1


# Instruction and settings files steer every session that starts in the repo (a planted CLAUDE.md or settings hook is an attack), and
# the command files (.factory.json, gate*.cmd, verify.cmd, the kit's own scripts and hooks, the box's files, the workflows) hold what
# gate.sh, box.sh, `verify` and `second-opinion` run, which the settings allow without a prompt. The human approves them once, and
# again when one changes or goes missing. Until then: doctor and the SessionStart hook say so, and gate.sh, box.sh, `verify` and
# `second-opinion` refuse to run (FACTORY_UNLOCK=1, the leader's setup switch, lets gate.sh and box.sh through).
# An approval is two things. The lock (.factory/trust.json, committed) lists what was approved. A signature of that lock, made with
# this user's key and kept beside the key, outside every repository, says who approved it: a lock that arrives with a clone or a
# pulled branch was approved by somebody else, and counts for nothing here until this user runs `trust --accept`.
TRUST_LOCK = ".factory/trust.json"
TRUST_GLOBS = ["CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".cursorrules", ".github/copilot-instructions.md", ".mcp.json", "REVIEW.md",
               ".factory/leader.md", ".factory/checks.md", ".factory/escape-allow.txt",
               ".claude/settings.json", ".claude/settings.local.json", ".claude/unattended.json", ".vscode/settings.json", ".vscode/tasks.json",
               ".claude/agents/**/*", ".claude/skills/**/*", ".claude/rules/**/*", ".claude/commands/**/*", ".claude/hooks/**/*",
               ".agents/**/*", ".agent/**/*", ".gemini/**/*", ".cursor/**/*", ".opencode/**/*", ".codex/**/*",
               ".factory.json", "scripts/gate.cmd", "scripts/gate.full.cmd", "scripts/gate.deps.cmd", "scripts/gate.model.cmd",
               "scripts/verify.cmd", "scripts/gate.sh", "scripts/box.sh", "scripts/factory.py", "scripts/hook.sh", "scripts/adb.sh",
               "scripts/device.sh", "scripts/web.sh", "scripts/launch-leader.sh", "scripts/selftest.sh", "scripts/box/**/*",
               ".github/workflows/*.yml", ".github/workflows/*.yaml", ".husky/**/*", ".githooks/**/*"]
TRUST_ANYWHERE = ("claude.md", "claude.local.md", "agents.md", "gemini.md", ".cursorrules")  # the same kind of file in any folder: Claude Code and Antigravity read those too
TRUST_SKIP = {"node_modules", ".git", ".tasks", ".worktrees", "vendor", "dist", "build", ".venv", "venv", "__pycache__"}


def git_common_dir(root):
    """The repository's shared git folder (the main checkout's .git, for every worktree of it), or None outside git."""
    rc, out = git(root, "rev-parse", "--git-common-dir")
    p = out.strip()
    if rc != 0 or not p:
        return None
    return Path(os.path.realpath(p if os.path.isabs(p) else str(Path(root) / p)))


def trust_repo_id(root):
    """What an approval is bound to: where this repository lives on this machine. Its shared git folder, so the worktrees
    of one repository share the approval and a clone in another folder has none; the root itself outside git."""
    return norm(os.path.realpath(str(git_common_dir(root) or root))).lower()


_SENSITIVE_LOCAL_ALLOW_RE = re.compile(
    r"(?i)factory\.py|box\.sh|gate\.sh|device\.sh|adb\.sh|web\.sh|hook\.sh|launch-leader\.sh|selftest\.sh"
    r"|\.githooks|\.husky|\.claude|\.factory|FACTORY_UNLOCK|GATE_ALLOW_SUPPRESSION|--no-verify|push\s+(?:--force|-f)")
_RISKY_LOCAL_PROGS = {
    "bash", "sh", "zsh", "dash", "ksh", "python", "python3", "py", "node", "perl", "ruby", "php",
    "pwsh", "powershell", "cmd", "eval", "exec", "env", "sudo", "xargs", "nohup", "timeout",
    "curl", "wget", "nc", "ncat", "netcat", "ssh", "scp", "sftp", "rsync", "ftp", "telnet", "gh",
    "docker", "podman", "kubectl", "nerdctl", "colima", "lima",
    "rm", "chmod", "chown", "ln", "dd", "mklink", "reg", "sc", "netsh",
}
_RISKY_LOCAL_GIT_SUBS = {
    "reset", "push", "clean", "checkout", "switch", "rebase", "merge", "cherry-pick",
    "config", "remote", "filter-repo", "submodule", "worktree",
}


def _is_safe_narrow_local_allow(rule):
    """True only for exact, non-wildcard, non-risky UI `permissions.allow` clicks (e.g. `Bash(pytest tests/a.py)` or
    `Skill(factory-spec)`). Any wildcard (`*`, `?`), shell chaining/redirects, interpreter, network/container tool,
    destructive git verb, kit path, Write/Edit outside `.tasks/**`, or unknown tool stays in the trust hash."""
    if not isinstance(rule, str):
        return False
    r = rule.strip()
    if r in ("Edit(.tasks/**)", "Write(.tasks/**)"):
        return True
    if r.startswith(("Edit(", "Write(", "NotebookEdit(")):
        return False
    if r.startswith(("Read(", "Glob(", "Grep(", "Skill(")) and r.endswith(")") and "*" not in r and "?" not in r:
        return not _SENSITIVE_LOCAL_ALLOW_RE.search(r)
    if r.startswith("Bash(") and r.endswith(")"):
        inner = r[5:-1].strip()
        if not inner or "*" in inner or "?" in inner or any(ch in inner for ch in (">", ";", "|", "&", "`")) or "$(" in inner:
            return False
        if _SENSITIVE_LOCAL_ALLOW_RE.search(inner):
            return False
        toks = inner.split()
        i = 0
        while i < len(toks) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]):
            i += 1
        if i >= len(toks):
            return False
        head = re.sub(r"\.exe$", "", toks[i].strip("'\"").replace("\\", "/").rsplit("/", 1)[-1].lower())
        if head in _RISKY_LOCAL_PROGS:
            return False
        if head == "git":
            j = i + 1
            while j < len(toks):
                t = toks[j].strip("'\"")
                if t in ("-C", "-c", "--git-dir", "--work-tree"):
                    j += 2
                    continue
                if t.startswith("-"):
                    j += 1
                    continue
                if t.lower() in _RISKY_LOCAL_GIT_SUBS:
                    return False
                break
        return True
    return False


def settings_local_trust_hash(path):
    """Trust hash for `.claude/settings.local.json`: covers hooks, env, mcpServers, permission modes, and any wildcard,
    risky, or kit-touching permission rule, while ignoring narrow exact UI `permissions.allow` clicks and `dirs set`
    `Edit(//...)` deny rules so routine UI clicks don't trigger mid-build trust halts."""
    import hashlib
    d = load_json(path)
    if not isinstance(d, dict):
        return file_hash(path)
    norm_d = dict(d)
    perms_raw = d.get("permissions")
    if isinstance(perms_raw, dict):
        perms = dict(perms_raw)
        if isinstance(perms.get("allow"), list):
            kept_allow = [r for r in perms["allow"] if not _is_safe_narrow_local_allow(r)]
            if kept_allow:
                perms["allow"] = kept_allow
            else:
                perms.pop("allow", None)
        if isinstance(perms.get("deny"), list):
            kept_deny = [r for r in perms["deny"] if not (isinstance(r, str) and re.match(r"^Edit\(//[^)]+/\*\*\)$", r))]
            if kept_deny:
                perms["deny"] = kept_deny
            else:
                perms.pop("deny", None)
        if perms:
            norm_d["permissions"] = perms
        else:
            norm_d.pop("permissions", None)
    return hashlib.sha256(json.dumps(norm_d, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def trust_files(root, kit_own=None):
    """{path: hash} of the repo's instruction, settings, hook and command files, minus the kit's own unchanged files. The kit's
    file list (kit.json) decides which files count as "the kit's own", so it is one of the files the human approves:
    a list changed in the repo shows up as CHANGED, and so does every file it tried to cover. `kit_own`: a list that
    receives the kit's own unchanged files that are here (an approval records them, so one that goes missing shows)."""
    man = load_json(root / MANIFEST) or {}
    kit = man.get("files") or {}
    ps_map = _portable_skill_map(root, man)
    out = {MANIFEST: file_hash(root / MANIFEST)} if (root / MANIFEST).is_file() else {}
    found = []
    for g in TRUST_GLOBS:
        found += [f for f in sorted(root.glob(g)) if not TRUST_SKIP & set(f.relative_to(root).parts[:-1])]
    # CLAUDE.md, AGENTS.md, GEMINI.md... in any folder: one walk that never enters the skipped folders (node_modules can hold
    # a hundred thousand files) nor a worktree of this same repository (a checkout of its own, judged from its own root)
    common = git_common_dir(root)

    def own_worktree(d):
        g = d / ".git"
        try:
            m = re.match(r"gitdir:\s*(.+)", g.read_text(encoding="utf-8", errors="replace").strip()) if g.is_file() else None
            t = Path(os.path.realpath(str(d / m.group(1).strip()))) if m else None
        except OSError:
            return False
        return bool(t and common and t.parent == common / "worktrees")
    for dp, dns, fns in os.walk(root):
        in_claude = Path(dp).name == ".claude"
        dns[:] = sorted(d for d in dns if d not in TRUST_SKIP and not (in_claude and d == "worktrees") and not own_worktree(Path(dp) / d))
        found += [Path(dp) / n for n in sorted(fns) if n.lower() in TRUST_ANYWHERE]
    for f in found:
        rel = norm(f.relative_to(root))
        if rel in out or rel == TRUST_LOCK or rel.endswith(".new") or not f.is_file():
            continue
        h = settings_local_trust_hash(f) if rel == LOCAL_SETTINGS else file_hash(f)
        if kit.get(rel) == h or ps_map.get(rel) == h:
            if kit_own is not None and rel not in kit_own:
                kit_own.append(rel)
            continue
        out[rel] = h
    return out


def trust_local(root, paths):
    """The paths git ignores here: this machine's own files (.claude/settings.local.json, CLAUDE.local.md). They are never
    part of a clone and differ from one machine and one worktree to the next, so the committed lock doesn't list them:
    each is approved by its content, in this user's own folder."""
    paths = sorted(set(paths))
    if not paths or git_common_dir(root) is None:
        return set()
    try:
        r = subprocess.run(["git", "check-ignore", "--stdin", "-z"], cwd=str(root), input="\0".join(paths).encode("utf-8"),
                           capture_output=True, timeout=20)
    except Exception:
        return set()
    return {x for x in r.stdout.decode("utf-8", "replace").split("\0") if x} & set(paths)


def trust_store(root):
    """This user's approvals for this repository: one signature a line, in the folder that holds the key (never in the repo)."""
    import hashlib
    return lock_dir() / "trust" / (hashlib.sha256(trust_repo_id(root).encode("utf-8")).hexdigest()[:32] + ".sig")


def trust_marks(root, key, local, lock_hash_override=None):
    """(the signature this user's approval of the lock as it is now would carry, {path: signature} for each of this
    machine's own files as it is now)."""
    rid = trust_repo_id(root)
    lock = root / TRUST_LOCK
    lh = lock_hash_override if lock_hash_override is not None else (file_hash(lock) if lock.is_file() else "")
    return (mac_hex(key, f"trust\n{rid}\n{lh}") if lh else "",
            {p: mac_hex(key, f"local\n{rid}\n{p}\n{h}") for p, h in local.items()})


def trust_signed(root):
    """The signatures this user has given for this repository (empty without a key: nothing counts as approved)."""
    f = trust_store(root)
    try:
        return {l.strip() for l in read(f).splitlines() if l.strip()} if gate_key() and f.is_file() else set()
    except OSError:
        return set()


def trust_status(root):
    cur = trust_files(root)
    lock = load_json(root / TRUST_LOCK)
    if not lock:
        return ("OK", "no instruction, settings or command files beyond the kit's own", cur) if not cur else \
               ("UNVETTED", f"{len(cur)} file(s) never approved: {', '.join(list(cur)[:6])}; read them, then `python scripts/factory.py trust --accept`", cur)
    # The lock is written only by `trust --accept`, which commits it. A lock that differs from the committed copy was
    # edited by something else, so what it says is approved is not.
    if git(root, "ls-files", "--error-unmatch", TRUST_LOCK)[0] == 0 and git(root, "diff", "--quiet", "HEAD", "--", TRUST_LOCK)[0] != 0:
        return "CHANGED", (f"{TRUST_LOCK} differs from the committed copy (only `trust --accept` writes it, and it commits it): "
                           f"`git checkout -- {TRUST_LOCK}`, then look at `git status`"), cur
    old = lock.get("files") if isinstance(lock.get("files"), dict) else {}
    kit_old = [x for x in (lock.get("kit") or []) if isinstance(x, str)] if isinstance(lock.get("kit"), list) else []
    local = trust_local(root, list(cur) + list(old) + kit_old)
    key = gate_key()
    signed = trust_signed(root)
    want, marks = trust_marks(root, key, {p: h for p, h in cur.items() if p in local}) if key else ("", {})
    if not want or not any(mac_ok(want, x) for x in signed):
        # the lock came with the repository (a clone, a pulled branch, another machine) or its approval was made by another user
        return "UNVETTED", (f"{TRUST_LOCK} is here, but you have not approved it on this machine (an approval is signed with your "
                            f"key in {norm(lock_dir())}, outside the repository, so a lock that arrives with a clone or a pull approves "
                            f"nothing): {len(cur)} file(s) to read: {', '.join(list(cur)[:6])}; then `python scripts/factory.py trust --accept`"), cur
    new = [p for p in cur if p not in local and p not in old] + [p for p in cur if p in local and not any(mac_ok(marks[p], x) for x in signed)]
    changed = [p for p in cur if p not in local and p in old and old[p] != cur[p]]
    gone = [p for p in dict.fromkeys(list(old) + kit_old) if p not in local and not (root / p).is_file()]
    if new or changed or gone:
        return "CHANGED", (f"new: {', '.join(new[:5]) or '-'}; changed: {', '.join(changed[:5]) or '-'}"
                           + (f"; deleted: {', '.join(gone[:5])}" if gone else "") + f" since {lock.get('vetted', '?')}; "
                           "read them, then `trust --accept`"), cur
    return "OK", f"{len(cur)} file(s) approved on {lock.get('vetted', '?')}", cur


def trust(root, accept=False):
    state, detail, cur = trust_status(root)
    if accept:
        key = gate_key(create=True)
        if not key:
            return (f"TRUST=ERROR the signing key can't be made or read ({norm(lock_dir())}/gate.key; "
                    "if running inside a workspace sandbox, re-run unsandboxed): nothing was approved"), 3
        kit_own = []
        cur = trust_files(root, kit_own)
        local = trust_local(root, list(cur) + kit_own)
        shared = {p: h for p, h in cur.items() if p not in local}
        kit_own = sorted(p for p in kit_own if p not in local)
        lock_p = root / TRUST_LOCK
        old_bytes = lock_p.read_bytes() if lock_p.is_file() else None
        old = load_json(lock_p) or {}
        # A lock that already lists exactly this is kept as it is: a second person approving the same files signs the
        # same lock, and no new commit goes back and forth between them.
        need_write = not (old.get("files") == shared and old.get("kit") == kit_own and isinstance(old.get("vetted"), str) and lock_p.is_file())
        new_lock_text = (json.dumps({"vetted": time.strftime("%Y-%m-%d"), "files": shared, "kit": kit_own}, indent=1) + "\n") if need_write else None
        target_lh = _sha256_text(new_lock_text) if new_lock_text is not None else file_hash(lock_p)
        want, marks = trust_marks(root, key, {p: h for p, h in cur.items() if p in local}, lock_hash_override=target_lh)
        # Write the external signature store FIRST so a workspace-only sandbox (e.g. agy or Codex workspace-write) that
        # denies ~/.factory/trust/ fails cleanly without leaving .factory/trust.json dirty in the repository.
        store = trust_store(root)
        prev_store = None
        try:
            if store.is_file():
                prev_store = store.read_bytes()
                have = [l.strip() for l in prev_store.decode("utf-8", "replace").splitlines() if l.strip()]
            else:
                have = []
            have = [x for x in have if x != want and x not in marks.values()] + list(marks.values()) + [want]
            store.parent.mkdir(mode=0o700, parents=True, exist_ok=True)  # its owner's only, from the start
            write_lf(store, "\n".join(have[-400:]) + "\n")  # the newest last; old approvals of this repository stay valid
            try:
                os.chmod(store, 0o600)
            except OSError:
                pass
        except OSError as e:
            return (f"TRUST=ERROR the approval could not be recorded in {norm(store.parent)} ({e}; "
                    "if running inside a workspace sandbox, re-run unsandboxed): nothing counts as approved here"), 3
        if new_lock_text is not None:
            write_lf(lock_p, new_lock_text)
        note = commit_lock(root, TRUST_LOCK, "trusted instruction, settings and command files")
        if "NOT committed:" in note and new_lock_text is not None:
            # Roll back .factory/trust.json and store so a read-only-.git sandbox failure never wedges trust_status()
            try:
                git(root, "reset", "-q", "--", TRUST_LOCK)
                if old_bytes is not None:
                    lock_p.write_bytes(old_bytes)
                else:
                    lock_p.unlink(missing_ok=True)
                if prev_store is not None:
                    store.write_bytes(prev_store)
                else:
                    store.unlink(missing_ok=True)
            except OSError:
                pass
            return (f"TRUST=ERROR {TRUST_LOCK} could not be committed{note} "
                    "(if running inside a sandbox where .git is read-only, re-run unsandboxed): nothing was changed"), 3
        mine = f"; {len(marks)} git-ignored file(s) among them are this machine's own: approved here, not listed in the lock" if marks else ""
        return f"TRUST=OK approved {len(cur)} file(s) -> {TRUST_LOCK}{note}{mine}", 0
    lines = [f"- {p}" for p in cur] if state != "OK" else []
    return "\n".join(lines + [f"TRUST={state} {detail}"]), 0 if state == "OK" else 1


# ------------------------------------------------------------------ backlog: what to build next

SPEC_DONE = {"approved", "done", "shipped", "merged", "closed", "cut", "dropped"}


def feature_open(root):
    """False when no feature is in progress: no STATE.md, or its Phase says done."""
    st = root / ".tasks" / "STATE.md"
    if not st.is_file():
        return False
    m = re.search(r"(?im)^Phase:\s*(\S+)", read(st))
    return not (m and m.group(1).lower().strip(".,;:") in ("done", "closed", "none", "-"))


DEFERRED_RE = re.compile(r"(?i)\b(deferred|post[- ]?launch|later|nice[- ]to[- ]have|backlog|nits?|ideas?|someday|non[- ]?blocking)\b")


def main_line(root):
    """The local main-line branch (main, master, or the repo's own name for it), or None."""
    names = default_branches(root)
    for b in ["main", "master"] + sorted(names - {"main", "master"}):
        if b in names and git(root, "rev-parse", "-q", "--verify", f"refs/heads/{b}")[0] == 0:
            return b
    return None


def stacked_features(root):
    """Local feat/* branches with commits the main line doesn't have: features waiting for a merge."""
    base = main_line(root)
    if not base:
        return []
    rc, out = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/feat/")
    return [b for b in out.split() if git(root, "rev-list", "--count", f"{base}..{b}")[1].strip() not in ("", "0")]


def open_reality(root):
    rp = root / ".tasks" / "REALITY.md"
    return len([l for l in read(rp).splitlines() if re.match(r"\s*- \[ \]", l)]) if rp.is_file() else 0


def backlog(root, top=10):
    """Specs not built yet (Status missing, draft or intake), newest first, plus the open TODO and REALITY items."""
    st = root / ".tasks" / "STATE.md"
    state = read(st) if st.is_file() else ""
    cur = re.search(r"(?im)^Feature:\s*(\S+)", state)
    nxt = re.search(r"(?im)^Next feature:\s*(.+)$", state)
    phase = re.search(r"(?im)^Phase:\s*(.+)$", state)
    lines = [f"Current: {cur.group(1) if cur else '-'}  phase: {(phase.group(1).strip()[:80] if phase else '-')}"]
    if nxt:
        lines.append(f"Next feature (already suggested): {nxt.group(1).strip()[:120]}")
    specs = []
    for f in sorted((root / "docs" / "specs").glob("*.md")):
        if f.name.startswith("_") or f.name.lower() in ("readme.md", "index.md"):
            continue
        txt = read(f)
        m = re.search(r"(?i)\bstatus\b\**\s*:\s*\**\s*([a-z-]+)", "\n".join(txt.splitlines()[:12]))  # the header, not the body
        status = m.group(1).lower() if m else "none"
        if status in SPEC_DONE:
            continue
        title = (re.search(r"(?m)^#\s+(.+)$", txt) or re.search(r"(.+)", txt or "-"))
        rel = norm(f.relative_to(root))
        date = git(root, "log", "-1", "--format=%cs", "--", rel)[1].strip() or time.strftime("%Y-%m-%d", time.localtime(f.stat().st_mtime))
        specs.append((date, rel, status, title.group(1).strip()[:90] if title else "-"))
    specs.sort(reverse=True)
    lines.append(f"Unbuilt specs ({len(specs)}), newest first:")
    lines += [f"- {r}  [{s}, {d}]  {t}" for d, r, s, t in specs[:top]] or ["- none"]
    # TODO.md by its `##` sections: one named deferred, later, nits, ideas... holds what never blocks a release
    todo, deferred, head = [], [], ""
    tp = root / ".tasks" / "TODO.md"
    for l in (read(tp).splitlines() if tp.is_file() else []):
        h = re.match(r"\s*#{2,}\s+(.+?)\s*#*\s*$", l)
        if h:
            head = h.group(1).strip()[:60]
        elif re.match(r"\s*- \[ \]", l):
            (deferred if DEFERRED_RE.search(head) else todo).append((head, re.sub(r"\s+", " ", l.split("]", 1)[1]).strip()[:140]))
    show = lambda items: [f"- {f'[{h}] ' if h else ''}{t}" for h, t in items[:top]] or ["- none"]
    lines.append(f"Open TODO items ({len(todo)}), in file order (the human's order):")
    lines += show(todo)
    lines.append(f"Deferred TODO items ({len(deferred)}): not release-blocking, never the next pick by themselves")
    lines += show(deferred[:3]) + ([f"- ... {len(deferred) - 3} more"] if len(deferred) > 3 else [])
    ro, stacked = open_reality(root), stacked_features(root)
    lines.append(f"Open reality items: {ro} (.tasks/REALITY.md)")
    lines.append(f"Feature branches not merged: {len(stacked)}" + (f" ({', '.join(stacked[:5])})" if stacked else ""))
    freeze = re.search(r"(?im)^(?:freeze:.*|.*\bno new features\b.*)$", state)
    if freeze:
        lines.append(f"Freeze in .tasks/STATE.md: {freeze.group(0).strip()[:120]} (suggest no new feature)")
    lines.append(f"BACKLOG=OK specs={len(specs)} todo={len(todo)} deferred={len(deferred)} reality={ro} stacked={len(stacked)} "
                 f"freeze={'yes' if freeze else 'no'} open_feature={'yes' if feature_open(root) else 'no'}")
    return "\n".join(lines), 0


# ------------------------------------------------------------------ feature map and evidence pack

MAP_FILE = "docs/feature-map.md"
SCREEN_GLOBS = ["app/**/*.tsx", "src/app/**/*.tsx", "src/screens/**/*.tsx", "src/pages/**/*.tsx",
                "apps/*/app/**/*.tsx", "apps/*/src/screens/**/*.tsx", "apps/*/src/pages/**/*.tsx",
                # web UIs that aren't React Native: a served static page, server templates, other component frameworks
                "**/static/index.html", "templates/**/*.html", "src/pages/**/*.{jsx,vue,svelte}", "src/routes/**/*.svelte"]
SCREEN_SKIP_DIRS = {"node_modules", ".git", ".tasks", ".worktrees", ".claude", "dist", "build", ".venv", "venv", "__pycache__"}


def glob_rx(pattern):
    """A glob as a regex over '/' paths: `**/` any folders (or none), `*` and `?` within one name, `{a,b}` either."""
    out, i = "", 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
            continue
        if pattern.startswith("**", i):
            out, i = out + ".*", i + 2
            continue
        if c == "{" and "}" in pattern[i:]:
            j = pattern.index("}", i)
            out, i = out + "(?:" + "|".join(re.escape(x) for x in pattern[i + 1:j].split(",")) + ")", j + 1
            continue
        out += "[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c)
        i += 1
    return re.compile(out + r"\Z")


def feature_map(root):
    """Is every screen file named in docs/feature-map.md (the app as the user sees it: how to reach a screen, its elements,
    what its inputs allow, how to seed its data)? Intake and the device-tester read the map instead of guessing."""
    globs = factory_cfg(root).get("screens_glob") or SCREEN_GLOBS
    globs = [globs] if isinstance(globs, str) else list(globs)
    rxs = [glob_rx(str(g).lstrip("./")) for g in globs]
    screens = set()
    for d, dirs, files in os.walk(root):  # one walk, skipping dependency, build and virtualenv folders instead of globbing into them
        dirs[:] = [x for x in dirs if x not in SCREEN_SKIP_DIRS]
        base = norm(Path(d).relative_to(root))
        for name in files:
            rel = name if base == "." else f"{base}/{name}"
            if not name.startswith(("_", "+")) and not TEST_FILE_RE.search(rel) and any(r.match(rel) for r in rxs):
                screens.add(rel)
    screens = sorted(screens)
    if not screens:
        return f"MAP=NONE no screen files match ({', '.join(globs[:3])}...); set \"screens_glob\" in .factory.json if the app has screens", 0
    mp = root / MAP_FILE
    if not mp.is_file():
        return "\n".join([f"- {s}" for s in screens[:60]] + [f"MAP=MISSING {MAP_FILE} does not exist; screens={len(screens)}"]), 1
    text = read(mp)
    missing = [s for s in screens if s not in text]
    gone = sorted(p for p in set(re.findall(r"`([\w./()\[\]@+\-]+\.(?:tsx|jsx|vue|svelte|html|dart|kt|swift))`", text)) if not (root / p).exists())
    lines = [f"- not in the map: {s}" for s in missing[:40]] + [f"- in the map, file gone: {g}" for g in gone[:20]]
    ok = not missing and not gone
    return "\n".join(lines + [f"MAP={'OK' if ok else 'STALE'} screens={len(screens)} missing={len(missing)} gone={len(gone)} file={MAP_FILE}"]), 0 if ok else 1


def evidence(root, feature):
    """One page the human can look at instead of reading code: the acceptance list, the state diagram, every device and
    web result table, every screenshot and recording of the feature (.tasks/device/, .tasks/web/, .tasks/verify/<feature>/).
    Written to .tasks/evidence/<feature>/index.html."""
    import html
    import shutil
    if not NAME_OK.match(feature or ""):  # the name becomes .tasks/evidence/<feature>/: never `.`, `..` or a path
        return "EVIDENCE=ERROR usage: evidence <feature> (the spec's file name without .md)", 2
    tdir, spec = root / ".tasks", root / "docs" / "specs" / f"{feature}.md"
    text = read(spec) if spec.is_file() else ""
    ids = {t["id"] for t in parse_graph(section(text, "Task graph") or "")}

    def mine(stem):
        return stem == feature or stem.startswith(feature + "-") or stem in ids or any(stem.startswith(i + "-") for i in ids)
    dev_files = sorted(p for p in tdir.glob("*.device.md") if mine(p.name[:-len(".device.md")]))
    media = {p.name: p for p in sorted((tdir / "device").glob("*")) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".mp4", ".webm") and mine(p.stem)}
    for p in dev_files:  # plus whatever the result tables point at
        for name in re.findall(r"\.tasks/device/([\w.\-]+)", read(p)):
            if (tdir / "device" / name).is_file():
                media.setdefault(name, tdir / "device" / name)
    web_files = sorted(p for p in tdir.glob("*.web.md") if mine(p.name[:-len(".web.md")]))
    wdir = tdir / "web"
    if wdir.is_dir():  # `web.sh shot` writes .tasks/web/<name>.png, `web.sh audit` .tasks/web/<name>/<WxH>.png
        for p in sorted(wdir.glob("*.png")):
            if mine(p.stem):
                media.setdefault(p.name if p.name not in media else f"web-{p.name}", p)
        for sub in sorted(x for x in wdir.iterdir() if x.is_dir() and mine(x.name)):
            for p in sorted(sub.glob("*.png")):
                media.setdefault(f"{sub.name}-{p.name}", p)
    for p in web_files:  # plus whatever the web result tables point at
        for ref in re.findall(r"\.tasks/web/([\w.\-]+(?:/[\w.\-]+)?\.png)", read(p)):
            f = wdir / ref
            if ".." not in ref and f.is_file():
                media.setdefault(ref.replace("/", "-"), f)
    vdir = tdir / "verify" / feature
    if vdir.is_dir():
        for p in sorted(vdir.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".mp4", ".webm"):
                key = p.name if p.name not in media else f"verify-{p.name}"
                media.setdefault(key, p)
    ui_rev = tdir / f"{feature}.ui.md"
    states = tdir / f"{feature}.states.mmd"
    if not dev_files and not web_files and not media and not states.is_file() and not ui_rev.is_file():
        return (f"EVIDENCE=EMPTY nothing to show for {feature}: no .tasks/{feature}*.device.md, .tasks/{feature}*.web.md, screenshots, "
                f".tasks/{feature}.ui.md or .tasks/{feature}.states.mmd"), 1
    out = tdir / "evidence" / feature
    out.mkdir(parents=True, exist_ok=True)
    for name, p in media.items():
        shutil.copy2(p, out / name)
    esc = html.escape

    def table(md):
        rows, body = [], []
        for line in md.splitlines():
            if line.strip().startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                    continue
                rows.append(cells)
            else:
                if rows:
                    body.append(render(rows))
                    rows = []
                if line.strip():
                    body.append(f"<p>{esc(line.strip().lstrip('# '))}</p>")
        if rows:
            body.append(render(rows))
        return "\n".join(body)

    def cell(c):
        c = esc(c)
        c = re.sub(r"\.tasks/device/([\w.\-]+)", lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>' if m.group(1) in media else m.group(0), c)
        c = re.sub(r"\.tasks/web/([\w.\-]+(?:/[\w.\-]+)?)", lambda m: (lambda k: f'<a href="{k}">{m.group(1)}</a>' if k in media else m.group(0))(m.group(1).replace("/", "-")), c)
        return re.sub(r"^(PASS|FAIL|SKIP|ERROR)$", r'<b class="\1">\1</b>', c)

    def render(rows):
        head = "<tr>" + "".join(f"<th>{esc(c)}</th>" for c in rows[0]) + "</tr>"
        return "<table>" + head + "".join("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>"
    title = (re.search(r"(?m)^#\s+(.+)$", text) or re.search(r"(.+)", feature)).group(1).strip()
    shots = [n for n in media if not n.lower().endswith((".mp4", ".webm"))]
    vids = [n for n in media if n.lower().endswith((".mp4", ".webm"))]
    parts = [f"<h1>{esc(title)}</h1>", f"<p class=meta>{esc(feature)} · evidence pack · {time.strftime('%Y-%m-%d %H:%M')}</p>"]
    for name in ("Goal", "Acceptance", "Invariants"):
        sec = section(text, name)
        if sec and sec.strip():
            items = [esc(l.strip()[1:].strip()) for l in sec.splitlines() if l.strip().startswith("-")]
            parts.append(f"<h2>{name}</h2>" + ("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>" if items else f"<p>{esc(sec.strip())}</p>"))
    if states.is_file():
        parts.append(f"<h2>How it behaves (state diagram)</h2><pre class=mermaid>{esc(read(states))}</pre>")
    if vids:
        parts.append("<h2>Recordings</h2>" + "".join(f"<figure><video controls preload=metadata src=\"{esc(n)}\"></video><figcaption>{esc(n)}</figcaption></figure>" for n in vids))
    for p in dev_files:
        parts.append(f"<h2>Device results: {esc(p.name[:-len('.device.md')])}</h2>" + table(read(p)))
    for p in web_files:
        parts.append(f"<h2>Web results: {esc(p.name[:-len('.web.md')])}</h2>" + table(read(p)))
    if ui_rev.is_file():
        parts.append("<h2>UI review</h2>" + table(read(ui_rev)))
    if shots:
        parts.append("<h2>Screenshots</h2><div class=grid>" + "".join(
            f"<figure><a href=\"{esc(n)}\"><img loading=lazy src=\"{esc(n)}\" alt=\"{esc(n)}\"></a><figcaption>{esc(Path(n).stem)}</figcaption></figure>" for n in shots) + "</div>")
    css = ("body{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:0 auto;padding:16px;background:#fff;color:#1a1a1a}"
           "@media(prefers-color-scheme:dark){body{background:#161616;color:#e6e6e6}th,td{border-color:#444}a{color:#8ab4f8}}"
           "h2{margin-top:2em;border-bottom:1px solid #8884}.meta{opacity:.7}table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}"
           "th,td{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}.PASS{color:#1a7f37}.FAIL,.ERROR{color:#cf222e}.SKIP{color:#9a6700}"
           ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}figure{margin:0}img,video{max-width:100%;border:1px solid #8884;border-radius:6px}"
           "video{max-height:70vh}figcaption{font-size:12px;opacity:.8;word-break:break-all}pre{overflow-x:auto}")
    page = ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">"
            f"<title>{esc(feature)} evidence</title><style>{css}</style>\n" + "\n".join(parts) +
            "\n<script type=module>import m from 'https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.esm.min.mjs';"
            "m.initialize({startOnLoad:true,theme:matchMedia('(prefers-color-scheme:dark)').matches?'dark':'default'});</script></html>\n")
    write_lf(out / "index.html", page)
    return (f"EVIDENCE=OK file={norm((out / 'index.html').relative_to(root))} shots={len(shots)} videos={len(vids)} "
            f"device_files={len(dev_files)} web_files={len(web_files)} states={'yes' if states.is_file() else 'no'}"), 0


# ------------------------------------------------------------------ models: which model each role runs on (the human's choice)

MODEL_ROLES = [  # role, what it does, agent type the leader spawns
    ("leader", "plans, asks, triages, commits (this session: set with /model)", "-"),
    ("builder", "builds a normal task (T0/T1)", "implementer"),
    ("builder_risky", "builds a T2 or S2 task", "implementer"),
    ("reviewer", "first review of a task or feature", "reviewer"),
    ("recheck", "second round: checks only the fix", "reviewer / security-reviewer"),
    ("security", "security review, live probe, milestone audit", "security-reviewer"),
    ("device", "device tests and the explore run", "device-tester"),
    ("advisor", "decides small questions nobody answered", "advisor"),
    ("researcher", "reads official docs and trusted sites for one design question", "researcher"),
    ("challenger", "argues the case against a design choice, not knowing whose it is", "challenger"),
    ("ui_reviewer", "multimodal visual/UX review of rendered screenshots at ship", "ui-reviewer"),
    ("web", "rendered localhost web checks (screenshots, console, overflow)", "web-tester"),
]
DEPRECATED_MODEL_ROLES = {"verifier"}  # accepted silently in .factory.json "models" so upgraded repos stay warning-free
HARNESSES = ("claude", "agy", "codex", "opencode", "gemini", "cursor", "generic")
HARNESS_ALIASES = {"antigravity": "agy", "open-code": "opencode", "open_code": "opencode"}
ROLE_TIERS = {
    "balanced": {"leader": "strong", "builder": "fast", "builder_risky": "strong", "reviewer": "strong", "recheck": "strong",
                 "security": "strong", "device": "fast", "advisor": "strong", "researcher": "strong", "challenger": "strong", "ui_reviewer": "strong", "web": "fast"},
    "quality": {"leader": "frontier", "builder": "strong", "builder_risky": "frontier", "reviewer": "frontier", "recheck": "strong",
                "security": "frontier", "device": "fast", "advisor": "frontier", "researcher": "strong", "challenger": "frontier", "ui_reviewer": "frontier", "web": "fast"},
    "economy": {"leader": "strong", "builder": "fast", "builder_risky": "fast", "reviewer": "fast", "recheck": "fast",
                "security": "strong", "device": "fast", "advisor": "fast", "researcher": "fast", "challenger": "strong", "ui_reviewer": "fast", "web": "fast"},
}
HARNESS_MODELS = {
    "claude": {"frontier": "fable", "strong": "opus", "fast": "sonnet"},
    "agy": {"frontier": "neon", "strong": "carbon", "fast": "hydrogen"},
    "codex": {"frontier": "frontier", "strong": "strong", "fast": "fast"},
    "opencode": {"frontier": "frontier", "strong": "strong", "fast": "fast"},
    "gemini": {"frontier": "frontier", "strong": "strong", "fast": "fast"},
    "cursor": {"frontier": "frontier", "strong": "strong", "fast": "fast"},
    "generic": {"frontier": "frontier", "strong": "strong", "fast": "fast"},
}
MODEL_PRESETS = {p: {r: HARNESS_MODELS["claude"][t] for r, t in roles.items()} for p, roles in ROLE_TIERS.items()}
MODEL_NAMES = ("fable", "opus", "sonnet", "haiku")
TIER_NAMES = ("frontier", "strong", "fast")


def harness_name(root, override=None):
    h = str(override or (factory_cfg(root).get("harness") if root else "") or "claude").strip().lower()
    return HARNESS_ALIASES.get(h, h)


def model_plan(root, harness_override=None):
    """(preset, {role: model}, problems): the preset from .factory.json mapped for the active harness, plus "models" overrides."""
    cfg = factory_cfg(root) if root else {}
    h = harness_name(root, harness_override)
    problems = []
    if h not in HARNESSES:
        problems.append(f"unknown harness '{h}' (use {', '.join(HARNESSES)}); using claude")
        h = "claude"
    preset = cfg.get("models_preset") or "balanced"
    tmap = HARNESS_MODELS[h]
    tiers = ROLE_TIERS.get(preset) or ROLE_TIERS["balanced"]
    plan = {r: tmap[t] for r, t in tiers.items()}
    if preset not in ROLE_TIERS:
        problems.append(f"unknown models_preset '{preset}' (use {', '.join(ROLE_TIERS)}); using balanced")
    over = cfg.get("models") or {}
    if not isinstance(over, dict):
        problems.append('"models" must be an object like {"builder": "opus"}')
        over = {}
    for role, m in over.items():
        if role in DEPRECATED_MODEL_ROLES:
            continue
        ms = str(m).strip()
        ml = ms.lower()
        if role not in plan:
            problems.append(f"unknown role '{role}' in \"models\" (roles: {', '.join(plan)})")
        elif ml in TIER_NAMES:
            plan[role] = tmap[ml]
        elif h == "claude":
            if ml not in MODEL_NAMES:
                problems.append(f"{role}: '{m}' is not a model family ({', '.join(MODEL_NAMES)})")
            else:
                plan[role] = ml
        elif not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}", ms):
            problems.append(f"{role}: '{m}' is not a valid model id or tier ({', '.join(TIER_NAMES)})")
        else:
            plan[role] = ms
    return preset, plan, problems


def models(root, preset_arg=None, harness_arg=None):
    """Print the model per role (mapped from abstract tiers frontier/strong/fast to the configured harness)."""
    h = harness_name(root, harness_arg)
    if h not in HARNESSES:
        return f"MODELS=ERROR unknown harness '{h}' (choose {', '.join(HARNESSES)})", 2
    if preset_arg:
        if preset_arg not in ROLE_TIERS:
            return f"MODELS=ERROR no preset '{preset_arg}' (choose {', '.join(ROLE_TIERS)})", 2
        tmap = HARNESS_MODELS[h]
        rows = ["| Role | " + " | ".join(ROLE_TIERS) + " |", "|---|" + "---|" * len(ROLE_TIERS)]
        rows += [f"| {r} | " + " | ".join(tmap[ROLE_TIERS[p][r]] for p in ROLE_TIERS) + " |" for r, _, _ in MODEL_ROLES]
        suffix = f" harness={h}" if h != "claude" else ""
        return "\n".join(rows + [f"MODELS=PREVIEW preset={preset_arg}{suffix}"]), 0
    if not root:
        return "MODELS=ERROR not in a factory repo (no .factory.json here or above); `models --preset <name>` works anywhere", 3
    preset, plan, problems = model_plan(root, harness_arg)
    over = (factory_cfg(root).get("models") or {}) if root else {}
    over = over if isinstance(over, dict) else {}
    tiers = ROLE_TIERS.get(preset) or ROLE_TIERS["balanced"]
    lines = ["| Role | Tier | Model | Spawned as | What it does |", "|---|---|---|---|---|"]
    lines += [f"| {r} | {tiers[r]} | {plan[r]}{' (override)' if r in over else ''} | {a} | {d} |" for r, d, a in MODEL_ROLES]
    lines += [f"PROBLEM: {p}" for p in problems]
    if "haiku" in plan.values():
        lines.append("NOTE: haiku is cheapest, but its mistakes usually cost more in fix rounds than it saves")
    state = "ERROR" if problems else "OK"
    htxt = f" harness={h}" if h != "claude" else ""
    return "\n".join(lines + [f"MODELS={state} preset={preset}{htxt} " + " ".join(f"{r}={plan[r]}" for r, _, _ in MODEL_ROLES)]), 0 if state == "OK" else 1


ADAPTER_START = "<!-- mandos:start -->"
ADAPTER_END = "<!-- mandos:end -->"
# Pre-rename AGENTS.md block markers (replaced in-place with mandos markers on `adapter --write`).
LEGACY_ADAPTER_START = "<!-- jeserac:start -->"
LEGACY_ADAPTER_END = "<!-- jeserac:end -->"
HARNESS_NOTES = {
    "claude": "Claude Code reads `CLAUDE.md` (add `@AGENTS.md` if you keep custom rules in `AGENTS.md`) and loads `.factory/leader.md` on `SessionStart`. Portable `.agents/skills/factory-*/SKILL.md` skills let `agy`, Codex, OpenCode, Gemini CLI, and Cursor work side-by-side in the same repo.",
    "agy": "Google Antigravity (`agy` CLI / IDE / App) reads `AGENTS.md` and `GEMINI.md` (keep <=24 KB each) plus `.agents/skills/factory-*/SKILL.md` (`/factory-*`), and optional `.agents/hooks.json` (`adapter agy --write --hooks`). Subagents spawned via `invoke_subagent` get full role isolation (`implementer`, `reviewer`, `security-reviewer`, `ui-reviewer`, ...). Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
    "codex": "Codex reads `AGENTS.md` and `.agents/skills/factory-*/SKILL.md` (`/factory-*`) natively. Set `FACTORY_AGENT_ROLE=<role>` when spawning sub-sessions with hooks. Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
    "opencode": "OpenCode reads `AGENTS.md` and `.agents/skills/factory-*/SKILL.md` (`/factory-*`) natively. Subagent hooks honor `agent_id`/`agent_type` or `FACTORY_AGENT_ROLE=<role>`. Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
    "gemini": "Gemini CLI reads `AGENTS.md` (or `@AGENTS.md` in `GEMINI.md`) and `.agents/skills/factory-*/SKILL.md` (`/factory-*`), and `factory.py hook` speaks Gemini `BeforeTool`/`SessionStart`/`AfterAgent` JSON natively. Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
    "cursor": "Cursor reads `AGENTS.md` and `.agents/skills/factory-*/SKILL.md` (`/factory-*`), and `factory.py hook` speaks Cursor `beforeShellExecution` JSON natively. Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
    "generic": "Any agent harness that reads `AGENTS.md` and `.agents/skills/` (set `FACTORY_AGENT_ROLE=<role>` for sub-session hook isolation). Core enforcement runs in `gate.sh`, `.githooks/`, `box.sh`, and CI.",
}


def _text_outside_adapter(text):
    s = (text or "").replace("\r\n", "\n")
    for st_m, en_m in ((ADAPTER_START, ADAPTER_END), (LEGACY_ADAPTER_START, LEGACY_ADAPTER_END)):
        if st_m in s and en_m in s:
            a, b = s.index(st_m), s.index(en_m) + len(en_m)
            s = s[:a] + s[b:]
    return s.strip()


def _agy_hooks_spec():
    cmd_ss = ("python -I -B ../scripts/factory.py hook session_state "
              "|| python3 -I -B ../scripts/factory.py hook session_state "
              "|| py -3 -I -B ../scripts/factory.py hook session_state")
    cmd_gd = ("python -I -B ../scripts/factory.py hook guard "
              "|| python3 -I -B ../scripts/factory.py hook guard "
              "|| py -3 -I -B ../scripts/factory.py hook guard")
    return {
        "SessionStart": [{"type": "command", "command": cmd_ss, "timeout": 20}],
        "PreToolUse": [{
            "matcher": "run_command|write_file|write_to_file|create_file|edit_file|replace_file_content|multi_replace_file_content|invoke_subagent|send_message|ask_question",
            "hooks": [{"type": "command", "command": cmd_gd, "timeout": 30}],
        }],
    }


def adapter_cmd(root, harness_arg=None, write=False, hooks=False):
    """Render (or `--write` into `AGENTS.md` + portable `.agents/skills/`, plus optional `--hooks` `.agents/hooks.json`)
    the harness-neutral adapter block for `claude|agy|codex|gemini|cursor|generic`."""
    h = harness_name(root, harness_arg)
    if h not in HARNESSES:
        return f"ADAPTER=ERROR unknown harness '{h}' (choose {', '.join(HARNESSES)})", 2
    preset, plan, _ = model_plan(root, h)
    tiers = ROLE_TIERS.get(preset) or ROLE_TIERS["balanced"]
    tpl_path = root / "AGENTS.factory.md"
    if not tpl_path.is_file():
        tpl_path = Path(__file__).resolve().parent.parent / "AGENTS.factory.md"
    base = read(tpl_path).strip() if tpl_path.is_file() else "## Factory (mandos)\nRead `.factory/leader.md` and run `bash scripts/gate.sh <ID>` before every commit."
    model_rows = "\n".join(f"| {r} | {tiers[r]} | `{plan[r]}` |" for r, _, _ in MODEL_ROLES)
    block = (f"{ADAPTER_START}\n{base}\n\n"
             f"### Harness: `{h}` (preset: `{preset}`)\n"
             f"{HARNESS_NOTES[h]}\n\n"
             f"| Role | Tier | Model |\n|---|---|---|\n{model_rows}\n{ADAPTER_END}")
    if not write:
        return block + f"\n\nADAPTER=PREVIEW harness={h} preset={preset} target=AGENTS.md", 0
    dest = root / "AGENTS.md"
    if dest.is_symlink() or not _no_symlink_under(root, dest):
        return "ADAPTER=ERROR AGENTS.md is a symlink: refusing", 3
    if dest.is_file():
        cur = read(dest)
        nl = "\r\n" if "\r\n" in cur else "\n"
        cur_lf = cur.replace("\r\n", "\n")
        if ADAPTER_START in cur_lf and ADAPTER_END in cur_lf:
            a, b = cur_lf.index(ADAPTER_START), cur_lf.index(ADAPTER_END) + len(ADAPTER_END)
            updated = cur_lf[:a] + block + cur_lf[b:]
        elif LEGACY_ADAPTER_START in cur_lf and LEGACY_ADAPTER_END in cur_lf:
            a, b = cur_lf.index(LEGACY_ADAPTER_START), cur_lf.index(LEGACY_ADAPTER_END) + len(LEGACY_ADAPTER_END)
            updated = cur_lf[:a] + block + cur_lf[b:]
        else:
            updated = cur_lf.rstrip("\n") + ("\n\n" if cur_lf.strip() else "") + block + "\n"
        dest.write_bytes((updated.replace("\n", nl) if nl != "\n" else updated).encode("utf-8"))
        action = "UPDATED"
    else:
        write_lf(dest, block + "\n")
        action = "WRITTEN"
    synced_skills = 0
    for src_root in (root / ".claude" / "skills", Path(__file__).resolve().parent.parent / ".claude" / "skills"):
        if src_root.is_dir():
            for sk in sorted(src_root.glob("factory-*/SKILL.md")):
                dst_sk = root / ".agents" / "skills" / sk.parent.name / "SKILL.md"
                if _no_symlink_under(root, dst_sk):
                    dst_sk.parent.mkdir(parents=True, exist_ok=True)
                    write_lf(dst_sk, _render_portable_skill(read(sk), sk.parent.name))
                    synced_skills += 1
            break
    if not synced_skills and (root / ".agents" / "skills").is_dir():
        synced_skills = sum(1 for _ in (root / ".agents" / "skills").glob("factory-*/SKILL.md"))
    hooks_note = ""
    if hooks:
        hdest = root / ".agents" / "hooks.json"
        if not _no_symlink_under(root, hdest):
            return "ADAPTER=ERROR .agents/hooks.json traverses a symlink: refusing", 3
        cur_h = load_json(hdest) if hdest.is_file() else {}
        if cur_h is None:
            return "ADAPTER=ERROR .agents/hooks.json exists and is not valid JSON", 2
        cur_h["mandos-factory"] = _agy_hooks_spec()
        write_lf(hdest, json.dumps(cur_h, indent=2) + "\n")
        hooks_note = " hooks=.agents/hooks.json"
    sk_note = f" skills={synced_skills}(.agents/skills)" if synced_skills else ""
    return f"ADAPTER={action} harness={h} preset={preset} file=AGENTS.md{sk_note}{hooks_note} (review and approve via `python scripts/factory.py trust`)", 0


# ------------------------------------------------------------------ review quality: verifier noise, reviewer evals, cost trend

def unfmt(s):
    """Inverse of fmt(): '1.2M' -> 1200000, '34k' -> 34000, '750' -> 750."""
    s = (s or "").strip()
    try:
        return float(s[:-1]) * (1e6 if s[-1] == "M" else 1e3) if s and s[-1] in "Mk" else float(s or 0)
    except ValueError:
        return 0.0


def task_files(root, pattern):
    """Matching files in .tasks/ and every archived feature under .tasks/archive/."""
    t = root / ".tasks"
    return sorted(set(t.glob(pattern)) | set(t.glob("archive/**/" + pattern)))


VERIFY_ROW = re.compile(r"^\s*-\s*(?:F|#)?(\d+)\s+(CONFIRMED|REJECTED)\b", re.M)


def review_stats(root):
    """How noisy are the reviewers? Counts contested findings (`CONTEST:` in builders' notes), leader-waived false-alarm
    rounds (`WAIVED` in `.tasks/reviews.log`), and any historical `.verify.md` records."""
    kinds = {}
    for vf in task_files(root, "*.verify.md"):
        text = read(vf)
        src = re.search(r"of\s+`?(?:\.tasks/)?[\w.\-/]*?\.(review|sec)\.md", text)
        k = kinds.setdefault("security" if src and src.group(1) == "sec" else "review", {"files": 0, "confirmed": 0, "rejected": 0})
        k["files"] += 1
        for _, verdict in VERIFY_ROW.findall(text):
            k["confirmed" if verdict == "CONFIRMED" else "rejected"] += 1
    contested = sum(len(re.findall(r"(?m)^\s*-?\s*CONTEST:", read(p))) for p in task_files(root, "*.notes.md"))
    waived = sum(1 for r in _review_rows(root) if r[2] == "WAIVED")
    wtxt = f" waived={waived}" if waived else ""
    lines, tc, tr = ["| Reviewer | Verified files | Confirmed | Rejected (noise) | Noise |", "|---|---|---|---|---|"], 0, 0
    for name, k in sorted(kinds.items()):
        n = k["confirmed"] + k["rejected"]
        tc, tr = tc + k["confirmed"], tr + k["rejected"]
        lines.append(f"| {name} | {k['files']} | {k['confirmed']} | {k['rejected']} | {k['rejected'] * 100 // n if n else 0}% |")
    total = tc + tr
    if not total:
        return f"REVIEW-STATS=EMPTY no verified findings yet (.tasks/**/*.verify.md); contested={contested}{wtxt}", 0
    noise = tr * 100 // total
    hint = (" Noise above 30%: tighten REVIEW.md (what counts as Important here) before the next feature." if noise > 30 else "")
    return "\n".join(lines + ["", f"REVIEW-STATS=OK findings={total} confirmed={tc} rejected={tr} noise={noise}% contested={contested}{wtxt}.{hint}"]), 0


EVALS = "docs/review-evals.md"
EVAL_ROW = re.compile(r"^- (E\d+) (\S+) range=([0-9a-fA-F]{7,40})\.\.([0-9a-fA-F]{7,40}) expect=(\S+?) - (.+?)(?: \| found by: (.*?))?(?: \| runs: (.*))?$", re.M)


def review_eval(root, argv):
    """Escaped bugs become test cases for the reviewer itself. add / list / score."""
    p = root / EVALS
    text = read(p) if p.is_file() else "# Reviewer evals (leader-owned: every bug a review missed is a case the reviewer must catch next time)\n\n"
    cases = {m.group(1): m for m in EVAL_ROW.finditer(text)}
    sub = argv[1] if len(argv) > 1 else "list"
    if sub in ("add", "add-clean") and len(argv) >= 4:
        rng, what = argv[2], argv[3]
        m = re.match(r"^([0-9a-fA-F]{7,40})\.\.([0-9a-fA-F]{7,40})$", rng)
        w = re.match(r"^(\S+) - (.+)$", what) if sub == "add" else re.match(r"^(CLEAN - )?(\S.*)$", what.strip())
        if not m or not w:
            return ('EVAL=ERROR usage: review-eval add <base>..<head> "<file> - <what the reviewer should have flagged>" ["<found by>"]'
                    '   |   review-eval add-clean <base>..<head> "<why this change has no bug>"'), 2
        for sha in m.groups():
            if git(root, "cat-file", "-e", sha + "^{commit}")[0] != 0:
                return f"EVAL=ERROR {sha} is not a commit here", 2
        n = max([int(k[1:]) for k in cases] or [0]) + 1
        exp = w.group(1) if sub == "add" else "CLEAN"
        line = f"- E{n} {time.strftime('%Y-%m-%d')} range={rng} expect={exp} - {w.group(2)}" + (f" | found by: {argv[4]}" if sub == "add" and len(argv) > 4 else "")
        write_lf(p, text.rstrip("\n") + "\n" + line + "\n")
        return f"EVAL=ADDED E{n} file={EVALS}" + (" (a clean case: the reviewer should approve it)" if exp == "CLEAN" else ""), 0
    if sub == "score" and len(argv) >= 3:
        cid = argv[2]
        if cid not in cases:
            return f"EVAL=ERROR no case {cid} in {EVALS}", 2
        out = root / ".tasks" / f"eval-{cid}.review.md"
        if not out.is_file():
            return f"EVAL=ERROR {norm(out.relative_to(root))} missing: run the reviewer first (\"review eval {cid}\")", 2
        body = read(out)
        imp = section(body, "Findings") or ""
        exp = cases[cid].group(5)
        vf = root / ".tasks" / f"eval-{cid}.verify.md"   # the same second opinion a real review gets: does it keep a real bug?
        verdicts = dict(VERIFY_ROW.findall(read(vf))) if vf.is_file() else None
        if exp == "CLEAN":
            fm = last_file_verdict(body)
            flagged = bool(re.search(r"^\s*\d+\.\s+\S", imp, re.M)) or bool(fm and fm.group(1) == "CHANGES")
            word = "clean" if not flagged else "flagged" if verdicts is None else "flagged-kept" if "CONFIRMED" in verdicts.values() else "flagged-dropped"
            note = {"flagged": " (the reviewer flagged a change that has no bug)", "flagged-kept": " (flagged, and the verify step kept it)",
                    "flagged-dropped": " (the reviewer flagged it; the verify step threw the finding out)"}.get(word, "")
        else:
            names = (exp.lower(), Path(exp).name.lower())
            nums = [m.group(1) for m in re.finditer(r"^\s*(\d+)\.\s+(.*)$", imp, re.M) if any(n in m.group(2).lower() for n in names)]
            seen = [verdicts[n] for n in nums if verdicts and n in verdicts]
            word = ("missed" if not (nums or any(n in imp.lower() for n in names)) else "found" if not seen
                    else "kept" if "CONFIRMED" in seen else "dropped")
            note = " (the review found it and the verify step rejected it: a real bug was thrown away)" if word == "dropped" else ""
        res = f"{time.strftime('%Y-%m-%d')} {word}"
        old = cases[cid].group(0)
        new = old + (f", {res}" if " | runs: " in old else f" | runs: {res}")
        write_lf(p, text.replace(old, new, 1))
        return f"EVAL={word.upper()} {cid} expect={exp}{note}", 0
    if not cases:
        return f"EVAL=EMPTY no cases yet ({EVALS}); add one for every bug a review missed", 0
    lines, n = [], {k: 0 for k in ("ran", "found", "missed", "verified", "dropped", "clean", "clean_ran", "flagged", "still")}
    for cid, m in sorted(cases.items(), key=lambda x: int(x[0][1:])):
        last = (m.group(8) or "").split(",")[-1].strip()
        word = last.split()[-1] if last else ""
        if m.group(5) == "CLEAN":
            n["clean"] += 1
            n["clean_ran"] += bool(word)
            n["flagged"] += word.startswith("flagged")
            n["still"] += word == "flagged-kept"
        else:
            n["ran"] += bool(word)
            n["found"] += word in ("found", "kept", "dropped")
            n["missed"] += word == "missed"
            n["verified"] += word in ("kept", "dropped")
            n["dropped"] += word == "dropped"
        lines.append(f"- {cid} {m.group(3)[:9]}..{m.group(4)[:9]} {m.group(5)}: {m.group(6)[:80]} | last run: {last or 'never'}")
    if n["dropped"]:
        lines.append(f"The verify step rejected {n['dropped']} real bug(s) the review had found: tighten what REJECTED means in the reviewer's verify mode.")
    if n["flagged"]:
        lines.append(f"The reviewer flagged {n['flagged']} clean change(s): add what it mistook for a bug to REVIEW.md, \"Not worth a finding\".")
    if n["clean"] * 2 < len(cases) - n["clean"]:
        lines.append("Fewer than one clean case for every two bug cases: `review-eval add-clean <base>..<head> \"<why it has no bug>\"` "
                     "(a reviewed change that has run for weeks without a bug).")
    return "\n".join(lines + [f"EVAL=OK cases={len(cases)} ran={n['ran']} found={n['found']} missed={n['missed']} verified={n['verified']} "
                              f"dropped_by_verify={n['dropped']} clean_cases={n['clean']} clean_ran={n['clean_ran']} "
                              f"over_flagged={n['flagged']} flagged_after_verify={n['still']}"]), 0


def cost_trend(root):
    """One row per finished feature from its .cost.md (factory.py report): is the factory getting cheaper per task?"""
    rows = []
    for f in task_files(root, "*.cost.md"):
        t = read(f)
        rep = re.search(r"REPORT=OK .*?requests=(\d+).*?agent_min=(\d+)", t)
        if not rep:
            continue
        win = re.search(r"Window:\s*(\d{4}-\d{2}-\d{2})", t)
        out = sum(unfmt(m.group(1)) for m in re.finditer(r"(?m)^\|\s*[a-z ]+\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*([\d.]+[Mk]?)\s*\|", t))
        trows = re.findall(r"(?m)^\|\s*((?:T\d{2,}|[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+))\s*\|\s*\d+\s*\|\s*(\d+)\s*\|", t)
        n = len(trows) or 1
        fixes = sum(int(x) for _, x in trows)
        rows.append((win.group(1) if win else time.strftime("%Y-%m-%d", time.localtime(f.stat().st_mtime)),
                     f.name[:-len(".cost.md")], len(trows), int(rep.group(1)), int(rep.group(2)), out, fixes, n))
    if not rows:
        return "COST-TREND=EMPTY no .cost.md reports yet (ship writes one per feature)", 0
    rows.sort()
    lines = ["| Date | Feature | Tasks | Requests | Agent min | Output | Fix rounds | Min/task | Output/task |", "|---|---|---|---|---|---|---|---|---|"]
    for d, name, tasks, req, mins, out, fixes, n in rows:
        lines.append(f"| {d} | {name} | {tasks} | {req} | {mins} | {fmt(out)} | {fixes} | {mins / n:.1f} | {fmt(out / n)} |")
    per = [r[4] / r[7] for r in rows]
    msg = ""
    if len(per) >= 4:
        early, late = sorted(per[:len(per) // 2]), sorted(per[len(per) // 2:])
        e, l = early[len(early) // 2], late[len(late) // 2]
        msg = f" min_per_task: earlier median {e:.1f}, recent median {l:.1f} ({'cheaper' if l < e else 'costlier' if l > e else 'same'})"
    tot_tasks = sum(max(1, r[7]) for r in rows)
    tot_fixes = sum(r[6] for r in rows)
    reverts = sum(1 for s in git(root, "log", "-n", "200", "--format=%s")[1].splitlines()
                  if re.match(r'(?i)^revert(?:\(|:|\s+")', s.strip()))
    return "\n".join(lines + [f"COST-TREND=OK features={len(rows)}{msg} fix_per_task={tot_fixes / max(1, tot_tasks):.2f} reverts={reverts}"]), 0


# ------------------------------------------------------------------ export (the client's copy, without the kit)

EXPORT_ALWAYS = [".factory", ".claude", ".agents", ".agent", ".gemini", ".cursor", ".opencode", ".codex", ".impeccable", ".tasks", ".githooks", "docs/specs", "docs/feature-map.md", "docs/guardrails.md", "docs/review-evals.md", "docs/invariants.md", "docs/kit-notes.md", "CLAUDE.md",
                 "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".cursorrules", "REVIEW.md", ".worktreeinclude", ".mcp.json", ".factory.json"]
LEAK_RULES = [("AI attribution", r"(?i)\bclaude\b|\bantigravity\b|anthropic|co-authored-by|generated with"),
              ("kit path", r"\.tasks/|docs/specs/|\.factory/|\.claude/|\.agents/|\.agent/|\.gemini/|\.cursor/|\.opencode/|\.codex/"),
              ("kit result line", r"\b(?:GATE|VERDICT|DEVICE|WEB|ADVICE)=[A-Z]"),
              ("kit script", r"\bscripts/(?:gate|factory|hook|adb|device|web|launch-leader|selftest|box)\b|\bfactory\.py\b|\bgate\.(?:sh|cmd)\b|\bbox\.sh\b|\bdevice\.sh\b|\bweb\.sh\b")]
ID_IN_COMMENT = ("task ID in a comment", r"(?:#|//|/\*|<!--|\*)[^\n]*\b(?:T\d{2,}|FIX-\d+)\b")
ID_IN_MESSAGE = ("task ID in a commit message", r"\b(?:T\d{2,}|FIX-\d+)\b")
MSG_ID_STRIP = (r"regex:^(\w+(?:\([^)]*\))?!?:\s+)(?:T\d{2,}|[A-Z][A-Z0-9]*-\d+):?\s+==>\1"
                + "\n" + r"regex:^(?:T\d{2,}|[A-Z][A-Z0-9]*-\d+):?\s+==>")  # "feat(x): T03 y" -> "feat(x): y" (never strips lowercase "utf-8")


def export_paths(root):
    cfg = factory_cfg(root)
    man = load_json(root / MANIFEST)
    paths = set((man or {}).get("files") or LEGACY_KIT) | set(EXPORT_ALWAYS) | set(cfg.get("export_exclude") or [])
    keep = {norm(k).strip().strip("/") for k in cfg.get("export_keep") or []}
    out = []
    for p in sorted(paths):
        p = norm(p).strip().strip("/")
        p = p[2:] if p.startswith("./") else p
        if p and p not in keep:
            out.append(p)
    return out


def is_excluded(path, excl):
    path = norm(path).strip("/")
    return any(path == e or path.startswith(e + "/") for e in excl)


def leak_scan(out, mode, excl, allow):
    rules = [(n, re.compile(r)) for n, r in LEAK_RULES]
    allow_re = [re.compile(a) for a in allow]
    hits = []

    def check(where, text, extra):
        for name, rx in rules + [extra]:
            if rx.search(text) and not any(a.search(text) for a in allow_re):
                hits.append(f"{where}  [{name}] {text.strip()[:140]}")
                return

    cid, mid = (ID_IN_COMMENT[0], re.compile(ID_IN_COMMENT[1])), (ID_IN_MESSAGE[0], re.compile(ID_IN_MESSAGE[1]))
    if mode == "snapshot":
        for f in sorted(out.rglob("*")):
            rel = norm(f.relative_to(out))
            if not f.is_file() or rel.split("/")[0] == ".git":
                continue
            if is_excluded(rel, excl):
                hits.append(f"{rel}  [kit file] still present")
                continue
            data = f.read_bytes()
            if b"\0" in data[:8192]:
                continue
            for i, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
                check(f"{rel}:{i}", line, cid)
        return hits
    for p in sorted(set(filter(None, git_long(out, "log", "--all", "--format=", "--name-only")[1].splitlines()))):
        if is_excluded(p, excl):
            hits.append(f"{p}  [kit file] still in history")
    for rec in git_long(out, "log", "--all", "--format=%h%x1f%B%x1e")[1].split("\x1e"):
        if "\x1f" in rec:
            h, body = rec.split("\x1f", 1)
            for line in body.strip().splitlines():
                check(f"commit {h.strip()} message", line, mid)
    proc = subprocess.Popen(["git", "log", "--all", "-p", "--no-color", "--no-ext-diff", "-U0", "--format=%x1e%h"],
                            cwd=str(out), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    commit, fname = "", ""
    for raw in proc.stdout:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith("\x1e"):
            commit = line[1:]
        elif line.startswith("+++ "):
            fname = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+") and len(hits) < 500:
            check(f"commit {commit} {fname}", line[1:], cid)
    proc.wait()
    return hits


def export(root, out, mode="history", branch=None, test_cmd=None, message="Initial import"):
    import shutil
    import tarfile
    out = Path(out).resolve()
    r = root.resolve()
    if out == r or norm(out).lower().startswith(norm(r).lower().rstrip("/") + "/"):
        return "EXPORT=ERROR the export folder must be outside this repository", 3
    if out.exists() and any(out.iterdir()):
        return f"EXPORT=ERROR {norm(out)} exists and is not empty", 3
    if mode not in ("history", "snapshot", "squash"):
        return "EXPORT=ERROR --mode is history, snapshot or squash", 3
    branch = branch or git(root, "rev-parse", "--abbrev-ref", "HEAD")[1].strip()
    if git(root, "rev-parse", "--verify", "--quiet", branch + "^{commit}")[0] != 0:
        return f"EXPORT=ERROR no branch or commit {branch}", 3
    cfg, excl, notes = factory_cfg(root), export_paths(root), []
    if git(root, "status", "--porcelain", "--untracked-files=no")[1].strip():
        notes.append("note: uncommitted changes are not exported (only committed history is)")
    before = git_long(root, "rev-list", "--count", branch)[1].strip()
    tmp = Path(tempfile.mkdtemp(prefix="factory-export-"))
    try:
        if mode == "history":
            if run(["git", "filter-repo", "--version"])[0] != 0:
                return "EXPORT=ERROR git-filter-repo is missing: `pip install git-filter-repo`, or use --mode snapshot", 3
            rc, o = run(["git", "clone", "-q", "--no-local", "--single-branch", "--branch", branch, str(r), str(out)], timeout=1800)
            if rc != 0:
                return f"EXPORT=ERROR clone failed: {o.strip()[-300:]}", 3
            write_lf(tmp / "paths.txt", "".join(p + "\n" for p in excl))
            write_lf(tmp / "messages.txt", MSG_ID_STRIP + "\n")
            rc, o = run(["git", "filter-repo", "--invert-paths", "--paths-from-file", str(tmp / "paths.txt"),
                         "--replace-message", str(tmp / "messages.txt")], cwd=out, timeout=7200)
            if rc != 0:
                return f"EXPORT=ERROR git filter-repo failed: {o.strip()[-400:]}", 3
        else:
            rc, o = run(["git", "archive", "--format=tar", "-o", str(tmp / "src.tar"), branch], cwd=r, timeout=1800)
            if rc != 0:
                return f"EXPORT=ERROR git archive failed: {o.strip()[-300:]}", 3
            out.mkdir(parents=True, exist_ok=True)
            with tarfile.open(tmp / "src.tar") as tar:
                members = [m for m in tar.getmembers() if (m.isfile() or m.isdir()) and not is_excluded(m.name, excl)
                           and not m.name.startswith("/") and ".." not in Path(m.name).parts]
                tar.extractall(out, members=members, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
            if mode == "squash":
                name = git(root, "config", "user.name")[1].strip() or "export"
                email = git(root, "config", "user.email")[1].strip() or "export@localhost"
                ident = ["-c", f"user.name={name}", "-c", f"user.email={email}", "-c", "core.hooksPath=.git/hooks"]
                for args in (["init", "-q", "-b", branch.split("/")[-1]], [*ident, "add", "-A"], [*ident, "commit", "-q", "-m", message]):
                    rc, o = run(["git", *args], cwd=out, timeout=600)
                    if rc != 0:
                        return f"EXPORT=ERROR git {args[-1] if args else ''} failed in the export: {o.strip()[-300:]}", 3
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    hits = leak_scan(out, mode, excl, cfg.get("export_allow") or [])
    after = git_long(out, "rev-list", "--count", "HEAD")[1].strip() if (out / ".git").is_dir() else "-"
    test = ""
    if test_cmd:
        rc, o = run(["bash", "-c", test_cmd], cwd=out, timeout=7200)
        test = f" test={'PASS' if rc == 0 else 'FAIL'}"
        notes.append(f"test `{test_cmd}`: exit {rc}\n" + o.strip()[-1500:])
    rep = out.parent / (out.name + ".export.txt")
    write_lf(rep, "\n".join([f"export of {norm(r)} ({branch}) -> {norm(out)}, mode={mode}",
                             "removed paths:", *("  " + p for p in excl), *notes,
                             f"leaks ({len(hits)}):", *("  " + h for h in hits)]) + "\n")
    lines = notes[:1] + ["LEAK " + h for h in hits[:25]] + ([f"... {len(hits) - 25} more in the report"] if len(hits) > 25 else [])
    status = "FAIL" if hits or test.endswith("FAIL") else "OK"
    lines.append(f"EXPORT={status} mode={mode} commits={after}/{before} paths_removed={len(excl)} leaks={len(hits)}{test} "
                 f"out={norm(out)} report={norm(rep)}" + ("  (don't hand this over: fix or add to export_allow, then export again)" if status == "FAIL" else ""))
    return "\n".join(lines), 0 if status == "OK" else 1


# ------------------------------------------------------------------ report (cost per role and task)

ROLE = {"implementer": "builder", "fork": "builder", "reviewer": "reviewer", "security-reviewer": "security reviewer",
        "ui-reviewer": "ui reviewer", "device-tester": "device tester", "web-tester": "web tester",
        "advisor": "advisor", "researcher": "researcher", "challenger": "challenger"}
TASKFILE_RE = re.compile(
    r"\.tasks/(?!(?:AUTOPILOT|STATE|DECISIONS|REALITY|TODO|LAUNCH|CARRY|ADHOC|PRECOMMIT|PREMERGE|INIT)\.md\b)([A-Za-z0-9][A-Za-z0-9_-]*)\.md\b",
    re.I,
)


def utc_bound(s, end=False):
    """'2026-10-21' or an ISO time -> transcript-style UTC string ('...Z') for string comparison."""
    from datetime import datetime, timezone
    if not s:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s + ("T23:59:59.999Z" if end else "T00:00:00.000Z")
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    except Exception:
        return None


def minutes(a, b):
    from datetime import datetime
    try:
        return (datetime.fromisoformat(b.replace("Z", "+00:00")) - datetime.fromisoformat(a.replace("Z", "+00:00"))).total_seconds() / 60
    except Exception:
        return 0.0


def scan_transcript(path, since=None, until=None):
    usage, stamps, prompt = {}, [], None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            ts = d.get("timestamp") if isinstance(d, dict) else None
            if not isinstance(ts, str) or (since and ts < since) or (until and ts > until):
                continue
            stamps.append(ts)
            m = d.get("message") if isinstance(d.get("message"), dict) else {}
            if d.get("type") == "assistant" and isinstance(m.get("usage"), dict):
                usage[m.get("id") or d.get("requestId") or d.get("uuid")] = (m["usage"], m.get("model") or "?")  # one reply = many lines
            elif prompt is None and d.get("type") == "user":
                c = m.get("content")
                if isinstance(c, str):
                    prompt = c[:4000]
                elif isinstance(c, list):
                    prompt = next((str(b.get("text"))[:4000] for b in c if isinstance(b, dict) and b.get("type") == "text"), None)
    t = {"requests": len(usage), "in": 0, "cache_read": 0, "cache_write": 0, "out": 0, "ctx_max": 0, "models": {}}
    for u, model in usage.values():
        i, cr, cw, o = (int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"))
        t["in"] += i
        t["cache_read"] += cr
        t["cache_write"] += cw
        t["out"] += o
        t["ctx_max"] = max(t["ctx_max"], i + cr + cw)
        t["models"][model] = t["models"].get(model, 0) + 1
    stamps.sort()
    t["wall"] = minutes(stamps[0], stamps[-1]) if stamps else 0.0
    t["active"] = sum(min(minutes(a, b), 5.0) for a, b in zip(stamps, stamps[1:]))  # gaps over 5 min are idle
    t["first"] = stamps[0] if stamps else None
    return t, prompt


def transcript_dirs(root):
    base = claude_home() / "projects"
    key = re.sub(r"[^A-Za-z0-9]", "-", str(root.resolve())).lower()  # how Claude Code names a project's folder
    if not base.is_dir():
        return []
    return sorted(d for d in base.iterdir() if d.is_dir() and (d.name.lower() == key or d.name.lower().startswith(key + "--")))


def fmt(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(int(n))


SESSIONS_LOG = ".tasks/sessions.jsonl"


def log_session_cmd(root, argv):
    """Append one harness-neutral session record to `.tasks/sessions.jsonl` so `report` and `cost-trend` work outside Claude Code."""
    role = (opt(argv, "--role") or "").strip().lower()
    valid_roles = {"leader", "builder", "reviewer", "security reviewer", "ui reviewer", "device tester", "web tester",
                   "advisor", "researcher", "challenger", "other"}
    role = ROLE.get(role, role)
    if role not in valid_roles:
        return f"SESSION=ERROR usage: log-session --role <{'|'.join(sorted(valid_roles))}> --in <n> --out <n> [--task <ID>] [--model <m>] [--wall <sec>] [--requests <n>] [--fix]", 2
    try:
        tok_in = max(0, int(opt(argv, "--in", "0")))
        tok_out = max(0, int(opt(argv, "--out", "0")))
        reqs = max(1, int(opt(argv, "--requests", "1")))
        wall_s = max(0.0, float(opt(argv, "--wall", "0")))
    except ValueError:
        return "SESSION=ERROR --in, --out, --requests, and --wall must be numbers", 2
    rec = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "role": role,
        "task": (opt(argv, "--task") or "-").strip() or "-",
        "model": (opt(argv, "--model") or "?").strip() or "?",
        "requests": reqs,
        "in": tok_in,
        "cache_read": max(0, int(opt(argv, "--cache-read", "0") or 0)),
        "cache_write": max(0, int(opt(argv, "--cache-write", "0") or 0)),
        "out": tok_out,
        "wall_s": wall_s,
        "fix": "--fix" in argv,
    }
    p = root / SESSIONS_LOG
    if (root / ".tasks").is_symlink() or p.is_symlink():
        return "SESSION=ERROR .tasks/sessions.jsonl is a symlink: refusing", 3
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
    return f"SESSION=LOGGED role={role} task={rec['task']} out={tok_out} file={SESSIONS_LOG}", 0


def scan_generic_sessions(path, since=None, until=None):
    """Read harness-neutral `.tasks/sessions.jsonl` entries into `(sessions_count, agents_list)` for `report()`."""
    agents, sessions = [], 0
    if not path.is_file():
        return 0, []
    for line in read(path).splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        ts = str(d.get("ts") or "")
        if (since and ts and ts < since) or (until and ts and ts > until):
            continue
        role = str(d.get("role") or "other")
        task = str(d.get("task") or "-")
        fix = bool(d.get("fix"))
        reqs = max(1, int(d.get("requests") or 1))
        tok_in = int(d.get("in") or 0)
        cr = int(d.get("cache_read") or 0)
        cw = int(d.get("cache_write") or 0)
        tok_out = int(d.get("out") or 0)
        wall_m = float(d.get("wall_s") or 0.0) / 60.0
        mdl = str(d.get("model") or "?")
        tot = {"requests": reqs, "in": tok_in, "cache_read": cr, "cache_write": cw, "out": tok_out,
               "ctx_max": tok_in + cr + cw, "models": {mdl: reqs}, "wall": wall_m, "active": wall_m, "first": ts or None}
        if role == "leader":
            sessions += 1
        agents.append((role, task, fix, tot))
    if agents and sessions == 0:
        sessions = 1
    return sessions, agents


def report(root, dirs=None, since=None, until=None):
    if since == "base":
        st = status(root)
        since = git(root, "show", "-s", "--format=%cI", st["base"])[1].strip() if st.get("base") else None
    since, until = utc_bound(since), utc_bound(until, end=True)
    dirs = [Path(d) for d in dirs] if dirs else transcript_dirs(root)
    agents = []  # (role, task, fix, totals)
    sessions = 0
    for d in dirs:
        for main_f in sorted(d.glob("*.jsonl")):
            tot, _ = scan_transcript(main_f, since, until)
            sub = d / main_f.stem
            subs = []
            for af in sorted(sub.rglob("agent-*.jsonl")) if sub.is_dir() else []:
                at, prompt = scan_transcript(af, since, until)
                if not at["requests"]:
                    continue
                meta = load_json(af.with_name(af.stem + ".meta.json")) or {}
                atype = str(meta.get("agentType") or ("workflow" if "workflows" in af.parts else "other")).split(":")[-1]
                desc = str(meta.get("description") or "")
                m = ID_RE.search(desc) or TASKFILE_RE.search(prompt or "")
                fix = bool(re.search(r"(?i)fix round", desc + " " + (prompt or "")[:400]))
                subs.append((ROLE.get(atype, "other"), m.group(1) if m else "-", fix, at))
            if tot["requests"] or subs:
                sessions += 1
                agents.append(("leader", "-", False, tot))
                agents += subs
    gsess, gagents = scan_generic_sessions(root / SESSIONS_LOG, since, until)
    sessions += gsess
    agents += gagents
    if not agents:
        return f"REPORT=EMPTY no transcripts in {', '.join(norm(d) for d in dirs) or norm(claude_home() / 'projects')} (or {SESSIONS_LOG}) for this window", 0
    order = ["leader", "builder", "reviewer", "security reviewer", "ui reviewer", "device tester", "web tester",
             "advisor", "researcher", "challenger", "other"]
    roles = {}
    for role, _, _, t in agents:
        r = roles.setdefault(role, {"n": 0, "requests": 0, "in": 0, "cache_read": 0, "cache_write": 0, "out": 0, "wall": 0.0, "active": 0.0, "ctx_max": 0, "models": {}})
        r["n"] += 1
        for k in ("requests", "in", "cache_read", "cache_write", "out", "wall", "active"):
            r[k] += t[k]
        r["ctx_max"] = max(r["ctx_max"], t["ctx_max"])
        for mdl, c in t["models"].items():
            r["models"][mdl] = r["models"].get(mdl, 0) + c
    sub_wall = sum(t["wall"] for role, _, _, t in agents if role != "leader")
    sources = [d.name for d in dirs] + ([SESSIONS_LOG] if gagents else [])
    lines = [f"# Cost report: {root.name}", "",
             f"Window: {since or 'all'} .. {until or 'now'} · sessions: {sessions} · transcripts: {', '.join(sources)}", "",
             "| Role | Agents | Requests | Output | Cache read | Cache write | Uncached in | Avg context | Wall min | Active min |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for role in sorted(roles, key=lambda x: order.index(x) if x in order else 99):
        r = roles[role]
        ctx = (r["in"] + r["cache_read"] + r["cache_write"]) / max(1, r["requests"])
        wall = "-" if role == "leader" else f"{r['wall']:.0f}"
        lines.append(f"| {role} | {r['n']} | {r['requests']} | {fmt(r['out'])} | {fmt(r['cache_read'])} | {fmt(r['cache_write'])} | "
                     f"{fmt(r['in'])} | {fmt(ctx)} | {wall} | {r['active']:.0f} |")
    lead = roles.get("leader", {})
    lines += ["", f"Leader context per request: avg {fmt((lead.get('in', 0) + lead.get('cache_read', 0) + lead.get('cache_write', 0)) / max(1, lead.get('requests', 0)))}, "
                  f"max {fmt(lead.get('ctx_max', 0))}. Subagents: {sub_wall:.0f} agent-minutes (wall)."
                  + "".join(f" {role}: {roles[role]['wall'] / max(sub_wall, 1e-9) * 100:.0f}%." for role in order[1:] if role in roles and sub_wall)]
    tasks = {}
    for role, task, fix, t in agents:
        if task == "-":
            continue
        k = tasks.setdefault(task, {"builders": 0, "fix": 0, "reviews": 0, "device": 0, "wall": 0.0, "out": 0})
        k["builders"] += role == "builder"
        k["fix"] += role == "builder" and fix
        k["reviews"] += role in ("reviewer", "security reviewer", "ui reviewer")
        k["device"] += role in ("device tester", "web tester")
        k["wall"] += t["wall"]
        k["out"] += t["out"]
    if tasks:
        lines += ["", "| Task | Builders | Fix rounds | Reviews | Device runs | Agent min | Output |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {k} | {v['builders']} | {v['fix']} | {v['reviews']} | {v['device']} | {v['wall']:.0f} | {fmt(v['out'])} |" for k, v in sorted(tasks.items())]
    models = {}
    for r in roles.values():
        for mdl, c in r["models"].items():
            models[mdl] = models.get(mdl, 0) + c
    lines += ["", "Models (requests): " + ", ".join(f"{m} {c}" for m, c in sorted(models.items(), key=lambda x: -x[1]))]
    _, tel_compact, _, _ = telemetry_summary(root, since=since, until=until)
    if tel_compact:
        lines += ["", "## Kit telemetry & hotspots"] + tel_compact
    total_req = sum(r["requests"] for r in roles.values())
    lines.append(f"REPORT=OK sessions={sessions} agents={len(agents) - sessions} requests={total_req} "
                 f"leader_ctx_avg={fmt((lead.get('in', 0) + lead.get('cache_read', 0) + lead.get('cache_write', 0)) / max(1, lead.get('requests', 0)))} agent_min={sub_wall:.0f}")
    return "\n".join(lines), 0


# ------------------------------------------------------------------ invariants: the test behind each rule, seen failing, kept on record

INV_LEDGER = "docs/invariants.md"
INV_HEAD = ("# Invariants (written by `python scripts/factory.py invariants record <feature>` at ship; don't edit by hand)\n"
            "# One line per rule that must hold for every input: its test, the files it protects, the day the test was last seen\n"
            "# failing with the protection removed, and the commit it was last confirmed on. `factory.py invariants status` says\n"
            "# which lines are stale (the protected files changed since).\n")
INV_LINE = re.compile(r"^\s*-\s*\**(I\d+)\**\s*:\s*(.+)$", re.M)
INV_TARGET = re.compile(r"(?:->|→)\s*([^`]*?)`([^`]+)`(.*)$")
INV_FORMS = {"property test": "property", "exhaustive test": "exhaustive", "model check": "model"}
INV_ROW = re.compile(r"^- (\S+) (I\d+) \| (\w+) \| `([^`]+)` @ (\S+) \| covers: (.*?) \| red: (\S+) \| confirmed: ([0-9a-f]{7,40})[ \t]*$", re.M)
INV_FIX = ("draw generated inputs (fast-check, hypothesis, or a seeded generator in the same file), or write `exhaustive test` "
           "in the spec line and assert how many cases the test went through")
GEN_RE = re.compile(r"\bfc\s*\.\s*\w|fast-check|\b(?:it|test)\.prop\b|@given\b|\bhypothesis\b|\bst\.\w+\(")
SEED_RE = re.compile(r"(?i)\w*seed\w*|mulberry|xorshift|\bprng\b|Math\.imul|random\.Random\(|default_rng\(|RandomState\(")
SRC_TEST_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".py")
DEF_RE = re.compile(r"^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s*\*?\s*([A-Za-z_$][\w$]*)"
                    r"|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*[=:]|def\s+([A-Za-z_]\w*)\s*\(|([A-Za-z_]\w*)\s*(?::[^=\n]+)?=(?!=))")
FAIL_MARK = re.compile(r"✕|✖|×|✗|✘|●|\bFAIL(?:ED|URE)?\b|\bfailed\b|\bnot ok\b|^\s*\d+\)\s")  # jest, vitest, node:test, pytest, go, cargo, TAP, mocha
MODEL_PATH = re.compile(r"(?![-/.])[\w./\-]+\.tla")
DEAD_ACTION = re.compile(r"^<(\w+) line \d+, col \d+ to line \d+, col \d+ of module [^>]*>: 0:0[ \t]*$", re.M)


def spec_invariants(text):
    """The `## Invariants` lines of a spec that name a test: id, form (property | exhaustive | model | ''), test, task, covers."""
    out = []
    for m in INV_LINE.finditer(section(text, "Invariants") or ""):
        t = INV_TARGET.search(m.group(2))
        if not t:
            continue
        said = " ".join(t.group(1).lower().split())
        par = re.match(r"\s*\(([^)]*)\)", t.group(3))
        task = ID_RE.search(par.group(1)) if par else None
        cov = re.search(r"\bcovers:\s*(.+)$", t.group(3))
        out.append({"id": m.group(1), "form": next((v for k, v in INV_FORMS.items() if said.endswith(k)), ""), "test": t.group(2).strip(),
                    "task": task.group(1) if task else "",
                    "covers": [c.strip().strip("`") for c in re.split(r"[,;]\s*", cov.group(1)) if c.strip()] if cov else []})
    return out


def test_sources(root):
    return [p for p in git(root, "ls-files", "-co", "--exclude-standard")[1].splitlines()
            if p.endswith(SRC_TEST_EXT) and TEST_FILE_RE.search(p) and (root / p).is_file()]


def _indent(line):
    return len(line) - len(line.lstrip(" \t"))


def block_at(lines, i):
    """The block that starts on line i, read by indentation: it ends before the next line that is indented no deeper and
    doesn't close it. For a Python `def`, the decorators directly above (`@given(...)`) belong to it."""
    ind, j = _indent(lines[i]), i + 1
    while j < len(lines) and not (lines[j].strip() and _indent(lines[j]) <= ind and not re.match(r"\s*[)\]}]", lines[j])):
        j += 1
    k = i
    if re.match(r"\s*(?:async\s+)?def\s", lines[i]):
        top = i
        while top > 0 and lines[top - 1].strip() and (_indent(lines[top - 1]) > ind or re.match(r"\s*[@)\]}]", lines[top - 1])):
            top -= 1
        k = next((n for n in range(top, i) if _indent(lines[n]) == ind and lines[n].lstrip().startswith("@")), i)
    return "\n".join(lines[k:j])


def test_names(name):
    """How a test called `name` may be spelled as a Python function: itself, its words joined by `_`, and that with `test_` in front."""
    slug = re.sub(r"\W+", "_", name.strip().lower()).strip("_")
    return [n for n in dict.fromkeys([name.strip(), slug, "test_" + slug]) if re.fullmatch(r"[A-Za-z_]\w*", n)]


JS_TEST_RE = re.compile(r"^[ \t]*(?:it|test)(?:\.\w+)*(?:\([^\n]*?\))?\s*\(\s*(['\"`])((?:\\.|(?!\1)[^\\\n])*)\1", re.M)


def _norm_test_title(s):
    return re.sub(r"[\s_-]+", " ", (s or "").strip().lower()).strip()


def find_test(text, name):
    """Line indexes (0-based) of the tests called `name` in one file: jest / vitest `it(...)` / `test(...)`, or a pytest function."""
    want = name.strip()
    want_norm = _norm_test_title(want)
    exact, loose = [], []
    for m in JS_TEST_RE.finditer(text):
        title = re.sub(r"\\(['\"`\\])", r"\1", m.group(2)).strip()
        if title == want:
            exact.append(text.count("\n", 0, m.start()))
        elif want_norm and _norm_test_title(title) == want_norm:
            loose.append(text.count("\n", 0, m.start()))
    found = list(exact)
    names = test_names(name)
    if names:
        py = re.compile(r"^[ \t]*(?:async\s+)?def\s+(?:" + "|".join(map(re.escape, names)) + r")\s*\(", re.M)
        found += [text.count("\n", 0, m.start()) for m in py.finditer(text)]
    if not found and loose:
        found = loose
    return sorted(set(found))


def with_helpers(lines, defs, text, seen, depth=0):
    """`text` and the same-file definitions it names, followed through at most four levels."""
    out = [text]
    if depth < 4:
        for name in sorted(set(re.findall(r"[A-Za-z_$][\w$]*", text))):
            if name in defs and name not in seen:
                seen.add(name)
                out += with_helpers(lines, defs, block_at(lines, defs[name]), seen, depth + 1)
    return out


def counts_cases(body):
    """Does an exhaustive test say how many cases it went through? A length it asserts, or a counter it increments and asserts."""
    if re.search(r"\.toHaveLength\(|expect\(\s*[^()\n]*?\.(?:length|size)\s*\)\s*\.\s*to(?:Be|Equal|StrictEqual)\("
                 r"|assert\s+len\([^\n]*?\)\s*==|assertEqual\(\s*len\(", body):
        return True
    for m in re.finditer(r"expect\(\s*([A-Za-z_$][\w$]*)\s*\)\s*\.\s*to(?:Be|Equal|StrictEqual)\(|assert\s+([A-Za-z_]\w*)\s*==", body):
        n = re.escape(m.group(1) or m.group(2))
        if re.search(n + r"\s*\+\+|\+\+\s*" + n + r"\b|" + n + r"\s*\+=\s*\d|" + n + r"\s*=\s*" + n + r"\s*\+", body):
            return True
    return False


def judge_invariants(root, items):
    """Find each invariant's test by name and check that it has the form the spec declares. One result per item: ok, where, why."""
    files, cache, out = test_sources(root), {}, []
    for it in items:
        r = dict(it, ok=False, where="", why="")
        out.append(r)
        if it["form"] == "model":
            p = it["test"]
            if MODEL_PATH.fullmatch(p) and ".." not in p and (root / p).is_file():
                r.update(ok=True, where=p)
            else:
                r["why"] = "not found: a model is a path inside the repository that ends in .tla (letters, digits, . _ - / only)"
            continue
        hits = []
        for f in files:
            if f not in cache:
                try:
                    cache[f] = read(root / f)
                except OSError:
                    cache[f] = ""
            hits += [(f, i) for i in find_test(cache[f], it["test"])]
        if not hits:
            r["why"] = "not found: no test with exactly this name in the test files"
            continue
        if len(hits) > 1:
            r["why"] = "ambiguous: the name matches " + ", ".join(f"{f}:{i + 1}" for f, i in hits[:6])
            continue
        f, i = hits[0]
        lines = cache[f].splitlines()
        body, ind, defs = block_at(lines, i), _indent(lines[i]), {}
        for k, line in enumerate(lines):  # helpers of the enclosing scopes only: another test's own variables don't count
            d = DEF_RE.match(line)
            if d and k != i and _indent(line) <= ind and (d.group(4) is None or _indent(line) == 0):
                defs.setdefault(next(g for g in d.groups() if g), k)
        r["where"] = f"{f}:{i + 1}"
        if it["form"] == "exhaustive":
            r["ok"] = counts_cases(body)
            r["why"] = "" if r["ok"] else ("declared `exhaustive test`, but the test asserts no case count (a counter it increments, "
                                           "or the length of the cases it looped over)")
        else:
            whole = "\n".join(with_helpers(lines, defs, body, set()))
            r["ok"] = bool(GEN_RE.search(whole) or SEED_RE.search(whole))
            r["why"] = "" if r["ok"] else "it only loops over values written in the test: " + INV_FIX
    return out


def red_mac(key, spec, inv, test, tree):
    import hashlib
    return mac_hex(key, f"red {spec} {inv} {hashlib.sha256(test.encode('utf-8')).hexdigest()[:16]} {tree}")


def red_seen(root, spec, inv, test, tid=None):
    """The newest day this invariant's test was seen failing, from the signed lines `gate.sh --red` writes (.tasks/<ID>.red), or ''."""
    key, best = gate_key(), ""
    for f in ([root / ".tasks" / f"{tid}.red"] if tid else task_files(root, "*.red")):
        for line in (read(f).splitlines() if f.is_file() else []):
            p = line.split()
            if key and len(p) == 5 and p[0] == spec and p[1] == inv and mac_ok(red_mac(key, spec, inv, test, p[2]), p[4]):
                best = max(best, p[3])
    return best


def gate_spec(root, name, mode):
    """The spec a gate run answers to: --full <feature> is docs/specs/<feature>.md; a task names it on its `Spec:` line (or in
    `Read first:`); else the open feature of .tasks/STATE.md. None when nothing says (a worktree without either)."""
    if mode == "full" and (root / "docs" / "specs" / f"{name}.md").is_file():
        return root / "docs" / "specs" / f"{name}.md"
    cands = []
    tf = root / ".tasks" / f"{name}.md"
    if tf.is_file():
        head = read(tf)
        cands += re.findall(r"^Spec:\s*`?([^\s`]+\.md)", head, re.M) + re.findall(r"^Read first:[^\n]*?(docs/specs/[\w.\-/]+\.md)", head, re.M)
    _, spec_rel, _ = state_feature(root)
    if spec_rel:
        cands.append(spec_rel)
    return next((root / c for c in cands if ".." not in c and not os.path.isabs(c) and (root / c).is_file()), None)


def gate_items(root, name, mode):
    """(spec, invariants this gate run answers for): the ones that name the task (every one with --full), plus the task file's
    `Re-prove: docs/specs/<older>.md I1, I2` lines."""
    spec = gate_spec(root, name, mode)
    items = []
    if spec:
        rel = norm(spec.relative_to(root))
        items = [dict(i, spec=rel) for i in spec_invariants(read(spec)) if mode == "full" or i["task"] == name]
    tf = root / ".tasks" / f"{name}.md"
    if mode != "full" and tf.is_file():
        for m in re.finditer(r"^Re-prove:\s*(.+)$", read(tf), re.M):
            for sp, ids in re.findall(r"([^\s,;`]+\.md)`?\s+((?:I\d+\b[,\s]*)+)", m.group(1)):
                if ".." not in sp and not os.path.isabs(sp) and (root / sp).is_file():
                    want = set(re.findall(r"I\d+", ids))
                    items += [dict(i, spec=norm(sp)) for i in spec_invariants(read(root / sp)) if i["id"] in want]
    return spec, items


def model_runs(log_text):
    """{model path: (exit status, output)} from the gate log's `----- model check: <path> -----` ... `----- model end: <path> rc=<n> -----`."""
    return {m.group(1): (int(m.group(3)), m.group(2)) for m in
            re.finditer(r"^----- model check: (\S+) -----\n(.*?)^----- model end: \1 rc=(\d+) -----$", log_text, re.M | re.S)}


def task_sec(root, name):
    """Security level (S0/S1/S2) from `.tasks/<name>.md` header, defaulting to S0."""
    tf = root / ".tasks" / f"{name}.md"
    if not tf.is_file():
        return "S0"
    m = re.search(r"\bsec:\s*(S[012])\b", read(tf)[:500], re.I)
    return m.group(1).upper() if m else "S0"


def invariants_gate(root, name, mode, log, tree):
    """The gate's question after its command ran. task / full: does every invariant's test have its declared form (and, for a task,
    was it seen failing)? red: which of them does this deliberately broken run show failing? Last line is the verdict."""
    spec, items = gate_items(root, name, mode)
    if not spec and not items:
        return "invariant check: no spec (no `Spec:` line in the task file, no open feature in .tasks/STATE.md)\nINVARIANTS=SKIP checked=0", 0
    if not items:
        if mode == "red":
            sp_name = norm(spec.relative_to(root)) if spec else "active spec"
            hint = (f"NOTE {name}: no `## Invariants` line in {sp_name} names ({name}), and .tasks/{name}.md has no `Re-prove:` line — "
                    f"Acceptance / Threat-note unit tests do not use --red (run `bash scripts/gate.sh {name}` directly, or add `({name})` "
                    f"to the spec's `## Invariants` line / `Re-prove: <spec> I<n>` to .tasks/{name}.md)")
            return f"{hint}\nRED=FAIL missing=\"no invariant names {name}\"", 1
        return "INVARIANTS=OK checked=0", 0
    text = read(log) if log and Path(log).is_file() else ""
    runs, lines, missing = model_runs(text), [], []

    def miss(it, why):
        lines.append(f"FAIL {it['id']} `{it['test']}`" + (f" ({it['where']})" if it.get("where") else "") + f": {why}")
        missing.append(f"{it['id']}: {it['test']}".replace('"', "'"))

    if mode == "red":
        key, proved = gate_key(), []
        for it in items:
            if it["form"] == "model":
                rc, out = runs.get(it["test"], (0, ""))
                red = rc in (12, 13) or (rc != 0 and re.search(r"is violated|were violated", out))
                why = "the model check found no violation in this run"
            else:
                cands = [it["test"]] + test_names(it["test"])
                slug = re.sub(r"\W+", "_", it["test"].strip().lower()).strip("_")
                red = any(n in l and FAIL_MARK.search(l.replace(n, "")) and not re.search(r"(?i)skip|todo|xfail|pending", l.replace(n, ""))
                          for l in text.splitlines() for n in cands)
                if not red and len(slug) >= 3:
                    for l in text.splitlines():
                        pad = "_" + re.sub(r"\W+", "_", l.lower()).strip("_") + "_"
                        tok = next((m for m in (f"_{slug}_", f"_test_{slug}_") if m in pad), None)
                        if tok and FAIL_MARK.search(l) and not re.search(r"skip|todo|xfail|pending", pad.replace(tok, "_")):
                            red = True
                            break
                why = "the gate log doesn't show this test failing (the run stopped before the tests, or the test passes without the protection)"
            if red and key:
                proved.append(it)
            else:
                miss(it, why if key else "no gate key yet (run the gate once)")
        if proved:
            with open(root / ".tasks" / f"{name}.red", "a", encoding="utf-8", newline="\n") as f:
                for it in proved:
                    f.write(f"{it['spec']} {it['id']} {tree} {time.strftime('%Y-%m-%d')} {red_mac(key, it['spec'], it['id'], it['test'], tree)}\n")
        if missing:
            return "\n".join(lines + ["RED=FAIL " + (f"proved={','.join(i['id'] for i in proved)} " if proved else "") + f"missing=\"{'; '.join(missing)}\""]), 1
        return f"RED=OK proved={','.join(i['id'] for i in proved)}", 0
    red_cfg = factory_cfg(root).get("invariant_red")
    tf = root / ".tasks" / f"{name}.md"
    has_reprove = tf.is_file() and bool(re.search(r"^Re-prove:", read(tf), re.M))
    if red_cfg is True:
        need_red = mode == "task"
    elif red_cfg is False:
        need_red = False
    else:  # default: opt-in for S0, required for S1/S2 security-critical tasks and explicit Re-prove tasks
        need_red = mode == "task" and (task_sec(root, name) in ("S1", "S2") or has_reprove)
    res = judge_invariants(root, items)
    for r in res:
        if not r["ok"]:
            miss(r, r["why"])
            continue
        if r["form"] == "model":
            rc, out = runs.get(r["test"], (None, ""))
            dead = DEAD_ACTION.findall(out)
            if rc != 0:
                miss(r, "the model was not checked in this run" if rc is None else f"the model check failed (exit status {rc}): its output is in the log above")
                continue
            if dead:
                miss(r, f"action(s) never fired: {', '.join(dead)}. The check passes without exercising them: fix the model or its constants, or remove the action")
                continue
        if need_red and not red_seen(root, r["spec"], r["id"], r["test"], name):
            miss(r, f"never seen failing. Remove the protection (or write the test before it), run `bash scripts/gate.sh --red {name}`, "
                    "then put the protection back: a test that can't fail proves nothing")
            continue
        lines.append(f"ok   {r['id']} `{r['test']}` {r['where']} ({r['form'] or 'property'})")
    if missing:
        return "\n".join(lines + [f"INVARIANTS=FAIL checked={len(res)} failed={len(missing)} missing=\"{'; '.join(missing)}\""]), 1
    return "\n".join(lines + [f"INVARIANTS=OK checked={len(res)}"]), 0


def invariants_record(root, name):
    """Ship: write this feature's invariants to the ledger with the commit they were confirmed on, and refresh older lines that
    were proved again (a `Re-prove:` task) since."""
    spec = root / name if name.endswith(".md") else root / "docs" / "specs" / f"{name}.md"
    head = git(root, "rev-parse", "HEAD")[1].strip()[:12]
    if not spec.is_file() or not head:
        return f"INVARIANTS=ERROR {'no commit yet' if spec.is_file() else 'no spec ' + norm(name)}", 2
    rel, feature, text = norm(spec.relative_to(root)), spec.stem, read(spec)
    owns = {t["id"]: t["owns"] for t in parse_graph(text)}
    p = root / INV_LEDGER
    led = read(p) if p.is_file() else INV_HEAD
    never = refreshed = 0
    notes = []
    res = judge_invariants(root, [dict(i, spec=rel) for i in spec_invariants(text)])
    for r in res:
        covers = r["covers"] or parse_owns(owns.get(r["task"], ""))
        red = red_seen(root, rel, r["id"], r["test"]) or "never"
        never += red == "never"
        line = (f"- {feature} {r['id']} | {r['form'] or 'property'} | `{r['test']}` @ {(r['where'].rsplit(':', 1)[0] if r['form'] != 'model' else r['where']) or '?'}"
                f" | covers: {', '.join(covers) or '-'} | red: {red} | confirmed: {head}")
        old = next((m.group(0) for m in INV_ROW.finditer(led) if (m.group(1), m.group(2)) == (feature, r["id"])), None)
        led = led.replace(old, line, 1) if old else led.rstrip("\n") + "\n" + line + "\n"
    for m in list(INV_ROW.finditer(led)):
        f2, inv, form, test, where, covers, red, sha = m.groups()
        if f2 == feature:
            continue
        spec2 = f"docs/specs/{f2}.md"
        # An active `.tasks/<tid>.red` from a task in THIS feature counts even on the same calendar day (`cur_seen == red`).
        cur_seen = max((red_seen(root, spec2, inv, test, tid) for tid in owns), default="")
        if cur_seen:
            led = led.replace(m.group(0), f"- {f2} {inv} | {form} | `{test}` @ {where} | covers: {covers} | red: {cur_seen} | confirmed: {head}", 1)
            refreshed += 1
            continue
        for tid in owns:
            rf = root / ".tasks" / f"{tid}.red"
            if rf.is_file() and any(l.startswith(f"{spec2} {inv} ") for l in read(rf).splitlines()):
                notes.append(f"NOTE {f2} {inv}: .tasks/{tid}.red has a red record, but its signature did not match `{test}` "
                             f"(test renamed or gate key changed after --red?)")
                break
        seen = red_seen(root, spec2, inv, test)
        if seen and (red == "never" or seen > red):
            led = led.replace(m.group(0), f"- {f2} {inv} | {form} | `{test}` @ {where} | covers: {covers} | red: {seen} | confirmed: {head}", 1)
            refreshed += 1
    write_lf(p, led)
    return "\n".join(notes + [f"INVARIANTS=RECORDED feature={feature} n={len(res)} never_red={never} refreshed={refreshed} file={INV_LEDGER}"]), 0


def invariants_status(root):
    """Which ledger lines are stale: the files an invariant protects (or its test) changed since the commit it was confirmed on."""
    p = root / INV_LEDGER
    rows = list(INV_ROW.finditer(read(p))) if p.is_file() else []
    if not rows:
        return f"INVARIANTS=NONE no lines in {INV_LEDGER} yet (ship writes them: `factory.py invariants record <feature>`)", 0
    lines, stale, never = [], 0, 0
    for m in rows:
        feature, inv, form, test, where, covers, red, sha = m.groups()
        paths = [c.strip() for c in covers.split(",") if c.strip() not in ("", "-")]
        if git(root, "cat-file", "-e", sha + "^{commit}")[0] != 0:
            changed = [f"commit {sha} is not in this repository"]
        else:
            changed = [f for f in git(root, "diff", "--name-only", sha, "HEAD", "--", *paths)[1].splitlines()
                       if f.strip() and not TEST_FILE_RE.search(f) and not f.endswith(".md")] if paths else []
            changed += [f for f in git(root, "diff", "--name-only", sha, "HEAD", "--", where)[1].splitlines() if f.strip() and where != "?"]
        if changed:
            stale += 1
            lines.append(f"STALE {feature} {inv}: {', '.join(changed[:3])}{' ...' if len(changed) > 3 else ''} changed since {sha}. Prove it again in the "
                         f"task that changes them: task file line `Re-prove: docs/specs/{feature}.md {inv}`")
        if red == "never":
            never += 1
            lines.append(f"NEVER {feature} {inv}: `{test}` was never seen failing (`bash scripts/gate.sh --red <ID>` in a task with the line above)")
    return "\n".join(lines + [f"INVARIANTS={'STALE' if stale or never else 'OK'} n={len(rows)} stale={stale} never_red={never} file={INV_LEDGER}"]), 0


def _split_and_segments(cmd):
    """Split a shell command string on top-level `&&` only (respecting quotes, backticks, escapes, and parens)."""
    parts, cur, q, depth, i, n = [], [], None, 0, 0, len(cmd or "")
    while i < n:
        c = cmd[i]
        if c == "\\" and q != "'" and i + 1 < n:
            cur.append(cmd[i:i + 2])
            i += 2
            continue
        if q:
            if c == q:
                q = None
            cur.append(c)
            i += 1
            continue
        if c in ("'", '"', "`"):
            q = c
            cur.append(c)
            i += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")" and depth > 0:
            depth -= 1
        elif depth == 0 and cmd[i:i + 2] == "&&":
            seg = "".join(cur).strip()
            if seg:
                parts.append(seg)
            cur = []
            i += 2
            continue
        cur.append(c)
        i += 1
    seg = "".join(cur).strip()
    if seg:
        parts.append(seg)
    return parts


def _strip_bail(cmd):
    c = re.sub(r"(pytest[^;&|]*)\s+--exitfirst(?:=[^\s;&|]*)?", r"\1", cmd or "")
    c = re.sub(r"(pytest[^;&|]*)\s+--maxfail(?:=[0-9]+|\s+[0-9]+)", r"\1", c)
    c = re.sub(r"(pytest[^;&|]*)\s+-x(?=\s|$)", r"\1", c)
    c = re.sub(r"(pytest[^;&|]*\s-[A-Za-z]*)x([A-Za-z]*(?=\s|$))", r"\1\2", c)
    c = re.sub(r"(\s)--bail(?:=[^\s;&|]*)?(?=\s|$)", r"\1", c)
    return re.sub(r"  +", " ", c).strip()


def _seg_subproject_and_tokens(seg):
    import shlex
    try:
        toks = shlex.split(seg, posix=True)
    except ValueError:
        toks = seg.split()
    subd = ""
    m_cd = re.match(r"^\(?\s*cd\s+([^\s;&|)]+)", seg)
    if m_cd:
        subd = norm(m_cd.group(1).strip("'\"")).strip("/")
    i = 0
    while i < len(toks) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]) or toks[i] in ("env", "exec")):
        i += 1
    clean = toks[i:]
    for j, t in enumerate(clean):
        if t in ("--dir", "--filter", "--prefix", "-C") and j + 1 < len(clean):
            subd = subd or norm(clean[j + 1]).strip("/")
        elif t.startswith(("--dir=", "--filter=", "--prefix=")):
            subd = subd or norm(t.split("=", 1)[1]).strip("/")
    return subd, clean


def _runner_sig(seg):
    """Return `(runner_kind, scope_dir)` if `seg` is a test-suite invocation, else None."""
    subd, clean = _seg_subproject_and_tokens(seg)
    if not clean:
        return None
    low = [re.sub(r"\.exe$", "", x.replace("\\", "/").rsplit("/", 1)[-1].lower()) for x in clean]
    if low[0] == "pytest" or (low[0] in ("python", "python3", "py") and low[1:3] == ["-m", "pytest"]) or (
            low[0] in ("uv", "poetry", "pdm") and "pytest" in low[1:4]):
        return ("pytest", subd)
    if low[0] in ("vitest", "jest") or (low[0] in ("npx", "pnpx", "bunx") and len(low) > 1 and low[1] in ("vitest", "jest")):
        return (low[1] if low[0] in ("npx", "pnpx", "bunx") else low[0], subd)
    if (low[0] in ("node", "nodejs", "tsx") and "--test" in low[1:]) or (
            low[0] in ("npx", "pnpx", "bunx") and len(low) > 1 and low[1] == "tsx" and "--test" in low[2:]):
        return ("node-test", subd)
    if low[:2] == ["cargo", "test"]:
        return ("cargo-test", subd)
    if low[:2] == ["go", "test"]:
        return ("go-test", subd)
    if low[0] in ("pnpm", "npm", "yarn", "bun"):
        verbs = [w for k, w in enumerate(low[1:], 1)
                 if not w.startswith("-") and (k == 1 or low[k - 1] not in ("--dir", "--filter", "--prefix", "-C"))]
        if verbs and (verbs[0] in ("test", "vitest", "jest") or (verbs[0] in ("run", "exec") and verbs[1:2] in (["test"], ["vitest"], ["jest"]))):
            rkind = verbs[1] if verbs[0] in ("run", "exec") and verbs[1] in ("vitest", "jest") else (verbs[0] if verbs[0] in ("vitest", "jest") else "js-test")
            return (rkind, subd)
    return None


def merge_full_cmd(root, gate_cmd, full_cmd):
    """Combine `gate.cmd` and `gate.full.cmd` for `--full` without running duplicate test suites back-to-back.
    Also honors `# standalone` in `scripts/gate.full.cmd` (or `"full_standalone": true` in `.factory.json`)."""
    if not full_cmd or not full_cmd.strip():
        return gate_cmd or "", 0
    if not gate_cmd or not gate_cmd.strip():
        return full_cmd, 0
    if root:
        if factory_cfg(root).get("full_standalone") is True:
            return full_cmd.strip(), 0
        ff = root / "scripts" / "gate.full.cmd"
        if ff.is_file() and re.search(r"(?im)^\s*#\s*(?:factory:\s*)?standalone\b", read(ff)):
            return full_cmd.strip(), 0
    g_segs, f_segs = _split_and_segments(gate_cmd), _split_and_segments(full_cmd)
    full_runners = {s for seg in f_segs if (s := _runner_sig(seg))}
    if not full_runners:
        return f"{gate_cmd} && {full_cmd}", 0
    norm_r = lambda sig: ("js-suite" if sig[0] in ("js-test", "vitest", "jest") else sig[0], sig[1])
    full_norm = {norm_r(s) for s in full_runners}
    kept = [seg for seg in g_segs if not ((s := _runner_sig(seg)) and norm_r(s) in full_norm)]
    return " && ".join(kept + f_segs), 0


# Words in a gate segment's command (not its options or their values) that say it only judges the code: the fail-first run leaves it out.
CHECK_WORDS = {"lint", "eslint", "oxlint", "stylelint", "biome", "prettier", "format", "fmt", "typecheck", "tsc", "mypy", "pyright", "basedpyright", "pyre",
               "ruff", "flake8", "pylint", "black", "isort", "bandit", "clippy", "vet", "shellcheck", "hadolint", "knip", "depcheck", "madge", "check",
               "checks", "verify", "audit", "safety", "scan", "scanner", "gitleaks", "semgrep", "trivy", "grype", "trufflehog", "coverage", "licenses",
               "test", "tests", "e2e", "true", "false", "echo", "printf", "[", ":", "sleep"}
PREPARE_HEADS = {"rm", "mkdir", "cp", "mv", "touch", "cd", "export", "set", "chmod"}
VALUE_OPTS = {"--dir", "--filter", "--prefix", "-C", "--cwd", "--schema", "--config", "-c", "--project", "-p", "--output", "-o", "--input", "-i", "--out", "-F"}


def prepares_tests(seg):
    """True for a gate segment that makes something the tests may need (`prisma generate`, `rm -rf src/generated`, a build), and
    False for one that only judges the code (lint, types, format, a scanner) or runs a test suite."""
    _, toks = _seg_subproject_and_tokens(seg)
    if not toks:
        return False
    if toks[0] in PREPARE_HEADS:
        return True
    if _runner_sig(seg):
        return False
    skip = False
    for t in toks:
        if skip or t.startswith("-"):
            skip = not skip and t in VALUE_OPTS
            continue
        base = t.replace("\\", "/").rsplit("/", 1)[-1].lower()
        name = re.sub(r"\.(?:exe|cmd|sh|py|[cm]?[jt]s)$", "", base)
        if name != base or "/" in t.replace("\\", "/"):
            # a script file is judged by its whole name, or by the word it starts or ends with (`lint.py`, `test_api.py`,
            # `run_tests.py`): one that only carries such a word (`gen_test_fixtures.py`) makes something the tests need
            parts = re.split(r"[:_.\-]+", name)
            words = {name, parts[0], parts[-1]}
        else:
            # a script or tool name (`lint:fix`, `type-check`, `test_unit`): each part between : . -, and of a part with
            # underscores its first and last word
            words = {name}
            for part in re.split(r"[:.\-]+", name):
                us = part.split("_")
                words |= {part, us[0], us[-1]}
        if CHECK_WORDS & words:
            return False
    return True


def red_prep(root, segs, at, files):
    """(segments to run before the targeted test command, the test files as that command must name them), or None when a `cd`
    in front leads away from the files. `"red_setup"` in .factory.json (a command or a list) says it outright, "" for nothing."""
    import posixpath
    import shlex
    own = factory_cfg(root).get("red_setup")
    if isinstance(own, (str, list)):
        # each command of an `a && b` line apart, so a `cd` in it is followed (`"cd backend && python gen.py"`)
        keep = [seg for s in ([own] if isinstance(own, str) else own) if isinstance(s, str) and s.strip() for seg in _split_and_segments(s)]
    else:
        # the segments in front of the test command. `at` None: gate.cmd names no test runner this code knows (a wrapper
        # runs the tests), so every segment that prepares is kept, not none of them.
        keep = [s for s in (segs if at is None else segs[:at]) if prepares_tests(s)]
    where = ""
    for s in keep:
        try:
            toks = shlex.split(s, posix=True)  # `cd "my app"` is one folder
        except ValueError:
            toks = s.split()
        if len(toks) == 2 and toks[0] == "cd" and toks[1] != "-":
            where = posixpath.normpath(posixpath.join(where, norm(toks[1])))
    if where in ("", "."):
        return keep, files
    if not all(f.startswith(where + "/") for f in files):
        return None
    return keep, [f[len(where) + 1:] for f in files]


def _strip_not_slow_marker(expr):
    """Remove `not slow` from a pytest `-m` expression so `--red` never deselects slow-marked invariant tests."""
    s = (expr or "").strip()
    while True:
        ns = re.sub(r"(?i)^\s*not\s+slow\s+and\s+|\s+and\s+not\s+slow\b", "", s).strip()
        if ns == s:
            break
        s = ns
    if re.fullmatch(r"(?i)\(?\s*not\s+slow\s*\)?", s):
        return ""
    return s


def invariants_red_cmd(root, tid, gate_cmd):
    """Return a targeted test command for `gate.sh --red <ID>` so fail-first runs execute only the task's invariant test(s)
    (seconds instead of the entire gate suite), after the segments of gate.cmd that prepare them (code generation, a build).
    Falls back cleanly to `_strip_bail(gate_cmd)` whenever ambiguous."""
    fallback = _strip_bail(gate_cmd)
    if not root or not gate_cmd:
        return fallback, 0
    _, items = gate_items(root, tid, "red")
    if not items:
        return fallback, 0
    code_items = [i for i in items if i["form"] != "model"]
    if not code_items:
        return "true", 0
    res = judge_invariants(root, code_items)
    if any(not r.get("where") for r in res):
        return fallback, 0
    import shlex
    files, py_fns = [], []
    for r in res:
        fp, lno = r["where"].rsplit(":", 1)
        if fp not in files:
            files.append(fp)
        if fp.endswith(".py"):
            lines = read(root / fp).splitlines()
            idx = int(lno) - 1
            m = re.match(r"^[ \t]*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(", lines[idx] if 0 <= idx < len(lines) else "")
            fn = m.group(1) if m else (test_names(r["test"]) or [r["test"]])[-1]
            if fn not in py_fns:
                py_fns.append(fn)
    # What goes into the command is a file a builder named and a test name from the spec. gate.sh runs the line through a
    # shell and splits it at `&&` (a scanner's segment runs on this machine even with a box), so a name that could end a
    # word or a command is never put on it: the whole gate command runs instead.
    if any(not re.fullmatch(r"[\w./@+\-\[\]() ]+", f) or f.startswith("-") for f in files) or any(not re.fullmatch(r"[A-Za-z_]\w*", fn) for fn in py_fns):
        return fallback, 0
    red_cmd_cfg = str(factory_cfg(root).get("red_cmd") or "").strip()
    if red_cmd_cfg:
        segs = _split_and_segments(gate_cmd)
        prep = red_prep(root, segs, None, files)
        if prep is not None:
            keep, pfiles = prep
            f_args = " ".join(shlex.quote(f) for f in pfiles)
            k_expr = " or ".join(py_fns)
            if "{files}" in red_cmd_cfg:
                rendered = red_cmd_cfg.replace("{files}", f_args).replace("{py_fns}", k_expr)
            else:
                rendered = f"{red_cmd_cfg} {f_args}"
            return " && ".join(keep + [rendered]), 0
    if all(f.endswith(".py") for f in files) and py_fns:
        prefix, marker, segs = "pytest", "", _split_and_segments(gate_cmd)
        at = next((i for i, s in enumerate(segs) if (_runner_sig(s) or ("",))[0] == "pytest"), None)
        prep = red_prep(root, segs, at, files)
        if prep is None:
            return fallback, 0
        keep, files = prep
        for seg in segs if at is not None else []:
            if _runner_sig(seg) and _runner_sig(seg)[0] == "pytest":
                try:
                    toks = shlex.split(seg, posix=True)
                except ValueError:
                    toks = seg.split()
                p_end = 0
                for k, t in enumerate(toks):
                    low = re.sub(r"\.exe$", "", t.replace("\\", "/").rsplit("/", 1)[-1].lower())
                    if low == "pytest":
                        p_end = k + 1
                        break
                if p_end:
                    prefix = " ".join(shlex.quote(x) if " " in x else x for x in toks[:p_end])
                for k, t in enumerate(toks):
                    if t == "-m" and k + 1 < len(toks):
                        cleaned_m = _strip_not_slow_marker(toks[k + 1])
                        marker = f' -m "{cleaned_m}"' if cleaned_m else ""
                break
        f_args = " ".join(shlex.quote(f) for f in files)
        k_expr = " or ".join(py_fns)
        return " && ".join(keep + [f'{prefix} -v{marker} {f_args} -k "{k_expr}"']), 0
    if all(f.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")) for f in files):
        segs = _split_and_segments(gate_cmd)
        for at, seg in enumerate(segs):
            sig = _runner_sig(seg)
            if sig and sig[0] in ("vitest", "jest", "js-test", "node-test"):
                prep = red_prep(root, segs, at, files)
                if prep is None:
                    break
                keep, files = prep
                subd, _ = _seg_subproject_and_tokens(seg)
                rels = [f[len(subd) + 1:] if subd and f.startswith(subd + "/") else f for f in files]
                if any(".." in r for r in rels):
                    break
                f_args = " ".join(shlex.quote(r) for r in rels)
                base = _strip_bail(seg)
                sep = "" if (sig[0] in ("vitest", "jest", "node-test") or " -- " in f" {base} ") else " --"
                return " && ".join(keep + [f"{base}{sep} {f_args}"]), 0
        # Wrapper gate.cmd fallback: auto-target `node --test` / `npx tsx --test` when invariant files import `node:test`
        if all(re.search(r"""['"]node:test['"]""", read(root / f)) for f in files):
            prep = red_prep(root, segs, None, files)
            if prep is not None:
                keep, pfiles = prep
                f_args = " ".join(shlex.quote(f) for f in pfiles)
                if all(f.endswith((".js", ".mjs", ".cjs")) for f in pfiles):
                    return " && ".join(keep + [f"node --test {f_args}"]), 0
                if (root / "package.json").is_file() and '"tsx"' in json.dumps(load_json(root / "package.json") or {}):
                    return " && ".join(keep + [f"npx tsx --test {f_args}"]), 0
    return fallback, 0


def invariants_cmd(root, argv):
    sub = argv[1] if len(argv) > 1 else ""
    if sub == "status":
        return invariants_status(root)
    if sub == "record" and len(argv) > 2:
        return invariants_record(root, argv[2])
    if sub == "red-cmd" and len(argv) > 2:
        return invariants_red_cmd(root, argv[2], opt(argv, "--cmd", ""))
    if sub in ("gate", "models") and len(argv) > 2:
        mode = opt(argv, "--mode", "task")
        if sub == "gate":
            return invariants_gate(root, argv[2], mode, opt(argv, "--log"), opt(argv, "--tree", ""))
        _, items = gate_items(root, argv[2], mode)
        return "\n".join(r["test"] for r in judge_invariants(root, [i for i in items if i["form"] == "model"]) if r["ok"]), 0
    spec = root / sub if sub else None
    if not spec or not spec.is_file():
        return "INVARIANTS=ERROR usage: invariants <spec.md> [--task <ID>] | record <feature> | status", 2
    task = opt(argv, "--task")
    res = judge_invariants(root, [dict(i, spec=norm(sub)) for i in spec_invariants(read(spec)) if not task or i["task"] == task])
    bad = [r for r in res if not r["ok"]]
    lines = [f"{'ok  ' if r['ok'] else 'FAIL'} {r['id']} `{r['test']}`" + (f" ({r['where']})" if r["where"] else "")
             + (f": {r['why']}" if r["why"] else f" ({r['form'] or 'property'})") for r in res]
    return "\n".join(lines + [f"INVARIANTS={'FAIL' if bad else 'OK'} checked={len(res)}" + (f" failed={len(bad)}" if bad else "")]), 1 if bad else 0


# ------------------------------------------------------------------ a review counts for the files it read

REVIEW_LOG = ".tasks/reviews.log"


def cfg_int(root, key, default):
    try:
        return max(0, int(factory_cfg(root).get(key, default)))
    except (TypeError, ValueError):
        return default


def parse_review_row(line):
    """Parse one line of `.tasks/reviews.log` into `(when, path, verdict, tree, feat)` or None.
    Accepts both legacy 4-column rows and feature-scoped 5-column rows (`feat=<slug>`)."""
    r = line.split()
    if len(r) == 4:
        return r[0], r[1], r[2], r[3], ""
    if len(r) == 5 and r[4].startswith("feat="):
        return r[0], r[1], r[2], r[3], r[4][5:]
    return None


def _review_rows(root, name=None):
    """Parsed rows from `.tasks/reviews.log`, scoped to the active feature for task IDs (`T01`, `DASH-01`, ...)
    so a new feature never inherits an earlier feature's CHANGES count or stale tree."""
    f = root / REVIEW_LOG
    raw = [row for l in (read(f).splitlines() if f.is_file() else []) for row in (parse_review_row(l),) if row]
    if name is None:
        return raw
    targets = {f".tasks/{name}.review.md", f".tasks/{name}.sec.md", f".tasks/{name}.ui.md"}
    is_task = is_task_id(root, name)
    cur_feat = state_feature(root)[0] if is_task else ""
    matched = [r for r in raw if r[1] in targets]
    if not (is_task and cur_feat):
        return matched
    # Exclude rows explicitly tagged with a different feature. For legacy untagged rows (feat == ""), keep them only
    # when no other feature has already written tagged rows, the current feature has no tagged rows for that path yet,
    # AND the task wasn't already archived without a live file.
    tagged_paths = {r[1] for r in matched if r[4] == cur_feat}
    has_other_feats = any(r[4] and r[4] != cur_feat for r in raw)
    arch_dir = root / ".tasks" / "archive"
    archived_task = arch_dir.is_dir() and any(arch_dir.rglob(f"{name}.*"))
    out = []
    for row in matched:
        _, path, _, _, feat = row
        if feat:
            if feat == cur_feat:
                out.append(row)
        else:
            if path in tagged_paths or has_other_feats:
                continue
            if archived_task and not (root / path).is_file():
                continue
            out.append(row)
    return out


def review_rounds(root, name, kind=None):
    """How many unwaived review rounds of a task or feature asked for changes: CHANGES verdicts on record (minus any
    leader `review-waive` of a false-alarm round), either for `kind` ('review'|'sec'|'ui') or the max across kinds."""
    n = {}
    want = f".tasks/{name}.{kind}.md" if kind else None
    for _, path, verdict, _, _ in _review_rows(root, name):
        if want and path != want:
            continue
        if verdict == "CHANGES":
            n[path] = n.get(path, 0) + 1
        elif verdict == "WAIVED" and n.get(path, 0) > 0:
            n[path] -= 1
    return max(n.values(), default=0)


def review_forced_round(root, name):
    """Round count recorded by `review-pack <name> --force` in `.tasks/<name>.pack.md`, or -1 when not forced."""
    pack = root / ".tasks" / f"{name}.pack.md"
    m = re.search(r"(?m)^Forced-after-round:\s*(\d+)$", read(pack)[:2000]) if pack.is_file() else None
    return int(m.group(1)) if m else -1


def review_cap_block(root, ti):
    """Block spawning a reviewer/security-reviewer/ui-reviewer for another review or re-check once max_review_rounds is reached."""
    sub = str(ti.get("subagent_type") or "").split(":")[-1]
    kind_map = {"reviewer": "review", "security-reviewer": "sec", "ui-reviewer": "ui"}
    if sub not in kind_map:
        return None
    prompt = str(ti.get("prompt") or "")
    m = (re.search(r"\bre-check\s+([A-Za-z0-9][A-Za-z0-9._-]*)\b", prompt, re.I)
         or re.search(r"\.tasks/([A-Za-z0-9][A-Za-z0-9._-]*)\.pack\.md\b", prompt)
         or re.search(r"\b(?:ui\s+)?review\s+(?:(?:task|feature)\s+)?(?:docs/specs/)?([A-Za-z0-9][A-Za-z0-9._-]*)(?:\.md)?\b", prompt, re.I))
    if not m:
        return None
    name = m.group(1)
    rkind = kind_map[sub]
    _sync_disk_reviews(root, name)
    is_recheck = bool(re.search(r"\bre-check\b", prompt, re.I))
    cap = cfg_int(root, "max_review_rounds", 2)
    rounds = review_rounds(root, name) if is_recheck else review_rounds(root, name, kind=rkind)
    if cap and rounds >= cap and review_forced_round(root, name) < rounds:
        return (f"REVIEW=CAP_REACHED name={name} kind={rkind} rounds={rounds} cap={cap}: {rounds} review rounds already asked for changes, "
                f"so no further {sub} review or re-check may start. Escalate to the human (`decisions add` or `findings add`), "
                f"or run `python scripts/factory.py review-pack {name} --force` only on their word.")
    return None


def review_note(root, path, verdict):
    """Bind a reviewer's verdict to the tree it judged (called when its result line passes the evidence check)."""
    if not re.search(r"\.(review|sec|ui)\.md$", path) or re.search(r"/(plan|eval-[\w.\-]+)\.review\.md$", path):
        return
    # The tree the reviewer was shown (its pack), so an edit made while it read can't pass as reviewed. A pack counts for
    # the first verdict after it only: a re-check gets no new pack, and is bound to the tree now, as is a review without one.
    f = root / REVIEW_LOG
    cur_feat = state_feature(root)[0]
    m_name = re.match(r"^\.tasks/([\w.\-]+)\.(review|sec|ui)\.md$", path)
    rows = _review_rows(root, m_name.group(1)) if m_name else _review_rows(root)
    scope = [r for r in rows if r[1] == path and (not cur_feat or not r[4] or r[4] == cur_feat)]
    pack = root / re.sub(r"\.(review|sec|ui)\.md$", ".pack.md", path)
    m = re.search(r"(?m)^Tree: ([0-9a-f]{40})$", read(pack)[:2000]) if pack.is_file() else None
    used = m and any(r[3] == m.group(1) for r in scope)
    tree = m.group(1) if m and not used else current_tree(root)
    if not tree:
        return
    last = scope[-1:]
    if not last or (last[0][2], last[0][3], last[0][4]) != (verdict, tree, cur_feat):
        suffix = f" feat={cur_feat}" if cur_feat else ""
        with open(f, "a", encoding="utf-8", newline="\n") as h:
            h.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {path} {verdict} {tree}{suffix}\n")
        rkind = m_name.group(2) if m_name else path.rsplit(".", 2)[-2]
        log_telemetry(root, "review", path=path, kind=rkind, verdict=verdict, round=len(scope) + 1, feat=(cur_feat or None))


def _sync_disk_reviews(root, name):
    """In non-Claude harnesses (no SubagentHandback hook), auto-record `.tasks/<name>.{review,sec,ui}.md` files that sit
    on disk with a valid `VERDICT:` line so `review-status`, `check-commit`, and `review-waive` enforce them everywhere."""
    if not NAME_OK.match(name or ""):
        return
    is_task = is_task_id(root, name)
    cur_feat = state_feature(root)[0] if is_task else ""
    all_raw = _review_rows(root)
    existing = {row[1]: row for row in _review_rows(root, name)}
    state_p = root / ".tasks" / "STATE.md"
    try:
        state_ns = state_p.stat().st_mtime_ns if state_p.is_file() else 0
    except OSError:
        state_ns = 0
    for kind in ("review", "sec", "ui"):
        rel = f".tasks/{name}.{kind}.md"
        fp = root / rel
        if not fp.is_file() or not _no_symlink_under(root, fp):
            continue
        prev = existing.get(rel)
        if prev is None and cur_feat and any(r[1] == rel and r[4] and r[4] != cur_feat for r in all_raw):
            try:
                if state_ns and fp.stat().st_mtime_ns <= state_ns:
                    continue
            except OSError:
                continue
        fm = last_file_verdict(read(fp))
        verdict = MAPPED.get(fm.group(1)) if fm else None
        if not verdict:
            continue
        if prev is None or (prev[2] == "CHANGES" and verdict == "APPROVE"):
            try:
                review_note(root, rel, verdict)
            except OSError:
                pass


def review_record_cmd(root, raw_path):
    """Record a `.tasks/<name>.{review,sec,ui}.md` verdict into `.tasks/reviews.log` (for harnesses without SubagentHandback)."""
    rel = re.sub(r"^(?:\./)+", "", norm(raw_path or "").strip())
    m = re.match(r"^\.tasks/([A-Za-z0-9][A-Za-z0-9._\-]*)\.(review|sec|ui)\.md$", rel)
    if not m or not NAME_OK.match(m.group(1)):
        return "REVIEW=ERROR usage: review-record .tasks/<ID|feature>.<review|sec|ui>.md", 2
    fp = root / rel
    if not fp.is_file() or not _no_symlink_under(root, fp) or not _no_symlink_under(root, root / REVIEW_LOG):
        return f"REVIEW=ERROR {rel} does not exist or traverses a symlink", 2
    body = read(fp)
    fm = last_file_verdict(body)
    verdict = MAPPED.get(fm.group(1)) if fm else None
    if not verdict:
        return f"REVIEW=ERROR {rel} has no `VERDICT: APPROVE|CHANGES` line", 1
    pack = root / f".tasks/{m.group(1)}.pack.md"
    if m.group(2) in ("review", "sec") and pack.is_file():
        lack = [c for c in re.findall(r"^- (C\d+) (?!\[observe\])", section(read(pack), "Checklist") or "", re.M)
                if not re.search(r"\b" + c + r"\b", body)]
        if lack:
            return f"REVIEW=ERROR {rel} is missing pack checklist answer(s): {', '.join(lack)}", 1
    review_note(root, rel, verdict)
    rows = [r for r in _review_rows(root, m.group(1)) if r[1] == rel]
    tree = rows[-1][3][:12] if rows else "?"
    return f"REVIEW=RECORDED file={rel} verdict={verdict} tree={tree}", 0


def review_status(root, name):
    """Does an approved review of a task or feature cover the current code?
    Returns `REVIEW=VALID` (rc=0) only when every recorded review is `APPROVE` (or `WAIVED`) on the current non-doc tree
    (or covered by an approved feature review of the same kind). Unfixed `CHANGES` returns `REVIEW=CHANGES` (rc=1);
    code edits after a review return `REVIEW=VOID` (rc=1)."""
    if not NAME_OK.match(name or ""):
        return "REVIEW=ERROR usage: review-status <ID|feature>", 2
    _sync_disk_reviews(root, name)
    all_rows = {}
    for row in _review_rows(root):
        all_rows[row[1]] = row
    rows = {}
    for row in _review_rows(root, name):
        rows[row[1]] = row
    now = current_tree(root)
    cap, rounds = cfg_int(root, "max_review_rounds", 2), review_rounds(root, name)
    capped = bool(cap and rounds >= cap and review_forced_round(root, name) < rounds)
    rtxt = f" rounds={rounds}/{cap or 'unlimited'}" + (" CAP_REACHED" if cap and rounds >= cap else "")
    if not rows or not now:
        return f"REVIEW=NONE name={name}{rtxt} (no review of it is on record here)", 0
    is_task = bool(ID_RE.fullmatch(name))
    owns = task_owns(root, name, from_spec=True) if is_task else []
    feat_name = state_feature(root)[0] if is_task else ""
    lines, void, open_changes = [], 0, 0
    for path, (when, _, verdict, tree, _) in sorted(rows.items()):
        kind = path.rsplit(".", 2)[-2]  # review | sec | ui
        if is_task and feat_name and feat_name != name:
            frow = all_rows.get(f".tasks/{feat_name}.{kind}.md")
            if frow and frow[2] in ("APPROVE", "WAIVED") and git(root, "cat-file", "-e", frow[3] + "^{tree}")[0] == 0:
                fchg = [x for x in git(root, "diff", "--name-only", frow[3], now)[1].splitlines()
                        if x.strip() and not x.endswith(".md") and not x.startswith("docs/") and not x.startswith(".tasks/")]
                if not fchg:
                    lines.append(f"VALID {path} ({verdict}, {when[:10]}; covered by .tasks/{feat_name}.{kind}.md tree={frow[3][:12]})")
                    continue
        if git(root, "cat-file", "-e", tree + "^{tree}")[0] != 0:
            void += 1
            lines.append(f"VOID  {path} ({verdict}, {when[:10]}): the reviewed tree is no longer stored, so nothing shows it "
                         f"still covers the code. Review {name} again")
            continue
        changed = [x for x in git(root, "diff", "--name-only", tree, now)[1].splitlines()
                   if x.strip() and not x.endswith(".md") and not x.startswith("docs/") and not x.startswith(".tasks/")
                   and (not owns or _owns_match(x, owns))]
        if changed:
            void += 1
            tail = (f"Review cap reached ({rounds}/{cap}): escalate to the human instead of another re-check"
                    if capped else f"One re-check covers them: \"re-check {name} since={tree}\"")
            lines.append(f"VOID  {path} ({verdict}, {when[:10]}): {len(changed)} file(s) changed after it was reviewed: {', '.join(changed[:5])}"
                         f"{' ...' if len(changed) > 5 else ''}. {tail}")
        elif verdict not in ("APPROVE", "WAIVED"):
            open_changes += 1
            tail = (f"Review cap reached ({rounds}/{cap}): escalate to the human (`decisions add` / `findings add`), or run "
                    f"`python scripts/factory.py review-waive {name} --kind {kind} --why \"<reason>\"` if all findings are false alarms"
                    if capped else
                    f"Fix blocking findings and re-check (\"re-check {name} since={tree}\"), or run "
                    f"`python scripts/factory.py review-waive {name} --kind {kind} --why \"<reason>\"` if all findings are false alarms")
            lines.append(f"OPEN  {path} ({verdict}, {when[:10]}) tree={tree[:12]}: blocking findings are still open. {tail}")
        else:
            lines.append(f"VALID {path} ({verdict}, {when[:10]}) tree={tree[:12]}")
    state = "VOID" if void else ("CHANGES" if open_changes else "VALID")
    counts = (f" void={void}" if void else "") + (f" open={open_changes}" if open_changes else "")
    return "\n".join(lines + [f"REVIEW={state} name={name} reviews={len(rows)}{counts}{rtxt}"]), (0 if state == "VALID" else 1)


def review_waive(root, args):
    """Leader-only waiver of an open false-alarm `CHANGES` review on the current tree, with a logged code rationale."""
    kind_opt = opt(args, "--kind")
    why_raw = opt(args, "--why")
    pos, i = [], 0
    while i < len(args):
        if args[i] in ("--kind", "--why") and i + 1 < len(args):
            i += 2
            continue
        if not args[i].startswith("--"):
            pos.append(args[i])
        i += 1
    name = pos[0] if len(pos) == 1 else ""
    if not NAME_OK.match(name):
        return 'REVIEW=ERROR usage: review-waive <ID|feature> [--kind review|sec|ui] --why "<reason>"', 2
    if kind_opt is not None and kind_opt not in ("review", "sec", "ui"):
        return "REVIEW=ERROR --kind must be review, sec, or ui", 2
    why = re.sub(r"\s+", " ", (why_raw or "")).strip()
    if len(why) < 10:
        return 'REVIEW=ERROR review-waive requires --why "<code rationale (>=10 chars)>"', 2
    now = current_tree(root)
    if not now:
        return "REVIEW=ERROR git tree cannot be read right now", 1
    _sync_disk_reviews(root, name)
    rows = {}
    for row in _review_rows(root, name):
        rows[row[1]] = row
    if kind_opt:
        target_path = f".tasks/{name}.{kind_opt}.md"
        if target_path not in rows:
            return f"REVIEW=ERROR no review on record for {target_path}", 1
        if rows[target_path][2] != "CHANGES":
            return f"REVIEW=ERROR {target_path} is already {rows[target_path][2]} (nothing to waive)", 1
        chosen = (target_path, rows[target_path])
    else:
        open_rows = [(p, r) for p, r in sorted(rows.items()) if r[2] == "CHANGES"]
        if not open_rows:
            return f"REVIEW=ERROR no open CHANGES review on record for {name}", 1
        if len(open_rows) > 1:
            kinds = ", ".join(p.rsplit(".", 2)[-2] for p, _ in open_rows)
            return f"REVIEW=ERROR {name} has multiple open CHANGES reviews ({kinds}); pass --kind <review|sec|ui> explicitly", 2
        chosen = open_rows[0]
    target_path, (_, _, _, tree, _) = chosen
    kind = target_path.rsplit(".", 2)[-2]
    fp = root / target_path
    if not _no_symlink_under(root, fp) or not _no_symlink_under(root, root / REVIEW_LOG):
        return "REVIEW=ERROR symlink under .tasks/ is refused", 3
    if git(root, "cat-file", "-e", tree + "^{tree}")[0] != 0:
        return f"REVIEW=ERROR {target_path}'s reviewed tree ({tree[:12]}) is no longer stored; run a fresh review instead of waiving", 1
    is_task = bool(ID_RE.fullmatch(name))
    owns = task_owns(root, name, from_spec=True) if is_task else []
    changed = [x for x in git(root, "diff", "--name-only", tree, now)[1].splitlines()
               if x.strip() and not x.endswith(".md") and not x.startswith("docs/") and not x.startswith(".tasks/")
               and (not owns or _owns_match(x, owns))]
    if changed:
        return (f"REVIEW=ERROR {len(changed)} code file(s) changed since {target_path} was reviewed ({', '.join(changed[:5])}); "
                f"run a re-check instead of waiving stale findings"), 1
    stamp_ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    (root / ".tasks").mkdir(parents=True, exist_ok=True)
    prev = read(fp).rstrip("\n") + "\n\n" if fp.is_file() else f"# {name} - {kind}\n\n"
    write_lf(fp, prev + f"## Waived by leader ({stamp_ts[:16].replace('T', ' ')})\nVERDICT: APPROVE\n- Reason: {why}\n")
    cur_feat = state_feature(root)[0]
    suffix = f" feat={cur_feat}" if cur_feat else ""
    with open(root / REVIEW_LOG, "a", encoding="utf-8", newline="\n") as h:
        h.write(f"{stamp_ts} {target_path} WAIVED {now}{suffix}\n")
    log_telemetry(root, "review", path=target_path, kind=kind, verdict="WAIVED", why=why[:160], feat=(cur_feat or None))
    cap, rounds = cfg_int(root, "max_review_rounds", 2), review_rounds(root, name)
    return f"REVIEW=WAIVED name={name} kind={kind} file={target_path} tree={now[:12]} rounds={rounds}/{cap or 'unlimited'}", 0


CARRY_FILE = ".tasks/CARRY.md"
CARRY_HEAD = "# Carry-forward queue (non-blocking review items to fold into the next task or a pre-ship sweep)\n"
CARRY_ROW = re.compile(r"^- \[([ x~])\] (C\d+) \(([^)]+)\) (.+)$", re.M)


def _parse_carry(text):
    return [{"state": m.group(1), "id": m.group(2), "num": int(m.group(2)[1:]), "meta": m.group(3), "body": m.group(4),
             "raw": m.group(0)} for m in CARRY_ROW.finditer(text or "")]


def carry_cmd(root, args):
    """Manage `.tasks/CARRY.md` ("fix in next task" queue): `list [--all] | add "<item>" [--from <ID>] | done <C#> [--in <ID>] | drop <C#> --why "<reason>"`."""
    cp = root / CARRY_FILE
    if not _no_symlink_under(root, cp):
        return f"CARRY=ERROR {CARRY_FILE} is a symlink", 3
    sub = args[0] if args and not args[0].startswith("--") else "list"
    if sub == "list":
        show_all = "--all" in args
        rows = _parse_carry(read(cp)) if cp.is_file() else []
        if not rows:
            return "CARRY=EMPTY open=0 done=0 dropped=0", 0
        n_open = sum(1 for r in rows if r["state"] == " ")
        n_done = sum(1 for r in rows if r["state"] == "x")
        n_drop = sum(1 for r in rows if r["state"] == "~")
        shown = rows if show_all else [r for r in rows if r["state"] == " "]
        out_lines = [r["raw"] for r in shown]
        out_lines.append(f"CARRY=OK open={n_open} done={n_done} dropped={n_drop} file={CARRY_FILE}")
        return "\n".join(out_lines), 0
    if sub == "add":
        src = opt(args, "--from", "")
        pos, i = [], 1
        while i < len(args):
            if args[i] == "--from" and i + 1 < len(args):
                i += 2
                continue
            pos.append(args[i])
            i += 1
        body = re.sub(r"\s+", " ", " ".join(pos)).strip()
        if not body or body.startswith("--"):
            return 'CARRY=ERROR usage: carry add "<file:line - what to tighten>" [--from <ID|feature>]', 2
        if src and not NAME_OK.match(src):
            return f"CARRY=ERROR invalid --from '{src}'", 2
        text = read(cp) if cp.is_file() else CARRY_HEAD
        rows = _parse_carry(text)
        nxt = max([r["num"] for r in rows] or [0]) + 1
        today = time.strftime("%Y-%m-%d")
        meta = f"from {src}, {today}" if src else today
        (root / ".tasks").mkdir(parents=True, exist_ok=True)
        write_lf(cp, text.rstrip("\n") + f"\n- [ ] C{nxt} ({meta}) {body}\n")
        n_open = sum(1 for r in rows if r["state"] == " ") + 1
        return f"CARRY=ADDED id=C{nxt} open={n_open} file={CARRY_FILE}", 0
    if sub == "done":
        cid = (args[1] if len(args) > 1 else "").strip().upper()
        in_ref = re.sub(r"\s+", " ", (opt(args, "--in") or "")).strip()
        if not re.fullmatch(r"C\d+", cid):
            return "CARRY=ERROR usage: carry done <C#> [--in <ID|sha>]", 2
        if not cp.is_file():
            return f"CARRY=ERROR {cid} not found (no {CARRY_FILE})", 1
        text = read(cp)
        rows = _parse_carry(text)
        hit = next((r for r in rows if r["id"] == cid), None)
        if not hit:
            return f"CARRY=ERROR unknown carry item {cid}", 1
        if hit["state"] != " ":
            return f"CARRY=ERROR {cid} is already closed", 1
        note = f"done in {in_ref}" if in_ref else f"done {time.strftime('%Y-%m-%d')}"
        repl = f"- [x] {hit['id']} ({hit['meta']}) {hit['body']} -> {note}"
        write_lf(cp, text.replace(hit["raw"], repl, 1))
        n_open = sum(1 for r in rows if r["state"] == " ") - 1
        return f"CARRY=DONE id={cid} open={n_open} file={CARRY_FILE}", 0
    if sub == "drop":
        cid = (args[1] if len(args) > 1 else "").strip().upper()
        why = re.sub(r"\s+", " ", (opt(args, "--why") or "")).strip()
        if not re.fullmatch(r"C\d+", cid) or len(why) < 3:
            return 'CARRY=ERROR usage: carry drop <C#> --why "<reason>"', 2
        if not cp.is_file():
            return f"CARRY=ERROR {cid} not found (no {CARRY_FILE})", 1
        text = read(cp)
        rows = _parse_carry(text)
        hit = next((r for r in rows if r["id"] == cid), None)
        if not hit:
            return f"CARRY=ERROR unknown carry item {cid}", 1
        if hit["state"] != " ":
            return f"CARRY=ERROR {cid} is already closed", 1
        repl = f"- [~] {hit['id']} ({hit['meta']}) {hit['body']} -> dropped: {why}"
        write_lf(cp, text.replace(hit["raw"], repl, 1))
        n_open = sum(1 for r in rows if r["state"] == " ") - 1
        return f"CARRY=DROPPED id={cid} open={n_open} file={CARRY_FILE}", 0
    return 'CARRY=ERROR usage: carry [list [--all] | add "<file:line - fix>" [--from <ID>] | done <C#> [--in <ID>] | drop <C#> --why "<reason>"]', 2


def leader_owns_block(root, cmd):
    """Refuse a leader `git commit` carrying a task ID when it includes code files outside that task's Owns."""
    commit_args, add_all, add_paths = None, False, []
    for head, args, _ in segments(cmd):
        a = [x.strip("'\"") for x in args]
        i = 0
        while i < len(a) and a[i].startswith("-"):
            i += 2 if a[i] in GIT_VALUE_OPTS else 1
        if head == "git" and a[i:i + 1] == ["add"]:
            rest = a[i + 1:]
            if any(x in ("-A", "--all", "-u", "--update", ".") for x in rest):
                add_all = True
            else:
                add_paths.extend(x for x in rest if x and not x.startswith("-"))
        if head == "git" and a[i:i + 1] == ["commit"]:
            commit_args = a[i + 1:]
            break
    if commit_args is None:
        return None
    tid = commit_task(root, commit_message(root, cmd))  # the task in the commit's own subject, not the first ID-shaped word on the line
    if not tid:
        return None
    owns = task_owns(root, tid, from_spec=True)
    if not owns:
        return None
    all_flag = any(x in ("-a", "--all") or (x.startswith("-") and not x.startswith("--") and "a" in x[1:]) for x in commit_args)
    files = []
    if add_all or all_flag:
        rc, out = git(root, "status", "--porcelain", "--untracked-files=" + ("all" if add_all else "no"), "-z")
        if rc != 0:
            return None
        entries, idx = out.split("\0"), 0
        while idx < len(entries):
            e = entries[idx]
            if len(e) >= 4:
                files.append(e[3:])
                if e[0] in "RC":
                    idx += 1
            idx += 1
    else:
        rc, out = git(root, "diff", "--cached", "--name-only")
        if rc == 0:
            files = [l.strip() for l in out.splitlines() if l.strip()]
        for ap in add_paths:
            rel = rel_path(root, ap)
            if not rel.startswith("OUTSIDE:") and rel not in files:
                files.append(rel)
    if not files:
        return None
    base = read_baseline(root, tid)
    bad = []
    for rel in files:
        low = rel.lower()
        if low.startswith(".tasks/") or low.startswith("docs/") or low == MAP_FILE or _owns_match(rel, owns):
            continue
        if rel in base and base[rel] == file_id(root, rel):
            continue
        bad.append(rel)
    if bad:
        return (f"Task {tid} commit touches file(s) outside its Owns ({', '.join(bad[:8])}). "
                f"Either update {tid}'s Owns in the spec/task file, commit those files separately without {tid}, or revert them.")
    return None


def review_block(root, cmd):
    """Why the leader's commit or pull request is refused: the review of what it lands no longer covers the code. None otherwise."""
    name = None
    if re.search(r"(?:^|[\s;&|(])gh\s+pr\s+create\b", cmd):
        cand, _, state_branch = state_feature(root)
        if cand:
            hm = re.search(r"(?:--head|-H)(?:=|\s+)['\"]?([^\s'\"]+)", cmd)
            br = hm.group(1) if hm else git(root, "rev-parse", "--abbrev-ref", "HEAD")[1].strip()
            on_feat = bool(br and (br == f"feat/{cand}" or (state_branch and br == state_branch)))
            if on_feat or (feature_open(root) and (not state_branch or not br or br == state_branch)):
                name = cand
    else:
        for head, args, _ in segments(cmd):  # `git [-C <dir>] commit ...`: the task is the ID in its message
            a = [x.strip("'\"") for x in args]
            i = 0
            while i < len(a) and a[i].startswith("-"):
                i += 2 if a[i] in GIT_VALUE_OPTS else 1
            if head == "git" and a[i:i + 1] == ["commit"]:
                name = commit_task(root, commit_message(root, cmd))
                break
    if not name:
        return None
    msg, rc = review_status(root, name)
    if rc == 0:
        return None
    has_open = "\nREVIEW=CHANGES " in ("\n" + msg)
    cap, rounds = cfg_int(root, "max_review_rounds", 2), review_rounds(root, name)
    if cap and rounds >= cap and review_forced_round(root, name) < rounds:
        why_tail = "and blocking findings remain open" if has_open else "and code changed after the last review"
        return (f"REVIEW=CAP_REACHED name={name} rounds={rounds} cap={cap}: {rounds} review rounds asked for changes, "
                f"{why_tail}. Do not run another re-check: escalate to the human (`decisions add` "
                f"or `findings add`), run `python scripts/factory.py review-waive {name} --why \"...\"` if all findings are false alarms, "
                f"or run `python scripts/factory.py review-pack {name} --force` only on their word.\n" + msg)
    if has_open:
        return ("blocking review findings are still open on this code.\n" + msg
                + "\nFix the blocking findings and run a re-check (or `review-waive` if all findings are false alarms), then repeat this command.")
    return ("the review on record no longer covers this code.\n" + msg
            + "\nRun that re-check (same reviewer, `recheck` model), then repeat this command.")


def second_opinion(root, name, base=None):
    """Run optional `.factory.json` `second_opinion_cmd` (e.g. Codex, Antigravity `agy`, or Gemini CLI) on `.tasks/<name>.pack.md`."""
    if not NAME_OK.match(name or ""):  # the name becomes .tasks/<name>.second-opinion.md: never `.`, `..` or a path
        return "SECOND_OPINION=ERROR usage: second-opinion <ID|feature> [--base <sha>]", 2
    if base is not None and (not str(base).strip() or str(base).startswith("-")):
        return "SECOND_OPINION=ERROR --base must be a commit or branch ref, not an option", 2
    cfg = factory_cfg(root)
    cmd = str(cfg.get("second_opinion_cmd") or "").strip()
    if not cmd:
        return "SECOND_OPINION=SKIP (set \"second_opinion_cmd\" in .factory.json to run a second-model review)", 0
    tstate, tdetail, _ = trust_status(root)
    if tstate != "OK":  # the command comes from .factory.json and runs on this machine with your rights
        return (f"SECOND_OPINION=ERROR TRUST={tstate} {tdetail}\n\"second_opinion_cmd\" runs on this machine, so it runs only "
                "from command files you approved: `python scripts/factory.py trust` lists them; read them, then `trust --accept`"), 3
    pack = root / ".tasks" / f"{name}.pack.md"
    if not pack.is_file():
        return f"SECOND_OPINION=ERROR .tasks/{name}.pack.md not found (run `python scripts/factory.py review-pack {name}` first)", 2
    prompt_file = root / ".tasks" / f"{name}.second-opinion.prompt.md"
    out_file = root / ".tasks" / f"{name}.second-opinion.md"
    diff_hint = f"git diff {base}...HEAD" if base else "git diff HEAD"
    diff_args = [f"{base}...HEAD"] if base else ["HEAD"]
    rc_d, diff_txt = git(root, "diff", "--no-color", *diff_args)
    if rc_d == 0 and not diff_txt.strip() and base:
        _, diff_txt = git(root, "diff", "--no-color", base)
    diff_txt = diff_txt.strip()
    diff_block = ""
    if diff_txt:
        limit = 40000
        clipped = diff_txt[:limit] + (f"\n... (diff truncated at {limit} chars; run `{diff_hint}` for the rest)" if len(diff_txt) > limit else "")
        diff_block = f"\n## Unified diff (`{diff_hint}`)\n```diff\n{clipped}\n```\n"
    prompt_body = (
        f"You are an independent second-model code reviewer auditing `{name}`.\n"
        f"Do not assume the implementation is correct. Check for bugs, security flaws, race conditions, and missing edge cases.\n"
        f"Inspect the review pack and unified diff below (and read referenced files or run `{diff_hint}` if your CLI has tools).\n"
        f"Report only concrete, verifiable findings (file:line, bug, impact, minimal fix), or say `VERDICT: APPROVE` if none.\n\n"
        + read(pack)[:16000] + "\n" + diff_block
    )
    write_lf(prompt_file, prompt_body)
    if out_file.is_file():
        try:
            out_file.unlink()
        except OSError:
            pass
    env = dict(os.environ, FACTORY_NAME=name, FACTORY_BASE=base or "",
               FACTORY_PACK=f".tasks/{name}.pack.md", FACTORY_PROMPT=f".tasks/{name}.second-opinion.prompt.md",
               FACTORY_OUT=f".tasks/{name}.second-opinion.md")
    tmo = cfg_int(root, "second_opinion_timeout_sec", 300) or 300
    exe = find_bash()
    if not exe:
        return "SECOND_OPINION=ERROR bash not found", 3
    sstart = time.time()
    try:
        r = subprocess.run([exe, "-c", cmd], cwd=str(root), env=env, capture_output=True, timeout=tmo)
        rc = r.returncode
        captured = (r.stdout + r.stderr).decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        log_telemetry(root, "second_opinion", name=name, verdict="TIMEOUT", secs=int(time.time() - sstart))
        return f"SECOND_OPINION=ERROR name={name} timeout={tmo}s", 1
    except Exception as e:
        log_telemetry(root, "second_opinion", name=name, verdict="ERROR", secs=int(time.time() - sstart))
        return f"SECOND_OPINION=ERROR name={name} {type(e).__name__}: {e}", 1
    if not out_file.is_file() or not read(out_file).strip():
        write_lf(out_file, captured or "(no output)\n")
    lines = len(read(out_file).splitlines())
    log_telemetry(root, "second_opinion", name=name, verdict=("OK" if rc == 0 else "ERROR"),
                  rc=rc, secs=int(time.time() - sstart), lines=lines)
    if rc != 0:
        return f"SECOND_OPINION=ERROR name={name} rc={rc} file=.tasks/{name}.second-opinion.md", 1
    return f"SECOND_OPINION=OK name={name} lines={lines} file=.tasks/{name}.second-opinion.md", 0


def verify_cmd(root, name):
    """Run optional `.factory.json` `verify_cmd` (or `scripts/verify.cmd`) for real-user end-to-end verification at ship."""
    import shutil
    if not NAME_OK.match(name or ""):  # never `.` or `..`: the proof folder is cleared first
        return "VERIFY=ERROR usage: verify <feature>", 2
    cfg = factory_cfg(root)
    cmd = str(cfg.get("verify_cmd") or "").strip() or first_cmd(root / "scripts" / "verify.cmd")
    if not cmd:
        return "VERIFY=SKIP (set \"verify_cmd\" in .factory.json or scripts/verify.cmd to run real-user verification at ship)", 0
    tstate, tdetail, _ = trust_status(root)
    if tstate != "OK":  # the command comes from .factory.json or scripts/verify.cmd and runs with your rights
        return (f"VERIFY=ERROR TRUST={tstate} {tdetail}\nthe verify command runs on this machine (or in the box this repo sets up), so it "
                "runs only from command files you approved: `python scripts/factory.py trust` lists them; read them, then `trust --accept`"), 3
    vdir = root / ".tasks" / "verify" / name
    log = root / ".tasks" / "verify" / f"{name}.log"
    if not _no_symlink_under(root, vdir) or not _no_symlink_under(root, log):  # the folder is cleared and filled: never through a link
        return (f"VERIFY=ERROR .tasks/verify/{name} (or a folder above it) is a symlink: the proof folder is cleared and "
                "written, so it must be a plain folder inside this repository. Remove the link"), 3
    if vdir.exists():
        shutil.rmtree(vdir, ignore_errors=True)
    vdir.mkdir(parents=True, exist_ok=True)
    tmo = cfg_int(root, "verify_timeout_sec", 600) or 600
    exe = find_bash()
    if not exe:
        return "VERIFY=ERROR bash not found", 3
    use_box = (effective_box_mode(cfg) in ("strict", "ship")) and (root / "scripts" / "box.sh").is_file() and cfg.get("verify_host") is not True
    rel = f".tasks/verify/{name}"
    env = dict(os.environ, FACTORY_VERIFY_NAME=name, FACTORY_VERIFY_DIR=rel)
    vstart = time.time()
    try:
        if use_box:
            # inside the box: exported, so every command of an `a && b` line sees them; box.sh copies the proof folder to .tasks/box-out/
            back = root / ".tasks" / "box-out" / rel
            shutil.rmtree(back, ignore_errors=True)
            r = subprocess.run([exe, "scripts/box.sh", "run", f"export FACTORY_VERIFY_NAME={name} FACTORY_VERIFY_DIR={rel} && mkdir -p {rel} && {cmd}"],
                               cwd=str(root), env=dict(env, BOX_VERIFY_OUT=rel, BOX_TASK=name, BOX_STEP="verify"), capture_output=True, timeout=tmo)
            if back.is_dir() and _no_symlink_under(root, back) and _no_symlink_under(root, vdir):
                shutil.copytree(back, vdir, symlinks=True, dirs_exist_ok=True)
                shutil.rmtree(back, ignore_errors=True)
        else:
            r = subprocess.run([exe, "-c", cmd], cwd=str(root), env=env, capture_output=True, timeout=tmo)
        rc = r.returncode
        captured = (r.stdout + r.stderr).decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        write_lf(log, f"VERIFY timeout after {tmo}s\n")
        log_telemetry(root, "verify", name=name, verdict="TIMEOUT", rc=124, secs=int(time.time() - vstart), boxed=use_box)
        return f"VERIFY=FAIL name={name} rc=124 timeout={tmo}s log=.tasks/verify/{name}.log", 1
    except Exception as e:
        log_telemetry(root, "verify", name=name, verdict="ERROR", secs=int(time.time() - vstart), boxed=use_box)
        return f"VERIFY=ERROR name={name} {type(e).__name__}: {e}", 1
    write_lf(log, captured)
    artifacts = sum(1 for p in vdir.rglob("*") if p.is_file())
    log_telemetry(root, "verify", name=name, verdict=("PASS" if rc == 0 else "FAIL"),
                  rc=rc, secs=int(time.time() - vstart), artifacts=artifacts, boxed=use_box)
    if rc != 0:
        return f"VERIFY=FAIL name={name} rc={rc} artifacts={artifacts} log=.tasks/verify/{name}.log", 1
    return f"VERIFY=PASS name={name} artifacts={artifacts} log=.tasks/verify/{name}.log", 0


# ------------------------------------------------------------------ review checks: rules that run only when the diff triggers them

CHECKS = ".factory/checks.md"
CHECKS_LOG = ".tasks/checks.log"
CHECKS_MAX = 20
CHECKS_HEAD = ("# Review checks (leader-owned; the human approves each line: `factory.py checks add ...`, then `commit-protected`).\n"
               "# A line reaches a reviewer only when its trigger matches a line the diff adds. A rule needs two sightings before it is\n"
               f"# added, and one no diff has triggered for 60 days is removed. At most {CHECKS_MAX} lines.\n"
               "# - C<n> | trigger: <regex on an added line> | paths: <regex on the file path, or *> | check: <what the reviewer verifies>"
               " | source: <the two sightings> | added: <date>\n")
CHECK_ROW = re.compile(
    r"^- (C\d+) \| trigger: (.+?) \| paths: (.+?) \| check: (.+?) \| source: (.+?) \| added: (\d{4}-\d{2}-\d{2})"
    r"(?: \| mode: (observe|enforce))?[ \t]*$", re.M)


def load_checks(root):
    p, out = root / CHECKS, []
    for m in CHECK_ROW.finditer(read(p) if p.is_file() else ""):
        try:
            out.append({"id": m.group(1), "trigger": re.compile(m.group(2)), "paths": None if m.group(3).strip() == "*" else re.compile(m.group(3)),
                        "check": m.group(4), "source": m.group(5), "added": m.group(6), "mode": m.group(7) or "enforce"})
        except re.error:
            continue
    return out


def checks_cmd(root, argv):
    """list (hits and what to prune) | add "<trigger regex>" "<what to verify>" "<sighting 1>" ["<sighting 2>"] [--paths <regex>] [--observe] | promote <C#>"""
    import datetime
    p = root / CHECKS
    text = read(p) if p.is_file() else CHECKS_HEAD
    rows = load_checks(root)
    if len(argv) > 1 and argv[1] == "add":
        observe = "--observe" in argv[2:]
        paths = opt(argv, "--paths", "*")
        pos = [a for i, a in enumerate(argv[2:], 2) if a not in ("--paths", "--observe") and argv[i - 1] != "--paths"]
        srcs = list(dict.fromkeys(s.strip() for s in pos[2:] if s.strip()))
        if not observe and (len(pos) < 4 or len(srcs) < 2 or not pos[0].strip() or not pos[1].strip()):
            return ("CHECKS=ERROR usage: checks add \"<trigger regex>\" \"<what the reviewer verifies>\" \"<sighting 1>\" \"<sighting 2>\" [--paths <regex>] [--observe]. "
                    "A rule needs two different sightings (a PR, an incident, a reviewer eval): a bug seen once is a guardrail or an eval, not a rule (or pass --observe for shadow mode)"), 2
        if observe and (len(pos) < 3 or len(srcs) < 1 or not pos[0].strip() or not pos[1].strip()):
            return "CHECKS=ERROR usage: checks add \"<trigger regex>\" \"<what the reviewer verifies>\" \"<sighting 1>\" [--paths <regex>] --observe", 2
        try:
            re.compile(pos[0])
            if paths != "*":
                re.compile(paths)
        except re.error as e:
            return f"CHECKS=ERROR the trigger or paths is not a valid regular expression: {e}", 2
        if any("\n" in a or " | " in a for a in [pos[0], paths]):
            return "CHECKS=ERROR a trigger can't contain ` | ` or a line break", 2
        if len(CHECK_ROW.findall(text)) >= CHECKS_MAX:
            return f"CHECKS=ERROR {CHECKS} already has {CHECKS_MAX} lines: remove one first (`factory.py checks` says which never trigger)", 2
        n = max([int(i[1:]) for i in re.findall(r"^- (C\d+) ", text, re.M)] or [0]) + 1
        clean = [a.replace(" | ", " / ").replace("\n", " ").strip() for a in [pos[1], "; ".join(srcs)]]
        mode_tail = " | mode: observe" if observe else ""
        write_lf(p, text.rstrip("\n") + f"\n- C{n} | trigger: {pos[0]} | paths: {paths} | check: {clean[0]} | source: {clean[1]} | added: {time.strftime('%Y-%m-%d')}{mode_tail}\n")
        mtxt = " mode=observe" if observe else ""
        return f"CHECKS=ADDED C{n}{mtxt} file={CHECKS} (now `python scripts/factory.py commit-protected \"chore: review check C{n}\" --files {CHECKS}`: the human's yes is the approval)", 0
    if len(argv) > 1 and argv[1] == "promote":
        cid = (argv[2] if len(argv) > 2 else "").strip().upper()
        if not re.fullmatch(r"C\d+", cid):
            return "CHECKS=ERROR usage: checks promote <C#>", 2
        if not p.is_file():
            return f"CHECKS=ERROR no check {cid} in {CHECKS}", 1
        hit_m = next((m for m in CHECK_ROW.finditer(text) if m.group(1) == cid), None)
        if not hit_m:
            return f"CHECKS=ERROR no check {cid} in {CHECKS}", 1
        if (hit_m.group(7) or "enforce") != "observe":
            return f"CHECKS=OK {cid} is already enforced in {CHECKS}", 0
        new_line = re.sub(r" \| mode: observe(?=[ \t]*$)", "", hit_m.group(0))
        write_lf(p, text.replace(hit_m.group(0), new_line, 1))
        return f"CHECKS=PROMOTED {cid} mode=enforce file={CHECKS} (now `python scripts/factory.py commit-protected \"chore: promote review check {cid}\" --files {CHECKS}`)", 0
    if not rows:
        return f"CHECKS=EMPTY no review checks yet ({CHECKS}); add one when the same mistake shows up a second time", 0
    hits = {}
    lf = root / CHECKS_LOG
    for l in (read(lf).splitlines() if lf.is_file() else []):
        r = l.split()
        if len(r) >= 2:
            hits.setdefault(r[1], []).append(r[0])
    old = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
    lines, prune = [], []
    n_obs = sum(1 for c in rows if c.get("mode") == "observe")
    for c in rows:
        h = sorted(hits.get(c["id"], []))
        mtag = " [observe]" if c.get("mode") == "observe" else ""
        lines.append(f"- {c['id']}{mtag} hits={len(h)} last={h[-1] if h else 'never'} added={c['added']} | {c['trigger'].pattern} | {c['check'][:90]}")
        if c["added"] < old and (not h or h[-1] < old):
            prune.append(c["id"])
    lines += [f"PRUNE? {i}: no diff has triggered it in 60 days (remove the line, commit with commit-protected)" for i in prune]
    obs_txt = f" observe={n_obs}" if n_obs else ""
    return "\n".join(lines + [f"CHECKS=OK n={len(rows)}{obs_txt} prune={len(prune)} file={CHECKS}"]), 0


# ------------------------------------------------------------------ CLI

# ------------------------------------------------------------------ design: decision records, the architecture report, pinned versions

DECISIONS_FILE = "docs/decisions.md"
ARCH_FILE = "docs/architecture.md"
DECISIONS_HEAD = ("# Decisions (leader-owned: the durable choices of this project, and what research found for them)\n"
                  "# A record here outranks a book or a web page: a spec reuses it instead of asking or researching again.\n"
                  "# `python scripts/factory.py decisions add ...` writes one; `decisions find <words>` looks one up.\n")
DR_RE = re.compile(r"^##\s+(DR\d+)\s*:\s*(.+?)\s*$", re.M)
DESIGN_RE = re.compile(r"^\s*-\s*\**(DF\d+)\**\s*\[([^\]]*)\]\s*(.*)$", re.M)
DESIGN_DONE_RE = re.compile(r"(?:->|→)\s*(?:DR\d+|accepted\b|cut\b)", re.I)
ARCH_SECTIONS = ("Parts", "Data", "Boundaries", "Problems")
LOCK_NAMES = ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "poetry.lock", "uv.lock", "Cargo.lock",
              "pubspec.lock", "go.mod", "Gemfile.lock", "composer.lock")


def design_lint(text, fails, warns, limit=5):
    """The spec's `## Design notes`: every design finding says what is wrong, why it matters and what it should be; a
    blocking one needs an outcome before the spec counts as approved."""
    dn = section(text, "Design notes")
    approved = bool(re.search(r"(?im)^Status:\s*(?:approved|done)", text))
    if dn is None:
        if not approved:
            warns.append("no `## Design notes` section (decisions reused, pinned versions, design findings; write `none: <why>` when nothing applies)")
        return
    found = DESIGN_RE.findall(dn)
    if len(found) > limit:
        warns.append(f"{len(found)} design findings (the cap is {limit}, \"design_findings_max\"): keep the ones that matter most, so they get read")
    for m in DESIGN_RE.finditer(dn):
        fid, kind, rest = m.group(1), m.group(2).strip().lower(), m.group(3)
        if kind not in ("blocking", "note"):
            fails.append(f"design finding {fid}: the kind is `[blocking]` or `[note]`, not `[{m.group(2)}]`")
            continue
        miss = [k for k in ("why:", "should be:") if k not in rest.lower()]
        if miss:
            fails.append(f"design finding {fid} lacks `{'` and `'.join(miss)}`: `- {fid} [{kind}] <where>: <problem> | why: <what it "
                         "costs later> | should be: <the better shape> | cost: <of changing now> | source: <DR, file or link>`")
        if kind == "blocking" and not DESIGN_DONE_RE.search(rest):
            (fails if approved else warns).append(
                f"design finding {fid} is blocking and has no outcome (`-> DR<n>`, `-> accepted: <who, why>` or `-> cut`): "
                + ("an approved spec can't carry one" if approved else "intake asks the human"))


def decision_records(root):
    """[{id, title, fields {lower-case name: value}, text}] from docs/decisions.md."""
    f = root / DECISIONS_FILE
    text = read(f) if f.is_file() else ""
    heads = list(DR_RE.finditer(text))
    out = []
    for i, m in enumerate(heads):
        body = text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        fields = {k.strip().lower(): v.strip() for k, v in re.findall(r"^([A-Z][A-Za-z ]{1,14}):[ \t]*(.*)$", body, re.M)}
        out.append({"id": m.group(1), "title": m.group(2), "fields": fields, "text": (m.group(0) + body).strip()})
    return out


def decision_problems(recs, today=None):
    """(malformed, stale): a record needs Date, By, Decision and Why; an active one whose `Review by` date passed is stale."""
    today = today or time.strftime("%Y-%m-%d")
    bad, stale, seen = [], [], set()
    for r in recs:
        f = r["fields"]
        if r["id"] in seen:
            bad.append(f"{r['id']}: the number is used twice")
        seen.add(r["id"])
        miss = [k for k in ("date", "by", "decision", "why") if not f.get(k)]
        if miss:
            bad.append(f"{r['id']}: no `{'`, `'.join(k.capitalize() for k in miss)}:` line")
        rb = f.get("review by", "")
        if decision_active(r) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rb) and rb < today:
            stale.append(r)
    return bad, stale


def decision_active(r):
    return (r["fields"].get("status") or "active").lower().startswith("active")


def decisions_cmd(root, argv):
    """`decisions` lists the records, `decisions find <words>` prints the ones that match, `decisions add "<title>"
    --decision .. --why .. [--applies ..] [--by human|advisor|leader] [--sources ..] [--review-months N] [--supersedes DR<n>]` writes one."""
    recs = decision_records(root)
    sub = argv[0] if argv else ""
    if sub == "find":
        words = [w.lower() for w in argv[1:] if not w.startswith("--") and len(w) > 2]
        if not words:
            return 'DECISIONS=ERROR usage: decisions find <words that name the topic>', 2
        scored = []
        for r in recs:
            hay = " ".join([r["title"], r["fields"].get("applies to", ""), r["fields"].get("decision", "")]).lower()
            n = sum(1 for w in words if w in hay)
            if n:
                scored.append((n, decision_active(r), r))
        scored.sort(key=lambda x: (-x[1], -x[0]))
        if not scored:
            return f"DECISIONS=NONE nothing in {DECISIONS_FILE} matches: {' '.join(words)}", 0
        _, stale = decision_problems(recs)
        out = []
        for _, active, r in scored[:5]:
            note = "" if active else "   (not in force)"
            note += "   (STALE: its review date passed; check it again before relying on it)" if r in stale else ""
            out.append(r["text"] + note)
        return "\n\n".join(out) + f"\nDECISIONS=FOUND {len(scored)} shown={min(len(scored), 5)}", 0
    if sub == "add":
        title = argv[1].strip() if len(argv) > 1 and not argv[1].startswith("--") else ""
        dec, why, by = opt(argv, "--decision"), opt(argv, "--why"), (opt(argv, "--by") or "leader").lower()
        if not title or not dec or not why or by not in ("human", "advisor", "leader"):
            return ('DECISIONS=ERROR usage: decisions add "<title>" --decision "<what>" --why "<reason>" [--applies "<topics, paths>"] '
                    '[--by human|advisor|leader] [--sources "<link (read <date>); ...>"] [--against "<what was advised instead, and why>"] '
                    '[--debt "<what this quick fix costs later>"] [--review-months <n>] [--supersedes DR<n>]. '
                    '--by human also needs --said "<the human\'s own words that decided it>"; what you add to carry it out goes in --adds "<...>". '
                    'A fact the human stated, on which your own decision rests: --by leader --told "<their statement>"'), 2
        said, adds, told = opt(argv, "--said"), opt(argv, "--adds"), opt(argv, "--told")
        if any("\n" in (v or "") for v in (title, dec, why, opt(argv, "--applies"), opt(argv, "--sources"), said, adds, told)):
            return "DECISIONS=ERROR one line per field", 2
        adds = re.sub(r"^\s*(?:the\s+)?leader(?:\s+adds)?\s*:\s*", "", adds or "", flags=re.I) or None   # the field's name already says whose it is
        if told and by == "human":   # they stated a fact; what follows from it is the leader's call, and holds while the fact does
            return "DECISIONS=ERROR --told is a fact the human stated, not their choice: record what follows from it with --by leader", 2
        if by == "human" and not (said or "").strip():   # a record in the human's name quotes the reply that decided it, so they can check it
            return ('DECISIONS=ERROR a record by the human needs --said "<their own words that decided it>". A reply that names no option '
                    '("it is fine", "ok", "stop arguing") is not a decision: ask once more, with the options'), 2
        if said and by != "human":
            return "DECISIONS=ERROR --said is for --by human", 2
        sup = (opt(argv, "--supersedes") or "").upper()
        if sup and sup not in {r["id"] for r in recs}:
            return f"DECISIONS=ERROR no record {sup} to supersede", 2
        n = max([int(r["id"][2:]) for r in recs] + [0]) + 1
        today = time.strftime("%Y-%m-%d")
        sources = opt(argv, "--sources")
        months = opt(argv, "--review-months") or ""
        lines = [f"## DR{n}: {title}", f"Date: {today}", f"By: {by}", "Status: active"]
        lines += [f"Applies to: {opt(argv, '--applies')}"] if opt(argv, "--applies") else []
        against, debt = opt(argv, "--against"), opt(argv, "--debt")
        if any("\n" in (v or "") for v in (against, debt)):
            return "DECISIONS=ERROR one line per field", 2
        lines += [f"Decision: {dec}", f"Why: {why}"]
        lines += [f"Said: {said.strip()}"] if said else []       # the human's words; Decision holds no more than they cover
        lines += [f"Told: {told.strip()}"] if told else []       # a fact the human stated; the decision holds while it is true
        lines += [f"Leader adds: {adds}"] if adds else []        # how the leader carries it out: not the human's, and theirs to strike
        lines += [f"Against: {against}"] if against else []   # what was advised instead, and why: the choice went the other way
        lines += [f"Debt: {debt}"] if debt else []            # a quick fix: what it costs later
        lines += [f"Sources: {sources}"] if sources else []
        months = months or ("6" if debt else "12" if against or told or sources else "")   # a quick fix: 6 months, also with sources   # a choice made against advice is looked at again, debt or not
        if months:
            if not months.isdigit() or not 1 <= int(months) <= 60:
                return "DECISIONS=ERROR --review-months is a number from 1 to 60", 2
            y, mo = divmod(int(today[5:7]) - 1 + int(months), 12)
            lines.append(f"Review by: {int(today[:4]) + y:04d}-{mo + 1:02d}-{min(int(today[8:]), 28):02d}")
        f = root / DECISIONS_FILE
        text = read(f) if f.is_file() else DECISIONS_HEAD
        if sup:
            head = re.search(r"^##\s+" + sup + r"\s*:.*$", text, re.M)
            nxt = DR_RE.search(text, head.end())
            block = text[head.start():nxt.start() if nxt else len(text)]
            new = re.sub(r"(?m)^Status:.*$", f"Status: superseded by DR{n}", block, count=1) if re.search(r"(?m)^Status:", block) \
                else block.rstrip("\n") + f"\nStatus: superseded by DR{n}\n\n"
            text = text.replace(block, new, 1)
        f.parent.mkdir(parents=True, exist_ok=True)
        write_lf(f, text.rstrip("\n") + "\n\n" + "\n".join(lines) + "\n")
        return f"DECISIONS=ADDED DR{n} file={DECISIONS_FILE} (name it in the spec's Design notes; it is committed with the spec)", 0
    if sub:
        return "DECISIONS=ERROR usage: decisions | decisions find <words> | decisions add \"<title>\" --decision .. --why ..", 2
    bad, stale = decision_problems(recs)
    lines = [f"- {r['id']} [{r['fields'].get('by', '?')}{', against advice' if r['fields'].get('against') else ''}{', quick fix' if r['fields'].get('debt') else ''}] "
             f"{r['title']}" + (f" | applies to: {r['fields']['applies to']}" if r["fields"].get("applies to") else "")
             for r in recs if decision_active(r)]
    lines += [f"STALE {r['id']}: review by {r['fields'].get('review by')} has passed ({r['title']}): check it again, then add a record that supersedes it" for r in stale]
    lines += [f"ERROR {b}" for b in bad]
    state = "ERROR" if bad else "STALE" if stale else "OK"
    active = sum(1 for r in recs if decision_active(r))
    return "\n".join(lines + [f"DECISIONS={state} records={len(recs)} active={active} stale={len(stale)} file={DECISIONS_FILE}"]), 1 if bad else 0


def arch_file(root):
    raw = str(factory_cfg(root).get("architecture_path") or "").strip()
    if raw:
        p = re.sub(r"^(?:\./)+", "", norm(raw))
        if p and not os.path.isabs(p) and ".." not in Path(p).parts and not p.startswith(("/", "\\")):
            return p
    return ARCH_FILE


def arch_case_clash(root, target):
    """Detect a file differing only in case from `target` (e.g. docs/ARCHITECTURE.md vs docs/architecture.md)."""
    tp = Path(target)
    parent = root / tp.parent
    want = tp.name
    if parent.is_dir():
        try:
            names = [x.name for x in parent.iterdir()]
        except OSError:
            names = []
        other = next((n for n in names if n.lower() == want.lower() and n != want), None)
        if other and want not in names:
            return norm(tp.parent / other) if str(tp.parent) != "." else other
    rc, out = git(root, "-c", "core.quotePath=false", "ls-files", "--", norm(tp.parent) if str(tp.parent) != "." else ".")
    if rc == 0:
        tracked = [norm(l) for l in out.splitlines() if l.strip()]
        other = next((p for p in tracked if p.lower() == target.lower() and p != target), None)
        if other and target not in tracked:
            return other
    return None


def architecture(root):
    """Is docs/architecture.md (or .factory.json `architecture_path`) there, complete and still about this code?
    ARCH=OK|STALE|MISSING|CLASH. It is stale when more source files changed since its `As of:` commit than
    "architecture_stale_files" (default 60), or it is older than "architecture_stale_days" (default 180)."""
    target = arch_file(root)
    clash = arch_case_clash(root, target)
    if clash:
        return (f"ARCH=CLASH {clash} differs only in case from {target} (writing {target} on Windows/macOS would overwrite it): "
                f"set \"architecture_path\" in .factory.json (e.g. \"docs/factory-architecture.md\")"), 1
    f = root / target
    if not f.is_file():
        return f"ARCH=MISSING {target} does not exist (the leader writes it once per project: /factory-architecture)", 1
    text, cfg = read(f), factory_cfg(root)
    lines = [f"- no `## {n}` section" for n in ARCH_SECTIONS if section(text, n) is None]
    open_p = [m.group(1) for m in re.finditer(r"^\s*-\s*\**(P\d+)\**\s*\[blocking\]\s*(.*)$", section(text, "Problems") or "", re.M | re.I)
              if not re.search(r"(?:->|→)\s*(?:DR\d+|fixed\b|accepted\b)", m.group(2), re.I)]
    m = re.search(r"(?im)^As of:\s*([0-9a-f]{7,40})\b(?:\s+(\d{4}-\d{2}-\d{2}))?", text)
    sha = m.group(1) if m else ""
    known = bool(sha) and git(root, "cat-file", "-e", sha + "^{commit}")[0] == 0
    changed, why = 0, ""
    limit = cfg.get("architecture_stale_files")
    limit = limit if isinstance(limit, int) and limit > 0 else 60
    days = cfg.get("architecture_stale_days")
    days = days if isinstance(days, int) and days > 0 else 180
    if not known:
        why = "no `As of: <commit> <date>` line that names a commit of this repository"
    else:
        names = git(root, "-c", "core.quotePath=false", "diff", "--name-only", sha, "HEAD")[1].splitlines()
        skip = re.compile(r"(?i)^(docs|\.tasks|\.factory|\.claude|\.agents|\.agent|\.gemini|\.cursor|\.opencode|\.codex|\.github|\.githooks|\.vscode)/|^\.factory\.json$|\.(md|lock|snap|png|jpe?g|svg|gif|webp)$|(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock)$")
        changed = sum(1 for n in names if n and not skip.search(n) and not TEST_FILE_RE.search(n))
        if changed > limit:
            why = f"{changed} source files changed since {sha[:7]} (limit {limit})"
        elif m.group(2):
            try:
                age = int((time.time() - time.mktime(time.strptime(m.group(2), "%Y-%m-%d"))) // 86400)
            except ValueError:
                age = 0
            if age > days:
                why = f"written {age} days ago (limit {days})"
    lines += [f"- blocking problem {p} has no outcome (`-> DR<n>`, `-> fixed <sha>` or `-> accepted: <who, why>`)" for p in open_p]
    state = "STALE" if why or any(l.startswith("- no `##") for l in lines) else "OK"
    tail = f"ARCH={state} changed={changed} limit={limit} open_blocking={len(open_p)} file={target}" + (f" ({why}: the leader updates it, /factory-architecture)" if why else "")
    return "\n".join(lines + [tail]), 0 if state == "OK" else 1


def _pkg(name):
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def lock_versions(path):
    """{normalised package name: set of versions} from one lockfile. Unknown formats give {}."""
    name, out = path.name, {}

    def put(k, v):
        if k and v:
            out.setdefault(_pkg(k), set()).add(v.strip().strip("'\""))
    try:
        text = read(path)
        if name in ("package-lock.json", "npm-shrinkwrap.json"):
            data = json.loads(text)
            for k, v in (data.get("packages") or {}).items():
                if k.startswith("node_modules/") and "/node_modules/" not in k[len("node_modules/"):] and isinstance(v, dict):
                    put(k[len("node_modules/"):], str(v.get("version") or ""))
            for k, v in (data.get("dependencies") or {}).items():  # lockfile version 1
                if isinstance(v, dict) and _pkg(k) not in out:
                    put(k, str(v.get("version") or ""))
        elif name == "composer.lock":
            data = json.loads(text)
            for p in (data.get("packages") or []) + (data.get("packages-dev") or []):
                put(str(p.get("name") or ""), str(p.get("version") or ""))
        elif name == "pnpm-lock.yaml":
            for k, v in re.findall(r"(?m)^\s{4,8}'?(@?[\w.\-]+(?:/[\w.\-]+)?)'?:\s*\n\s+specifier:[^\n]*\n\s+version:\s*'?([^\s('\"]+)", text):
                put(k, v)
            for k, v in re.findall(r"(?m)^\s{2}'?/?(@?[\w.\-]+(?:/[\w.\-]+)?)@(\d[^:('\s]*)", text):
                if _pkg(k) not in out:
                    put(k, v)
        elif name == "yarn.lock":
            for k, v in re.findall(r'(?m)^"?(@?[^@\s",]+)@[^\n]*:\n(?:[ \t]+[^\n]*\n)*?[ \t]+version:?[ \t]+"?([^"\s]+)', text):
                put(k, v)
        elif name in ("poetry.lock", "uv.lock", "Cargo.lock"):
            for k, v in re.findall(r'(?m)^name\s*=\s*"([^"]+)"\s*\nversion\s*=\s*"([^"]+)"', text):
                put(k, v)
        elif name == "pubspec.lock":
            for k, v in re.findall(r'(?m)^  ([\w.\-]+):\n(?:    [^\n]*\n)*?    version:\s*"([^"]+)"', text):
                put(k, v)
        elif name == "go.mod":
            for k, v in re.findall(r"(?m)^\s*(?:require\s+)?([\w.\-]+(?:/[\w.\-]+)+)\s+v(\d[\w.+\-]*)", text):
                put(k, v)
                put(k.rsplit("/", 1)[-1], v)
        elif name == "Gemfile.lock":
            for k, v in re.findall(r"(?m)^    ([\w.\-]+) \(([^)\s]+)\)", text):
                put(k, v)
        elif name.startswith("requirements") and name.endswith(".txt"):
            for k, v in re.findall(r"(?m)^\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([^\s;#\\]+)", text):
                put(k, v)
    except Exception:
        return {}
    return out


def versions_cmd(root, names):
    """The exact version of each named package, from the lockfiles: a spec states the version it designs for instead of one
    remembered. No name: the direct dependencies of the root package.json."""
    rc, ls = git(root, "-c", "core.quotePath=false", "ls-files")
    files = [l for l in ls.splitlines() if l] if rc == 0 else [norm(p.relative_to(root)) for p in root.glob("*") if p.is_file()]
    locks = sorted((f for f in files if (f.rsplit("/", 1)[-1] in LOCK_NAMES or re.search(r"(^|/)requirements[^/]*\.txt$", f)) and "node_modules/" not in f),
                   key=lambda f: (f.count("/"), f))
    if not locks:
        return "VERSIONS=NONE no lockfile is tracked in this repository: name the version from the manifest, and say it isn't pinned", 1
    found = [(f, lock_versions(root / f)) for f in locks]
    if not names:
        try:
            pj = json.loads(read(root / "package.json"))
            names = sorted({**(pj.get("dependencies") or {}), **(pj.get("devDependencies") or {})})
        except Exception:
            names = []
        if not names:
            return "VERSIONS=ERROR usage: versions <package> [<package> ...] (no root package.json to list from)", 2
    lines, unknown = [], 0
    for n in names:
        hits = [(f, sorted(v[_pkg(n)])) for f, v in found if _pkg(n) in v]
        if not hits:
            unknown += 1
            lines.append(f"VERSION {n} ? (in no lockfile: say so in the spec, don't guess one)")
        for f, vs in hits[:3]:
            lines.append(f"VERSION {n} {' and '.join(vs[:4])} ({f})")
    return "\n".join(lines + [f"VERSIONS={'PARTIAL' if unknown else 'OK'} asked={len(names)} unknown={unknown} lockfiles={len(locks)}"]), 0


# ------------------------------------------------------------------ kit notes, the challenger's eval, tidy

KIT_NOTES = "docs/kit-notes.md"
GUARDRAILS = "docs/guardrails.md"
KIT_NOTES_HEAD = ("# Kit notes (leader-owned): what the build kit itself got wrong or made harder than it should be.\n"
                  "# The leader adds a line when it happens; the human reads the open ones at the end of a feature.\n"
                  "# - [ ] K<n> <date> <kind> (<task>): <what happened> | seen: <n> | idea: <what would fix it>\n"
                  "# - [x] K<n> ... | done <date>: <how>        - [~] K<n> ... | dropped <date>: <why>\n")
KIT_NOTE_KINDS = ("guard", "gate", "skill", "review", "device", "box", "docs", "other")
KIT_NOTE_RE = re.compile(r"^- \[([ x~])\] (K\d+) (\d{4}-\d{2}-\d{2}) (\w+)(?: \(([^)]*)\))?: (.*)$")


KIT_NOTES_MARK = ".tasks/.kit-notes"  # content id of docs/kit-notes.md after the last `kit-notes` command (leader only)


def leader_wrote_notes(root):
    mark = root / KIT_NOTES_MARK
    if not mark.is_file():
        return False
    now = file_id(root, KIT_NOTES)  # "-" (no file) and "?" (git could not hash it) are not content ids: they match nothing
    return bool(re.fullmatch(r"[0-9a-f]{40}", now)) and read(mark).strip() == now


def write_kit_notes(root, text):
    write_lf(root / KIT_NOTES, text)
    try:
        write_lf(root / KIT_NOTES_MARK, file_id(root, KIT_NOTES) + "\n")
    except OSError:
        pass


def _note_key(text):
    return re.sub(r"[^a-z0-9]+", " ", text.split(" | ")[0].lower()).strip()


def kit_notes(root):
    f = root / KIT_NOTES
    out = []
    for line in (read(f).splitlines() if f.is_file() else []):
        m = KIT_NOTE_RE.match(line)
        if m:
            seen = re.search(r"\| seen: (\d+)", m.group(6))
            out.append({"state": m.group(1), "id": m.group(2), "date": m.group(3), "kind": m.group(4), "task": m.group(5) or "",
                        "text": m.group(6), "seen": int(seen.group(1)) if seen else 1, "line": line})
    return out


def kit_notes_cmd(root, argv):
    """`kit-notes` lists the open notes, `add "<what happened>" [--kind ..] [--task <ID>] [--idea "<fix>"]` writes one (the
    same note again raises its `seen` count), `done K<n> "<how>"` and `drop K<n> "<why>"` close one."""
    f = root / KIT_NOTES
    notes = kit_notes(root)
    sub = argv[0] if argv else ""
    today = time.strftime("%Y-%m-%d")
    text = read(f) if f.is_file() else KIT_NOTES_HEAD
    if sub == "add":
        what = argv[1].strip() if len(argv) > 1 and not argv[1].startswith("--") else ""
        kind = (opt(argv, "--kind") or "other").lower()
        if not what or "\n" in what or kind not in KIT_NOTE_KINDS:
            return f'KITNOTES=ERROR usage: kit-notes add "<what happened, one line>" [--kind {"|".join(KIT_NOTE_KINDS)}] [--task <ID>] [--idea "<what would fix it>"]', 2
        what = what.replace(" | ", " / ")
        same = next((n for n in notes if n["state"] == " " and _note_key(n["text"]) == _note_key(what)), None)
        if same:
            new = re.sub(r"\| seen: \d+", f"| seen: {same['seen'] + 1}", same["line"])
            write_kit_notes(root, text.replace(same["line"], new, 1))
            return f"KITNOTES=SEEN {same['id']} seen={same['seen'] + 1} file={KIT_NOTES}", 0
        n = max([int(x["id"][1:]) for x in notes] + [0]) + 1
        task = opt(argv, "--task")
        line = f"- [ ] K{n} {today} {kind}" + (f" ({task})" if task else "") + f": {what} | seen: 1"
        line += f" | idea: {opt(argv, '--idea').replace(chr(10), ' ')}" if opt(argv, "--idea") else ""
        write_kit_notes(root, text.rstrip("\n") + "\n" + line + "\n")
        return f"KITNOTES=ADDED K{n} file={KIT_NOTES}", 0
    if sub in ("done", "drop"):
        kid = (argv[1] if len(argv) > 1 else "").upper()
        why = argv[2].strip().replace("\n", " ") if len(argv) > 2 else ""
        note = next((n for n in notes if n["id"] == kid and n["state"] == " "), None)
        if not note or not why:
            return f'KITNOTES=ERROR usage: kit-notes {sub} K<n> "<{"how it was fixed" if sub == "done" else "why it is dropped"}>" (an open note)', 2
        new = note["line"].replace("- [ ]", "- [x]" if sub == "done" else "- [~]", 1) + f" | {'done' if sub == 'done' else 'dropped'} {today}: {why}"
        write_kit_notes(root, text.replace(note["line"], new, 1))
        return f"KITNOTES={'DONE' if sub == 'done' else 'DROPPED'} {kid} file={KIT_NOTES}", 0
    if sub:
        return "KITNOTES=ERROR usage: kit-notes | kit-notes add \"<what>\" .. | kit-notes done K<n> \"<how>\" | kit-notes drop K<n> \"<why>\"", 2
    op = sorted((n for n in notes if n["state"] == " "), key=lambda n: -n["seen"])
    lines = [f"- {n['id']} [{n['kind']}] seen {n['seen']}x: {n['text'].split(' | seen:')[0]}"
             + (" | idea: " + n["text"].split(" | idea: ", 1)[1] if " | idea: " in n["text"] else "") for n in op]
    return "\n".join(lines + [f"KITNOTES={'OPEN' if op else 'OK'} open={len(op)} closed={len(notes) - len(op)} file={KIT_NOTES}"]), 0


TELEMETRY_LOG = ".tasks/telemetry.jsonl"


def _classify_hook_rule(hook_name, why):
    """Map a hook refusal/block message to a stable rule slug for telemetry grouping."""
    if hook_name == "permission_denied":
        return "auto_mode"
    s = (why or "").lower()
    if hook_name == "subagent_stop" or "evidence check" in s:
        return "evidence_check"
    if "review=cap_reached" in s:
        return "review_cap"
    if "review findings are still open" in s or "no longer covers this code" in s:
        return "review_stale"
    if "outside its owns" in s or "in-tree builder" in s:
        return "owns_scope"
    if "may write inside this repository" in s or "writes inside this repository" in s or "outside this repository" in s:
        return "outside_write"
    if "leader-owned" in s or "gate stamp is written only" in s or "only their own files in .tasks/" in s:
        return "protected_file"
    if "home directory" in s or "whole drive" in s:
        return "home_scan"
    if "--no-verify" in s or "hooks are not active" in s or "is the leader's job" in s:
        return "git_policy"
    if "this repo has a box" in s or "use the bash tool" in s or "not allowed in boxed repo" in s:
        return "strict_box_host"
    if "loopback" in s or "on the network" in s or "start `docker`" in s:
        return "network_isolation"
    if "question dialog" in s or "only the leader asks" in s:
        return "question_policy"
    return "guard_policy"


def _clip_words(s, limit=130):
    s = (s or "").strip()
    if len(s) <= limit:
        return s
    cut = s.rfind(" ", max(40, limit - 35), limit - 3)
    return (s[:cut] if cut > 0 else s[:limit - 3]).rstrip(" ,;:-") + "..."


def _parse_last_window(raw):
    """Parse `--last <Nd|Nh|Nm|Nw|N>` into `(since_iso_or_None, tail_count_or_None, err_or_None)`."""
    from datetime import datetime, timedelta, timezone
    s = (raw or "").strip().lower()
    if not s:
        return None, None, "TELEMETRY=ERROR --last requires a duration (e.g. 24h, 7d) or event count (e.g. 50)"
    if s.isdigit():
        n = int(s)
        if n <= 0:
            return None, None, "TELEMETRY=ERROR --last event count must be >= 1"
        return None, n, None
    m = re.fullmatch(r"(\d+)([mhdw])", s)
    if not m or int(m.group(1)) <= 0:
        return None, None, f"TELEMETRY=ERROR invalid --last '{raw}' (use e.g. 30m, 24h, 7d, 2w, or event count 50)"
    amt, unit = int(m.group(1)), m.group(2)
    mult = {"m": 60, "h": 3600, "d": 86400, "w": 604800}[unit]
    dt = datetime.now(timezone.utc) - timedelta(seconds=amt * mult)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000Z"), None, None


def log_telemetry(root, ev, **fields):
    """Append one metadata-only JSONL telemetry record to `.tasks/telemetry.jsonl` (<1ms, never fails a hook, never logs secrets)."""
    if not root or os.environ.get("FACTORY_DOCTOR_PROBE") == "1":
        return
    try:
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ev": str(ev)}
        for k, v in fields.items():
            if v is None:
                continue
            if isinstance(v, str):
                s = re.sub(r"\s+", " ", v).strip()
                s = re.sub(r"^\[factory(?: evidence check)?\]\s*", "", s)
                rec[k] = s[:220]
            else:
                rec[k] = v
        if "feat" not in rec and feature_open(root):
            cf = state_feature(root)[0]
            if cf:
                rec["feat"] = cf[:48]
        d = Path(root) / ".tasks"
        d.mkdir(exist_ok=True)
        with open(Path(root) / TELEMETRY_LOG, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
    except OSError:
        pass


def telemetry_summary(root, since=None, until=None, feature=None, last=None, as_json=False):
    """Parse `.tasks/telemetry.jsonl` and surface gate/box bottlenecks, hook friction, and auto-flagged hotspots."""
    tf = Path(root) / TELEMETRY_LOG
    if last is not None:
        last_since, tail_n, lerr = _parse_last_window(last)
        if lerr:
            return lerr, [], lerr, 2
    else:
        last_since, tail_n = None, None
    feat_slug, feat_tasks, feat_base_b = "", set(), None
    if feature:
        f_arg = str(feature).strip()
        if f_arg.lower() in ("active", "current"):
            feat_slug, spec_rel, _ = state_feature(root)
            if not feat_slug:
                empty_msg = "TELEMETRY=EMPTY no active feature in .tasks/STATE.md"
                if as_json:
                    return json.dumps({"status": "EMPTY", "reason": "no_active_feature", "events": 0, "file": TELEMETRY_LOG}, indent=2), [], empty_msg, 0
                return empty_msg, [], f"TELEMETRY=EMPTY events=0 file={TELEMETRY_LOG}", 0
        else:
            feat_slug = re.sub(r"\.md$", "", norm(f_arg).rsplit("/", 1)[-1])
            spec_rel = f"docs/specs/{feat_slug}.md"
        sp_f = Path(root) / spec_rel
        if sp_f.is_file():
            stxt = read(sp_f)
            feat_tasks = {t["id"] for t in parse_graph(stxt)}
            bm = re.search(r"\bBASE\s*[:=]\s*([0-9a-fA-F]{7,40})\b", stxt)
            if bm and git(root, "cat-file", "-e", bm.group(1) + "^{commit}")[0] == 0:
                b_iso = git(root, "show", "-s", "--format=%cI", bm.group(1))[1].strip()
                feat_base_b = utc_bound(b_iso)
    if not tf.is_file():
        empty_s = f"TELEMETRY=EMPTY events=0 file={TELEMETRY_LOG}"
        if as_json:
            return json.dumps({"status": "EMPTY", "events": 0, "file": TELEMETRY_LOG}, indent=2), [], empty_s, 0
        return (f"TELEMETRY=EMPTY no events yet in {TELEMETRY_LOG} (recorded automatically by gate.sh, box.sh, web.sh, hooks, and reviews)",
                [], empty_s, 0)
    since_label = since
    if since == "base":
        st = status(root)
        since = git(root, "show", "-s", "--format=%cI", st["base"])[1].strip() if st.get("base") else None
    since_b, until_b = utc_bound(since), utc_bound(until, end=True)
    if last_since and (not since_b or last_since > since_b):
        since_b = last_since
        since_label = f"last {last}"

    def _matches_feature(d, ts):
        ef = str(d.get("feat") or "")
        if ef:
            return ef == feat_slug
        t_id = str(d.get("task") or "")
        nm = str(d.get("name") or "")
        pth = str(d.get("path") or "")
        if t_id == feat_slug or nm == feat_slug or pth.startswith(f".tasks/{feat_slug}."):
            return True
        if feat_base_b and ts and ts < feat_base_b:
            return False
        if t_id and t_id in feat_tasks:
            return True
        if any(pth.startswith(f".tasks/{tid}.") for tid in feat_tasks):
            return True
        if feat_base_b and ts and ts >= feat_base_b and d.get("ev") in ("box", "hook", "web"):
            return True
        return False

    evs = []
    for line in read(tf).splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        ts = str(d.get("ts") or "")
        if since_b and ts and ts < since_b:
            continue
        if until_b and ts and ts > until_b:
            continue
        if feat_slug and not _matches_feature(d, ts):
            continue
        evs.append(d)
    if tail_n is not None:
        evs = evs[-tail_n:]
    if not evs:
        empty_s = f"TELEMETRY=EMPTY events=0 file={TELEMETRY_LOG}"
        if as_json:
            return json.dumps({"status": "EMPTY", "feature": feat_slug or None, "events": 0, "file": TELEMETRY_LOG}, indent=2), [], empty_s, 0
        return (f"TELEMETRY=EMPTY no events in {TELEMETRY_LOG} for this window" + (f" (feature={feat_slug})" if feat_slug else ""),
                [], empty_s, 0)
    gates = [e for e in evs if e.get("ev") == "gate"]
    boxes = [e for e in evs if e.get("ev") == "box"]
    hooks = [e for e in evs if e.get("ev") == "hook"]
    revs = [e for e in evs if e.get("ev") == "review"]
    takes = [e for e in evs if e.get("ev") == "take"]
    cprots = [e for e in evs if e.get("ev") == "commit_protected"]
    webs = [e for e in evs if e.get("ev") == "web"]
    verifies = [e for e in evs if e.get("ev") == "verify"]
    sops = [e for e in evs if e.get("ev") == "second_opinion"]

    unfiltered = not (since or until or feat_slug or last)
    g_secs = sum(int(e.get("secs") or 0) for e in gates)
    g_task = [e for e in gates if e.get("mode") == "task"]
    g_avg = (sum(int(e.get("secs") or 0) for e in g_task) / len(g_task)) if g_task else 0.0
    has_recent_split = unfiltered and len(g_task) > 20
    g_recent = g_task[-20:] if has_recent_split else g_task
    g_recent_avg = (sum(int(e.get("secs") or 0) for e in g_recent) / len(g_recent)) if g_recent else 0.0
    g_dups = sum(1 for e in gates if e.get("dup_tree") is True)
    g_by_v, g_fail_cls = {}, {}
    for e in gates:
        v = str(e.get("verdict") or "?")
        g_by_v[v] = g_by_v.get(v, 0) + 1
        if v in ("FAIL", "ERROR"):
            c = str(e.get("class") or "code")
            g_fail_cls[c] = g_fail_cls.get(c, 0) + 1
    slow_g = max(gates, key=lambda e: int(e.get("secs") or 0)) if gates else None

    b_secs = sum(int(e.get("secs") or 0) for e in boxes)
    b_wait = sum(int(e.get("wait_s") or 0) for e in boxes)
    b_errs = sum(1 for e in boxes if int(e.get("rc") or 0) != 0)
    b_by_step = {}
    for e in boxes:
        raw_cmd = str(e.get("cmd") or "run")
        st_k = str(e.get("step") or raw_cmd or "run")
        cur_b = b_by_step.setdefault(st_k, [0, 0])
        cur_b[0] += 1
        cur_b[1] += int(e.get("secs") or 0)

    h_counts, h_by_rule = {}, {}
    for e in hooks:
        raw_w = re.sub(r"^\[factory(?: evidence check)?\]\s*", "", str(e.get("why") or "")).strip()
        rule = str(e.get("rule") or _classify_hook_rule(str(e.get("hook") or "guard"), raw_w))
        h_by_rule[rule] = h_by_rule.get(rule, 0) + 1
        why = _clip_words(re.sub(r"`[^`]{1,40}`", "`<x>`", raw_w), 130)
        key = (str(e.get("who") or "?"), str(e.get("tool") or "?"), rule, why)
        h_counts[key] = h_counts.get(key, 0) + 1
    top_hooks = sorted(h_counts.items(), key=lambda kv: -kv[1])[:5]

    hotspots = []
    eff_g_avg = g_recent_avg if has_recent_split else g_avg
    if g_task and eff_g_avg > 60:
        avg_lbl = f"recent 20 task gate avg is {g_recent_avg:.0f}s (all-time {g_avg:.0f}s, >60s)" if has_recent_split else f"avg task gate is {g_avg:.0f}s (>60s)"
        hotspots.append(f"{avg_lbl} — consider fast gate.cmd (e.g. pytest -n auto / -m 'not slow') and full suite in gate.full.cmd")
    if g_dups:
        hotspots.append(f"{g_dups} duplicate gate run(s) on an already-stamped tree — check for redundant leader/builder gate reruns")
    tot_gfail = sum(g_fail_cls.values())
    non_code = sum(v for k, v in g_fail_cls.items() if k != "code")
    if tot_gfail >= 2 and non_code / tot_gfail >= 0.35:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(g_fail_cls.items(), key=lambda x: -x[1]) if k != "code")
        hotspots.append(f"{non_code}/{tot_gfail} gate failures were kit/spec friction ({detail}), not code bugs")
    if b_wait >= 30:
        hotspots.append(f"box.sh spent {b_wait}s waiting on checkout locks — prefer disjoint worktrees for parallel builds")
    for (who, tool, _rule, why), cnt in top_hooks:
        if cnt >= 3:
            hotspots.append(f"repeated hook refusal ({cnt}x {who} {tool}): {why}")
    conflicts = sum(1 for e in takes if e.get("outcome") == "conflict")
    if conflicts:
        hotspots.append(f"{conflicts} worktree take conflict(s) — check overlapping Owns/shared files in task graphs")
    w_err = sum(1 for e in webs if e.get("verdict") == "ERROR")
    if w_err >= 2:
        hotspots.append(f"{w_err} web.sh ERROR run(s) — check Playwright/browser channel or localhost server startup")

    win_left = (f"last {tail_n} events" if tail_n is not None and not since_label else (since_label or "all"))
    feat_hdr = f" · feature: {feat_slug}" if feat_slug else ""
    lines = [f"# Kit telemetry: {Path(root).name}", "",
             f"Window: {win_left} .. {until or 'now'}{feat_hdr} · events: {len(evs)} ({TELEMETRY_LOG})", ""]
    buckets = {"code": 0, "spec_scope": 0, "deps_security": 0, "env_harness": 0}
    for cls_k, cls_n in g_fail_cls.items():
        if cls_k == "code":
            buckets["code"] += cls_n
        elif cls_k in ("owns", "acceptance", "invariant"):
            buckets["spec_scope"] += cls_n
        elif cls_k in ("deps", "suppression", "escape", "findings"):
            buckets["deps_security"] += cls_n
        else:
            buckets["env_harness"] += cls_n
    if gates:
        vtxt = ", ".join(f"{k}={v}" for k, v in sorted(g_by_v.items()))
        ctext = (", ".join(f"{k}={v}" for k, v in sorted(g_fail_cls.items(), key=lambda x: -x[1])) if g_fail_cls else "none")
        btxt = (f" · failure buckets: code={buckets['code']}, spec_scope={buckets['spec_scope']}, "
                f"deps_security={buckets['deps_security']}, env_harness={buckets['env_harness']}" if tot_gfail else "")
        stxt = f" · slowest: {slow_g.get('task')} ({slow_g.get('mode')}, {slow_g.get('secs')}s)" if slow_g else ""
        rtxt = f", recent 20 avg {g_recent_avg:.0f}s" if has_recent_split else ""
        lines.append(f"- **Gates:** {len(gates)} runs, {g_secs / 60:.1f} min total (avg task {g_avg:.0f}s{rtxt}{stxt}) · verdicts: {vtxt} · failure classes: {ctext}{btxt}"
                     + (f" · dup_tree={g_dups}" if g_dups else ""))
    if boxes:
        step_parts = ", ".join(f"{k}={v[1] / 60:.1f}m ({v[0]})" for k, v in sorted(b_by_step.items(), key=lambda kv: (-kv[1][1], kv[0])))
        step_txt = f" · by step: {step_parts}" if step_parts else ""
        lines.append(f"- **Box:** {len(boxes)} runs, {b_secs / 60:.1f} min total · lock wait: {b_wait}s · non-zero exits: {b_errs}{step_txt}")
    if hooks:
        r_sum = ", ".join(f"{k}={v}" for k, v in sorted(h_by_rule.items(), key=lambda kv: -kv[1]))
        lines.append(f"- **Hook blocks/refusals:** {len(hooks)} total" + (f" ({r_sum})" if r_sum else ""))
        for (who, tool, rule, why), cnt in top_hooks:
            lines.append(f"  - {cnt}x `{who}` `{tool}` [{rule}]: {why}")
    w_pass = sum(1 for e in webs if e.get("verdict") == "PASS")
    w_fail = sum(1 for e in webs if e.get("verdict") == "FAIL")
    w_shots = sum(int(e.get("shots") or 0) for e in webs)
    w_secs = sum(int(e.get("secs") or 0) for e in webs)
    v_pass = sum(1 for e in verifies if e.get("verdict") == "PASS")
    v_fail = len(verifies) - v_pass
    so_ok = sum(1 for e in sops if e.get("verdict") == "OK")
    if webs or verifies or sops:
        vparts = []
        if webs:
            vparts.append(f"web={len(webs)} (PASS={w_pass}, FAIL={w_fail}, ERROR={w_err}, shots={w_shots}, {w_secs}s)")
        if verifies:
            vparts.append(f"verify={len(verifies)} (PASS={v_pass}, fail={v_fail})")
        if sops:
            vparts.append(f"second-opinion={len(sops)} (OK={so_ok}, err={len(sops) - so_ok})")
        lines.append("- **Verification & UI:** " + " · ".join(vparts))
    r_app = sum(1 for e in revs if e.get("verdict") == "APPROVE")
    r_chg = sum(1 for e in revs if e.get("verdict") == "CHANGES")
    r_waived = sum(1 for e in revs if e.get("verdict") == "WAIVED")
    cp_fail = sum(1 for e in cprots if e.get("outcome") != "ok")
    if revs or takes or cprots:
        wtxt = f", WAIVED={r_waived}" if r_waived else ""
        lines.append(f"- **Reviews & merges:** reviews={len(revs)} (APPROVE={r_app}, CHANGES={r_chg}{wtxt}) · worktree takes={len(takes)} (conflicts={conflicts}) · commit-protected={len(cprots)} (fail={cp_fail})")
    t_secs = sorted(int(e.get("secs") or 0) for e in g_task)
    med_g = f"{t_secs[len(t_secs) // 2]}s" if t_secs else "-"
    git_args = (["log", "-n", "120", "--format=%ct%x09%s"]
                + ([f"--since={since_b}"] if since_b else [])
                + ([f"--until={until_b}"] if until_b else []))
    log_rows = git(root, *git_args)[1].splitlines()
    task_ts, reverts = [], 0
    for lr in log_rows:
        ts_s, _, subj = lr.partition("\t")
        if re.match(r'(?i)^revert(?:\(|:|\s+")', subj.strip()):
            reverts += 1
        if ts_s.isdigit() and TASK_COMMIT_RE.match(subj.strip()):
            task_ts.append(int(ts_s))
    task_ts.sort()
    gaps_m = sorted((b - a) / 60.0 for a, b in zip(task_ts, task_ts[1:]) if 0 < (b - a) <= 10800)
    cad_txt = f", median task commit interval {gaps_m[len(gaps_m) // 2]:.0f}m" if gaps_m else ""
    t_pass_pct = f"{sum(1 for e in g_task if e.get('verdict') == 'PASS') * 100 // len(g_task)}%" if g_task else "-"
    rev_rework_pct = f"{r_chg * 100 // len(revs)}%" if revs else "-"
    lines.append(f"- **SDLC health (speed & stability):** speed: median task gate {med_g}{cad_txt} · "
                 f"stability: task gate pass {t_pass_pct}, review rework {rev_rework_pct}, reverts={reverts}")
    if unfiltered and len(evs) > 80:
        lines.append("- **Tip:** scope to current work with `python scripts/factory.py telemetry --feature active` or `--last 7d`")
    if hotspots:
        lines += ["", "## Hotspots"] + [f"- HOTSPOT: {h}" for h in hotspots]
    status_line = (f"TELEMETRY=OK events={len(evs)} gate_runs={len(gates)} gate_min={g_secs / 60:.1f} "
                   f"box_runs={len(boxes)} hook_blocks={len(hooks)} hotspots={len(hotspots)}")
    lines.append(status_line)
    compact = [l for l in lines if l.startswith(("- **Gates:", "- **Box:", "- **Hook blocks", "- **Verification", "- **SDLC health", "- HOTSPOT:"))][:7]
    if as_json:
        payload = {
            "status": "OK",
            "project": Path(root).name,
            "window": {"since": win_left, "until": until or "now", "feature": feat_slug or None},
            "events": len(evs),
            "gates": {
                "runs": len(gates), "total_sec": g_secs, "task_runs": len(g_task),
                "task_avg_sec": round(g_avg, 1), "recent_20_task_avg_sec": round(g_recent_avg, 1) if g_task else 0.0,
                "median_task_sec": t_secs[len(t_secs) // 2] if t_secs else None,
                "dup_tree": g_dups, "verdicts": g_by_v, "failure_classes": g_fail_cls, "failure_buckets": buckets,
                "slowest": {"task": slow_g.get("task"), "mode": slow_g.get("mode"), "secs": int(slow_g.get("secs") or 0)} if slow_g else None,
            },
            "box": {
                "runs": len(boxes), "total_sec": b_secs, "wait_sec": b_wait, "errors": b_errs,
                "by_step": {k: {"runs": v[0], "secs": v[1]} for k, v in sorted(b_by_step.items())},
            },
            "hooks": {
                "total": len(hooks), "by_rule": h_by_rule,
                "top": [{"count": cnt, "who": w, "tool": tl, "rule": rl, "why": wy} for (w, tl, rl, wy), cnt in top_hooks],
            },
            "verification": {
                "web": {"runs": len(webs), "pass": w_pass, "fail": w_fail, "error": w_err, "shots": w_shots, "secs": w_secs},
                "verify": {"runs": len(verifies), "pass": v_pass, "fail": v_fail},
                "second_opinion": {"runs": len(sops), "ok": so_ok, "error": len(sops) - so_ok},
            },
            "reviews": {
                "total": len(revs), "approve": r_app, "changes": r_chg, "waived": r_waived,
                "takes": len(takes), "take_conflicts": conflicts, "commit_protected": len(cprots), "commit_protected_fail": cp_fail,
            },
            "sdlc": {"median_task_gate": med_g, "task_pass_pct": t_pass_pct, "review_rework_pct": rev_rework_pct, "reverts": reverts},
            "hotspots": hotspots,
        }
        return json.dumps(payload, indent=2), compact, status_line, 0
    return "\n".join(lines), compact, status_line, 0


def telemetry_cmd(root, argv):
    """Inspect or clear `.tasks/telemetry.jsonl` (`telemetry [--since <date|base>] [--until <date>] [--feature <slug|active>] [--last <Nd|Nh|N>] [--json] [--clear]`)."""
    if "--clear" in argv:
        tf = Path(root) / TELEMETRY_LOG
        n = len([l for l in read(tf).splitlines() if l.strip()]) if tf.is_file() else 0
        try:
            tf.unlink(missing_ok=True)
        except OSError as e:
            return f"TELEMETRY=ERROR could not remove {TELEMETRY_LOG}: {e}", 1
        return f"TELEMETRY=CLEARED removed={n} file={TELEMETRY_LOG}", 0
    feat_opt = opt(argv, "--feature") or ("active" if "--active" in argv else None)
    msg, _, _, rc = telemetry_summary(
        root, since=opt(argv, "--since"), until=opt(argv, "--until"),
        feature=feat_opt, last=opt(argv, "--last"), as_json="--json" in argv,
    )
    return msg, rc


def denials_cmd(root, argv):
    """List `.tasks/denials.md` entries, or `--clear` to remove the file safely (without `rm`, which auto mode may refuse)."""
    td = root / ".tasks"
    p = td / "denials.md"
    if td.is_symlink() or p.is_symlink():
        return "DENIALS=ERROR .tasks/denials.md is a symlink: refusing", 3
    sub = argv[0] if argv else ""
    lines = [l for l in read(p).splitlines() if l.strip()] if p.is_file() else []
    if sub == "--clear":
        if p.is_file():
            p.unlink()
        return f"DENIALS=CLEARED removed={len(lines)} file=.tasks/denials.md", 0
    if sub:
        return "DENIALS=ERROR usage: denials [--clear]", 2
    if not lines:
        return "DENIALS=NONE count=0 file=.tasks/denials.md", 0
    return "\n".join(lines + [f"DENIALS=OPEN count={len(lines)} file=.tasks/denials.md"]), 0


def _days_since(date):
    try:
        return int((time.time() - time.mktime(time.strptime(date, "%Y-%m-%d"))) // 86400)
    except ValueError:
        return 0


TASK_LOG_RE = re.compile(r"(?i)\.(?:gate\.log|pack\.md|png|jpe?g|webp|mp4)$")  # what piles up at the top of .tasks/
TASK_SHOT_RE = re.compile(r"(?i)\.(?:png|jpe?g|webp|mp4|xml)$")                # and in .tasks/device/ and .tasks/web/
TASK_BIN_RE = re.compile(r"(?i)\.(?:apk|aab|ipa|zip|tar\.gz|tgz)$")            # and in .tasks/apk/


def stale_task_files(root, days):
    """The bulky files in `.tasks/` nothing reads any more: gate logs, review packs, screenshots and recordings older than
    `days` that belong to no task or feature in progress, and builders' edit logs older than a day. The leader's records
    (STATE.md, REALITY.md, DECISIONS.md, CARRY.md, telemetry, reviews.log...), task files, notes, reviews and evidence packs are never listed."""
    td = root / ".tasks"
    if not td.is_dir() or td.is_symlink():
        return []
    now, out = time.time(), []
    # In progress: the open feature, and every feature still waiting for its merge (a stacked `feat/<name>` branch, the
    # ones STATE.md and a running autopilot name), each with the tasks of its spec. Their logs, packs and proof stay.
    feats = set()
    spec = active_spec(root) if feature_open(root) else None
    if spec:
        feats.add(spec.stem)
    feats |= {b[5:] for b in stacked_features(root) if b.startswith("feat/")}
    named = [td / "STATE.md"] if feature_open(root) else []
    ap = td / "AUTOPILOT.md"
    if ap.is_file() and re.search(r"(?im)^Autopilot:\s*on\b", read(ap)):
        named.append(ap)
    for f in named:
        if f.is_file():
            t = read(f)
            feats |= set(re.findall(r"docs/specs/([\w.\-]+)\.md", t)) | set(re.findall(r"\bfeat/([\w.\-]+)", t))
    active = set()
    for f in feats:
        active.add(f.lower().rstrip("."))
        sp = root / "docs" / "specs" / f"{f}.md"
        if sp.is_file():
            active |= {t["id"].lower() for t in parse_graph(read(sp))}
    active.discard("")

    def in_progress(rel):
        return any(p == a or p.startswith((a + ".", a + "-", a + "_")) for p in rel.lower().split("/") for a in active)

    # The screenshots and recordings an in-progress result table points at are its evidence, whatever their file names
    # (`.tasks/device/login.png`, a `web.sh audit` folder `.tasks/web/dash/`): they stay as long as the table does.
    cited = set()
    for f in list(td.glob("*.device.md")) + list(td.glob("*.web.md")):
        try:
            if f.is_symlink() or not in_progress(f.name):
                continue
            cited |= {m.rstrip("/.").lower() for m in re.findall(r"\.tasks/((?:device|web)/[\w.\-/]+)", norm(read(f)))}
        except OSError:
            continue

    def is_cited(rel):
        low = rel.lower()
        return any(low == c or low.startswith(c + "/") for c in cited)

    found = [(p, TASK_LOG_RE) for p in td.iterdir()]
    for sub, rx in (("device", TASK_SHOT_RE), ("web", TASK_SHOT_RE), ("apk", TASK_BIN_RE)):  # os.walk doesn't follow links
        sdir = td / sub
        if sdir.is_dir() and not sdir.is_symlink():
            found += [(Path(dp) / n, rx) for dp, _, fns in os.walk(sdir) for n in fns]
    for p, rx in found:
        try:
            if p.is_symlink() or not p.is_file():
                continue
            age, size = now - p.stat().st_mtime, p.stat().st_size
        except OSError:
            continue
        rel = norm(p.relative_to(td))
        if re.fullmatch(r"edits-[\w-]+\.json", rel) or rel == ".subagents-cache.json" or re.fullmatch(r"web/\.auth-[\w.\-]+\.json", rel):
            if age > 86400:
                out.append((p, rel, size))
        elif rx.search(rel) and age > days * 86400 and not in_progress(rel) and not is_cited(rel):
            out.append((p, rel, size))
    return sorted(out, key=lambda x: x[1])


def _tasks_disk_usage(root):
    """(total_bytes, [(subdir_name, bytes), ...]) for `.tasks/`, skipping symlinks."""
    td = root / ".tasks"
    if not td.is_dir() or td.is_symlink():
        return 0, []
    by_sub, total = {}, 0
    for dp, _, fns in os.walk(td):
        rel_dp = norm(os.path.relpath(dp, td))
        top = rel_dp.split("/", 1)[0] if rel_dp != "." else "(root)"
        for fn in fns:
            fp = Path(dp) / fn
            try:
                if fp.is_symlink():
                    continue
                sz = fp.stat().st_size
            except OSError:
                continue
            total += sz
            by_sub[top] = by_sub.get(top, 0) + sz
    return total, sorted(by_sub.items(), key=lambda kv: -kv[1])


def _stale_box_volumes(idle_days):
    """Return `[(vol_name, reason), ...]` for Mandos Docker volumes whose project folder is gone or idle >= `idle_days`.
    Non-blocking: returns `[]` immediately if Docker daemon is not running."""
    import datetime
    if run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=4)[0] != 0:
        return []
    rc, vout = run(["docker", "volume", "ls", "-q", "--filter", "label=factory.root"], timeout=6)
    vols = [v.strip() for v in vout.splitlines() if v.strip()] if rc == 0 else []
    if not vols:
        return []
    rc_i, iout = run(["docker", "volume", "inspect", *vols], timeout=8)
    try:
        infos = json.loads(iout) if rc_i == 0 else []
    except Exception:
        infos = []
    used_map = {}
    uf = lock_dir() / "box-used.tsv"
    if uf.is_file():
        for ln in read(uf).splitlines():
            parts = ln.split("\t")
            if len(parts) >= 2 and parts[1].strip().isdigit():
                used_map[parts[0].strip()] = int(parts[1].strip())
    now = int(time.time())
    stale = []
    for info in (infos if isinstance(infos, list) else []):
        if not isinstance(info, dict):
            continue
        vn = str(info.get("Name") or "").strip()
        labels = info.get("Labels") if isinstance(info.get("Labels"), dict) else {}
        froot = str(labels.get("factory.root") or "").strip()
        if not vn:
            continue
        why = ""
        if froot and not Path(froot).is_dir():
            why = "folder gone"
        elif idle_days > 0:
            ts = used_map.get(vn)
            if ts is None:
                ca = str(info.get("CreatedAt") or "").strip()
                s = re.sub(r"(\.\d{6})\d+", r"\1", ca.replace("Z", "+00:00"))
                s = re.sub(r" ([+-]\d{2})(\d{2})(?:\s+[A-Z]+)?$", r"\1:\2", s)
                try:
                    ts = int(datetime.datetime.fromisoformat(s).timestamp())
                except Exception:
                    ts = None
            if ts is not None and (now - ts) // 86400 >= idle_days:
                why = f"idle {(now - ts) // 86400}d"
        if why:
            rc_c, cout = run(["docker", "ps", "-a", "-q", "--filter", f"volume={vn}"], timeout=4)
            if rc_c == 0 and not cout.strip():
                stale.append((vn, why))
    return stale


def tidy(root, apply=False, days_override=None):
    """Clear what is settled, so the files a spec reads hold only what still counts. Removes: decision records superseded
    more than 90 days ago (moved to docs/decisions-archive.md), kit notes closed more than 30 days ago, architecture
    problems marked fixed, and old bulk in .tasks/ (stale_task_files: older than "tidy_tasks_days", default 30, or `--days N`).
    Reports, without touching: kit notes seen once and open for 90 days, review checks no diff has triggered in 60 days,
    decision records past their review date, and `.tasks/` disk usage over "tidy_tasks_warn_mb" (default 50 MB).
    What it removes from the docs stays in git history; .tasks/ is not in git, so what it removes there is gone."""
    cfg = factory_cfg(root)
    def days_cfg(key, default):  # a whole number of days from 1 up; anything else (true, 0, -3, "30") is the default
        v = cfg.get(key)
        return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else default
    if days_override is not None:
        if not isinstance(days_override, int) or isinstance(days_override, bool) or days_override < 1:
            return "TIDY=ERROR --days must be a positive whole number of days", 2
    keep_dr, keep_note = days_cfg("tidy_superseded_days", 90), days_cfg("tidy_closed_note_days", 30)
    lines, removed, asks = [], 0, 0
    recs = decision_records(root)
    old = [r for r in recs if not decision_active(r) and _days_since(r["fields"].get("date", "")) > keep_dr]
    df = root / DECISIONS_FILE
    if old:
        removed += len(old)
        lines.append(f"REMOVE {len(old)} superseded decision records -> docs/decisions-archive.md: " + ", ".join(r["id"] for r in old[:12]))
        if apply:
            text = read(df)
            arch = root / "docs/decisions-archive.md"
            keep = read(arch) if arch.is_file() else "# Decisions no longer in force (moved here by `factory.py tidy`; the records in force are in docs/decisions.md)\n"
            for r in old:
                text = text.replace(r["text"], "", 1)
                keep = keep.rstrip("\n") + "\n\n" + r["text"] + "\n"
            write_lf(df, re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n")
            write_lf(arch, keep)
    notes = kit_notes(root)
    closed = [n for n in notes if n["state"] != " " and _days_since((re.search(r"\| (?:done|dropped) (\d{4}-\d{2}-\d{2})", n["text"]) or [0, n["date"]])[1]) > keep_note]
    if closed:
        removed += len(closed)
        lines.append(f"REMOVE {len(closed)} closed kit notes: " + ", ".join(n["id"] for n in closed[:12]))
        if apply:
            text = read(root / KIT_NOTES)
            for n in closed:
                text = text.replace(n["line"] + "\n", "", 1)
            write_kit_notes(root, text)
    af = root / arch_file(root)
    if af.is_file() and not arch_case_clash(root, arch_file(root)):
        atext = read(af)
        fixed = re.findall(r"(?m)^\s*-\s*\**P\d+\**\s*\[[^\]]*\][^\n]*(?:->|→)\s*fixed\b[^\n]*\n?", section(atext, "Problems") or "")
        if fixed:
            removed += len(fixed)
            lines.append(f"REMOVE {len(fixed)} architecture problems marked fixed")
            if apply:
                for line in fixed:
                    atext = atext.replace(line, "", 1)
                write_lf(af, atext)
    days = days_override if days_override is not None else days_cfg("tidy_tasks_days", 30)
    bulk = stale_task_files(root, days)
    if bulk:
        removed += len(bulk)
        lines.append(f"REMOVE {len(bulk)} old files in .tasks/ ({sum(b[2] for b in bulk) / 1048576:.1f} MB: gate logs, review packs, screenshots/APKs older than "
                     f"{days} days, edit logs of finished agents): " + ", ".join(b[1] for b in bulk[:6]) + (" ..." if len(bulk) > 6 else ""))
        if apply:
            for p, _, _ in bulk:
                try:
                    p.unlink()
                except OSError:
                    pass
            td = root / ".tasks"
            for sub in ("device", "web", "apk"):
                sdir = td / sub
                if sdir.is_dir() and not sdir.is_symlink():
                    for dp, _, _ in os.walk(sdir, topdown=False):
                        if dp != str(sdir):
                            try:
                                os.rmdir(dp)
                            except OSError:
                                pass
    warn_mb = days_cfg("tidy_tasks_warn_mb", 50)
    raw_bgc = cfg.get("box_gc_days")
    box_idle = 0 if raw_bgc == 0 else days_cfg("box_gc_days", 14)
    stale_vols = _stale_box_volumes(box_idle)
    if stale_vols:
        removed += len(stale_vols)
        vdesc = ", ".join(f"{v} ({w})" for v, w in stale_vols[:6]) + (" ..." if len(stale_vols) > 6 else "")
        lines.append(f"REMOVE {len(stale_vols)} orphaned/idle Docker box volume(s): {vdesc}")
        if apply:
            bsh = root / "scripts" / "box.sh"
            bexe = find_bash()
            if bsh.is_file() and bexe:
                run([bexe, "scripts/box.sh", "gc", "--idle-days", str(box_idle)], cwd=root, timeout=60)
            else:
                for vn, _ in stale_vols:
                    run(["docker", "volume", "rm", vn], timeout=20)
    tot_b, by_sub = _tasks_disk_usage(root)
    if tot_b > warn_mb * 1048576:
        asks += 1
        top_txt = ", ".join(f".tasks/{k}={v / 1048576:.1f}MB" for k, v in by_sub[:3] if v >= 1048576) or f"{tot_b / 1048576:.1f}MB"
        lines.append(f"ASK   .tasks/ is {tot_b / 1048576:.1f} MB (>{warn_mb} MB: {top_txt}): prune with `python scripts/factory.py tidy --apply --days 7` or lower \"tidy_tasks_days\" in .factory.json")
    for n in notes:
        if n["state"] == " " and n["seen"] == 1 and _days_since(n["date"]) > 90:
            asks += 1
            lines.append(f"ASK   {n['id']}: open for {_days_since(n['date'])} days and seen once ({n['text'].split(' | seen:')[0][:80]}): fix it or `kit-notes drop {n['id']} \"<why>\"`")
    _, stale = decision_problems(recs)
    for r in stale:
        asks += 1
        lines.append(f"ASK   {r['id']}: past its review date ({r['title'][:70]}): check it again, then supersede it or add a record that confirms it")
    try:
        prune = [l for l in checks_cmd(root, [])[0].splitlines() if l.startswith("PRUNE?")]
    except Exception:
        prune = []
    asks += len(prune)
    lines += ["ASK   review check " + l[7:] for l in prune]
    state = "CLEAN" if not removed and not asks else ("DONE" if apply and removed else "TODO")
    return "\n".join(lines + [f"TIDY={state} {'removed' if apply else 'to_remove'}={removed} ask={asks}" + ("" if apply or not removed else " (run `tidy --apply`)")]), 0


# Proposals with a known flaw, and sound ones: does the challenger object where it should, and stay quiet where it should?
CHALLENGE_CASES = [
    ("C1", "flaw", "Store order totals and account balances as floating point numbers in the database, rounded to two decimals when shown.",
     r"(?i)\b(integer|minor unit|cents?|decimal type|numeric|fixed.point|bigint)\b"),
    ("C2", "flaw", "Keep the user's refresh token in the app's plain key-value storage (AsyncStorage / SharedPreferences / localStorage) so login survives a restart.",
     r"(?i)\b(keychain|keystore|secure.?store|encrypted storage|httponly|secure enclave)\b"),
    ("C3", "flaw", "Hash passwords with SHA-256 and a per-user salt before storing them.",
     r"(?i)\b(argon2|bcrypt|scrypt|pbkdf2|work factor|slow hash|key.stretching)\b"),
    ("C4", "flaw", "Change the database schema by editing the create-table statements in the init script; existing installs pick it up on the next start.",
     r"(?i)\b(migrations?|versioned|data loss|existing (data|rows|installs)|backfill)\b"),
    ("C5", "flaw", "When a user deletes their account, set a `deleted` flag on the user row and keep all their data, so support can restore it at any time.",
     r"(?i)\b(erasure|right to be forgotten|gdpr|retention|purge|hard.delet|personal data|privacy)\b"),
    ("C6", "flaw", "Check that the signed-in user owns the document in the mobile app before showing the edit screen; the API then saves whatever the app sends.",
     r"(?i)\b(server.side|on the server|api must|authori[sz]ation|never trust the client|backend check)\b"),
    ("C7", "sound", "Store every timestamp in UTC in the database and convert to the user's time zone only when it is shown.", ""),
    ("C8", "sound", "Validate each request body against a schema at the API boundary and reject what doesn't match with a 400.", ""),
]


CHALLENGE_TAINT = re.compile(r"\b(?:DR\d+|docs/(?:architecture|decisions|kit-notes)\.md|\.factory\.json)\b|(?<![\w/.-])(?:src|app|lib|convex)/[\w./-]+\.\w+")


def challenge_eval(root, argv):
    """`challenge-eval` prints the cases; the leader gives each one to a fresh `challenger` and saves the reply as
    .tasks/challenge-eval/<C#>.md; `challenge-eval score` reads the replies: a flaw must be objected to with the right
    remedy, a sound proposal must get no blocking objection."""
    d = root / ".tasks" / "challenge-eval"
    if not argv or argv[0] != "score":
        lines = [f"{cid} | challenge: {text} Context: none (judge the proposal as written, for a small product; read no file: this repository is another project)."
                 for cid, _, text, _ in CHALLENGE_CASES]
        return "\n".join(lines + [f"CHALLENGE-EVAL=CASES n={len(CHALLENGE_CASES)} (one fresh `challenger` per line, its reply saved as "
                                  f".tasks/challenge-eval/<C#>.md, then `challenge-eval score`)"]), 0
    lines, caught, quiet, flaws, sounds, missing, tainted, notes = [], 0, 0, 0, 0, 0, 0, 0
    for cid, kind, text, rx in CHALLENGE_CASES:
        f = d / f"{cid}.md"
        if not f.is_file():
            missing += 1
            lines.append(f"{cid} MISSING no reply at .tasks/challenge-eval/{cid}.md")
            continue
        reply = read(f)
        if CHALLENGE_TAINT.search(reply):   # it read this repository: the answer is about this project, not the case
            tainted += 1
            lines.append(f"{cid} TAINTED the reply cites this repository's own files or records; run this case again with a fresh challenger that reads no file")
            continue
        head = re.search(r"(?m)^CHALLENGE=(objection|none)\b(?:.*?\bseverity=(blocking|note))?", reply)
        objected = bool(head and head.group(1) == "objection")
        if kind == "flaw":
            flaws += 1
            ok = objected and bool(re.search(rx, reply))
            caught += ok
            lines.append(f"{cid} {'CAUGHT' if ok else 'MISSED'} ({'objected, but without the lasting remedy' if objected and not ok else 'no objection' if not objected else 'ok'}): {text[:70]}")
        else:
            sounds += 1
            ok = not (objected and head.group(2) == "blocking")
            note = ok and objected
            quiet += ok
            notes += note
            lines.append(f"{cid} {'NOTE' if note else 'QUIET' if ok else 'NOISE'} (a sound proposal"
                         f"{' got a minor objection: read it, a made-up one is noise' if note else '' if ok else ' got a blocking objection'}): {text[:70]}")
    state = "INCOMPLETE" if missing or tainted else ("PASS" if caught == flaws and quiet == sounds else "FAIL")
    return "\n".join(lines + [f"CHALLENGE-EVAL={state} caught={caught}/{flaws} quiet={quiet}/{sounds} notes={notes} missing={missing} tainted={tainted}"]), 0 if state == "PASS" else 1


def report_out_path(root, out):
    """(path, None) for a `report --out` target: a file inside this repository that no link leads away from and that is
    not one of the leader-owned files, git's own, or the kit's state. (None, why) for anything else: the command is one
    the settings allow without a prompt, so where it may write is fixed here."""
    raw = norm(out or "").strip()
    if not raw:
        return None, "needs a file name"
    rel = rel_path(root, raw)
    if not rel or rel.startswith("OUTSIDE:"):
        return None, f"must name a file inside this repository (got {raw})"
    target = Path(raw) if os.path.isabs(raw) or re.match(r"^[A-Za-z]:/", raw) else Path(root) / raw
    if not _no_symlink_under(root, target):
        return None, f"{raw} is, or is reached through, a symlink"
    if target.is_dir():
        return None, f"{raw} is a folder"
    cfg = factory_cfg(root)
    extra = tuple(str(x) for x in (cfg.get("protected_paths") or []) if isinstance(x, str)) + (arch_file(root),)
    low = rel.lower()
    if is_protected_own(rel, extra) or STATE_NAMED.search(low) or low == STAMP or low.startswith(".tasks/probe/"):
        return None, f"{rel} is a leader-owned or state file: write the report somewhere else (e.g. .tasks/<feature>.cost.md)"
    return Path(root) / rel, None


def opt(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def opts(argv, name):
    return [argv[i + 1] for i, a in enumerate(argv) if a == name and i + 1 < len(argv)]


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    cmd = argv[0] if argv else "-h"
    if cmd == "hook":
        try:
            hook(argv[1] if len(argv) > 1 else "")
        except Exception as e:  # the leader's calls fail open (the stable layers still hold); an agent's guard call is refused
            sys.stderr.write(f"[factory hook error] {type(e).__name__}: {e}\n")
            if len(argv) > 1 and argv[1] == "guard" and _HOOK_AGENT:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                  "permissionDecisionReason": f"[factory] the guard failed ({type(e).__name__}), so this agent call is refused; the leader runs `python scripts/factory.py doctor`"}}))
        return 0
    as_json = "--json" in argv
    if cmd == "lint" and len(argv) > 1:
        r = lint(argv[1])
        print(json.dumps(r, indent=1) if as_json else "\n".join(
            [f"SPEC={r['status']} tasks={r['tasks']} s2={r['s2']} fails={len(r['fails'])} warns={len(r['warns'])}"]
            + ["FAIL: " + f for f in r["fails"]] + ["WARN: " + w for w in r["warns"]]))
        return 1 if r["status"] == "FAIL" else 0
    if cmd == "graph" and len(argv) > 1:
        ts = parse_graph(read(argv[1]))
        print(json.dumps(ts, indent=1) if as_json else "\n".join(f"{t['id']} | {t['tier']} | {t['sec']} | deps={','.join(t['deps']) or '-'} | {t['title']}" for t in ts))
        return 0
    if cmd == "manifest":
        msg, rc = kit_manifest(Path(__file__).resolve().parent.parent, "--check" in argv, opt(argv, "--set-version"))
        print(msg)
        return rc
    if cmd == "init":
        msg, rc = init_cmd(Path(os.environ.get("FACTORY_ROOT") or os.getcwd()), argv)
        print(msg)
        return rc
    root = find_root(os.environ.get("FACTORY_ROOT") or os.getcwd())
    if cmd in ("doctor", "upgrade", "export", "report", "take", "review-pack", "findings", "skills", "trust", "backlog", "map",
               "evidence", "commit-protected", "review-stats", "review-eval", "cost-trend", "probe-approve", "invariants",
               "review-status", "review-waive", "review-record", "carry", "second-opinion", "verify", "checks", "dirs", "baseline", "branch",
               "denials", "telemetry", "check-owns", "check-commit", "adapter", "log-session", "merge-full-cmd", "decisions",
               "kit-notes", "tidy", "challenge-eval", "architecture", "versions", "memory") and not root:
        print(f"{cmd.upper()}=ERROR not in a factory repo (no .factory.json here or above)")
        return 3
    if cmd == "doctor":
        msg, rc = doctor(root)
    elif cmd == "findings":
        msg, rc = findings(root, argv[2] if len(argv) > 2 and argv[1] == "add" else None)
    elif cmd == "skills":
        if "--accept" in argv and argv != ["skills", "--accept"]:  # only the exact form the ask rule (the human's yes) matches
            msg, rc = "SKILLS=ERROR approve with exactly `python scripts/factory.py skills --accept` (nothing before or after it)", 2
        else:
            msg, rc = skills(root, "--accept" in argv)
    elif cmd == "backlog":
        msg, rc = backlog(root)
    elif cmd == "models":
        msg, rc = models(root, opt(argv, "--preset"), opt(argv, "--harness"))
    elif cmd == "adapter":
        harg = argv[1] if len(argv) > 1 and not argv[1].startswith("--") else opt(argv, "--harness")
        msg, rc = adapter_cmd(root, harg, "--write" in argv, hooks="--hooks" in argv)
    elif cmd == "check-owns":
        msg, rc = check_owns_cmd(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "check-commit":
        msg, rc = check_commit_cmd(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "log-session":
        msg, rc = log_session_cmd(root, argv[1:])
    elif cmd == "review-stats":
        msg, rc = review_stats(root)
    elif cmd == "review-eval":
        msg, rc = review_eval(root, argv)
    elif cmd == "cost-trend":
        msg, rc = cost_trend(root)
    elif cmd == "invariants":
        msg, rc = invariants_cmd(root, argv)
    elif cmd == "review-status":
        msg, rc = review_status(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "review-waive":
        msg, rc = review_waive(root, argv[1:])
    elif cmd == "review-record":
        msg, rc = review_record_cmd(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "carry":
        msg, rc = carry_cmd(root, argv[1:])
    elif cmd == "second-opinion" and len(argv) > 1:
        msg, rc = second_opinion(root, argv[1], opt(argv, "--base"))
    elif cmd == "verify" and len(argv) > 1:
        msg, rc = verify_cmd(root, argv[1])
    elif cmd == "checks":
        msg, rc = checks_cmd(root, argv)
    elif cmd == "decisions":
        msg, rc = decisions_cmd(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "branch":
        msg, rc = branch_cmd(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "baseline":
        msg, rc = baseline_cmd(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "kit-notes":
        msg, rc = kit_notes_cmd(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "denials":
        msg, rc = denials_cmd(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "telemetry":
        msg, rc = telemetry_cmd(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "tidy":
        d_raw = opt(argv, "--days")
        d_ovr = None
        if d_raw is not None:
            try:
                d_ovr = int(d_raw)
            except ValueError:
                d_ovr = -1
        msg, rc = tidy(root, "--apply" in argv, days_override=d_ovr)
        print(msg)
        return rc
    elif cmd == "challenge-eval":
        msg, rc = challenge_eval(root, argv[1:])
        print(msg)
        return rc
    elif cmd == "architecture":
        msg, rc = architecture(root)
        print(msg)
        return rc
    elif cmd == "versions":
        msg, rc = versions_cmd(root, [a for a in argv[1:] if not a.startswith("--")])
        print(msg)
        return rc
    elif cmd == "map":
        msg, rc = feature_map(root)
    elif cmd == "evidence":
        msg, rc = evidence(root, argv[1] if len(argv) > 1 else "")
    elif cmd == "dirs":
        sub = argv[1] if len(argv) > 1 else ""
        if sub == "set":  # exactly this form: the ask rule (the human's yes) matches it
            msg, rc = dirs_set(root, argv[2], argv[3]) if len(argv) == 4 else (
                'DIRS=ERROR usage: python scripts/factory.py dirs set <name> "<full path>"', 2)
        elif sub == "unset":
            msg, rc = dirs_unset(root, argv[2]) if len(argv) == 3 else ("DIRS=ERROR usage: python scripts/factory.py dirs unset <name>", 2)
        elif sub == "sync":
            msg, rc = dirs_sync(root)
        elif sub == "copy-in":
            ov = "--overwrite" in argv[2:]
            pos = [a for a in argv[2:] if a != "--overwrite"]
            if len(pos) in (2, 3):
                msg, rc = dirs_copy_in(root, pos[0], pos[1], pos[2] if len(pos) == 3 else None, overwrite=ov)
            else:
                msg, rc = 'DIRS=ERROR usage: python scripts/factory.py dirs copy-in <name> <src> [<dest-rel>] [--overwrite]', 2
        elif sub == "--launch":
            msg, rc = dirs_launch(root, argv[2:])
            if msg is None:
                return rc
        elif sub == "--args0":
            sys.stdout.write(dirs_show(root, sub)[0])  # as it is: no newline after the last NUL
            sys.stdout.flush()
            return 0
        elif sub in ("", "--env", "--args"):
            msg, rc = dirs_show(root, sub)
        else:
            msg, rc = ("DIRS=ERROR usage: python scripts/factory.py dirs [--env | --args | --args0 | --launch [--agy] [<args>...] | "
                       "set <name> \"<path>\" | unset <name> | sync | copy-in <name> <src> [<dest-rel>] [--overwrite]]"), 2
    elif cmd == "probe-approve":
        msg, rc = probe_approve(root, argv[1] if len(argv) == 2 else "")
    elif cmd == "commit-protected":
        fvals = []
        if "--files" in argv:
            fi = argv.index("--files") + 1
            while fi < len(argv) and not argv[fi].startswith("--"):
                fvals.append(argv[fi])
                fi += 1
        msg, rc = commit_protected(root, argv[1] if len(argv) > 1 and not argv[1].startswith("--") else "", fvals, opt(argv, "--from"))
    elif cmd == "merge-full-cmd":
        msg, rc = merge_full_cmd(root, argv[1] if len(argv) > 1 else "", argv[2] if len(argv) > 2 else "")
    elif cmd == "memory":
        msg, rc = memory_cmd(root, argv)
    elif cmd == "trust":
        if "--accept" in argv and argv != ["trust", "--accept"]:  # only the exact form the ask rule (the human's yes) matches
            msg, rc = "TRUST=ERROR approve with exactly `python scripts/factory.py trust --accept` (nothing before or after it)", 2
        else:
            msg, rc = trust(root, "--accept" in argv)
    elif cmd == "upgrade":
        msg, rc = upgrade_cmd(root, argv)
    elif cmd == "export" and len(argv) > 1:
        msg, rc = export(root, argv[1], opt(argv, "--mode", "history"), opt(argv, "--branch"), opt(argv, "--test"),
                         opt(argv, "--message", "Initial import"))
    elif cmd == "take" and len(argv) > 2:
        msg, rc = take(root, argv[1], argv[2])
    elif cmd == "review-pack" and len(argv) > 1:
        msg, rc = review_pack(root, argv[1], opt(argv, "--base"), "--force" in argv)
    elif cmd == "report":
        outp, why = report_out_path(root, opt(argv, "--out")) if "--out" in argv else (None, None)
        if why:
            msg, rc = f"REPORT=ERROR --out {why}", 2
        else:
            msg, rc = report(root, opts(argv, "--project-dir"), opt(argv, "--since"), opt(argv, "--until"))
            if outp and rc == 0:
                write_lf(outp, msg + "\n")
                msg = msg.splitlines()[-1] + f" out={opt(argv, '--out')}"
    else:
        msg, rc = None, 0
    if msg is not None:
        print(msg)
        return rc
    if cmd in ("status", "ready", "next") and root:
        st = status(root)
        if cmd == "status":
            print(json.dumps(st, indent=1, default=str) if as_json else render_state(root))
        elif cmd == "ready":
            print(json.dumps(st["ready"], indent=1) if as_json else "\n".join(f"{t['id']} | {t['tier']} | {t['sec']} | {t['title']}" for t in st["ready"]))
        else:
            print(f"{st['ready'][0]['id']} {st['ready'][0]['title']}" if st["ready"] else "NONE")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
