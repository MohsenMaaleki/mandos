#!/usr/bin/env bash
# Box: project code (installs, tests, builds: the gate's checks) runs in a pinned Docker container, not on this machine.
#   bash scripts/box.sh build              build the image for "box" in .factory.json (scripts/box/<name>.Dockerfile); once per Dockerfile change
#   bash scripts/box.sh install [--force]  sync the tree in, install dependencies WITH network ("box_install", or by lockfile); skipped while lockfiles are unchanged.
#                                          The leader's: it installs what the working tree asks for, and records that set as approved.
#                                          (`net` runs in the same work folder as the offline runs, so it starts whatever they left in
#                                          the packages: `box.sh install --force` first gives a clean set)
#   bash scripts/box.sh audit "<cmd>"      the gate's dependency check, WITH network, alone: an empty work folder holding only the
#                                          dependency files and an empty cache, so nothing an earlier offline run left behind can run
#                                          (every install sees the last commit plus the dependency files: no other working file)
#   bash scripts/box.sh install --head     the gate's own install: only the last commit's files go in. A dependency set that differs
#                                          from the last commit and that the leader has not installed stops here (BOX=DEPS, exit 4).
#   bash scripts/box.sh net "<cmd>"        sync the tree in, run <cmd> WITH network (dependency audits)
#   bash scripts/box.sh run "<cmd>"        sync the tree in, run <cmd> with NO network, read-only system, non-root, no capabilities
#   bash scripts/box.sh probe <script>     the live security probe: run .tasks/probe/<name>.mjs|.py against the target API, by
#                                          "probe_mode": box (default: "probe_start" inside the box, no network) | services
#                                          (the box plus "probe_services" containers on a private network with no internet,
#                                          "probe_setup" runs first: migrations, seed) | remote (a deployed dev/staging API at
#                                          "probe_url", never one of "probe_prod_urls"; the script can reach that host only)
#   bash scripts/box.sh check [<cmd>...]   Docker reachable, image present (built if not), each <cmd> found inside the box
#   bash scripts/box.sh shell              interactive shell inside the box, on the last synced tree (debugging)
#   bash scripts/box.sh status [--all] | ps | rm | gc [--idle-days <N>]
#                                          this checkout's image, volumes and running containers (gc: prune deleted or idle >=14d volumes & stale box images)
# In: the files git would stage (tracked + untracked, not ignored) plus "box_copy_in" paths -> /work, a volume per checkout
# (node_modules / .venv persist there between runs). Out: stdout and stderr only (the gate's log), plus "box_copy_out" paths,
# copied to .tasks/box-out/ after a run. Exit code = the command's. A BOX=ERROR or BOX=TIMEOUT line means the box itself failed.
# .factory.json: "box": "node" | "python" | <name>, "box_install": "<cmd>", "box_memory": "6g", "box_cpus": "4",
#                "box_timeout_min": 20, "box_copy_in": [".env.test"], "box_copy_out": [".tasks/expo-export"],
#                "box_sync_out": ["static/dist"], "box_deps_ignore": ["requirements-gpu.txt"]
set -uo pipefail
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "BOX=ERROR not a git repository"; exit 3; }
cd "$ROOT" || exit 3
err() { echo "BOX=ERROR $1"; exit 3; }
# .factory.json values: parsed in ONE Python 3.9+ call (arrays may span lines), else grep on the file made one line.
CFGPY=""; CFG_SCALARS=""; CFG_LISTS=""; CFG_LOADED=0
for c in python3 python py; do
  command -v "$c" >/dev/null 2>&1 || continue
  if [ -f .factory.json ]; then
    _cfg_out="$("$c" -I -c 'import json, sys
if sys.version_info < (3, 9): sys.exit(9)
try:
    d = json.load(open(".factory.json", encoding="utf-8"))
except Exception:
    sys.exit(3)
if not isinstance(d, dict): sys.exit(3)
out = []
for k, v in d.items():
    if not isinstance(k, str): continue
    if isinstance(v, list):
        for x in v:
            if isinstance(x, str) and x:
                out.append("L\t%s\t%s\n" % (k, " ".join(x.splitlines())))
    elif isinstance(v, bool):
        out.append("S\t%s\t%s\n" % (k, "true" if v else "false"))
    elif isinstance(v, (int, float, str)):
        out.append("S\t%s\t%s\n" % (k, " ".join(str(v).splitlines())))
sys.stdout.buffer.write("".join(out).encode("utf-8"))' 2>/dev/null)"
    _crc=$?
    if [ "$_crc" -eq 9 ]; then continue; fi
    CFGPY="$c"
    if [ "$_crc" -eq 0 ]; then
      CFG_LOADED=1
      while IFS=$'\t' read -r _t _k _v; do
        _v="${_v%$'\r'}"
        [ "$_t" = S ] && CFG_SCALARS="${CFG_SCALARS}${_k}=${_v}"$'\n'
        [ "$_t" = L ] && CFG_LISTS="${CFG_LISTS}${_k}=${_v}"$'\n'
      done <<< "$_cfg_out"
    fi
    break
  elif "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1; then
    CFGPY="$c"; break
  fi
done
cfgflat() { tr '\r\n' '  ' < .factory.json 2>/dev/null; }
cfg() { if [ "$CFG_LOADED" = 1 ] && [ -n "$CFGPY" ]; then local l; while IFS= read -r l; do case "$l" in "$1"=*) printf '%s\n' "${l#*=}"; return 0;; esac; done <<< "$CFG_SCALARS"; return 0; fi; cfgflat | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*(\"[^\"]*\"|[0-9]+|true|false)" | head -1 | sed -E 's/^[^:]*:[[:space:]]*"?([^"]*)"?$/\1/'; }
cfg_list() { if [ "$CFG_LOADED" = 1 ] && [ -n "$CFGPY" ]; then local l; while IFS= read -r l; do case "$l" in "$1"=*) printf '%s\n' "${l#*=}";; esac; done <<< "$CFG_LISTS"; return 0; fi; cfgflat | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*\[[^]]*\]" | head -1 | sed -E 's/^[^[]*\[//' | grep -oE '"[^"]+"' | tr -d '"'; }
hostpath() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
kitpy() {  # the kit's Python tool (no project code); nothing when there is no Python 3.9+ or no factory.py
  [ -f scripts/factory.py ] && [ -n "$CFGPY" ] || return 127
  # The folders it reads from the environment, in this machine's own form: MSYS_NO_PATHCONV above stops Git Bash from
  # converting them, so a Windows Python would read /tmp/... as C:/tmp/... (a set one only; this script keeps its own)
  local v p e=()
  for v in FACTORY_LOCK_DIR FACTORY_ROOT; do
    [ -n "${!v:-}" ] || continue
    p="$(hostpath "${!v}" 2>/dev/null)" && [ -n "$p" ] || p="${!v}"; e+=("$v=$p")
  done
  if [ ${#e[@]} -gt 0 ]; then env "${e[@]}" "$CFGPY" -I scripts/factory.py "$@"; else "$CFGPY" -I scripts/factory.py "$@"; fi
}
# The three functions below are the ones in scripts/gate.sh, word for word (scripts/selftest.sh compares them).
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
CMD="${1:-}"; [ $# -gt 0 ] && shift
# Trust: a box run takes its image, its install command, the files it copies in and out and the folders it mounts from this
# repo's command files (.factory.json, scripts/box/). They count only as you approved them (`python scripts/factory.py trust
# --accept`, signed with your key outside the repo). FACTORY_UNLOCK=1 (the leader's setup switch) skips the check; a gate
# that already checked this checkout says so. build and check are asked too: both build the image from scripts/box/ when it
# is not there yet. status, rm and gc start nothing from the tree: not asked.
case "$CMD" in build|check|install|net|audit|run|probe|shell)
  if [ "${FACTORY_UNLOCK:-0}" != 1 ] && [ "${FACTORY_TRUST_OK:-}" != "$ROOT" ] && { [ -f scripts/factory.py ] || [ -f .factory/kit.json ]; }; then
    TRUST_OUT="$(kitpy trust 2>&1)"
    case "$(printf '%s\n' "$TRUST_OUT" | tail -n 1)" in
      TRUST=OK*) ;;
      TRUST=*) printf '%s\n' "$TRUST_OUT" | tail -n 14
        err "TRUST: the files above decide what the box runs and are not approved on this machine: the human reads them, then \`python scripts/factory.py trust --accept\` (setup: FACTORY_UNLOCK=1 bash scripts/box.sh $CMD)";;
      *) err "TRUST: the trust check did not run (it needs scripts/factory.py and Python 3.9+): nothing here is approved to run";;
    esac
  fi;;
esac
NAME="$(cfg box)"
if [ "$CMD" != gc ] && [ "$CMD" != ps ]; then
  [ -n "$NAME" ] || err 'no "box" in .factory.json (e.g. "box": "node"); without it the gate runs on this machine'
  case "$NAME" in *[!A-Za-z0-9._-]*|'') err "bad box name '$NAME'";; esac
  DF="scripts/box/$NAME.Dockerfile"; [ -f "$DF" ] || err "$DF not found (the kit ships node and python; copy one for another stack)"
