#!/usr/bin/env bash
# Start the next feature in parallel: its own git worktree, its own terminal window, its own leader session.
# Run by the leader of the current feature when that feature reaches ship (device test + review in progress).
#   bash scripts/launch-leader.sh <feature> [--dry-run] [--force]   (--dry-run: print what would happen, change nothing)
# <feature>: docs/specs/<feature>.md must be committed on the current branch. The new branch feat/<feature> is
# stacked on the current branch, so it already has the current feature's code.
# FACTORY_NO_WINDOW=1: prepare everything but don't open a window (selftest). FACTORY_MAIN: main branch name.
# Prints one line: LAUNCH=<OK|MANUAL|ERROR> name=leader-<feature> worktree=<path> branch=feat/<feature>
set -uo pipefail
export MSYS_NO_PATHCONV=1
SD="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
err() { echo "LAUNCH=ERROR $1"; exit 2; }
FEAT=""; DRY=0; FORCE=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --force) FORCE=1 ;;
    *) [ -z "$FEAT" ] && FEAT="$a" || err "usage: launch-leader.sh <feature> [--dry-run] [--force]" ;;
  esac
done
[[ "$FEAT" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || err "usage: launch-leader.sh <feature> [--dry-run] [--force]"
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || err "not in a git repo"; cd "$ROOT" || exit 2
FROM="$(git rev-parse --abbrev-ref HEAD)"; [ "$FROM" != HEAD ] || err "detached HEAD; check out the feature branch first"
MAIN="${FACTORY_MAIN:-$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||')}"
if [ -z "$MAIN" ]; then for b in main master; do { git rev-parse -q --verify "$b" || git rev-parse -q --verify "origin/$b"; } >/dev/null && { MAIN=$b; break; }; done; fi
MAINREF=""; for r in "origin/$MAIN" "$MAIN"; do git rev-parse -q --verify "$r^{commit}" >/dev/null && { MAINREF="$r"; break; }; done
[ -n "$MAINREF" ] || err "no main branch found (set FACTORY_MAIN=<name>)"
[ "$FROM" != "$MAIN" ] || err "you are on $MAIN; launch from the current feature's branch"
git cat-file -e "HEAD:docs/specs/$FEAT.md" 2>/dev/null || err "docs/specs/$FEAT.md is not committed on $FROM"
WT="$(dirname "$ROOT")/$(basename "$ROOT")-$FEAT"; BR="feat/$FEAT"; NAME="leader-$FEAT"; ME="$(basename "$ROOT")"
for v in "$FROM" "$MAIN" "$MAINREF"; do [[ "$v" =~ ^[A-Za-z0-9._/-]+$ ]] || err "branch name '$v' has characters the launch commands can't carry; rename it"; done
case "$WT" in *[\'\"\$\`]*) err "the worktree path $WT has a quote, \$ or backtick in it; move the repository to a plain path";; esac
# The machine-wide device lock matters only to a project that tests on a device: "android_package", "ios_bundle_id" or "devices" is set
DEV=0; CFG1="$(tr '\r\n' '  ' < .factory.json 2>/dev/null)"
grep -qE '"(android_package|ios_bundle_id)"[[:space:]]*:[[:space:]]*"[^"]|"devices"[[:space:]]*:[[:space:]]*(\[[[:space:]]*)?"[^"]' <<< "$CFG1" && DEV=1
if [ $DEV = 1 ]; then
  OWNER="$(bash "$SD/adb.sh" who 2>/dev/null || echo free)"
  [ "$OWNER" = free ] || [ "$OWNER" = "$ME" ] || err "device is owned by $OWNER, not this checkout ($ME); it must unlock first"
fi
# Windows paths ignore case, and git may print the drive as c: where this shell has C: (lower-cased here: Git Bash's `grep -Fi` aborts)
wt_key() { if command -v cygpath >/dev/null 2>&1; then tr '[:upper:]' '[:lower:]'; else cat; fi; }
WTS="$(git worktree list --porcelain | wt_key)"; NEW=1; grep -qxF "$(printf 'worktree %s' "$WT" | wt_key)" <<< "$WTS" && NEW=0
[ $NEW = 1 ] && [ -e "$WT" ] && err "$WT exists but is not a worktree of this repo"
PY=""; for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1 && { PY="$c"; break; }; done
SDF="$SD/factory.py"; command -v cygpath >/dev/null 2>&1 && SDF="$(cygpath -m "$SDF")"
if git show-ref -q --verify "refs/heads/$BR"; then
  git merge-base --is-ancestor HEAD "$BR" || err "branch $BR exists but is not stacked on $FROM (rename or delete it)"
elif [ $FORCE = 0 ] && [ -n "$PY" ] && [ -f "$SD/factory.py" ] && [ -f .factory.json ]; then
  CAP="$("$PY" -I "$SDF" branch --check --stack "$FEAT" 2>&1)" || err "$CAP"
fi
UPCMD="git diff --name-only \$(git merge-base $MAINREF $FROM) $FROM > .tasks/upstream-files.txt"
if [ $DRY = 1 ]; then
  echo "would: $([ $NEW = 1 ] && echo "create worktree $WT on $BR" || echo "reuse worktree $WT");$([ $DEV = 1 ] && echo " lock the device for $ME;") write .tasks/LAUNCH.md; open a window running claude --name $NAME"
  echo "LAUNCH=MANUAL name=$NAME worktree=$WT branch=$BR"; exit 0
fi

# 1. worktree (reused if it exists)
if [ $NEW = 1 ]; then
  if git show-ref -q --verify "refs/heads/$BR"; then git worktree add -q "$WT" "$BR" || err "git worktree add failed"
  else git worktree add -q -b "$BR" "$WT" HEAD || err "git worktree add failed"; fi
fi
mkdir -p "$WT/.tasks"; (cd "$WT" && git check-ignore -q .tasks/.probe) || printf '*\n' > "$WT/.tasks/.gitignore"
# untracked local files the new tree needs (never committed): factory config, local settings, env files, plus
# "worktree_copy" in .factory.json (files or folders, repo-relative, e.g. apps/api/.env, eas.json, apps/mobile/android)
COPY=".factory.json .claude/settings.local.json .env .env.local"
[ -n "$PY" ] && COPY="$COPY $("$PY" -I -c 'import json,sys
try: v=json.load(open(".factory.json", encoding="utf-8")).get("worktree_copy") or []
except Exception: v=[]
import re
print(" ".join(p for p in v if isinstance(p,str) and p and "\\" not in p and not re.match(r"^(/|[A-Za-z]:)", p) and ".." not in p.split("/") and " " not in p))' 2>/dev/null | tr -d '\r')"
for f in $COPY; do
  [ -e "$f" ] && [ ! -e "$WT/$f" ] && { mkdir -p "$WT/$(dirname "$f")"; cp -R "$f" "$WT/$f"; }
done
# files the current feature changes: the new feature's intake keeps its tasks off them (first launch only;
# the new leader refreshes it on UPSTREAM-MOVED and deletes it after its final rebase)
[ -f "$WT/.tasks/LAUNCH.md" ] || (cd "$WT" && git diff --name-only "$(git merge-base "$MAINREF" "$FROM")" "$FROM" > .tasks/upstream-files.txt) || err "could not list upstream files"

# 2. the device belongs to the current feature until its ship releases it
if [ $DEV = 1 ]; then
  bash "$SD/adb.sh" lock >/dev/null 2>&1 || true
  [ "$(bash "$SD/adb.sh" who)" = "$ME" ] || err "could not lock the device for $ME"
  SHIP_WAIT="No device checks and no ship yet: the device belongs to the upstream leader
   (\`bash scripts/adb.sh who\`). T2 device checks wait for ship and become reality items for now."
  WAIT_CMD='until [ "$(bash scripts/adb.sh who)" = free ]; do sleep 60; done'; WAKES="it wakes you
   when the device is free, even if a message is lost"
else
  SHIP_WAIT="No ship yet: the upstream leader ships first."
  WAIT_CMD="until gh pr view $FROM --json state >/dev/null 2>&1; do sleep 60; done"; WAKES="it wakes you
   when the upstream pull request exists, even if a message is lost"
fi

# 3. instructions for the new leader (it reads this file first; the prompt stays one line)
# With a box in strict mode nothing is installed on this machine; ship installs both host + box; off installs host only.
HAS_BOX=0; grep -qE '"box"[[:space:]]*:[[:space:]]*"[^"]' <<< "$CFG1" && HAS_BOX=1
BMODE="$(grep -oE '"box_mode"[[:space:]]*:[[:space:]]*"[^"]*"' <<< "$CFG1" | head -1 | sed -E 's/.*"([^"]*)"$/\1/' | tr '[:upper:]' '[:lower:]')"
if [ "$BMODE" = off ] || [ $HAS_BOX = 0 ]; then EFF_BM=off
elif [ "$BMODE" = ship ]; then EFF_BM=ship
else EFF_BM=strict; fi
if [ -f pnpm-lock.yaml ]; then HOST_INSTALL="pnpm install --frozen-lockfile --prefer-offline"
elif [ -f package-lock.json ]; then HOST_INSTALL="npm ci --prefer-offline"
elif [ -f yarn.lock ]; then
  if [ -f .yarnrc.yml ]; then HOST_INSTALL="yarn install --immutable"; else HOST_INSTALL="yarn install --frozen-lockfile"; fi
elif [ -f requirements.txt ]; then
  HOST_INSTALL="pip install -r requirements.txt"
  [ -f requirements-dev.txt ] && HOST_INSTALL="$HOST_INSTALL -r requirements-dev.txt"
elif [ -f pyproject.toml ]; then HOST_INSTALL='pip install -e ".[dev]"'
else HOST_INSTALL=""; fi
if [ "$EFF_BM" = strict ]; then INSTALL="bash scripts/box.sh install"
elif [ "$EFF_BM" = ship ]; then
  if [ -n "$HOST_INSTALL" ]; then INSTALL="$HOST_INSTALL && bash scripts/box.sh install"
  else INSTALL="bash scripts/box.sh install"; fi
else INSTALL="${HOST_INSTALL:-(nothing to install)}"; fi
cat > "$WT/.tasks/LAUNCH.md" <<EOF
# You are $NAME, started by the leader in $ROOT (branch $FROM) to build $FEAT in parallel.
Upstream branch: $FROM (in its ship phase). Main: $MAINREF. Your branch: $BR (stacked on $FROM).
1. \`$INSTALL\` (once; a failure is a human item, say so in STATE.md).
2. \`/factory-intake docs/specs/$FEAT.md\`. Question rules as always (the dialog or plain text, as \`python scripts/factory.py doctor\` says on its
   "questions" line; option 1 Park for sensitive, Advisor otherwise; the human may answer in this window). Files in .tasks/upstream-files.txt are still
   changing upstream: give no task \`owns\` on them; a task that must touch one gets \`deps: upstream\` and waits.
3. On BUILD: \`/factory-build all\`. $SHIP_WAIT
4. When nothing is ready: send the upstream leader one message (ListAgents: the session working in $ROOT):
   \`FEATURE=BUILT name=$FEAT branch=$BR worktree=$WT parked=<n> decided=<n>\`. Then start a background wait
   (Bash, run_in_background): \`$WAIT_CMD\` - $WAKES. Restart it if it times out.
5. \`UPSTREAM-MOVED\` from upstream: after the current task, \`git rebase $FROM\` (conflict -> \`git rebase --abort\`, park,
   tell the human), then refresh the list: \`$UPCMD\`.
6. \`DEVICE=FREE\` (upstream has shipped), or the wait above ends: finish the task in progress first. Then \`git fetch -q 2>/dev/null\`; if
   $FROM is already merged (\`gh pr view $FROM --json state\` says MERGED, or it is gone upstream):
   \`git rebase --onto $MAINREF $FROM\` (squash-safe), PR base $MAIN; else \`git rebase $FROM\`, PR base $FROM.
   Then \`rm .tasks/upstream-files.txt\`, \`/factory-build all\` until nothing is ready, then \`/factory-build ship $FEAT\`.
EOF

# 4. open the window: Windows Terminal, macOS Terminal, tmux, cmd; otherwise print the command for the human.
# The window runs a small launcher file, so no prompt quoting goes through wt/cmd/osascript.
PROMPT="Read .tasks/LAUNCH.md and follow it."
# Outside folders (.factory.json "read_only_dirs"): the worktree gets their write block, the session reads them with --add-dir
ADD=""
if [ -n "${PY:-}" ] && grep -q '"read_only_dirs"' "$WT/.factory.json" 2>/dev/null; then
  ( cd "$WT" && "$PY" -I scripts/factory.py dirs sync >/dev/null 2>&1 )
  ADD="$(cd "$WT" && "$PY" -I scripts/factory.py dirs --args 2>/dev/null | tr -d '\r')"; [ -n "$ADD" ] && ADD="$ADD "
fi
printf '@echo off\r\ncd /d "%%~dp0.."\r\nclaude %s--name %s "%s"\r\n' "$ADD" "$NAME" "$PROMPT" > "$WT/.tasks/start-leader.cmd"
printf '#!/usr/bin/env bash\ncd "$(dirname "$0")/.." && exec claude %s--name %s "%s"\n' "$ADD" "$NAME" "$PROMPT" > "$WT/.tasks/start-leader.sh"
WTW="$WT"; command -v cygpath >/dev/null 2>&1 && WTW="$(cygpath -w "$WT")"
if [ -n "${FACTORY_NO_WINDOW:-}" ]; then OPEN=()
elif command -v wt.exe >/dev/null 2>&1; then OPEN=(wt.exe -w new nt --title "$NAME" -d "$WTW" cmd /k "$WTW\\.tasks\\start-leader.cmd")
elif [ "$(uname -s)" = Darwin ]; then OPEN=(osascript -e "tell application \"Terminal\" to do script \"bash '$WT/.tasks/start-leader.sh'\"")
elif [ -n "${TMUX:-}" ]; then OPEN=(tmux new-window -n "$NAME" bash "$WT/.tasks/start-leader.sh")
elif command -v cmd.exe >/dev/null 2>&1; then OPEN=(cmd.exe /c start "$NAME" cmd /k "$WTW\\.tasks\\start-leader.cmd")
else OPEN=(); fi
SUMMARY="name=$NAME worktree=$WT branch=$BR"
MANUAL="open a terminal and run:  cd \"$WT\" && claude $ADD--name $NAME \"$PROMPT\""
if [ ${#OPEN[@]} -eq 0 ]; then echo "$MANUAL"; echo "LAUNCH=MANUAL $SUMMARY"; exit 0; fi
"${OPEN[@]}" >/dev/null 2>&1 || { echo "window failed; $MANUAL"; echo "LAUNCH=MANUAL $SUMMARY"; exit 0; }
echo "LAUNCH=OK $SUMMARY"
