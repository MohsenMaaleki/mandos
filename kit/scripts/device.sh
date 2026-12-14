#!/usr/bin/env bash
# One device tool for every mobile OS. The device-tester uses only this; it picks a backend and maps the same verbs onto it.
#   bash scripts/device.sh platforms                       configured backends ("devices" in .factory.json) and whether each is usable here
#   bash scripts/device.sh [--on <backend>] <verb> [args]  run a verb on one backend (default: the first configured one)
# Backends ("devices": ["android-local", "ios-cloud", ...] in .factory.json; default ["android-local"]):
#   android-local   an emulator or USB phone through scripts/adb.sh (every adb.sh verb works as is)
#   ios-local       a booted iOS simulator on a Mac, through agent-device (npx agent-device)
#   ios-cloud       a remote iOS simulator on EAS Simulator (Expo, paid), through agent-device
#   android-cloud   a remote Android emulator on EAS Simulator, through agent-device
# Verbs on every backend:
#   device | ui | tap-text "<text>" | tap <@ref> | type "<text>" <@ref> | swipe <up|down|left|right>
#   (android-local also keeps its own: tap <x> <y>, type "<text>" into the focused field, key back|home|enter, rotate, airplane,
#    reset: the app's data cleared, as just installed)
#   launch | restart | open "<url>" | install <app file> | shot <name> | record start | record stop <name> | log [n]
#   bundle | raw <controller args...>   (raw: anything else the backend's own tool can do)
# Cloud sessions cost money, so only the leader opens and closes them (agents get the session's verbs, not the session):
#   bash scripts/device.sh --on ios-cloud session start | stop | status   (capped by "cloud_max_minutes", default 30)
# .factory.json: "android_package", "ios_bundle_id", "devices", "cloud_max_minutes". Results go to .tasks/device/.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"; cd "$ROOT" || exit 3
OUT=".tasks/device"; mkdir -p "$OUT"
die() { echo "DEVICE=ERROR class=env $1" >&2; exit 3; }
# .factory.json values: parsed as JSON when a Python 3.9+ is here (arrays may span lines), else grep on the file made one line
CFGPY=""; for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1 && { CFGPY="$c"; break; }; done
cfgjson() {  # cfgjson <one|list> <key>: exit 3 when it can't read the file as JSON (then the grep below decides)
  [ -n "$CFGPY" ] && [ -f .factory.json ] || return 3
  local o  # a text stdout on Windows ends each line in \r: taken off here
  o="$("$CFGPY" -I -c 'import json, sys
try:
    d = json.load(open(".factory.json", encoding="utf-8"))
except Exception:
    sys.exit(3)
v = d.get(sys.argv[2]) if isinstance(d, dict) else None
if sys.argv[1] == "list":
    sys.stdout.write("".join(x + "\n" for x in (v if isinstance(v, list) else []) if isinstance(x, str) and x))
elif isinstance(v, bool):
    sys.stdout.write("true\n" if v else "false\n")
elif isinstance(v, (int, float, str)):
    sys.stdout.write(f"{v}\n")' "$1" "$2" 2>/dev/null)" || return $?
  [ -z "$o" ] || printf '%s\n' "${o//$'\r'/}"
}
cfgflat() { tr '\r\n' '  ' < .factory.json 2>/dev/null; }
cfg() { cfgjson one "$1" || cfgflat | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*(\"[^\"]*\"|[0-9]+)" | head -1 | sed -E 's/.*:[[:space:]]*"?([^"]*)"?$/\1/'; }
cfg_list() { cfgjson list "$1" || cfgflat | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*\[[^]]*\]" | head -1 | sed -E 's/^[^[]*\[//' | grep -oE '"[^"]+"' | tr -d '"'; }
KNOWN="android-local ios-local ios-cloud android-cloud"
DEVICES="$(cfg_list devices | tr '\n' ' ')"; DEVICES="${DEVICES:-android-local}"
for b in $DEVICES; do case " $KNOWN " in *" $b "*) ;; *) die "unknown backend '$b' in \"devices\" (known: $KNOWN)";; esac; done

ON=""; if [ "${1:-}" = --on ]; then ON="${2:-}"; shift 2 || true; fi
ON="${ON:-${DEVICE_BACKEND:-${DEVICES%% *}}}"
case " $DEVICES " in *" $ON "*) ;; *) die "backend '$ON' is not in \"devices\" (configured: $DEVICES)";; esac
VERB="${1:-}"; shift || true

