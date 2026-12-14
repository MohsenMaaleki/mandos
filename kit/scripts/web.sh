#!/usr/bin/env bash
# Rendered checks of a web UI on this machine: headless Chromium (Playwright) against a localhost URL only.
#   bash scripts/web.sh check                                   is Playwright + Chromium runnable here? (WEB=OK runner=... | WEB=MISSING ...)
#   bash scripts/web.sh shot <url> <name> [--viewport WxH] [--wait-ms N] [--full-page]
#                                                               one screenshot to .tasks/web/<name>.png, plus error/overflow/image counts
#   bash scripts/web.sh audit <url> <name> [--viewports 1440x900,390x844] [--wait-ms N]
#                                                               desktop + mobile shots in .tasks/web/<name>/ (cleared first), ends with
#                                                               WEB=PASS|FAIL|ERROR name=<name> shots=<n> errors=<n> overflow=<n> broken_imgs=<n> dir=.tasks/web/<name>
# <url> must be http://127.0.0.1[:port]/..., http://localhost[:port]/... or http://[::1][:port]/... (nothing else, no redirects away).
# The browser is a fresh, extension-free headless context; every request that is not loopback is aborted, and a dead proxy
# catches redirects and anything the route misses. Runner: Python `playwright` (host Python, never repo venv),
# else Node `playwright` (global `npm i -g playwright` with a box, or repo node_modules without one). Exit: 0 pass, 1 fail, 2 usage, 3 error/missing.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"; cd "$ROOT" || exit 3
OUT=".tasks/web"
die() { echo "WEB=ERROR $1" >&2; exit 3; }
usage() { sed -n '2,8p' "$0" >&2; exit 2; }
HINT="pip install playwright && python -m playwright install chromium  (or: npm i -D playwright && npx playwright install chromium; with a box: npm i -g playwright)"

# strict loopback: scheme http, host 127.0.0.1 | localhost | [::1], optional port 1-65535, no userinfo, quotes, spaces or backslashes
loopback_url() {
  case "$1" in *$'\n'*|*$'\r'*|*@*|*\\*) return 1;; esac
  printf '%s\n' "$1" | grep -Eq '^http://(127\.0\.0\.1|localhost|\[::1\])(:[0-9]{1,5})?([/?#][^][:space:]"'"'"'<>`{}|^[]*)?$' || return 1
  local p; p="$(printf '%s' "$1" | sed -nE 's#^http://(127\.0\.0\.1|localhost|\[::1\]):([0-9]+).*#\2#p')"
  [ -z "$p" ] || { [ "$p" -ge 1 ] && [ "$p" -le 65535 ]; }
}
safe_name() { case "$1" in ''|.*|*..*|*[!A-Za-z0-9._-]*) die "bad name '$1' (letters, digits, . _ - only; no ..)";; esac; }
# every written file stays inside .tasks/web: no link anywhere on the way, and the folder is where it says it is
safe_out() {
  local d
  for d in .tasks "$OUT"; do [ -L "$d" ] && die "$d is a link; refusing to write through it"; done
  mkdir -p "$OUT" || die "cannot create $OUT"
  [ "$(cd "$OUT" && pwd -P)" = "$(cd "$ROOT" && pwd -P)/$OUT" ] || die "$OUT resolves outside the repository"
  for d in "$@"; do [ -L "$d" ] && die "$d is a link; refusing to write through it"; done; return 0
}
vp_ok() { printf '%s' "$1" | grep -Eq '^[0-9]{2,4}x[0-9]{2,4}$' || die "bad viewport '$1' (WxH, e.g. 1440x900)"; }