else
  [ -n "$NAME" ] || NAME="node"
  DF="scripts/box/$NAME.Dockerfile"
fi
command -v docker >/dev/null 2>&1 || err "docker not found (install Docker Desktop, or Docker Engine on Linux: https://docs.docker.com/engine/install/)"
TIMEOUT_BIN=""   # a coreutils timeout (macOS: gtimeout from Homebrew), never Windows' own timeout.exe
for t in /usr/bin/timeout timeout gtimeout; do
  command -v "$t" >/dev/null 2>&1 && case "$("$t" --version 2>/dev/null </dev/null)" in *GNU*|*uutils*) TIMEOUT_BIN="$t"; break;; esac
done
WAIT_S="${BOX_START_WAIT:-$(cfg box_start_wait)}"; case "$WAIT_S" in ''|*[!0-9]*) WAIT_S=120;; esac   # 0: only look, start nothing (doctor)
DERR=""   # what `docker info` said when it failed
docker_up() {
  local tmo=(); [ -n "$TIMEOUT_BIN" ] && tmo=("$TIMEOUT_BIN" --foreground "$([ "$WAIT_S" = 0 ] && echo 8 || echo 15)s")
  DERR="$(${tmo[@]+"${tmo[@]}"} docker info 2>&1 >/dev/null)"
}
start_docker() {  # Docker Desktop doesn't come back by itself after a reboot or sleep: start it and wait (box_start_wait, default 120 s)
  local exe="" app="" w="$WAIT_S" t=0 p
  [ "$w" = 0 ] || [ "$(cfg box_autostart)" = false ] && return 1
  for p in "${ProgramW6432:-C:/Program Files}/Docker/Docker/Docker Desktop.exe" "${ProgramFiles:-C:/Program Files}/Docker/Docker/Docker Desktop.exe" \
           "${LOCALAPPDATA:-}/Programs/Docker/Docker/Docker Desktop.exe"; do
    p="$(command -v cygpath >/dev/null 2>&1 && cygpath -u "$p" 2>/dev/null || printf '%s' "$p")"; [ -f "$p" ] && { exe="$p"; break; }
  done
  [ -d "/Applications/Docker.app" ] && app=1
  if [ -n "$exe" ]; then (cd / && "$exe" >/dev/null 2>&1 &)
  elif [ -n "$app" ]; then open -ga Docker >/dev/null 2>&1
  elif command -v systemctl >/dev/null 2>&1; then   # Linux: Docker Desktop, rootless Docker, then the system service where this user may start it without a password
    systemctl --user start docker-desktop >/dev/null 2>&1 || systemctl --user start docker >/dev/null 2>&1 \
      || systemctl --no-ask-password start docker >/dev/null 2>&1 </dev/null || return 1
  else return 1; fi
  echo "box: Docker was not running; started it, waiting up to ${w}s" >&2
  while [ "$t" -lt "$w" ]; do docker_up && { echo "box: Docker is up after ${t}s" >&2; return 0; }; sleep 3; t=$((t + 3)); done
  return 1
}
ensure_docker() {
  [ "${DOCKER_VERIFIED:-0}" = 1 ] && return 0
  if ! docker_up; then
    grep -qi 'paused' <<< "$DERR" && err "Docker Desktop is paused: click Resume in Docker Desktop"
    grep -qi 'permission denied' <<< "$DERR" && err "Docker is running, but this user may not use it: \`sudo usermod -aG docker \$USER\`, then sign out and in again (or set up rootless Docker)"
    start_docker || case "$(uname -s)" in
      Linux) err "Docker is not running and could not be started: \`sudo systemctl enable --now docker\` (Docker Engine), or start Docker Desktop";;
      *) err "Docker is not running and could not be started (start Docker Desktop; turn on 'Start Docker Desktop when you sign in')";;
    esac
  fi
  DOCKER_VERIFIED=1
}
IMG_H="$(tr -d '\r' < "$DF" | sha256_hex)" && SLUG_H="$(printf '%s' "$ROOT" | sha256_hex)" || err "no SHA-256 tool (sha256sum, shasum or Python 3.9+)"
PROJ="$(basename "$ROOT" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-24 | sed -E 's/-+$//')"
[ -n "$PROJ" ] || PROJ="repo"
SLUG="${SLUG_H:0:12}"; SH6="${SLUG_H:0:6}"
IMG="mandos-box:$PROJ-$NAME-${IMG_H:0:8}"
VW_NEW="mandos-$PROJ-work-$SH6"; VC_NEW="mandos-$PROJ-cache-$SH6"
VW_OLD="factory-work-$SLUG"; VC_OLD="factory-cache-$SLUG"
VW="$VW_NEW"; VC="$VC_NEW"; VOLS_RESOLVED=0
BTASK="$(printf '%s' "${BOX_TASK:-}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-20 | sed -E 's/-+$//')"
BSTEP="$(printf '%s' "${BOX_STEP:-}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-16 | sed -E 's/-+$//')"
BTASK_TEL="$(printf '%s' "${BOX_TASK:-}" | tr -cd 'A-Za-z0-9._-' | cut -c1-40)"
box_cname() { printf 'mandos-%s%s-%s-%s' "$PROJ" "${BTASK:+-$BTASK}" "$1" "${2:-$$}"; }
BOX_LABELS=(--label "factory.root=$ROOT" --label "mandos.project=$PROJ" --label "mandos.box=$NAME")
[ -n "$BTASK_TEL" ] && BOX_LABELS+=(--label "mandos.task=$BTASK_TEL")
resolve_vols() {  # keep existing factory-work/cache volumes warm when present; new checkouts (and after `box.sh rm`) get mandos-<proj>-*
  [ "$VOLS_RESOLVED" = 1 ] && return 0
  if ! docker volume inspect "$VW_NEW" >/dev/null 2>&1 && docker volume inspect "$VW_OLD" >/dev/null 2>&1; then VW="$VW_OLD"; fi
  if ! docker volume inspect "$VC_NEW" >/dev/null 2>&1 && docker volume inspect "$VC_OLD" >/dev/null 2>&1; then VC="$VC_OLD"; fi
  VOLS_RESOLVED=1
}
MEM="$(cfg box_memory)"; MEM="${MEM:-6g}"; CPUS="$(cfg box_cpus)"
TMO="$(cfg box_timeout_min)"; case "$TMO" in ''|*[!0-9]*) TMO=20;; esac
HARDEN=(--read-only --cap-drop ALL --security-opt no-new-privileges --pids-limit 2048 --memory "$MEM" --tmpfs /tmp:exec,mode=1777)
[ -n "$CPUS" ] && HARDEN+=(--cpus "$CPUS")
DEP_RE='(^|/)(package\.json|pnpm-lock\.yaml|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|bun\.lockb?|requirements[^/]*\.txt|pyproject\.toml|poetry\.lock|uv\.lock|Pipfile(\.lock)?|Cargo\.(toml|lock)|go\.(mod|sum)|pubspec\.(yaml|lock)|Gemfile(\.lock)?|composer\.(json|lock)|[^/]+\.csproj|packages\.lock\.json|build\.gradle(\.kts)?|gradle\.lockfile|pom\.xml|\.npmrc|\.pnpmfile\.cjs|pnpm-workspace\.yaml|\.yarnrc(\.yml)?|bunfig\.toml|pip\.conf|setup\.(py|cfg))$'
DEP_IGN=(); while IFS= read -r _ig; do [ -n "$_ig" ] && DEP_IGN+=("$_ig"); done <<< "$(cfg_list box_deps_ignore)"
dep_ignored() {
  local f="$1" g
  for g in ${DEP_IGN[@]+"${DEP_IGN[@]}"}; do
    [ "$f" = "$g" ] && return 0
    # shellcheck disable=SC2254
    case "$f" in $g|*/$g) return 0;; esac
  done
  return 1
}