# --- platforms: what is configured and usable on this machine, without starting anything that costs money
if [ "$VERB" = platforms ]; then
  for b in $DEVICES; do
    case "$b" in
      android-local) s="$(bash scripts/adb.sh device 2>&1 | tail -1)"; case "$s" in DEVICE=ERROR*) echo "$b: not ready (${s#*class=env })";; *) echo "$b: ready ($s)";; esac ;;
      ios-local) if [ "$(uname -s)" = Darwin ] && command -v xcrun >/dev/null 2>&1; then echo "$b: ready if a simulator is booted (xcrun simctl list devices booted)"; else echo "$b: not available (needs a Mac with Xcode)"; fi ;;
      *-cloud) if command -v npx >/dev/null 2>&1; then echo "$b: needs an Expo account with EAS Simulator enabled (EXPO_TOKEN or eas login); the leader opens a session"; else echo "$b: not available (needs Node.js for npx)"; fi ;;
    esac
  done
  echo "DEVICES=$DEVICES"; exit 0
fi

# --- android-local: everything goes to adb.sh unchanged (plus direction swipes, which adb.sh takes as coordinates)
if [ "$ON" = android-local ]; then
  case "$VERB" in
    swipe) case "${1:-}" in up|down|left|right)
             wh="$(bash scripts/adb.sh size 2>/dev/null)"; w="${wh%x*}"; h="${wh#*x}"; case "$w$h" in ''|*[!0-9]*) w=1080; h=2280;; esac
             case "$1" in up) set -- $((w/2)) $((h*3/4)) $((w/2)) $((h/4));; down) set -- $((w/2)) $((h/4)) $((w/2)) $((h*3/4));;
                          left) set -- $((w*4/5)) $((h/2)) $((w/5)) $((h/2));; right) set -- $((w/5)) $((h/2)) $((w*4/5)) $((h/2));; esac ;; esac ;;
    raw) case "${1:-}" in lock|unlock) die "the device lock is the leader's (bash scripts/adb.sh lock|unlock)";; esac
         exec bash scripts/adb.sh "$@" ;;
    session) echo "android-local needs no session"; exit 0 ;;
  esac
  exec bash scripts/adb.sh "$VERB" "$@"
fi

# --- agent-device backends (ios-local, ios-cloud, android-cloud)
case "$ON" in ios-*) PLAT=ios; APP="$(cfg ios_bundle_id)";; *) PLAT=android; APP="$(cfg android_package)";; esac
AD="${AGENT_DEVICE_CMD:-npx --yes agent-device@0.21.39}"
EAS="${EAS_CMD:-npx --yes eas-cli@27.10.0}"
CLOUD=0; case "$ON" in *-cloud) CLOUD=1;; esac
ad() {  # run one agent-device command on this backend
  if [ $CLOUD = 1 ]; then
    [ -f .env.eas-simulator ] && grep -q EAS_SIMULATOR_SESSION_ID .env.eas-simulator || die "no cloud session: the leader runs \`bash scripts/device.sh --on $ON session start\` first"
    $EAS simulator:exec $AD "$@" --platform "$PLAT"
  else
    [ "$(uname -s)" = Darwin ] || [ -n "${AGENT_DEVICE_CMD:-}" ] || die "ios-local needs a Mac with a booted iOS simulator (use ios-cloud otherwise)"
    $AD "$@" --platform "$PLAT"
  fi
}
need_app() { [ -n "$APP" ] || die "set \"$( [ $PLAT = ios ] && echo ios_bundle_id || echo android_package )\" in .factory.json"; }
safe_name() { case "$1" in ''|.*|*..*|*[!A-Za-z0-9._-]*) die "bad file name '$1' (letters, digits, . _ - only; no leading dot, no ..)";; esac; }

