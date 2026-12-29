#!/usr/bin/env bash
# Gate: run the project's checks ONCE and stamp the exact tree that passed.
#   bash scripts/gate.sh <ID>                               per-task gate (scripts/gate.cmd, budget ~2 min)
#   GATE_BASE=<sha> bash scripts/gate.sh --full <FEATURE>   feature-end gate (gate.cmd && gate.full.cmd; run in background)
#   bash scripts/gate.sh --red <ID>                         fail-first run: with the protection removed, the task's invariant tests must FAIL
#   bash scripts/gate.sh --check                            verify every tool gate.cmd / gate.full.cmd / gate.deps.cmd names exists (here and in the box)
# Last line (machine-readable):
#   GATE=PASS  mode=task task=T03 tree=<40 hex> accept=2 41s log=.tasks/T03.gate.log
#              ... inv=skip                                       passed, but no spec was found, so no invariant was checked (add `Spec:` to the task file)
#   GATE=FAIL  mode=task task=T03 rc=1 class=code 38s log=...     fix the code
#   GATE=FAIL  ... class=acceptance missing="<tests>"              a test named in .tasks/<ID>.md "Acceptance -> check" never ran
#   GATE=FAIL  ... class=invariant missing="I1: <test>"            a spec invariant's test loops over hand-written values, was never seen
#                                                                  failing, or its model check failed (the log says which, and the fix)
#   GATE=RED   mode=red task=T03 proved=I1                         the fail-first run saw the tests fail: put the protection back, run the gate
#   GATE=ERROR ... class=env          tool / network / permission / Docker problem: do not retry, tell the leader
#   GATE=ERROR ... class=deps         dependency install or audit failed, or the dependency files differ from the last commit and
#                                     the leader has not installed that set (`bash scripts/box.sh install`): tell the leader
#   GATE=ERROR ... class=protected    leader-owned files (hooks, gate, settings, CI, scanner config, box) differ from HEAD
#   GATE=ERROR ... class=trust        the repo's instruction and command files (what this gate runs) are not approved by you on this
#                                     machine, or changed since: the human reads them (`python scripts/factory.py trust`), then `trust --accept`
#   GATE=ERROR ... class=suppression  the staged diff adds a scanner suppression
#   GATE=FAIL  ... class=escape       the staged diff adds an escape hatch to source (eslint-disable, @ts-ignore, `as any`, noqa...)
#   GATE=FAIL  ... class=owns outside="<paths>"  a counted task changed files outside .tasks/<ID>.md Owns (off: "owns_check": false)
#   GATE=ERROR ... class=budget       this task already failed the gate <N> times (.factory.json gate_attempts, default 3)
#   GATE=ERROR ... class=findings     (--full) .factory/findings.md has open items: ship waits for a fix or the human's acceptance
# Order: protected files -> trust -> suppressions -> escape hatches -> [box install] -> dependency check (scripts/gate.deps.cmd; when a manifest or lockfile
# changed, always with --full) -> gate.cmd [&& gate.full.cmd] -> acceptance proof -> invariants (and model checks) -> stamp. With a box (.factory.json "box"),
# scanners that only read files (gitleaks, semgrep, ...) run here and every other command runs inside scripts/box.sh, offline.
# Leader-only env: FACTORY_UNLOCK=1 skips the protected-files and trust checks (setup / adoption commit);
#                  GATE_ALLOW_SUPPRESSION=1 skips the suppression check (after triage).
# The leader resets a task's budget with `rm .tasks/<ID>.attempts` before re-spawning it.
set -uo pipefail

MODE=task
if [ "${1:-}" = "--full" ]; then MODE=full; shift; fi
if [ "${1:-}" = "--check" ]; then MODE=check; shift; fi
if [ "${1:-}" = "--red" ]; then MODE=red; shift; fi
ID="${1:-adhoc}"
case "$ID" in *[!A-Za-z0-9._-]*|"") echo "GATE=ERROR class=env invalid task id '$ID'" >&2; exit 3;; esac
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "GATE=ERROR class=env not a git repository" >&2; exit 3; }
cd "$ROOT" || exit 3

first_line() {  # the first line that is a command: no comment, nothing made of spaces only (POSIX classes: BSD grep reads them too), no spaces around it
  grep -vE '^[[:space:]]*(#|$)' "$1" 2>/dev/null | head -1 | tr -d '\r' | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//'
}
# A Python 3.9+ that really starts (Windows puts a Store stub named python3 on PATH that only prints a message)
PYBIN=""; for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1 && { PYBIN="$c"; break; }; done
# .factory.json, read once as JSON: one "key=value" row per plain value, one "key[]=item" row per list item. Without
# Python, or when the file isn't valid JSON, cfg and cfg_list fall back to grep on the file made one line.
CFG_JSON=0; CFG_ROWS=""
if [ -n "$PYBIN" ] && [ -f .factory.json ]; then
  CFG_ROWS="$("$PYBIN" -I -c 'import json, sys
try: d = json.load(open(".factory.json", encoding="utf-8"))
except Exception: sys.exit(3)
if not isinstance(d, dict): sys.exit(3)
out = []
for k, v in d.items():
    if isinstance(v, bool): out.append((k, "true" if v else "false"))
    elif isinstance(v, (int, float, str)): out.append((k, v))
    elif isinstance(v, list): out += [(k + "[]", x) for x in v if isinstance(x, str) and x]