# Only code that agents can't write runs here: the host's Python (-I: no repo folder on sys.path, no PYTHON* variables;
# never the repo's virtualenv), and Node's Playwright from the repo's node_modules only without a box (with a box, project
# code never runs on this machine, so only a global `npm i -g playwright` counts).
PY=""; PWMOD=""
find_runner() {
  local c g
  for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -I -c 'import playwright' >/dev/null 2>&1 && { PY="$c"; return; }; done
  command -v node >/dev/null 2>&1 || return
  if tr '\r\n' '  ' 2>/dev/null < .factory.json | grep -Eq '"box"[[:space:]]*:[[:space:]]*(true|"[^"]|\{|\[)'; then
    g="$(npm root -g 2>/dev/null | tr -d '\r')"; [ -n "$g" ] && [ -f "$g/playwright/package.json" ] && PWMOD="$g/playwright"
  else
    node -e "require.resolve('playwright')" >/dev/null 2>&1 && PWMOD=playwright
  fi
}
runner() {  # custom | python | node | ''
  if [ -n "${WEB_PLAYWRIGHT_CMD:-}" ]; then echo custom; return; fi
  if [ -n "$PY" ]; then echo python; elif [ -n "$PWMOD" ]; then echo node; fi
}

# Driver arguments (same for every runner): <url> <out template with {vp}> <viewports> <wait ms> <full page 0|1>
# Driver prints one line per viewport: SHOT <file> console=<n> pageerr=<n> failed=<n> blocked=<n> overflow=<0|1> broken=<n> unlabeled=<n>
METRICS='() => { const d = document.documentElement, s = document.body;
  const ov = Math.max(d.scrollWidth, s ? s.scrollWidth : 0) > d.clientWidth + 1 ? 1 : 0;
  const broken = [...document.images].filter(i => i.complete && (i.currentSrc || i.getAttribute("src")) && i.naturalWidth === 0).length;
  const named = e => (e.getAttribute("aria-label") || "").trim() || e.getAttribute("aria-labelledby") || (e.getAttribute("title") || "").trim()
    || (e.innerText || e.textContent || "").trim() || (e.labels && e.labels.length) || (e.getAttribute("placeholder") || "").trim()
    || (["submit", "button", "reset"].includes(e.type) && (e.value || "").trim()) || e.querySelector("img[alt]:not([alt=\"\"]), svg title");
  const unl = [...document.querySelectorAll("button, a[href], input:not([type=hidden])")]
    .filter(e => { const r = e.getBoundingClientRect(); return (r.width || r.height) && !named(e); }).length;
  return [ov, broken, unl]; }'
