#!/usr/bin/env bash
# Short device commands for the device-tester (emulator or USB phone). One place for the Windows/adb setup.
#   bash scripts/adb.sh device                 serial in use (ADB_SERIAL overrides; else first emulator, else first phone)
#   bash scripts/adb.sh ui                     the screen as text: one line per visible element (text | id | desc | x,y)
#                                              -> read this first; it is far cheaper than a screenshot
#   bash scripts/adb.sh shot <name>            screenshot to .tasks/device/<name>.png (only for visual checks)
#   bash scripts/adb.sh tap <x> <y> | tap-text "<text|id|desc>"
#   bash scripts/adb.sh type "<text>" | key <back|home|enter|tab|del> | swipe <x1> <y1> <x2> <y2> [ms]
#   bash scripts/adb.sh wait "<text|id>" [secs=15]   until the element is on screen (exit 1 on timeout)
#   bash scripts/adb.sh launch | restart | stop      the app ("android_package" in .factory.json, or APP_PACKAGE)
#   bash scripts/adb.sh reset                  the app as just installed: its data and permissions cleared (pm clear)
#   bash scripts/adb.sh log [n=40] | clear-log  app errors from logcat (ReactNativeJS, FATAL, AndroidRuntime)
#   bash scripts/adb.sh record start | record stop <name>   screen recording of a flow (at most 170 s) -> .tasks/device/<name>.mp4
#   bash scripts/adb.sh install <apk>
#   bash scripts/adb.sh rotate portrait|landscape|reverse-portrait|reverse-landscape|auto
#   bash scripts/adb.sh open "<url>" | airplane on|off   deep link into the app; airplane mode (Android 11+)
#   bash scripts/adb.sh bundle                 is the app running THIS branch's JS? prints bundle=ok:... (exit 0) or
#                                              bundle=<problem> (exit 1): no-metro, wrong-metro, stale-apk, not-installed, or release-apk (a
#                                              release build never loads Metro's JS). "device_bundle" in .factory.json: metro | embedded
#   bash scripts/adb.sh lock | unlock [--force] | who   one device, one feature leader, machine-wide (every repo
#                                              and worktree): the first one that uses the device owns it until
#                                              `unlock` (stale after 2 h without use)
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"; cd "$ROOT" || exit 3
OUT=".tasks/device"; mkdir -p "$OUT"
die() { echo "DEVICE=ERROR class=env $1" >&2; exit 3; }
safe_name() { case "$1" in ''|.*|*..*|*[!A-Za-z0-9._-]*) die "bad name '$1' (letters, digits, . _ - only; no leading dot, no ..)";; esac; }
cmd="${1:-}"; shift || true