sys.stdout.buffer.write("".join("%s=%s\n" % (k, " ".join(str(v).splitlines())) for k, v in out).encode("utf-8"))' 2>/dev/null)" && CFG_JSON=1
fi
cfg_rows() { local r; while IFS= read -r r; do case "$r" in "$1="*) printf '%s\n' "${r#"$1="}";; esac; done <<< "$CFG_ROWS"; }
cfg() {
  if [ $CFG_JSON = 1 ]; then cfg_rows "$1" | head -1; return 0; fi
  tr '\r\n' '  ' < .factory.json 2>/dev/null | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*(\"[^\"]*\"|[0-9]+|true|false)" | head -1 | sed -E 's/^[^:]*:[[:space:]]*"?([^"]*)"?$/\1/'
}
cfg_list() {
  if [ $CFG_JSON = 1 ]; then cfg_rows "$1[]"; return 0; fi
  tr '\r\n' '  ' < .factory.json 2>/dev/null | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*\[[^]]*\]" | head -1 | sed -E 's/^[^[]*\[//' | grep -oE '"[^"]+"' | tr -d '"'
}

py() {  # the kit's Python tool (reads specs and tests; runs no project code). 127 when there is no Python 3.9+
  [ -f scripts/factory.py ] && [ -n "$PYBIN" ] || return 127
  "$PYBIN" -I -B scripts/factory.py "$@"
}

GATE_CMD="$(first_line scripts/gate.cmd)"
if [ -z "$GATE_CMD" ]; then
  echo "GATE=ERROR class=env scripts/gate.cmd is missing or empty; refusing to pass an empty gate" >&2
  exit 3
fi
FULL_CMD=""
if [ "$MODE" != task ]; then FULL_CMD="$(first_line scripts/gate.full.cmd)"; fi
if [ "$MODE" = full ]; then
  [ -n "$FULL_CMD" ] || { echo "GATE=ERROR class=env --full requested but scripts/gate.full.cmd is missing or empty" >&2; exit 3; }
  : "${GATE_BASE:?GATE_BASE=<feature base sha> is required for --full (SAST baseline)}"
  export GATE_BASE
  MERGED_FULL="$(py merge-full-cmd "$GATE_CMD" "$FULL_CMD" 2>/dev/null)"
  GATE_CMD="${MERGED_FULL:-$GATE_CMD && $FULL_CMD}"
fi
DEPS_CMD="$(first_line scripts/gate.deps.cmd)"
MODEL_CMD="$(first_line scripts/gate.model.cmd)"   # checks one TLA+ model; only used when a spec invariant names a model
RAW_BOX="$(cfg box)"; { [ -n "$RAW_BOX" ] && [ -f scripts/box.sh ]; } || RAW_BOX=""
BOX_MODE="$(cfg box_mode | tr '[:upper:]' '[:lower:]')"
case "$BOX_MODE" in
  ""|strict|ship|off) ;;
  *) echo "GATE=ERROR class=env invalid box_mode '$BOX_MODE' in .factory.json (choose ship, strict, or off)" >&2; exit 3 ;;
esac
if [ "$BOX_MODE" = off ]; then
  RAW_BOX=""; BOX=""
elif [ "$BOX_MODE" = ship ] && [ -n "$RAW_BOX" ]; then
  if [ "$MODE" = full ]; then BOX="$RAW_BOX"; else BOX=""; fi
else
  BOX="$RAW_BOX"
fi
# Scanners that only read files run on this machine even with a box; everything else is project code and runs inside it.
HOST_HEADS='gitleaks|semgrep|osv-scanner|trivy|grype|trufflehog'
DEP_FILES_RE='(^|/)(package\.json|pnpm-lock\.yaml|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|bun\.lockb?|requirements[^/]*\.txt|pyproject\.toml|poetry\.lock|uv\.lock|Pipfile(\.lock)?|Cargo\.(toml|lock)|go\.(mod|sum)|pubspec\.(yaml|lock)|Gemfile(\.lock)?|composer\.(json|lock)|[^/]+\.csproj|packages\.lock\.json|build\.gradle(\.kts)?|gradle\.lockfile|pom\.xml|\.npmrc|\.pnpmfile\.cjs|pnpm-workspace\.yaml|\.yarnrc(\.yml)?|bunfig\.toml|pip\.conf|setup\.(py|cfg))$'

seg_head() { printf '%s' "$1" | sed -E 's/^[[:space:]]+//; s/^\(+[[:space:]]*//; s/^([A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*[[:space:]]+)*//; s/^(env|exec)[[:space:]]+//' | awk '{print $1; exit}'; }
split_shell() {  # split_shell <and|ops> <cmd...>: split on top-level && (and) or shell separators (ops), honoring quotes, escapes and redirects
  local mode="$1"; shift
  printf '%s\n' "$@" | awk -v mode="$mode" '
    {
      n = length($0); q = ""; depth = 0; cur = ""
      for (i = 1; i <= n; i++) {
        c = substr($0, i, 1)
        prev = (i > 1) ? substr($0, i - 1, 1) : ""
        nx = (i < n) ? substr($0, i + 1, 1) : ""
        if (q == "\047") { cur = cur c; if (c == "\047") q = ""; continue }
        if (c == "\\" && i < n) { cur = cur c nx; i++; continue }
        if (q == "\"") { cur = cur c; if (c == "\"") q = ""; continue }
        if (c == "\047" || c == "\"") { q = c; cur = cur c; continue }
        if (c == "(") { depth++; if (mode == "and") cur = cur c; continue }
        if (c == ")" && depth > 0) { depth--; if (mode == "and") cur = cur c; continue }
        if (mode == "and") {
          if (depth == 0 && c == "&" && nx == "&") {
            if (cur ~ /[^[:space:]]/) print cur; cur = ""; i++; continue
          }
        } else {
          if ((c == "&" && nx == "&") || (c == "|" && nx == "|")) {
            if (cur ~ /[^[:space:]]/) print cur; cur = ""; i++; continue
          }
          if (c == "|" || c == ";" || (c == "&" && prev != ">" && prev != "<" && nx != ">")) {
            if (cur ~ /[^[:space:]]/) print cur; cur = ""; continue
          }
        }
        cur = cur c
      }
      if (cur ~ /[^[:space:]]/) print cur
    }'
}
heads() {  # first word of every && / || / ; / | segment of the given commands (quotes and redirects honored), env assignments stripped
  split_shell ops "$@" | while IFS= read -r s; do [ -n "${s// /}" ] && seg_head "$s"; done | sort -u
}
run_cmd() {  # run_cmd "<a && b && c>": here, or split between here (scanners) and the box; output appended to $LOG
  if [ -z "$BOX" ]; then bash -c "$1" >>"$LOG" 2>&1; return $?; fi
  local hostc="" boxc="" seg head
  while IFS= read -r seg; do
    seg="$(printf '%s' "$seg" | sed -E 's/^[[:space:]]+|[[:space:]]+$//g')"; [ -n "$seg" ] || continue
    head="$(seg_head "$seg")"
    if printf '%s' "$head" | grep -qE "^($HOST_HEADS)$"; then hostc="${hostc:+$hostc && }$seg"; else boxc="${boxc:+$boxc && }$seg"; fi
  done <<< "$(split_shell and "$1")"
  if [ -n "$hostc" ]; then bash -c "$hostc" >>"$LOG" 2>&1 || return $?; fi
  if [ -n "$boxc" ]; then bash scripts/box.sh run "$boxc" >>"$LOG" 2>&1 || return $?; fi
  return 0
}
sq() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }   # one word for any POSIX shell (the box runs sh, which has no $'...')
run_models() {  # model checks for the invariants this run answers for: output and exit status go to the log, between two marker lines
  local m mrc d up
  while IFS= read -r m; do
    m="${m%$'\r'}"; [ -n "$m" ] || continue
    echo "----- model check: $m -----" >> "$LOG"
    # TLC looks for a module in the current folder only, so the checker runs in the model's folder; $MODEL_UP leads back to the repository root
    d="$(dirname "$m")"; up="."; [ "$d" = . ] || up="$(printf '%s' "$d" | sed -E 's#[^/]+#..#g')"
    if [ -z "$MODEL_CMD" ]; then echo "scripts/gate.model.cmd is empty: there is no command to check a model with" >> "$LOG"; mrc=127
    else run_cmd "cd $(sq "$d") && export MODEL_UP=$(sq "$up") && $MODEL_CMD $(sq "$(basename "$m")")"; mrc=$?; fi
    echo "----- model end: $m rc=$mrc -----" >> "$LOG"
  done < <(py invariants models "$ID" --mode "$MODE" 2>/dev/null)
}
acceptance_tests() {  # test names from the task file's "Acceptance -> check" block (the target after the last ->); device/reality targets are skipped
  awk '
    /^#+[[:space:]]+/ { on = ($0 ~ /^#+[[:space:]]+Acceptance([[:space:]:>-]|$)/); next }
    /^[A-Za-z][A-Za-z0-9 \/()>-]*:/ { on = ($0 ~ /^Acceptance/); sub(/^[^:]*:[[:space:]]*/, ""); if (!on || $0 !~ /^-/) next }
    on && /^[[:space:]]*-/ {
      line = $0; sub(/^[[:space:]]*-[[:space:]]*/, "", line)
      n = split(line, p, /->|→/); if (n < 2) next
      t = p[n]
      sub(/^[[:space:]]+/, "", t)
      # Skip non-test targets BEFORE extracting backticks (so prose like `device check A1 (checks `off` badge)` is not mistaken for a test).
      t0 = t; gsub(/^[`*"]+/, "", t0)
      if (t0 == "" || tolower(t0) ~ /^(device|reality|human|manual|gate|lint|n\/a|none)([^a-z0-9_]|$)/ || t0 ~ /^-[[:space:]]*$/) next
      t1 = t; sub(/^[[:space:]]*(property|exhaustive|model|unit|integration)?[[:space:]]*test[[:space:]]+/, "", t1)
      if (t1 ~ /^`[^`]+`/) {
        sub(/^`/, "", t1); sub(/`.*$/, "", t1); t = t1
      } else {
        sub(/;.*$/, "", t)
        gsub(/[[:space:]]+\([^()]*\)/, "", t)
        if (match(t, /`[^`]+`/)) t = substr(t, RSTART + 1, RLENGTH - 2)
        else { gsub(/^[[:space:]`*"]+|[[:space:]`*".,;)]+$/, "", t); sub(/^(property|exhaustive|model|unit|integration)?[[:space:]]*test[[:space:]]+/, "", t) }
      }
      if (t == "" || tolower(t) ~ /^(device|reality|human|manual|gate|lint|n\/a|none)([^a-z0-9_]|$)/ || t == "-") next
      print t
    }' "$1" | sort -u
}