PYDRV='import re, sys
from playwright.sync_api import sync_playwright
url, tmpl, vps, wait, full, metrics = sys.argv[1:7]
LOOP = re.compile(r"^(https?|wss?)://(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?([/?#]|$)", re.I)
local = lambda u: bool(LOOP.match(u)) or u.startswith(("data:", "blob:", "about:"))
ARGS = ["--disable-extensions", "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=localhost;127.0.0.1;[::1]",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE ::1", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for vp in vps.split(","):
        w, h = (int(x) for x in vp.split("x"))
        ctx = b.new_context(viewport={"width": w, "height": h}, service_workers="block", accept_downloads=False)
        c = {"console": 0, "pageerr": 0, "failed": 0}; blocked = set()
        def route(r):
            if local(r.request.url): r.continue_()
            else: blocked.add(r.request.url); r.abort()
        ctx.route("**/*", route)
        pg = ctx.new_page()
        pg.on("request", lambda r: None if local(r.url) else blocked.add(r.url))
        pg.on("console", lambda m: c.__setitem__("console", c["console"] + (m.type == "error")))
        pg.on("pageerror", lambda e: c.__setitem__("pageerr", c["pageerr"] + 1))
        pg.on("requestfailed", lambda r: c.__setitem__("failed", c["failed"] + (local(r.url) and r.url not in blocked)))
        pg.on("response", lambda r: c.__setitem__("failed", c["failed"] + (r.status >= 400)))
        try:
            pg.goto(url, wait_until="load", timeout=30000)
        except Exception as e:
            print("ERR could not load " + url + ": " + str(e).splitlines()[0][:160]); sys.exit(3)
        pg.wait_for_timeout(int(wait))
        if not local(pg.url):
            print("ERR the page went to a non-loopback address: " + pg.url[:160]); sys.exit(3)
        ov, broken, unl = pg.evaluate(metrics)
        f = tmpl.replace("{vp}", vp); pg.screenshot(path=f, full_page=full == "1")
        print("SHOT %s console=%d pageerr=%d failed=%d blocked=%d overflow=%d broken=%d unlabeled=%d"
              % (f, c["console"], c["pageerr"], c["failed"], len(blocked), ov, broken, unl), flush=True)
        ctx.close()
    b.close()'
JSDRV='const [mod, url, tmpl, vps, wait, full, metrics] = process.argv.slice(-7);
const { chromium } = require(mod);
const LOOP = /^(https?|wss?):\/\/(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?([/?#]|$)/i;
const local = u => LOOP.test(u) || /^(data|blob|about):/.test(u);
const ARGS = ["--disable-extensions", "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=localhost;127.0.0.1;[::1]",
  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE ::1", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"];
(async () => {
  const b = await chromium.launch({ headless: true, args: ARGS });
  for (const vp of vps.split(",")) {
    const [w, h] = vp.split("x").map(Number);
    const ctx = await b.newContext({ viewport: { width: w, height: h }, serviceWorkers: "block", acceptDownloads: false });
    const c = { console: 0, pageerr: 0, failed: 0 }, blocked = new Set();
    await ctx.route("**/*", r => local(r.request().url()) ? r.continue() : (blocked.add(r.request().url()), r.abort()));
    const pg = await ctx.newPage();
    pg.on("request", r => { if (!local(r.url())) blocked.add(r.url()); });
    pg.on("console", m => { if (m.type() === "error") c.console++; });
    pg.on("pageerror", () => c.pageerr++);
    pg.on("requestfailed", r => { if (local(r.url()) && !blocked.has(r.url())) c.failed++; });
    pg.on("response", r => { if (r.status() >= 400) c.failed++; });
    try { await pg.goto(url, { waitUntil: "load", timeout: 30000 }); }
    catch (e) { console.log("ERR could not load " + url + ": " + String(e.message).split("\n")[0].slice(0, 160)); process.exit(3); }
    await pg.waitForTimeout(Number(wait));
    if (!local(pg.url())) { console.log("ERR the page went to a non-loopback address: " + pg.url().slice(0, 160)); process.exit(3); }
    const [ov, broken, unl] = await pg.evaluate("(" + metrics + ")()");
    const f = tmpl.replace("{vp}", vp); await pg.screenshot({ path: f, fullPage: full === "1" });
    console.log(`SHOT ${f} console=${c.console} pageerr=${c.pageerr} failed=${c.failed} blocked=${blocked.size} overflow=${ov} broken=${broken} unlabeled=${unl}`);
    await ctx.close();
  }
  await b.close();
})().catch(e => { console.log("ERR " + String(e.message).split("\n")[0].slice(0, 160)); process.exit(3); });'
drive() {  # drive <url> <template> <viewports> <wait> <full>
  case "$(runner)" in
    custom) ${WEB_PLAYWRIGHT_CMD} run "$@" ;;   # selftest stand-in: same arguments and output lines
    python) "$PY" -I -c "$PYDRV" "$@" "$METRICS" ;;
    node)   node -e "$JSDRV" -- "$PWMOD" "$@" "$METRICS" ;;
    *)      echo "ERR Playwright is not installed: $HINT"; return 3 ;;
  esac
}
num() { local v; v="$(printf '%s\n' "$1" | grep -oE "(^| )$2=[0-9]+" | head -1 | sed 's/.*=//')"; echo "${v:-0}"; }

VERB="${1:-}"; shift || true
case "$VERB" in
  check)
    [ -n "${WEB_PLAYWRIGHT_CMD:-}" ] || find_runner; r="$(runner)"
    case "$r" in
      custom) ${WEB_PLAYWRIGHT_CMD} check >/dev/null 2>&1 || { echo "WEB=MISSING the stand-in runner failed"; exit 3; } ;;
      python) "$PY" -I -c 'from playwright.sync_api import sync_playwright