case "$VERB" in
  session)
    [ $CLOUD = 1 ] || { echo "$ON needs no session"; exit 0; }
    case "${1:-}" in
      start) MAXM="$(cfg cloud_max_minutes)"; case "$MAXM" in ''|*[!0-9]*) MAXM=30;; esac
             a="$($EAS simulator:availability --json --non-interactive 2>&1)"
             printf '%s' "$a" | grep -q '"available"[[:space:]]*:[[:space:]]*true' || die "EAS Simulator is not available on this Expo account ($(printf '%s' "$a" | tail -1 | cut -c1-120))"
             if [ -f .env.eas-simulator ] && grep -q EAS_SIMULATOR_SESSION_ID .env.eas-simulator; then
               $EAS simulator:get --json --non-interactive 2>/dev/null | grep -q IN_PROGRESS && { echo "session already running"; exit 0; }
             fi
             printf '# managed by eas-cli\n' > .env.eas-simulator
             if ! $EAS simulator:start --platform "$PLAT" --type agent-device --non-interactive --name "$(basename "$ROOT") device test" \
               --max-duration-minutes "$MAXM" --max-idle-time-minutes 10; then
               # no session came of it: the stub made above goes, unless eas wrote a session into it before it failed
               grep -q EAS_SIMULATOR_SESSION_ID .env.eas-simulator 2>/dev/null || rm -f .env.eas-simulator
               die "simulator:start failed"
             fi
             echo "session started ($PLAT, at most $MAXM min)" ;;
      stop)  o="$($EAS simulator:stop --non-interactive 2>&1)"; rc=$?; printf '%s\n' "$o" | tail -2
             # The file holds the session's ID and access token: it goes with the session, and stays while one may still run
             # (and cost money). A stop that failed counts as stopped only when `simulator:get` itself answers and says so:
             # with the network or the login down nobody knows, and the file stays.
             if [ $rc -ne 0 ]; then
               g="$($EAS simulator:get --json --non-interactive 2>/dev/null)"; grc=$?
               if [ $grc -ne 0 ] || ! printf '%s' "$g" | grep -qE '"status"[[:space:]]*:[[:space:]]*"(STOPPED|FINISHED|COMPLETED|ERRORED|CANCELED|CANCELLED|EXPIRED|TIMED_OUT)"'; then
                 die "the stop failed and the session may still be running (and cost money): run \`session stop\` again, or end it on expo.dev. .env.eas-simulator is kept"
               fi
             fi
             rm -f .env.eas-simulator; echo "session stopped" ;;
      status) $EAS simulator:get --json --non-interactive 2>&1 | tail -20 ;;
      *) echo "usage: device.sh --on $ON session start|stop|status" >&2; exit 2 ;;
    esac ;;
  device)   if [ $CLOUD = 1 ]; then $EAS simulator:get --json --non-interactive 2>&1 | grep -oE '"(status|platform|name)"[^,}]*' | tr '\n' ' '; echo; else $AD devices --json --platform "$PLAT"; fi ;;
  ui)       ad snapshot -i ;;
  tap-text) [ -n "${1:-}" ] || die 'usage: tap-text "<label>"'; case "$1" in *\"*) die "no double quotes in a label";; esac; ad press "label=\"$1\"" ;;
  tap)      case "${1:-}" in @*) ad press "$1" ;; *) die "on $ON, tap takes a ref from \`ui\` (tap @e3) or use tap-text \"<label>\"";; esac ;;
  type)     [ -n "${1:-}" ] || die 'usage: type "<text>" @ref'; case "${2:-}" in @*) ;; *) die "on $ON, type needs the field's ref from \`ui\`: type \"<text>\" @e4";; esac; ad fill "$2" "$1" ;;
  swipe)    case "${1:-}" in up|down|left|right) ad gesture swipe "$1" ;; *) die "usage: swipe up|down|left|right (coordinates: raw gesture ...)";; esac ;;
  reset)    die "on $ON there is no reset verb: install the app again (install <app file>) to start from empty data" ;;
  key)      die "on $ON there is no key verb: tap the screen's own back control, or see \`raw --help\`" ;;
  launch|restart) need_app; ad open "$APP" --foreground ;;
  open)     [ -n "${1:-}" ] || die 'usage: open "<url>"'; ad open "$1" ;;
  install)  need_app; [ -n "${1:-}" ] || die "usage: install <.app | .apk | URL>"
            case "$1" in http*://*) ad install-from-source "$1" ;; *) [ -f "$1" ] || die "not found: $1"; ad install "$APP" "$1" ;; esac ;;
  shot)     n="${1:-shot}"; safe_name "$n"; ad screenshot "$OUT/$n.png" && echo "$OUT/$n.png" ;;
  record)   case "${1:-}" in start) ad record start ;; stop) n="${2:-rec}"; safe_name "$n"; ad record stop "$OUT/$n.mp4" && echo "$OUT/$n.mp4" ;;
              *) echo "usage: record start | record stop <name>" >&2; exit 2 ;; esac ;;
  log)      ad logs 2>&1 | tail -n "${1:-40}" ;;
  bundle)   # agent-device can't ask the app which JS it runs; an installed build counts only when it is newer than the last code commit
            echo "bundle=ok:unverified-$ON (check the build date against the last commit; Metro-served dev builds are not checked here)" ;;
  raw)      [ $# -gt 0 ] || die "usage: raw <agent-device args>"; ad "$@" ;;
  ''|help|-h) sed -n '2,/^set -uo/{/^#/p;}' "$0"; exit 2 ;;
  *)        die "unknown verb '$VERB' (bash scripts/device.sh help)" ;;
esac