mkdir -p .tasks
# .tasks/ is never committed. A self-ignoring folder keeps that rule out of the project's own .gitignore.
git check-ignore -q .tasks/.probe 2>/dev/null || printf '*\n' > .tasks/.gitignore
if [ "$MODE" = check ]; then
  missing=0; boxheads=""
  echo "check: host tools..."
  for seg in $(heads "$GATE_CMD" "$FULL_CMD" "$DEPS_CMD" "$MODEL_CMD"); do
    case "$seg" in \$*|'('|')'|'!'|''|true|false|test|echo|exit|cd|export|'['|'[[') continue ;; esac
    if [ -n "$RAW_BOX" ] && ! printf '%s' "$seg" | grep -qE "^($HOST_HEADS)$"; then
      boxheads="$boxheads $seg"
      if [ "$BOX_MODE" != ship ]; then continue; fi
    fi
    if command -v "$seg" >/dev/null 2>&1; then echo "ok      $seg"; else echo "MISSING $seg"; missing=1; fi
  done
  if [ -n "$RAW_BOX" ]; then
    if [ "$BOX_MODE" = ship ] && ! docker version --format '{{.Server.Version}}' >/dev/null 2>&1; then
      echo "WARN    Docker is not running: skipped box ($RAW_BOX) check for --full (host tools checked)"
    else
      echo "check: box ($RAW_BOX) tools:${boxheads:- (none)}"
      CHECK_TMO="$(cfg check_timeout_sec)"; case "$CHECK_TMO" in ''|*[!0-9]*) CHECK_TMO=180;; esac
      TIMEOUT_BIN=""   # a coreutils timeout (macOS: gtimeout from Homebrew), never Windows' own timeout.exe
      for t in /usr/bin/timeout timeout gtimeout; do
        command -v "$t" >/dev/null 2>&1 && case "$("$t" --version 2>/dev/null </dev/null)" in *GNU*|*uutils*) TIMEOUT_BIN="$t"; break;; esac
      done
      tmpb=".tasks/.check-box.$$"
      if [ -n "$TIMEOUT_BIN" ]; then
        # shellcheck disable=SC2086
        "$TIMEOUT_BIN" --foreground "${CHECK_TMO}s" bash scripts/box.sh check $boxheads 2>&1 | tee "$tmpb"
        brc=${PIPESTATUS[0]}
      else
        # shellcheck disable=SC2086
        bash scripts/box.sh check $boxheads 2>&1 | tee "$tmpb"
        brc=${PIPESTATUS[0]}
      fi
      trust_blocked=0
      grep -qE 'TRUST=(CHANGED|UNVETTED)|are not approved on this machine' "$tmpb" && trust_blocked=1
      if [ "$brc" -eq 124 ]; then echo "BOX=TIMEOUT gate --check timed out after ${CHECK_TMO}s (waiting on box.sh check)"; missing=1; fi
      grep -qE '^(MISSING|BOX=(ERROR|TIMEOUT))' "$tmpb" && missing=1
      # any other way box.sh check can end badly (killed for memory, a permission error, a crash before its last line) is not "ok" either
      if [ "$brc" -ne 0 ] && [ $missing -eq 0 ]; then echo "BOX=ERROR box.sh check ended with status $brc and no MISSING line (see its output above)"; missing=1; fi
      rm -f "$tmpb"
    fi
  fi
  [ -n "$DEPS_CMD" ] || echo "WARN    scripts/gate.deps.cmd is empty: no dependency check"
  git check-ignore -q .tasks/.probe || { echo "MISSING .tasks/ must be ignored by git"; missing=1; }
  hp="$(git config core.hooksPath 2>/dev/null)"
  [ "$hp" = ".githooks" ] || { [ -n "$hp" ] && [ -d "$hp" ] && [ "$(cd "$hp" && pwd -P)" = "$(cd .githooks 2>/dev/null && pwd -P)" ]; } || [ -d .husky ] || echo "WARN    core.hooksPath is not .githooks (ok if husky forwards to .githooks/)"
  [ $missing -eq 0 ] && { echo "GATE=CHECK ok${RAW_BOX:+ box=$RAW_BOX}${BOX_MODE:+ box_mode=$BOX_MODE}"; exit 0; }
  if [ "${trust_blocked:-0}" = 1 ]; then echo "GATE=CHECK blocked by trust (run \`python scripts/factory.py trust --accept\` first)"; exit 3; fi
  echo "GATE=CHECK missing tools (see MISSING lines)"; exit 3