with sync_playwright() as p: p.chromium.launch(headless=True).close()' >/dev/null 2>&1 || { echo "WEB=MISSING chromium not installed: $PY -m playwright install chromium"; exit 3; } ;;
      node) node -e 'require(process.argv[1]).chromium.launch({headless:true}).then(b=>b.close()).catch(()=>process.exit(1))' "$PWMOD" >/dev/null 2>&1 \
              || { echo "WEB=MISSING chromium not installed: npx playwright install chromium"; exit 3; } ;;
      *) echo "WEB=MISSING $HINT"; exit 3 ;;
    esac
    echo "WEB=OK runner=$r"; exit 0 ;;
  shot|audit) ;;
  ''|help|-h|--help) usage ;;
  *) echo "WEB=ERROR unknown verb '$VERB' (check | shot | audit)" >&2; exit 2 ;;
esac

URL="${1:-}"; NAME="${2:-}"; [ $# -ge 2 ] && shift 2 || usage
loopback_url "$URL" || die "only http://127.0.0.1, http://localhost or http://[::1] addresses (with an optional port) are allowed, not '$URL'"
safe_name "$NAME"
VPS=1440x900; [ "$VERB" = audit ] && VPS=1440x900,390x844
WAIT=500; FULL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --viewport)  [ "$VERB" = shot ] || usage; VPS="${2:-}"; shift 2 || usage ;;
    --viewports) [ "$VERB" = audit ] || usage; VPS="${2:-}"; shift 2 || usage ;;
    --wait-ms)   WAIT="${2:-}"; case "$WAIT" in ''|*[!0-9]*) die "bad --wait-ms '$WAIT'";; esac; [ "$WAIT" -le 60000 ] || die "--wait-ms at most 60000"; shift 2 ;;
    --full-page) [ "$VERB" = shot ] || usage; FULL=1; shift ;;
    *) die "unknown option '$1'" ;;
  esac
done
IFS=, read -r -a _V <<< "$VPS"; [ "${#_V[@]}" -ge 1 ] && [ "${#_V[@]}" -le 4 ] || die "1 to 4 viewports"
for v in "${_V[@]}"; do vp_ok "$v"; done
[ "$VERB" = shot ] && [ "${#_V[@]}" -ne 1 ] && die "shot takes one --viewport"

if [ "$VERB" = shot ]; then
  safe_out "$OUT/$NAME.png"; TMPL="$OUT/$NAME.png"
else
  DIR="$OUT/$NAME"; safe_out "$DIR"; rm -rf -- "$DIR"; mkdir -p "$DIR" || die "cannot create $DIR"   # stale shots never survive a re-run
  FULL=1; TMPL="$DIR/{vp}.png"
fi
[ -n "${WEB_PLAYWRIGHT_CMD:-}" ] || find_runner
res="$(drive "$URL" "$TMPL" "$VPS" "$WAIT" "$FULL" 2>&1)"; rc=$?
shots=0; errs=0; ovf=0; brk=0; unl=0
while IFS= read -r l; do
  case "$l" in
    SHOT\ *) f="$(printf '%s' "$l" | cut -d' ' -f2)"; [ -f "$f" ] && shots=$((shots+1))
             for k in console pageerr failed blocked; do errs=$((errs + $(num "$l" $k))); done
             ovf=$((ovf + $(num "$l" overflow))); brk=$((brk + $(num "$l" broken))); unl=$((unl + $(num "$l" unlabeled)))
             echo "${l#SHOT }" ;;
    ERR\ *) echo "${l#ERR }" >&2 ;;
  esac
done <<< "$res"
if [ $rc -ne 0 ] || [ $shots -eq 0 ]; then
  [ $rc -eq 0 ] && printf '%s\n' "$res" | tail -3 >&2
  st=ERROR
elif [ $((errs + ovf + brk)) -gt 0 ]; then st=FAIL; else st=PASS; fi
[ $unl -gt 0 ] && echo "note: $unl visible control(s) without an accessible name or text (judge them in the report)"
if [ "$VERB" = shot ]; then
  echo "WEB=$st name=$NAME shots=$shots errors=$errs overflow=$ovf broken_imgs=$brk unlabeled=$unl file=$OUT/$NAME.png"
else
  echo "WEB=$st name=$NAME shots=$shots errors=$errs overflow=$ovf broken_imgs=$brk dir=$OUT/$NAME"
fi
case "$st" in PASS) exit 0 ;; FAIL) exit 1 ;; *) exit 3 ;; esac