# --- device lock, one per machine (all repos and worktrees share the emulator, the phone and Metro's port);
# owner = this checkout's folder name; every device command refreshes it, so it goes stale 2 h after the last use
LOCKDIR="${FACTORY_LOCK_DIR:-${HOME:-$ROOT}/.factory}"; mkdir -p "$LOCKDIR" 2>/dev/null || LOCKDIR="$ROOT/.git"
LOCK="$LOCKDIR/device.lock"; ME="$(basename "$ROOT")"
owner() { [ -f "$LOCK" ] && [ -n "$(find "$LOCK" -mmin -120 2>/dev/null)" ] && head -1 "$LOCK" || true; }
case "$cmd" in
  who)    o="$(owner)"; echo "${o:-free}"; exit 0 ;;
  unlock) o="$(owner)"; if [ -z "$o" ] || [ "$o" = "$ME" ] || [ "${1:-}" = "--force" ]; then rm -f "$LOCK"; echo "device free"; exit 0; fi
          echo "device owned by $o, not $ME (use --force only if that session is gone)" >&2; exit 1 ;;
  device|size) ;;   # read-only: which device, its screen size. Takes no lock, so `device.sh platforms` leaves the device free
  ui|shot|tap|tap-text|type|key|swipe|wait|launch|restart|stop|reset|log|clear-log|install|lock|rotate|open|airplane|bundle|record)
          o="$(owner)"; [ -n "$o" ] && [ "$o" != "$ME" ] && die "device busy: owned by $o since $(sed -n 2p "$LOCK") (its leader frees it at ship; if that session is gone: adb.sh unlock --force)"
          if [ -z "$o" ]; then   # free (or stale): create the lock only if nobody else did in the meantime
            # A stale lock is moved aside under a name of this run's own before it goes, so of two runs that both see it
            # stale only one removes it; what was moved turns out fresh (someone took the device in between) goes back.
            if [ -f "$LOCK" ] && mv "$LOCK" "$LOCK.stale.$$" 2>/dev/null; then
              if [ -n "$(find "$LOCK.stale.$$" -mmin -120 2>/dev/null)" ] && [ ! -e "$LOCK" ] && mv "$LOCK.stale.$$" "$LOCK" 2>/dev/null; then :
              else rm -f "$LOCK.stale.$$"; fi
            fi
            ( set -C; printf '%s\n%s\n' "$ME" "$(date -u +%FT%TZ)" > "$LOCK" ) 2>/dev/null \
              || { o="$(owner)"; [ "$o" = "$ME" ] || die "device busy: ${o:-another checkout} took it just now"; }
          else printf '%s\n%s\n' "$ME" "$(date -u +%FT%TZ)" > "$LOCK"; fi
          [ "$cmd" = lock ] && { echo "device locked by $ME"; exit 0; } ;;   # the lock is a file: no adb and no connected device needed
esac

ADB="$(command -v adb 2>/dev/null)"
if [ -z "$ADB" ]; then   # the SDK folder: ANDROID_HOME, ANDROID_SDK_ROOT, then where Android Studio puts it on Windows, macOS and Linux
  LAD=""; [ -n "${LOCALAPPDATA:-}" ] && LAD="$(cygpath -u "$LOCALAPPDATA" 2>/dev/null)"
  for d in "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" "${LAD:+$LAD/Android/Sdk}" "${HOME:+$HOME/Library/Android/sdk}" "${HOME:+$HOME/Android/Sdk}"; do
    [ -n "$d" ] || continue
    command -v cygpath >/dev/null 2>&1 && d="$(cygpath -u "$d" 2>/dev/null || printf '%s' "$d")"
    for a in "$d/platform-tools/adb" "$d/platform-tools/adb.exe"; do [ -x "$a" ] && { ADB="$a"; break 2; }; done
  done
fi
[ -n "$ADB" ] || die "adb not found (install Android platform-tools, or set ANDROID_HOME or ANDROID_SDK_ROOT)"

SERIAL="${ADB_SERIAL:-}"
if [ -z "$SERIAL" ]; then
  LIST="$("$ADB" devices | awk 'NR>1 && $2=="device"{print $1}')"
  SERIAL="$(echo "$LIST" | grep -m1 '^emulator-' || echo "$LIST" | head -1)"
fi
[ -n "$SERIAL" ] || die "no emulator or phone connected (start an emulator, or plug in the phone with USB debugging)"
A() { "$ADB" -s "$SERIAL" "$@"; }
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
PKG="${APP_PACKAGE:-$(cfg android_package)}"
normp() { local p="$1"; case "$p" in *%[0-9A-Fa-f][0-9A-Fa-f]*) p="$(printf '%b' "$(printf '%s' "$p" | sed 's/\\/\\\\/g; s/%\([0-9A-Fa-f][0-9A-Fa-f]\)/\\x\1/g')")" ;; esac  # Metro URL-encodes Windows paths
  command -v cygpath >/dev/null 2>&1 && p="$(cygpath -m "$p" 2>/dev/null || echo "$p")"; printf '%s' "${p%/}" | tr '\\' / | tr '[:upper:]' '[:lower:]'; }