fi

git check-ignore -q .tasks/.probe || { echo "GATE=ERROR class=env .tasks/ is not ignored by git (a .gitignore rule re-includes it?)" >&2; exit 3; }
LOG=".tasks/${ID}.gate.log"
ATTEMPTS=".tasks/${ID}.attempts"
FEAT_SLUG=""
if [ -f .tasks/STATE.md ]; then
  _ph="$(grep -iE '^Phase:' .tasks/STATE.md 2>/dev/null | head -1 | tr -d '\r' | sed -E 's/^Phase:[[:space:]]*//; s/[[:space:].,;:].*$//' | tr '[:upper:]' '[:lower:]')"
  case "$_ph" in done|closed|none|-) ;; *)
    FEAT_SLUG="$(grep -iE '^Feature:' .tasks/STATE.md 2>/dev/null | head -1 | tr -d '\r' | sed -E 's#^Feature:[[:space:]]*`?##; s#`?([[:space:],;]|$).*##; s#^docs/specs/##; s#\.md$##; s#.*/##' | tr -cd 'A-Za-z0-9._-' | cut -c1-48)"
    case "$FEAT_SLUG" in -|none|n/a|NONE|N/A) FEAT_SLUG="";; esac ;;
  esac
fi
[ "$MODE" = full ] && [ -z "$FEAT_SLUG" ] && FEAT_SLUG="$ID"
EFF_BOX_MODE="${BOX_MODE:-}"; [ -z "$EFF_BOX_MODE" ] && { [ -n "$RAW_BOX" ] && EFF_BOX_MODE=strict || EFF_BOX_MODE=none; }
BOX_STEP_CUR=gate; [ "$MODE" = full ] && BOX_STEP_CUR=full; [ "$MODE" = red ] && BOX_STEP_CUR=red
export BOX_TASK="$ID" BOX_STEP="$BOX_STEP_CUR"
tel_gate() { [ -d .tasks ] && printf '{"ts":"%s","ev":"gate","task":"%s","mode":"%s","verdict":"%s","class":"%s","secs":%d,"attempt":%d,"dup_tree":%s,"feat":"%s","box_mode":"%s"}\n' \
  "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$ID" "$MODE" "$1" "$2" "${3:-0}" "${4:-0}" "${5:-false}" "$FEAT_SLUG" "$EFF_BOX_MODE" >> .tasks/telemetry.jsonl 2>/dev/null || true; }