inspect_img() {  # one docker call: confirms daemon + image exist and reads factory.uid + HOME
  local out l
  out="$(docker image inspect --format '{{printf "FACTORY_UID=%s\n" (index .Config.Labels "factory.uid")}}{{range .Config.Env}}{{println .}}{{end}}' "$IMG" 2>/dev/null)" || return 1
  DOCKER_VERIFIED=1; UID_IN=""; HOME_IN=""
  while IFS= read -r l; do
    l="${l%$'\r'}"
    case "$l" in
      FACTORY_UID=*) UID_IN="${l#FACTORY_UID=}" ;;
      HOME=*) [ -z "$HOME_IN" ] && HOME_IN="${l#HOME=}" ;;
    esac
  done <<< "$out"
  case "$UID_IN" in ''|*[!0-9]*) UID_IN=1000;; esac
  HOME_IN="${HOME_IN:-/home/box}"
  return 0
}
ensure_image() {
  inspect_img && return 0
  ensure_docker
  inspect_img && return 0
  echo "box: building $IMG from $DF (once per Dockerfile change)" >&2
  docker build --label "mandos.project=$PROJ" --label "mandos.box=$NAME" --label "factory.root=$ROOT" -f "$DF" -t "$IMG" scripts/box >&2 || err "image build failed ($DF)"
  local _oldi
  while IFS= read -r _oldi; do
    _oldi="${_oldi%$'\r'}"
    [ -n "$_oldi" ] && [ "$_oldi" != "$IMG" ] && docker image rm "$_oldi" >/dev/null 2>&1 || true
  done < <(docker image ls --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -E "^(mandos-box:${PROJ}-${NAME}-|factory-box:${PROJ}-)" || true)
  docker image prune -f --filter "label=mandos.project=$PROJ" >/dev/null 2>&1 || true
  inspect_img || { UID_IN=1000; HOME_IN=/home/box; }
}
mark_vol_used() {  # record last-used epoch for this checkout's volumes in ${FACTORY_LOCK_DIR:-~/.factory}/box-used.tsv
  local d="${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}" f t now
  [ -d "$d" ] || { mkdir -p "$d" 2>/dev/null && chmod 700 "$d" 2>/dev/null; } || return 0
  f="$d/box-used.tsv"; now="$(date +%s 2>/dev/null)" || return 0
  t="$d/.box-used.$$"
  { [ -f "$f" ] && awk -F'\t' -v w="$VW" -v c="$VC" '$1 != w && $1 != c' "$f" 2>/dev/null
    printf '%s\t%s\t%s\n%s\t%s\t%s\n' "$VW" "$now" "$ROOT" "$VC" "$now" "$ROOT"
  } > "$t" 2>/dev/null && mv -f "$t" "$f" 2>/dev/null || rm -f "$t" 2>/dev/null
  return 0
}
setup() {
  [ "${BOX_SETUP_DONE:-0}" = 1 ] && return 0
  ensure_image
  resolve_vols
  if ! docker volume inspect "$VW" "$VC" >/dev/null 2>&1; then
    local v kind sfx
    for v in "$VW" "$VC"; do
      docker volume inspect "$v" >/dev/null 2>&1 && continue
      kind=work; sfx="w-$$"; [ "$v" = "$VC" ] && { kind=cache; sfx="c-$$"; }
      docker volume create --label "factory.root=$ROOT" --label "mandos.project=$PROJ" --label "mandos.kind=$kind" "$v" >/dev/null || err "cannot create volume $v"
      # The box runs as uid $UID_IN: hand it the new volume. One root command inside a container; nothing runs on this machine.
      docker run --rm --name "$(box_cname init "$sfx")" "${BOX_LABELS[@]}" --label "mandos.step=init" -u 0 --network none -v "$v:/v" "$IMG" chown "$UID_IN:$UID_IN" /v >/dev/null 2>&1 || err "cannot initialise volume $v"
    done
  fi
  mark_vol_used
  BOX_SETUP_DONE=1
}
files() {  # NUL-separated: what git would stage, plus box_copy_in. ALONE (a remote probe): the probe's own files only.
  local p
  if [ -n "${ALONE:-}" ]; then for p in ${EXTRA_FILES:-}; do [ -f "$p" ] && printf '%s\0' "$p"; done; return 0; fi
  git ls-files -z --cached --others --exclude-standard
  while IFS= read -r p; do [ -n "$p" ] && [ -e "$p" ] && printf '%s\0' "$p"; done <<< "$(cfg_list box_copy_in)"
  for p in ${EXTRA_FILES:-}; do [ -f "$p" ] && printf '%s\0' "$p"; done   # probe: its files live in the ignored .tasks/
  return 0
}
EXTRA_ENV=()
# The dependency set, as "<git blob id> <path>" lines: manifests, lockfiles and the package managers' own config files.
dep_lines() {  # of the working tree (batched: one git hash-object call for all matching files)
  local list=() f
  while IFS= read -r f; do
    f="${f%$'\r'}"; [ -n "$f" ] && [ -f "$f" ] && ! dep_ignored "$f" && list+=("$f")
  done < <(files | tr '\0' '\n' | grep -E "$DEP_RE" | LC_ALL=C sort -u)
  [ ${#list[@]} -gt 0 ] || return 0
  paste -d' ' <(printf '%s\n' "${list[@]}" | git hash-object --stdin-paths 2>/dev/null | tr -d '\r') <(printf '%s\n' "${list[@]}")
}
head_lines() {  # of the last commit (git ls-tree already prints blob hashes; box_copy_in files count as they are)
  local h f extra=()
  {
    while IFS=$'\t' read -r h f; do
      f="${f%$'\r'}"; [ -n "$f" ] && ! dep_ignored "$f" && printf '%s %s\n' "$h" "$f"
    done < <(git -c core.quotePath=false ls-tree -r HEAD 2>/dev/null | DEP_RE="$DEP_RE" awk -F'\t' '$2 ~ ENVIRON["DEP_RE"] { split($1, a, " "); print a[3] "\t" $2 }')
    while IFS= read -r f; do
      f="${f%$'\r'}"; [ -n "$f" ] && [ -f "$f" ] && ! dep_ignored "$f" && ! git ls-files --error-unmatch -- "$f" >/dev/null 2>&1 && extra+=("$f")
    done < <(cfg_list box_copy_in | grep -E "$DEP_RE" || true)
    if [ ${#extra[@]} -gt 0 ]; then
      paste -d' ' <(printf '%s\n' "${extra[@]}" | git hash-object --stdin-paths 2>/dev/null | tr -d '\r') <(printf '%s\n' "${extra[@]}")
    fi
  } | LC_ALL=C sort -u -k2
}
deps_hash() { dep_lines | sha256_hex | cut -c1-16; }
head_hash() { head_lines | sha256_hex | cut -c1-16; }
# The leader's install records the set it installed in .tasks/.deps-ok, signed with the gate's key (outside the repository).
deps_key() { tr -d '\r\n' < "${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}/gate.key" 2>/dev/null; }
deps_mac() { local k; k="$(deps_key)"; [ -n "$k" ] && printf 'deps %s' "$1" | hmac_hex "$k"; }   # fails, printing nothing, without a key
deps_ok() { local m; m="$(deps_mac "$1")" && [ ${#m} -eq 64 ] && [ "$(tr -d '\r\n' < .tasks/.deps-ok 2>/dev/null)" = "$1 $m" ]; }
deps_mark() {
  local m; mkdir -p .tasks 2>/dev/null
  make_key && m="$(deps_mac "$1")" && [ ${#m} -eq 64 ] || { echo "BOX=ERROR the install can't be recorded as approved: no writable folder for the key (${FACTORY_LOCK_DIR:-${HOME:-.}/.factory})"; return 3; }
  printf '%s %s\n' "$1" "$m" > .tasks/.deps-ok
}
deps_tree() {  # a git tree: the last commit (nothing, before the first one) with the working dependency files laid over it
  local idx deps gone f rc
  deps="$(dep_lines | sed -E 's/^[0-9a-f]+ //')"
  gone="$(git -c core.quotePath=false ls-tree -r --name-only HEAD 2>/dev/null | grep -E "$DEP_RE" | while IFS= read -r f; do [ -f "$f" ] || dep_ignored "$f" || printf '%s\n' "$f"; done)"
  idx="$(git rev-parse --git-dir)/box-deps-index.$$"; rm -f "$idx"   # inside .git: a path git reads the same way on every system
  ( export GIT_INDEX_FILE="$idx"
    if git rev-parse -q --verify HEAD >/dev/null 2>&1; then git read-tree HEAD || exit 1; fi
    while IFS= read -r f; do [ -z "$f" ] || git update-index --force-remove -- "$f" || exit 1; done <<< "$gone"
    while IFS= read -r f; do [ -z "$f" ] || git update-index --add -- "$f" 2>/dev/null || exit 1; done <<< "$deps"
    git write-tree ); rc=$?
  rm -f "$idx"; return $rc
}
TARFLAGS_READY=0; TARFLAGS=()
tar_flags() { [ "$TARFLAGS_READY" = 1 ] && return 0; tar --version 2>/dev/null | grep -q 'GNU tar' && TARFLAGS=(--ignore-failed-read); TARFLAGS_READY=1; }
tree_tar() {  # what goes into the box: the gate's tree (BOX_TREE), the last commit (TREE=head), or the working files; plus box_copy_in
  local args=() p f src=HEAD
  if [ "${TREE:-}" != head ]; then
    [ -n "${ALONE:-}" ] && { tar_flags; files | tar --null -T - -cf - ${TARFLAGS[@]+"${TARFLAGS[@]}"} 2>/dev/null; return 0; }   # its own files only
    case "${BOX_TREE:-}" in
      [0-9a-f]*) [ ${#BOX_TREE} -ge 40 ] && git cat-file -e "$BOX_TREE^{tree}" 2>/dev/null && src="$BOX_TREE" \
                   || { tar_flags; files | tar --null -T - -cf - ${TARFLAGS[@]+"${TARFLAGS[@]}"} 2>/dev/null; return 0; } ;;
      *) tar_flags; files | tar --null -T - -cf - ${TARFLAGS[@]+"${TARFLAGS[@]}"} 2>/dev/null; return 0 ;;
    esac
  fi
  # DEPS_OVER: a dependency set that isn't committed yet. Its files are laid over the commit; nothing else of the working tree is.
  if [ "${TREE:-}" = head ] && { [ -n "${DEPS_OVER:-}" ] || ! git rev-parse -q --verify HEAD >/dev/null 2>&1; }; then
    src="$(deps_tree)"; [ -n "$src" ] || { echo "box: could not build the install tree" >&2; return 1; }
  fi
  while IFS= read -r p; do
    [ -n "$p" ] && [ -e "$p" ] || continue
    while IFS= read -r f; do args+=("--prefix=$(dirname "$f")/" "--add-file=$f"); done < <(find "$p" -type f 2>/dev/null)
  done <<< "$(cfg_list box_copy_in)"
  if [ "${TREE:-}" != head ]; then for p in ${EXTRA_FILES:-}; do [ -f "$p" ] && args+=("--prefix=$(dirname "$p")/" "--add-file=$p"); done; fi   # a probe's own files
  git archive --format=tar ${args[@]+"${args[@]}"} --prefix= "$src" 2>/dev/null
}
# Inside the box (POSIX sh): replace the synced tree (dependencies and .box stay), run the command, copy box_copy_out/box_sync_out to /out.
INNER='set -e; cd /work
rm -rf /work/.git 2>/dev/null || true
find /work -mindepth 1 \( -name node_modules -o -name .venv -o -name .box \) -prune -o ! -type d -exec rm -f {} + 2>/dev/null || true
# remove empty folders bottom-up in one pruned walk (never entering node_modules / .venv / .box)
find /work -mindepth 1 \( -name node_modules -o -name .venv -o -name .box \) -prune -o -type d -print 2>/dev/null | sort -r | xargs rmdir 2>/dev/null || true
tar -xf - 2>/dev/null || { echo "BOX=ERROR could not unpack the tree inside the box"; exit 3; }
mkdir -p /work/.box 2>/dev/null && date +%s > /work/.box/last_used 2>/dev/null || true
set +e; sh -c "$BOX_CMD"; rc=$?
# links are copied as links (and dropped on the other side), and a path that leads out of /work through one is skipped
if [ -n "$BOX_OUT" ] && [ -d /out ]; then for p in $BOX_OUT; do
  while [ "$p" != "${p%/}" ]; do p="${p%/}"; done
  [ -e "/work/$p" ] || continue
  case "$(readlink -f "/work/$p" 2>/dev/null)" in /work/?*) ;; *) echo "box: not copied out, it leads outside /work: $p" >&2; continue;; esac
  mkdir -p "/out/$(dirname "$p")"; rm -rf "/out/$p"; cp -rP "/work/$p" "/out/$p" 2>/dev/null
done; fi
exit $rc'
box_unstale() {  # box_unstale <lock> <pid it held, or empty>: move a dead lock aside first, so of two waiters only one takes
  # it, and put back a lock that turns out to be someone's new one (its pid differs from the dead one seen)
  local l="$1" s="$1.stale.$$"
  mv "$l" "$s" 2>/dev/null || return 0
  if [ "$(cat "$s/pid" 2>/dev/null)" = "$2" ]; then rm -rf "$s"; elif [ ! -e "$l" ] && mv "$s" "$l" 2>/dev/null; then :; else rm -rf "$s"; fi
}
box_lock() {  # one box run at a time per checkout (each one re-fills /work); a lock whose process is gone is taken over
  local l="$(git rev-parse --git-dir)/factory-box.lock" waited=0 pid pns myns nopid=0
  myns="$(uname -s 2>/dev/null || echo posix)"
  until mkdir "$l" 2>/dev/null; do
    pid="$(cat "$l/pid" 2>/dev/null)"
    if [ -n "$pid" ]; then
      nopid=0
      pns="$(cat "$l/os" 2>/dev/null)"
      if { [ -z "$pns" ] || [ "$pns" = "$myns" ]; } && ! kill -0 "$pid" 2>/dev/null; then box_unstale "$l" "$pid"; continue; fi
    else  # just made, its pid not written yet; still without one after 6s: its owner died in between
      nopid=$((nopid + 2)); if [ $nopid -gt 6 ]; then box_unstale "$l" ""; nopid=0; continue; fi
    fi
    [ $waited = 0 ] && echo "box: another box run in this checkout is using /work; waiting for it" >&2
    waited=$((waited + 2)); [ $waited -gt $((TMO * 60 + 120)) ] && err "another box run in this checkout did not finish (lock $l)"
    sleep 2
  done
  echo "$myns" > "$l/os" && echo "$$" > "$l/pid.$$" && mv -f "$l/pid.$$" "$l/pid"; BOX_LOCK="$l"; BOX_WAIT_S=$waited
}
on_exit() {  # one exit handler for everything a run set up: the box lock, a probe's services and network
  [ -n "${BOX_LOCK:-}" ] && rm -rf "$BOX_LOCK"
  if [ "${SVC_UP:-0}" = 1 ]; then
    for c in ${SVC_NAMES[@]+"${SVC_NAMES[@]}"}; do docker rm -f "$c" >/dev/null 2>&1; done
    docker network rm "$NETMODE" >/dev/null 2>&1
  fi
  return 0
}
trap on_exit EXIT
plain_path() {  # a repo-relative path without `./` steps, doubled slashes or a trailing slash (`dist/` as a link would be followed)
  local p="$1"
  while :; do case "$p" in ./*) p="${p#./}";; */) [ "$p" = / ] && break; p="${p%/}";; *//*) p="${p%%//*}/${p#*//}";; */./*) p="${p%%/./*}/${p#*/./}";; */.) p="${p%/.}";; *) break;; esac; done
  printf '%s' "$p"
}
sync_out_safe() {  # refuse symlinks, outside-repo paths, .git/.tasks, and all protected kit/config paths. `..` counts as a path step only: `a..b.js` is a name
  local p cur low; p="$(plain_path "$1")"
  case "$p" in *\\*) return 1;; esac   # a backslash is a path separator on Windows: `scripts\gate.sh` would pass for a plain name
  # matched in lower case: on NTFS and APFS `.GitHub/` and `Scripts/Gate.sh` are the protected folders too. `scripts` and
  # `docs` whole are refused as well: copying a folder back replaces everything in it, the protected files with it.
  low="$(printf '%s' "$p" | tr '[:upper:]' '[:lower:]')"
  case "$low" in
    ''|.|/*|[a-z]:*|..|../*|*/..|*/../*|.git|.git/*|*/.git|*/.git/*|.tasks|.tasks/*|.githooks|.githooks/*|.husky|.husky/*|.factory|.factory/*|.impeccable|.impeccable/*|.factory.json|*/.factory.json|.factory.local.json|.claude|.claude/*|.agents|.agents/*|.agent|.agent/*|.gemini|.gemini/*|.cursor|.cursor/*|.opencode|.opencode/*|.codex|.codex/*|.github|.github/*|.mcp.json|.vscode|.vscode/*|scripts|scripts/gate*|scripts/verify.cmd|scripts/box*|scripts/factory.py|scripts/hook.sh|scripts/adb.sh|scripts/device.sh|scripts/web.sh|scripts/launch-leader.sh|scripts/selftest.sh|claude.md|claude.local.md|*/claude.md|*/claude.local.md|agents.md|*/agents.md|gemini.md|*/gemini.md|.cursorrules|*/.cursorrules|review.md|.gitignore|.gitattributes|*/.gitattributes|*semgrep*|*gitleaks*|.pre-commit-config.yaml|osv-scanner.toml|docs|docs/specs|docs/specs/*|docs/decisions.md|docs/decisions-archive.md|docs/architecture.md|docs/kit-notes.md)
      return 1 ;;
  esac
  cur="$ROOT/$p"
  while [ "$cur" != "$ROOT" ] && [ "$cur" != "/" ] && [ "$cur" != "." ]; do
    [ -L "$cur" ] && return 1
    cur="$(dirname "$cur")"
  done
  return 0
}
runbox() {  # runbox <net|none|<docker network>> <label> <command>: sync the tree in, run, pass stdout/stderr through; returns the command's exit code
  setup
  BOX_WAIT_S=0; local bstart; bstart=$(date +%s)
  [ -n "${ALONE:-}" ] || [ -n "${BOX_LOCK:-}" ] || box_lock
  local net="$1" step="$2" tstep="$2" cn out=() netargs=(--network none) copy_out sync_list=() all_out sp left
  if [ "$2" = run ]; then step="${BSTEP:-run}"; tstep="${BSTEP:-manual}"; fi
  cn="$(box_cname "$step")"
  copy_out="$(cfg_list box_copy_out | tr '\n' ' ')"
  if [ "$2" = run ] && [ -n "${BOX_VERIFY_OUT:-}" ]; then   # `factory.py verify <name>`: the proof files it writes come back too
    case "$BOX_VERIFY_OUT" in .tasks/verify/.*|.tasks/verify/*[!A-Za-z0-9._-]*) err "bad BOX_VERIFY_OUT '$BOX_VERIFY_OUT'";; .tasks/verify/?*) copy_out="$copy_out $BOX_VERIFY_OUT";; *) err "bad BOX_VERIFY_OUT '$BOX_VERIFY_OUT'";; esac
  fi
  if [ "$2" = run ] && [ -z "${ALONE:-}" ]; then
    while IFS= read -r sp; do sp="$(plain_path "$sp")"; [ -n "$sp" ] && sync_list+=("$sp"); done <<< "$(cfg_list box_sync_out)"
  fi
  all_out="$copy_out${sync_list[*]:+ ${sync_list[*]}}"
  [ "$net" = net ] && netargs=()
  case "$net" in factory-probe-*|mandos-*-probe-*) netargs=(--network "$net");; esac
  # ALONE: an empty work folder that lives for this run only, instead of the repository's volumes, and nothing copied out
  local mounts=(-v "$VW:/work" -v "$VC:/cache") cache_env=(-e MYPY_CACHE_DIR=/cache/mypy -e RUFF_CACHE_DIR=/cache/ruff)
  if [ -n "${ALONE:-}" ]; then mounts=(--tmpfs "/work:exec,uid=$UID_IN,gid=$UID_IN,mode=0755"); all_out=""; sync_list=(); cache_env=(); fi
  [ -n "${ALONE_CACHE:-}" ] && { mounts+=(--tmpfs "/cache:exec,uid=$UID_IN,gid=$UID_IN,mode=0755"); cache_env=(); }
  # Outside folders the project reads (.factory.json "read_only_dirs", paths from `factory.py dirs`): mounted read-only at
  # /ro/<name>, named to the tests as $FACTORY_DIR_<NAME>. Not in an ALONE run (the dependency check needs none).
  local direnv=() kv n p
  if [ -z "${ALONE:-}" ] && grep -q '"read_only_dirs"' .factory.json 2>/dev/null; then
    while IFS= read -r kv; do
      kv="${kv%$'\r'}"; case "$kv" in FACTORY_DIR_*=*) ;; *) continue;; esac
      n="${kv%%=*}"; p="${kv#*=}"; case "$n" in *[!A-Z0-9_]*) continue;; esac
      [ -d "$p" ] || continue
      case "$p" in *,*) err "outside folder '$p' has a comma in its path, which docker --mount can't take: move or rename it";; esac
      n="$(printf '%s' "${n#FACTORY_DIR_}" | tr 'A-Z' 'a-z')"
      mounts+=(--mount "type=bind,source=$(hostpath "$p"),target=/ro/$n,readonly"); direnv+=(-e "FACTORY_DIR_$(printf '%s' "$n" | tr 'a-z' 'A-Z')=/ro/$n")
    done <<< "$(kitpy dirs --env 2>/dev/null)"
  fi
  # Copy-out folder: never a symlink, never outside the repo, private to you. The box runs as its own user ($UID_IN), so on
  # Linux a root helper container hands the folder to that user for the run and back to you afterwards (the same way the
  # volumes are set up); Docker Desktop on Windows and macOS maps ownership itself.
  local outdir=""
  if [ -n "${all_out// /}" ]; then
    { [ -L .tasks ] || [ -L .tasks/box-out ]; } && err ".tasks or .tasks/box-out is a symlink: refusing to mount it into the box"
    mkdir -p .tasks/box-out && chmod 0700 .tasks/box-out 2>/dev/null
    [ "$(cd .tasks/box-out && pwd -P)" = "$(cd "$ROOT" && pwd -P)/.tasks/box-out" ] || err ".tasks/box-out resolves outside this repo: refusing"
    outdir="$(hostpath "$ROOT/.tasks/box-out")"; out=(-v "$outdir:/out")
    [ "$(uname -s)" = Linux ] && docker run --rm --name "$(box_cname chown "in-$$")" "${BOX_LABELS[@]}" --label "mandos.step=chown" -u 0 --network none -v "$outdir:/out" "$IMG" chown -R -h "$UID_IN:$UID_IN" /out >/dev/null 2>&1
  fi
  local tmo=(); [ -n "$TIMEOUT_BIN" ] && tmo=("$TIMEOUT_BIN" --foreground "${TMO}m")
  tree_tar | ${tmo[@]+"${tmo[@]}"} docker run --rm -i --name "$cn" "${BOX_LABELS[@]}" --label "mandos.step=$step" "${HARDEN[@]}" ${netargs[@]+"${netargs[@]}"} \
      --tmpfs "$HOME_IN:exec,uid=$UID_IN,gid=$UID_IN,mode=0755" "${mounts[@]}" ${out[@]+"${out[@]}"} \
      -e BOX_CMD="$3" -e BOX_OUT="$all_out" -e GATE_BASE="${GATE_BASE:-}" -e TERM=dumb -e NO_COLOR=1 -e FORCE_COLOR=0 ${cache_env[@]+"${cache_env[@]}"} ${EXTRA_ENV[@]+"${EXTRA_ENV[@]}"} ${direnv[@]+"${direnv[@]}"} \
      -w /work "$IMG" sh -c "$INNER"
  local rc=${PIPESTATUS[1]}
  if [ -n "$outdir" ]; then
    # Hand the folder back (links are not followed), then treat what came out of the box as untrusted: no symlinks,
    # no device files or pipes, only plain files and folders stay.
    [ "$(uname -s)" = Linux ] && docker run --rm --name "$(box_cname chown "out-$$")" "${BOX_LABELS[@]}" --label "mandos.step=chown" -u 0 --network none -v "$outdir:/out" "$IMG" chown -R -h "$(id -u):$(id -g)" /out >/dev/null 2>&1
    # A folder the box left without write or search permission (mode 0555, 0000) would keep a link inside it out of
    # reach of the rm below, and out of sight of the check after it: every folder is opened up first.
    find .tasks/box-out -type d -exec chmod u+rwx {} \; 2>/dev/null   # one at a time: each folder is opened before find steps into it
    find .tasks/box-out -mindepth 1 \( -type l -o \( ! -type f ! -type d \) \) -exec rm -f {} + 2>/dev/null
    left="$(find .tasks/box-out -mindepth 1 \( -type l -o \( ! -type f ! -type d \) \) -print 2>&1 | head -5)"
    if [ -n "$left" ]; then   # still there, or a folder find could not read: nothing of this run's output is used
      echo "BOX=ERROR what came out of the box holds a link or a special file that could not be removed (or a folder that can't be read): $(printf '%s' "$left" | tr '\n' ' ')" >&2
      return 3
    fi
    if [ "$rc" -eq 0 ] && [ ${#sync_list[@]} -gt 0 ]; then
      for sp in "${sync_list[@]}"; do
        if ! sync_out_safe "$sp"; then echo "BOX=ERROR box_sync_out refuses protected or unsafe path '$sp'" >&2; return 3; fi
        [ -e ".tasks/box-out/$sp" ] || continue
        # what the box wrote is copied into the working tree: never an instruction file, a second repository root or git's own files
        left="$(find ".tasks/box-out/$sp" \( -iname CLAUDE.md -o -iname CLAUDE.local.md -o -iname AGENTS.md -o -iname GEMINI.md -o -iname .cursorrules -o -iname .factory.json -o -iname .gitattributes -o -iname .git -o -iname .agents -o -iname .agent -o -iname .gemini \) -print 2>&1 | head -3)"
        if [ -n "$left" ]; then echo "BOX=ERROR box_sync_out '$sp' holds a file the leader owns wherever it lies ($(printf '%s' "$left" | tr '\n' ' ')): not copied into the repository" >&2; return 3; fi
        mkdir -p "$(dirname "$sp")" && rm -rf "$sp" && cp -RP ".tasks/box-out/$sp" "$sp"   # -P: a link is never followed, should one ever get this far
      done
    fi
  fi
  local bsecs=$(( $(date +%s) - bstart ))
  [ -d .tasks ] && printf '{"ts":"%s","ev":"box","cmd":"%s","step":"%s","task":"%s","rc":%d,"secs":%d,"wait_s":%d,"sync_out":%d}\n' \
    "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$2" "$tstep" "$BTASK_TEL" "$rc" "$bsecs" "${BOX_WAIT_S:-0}" "${#sync_list[@]}" >> .tasks/telemetry.jsonl 2>/dev/null || true
  if [ "$rc" -eq 124 ]; then docker rm -f "$cn" >/dev/null 2>&1; echo "BOX=TIMEOUT after $TMO min (box_timeout_min in .factory.json)"; return 124; fi
  return "$rc"
}
install_cmd() {
  local ic; ic="$(cfg box_install)"; [ -n "$ic" ] && { printf '%s' "$ic"; return; }
  if [ -f pnpm-lock.yaml ]; then printf 'pnpm install --frozen-lockfile'
  elif [ -f package-lock.json ]; then printf 'npm ci --no-audit --no-fund'
  elif [ -f yarn.lock ]; then printf 'yarn install --frozen-lockfile'
  elif [ -f package.json ]; then printf 'npm install --no-audit --no-fund'
  elif [ -f requirements.txt ]; then printf 'python -m venv /work/.venv && pip install -r requirements.txt pip-audit'; [ -f requirements-dev.txt ] && printf ' -r requirements-dev.txt'
  elif [ -f pyproject.toml ]; then printf '%s' 'python -m venv /work/.venv && pip install pip-audit && { ! grep -qE "^\[(project|build-system|tool\.poetry)\]" pyproject.toml || pip install -e ".[dev]"; } && { ! python -c '\''import sys,tomllib; sys.exit(0 if "dev" in (tomllib.load(open("pyproject.toml","rb")).get("dependency-groups") or {}) else 1)'\'' 2>/dev/null || ! pip install --help 2>/dev/null | grep -q -- --group || pip install --group dev; }'
  else printf 'true'; fi
}
case "$CMD" in
  build) setup; echo "BOX=OK image=$IMG";;
  install)
    force=0; own=1
    case "${1:-}" in --force) force=1;; --head) own=0;; esac
    h="$(deps_hash)"; ic="$(install_cmd)"
    # An install runs with network, and it runs the packages' and the project's own install scripts. So every install takes
    # its files from the last commit, which went through the leader, never from a tree an agent just edited. A dependency
    # set that isn't committed is laid over that commit, alone: by the leader's own install, or by the gate once the leader
    # installed that same set.
    hh="$(head_hash)"
    if [ $own = 0 ] && [ "$h" != "$hh" ] && ! deps_ok "$h"; then
      echo "dependency files that differ from the last commit:"
      diff <(head_lines) <(dep_lines) | grep '^[<>]' | sed -E 's/^[<>] [0-9a-f]* //' | sort -u | head -10 | sed 's/^/  /'
      echo "BOX=DEPS the gate installs only what is committed. The leader reads this change, runs \`bash scripts/box.sh install\`, then the gate again."
      exit 4
    fi
    export TREE=head; [ "$h" = "$hh" ] || export DEPS_OVER=1
    case "$h" in ????????????????) ;; *) err "the dependency files can't be hashed (no SHA-256 tool: sha256sum, shasum or Python 3.9+)";; esac
    mac="$(deps_mac "$h")" && [ ${#mac} -eq 64 ] || mac="unsigned-$(date +%s)$$"   # no key yet: never "unchanged"
    sig="$h $mac"
    # Fast path: when not --force, check the HMAC-signed /work/.box/deps.sha read-only without wiping /work or streaming a tarball.
    if [ $force = 0 ]; then
      setup
      istart=$(date +%s); BOX_WAIT_S=0; box_lock
      cur_sig="$(docker run --rm --name "$(box_cname deps "$$")" "${BOX_LABELS[@]}" --label "mandos.step=install" "${HARDEN[@]}" --network none -v "$VW:/work:ro" "$IMG" cat /work/.box/deps.sha 2>/dev/null | tr -d '\r\n' || true)"
      if [ "$cur_sig" = "$sig" ]; then
        echo "box: dependencies unchanged ($h)"
        isecs=$(( $(date +%s) - istart ))
        [ -d .tasks ] && printf '{"ts":"%s","ev":"box","cmd":"install","step":"install","task":"%s","rc":0,"secs":%d,"wait_s":%d,"sync_out":0}\n' \
          "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$BTASK_TEL" "$isecs" "${BOX_WAIT_S:-0}" >> .tasks/telemetry.jsonl 2>/dev/null || true
        rc=0; [ $own = 1 ] && { deps_mark "$h" || rc=$?; }
        exit $rc
      fi
    fi
    EXTRA_ENV+=(-e BOX_INSTALL_CMD="$ic")   # passed as a value: quotes or $ in "box_install" reach only the shell that runs it
    runbox net install "H=\$(cat /work/.box/deps.sha 2>/dev/null || true); if [ \"\$H\" = \"$sig\" ] && [ $force = 0 ]; then echo \"box: dependencies unchanged ($h)\"; exit 0; fi
printf 'box: installing: %s\\n' \"\$BOX_INSTALL_CMD\"
# an offline run (an agent's) may have written into the packages or the cache: an install with network starts from neither
find /work -mindepth 1 \\( -name node_modules -o -name .venv \\) -prune -exec rm -rf {} + 2>/dev/null; find /cache -mindepth 1 -maxdepth 1 -exec rm -rf {} + 2>/dev/null
set +e; sh -c \"\$BOX_INSTALL_CMD\"; _irc=\$?; set -e
# drop raw download tarballs/wheels once unpacked into /work (keeping /cache/corepack, /cache/mypy, /cache/ruff for offline runs)
rm -rf /cache/pnpm-store /cache/.pnpm-store /cache/npm /cache/pip /cache/yarn /cache/.yarn 2>/dev/null || true
[ \$_irc -eq 0 ] && mkdir -p /work/.box && printf '%s' \"$sig\" > /work/.box/deps.sha
exit \$_irc"
    rc=$?; if [ $rc -eq 0 ] && [ $own = 1 ]; then deps_mark "$h" || rc=$?; fi
    exit $rc;;
  net)   [ -n "${1:-}" ] || err 'usage: box.sh net "<cmd>"'; runbox net net "$1";;
  audit) [ -n "${1:-}" ] || err 'usage: box.sh audit "<cmd>"'
    EXTRA_FILES="$(dep_lines | sed -E 's/^[0-9a-f]+ //' | tr '\n' ' ')"; ALONE=1; ALONE_CACHE=1
    runbox net audit "$1";;
  run)   [ -n "${1:-}" ] || err 'usage: box.sh run "<cmd>"'; runbox none run "$1";;
  probe) # the live security probe: a target API (box | services | remote) and a probe script sent against it
    P="${1:-}"
    case "$P" in .tasks/probe/*.mjs|.tasks/probe/*.js|.tasks/probe/*.py) ;; *) err 'usage: box.sh probe .tasks/probe/<name>.mjs|.js|.py';; esac
    case "$P" in *[!A-Za-z0-9._/-]*|*..*) err "bad probe path '$P'";; esac
    [ -f "$P" ] || err "$P not found"
    MODE="$(cfg probe_mode)"; MODE="${MODE:-box}"
    URL="$(cfg probe_url)"; START="$(cfg probe_start)"; SETUP="$(cfg probe_setup)"
    MAXREQ="$(cfg probe_max_requests)"; case "$MAXREQ" in ''|*[!0-9]*) MAXREQ=300;; esac
    case "$P" in *.py) RUNNER=python3;; *) RUNNER=node;; esac
    host_of() { printf '%s' "$1" | sed -E 's#^[A-Za-z]+://##; s#[/:].*$##; s#\.+$##' | tr '[:upper:]' '[:lower:]'; }   # `prod.example.com.` is prod.example.com
    HOSTP="$(host_of "$URL")"
    WAIT=""; LISTEN=""; NETMODE=none; SVC_NAMES=()
    case "$MODE" in
      box|services)
        [ -n "$START" ] || err "no \"probe_start\" in .factory.json: the command that starts the API (e.g. \"pnpm --filter api start\")"
        URL="${URL:-http://127.0.0.1:3000}"
        printf '%s' "$URL" | grep -qE '^http://(127\.0\.0\.1|localhost)(:[0-9]{2,5})?(/[A-Za-z0-9._/-]*)?$' \
          || err "probe_url must be http://127.0.0.1:<port> or http://localhost:<port> in mode $MODE (got '$URL')"
        LISTEN="$(printf '%s' "$URL" | sed -E 's#^http://##; s#/.*$##')"; case "$LISTEN" in *:*) ;; *) LISTEN="$LISTEN:80";; esac ;;
      remote)
        [ -z "$START" ] || err "remote mode probes a deployed API: remove \"probe_start\" (nothing starts here)"
        printf '%s' "$URL" | grep -qE '^https?://[A-Za-z0-9.-]+(:[0-9]{2,5})?(/[A-Za-z0-9._/-]*)?$' \
          || err "probe_url must be one http(s) URL of your dev or staging deployment (got '$URL')"
        case "$HOSTP" in localhost|127.*|0.0.0.0|::1|host.docker.internal) err "remote mode is for a deployed dev/staging API; use probe_mode box or services for a local one";; esac
        [ -n "$(cfg_list probe_prod_urls)" ] || err 'remote mode needs "probe_prod_urls": your production URLs, so the probe can refuse them'
        while IFS= read -r pu; do
          [ -n "$pu" ] && [ "$(host_of "$pu")" = "$HOSTP" ] && err "probe_url $HOSTP is listed in probe_prod_urls: production is never probed"
        done <<< "$(cfg_list probe_prod_urls)"
        # a remote run reaches a real deployment: the human approves this script against this address, once per version of
        # either. The script is all that runs: the box starts it ALONE, with no repository, no packages and no other probe
        # file to import, so nothing that changed after the approval can be loaded.
        [ -z "$SETUP" ] || err "remote mode runs the approved probe script alone: remove \"probe_setup\" (it would run unapproved commands with network access)"
        [ -n "$(deps_key)" ] || err "no gate key yet: run \`python scripts/factory.py probe-approve $P\` (it makes one)"
        WANT="$( { printf 'probe\n'; tr -d '\r' < "$P"; printf '\n%s' "$URL"; } | hmac_hex "$(deps_key)")" && [ ${#WANT} -eq 64 ] || err "no SHA-256 tool (sha256sum, shasum or Python 3.9+)"
        [ "$(tr -d '\r\n' < .tasks/probe/.approved 2>/dev/null)" = "$WANT" ] \
          || err "this remote probe is not approved yet: run \`python scripts/factory.py probe-approve $P\` (one yes/no prompt for the human), then run it again"
        NETMODE=net; ALONE=1 ;;
      *) err "probe_mode must be box, services or remote (got '$MODE')" ;;
    esac
    for f in .tasks .tasks/probe "$P" .tasks/probe/.wait.mjs .tasks/probe/.wait.py .tasks/probe/.guard.mjs .tasks/probe/sitecustomize.py; do
      [ -L "$f" ] && err "$f is a symlink: refusing to run a probe through it"
    done
    # Helper files the probe runs with: a wait-for-port helper, and (remote) a guard that lets the script reach one host only.
    D=.tasks/probe; mkdir -p "$D"
    cat > "$D/.wait.mjs" <<'JS'
import net from "node:net";
const [h, p] = process.argv[2].split(":"); const t = Date.now();
(function go() { const s = net.connect(+p, h, () => { s.end(); process.exit(0); }); s.on("error", () => { if (Date.now() - t > 90000) process.exit(1); setTimeout(go, 1000); }); })();
JS
    cat > "$D/.wait.py" <<'PY'
import socket, sys, time
h, p = sys.argv[1].split(":"); t = time.time()
while True:
    try:
        socket.create_connection((h, int(p)), 2).close(); sys.exit(0)
    except OSError:
        if time.time() - t > 90: sys.exit(1)
        time.sleep(1)
PY
    cat > "$D/.guard.mjs" <<'JS'
// Remote probe guard: the script may reach the approved host only, and at most PROBE_MAX_REQUESTS times. A guard against
// mistakes in a probe script, not a sandbox.
import dns from "node:dns"; import http from "node:http"; import https from "node:https"; import { syncBuiltinESMExports } from "node:module";
const A = (process.env.PROBE_ALLOW_HOST || "").toLowerCase(), MAX = Number(process.env.PROBE_MAX_REQUESTS || 300); let n = 0;
const bad = (h) => new Error(`refused by probe guard: ${h} is not the approved host ${A}`);
function check(h) { h = String(h || "").toLowerCase().replace(/^\[|\]$/g, ""); if (h !== A) throw bad(h); if (++n > MAX) throw new Error(`refused by probe guard: more than ${MAX} requests`); }
const f = globalThis.fetch;
globalThis.fetch = (input, init) => { check(new URL(typeof input === "string" || input instanceof URL ? input : input.url).hostname); return f(input, init); };
for (const m of [http, https]) for (const k of ["request", "get"]) {
  const o = m[k];
  m[k] = function (a, ...r) { check(typeof a === "string" || a instanceof URL ? new URL(a).hostname : String((a && (a.hostname || a.host)) || "").split(":")[0]); return o.call(this, a, ...r); };
}
const lk = dns.lookup;
dns.lookup = function (h, ...r) { if (String(h).toLowerCase() !== A) { const cb = r[r.length - 1]; if (typeof cb === "function") return process.nextTick(cb, bad(h)); throw bad(h); } return lk.call(this, h, ...r); };
syncBuiltinESMExports();  // `import { get } from "node:https"` sees the guarded versions too
JS
    cat > "$D/sitecustomize.py" <<'PY'
# Remote probe guard (Python): only the approved host, at most PROBE_MAX_REQUESTS lookups. A guard against mistakes, not a sandbox.
import os, socket
_A = os.environ.get("PROBE_ALLOW_HOST", "").lower(); _M = int(os.environ.get("PROBE_MAX_REQUESTS", "300")); _n = [0]; _g = socket.getaddrinfo
def _guard(host, *a, **k):
    h = str(host or "").lower().strip("[]")
    if h != _A: raise OSError(f"refused by probe guard: {h} is not the approved host {_A}")
    _n[0] += 1
    if _n[0] > _M: raise OSError(f"refused by probe guard: more than {_M} requests")
    return _g(host, *a, **k)
socket.getaddrinfo = _guard
PY
    EXTRA_FILES="$P $D/.wait.mjs $D/.wait.py"
    EXTRA_ENV=(-e PROBE_URL="$URL" -e PROBE_SCRIPT="$P" -e PROBE_RUNNER="$RUNNER" -e PROBE_START="$START" -e PROBE_SETUP="$SETUP" -e PROBE_MAX_REQUESTS="$MAXREQ")
    if [ "$MODE" = remote ]; then
      EXTRA_FILES="$EXTRA_FILES $D/.guard.mjs $D/sitecustomize.py"
      EXTRA_ENV+=(-e PROBE_ALLOW_HOST="$HOSTP" -e NODE_OPTIONS="--import=file:///work/$D/.guard.mjs" -e PYTHONPATH="/work/$D")
    fi
    for v in $(cfg_list probe_env); do   # test credentials by name only: the value comes from this machine's environment
      case "$v" in *[!A-Za-z0-9_]*) err "probe_env names must be environment variable names (got '$v')";; esac
      EXTRA_ENV+=(-e "$v")
    done
    if [ -z "$BTASK" ]; then
      _pn="$(basename "${P%.*}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-20 | sed -E 's/-+$//')"
      [ -n "$_pn" ] && { BTASK="$_pn"; BTASK_TEL="$_pn"; BOX_LABELS+=(--label "mandos.task=$BTASK_TEL"); }
    fi
    if [ "$MODE" = services ]; then
      ensure_docker
      [ -n "$(cfg_list probe_services)" ] || err 'probe_mode services needs "probe_services": ["db:5432=postgres:16-alpine POSTGRES_PASSWORD=test", ...]'
      NETMODE="mandos-$PROJ-probe-$$"
      docker network create --internal --label "factory.root=$ROOT" --label "mandos.project=$PROJ" "$NETMODE" >/dev/null || err "cannot create the probe network"
      SVC_UP=1   # on_exit removes the services and the network
      while IFS= read -r s; do
        [ -n "$s" ] || continue
        left="${s%% *}"; rest=""; [ "$left" != "$s" ] && rest="${s#* }"
        ap="${left%%=*}"; img="${left#*=}"; alias="${ap%%:*}"; port=""; [ "$ap" != "$alias" ] && port="${ap#*:}"
        printf '%s' "$alias" | grep -qE '^[a-z][a-z0-9-]{0,30}$' || err "probe_services: bad name '$alias' (want <name>[:<port>]=<image> [KEY=VAL ...] [-- <cmd>])"
        printf '%s' "$img" | grep -qE '^[A-Za-z0-9._/:@-]+$' || err "probe_services: bad image '$img'"
        case "$port" in ''|*[!0-9]*) [ -z "$port" ] || err "probe_services: bad port '$port'";; esac
        envs=(); svcmd=()
        set -f; envpart="${rest%% -- *}"; [ "$envpart" = "$rest" ] || svcmd=(${rest#* -- })
        case "$rest" in "-- "*) envpart=""; svcmd=(${rest#-- });; esac; set +f
        for kv in $envpart; do printf '%s' "$kv" | grep -qE '^[A-Za-z_][A-Za-z0-9_]*=' || err "probe_services: '$kv' is not KEY=VALUE"; envs+=(-e "$kv"); done
        cname="$NETMODE-$alias"; SVC_NAMES+=("$cname")
        docker run -d --rm --name "$cname" "${BOX_LABELS[@]}" --label "mandos.step=probe-service" --network "$NETMODE" --network-alias "$alias" --security-opt no-new-privileges \
          --memory 1g --pids-limit 512 ${envs[@]+"${envs[@]}"} "$img" ${svcmd[@]+"${svcmd[@]}"} >/dev/null || err "service '$alias' ($img) did not start"
        [ -n "$port" ] && WAIT="$WAIT $alias:$port"
      done <<< "$(cfg_list probe_services)"
    fi
    EXTRA_ENV+=(-e PROBE_WAIT="${WAIT# }" -e PROBE_LISTEN="$LISTEN")
    runbox "$NETMODE" probe 'wait_port() { if [ "$PROBE_RUNNER" = node ]; then node .tasks/probe/.wait.mjs "$1"; else python3 .tasks/probe/.wait.py "$1"; fi; }
for hp in $PROBE_WAIT; do
  wait_port "$hp" || { echo "BOX=ERROR service $hp did not answer within 90 s"; exit 3; }
done
if [ -n "$PROBE_SETUP" ]; then sh -c "$PROBE_SETUP" > "$HOME/probe-setup.log" 2>&1 || { echo "BOX=ERROR probe_setup failed:"; tail -n 30 "$HOME/probe-setup.log"; exit 3; }; fi
SP=""; if [ -n "$PROBE_START" ]; then sh -c "$PROBE_START" > "$HOME/probe-server.log" 2>&1 & SP=$!
  # the API needs a moment to come up: the script starts once the address in probe_url accepts a connection
  wait_port "$PROBE_LISTEN" || { echo "BOX=ERROR probe_start did not open $PROBE_LISTEN within 90 s; its log:"; tail -n 30 "$HOME/probe-server.log"; kill "$SP" 2>/dev/null; exit 3; }
fi
"$PROBE_RUNNER" "$PROBE_SCRIPT"; rc=$?
[ -n "$SP" ] && kill "$SP" 2>/dev/null
if [ "$rc" -ne 0 ] && [ -n "$SP" ]; then echo "----- server log (last 30 lines) -----"; tail -n 30 "$HOME/probe-server.log"; fi
exit $rc'
    exit $?;;
  check)
    echo "box: checking image $IMG..." >&2
    setup; m=0
    ctmo=(); [ -n "$TIMEOUT_BIN" ] && ctmo=("$TIMEOUT_BIN" --foreground 120s)
    cargs=()
    for c in "$@"; do
      printf '%s' "$c" | grep -qE '^[A-Za-z0-9._+-]+$' || { echo "MISSING $c (not a tool name)"; m=1; continue; }
      cargs+=("$c")
    done
    if [ ${#cargs[@]} -gt 0 ]; then
      echo "box: verifying tools (${cargs[*]})..." >&2
      cout="$(${ctmo[@]+"${ctmo[@]}"} docker run --rm --name "$(box_cname check "$$")" "${BOX_LABELS[@]}" --label "mandos.step=check" "${HARDEN[@]}" --network none -v "$VW:/work" -w /work "$IMG" sh -c 'm=0; for c in "$@"; do if command -v "$c" >/dev/null 2>&1; then echo "ok      $c (box)"; else echo "MISSING $c (box)"; m=1; fi; done; exit $m' _ "${cargs[@]}" 2>&1)"
      crc=$?
      [ -n "$cout" ] && printf '%s\n' "$cout"
      if [ "$crc" -eq 124 ]; then echo "BOX=TIMEOUT check did not finish within 120s"; exit 124; fi
      if [ "$crc" -gt 1 ]; then echo "BOX=ERROR check failed inside container (rc=$crc)"; exit 3; fi
      [ "$crc" -ne 0 ] && m=1
    fi
    [ $m -eq 0 ] && echo "BOX=OK image=$IMG" || echo "BOX=MISSING image=$IMG"; exit $m;;
  shell) setup; docker run --rm -it --name "$(box_cname shell "$$")" "${BOX_LABELS[@]}" --label "mandos.step=shell" "${HARDEN[@]}" --tmpfs "$HOME_IN:exec,uid=$UID_IN,gid=$UID_IN,mode=0755" -v "$VW:/work" -v "$VC:/cache" -w /work "$IMG" sh;;
  status)
    ensure_docker; resolve_vols
    echo "project $PROJ ($ROOT)"
    for v in "$VW" "$VC"; do
      leg=""; { [ "$v" = "$VW_OLD" ] || [ "$v" = "$VC_OLD" ]; } && leg=" (legacy; 'box.sh rm && box.sh install' renames to mandos-$PROJ-*)"
      docker volume inspect "$v" >/dev/null 2>&1 && echo "volume  $v$leg" || echo "none    $v"
    done
    docker image inspect "$IMG" >/dev/null 2>&1 && echo "image   $IMG" || echo "no image $IMG (run: bash scripts/box.sh build)"
    while IFS=$'\t' read -r cname cstat cstep ctask; do
      cname="${cname%$'\r'}"; cstat="${cstat%$'\r'}"; cstep="${cstep%$'\r'}"; ctask="${ctask%$'\r'}"
      [ -n "$cname" ] && echo "active  $cname ($cstat${cstep:+, step=$cstep}${ctask:+, task=$ctask})"
    done < <(docker ps --filter "label=factory.root=$ROOT" --format '{{.Names}}\t{{.Status}}\t{{.Label "mandos.step"}}\t{{.Label "mandos.task"}}' 2>/dev/null)
    if [ "${1:-}" = "--all" ]; then
      while IFS=$'\t' read -r v vroot; do
        v="${v%$'\r'}"; vroot="${vroot%$'\r'}"; [ -n "$v" ] && echo "known   $v -> ${vroot:-?}"
      done < <(docker volume ls --filter label=factory.root --format '{{.Name}}\t{{.Label "factory.root"}}' 2>/dev/null)
    fi;;
  ps)
    ensure_docker
    docker ps --filter label=mandos.project --format 'table {{.Names}}\t{{.Label "mandos.project"}}\t{{.Label "mandos.task"}}\t{{.Label "mandos.step"}}\t{{.Status}}\t{{.Image}}' 2>/dev/null;;
  rm)
    ensure_docker
    for v in "$VW_NEW" "$VC_NEW" "$VW_OLD" "$VC_OLD"; do
      docker volume inspect "$v" >/dev/null 2>&1 && docker volume rm -f "$v" >/dev/null 2>&1 && echo "removed $v"
    done; : ;;
  gc)
    IDLE_DAYS=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --idle-days) shift; IDLE_DAYS="${1:-}"; [ $# -gt 0 ] && shift ;;
        --idle-days=*) IDLE_DAYS="${1#*=}"; shift ;;
        *) err "usage: box.sh gc [--idle-days <0..3650>]" ;;
      esac
    done
    [ -n "$IDLE_DAYS" ] || IDLE_DAYS="$(cfg box_gc_days)"
    [ -n "$IDLE_DAYS" ] || IDLE_DAYS=14
    case "$IDLE_DAYS" in ''|*[!0-9]*) err "usage: box.sh gc [--idle-days <0..3650>]";; esac
    ensure_docker
    rm_v=0; rm_i=0; now="$(date +%s)"
    uf="${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}/box-used.tsv"
    while IFS= read -r v; do
      v="${v%$'\r'}"; [ -n "$v" ] || continue
      [ -n "$(docker ps -a -q --filter "volume=$v" 2>/dev/null)" ] && continue
      p="$(docker volume inspect --format '{{index .Labels "factory.root"}}' "$v" 2>/dev/null | tr -d '\r')"
      why=""
      if [ -n "$p" ] && [ ! -d "$p" ]; then
        why="$p is gone"
      elif [ "$IDLE_DAYS" -gt 0 ]; then
        ts=""
        [ -f "$uf" ] && ts="$(awk -F'\t' -v v="$v" '$1 == v { print $2; exit }' "$uf" 2>/dev/null | tr -d '\r')"
        if [ -z "$ts" ] && [ -n "$CFGPY" ]; then
          ca="$(docker volume inspect --format '{{.CreatedAt}}' "$v" 2>/dev/null | tr -d '\r')"
          ts="$("$CFGPY" -I -c 'import datetime, re, sys
s = re.sub(r"(\.\d{6})\d+", r"\1", sys.argv[1].strip().replace("Z", "+00:00"))
s = re.sub(r" ([+-]\d{2})(\d{2})(?:\s+[A-Z]+)?$", r"\1:\2", s)
try: print(int(datetime.datetime.fromisoformat(s).timestamp()))
except Exception: pass' "$ca" 2>/dev/null | tr -d '\r')"
        fi
        case "$ts" in ''|*[!0-9]*) ;; *)
          age_d=$(( (now - ts) / 86400 ))
          [ "$age_d" -ge "$IDLE_DAYS" ] && why="idle ${age_d}d >= ${IDLE_DAYS}d${p:+, $p}" ;;
        esac
      fi
      if [ -n "$why" ] && docker volume rm "$v" >/dev/null 2>&1; then
        echo "removed $v ($why)"; rm_v=$((rm_v + 1))
        if [ -f "$uf" ]; then
          _ut="$uf.$$"; awk -F'\t' -v v="$v" '$1 != v' "$uf" > "$_ut" 2>/dev/null && mv -f "$_ut" "$uf" 2>/dev/null || rm -f "$_ut" 2>/dev/null
        fi
      fi
    done < <(docker volume ls -q --filter label=factory.root 2>/dev/null)
    active_projs="$(docker volume ls --filter label=mandos.project --format '{{.Label "mandos.project"}}' 2>/dev/null | tr -d '\r' | sort -u)"
    while IFS= read -r im; do
      im="${im%$'\r'}"; [ -n "$im" ] && [ "$im" != "$IMG" ] || continue
      case "$im" in *'<none>'*) continue ;; esac
      case "$im" in
        factory-box:*)
          docker image rm "$im" >/dev/null 2>&1 && { echo "removed image $im (legacy)"; rm_i=$((rm_i + 1)); } ;;
        mandos-box:*)
          ip="$(docker image inspect --format '{{index .Config.Labels "factory.root"}}' "$im" 2>/dev/null | tr -d '\r')"
          iproj="$(docker image inspect --format '{{index .Config.Labels "mandos.project"}}' "$im" 2>/dev/null | tr -d '\r')"
          if { [ -n "$ip" ] && [ ! -d "$ip" ]; } || { [ "$IDLE_DAYS" -gt 0 ] && [ -n "$iproj" ] && ! printf '%s\n' "$active_projs" | grep -qxF "$iproj"; }; then
            docker image rm "$im" >/dev/null 2>&1 && { echo "removed image $im (unused)"; rm_i=$((rm_i + 1)); }
          fi ;;
      esac
    done < <(docker image ls --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -E '^(mandos-box|factory-box):' || true)
    docker image prune -f --filter label=factory.box >/dev/null 2>&1 || true
    echo "BOX=OK gc done removed_volumes=$rm_v removed_images=$rm_i";;
  *) sed -n '2,/^set -uo/{/^#/p;}' "$0"; exit 2;;
esac