num() { local v; for v in "$@"; do case "$v" in ''|*[!0-9]*) return 1;; esac; done; }
[ -z "$PKG" ] || [[ "$PKG" =~ ^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$ ]] || die "android_package '$PKG' is not an Android package name"
need_pkg() { [ -n "$PKG" ] || die "set \"android_package\" in .factory.json (app.json -> expo.android.package)"
  [[ "$PKG" =~ ^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$ ]] || die "android_package '$PKG' is not an Android package name"; }

need_py() { [ -n "$CFGPY" ] || die "no Python 3.9+ on PATH: reading the screen needs it"; }

dump() {  # fresh UI hierarchy XML on stdout; the old file is deleted first, so a failed dump can't return a stale screen.
  # A screen that never goes idle (a looping animation, e.g. an animated tab bar) makes uiautomator refuse: retry, then say so.
  local i
  for i in 1 2 3; do
    A shell rm -f /sdcard/factory-ui.xml >/dev/null 2>&1
    A shell uiautomator dump /sdcard/factory-ui.xml 2>/dev/null | grep -q 'dumped' && { A exec-out cat /sdcard/factory-ui.xml; return 0; }
    sleep 1
  done
  return 1
}
settled() {  # dump until two reads in a row match (animations, loading spinners), at most 4 reads
  local a b i; a="$(dump)" || return 1; b="$a"
  for i in 1 2 3; do sleep 0.6; b="$(dump)" || return 1; [ "$a" = "$b" ] && break; a="$b"; done
  printf '%s' "$b"
}
parse() {  # parse <mode> [query]: mode=list prints elements; mode=find prints "x y" of the first match
  "$CFGPY" -I -c '
import re, sys, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
mode, q = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "").lower()
try: root = ET.fromstring(sys.stdin.read())
except Exception: sys.exit(2)
for n in root.iter("node"):
    t, rid, d = n.get("text", ""), n.get("resource-id", ""), n.get("content-desc", "")
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", n.get("bounds", ""))
    if not m or not (t or rid or d): continue
    x1, y1, x2, y2 = map(int, m.groups()); x, y = (x1 + x2) // 2, (y1 + y2) // 2
    if mode == "list":
        print(" | ".join(filter(None, [t, rid.split("/")[-1], d])) + f"  @{x},{y}" + ("  [clickable]" if n.get("clickable") == "true" else ""))
    elif q and q in (t.lower(), rid.lower().split("/")[-1], d.lower()) or (q and len(q) > 3 and q in t.lower()):
        print(x, y); sys.exit(0)
sys.exit(0 if mode == "list" else 1)
' "$@"
}