fail() {
  local v="ERROR" c="env" el=0
  case "$1" in GATE=FAIL*) v="FAIL";; esac
  case "$1" in *class=*) c="${1#*class=}"; c="${c%% *}";; esac
  [ -n "${start:-}" ] && el=$(( $(date +%s) - start ))
  tel_gate "$v" "$c" "$el" "${USED:-0}" false
  rm -f .tasks/.gate-pass; echo "$1"; exit "${2:-3}"
}
# The stamp is signed with a key that lives outside the repository, so a stamp nobody earned is worth nothing.
sha256_hex() {  # stdin -> 64 hex characters; fails when this machine has no SHA-256 tool
  local h="" c
  if command -v sha256sum >/dev/null 2>&1; then h="$(sha256sum)"
  elif command -v shasum >/dev/null 2>&1; then h="$(shasum -a 256)"
  else for c in python3 python py; do
      command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1 </dev/null || continue
      h="$("$c" -I -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())')"; break
    done
  fi
  h="${h:0:64}"
  [[ "$h" =~ ^[0-9a-f]{64}$ ]] || return 1
  printf '%s\n' "$h"
}
hmac_hex() {  # hmac_hex <key>: RFC 2104 HMAC-SHA256 of stdin, the same value as Python's hmac. The key never goes on a command line
  local LC_ALL=C k="$1" h="" b="" i ip="" op="" inner
  if [ ${#k} -gt 64 ]; then h="$(printf '%s' "$k" | sha256_hex)" || return 1
  else for ((i = 0; i < ${#k}; i++)); do printf -v b '%02x' "'${k:i:1}"; h="$h$b"; done; fi
  while [ ${#h} -lt 128 ]; do h="${h}00"; done
  for ((i = 0; i < 128; i += 2)); do
    printf -v b '\\x%02x' $(( 0x${h:i:2} ^ 0x36 )); ip="$ip$b"; printf -v b '\\x%02x' $(( 0x${h:i:2} ^ 0x5c )); op="$op$b"
  done
  inner="$( { printf '%b' "$ip"; cat; } | sha256_hex )" || return 1
  h=""; for ((i = 0; i < 64; i += 2)); do h="$h\\x${inner:i:2}"; done
  printf '%b' "$op$h" | sha256_hex
}
make_key() {  # the signing key, made on first use: written in full under another name, then linked into place, so two runs at once end up with one whole key
  local d="${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}" t
  [ -s "$d/gate.key" ] && return 0
  [ -d "$d" ] || { mkdir -p "$d" 2>/dev/null && chmod 700 "$d" 2>/dev/null; }
  t="$(umask 077; mktemp "$d/.gate.key.XXXXXX" 2>/dev/null)" && [ -n "$t" ] || return 1   # a name of its own, whatever $$ and $RANDOM are in a subshell
  head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > "$t" 2>/dev/null
  if [ "$(wc -c < "$t" 2>/dev/null | tr -d ' ')" = 64 ] && ! ln "$t" "$d/gate.key" 2>/dev/null; then   # ln never replaces a key that is there
    if [ ! -e "$d/gate.key" ]; then mv -n "$t" "$d/gate.key" 2>/dev/null   # a disk without hard links
    elif [ ! -s "$d/gate.key" ]; then
      # An empty file an interrupted run left. It is moved aside first, so of two runs only one takes it; a file that
      # turns out to hold a key by then (another run wrote it in between) goes back, and no whole key is ever written over.
      if mv "$d/gate.key" "$t.old" 2>/dev/null; then
        if [ -s "$t.old" ]; then ln "$t.old" "$d/gate.key" 2>/dev/null || mv -n "$t.old" "$d/gate.key" 2>/dev/null
        else ln "$t" "$d/gate.key" 2>/dev/null || mv -n "$t" "$d/gate.key" 2>/dev/null; fi
        rm -f "$t.old" 2>/dev/null
      else ln "$t" "$d/gate.key" 2>/dev/null || true; fi   # the other run moved it aside: whichever key is linked first stays
    fi
  fi
  rm -f "$t" 2>/dev/null; [ -s "$d/gate.key" ]
}
stamp_key() { make_key && tr -d '\r\n' < "${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}/gate.key"; }
stamp_mac() {  # <tree> <task> <mode>: fails, printing nothing, without a key or a SHA-256 tool
  local k; k="$(stamp_key)" && [ -n "$k" ] || return 1
  printf '%s %s %s' "$1" "$2" "$3" | hmac_hex "$k"
}

# --full: ship waits while .factory/findings.md has open items (`- [ ]`). A fix makes one `- [x]`; only the human accepts one (`- [~]`).
if [ "$MODE" = full ] && [ -f .factory/findings.md ]; then
  OPEN="$(grep -cE '^[[:space:]]*[-*][[:space:]]*\[ \]' .factory/findings.md)"
  [ "${OPEN:-0}" -eq 0 ] || fail "GATE=ERROR mode=full task=$ID rc=3 class=findings open=$OPEN file=.factory/findings.md"
fi

# Attempt budget & task contract checks (any task ID like T03 / dates-03 / FIX-01, OR any non-reserved ID with .tasks/<ID>.md; --full, precommit, init and adhoc are not counted).
COUNTED=0
if [ "$MODE" = task ]; then
  case "$ID" in
    adhoc|precommit|premerge|init) [ -f ".tasks/$ID.md" ] && COUNTED=1 ;;
    *) if [[ "$ID" =~ ^(T[0-9]{2,}[A-Za-z0-9]*|[A-Za-z][A-Za-z0-9]*-[0-9]+[A-Za-z0-9]*)$ ]] || [ -f ".tasks/$ID.md" ]; then COUNTED=1; fi ;;
  esac
fi
if [ $COUNTED -eq 1 ]; then
  MAX="$(cfg gate_attempts)"; case "$MAX" in ''|*[!0-9]*) MAX=3;; esac
  USED="$(head -1 "$ATTEMPTS" 2>/dev/null | tr -d '\r')"; case "$USED" in ''|*[!0-9]*) USED=0;; esac
  [ "$USED" -lt "$MAX" ] || fail "GATE=ERROR mode=$MODE task=$ID class=budget attempts=$USED/$MAX: stop, write .tasks/$ID.notes.md, return GATE=FAIL"
fi

# Leader-owned files must not differ from HEAD (an agent "fixing" the gate to go green).
PROTECTED=".githooks .husky .factory .impeccable .factory.local.json scripts/gate.sh scripts/gate.cmd scripts/gate.full.cmd scripts/gate.deps.cmd scripts/gate.model.cmd scripts/verify.cmd scripts/box.sh scripts/box scripts/factory.py scripts/hook.sh scripts/adb.sh scripts/device.sh scripts/web.sh scripts/launch-leader.sh .gitignore .gitattributes :(glob)**/.gitattributes .claude .agents .agent .gemini .cursor .opencode .codex .mcp.json .github .factory.json .semgrepignore .gitleaksignore .gitleaks.toml semgrep.yml .semgrep.yml .semgrep.yaml .semgrep .pre-commit-config.yaml osv-scanner.toml CLAUDE.md CLAUDE.local.md AGENTS.md GEMINI.md .cursorrules REVIEW.md :(glob)**/CLAUDE.md :(glob)**/CLAUDE.local.md :(glob)**/AGENTS.md :(glob)**/GEMINI.md :(glob)**/.cursorrules :(glob)**/.factory.json .vscode/settings.json .vscode/tasks.json scripts/selftest.sh"
# (docs/specs/ is the leader's too, but the leader edits specs all the time: the guard refuses an agent's write there, and the
# gate doesn't make every spec edit a protected commit.)
if [ "${FACTORY_UNLOCK:-0}" != "1" ]; then
  set -f; CHG="$(git status --porcelain --untracked-files=all -- $PROTECTED 2>/dev/null)"; set +f
  [ -z "$CHG" ] || { echo "$CHG" | head -20; fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=protected log=$LOG"; }
fi

# Trust: this run executes what the repo's command files say (gate*.cmd, .factory.json, the box's Dockerfile, this script).
# They run only as you approved them: `python scripts/factory.py trust --accept` signs the approval with your key, outside
# the repository, so a command file that arrived with a clone or a pulled branch is read by a human before it runs here.
# A repo without the kit's Python tool and file list (a bare gate.sh) has nothing to check against.
if [ "${FACTORY_UNLOCK:-0}" != "1" ] && { [ -f scripts/factory.py ] || [ -f .factory/kit.json ]; }; then
  TRUST_OUT="$(py trust 2>&1)"
  case "$(printf '%s\n' "$TRUST_OUT" | tail -n 1)" in
    TRUST=OK*) ;;
    TRUST=*) printf '%s\n' "$TRUST_OUT" | tail -n 14
      fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=trust the files above decide what this gate runs and are not approved on this machine: the human reads them, then \`python scripts/factory.py trust --accept\` (setup: FACTORY_UNLOCK=1) log=$LOG" ;;
    *) fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=trust the trust check did not run (it needs scripts/factory.py and Python 3.9+): nothing here is approved to run log=$LOG" ;;
  esac
  export FACTORY_TRUST_OK="$ROOT"   # box.sh, started by this run for this checkout, does not ask again
fi

stage_ok=0
for _try in 1 2 3 4 5 6; do
  if git add -A 2>/dev/null; then
    stage_ok=1; break
  fi
  sleep 0.4
done
[ $stage_ok -eq 1 ] || fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=env git add -A failed (git index locked?); wait or remove stale index.lock log=$LOG"
TREE="$(git write-tree 2>/dev/null)"
[[ "$TREE" =~ ^[0-9a-f]{40}$ ]] || fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=env git write-tree failed (got '${TREE:-empty}') log=$LOG"
export BOX_TREE="$TREE"         # box.sh runs on this tree (plus box_copy_in), so what is tested is what gets stamped
DUP_TREE=false
if [ -f .tasks/.gate-pass ]; then
  read -r _st _si _sm _ < .tasks/.gate-pass 2>/dev/null || true
  [ "${_st:-}" = "$TREE" ] && [ "${_sm:-}" = "$MODE" ] && DUP_TREE=true
fi

# Scanner suppressions in the staged diff need the leader's explicit triage.
if [ "${GATE_ALLOW_SUPPRESSION:-0}" != "1" ]; then
  SUPP="$(git diff --cached -U0 --text --no-ext-diff --no-textconv -- . ':(exclude)*.md' ':(exclude).githooks' ':(exclude).husky' ':(exclude).claude' ':(exclude).agents' ':(exclude).agent' ':(exclude).gemini' ':(exclude).cursor' ':(exclude).opencode' ':(exclude).codex' ':(exclude)scripts/gate.sh' ':(exclude)scripts/gate.cmd' ':(exclude)scripts/gate.full.cmd' ':(exclude)scripts/gate.deps.cmd' ':(exclude)scripts/box.sh' ':(exclude).github' ':(exclude)docs' 2>/dev/null | grep -E '^\+' | grep -Ev '^\+\+\+' | grep -iE '(#|//|/\*|<!--|--)[[:space:]]*(nosem\b|nosemgrep|nosec\b|noqa:[[:space:]]*[SB][0-9]|ruff:[[:space:]]*noqa|gitleaks:allow|semgrep-ignore|bandit:[[:space:]]*skip|eslint-disable([[:space:]]*\*/|[[:space:]]*$|.*(security|no-eval|no-implied-eval|no-new-func))|pragma[[:space:]]+warning[[:space:]]+disable[[:space:]]+(SCS|CA[35])|@SuppressWarnings\("security)' | head -5)"
  [ -z "$SUPP" ] || { echo "$SUPP"; fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=suppression log=$LOG"; }
fi

# Escape hatches and workaround comments added to non-test source (lint/type suppressions, `as any`, HACK/FIXME/XXX/WORKAROUND): the fix is the code.
# Off with "escape_check": false in .factory.json. .factory/escape-allow.txt (protected: the human commits it) holds
# regexes matched against "<path>: <added line>" for the few that are right. Uses no attempt: nothing was tested yet.
if [ "$(cfg escape_check)" != false ]; then
  ESC="$(git diff --cached --src-prefix=a/ --dst-prefix=b/ -U0 --text --no-ext-diff --no-textconv -- . ':(exclude)*.md' ':(exclude)*.json' ':(exclude)*.y*ml' ':(exclude)*.lock' ':(exclude)*.d.ts' \
      ':(exclude)*.test.*' ':(exclude)*.spec.*' ':(exclude)*_test.*' ':(exclude)*__tests__*' ':(exclude)*__mocks__*' ':(exclude)test/*' ':(exclude)tests/*' \
      ':(exclude)*/test/*' ':(exclude)*/tests/*' ':(exclude)e2e/*' ':(exclude)*/e2e/*' ':(exclude).githooks' ':(exclude).husky' ':(exclude).claude' \
      ':(exclude).agents' ':(exclude).agent' ':(exclude).gemini' ':(exclude).cursor' ':(exclude).opencode' ':(exclude).codex' \
      ':(exclude).github' ':(exclude).factory' ':(exclude)scripts/gate.sh' ':(exclude)scripts/selftest.sh' ':(exclude)scripts/factory.py' ':(exclude)docs' \
      ':(exclude)*_generated*' ':(exclude)*.generated.*' ':(exclude)*/generated/*' 2>/dev/null \
    | awk '/^\+\+\+ /{f=substr($0,7); next} /^\+/{print f ": " substr($0,2)}' \
    | grep -E 'eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|[[:space:](]as[[:space:]]+any\b|#[[:space:]]*type:[[:space:]]*ignore|#[[:space:]]*noqa\b|pylint:[[:space:]]*disable|biome-ignore|[[:space:]](//|#|/\*)[[:space:]]*(HACK|FIXME|XXX|WORKAROUND)\b|[[:space:]](//|#|/\*)[[:space:]]*([Tt]emporary|[Qq]uick|[Dd]irty)[[:space:]]+(workaround|hack|fix)\b' )"
  if [ -n "$ESC" ] && [ -f .factory/escape-allow.txt ]; then
    ALLOW="$(grep -vE '^[[:space:]]*(#|$)' .factory/escape-allow.txt | tr -d '\r')"
    [ -z "$ALLOW" ] || ESC="$(printf '%s\n' "$ESC" | grep -vE -f <(printf '%s\n' "$ALLOW"))"
  fi
  if [ -n "$ESC" ]; then
    echo "----- escape hatches added (remove each one and fix what it hides; one that is truly right goes to the leader) -----"
    printf '%s\n' "$ESC" | head -10 | cut -c1-220
    fail "GATE=FAIL mode=$MODE task=$ID rc=1 class=escape count=$(printf '%s\n' "$ESC" | wc -l | tr -d ' ') log=$LOG" 1
  fi
fi

# Owns scope (harness-neutral: enforces .tasks/<ID>.md Owns across Codex, Gemini, Cursor, and Claude Code alike).
# Off with "owns_check": false in .factory.json; skipped under FACTORY_UNLOCK=1. Uses no attempt: nothing was tested yet.
if [ "${FACTORY_UNLOCK:-0}" != "1" ] && [ $COUNTED -eq 1 ] && [ -f ".tasks/$ID.md" ] && [ -f scripts/factory.py ] && [ "$(cfg owns_check)" != false ]; then
  OWNS_OUT="$(py check-owns "$ID" 2>&1)"
  case "$(printf '%s\n' "$OWNS_OUT" | tail -n 1)" in
    OWNS=FAIL*)
      printf '%s\n' "$OWNS_OUT"
      OUTSIDE="$(printf '%s\n' "$OWNS_OUT" | tail -n 1 | sed -E 's/^.*outside="([^"]*)".*$/\1/')"
      fail "GATE=FAIL mode=$MODE task=$ID rc=2 class=owns outside=\"$OUTSIDE\" log=$LOG" 2 ;;
  esac
fi

start=$(date +%s)
: > "$LOG"
# Outside folders the project reads (.factory.json "read_only_dirs"): the tests find each at $FACTORY_DIR_<NAME> (the
# box mounts it read-only); a folder this machine doesn't have is named on the GATE line, so a pass that skipped the
# tests needing it says so.
MISSING_DIRS=""
if grep -q '"read_only_dirs"' .factory.json 2>/dev/null; then
  while IFS= read -r kv; do
    kv="${kv%$'\r'}"
    case "$kv" in
      FACTORY_DIR_*=*) n="${kv%%=*}"; case "$n" in *[!A-Z0-9_]*) ;; *) export "$kv";; esac ;;
      MISSING=?*) MISSING_DIRS="${kv#MISSING=}" ;;
    esac
  done <<< "$(py dirs --env 2>/dev/null)"
  [ -n "$MISSING_DIRS" ] && echo "outside folders not on this machine: $MISSING_DIRS (the tests that need them skip)" >> "$LOG"
fi
# Dependencies: the box installs them (skipped while lockfiles are unchanged); the audit runs when a manifest or lockfile
# changed, and on every --full run. Both failures are the leader's (lockfiles), never a builder attempt. The install has
# network and runs install scripts, so the gate installs only the last commit's files (`box.sh install --head`): a
# dependency set that differs from the last commit stops here until the leader has installed it.
deps_fail() {
  local c=deps; tail -n 40 "$LOG" | grep -qE 'BOX=(ERROR|TIMEOUT)' && c=env
  echo "----- last 30 lines of $LOG -----"; tail -n 30 "$LOG"
  fail "GATE=ERROR mode=$MODE task=$ID rc=$1 class=$c $(( $(date +%s) - start ))s log=$LOG"
}
if [ -n "$BOX" ]; then
  bash scripts/box.sh install --head >>"$LOG" 2>&1 || deps_fail $?
fi
DEPS_CHANGED=0
if [ "$MODE" = full ]; then
  DEPS_CHANGED=1
else
  DEP_IGN=(); while IFS= read -r _ig; do [ -n "$_ig" ] && DEP_IGN+=("$_ig"); done <<< "$(cfg_list box_deps_ignore)"
  while IFS= read -r _df; do
    _df="${_df%$'\r'}"; _df="${_df##* -> }"; _df="${_df#\"}"; _df="${_df%\"}"
    [ -n "$_df" ] || continue
    _skip=0
    for _g in ${DEP_IGN[@]+"${DEP_IGN[@]}"}; do
      [ "$_df" = "$_g" ] && { _skip=1; break; }
      # shellcheck disable=SC2254
      case "$_df" in $_g|*/$_g) _skip=1; break;; esac
    done
    [ $_skip -eq 0 ] && { DEPS_CHANGED=1; break; }
  done < <(git status --porcelain --untracked-files=all 2>/dev/null | cut -c4- | grep -E "$DEP_FILES_RE" || true)
fi
if [ -n "$DEPS_CMD" ] && [ $DEPS_CHANGED -eq 1 ]; then
  echo "----- dependency check: $DEPS_CMD -----" >> "$LOG"
  if [ -n "$BOX" ]; then bash scripts/box.sh audit "$DEPS_CMD" >>"$LOG" 2>&1; else bash -c "$DEPS_CMD" >>"$LOG" 2>&1; fi || deps_fail $?
fi

if [ "$MODE" = red ]; then
  # Target only the task's invariant test(s) when factory.py resolves them (seconds instead of the full suite); else strip -x/--bail.
  RED_CMD="$(py invariants red-cmd "$ID" --cmd "$GATE_CMD" 2>/dev/null)"
  if [ -n "$RED_CMD" ]; then
    [ "$RED_CMD" != "$GATE_CMD" ] && echo "----- fail-first target ($ID): $RED_CMD -----" >> "$LOG"
    GATE_CMD="$RED_CMD"
  else
    GATE_CMD="$(printf '%s' "$GATE_CMD" | sed -E \
      -e 's/(pytest[^;&|]*)[[:space:]]+--exitfirst(=[^[:space:]]*)?/\1/g' \
      -e 's/(pytest[^;&|]*)[[:space:]]+--maxfail(=[0-9]+|[[:space:]]+[0-9]+)/\1/g' \
      -e 's/(pytest[^;&|]*)[[:space:]]+-x([[:space:]]|$)/\1\2/g' \
      -e 's/(pytest[^;&|]*[[:space:]]-[A-Za-z]*)x([A-Za-z]*([[:space:]]|$))/\1\2/g' \
      -e 's/([[:space:]])--bail(=[^[:space:]]*)?([[:space:]]|$)/\3/g')"
  fi
fi
if [ "$GATE_CMD" = "true" ]; then rc=0; else run_cmd "$GATE_CMD"; rc=$?; fi
# Flaky tests: the leader lists them in .factory/flaky.txt as `<test name> | <reason> | expires YYYY-MM-DD`.
# A failure whose log names a listed (unexpired) test gets ONE re-run; a second failure counts as normal.
FLAKY=""
if [ $rc -ne 0 ] && [ "$MODE" != red ] && [ -f .factory/flaky.txt ]; then
  TODAY="$(date +%F)"
  while IFS='|' read -r fname _ fexp; do
    fname="$(printf '%s' "$fname" | sed -E 's/^[[:space:]]+|[[:space:]]+$//g')"
    fexp="$(printf '%s' "$fexp" | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' | head -1)"
    case "$fname" in ''|'#'*) continue ;; esac
    { [ -n "$fexp" ] && [[ ! "$fexp" < "$TODAY" ]]; } || continue      # no expiry date, or expired: ignored
    if grep -qF -- "$fname" "$LOG"; then FLAKY="$fname"; break; fi
  done < .factory/flaky.txt
  if [ -n "$FLAKY" ]; then
    echo "----- flaky retry: $FLAKY (listed in .factory/flaky.txt) -----" >> "$LOG"
    run_cmd "$GATE_CMD"
    rc=$?
  fi
fi
SECS=$(( $(date +%s) - start ))

# Fail-first run: the builder removed the protection (or has not written it yet), so the task's invariant tests must fail
# here. Each one seen failing gets a signed line in .tasks/<ID>.red; the task's normal gate asks for it. Never a stamp,
# never an attempt.
if [ "$MODE" = red ]; then
  rm -f .tasks/.gate-pass
  [ -f scripts/factory.py ] || { echo "GATE=ERROR mode=red task=$ID rc=3 class=env scripts/factory.py is missing"; exit 3; }
  stamp_key >/dev/null
  run_models
  RED_OUT="$(py invariants gate "$ID" --mode red --log "$LOG" --tree "$TREE" 2>&1)"
  printf '%s\n' "----- fail-first run -----" "$RED_OUT" >> "$LOG"
  RED="$(printf '%s\n' "$RED_OUT" | tail -n 1)"
  case "$RED" in
    RED=OK*) tel_gate RED ok "$SECS" 0 false
      echo "GATE=RED mode=red task=$ID ${RED#RED=OK } ${SECS}s log=$LOG (seen failing; now put the protection back and run: bash scripts/gate.sh $ID)"; exit 0 ;;
    RED=FAIL*) printf '%s\n' "$RED_OUT" | tail -n 12
      tel_gate FAIL invariant "$SECS" 0 false
      echo "GATE=FAIL mode=red task=$ID rc=1 class=invariant ${RED#RED=FAIL } ${SECS}s log=$LOG"; exit 1 ;;
    *) echo "----- last 30 lines of $LOG -----"; tail -n 30 "$LOG"
      tel_gate ERROR env "$SECS" 0 false
      echo "GATE=ERROR mode=red task=$ID rc=3 class=env the invariant check did not run (Python 3.9+ is needed) log=$LOG"; exit 3 ;;
  esac
fi

# Acceptance proof: every test the task file names under "Acceptance -> check" must appear in the log as run (not skipped).
CLASS=code; ACC_MISSING=""; ACC_N=""
if [ $rc -eq 0 ] && [ $COUNTED -eq 1 ] && [ -f ".tasks/$ID.md" ] && [ "$(cfg acceptance_check)" != false ]; then
  ACC_N=0
  while IFS= read -r t; do
    [ -n "$t" ] || continue
    ACC_N=$(( ACC_N + 1 ))
    # A skip marker counts only outside the test's own name ("merges pending ops" is a fine name; "skipped merges ops" is not).
    # Also match normalized word-slugs (spaces/hyphens/underscores interchangeable, optional `test_` prefix) for pytest and hyphenated names.
    awk -v t="$t" '
      function norm(s) { s = tolower(s); gsub(/[^a-z0-9]+/, "_", s); gsub(/^_+|_+$/, "", s); return s }
      BEGIN { tn = norm(t); ts = tn; sub(/^test_/, "", ts) }
      {
        i = index($0, t)
        if (i) {
          r = tolower(substr($0, 1, i - 1) substr($0, i + length(t)))
          if (r !~ /skip|todo|xfail|pending/) { f = 1; exit }
        }
        if (length(tn) >= 3) {
          pad = "_" norm($0) "_"
          m = ""
          if (index(pad, "_" tn "_")) m = tn
          else if (index(pad, "_test_" tn "_")) m = "test_" tn
          else if (ts != tn && length(ts) >= 3 && index(pad, "_" ts "_")) m = ts
          if (m != "") {
            idx = index(pad, "_" m "_")
            r = substr(pad, 1, idx) " " substr(pad, idx + 1 + length(m))
            if (r !~ /skip|todo|xfail|pending/) { f = 1; exit }
          }
        }
      }
      END { exit !f }' "$LOG" || ACC_MISSING="${ACC_MISSING:+$ACC_MISSING, }$t"
  done < <(acceptance_tests ".tasks/$ID.md")
  if [ -n "$ACC_MISSING" ]; then
    echo "----- acceptance proof: tests named in .tasks/$ID.md never ran (missing test, or a runner that doesn't print test names: add --verbose / -v): $ACC_MISSING -----" >> "$LOG"
    rc=2; CLASS=acceptance
  fi
fi

# Invariants: every test a spec names under `## Invariants` for this task (all of them with --full) must draw generated
# inputs, or be declared exhaustive and count its cases. Fail-first proof (--red) is required for S1/S2 tasks by default
# (opt-in for S0 with "invariant_red": true; off everywhere with "invariant_red": false; "invariant_check": false turns off
# the whole check). No spec to read (e.g. a Fast-tier fix or worktree with no `Spec:`): logged, and the gate passes.
INV_MISSING=""; INV_SKIP=""
if [ $rc -eq 0 ] && [ -f scripts/factory.py ] && [ "$(cfg invariant_check)" != false ] && { [ "$MODE" = full ] || [ $COUNTED -eq 1 ]; }; then
  run_models
  INV_OUT="$(py invariants gate "$ID" --mode "$MODE" --log "$LOG" --tree "$TREE" 2>&1)"
  printf '%s\n' "----- invariants -----" "${INV_OUT:-invariant check: not run (no Python 3.9+ on PATH)}" >> "$LOG"
  case "$(printf '%s\n' "$INV_OUT" | tail -n 1)" in
    INVARIANTS=FAIL*) rc=2; CLASS=invariant; INV_MISSING="$(printf '%s\n' "$INV_OUT" | tail -n 1 | sed -E 's/^.*missing="([^"]*)".*$/\1/')" ;;
    INVARIANTS=OK*) ;;
    INVARIANTS=SKIP*) INV_SKIP=1 ;;   # said on the GATE=PASS line: a spec this run didn't find is not a spec without invariants
    *) rc=3; CLASS=env  # no verdict (no Python 3.9+, or the check crashed): no stamp, and no attempt spent on it
       echo "invariant check gave no verdict (INVARIANTS=OK/SKIP/FAIL expected as its last line): the gate does not pass without it" >> "$LOG" ;;
  esac