case "$cmd" in
  device)   echo "$SERIAL $(A shell getprop ro.product.model 2>/dev/null | tr -d '\r')" ;;
  ui)       need_py; settled | parse list || die "could not read the screen: locked device, or a screen that never stops animating (use shot <name> and tap <x> <y> there)" ;;
  shot)     n="${1:-shot}"; safe_name "$n"
            f="$OUT/$n.png"; A exec-out screencap -p >"$f" && echo "$f" ;;
  record)   case "${1:-}" in   # the recorder runs on the device, so it survives between two calls of this script
              start) A shell 'pkill -2 screenrecord >/dev/null 2>&1; rm -f /sdcard/factory-rec.mp4; nohup screenrecord --time-limit 170 --bit-rate 2000000 /sdcard/factory-rec.mp4 >/dev/null 2>&1 &'
                     sleep 1; A shell 'pgrep screenrecord >/dev/null' && echo "recording (stops by itself after 170 s; record stop <name> saves it)" || die "screenrecord did not start (some emulators have no encoder: use shot instead)" ;;
              stop)  n="${2:-rec}"; safe_name "$n"
                     A shell 'pkill -2 screenrecord >/dev/null 2>&1'; sleep 2
                     A shell 'test -s /sdcard/factory-rec.mp4' || die "no recording on the device (record start first)"
                     A pull /sdcard/factory-rec.mp4 "$OUT/$n.mp4" >/dev/null 2>&1 && A shell rm -f /sdcard/factory-rec.mp4 && echo "$OUT/$n.mp4" || die "could not copy the recording" ;;
              *) echo "usage: record start | record stop <name>" >&2; exit 2 ;;
            esac ;;
  size)     A shell wm size 2>/dev/null | tr -d '\r' | grep -oE '[0-9]+x[0-9]+' | tail -1 ;;
  tap)      num "${1:-}" "${2:-}" || die "usage: tap <x> <y> (numbers)"; A shell input tap "$1" "$2" ;;
  tap-text) need_py; xy="$(settled | parse find "$1")" || { echo "not on screen: $1" >&2; exit 1; }; A shell input tap $xy && echo "tapped $1 @$xy" ;;
  type)     # adb runs this through the device's shell: quote it, so the text is only ever text
            sq="'"; q="'\\''"; t="${1:-}"; t=${t//$sq/$q}; t=${t// /%s}; A shell "input text '$t'" ;;
  key)      case "${1:-}" in back) k=4;; home) k=3;; enter) k=66;; tab) k=61;; del) k=67;; *) num "${1:-}" || die "usage: key back|home|enter|tab|del|<keycode number>"; k="$1";; esac
            A shell input keyevent "$k" ;;
  swipe)    num "${1:-}" "${2:-}" "${3:-}" "${4:-}" "${5:-300}" || die "usage: swipe <x1> <y1> <x2> <y2> [ms] (numbers)"
            A shell input swipe "$1" "$2" "$3" "$4" "${5:-300}" ;;
  wait)     need_py; num "${2:-15}" || die "usage: wait \"<text|id>\" [seconds] (a number)"; end=$(( $(date +%s) + ${2:-15} )); while [ "$(date +%s)" -lt "$end" ]; do dump | parse find "$1" >/dev/null && { echo "visible: $1"; exit 0; }; sleep 1; done
            echo "timeout waiting for: $1" >&2; exit 1 ;;
  launch)   need_pkg; A shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 && echo "launched $PKG" ;;
  stop)     need_pkg; A shell am force-stop "$PKG" ;;
  restart)  need_pkg; A shell am force-stop "$PKG"; A shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 && echo "restarted $PKG" ;;
  reset)    need_pkg; A shell am force-stop "$PKG"
            r="$(A shell pm clear "$PKG" 2>&1 | tr -d '\r')"; case "$r" in *Success*) ;; *) die "pm clear $PKG failed: $r";; esac
            if [ "$(cfg device_bundle)" = embedded ]; then echo "reset $PKG: data cleared"
            else echo "reset $PKG: data cleared. A dev client also forgot its server: after \`restart\` pick it in the launcher (tap-text the localhost entry)"; fi ;;
  log)      A logcat -d -v brief 2>/dev/null | grep -E 'ReactNativeJS|FATAL EXCEPTION|AndroidRuntime|E/Expo' | tail -n "${1:-40}" ;;
  clear-log) A logcat -c ;;
  install)  [ -f "${1:-}" ] || die "APK not found: ${1:-}"; A install -r -d "$1" | tail -1 ;;
  open)     case "${1:-}" in ""|*\'*) echo "usage: open \"<url>\" (no single quotes)" >&2; exit 2;; esac
            o="$(A shell "am start -W -a android.intent.action.VIEW -d '$1'${PKG:+ -p $PKG}" 2>&1)"
            echo "$o" | grep -q 'Error' && { echo "$o" | grep 'Error' >&2; exit 1; }; echo "opened $1" ;;
  airplane) case "${1:-}" in on) m=enable;; off) m=disable;; *) echo "usage: airplane on|off" >&2; exit 2;; esac
            A shell cmd connectivity airplane-mode "$m" 2>&1 | grep -qiE 'error|unknown' && die "airplane mode needs Android 11+ (cmd connectivity)"
            echo "airplane $1" ;;
  bundle)   need_pkg  # one line, also copied into the DEVICE= line
            if [ "$(cfg device_bundle)" = embedded ]; then  # installed bundle: the app must be newer than the last code commit
              inst="$(A shell dumpsys package "$PKG" 2>/dev/null | tr -d '\r' | grep -m1 lastUpdateTime | sed 's/.*=//')"
              [ -n "$inst" ] || { echo "bundle=not-installed:$PKG"; exit 1; }
              off="$(A shell date +%z 2>/dev/null | tr -d '\r')"
              need_py; it="$("$CFGPY" -I -c 'import sys, datetime as d