fi

if [ $rc -eq 0 ]; then
  MAC="$(stamp_mac "$TREE" "$ID" "$MODE")" && [ ${#MAC} -eq 64 ] \
    || fail "GATE=ERROR mode=$MODE task=$ID rc=3 class=env the checks passed, but the stamp can't be signed: no SHA-256 tool (sha256sum, shasum or Python 3.9+), or no writable folder for the key (${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}) log=$LOG"
  tel_gate PASS ok "$SECS" $(( ${USED:-0} + 1 )) "$DUP_TREE"
  echo "$TREE $ID $MODE $MAC" > .tasks/.gate-pass
  rm -f "$ATTEMPTS"
  [ -z "$INV_SKIP" ] || echo "WARN invariants were not checked: no \`Spec:\` line in .tasks/$ID.md and no open feature in .tasks/STATE.md (fine for a quick fix; a task of a spec needs the line)"
  echo "GATE=PASS mode=$MODE task=$ID tree=$TREE${ACC_N:+ accept=$ACC_N}${INV_SKIP:+ inv=skip} ${SECS}s${FLAKY:+ flaky_retry=$FLAKY}${MISSING_DIRS:+ missing_dirs=$MISSING_DIRS} log=$LOG"
  exit 0
fi

# env vs code, from the exit status and the log tail. A wrong guess is cheap: env stops the builder
# early (the leader looks), code costs at most the remaining attempts.
if [ "$CLASS" = code ] && { [ $rc -eq 126 ] || [ $rc -eq 127 ] || tail -n 40 "$LOG" | grep -qiE 'command not found|is not recognized as an internal|ModuleNotFoundError: No module named .(ruff|mypy|pytest|pip_audit|semgrep|bandit)|Cannot find module .*/\.bin/|EACCES: permission denied|ENOSPC|no space left on device|ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ETIMEDOUT|Could not resolve host|Permission denied \(publickey\)|BOX=(ERROR|TIMEOUT)|ENOENT.*/work|can.t open .?/work|No such file or directory.*/work'; }; then
  CLASS=env
fi
rm -f .tasks/.gate-pass
echo "----- last 30 lines of $LOG -----"
tail -n 30 "$LOG"
if [ "$CLASS" = env ]; then
  tel_gate ERROR env "$SECS" "${USED:-0}" false
  echo "GATE=ERROR mode=$MODE task=$ID rc=$rc class=env ${SECS}s log=$LOG"
  exit 3
fi
[ $COUNTED -eq 1 ] && echo $(( USED + 1 )) > "$ATTEMPTS"
tel_gate FAIL "$CLASS" "$SECS" $(( ${USED:-0} + 1 )) false
echo "GATE=FAIL mode=$MODE task=$ID rc=$rc class=$CLASS${ACC_MISSING:+ missing=\"$ACC_MISSING\"}${INV_MISSING:+ missing=\"$INV_MISSING\"} attempt=$(( ${USED:-0} + 1 ))/${MAX:-3} ${SECS}s log=$LOG"
exit $rc