t = d.datetime.strptime(sys.argv[1].strip()[:19], "%Y-%m-%d %H:%M:%S")
o = sys.argv[2].strip() or "+0000"
z = d.timezone(d.timedelta(hours=int(o[1:3]), minutes=int(o[3:5])) * (-1 if o[0] == "-" else 1))
print(int(t.replace(tzinfo=z).timestamp()))' "$inst" "$off" 2>/dev/null || echo 0)"
              ct="$(git log -1 --format=%ct -- . ':(exclude)docs' ':(exclude)*.md' ':(exclude).tasks' 2>/dev/null || echo 0)"
              [ "$it" -ge "$ct" ] || { echo "bundle=stale-apk:installed-$(echo "$inst" | tr ' ' T)-before-last-commit"; exit 1; }
              echo "bundle=ok:apk-$(echo "$inst" | tr ' ' T)"; exit 0
            fi
            # only a debuggable build loads its JS from Metro: a release APK runs the bundle it was built with, whatever Metro serves
            info="$(A shell dumpsys package "$PKG" 2>/dev/null | tr -d '\r')"
            case "$info" in *"Package [$PKG]"*) ;; *) echo "bundle=not-installed:$PKG"; exit 1;; esac
            grep -qE '(pkgFlags|flags)=\[([^]]* )?DEBUGGABLE( |\])' <<< "$info" || { echo "bundle=release-apk:$PKG"; exit 1; }
            port="$(cfg metro_port)"; port="${port:-8081}"
            [[ "$SERIAL" == emulator-* ]] || A reverse "tcp:$port" "tcp:$port" >/dev/null 2>&1   # USB phone reaches Metro
            st="$(curl -s -m 3 -D - "http://localhost:$port/status" 2>/dev/null | tr -d '\r')"
            echo "$st" | grep -q 'packager-status:running' || { echo "bundle=no-metro:$port"; exit 1; }
            mroot="$(echo "$st" | sed -n 's/^[Xx]-[Rr]eact-[Nn]ative-[Pp]roject-[Rr]oot:[[:space:]]*//p' | head -1)"
            [ -n "$mroot" ] || { echo "bundle=ok:metro-root-unverified"; exit 0; }
            r="$(normp "$ROOT")"; m="$(normp "$mroot")"
            case "$m/" in "$r"/*) echo "bundle=ok:metro:$(basename "$mroot")" ;;
              *) echo "bundle=wrong-metro:$(basename "$mroot")-not-$(basename "$ROOT")"; exit 1 ;; esac ;;
  rotate)   case "${1:-}" in portrait) r=0;; landscape) r=1;; reverse-portrait) r=2;; reverse-landscape) r=3;;
              auto) A shell settings put system accelerometer_rotation 1; echo "rotation auto"; exit 0;;
              *) echo "usage: rotate portrait|landscape|reverse-portrait|reverse-landscape|auto" >&2; exit 2;; esac
            A shell settings put system accelerometer_rotation 0; A shell settings put system user_rotation "$r"; sleep 1; echo "rotated $1" ;;
  *)        sed -n '2,/^set -uo/{/^#/p;}' "$0"; exit 2 ;;
esac
