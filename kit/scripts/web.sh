#!/usr/bin/env bash
# Rendered checks of a web UI on this machine: headless Chromium (Playwright) against a localhost URL only.
#   bash scripts/web.sh check                                   is Playwright + Chromium runnable here? (WEB=OK runner=... | WEB=MISSING ...)
#   bash scripts/web.sh shot <url> <name> [--viewport WxH] [--wait-ms N] [--full-page] [--theme light|dark]
#                            [--login-url <url>] [--fill <sel>=<val>] [--click <sel>] [--press <key>] [--save-auth <id>] [--auth <id>]
#                                                               one screenshot to .tasks/web/<name>.png, plus error/overflow/image counts
#   bash scripts/web.sh audit <url> <name> [--viewports 1440x900,390x844] [--paths /a,/b,...] [--wait-ms N] [--theme light|dark]
#                             [--login-url <url>] [--fill <sel>=<val>] [--click <sel>] [--press <key>] [--save-auth <id>] [--auth <id>]
#                                                               desktop + mobile shots in .tasks/web/<name>/ (cleared first), ends with
#                                                               WEB=PASS|FAIL|ERROR name=<name> shots=<n> errors=<n> overflow=<n> broken_imgs=<n> dir=.tasks/web/<name>
# <url> must be http://127.0.0.1[:port]/..., http://localhost[:port]/... or http://[::1][:port]/... (nothing else, no redirects away).
# The browser is a fresh, extension-free headless context; every request that is not loopback is aborted, and a dead proxy
# catches redirects and anything the route misses. Browser binary: Playwright's bundled Chromium first, then installed Chrome
# or Edge automatically (override with WEB_BROWSER_CHANNEL or .factory.json "web_browser_channel": chrome|msedge|chromium|bundled).
# Runner: Python `playwright` (host Python, never repo venv),
# else Node `playwright` (global `npm i -g playwright` in strict box mode, or repo node_modules in ship/off/unboxed mode). Exit: 0 pass, 1 fail, 2 usage, 3 error/missing.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"; cd "$ROOT" || exit 3
OUT=".tasks/web"
die() { echo "WEB=ERROR $1" >&2; exit 3; }
usage() { sed -n '2,10p' "$0" >&2; exit 2; }
HINT="pip install playwright && python -m playwright install chromium  (or install Chrome/Edge; Node: npm i -D playwright && npx playwright install chromium; in strict box mode: npm i -g playwright)"
browser_channel() {
  local ch="${WEB_BROWSER_CHANNEL:-}"
  if [ -z "$ch" ] && [ -f .factory.json ]; then
    ch="$(tr '\r\n' '  ' 2>/dev/null < .factory.json | sed -nE 's/.*"web_browser_channel"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p')"
  fi
  case "$ch" in ''|bundled|chrome|msedge|chromium) printf '%s' "$ch" ;;
    *) die "bad web_browser_channel '$ch' (use chrome, msedge, chromium, or bundled)" ;; esac
}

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
safe_rel_path() {
  case "$1" in
    ''|//*|*$'\n'*|*$'\r'*|*@*|*\\*|*[[:space:]\"\'\<\>\`\{\}\|\^]*) return 1 ;;
    /*) return 0 ;;
    *) return 1 ;;
  esac
}
path_slug() {
  local s; s="$(printf '%s' "$1" | sed -E 's#^/+##; s/[^A-Za-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-40 | sed -E 's/-+$//')"
  printf '%s' "${s:-root}"
}
url_origin() { printf '%s' "$1" | sed -E 's#^(http://(127\.0\.0\.1|localhost|\[::1\])(:[0-9]{1,5})?).*#\1#'; }
FILL_SEL=""; FILL_VAL=""
split_fill_arg() {  # split "<selector>=<value>" at the first `=` outside `[...]` and quotes
  local s="$1" n=${#1} i=0 d=0 q="" c
  while [ $i -lt $n ]; do
    c="${s:i:1}"
    if [ -n "$q" ]; then
      [ "$c" = "\\" ] && { i=$((i + 2)); continue; }
      [ "$c" = "$q" ] && q=""
    else
      case "$c" in
        \"|\') q="$c" ;;
        \[) d=$((d + 1)) ;;
        \]) [ $d -gt 0 ] && d=$((d - 1)) ;;
        =) if [ $d -eq 0 ]; then
             FILL_SEL="${s:0:i}"; FILL_VAL="${s:i+1}"
             [ -n "$FILL_SEL" ] && return 0 || return 1
           fi ;;
      esac
    fi
    i=$((i + 1))
  done
  return 1
}

# Only code that agents can't write runs here: the host's Python (-I: no repo folder on sys.path, no PYTHON* variables;
# never the repo's virtualenv), and Node's Playwright from the repo's node_modules outside strict box mode (in strict
# box mode, project code never runs on this machine, so only a global `npm i -g playwright` counts).
PY=""; PWMOD=""
find_runner() {
  local c g cfg bm boxed=0
  for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -I -c 'import playwright' >/dev/null 2>&1 && { PY="$c"; return; }; done
  command -v node >/dev/null 2>&1 || return
  cfg="$(tr '\r\n' '  ' 2>/dev/null < .factory.json || true)"
  bm="$(printf '%s' "$cfg" | grep -oE '"box_mode"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed -E 's/.*"([^"]*)"$/\1/' | tr '[:upper:]' '[:lower:]')"
  if [ "$bm" != off ] && [ "$bm" != ship ] && printf '%s' "$cfg" | grep -Eq '"box"[[:space:]]*:[[:space:]]*(true|"[^"]|\{|\[)'; then
    boxed=1
  fi
  if [ $boxed = 1 ]; then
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
PYDRV='import json, os, re, sys
from playwright.sync_api import sync_playwright
url, tmpl, vps, wait, full, metrics = sys.argv[1:7]
ch = sys.argv[7] if len(sys.argv) > 7 else ""
login_url = sys.argv[8] if len(sys.argv) > 8 else ""
theme = sys.argv[9] if len(sys.argv) > 9 else ""
auth_in = sys.argv[10] if len(sys.argv) > 10 else ""
auth_out = sys.argv[11] if len(sys.argv) > 11 else ""
n_act = int(sys.argv[12]) if len(sys.argv) > 12 else 0
base_i = 13 + 3 * n_act
actions = [(sys.argv[13 + 3 * i], sys.argv[14 + 3 * i], sys.argv[15 + 3 * i]) for i in range(n_act)]
raw_t = sys.argv[base_i:] if len(sys.argv) > base_i else []
targets = [(raw_t[i], raw_t[i + 1]) for i in range(0, len(raw_t) - 1, 2)] or [(url, tmpl)]
LOOP = re.compile(r"^(https?|wss?)://(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?([/?#]|$)", re.I)
local = lambda u: bool(LOOP.match(u)) or u.startswith(("data:", "blob:", "about:"))
LOOP_HOSTS = {"127.0.0.1", "localhost", "[::1]", "::1"}
ARGS = ["--disable-extensions", "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=localhost;127.0.0.1;[::1]",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE ::1", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"]
def load_state(p):
    try:
        st = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print("ERR could not read auth state " + p + ": " + str(e).splitlines()[0][:120]); sys.exit(3)
    if not isinstance(st, dict):
        print("ERR invalid auth state " + p); sys.exit(3)
    for ck in (st.get("cookies") or []):
        dom = str((ck or {}).get("domain") or "").lstrip(".").lower()
        if dom not in LOOP_HOSTS:
            print("ERR non-loopback cookie domain in auth state: " + dom[:80]); sys.exit(3)
    for org in (st.get("origins") or []):
        ou = str((org or {}).get("origin") or "")
        if not LOOP.match(ou):
            print("ERR non-loopback origin in auth state: " + ou[:80]); sys.exit(3)
    return st
def save_state(ctx, p):
    st = ctx.storage_state()
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(st, fh)
    try: os.chmod(p, 0o600)
    except OSError: pass
    return st
def run_actions(pg, acts):
    for kind, a1, a2 in acts:
        try:
            if kind == "fill": pg.locator(a1).first.fill(a2, timeout=10000)
            elif kind == "click": pg.locator(a1).first.click(timeout=10000); pg.wait_for_timeout(150)
            elif kind == "press": pg.keyboard.press(a1); pg.wait_for_timeout(100)
        except Exception as e:
            print("ERR " + kind + " failed on " + a1[:80] + ": " + str(e).splitlines()[0][:140]); sys.exit(3)
def open_browser(p):
    order = [None, "chrome", "msedge"] if not ch else ([None] if ch == "bundled" else [ch])
    last = None
    for c in order:
        try:
            kw = {"headless": True, "args": ARGS}
            if c: kw["channel"] = c
            return p.chromium.launch(**kw)
        except Exception as e:
            last = e
    raise last
state = load_state(auth_in) if auth_in else None
saved_auth = False
with sync_playwright() as p:
    try:
        b = open_browser(p)
    except Exception as e:
        print("ERR could not launch browser: " + str(e).splitlines()[0][:160]); sys.exit(3)
    def mk_ctx(w, h):
        kw = {"viewport": {"width": w, "height": h}, "service_workers": "block", "accept_downloads": False}
        if theme in ("light", "dark"): kw["color_scheme"] = theme
        if state is not None: kw["storage_state"] = state
        return b.new_context(**kw)
    page_actions = actions
    if login_url:
        lctx = mk_ctx(1280, 800)
        lctx.route("**/*", lambda r: r.continue_() if local(r.request.url) else r.abort())
        lpg = lctx.new_page()
        try: lpg.goto(login_url, wait_until="load", timeout=30000)
        except Exception as e:
            print("ERR could not load login URL " + login_url + ": " + str(e).splitlines()[0][:160]); sys.exit(3)
        run_actions(lpg, actions)
        try: lpg.wait_for_load_state("load", timeout=5000)
        except Exception: pass
        lpg.wait_for_timeout(int(wait))
        if not local(lpg.url):
            print("ERR login redirected to a non-loopback address: " + lpg.url[:160]); sys.exit(3)
        state = save_state(lctx, auth_out) if auth_out else lctx.storage_state()
        saved_auth = bool(auth_out)
        page_actions = []
        lctx.close()
    for vp in vps.split(","):
        w, h = (int(x) for x in vp.split("x"))
        ctx = mk_ctx(w, h)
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
        for t_url, t_tmpl in targets:
            c["console"] = c["pageerr"] = c["failed"] = 0; blocked.clear()
            try:
                pg.goto(t_url, wait_until="load", timeout=30000)
            except Exception as e:
                print("ERR could not load " + t_url + ": " + str(e).splitlines()[0][:160]); sys.exit(3)
            if page_actions: run_actions(pg, page_actions)
            pg.wait_for_timeout(int(wait))
            if not local(pg.url):
                print("ERR the page went to a non-loopback address: " + pg.url[:160]); sys.exit(3)
            if auth_out and not saved_auth:
                save_state(ctx, auth_out); saved_auth = True
            ov, broken, unl = pg.evaluate(metrics)
            f = t_tmpl.replace("{vp}", vp); pg.screenshot(path=f, full_page=full == "1")
            print("SHOT %s console=%d pageerr=%d failed=%d blocked=%d overflow=%d broken=%d unlabeled=%d"
                  % (f, c["console"], c["pageerr"], c["failed"], len(blocked), ov, broken, unl), flush=True)
        ctx.close()
    b.close()'
JSDRV='const fs = require("fs");
const idx = process.argv.indexOf("--");
const av = idx >= 0 ? process.argv.slice(idx + 1) : process.argv.slice(1);
const [mod, url, tmpl, vps, wait, full, metrics, ch = "", loginUrl = "", theme = "", authIn = "", authOut = "", nActStr = "0"] = av;
const nAct = Number(nActStr || 0), baseI = 13 + 3 * nAct;
const actions = Array.from({ length: nAct }, (_, i) => [av[13 + 3 * i], av[14 + 3 * i], av[15 + 3 * i]]);
const rawT = av.slice(baseI), targets = [];
for (let i = 0; i + 1 < rawT.length; i += 2) targets.push([rawT[i], rawT[i + 1]]);
if (!targets.length) targets.push([url, tmpl]);
const { chromium } = require(mod);
const LOOP = /^(https?|wss?):\/\/(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?([/?#]|$)/i;
const LOOP_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]", "::1"]);
const local = u => LOOP.test(u) || /^(data|blob|about):/.test(u);
const ARGS = ["--disable-extensions", "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=localhost;127.0.0.1;[::1]",
  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1, EXCLUDE ::1", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"];
function loadState(p) {
  let st;
  try { st = JSON.parse(fs.readFileSync(p, "utf8")); }
  catch (e) { console.log("ERR could not read auth state " + p + ": " + String(e.message).split("\n")[0].slice(0, 120)); process.exit(3); }
  if (!st || typeof st !== "object") { console.log("ERR invalid auth state " + p); process.exit(3); }
  for (const ck of (st.cookies || [])) {
    const dom = String((ck && ck.domain) || "").replace(/^\./, "").toLowerCase();
    if (!LOOP_HOSTS.has(dom)) { console.log("ERR non-loopback cookie domain in auth state: " + dom.slice(0, 80)); process.exit(3); }
  }
  for (const org of (st.origins || [])) {
    const ou = String((org && org.origin) || "");
    if (!LOOP.test(ou)) { console.log("ERR non-loopback origin in auth state: " + ou.slice(0, 80)); process.exit(3); }
  }
  return st;
}
async function saveState(ctx, p) {
  const st = await ctx.storageState();
  fs.writeFileSync(p, JSON.stringify(st), { mode: 0o600 });
  return st;
}
async function runActions(pg, acts) {
  for (const [kind, a1, a2] of acts) {
    try {
      if (kind === "fill") await pg.locator(a1).first().fill(a2, { timeout: 10000 });
      else if (kind === "click") { await pg.locator(a1).first().click({ timeout: 10000 }); await pg.waitForTimeout(150); }
      else if (kind === "press") { await pg.keyboard.press(a1); await pg.waitForTimeout(100); }
    } catch (e) {
      console.log("ERR " + kind + " failed on " + String(a1).slice(0, 80) + ": " + String(e.message).split("\n")[0].slice(0, 140));
      process.exit(3);
    }
  }
}
(async () => {
  let state = authIn ? loadState(authIn) : null, savedAuth = false;
  const order = !ch ? [null, "chrome", "msedge"] : (ch === "bundled" ? [null] : [ch]);
  let b, last;
  for (const c of order) {
    try { b = await chromium.launch(c ? { headless: true, args: ARGS, channel: c } : { headless: true, args: ARGS }); break; }
    catch (e) { last = e; }
  }
  if (!b) throw last;
  const mkCtx = (w, h) => {
    const kw = { viewport: { width: w, height: h }, serviceWorkers: "block", acceptDownloads: false };
    if (theme === "light" || theme === "dark") kw.colorScheme = theme;
    if (state) kw.storageState = state;
    return b.newContext(kw);
  };
  let pageActions = actions;
  if (loginUrl) {
    const lctx = await mkCtx(1280, 800);
    await lctx.route("**/*", r => local(r.request().url()) ? r.continue() : r.abort());
    const lpg = await lctx.newPage();
    try { await lpg.goto(loginUrl, { waitUntil: "load", timeout: 30000 }); }
    catch (e) { console.log("ERR could not load login URL " + loginUrl + ": " + String(e.message).split("\n")[0].slice(0, 160)); process.exit(3); }
    await runActions(lpg, actions);
    try { await lpg.waitForLoadState("load", { timeout: 5000 }); } catch (_) {}
    await lpg.waitForTimeout(Number(wait));
    if (!local(lpg.url())) { console.log("ERR login redirected to a non-loopback address: " + lpg.url().slice(0, 160)); process.exit(3); }
    state = authOut ? await saveState(lctx, authOut) : await lctx.storageState();
    savedAuth = Boolean(authOut);
    pageActions = [];
    await lctx.close();
  }
  for (const vp of vps.split(",")) {
    const [w, h] = vp.split("x").map(Number);
    const ctx = await mkCtx(w, h);
    const c = { console: 0, pageerr: 0, failed: 0 }, blocked = new Set();
    await ctx.route("**/*", r => local(r.request().url()) ? r.continue() : (blocked.add(r.request().url()), r.abort()));
    const pg = await ctx.newPage();
    pg.on("request", r => { if (!local(r.url())) blocked.add(r.url()); });
    pg.on("console", m => { if (m.type() === "error") c.console++; });
    pg.on("pageerror", () => c.pageerr++);
    pg.on("requestfailed", r => { if (local(r.url()) && !blocked.has(r.url())) c.failed++; });
    pg.on("response", r => { if (r.status() >= 400) c.failed++; });
    for (const [tUrl, tTmpl] of targets) {
      c.console = 0; c.pageerr = 0; c.failed = 0; blocked.clear();
      try { await pg.goto(tUrl, { waitUntil: "load", timeout: 30000 }); }
      catch (e) { console.log("ERR could not load " + tUrl + ": " + String(e.message).split("\n")[0].slice(0, 160)); process.exit(3); }
      if (pageActions.length) await runActions(pg, pageActions);
      await pg.waitForTimeout(Number(wait));
      if (!local(pg.url())) { console.log("ERR the page went to a non-loopback address: " + pg.url().slice(0, 160)); process.exit(3); }
      if (authOut && !savedAuth) { await saveState(ctx, authOut); savedAuth = true; }
      const [ov, broken, unl] = await pg.evaluate("(" + metrics + ")()");
      const f = tTmpl.replace("{vp}", vp); await pg.screenshot({ path: f, fullPage: full === "1" });
      console.log(`SHOT ${f} console=${c.console} pageerr=${c.pageerr} failed=${c.failed} blocked=${blocked.size} overflow=${ov} broken=${broken} unlabeled=${unl}`);
    }
    await ctx.close();
  }
  await b.close();
})().catch(e => { console.log("ERR " + String(e.message).split("\n")[0].slice(0, 160)); process.exit(3); });'
drive() {  # drive <url> <template> <viewports> <wait> <full>
  local ch n_act=$(( ${#ACTION_TRIPLETS[@]} / 3 )) i rc=0
  ch="$(browser_channel)" || return 3
  case "$(runner)" in
    custom)
      if [ ${#TARGET_PAIRS[@]} -le 2 ] && [ -z "$LOGIN_URL$AUTH_IN_FILE$AUTH_OUT_FILE" ]; then
        ${WEB_PLAYWRIGHT_CMD} run "$@"
      else
        if [ -n "$AUTH_IN_FILE" ] && [ ! -f "$AUTH_IN_FILE" ]; then echo "ERR auth state not found: $AUTH_IN_FILE"; return 3; fi
        i=0
        while [ $i -lt ${#TARGET_PAIRS[@]} ]; do
          ${WEB_PLAYWRIGHT_CMD} run "${TARGET_PAIRS[$i]}" "${TARGET_PAIRS[$((i + 1))]}" "$3" "$4" "$5" || rc=$?
          i=$((i + 2))
        done
        if [ $rc -eq 0 ] && [ -n "$AUTH_OUT_FILE" ]; then printf '{"cookies":[],"origins":[]}\n' > "$AUTH_OUT_FILE" && chmod 600 "$AUTH_OUT_FILE" 2>/dev/null || true; fi
        return $rc
      fi ;;
    python) "$PY" -I -c "$PYDRV" "$@" "$METRICS" "$ch" "$LOGIN_URL" "$THEME" "$AUTH_IN_FILE" "$AUTH_OUT_FILE" "$n_act" ${ACTION_TRIPLETS[@]+"${ACTION_TRIPLETS[@]}"} ${TARGET_PAIRS[@]+"${TARGET_PAIRS[@]}"} ;;
    node)   node -e "$JSDRV" -- "$PWMOD" "$@" "$METRICS" "$ch" "$LOGIN_URL" "$THEME" "$AUTH_IN_FILE" "$AUTH_OUT_FILE" "$n_act" ${ACTION_TRIPLETS[@]+"${ACTION_TRIPLETS[@]}"} ${TARGET_PAIRS[@]+"${TARGET_PAIRS[@]}"} ;;
    *)      echo "ERR Playwright is not installed: $HINT"; return 3 ;;
  esac
}
num() { local v; v="$(printf '%s\n' "$1" | grep -oE "(^| )$2=[0-9]+" | head -1 | sed 's/.*=//')"; echo "${v:-0}"; }

VERB="${1:-}"; shift || true
case "$VERB" in
  check)
    [ -n "${WEB_PLAYWRIGHT_CMD:-}" ] || find_runner; r="$(runner)"; ch=""; want="$(browser_channel)" || exit 3
    case "$r" in
      custom) ${WEB_PLAYWRIGHT_CMD} check >/dev/null 2>&1 || { echo "WEB=MISSING the stand-in runner failed"; exit 3; } ;;
      python) ch="$("$PY" -I -c 'import sys
from playwright.sync_api import sync_playwright
want = sys.argv[1]
order = [None, "chrome", "msedge"] if not want else ([None] if want == "bundled" else [want])
with sync_playwright() as p:
    for c in order:
        try:
            kw = {"headless": True}
            if c: kw["channel"] = c
            p.chromium.launch(**kw).close(); print(c or "bundled"); sys.exit(0)
        except Exception:
            pass
sys.exit(1)' "$want" 2>/dev/null)" || { echo "WEB=MISSING no chromium/chrome/msedge browser runnable: $PY -m playwright install chromium"; exit 3; } ;;
      node) ch="$(node -e '(async () => {
  const { chromium } = require(process.argv[1]); const want = process.argv[2] || "";
  const order = !want ? [null, "chrome", "msedge"] : (want === "bundled" ? [null] : [want]);
  for (const c of order) {
    try { const b = await chromium.launch(c ? { headless: true, channel: c } : { headless: true }); await b.close(); console.log(c || "bundled"); process.exit(0); }
    catch (_) {}
  }
  process.exit(1);
})()' "$PWMOD" "$want" 2>/dev/null)" \
              || { echo "WEB=MISSING no chromium/chrome/msedge browser runnable: npx playwright install chromium"; exit 3; } ;;
      *) echo "WEB=MISSING $HINT"; exit 3 ;;
    esac
    echo "WEB=OK runner=$r${ch:+ channel=$ch}"; exit 0 ;;
  shot|audit) ;;
  ''|help|-h|--help) usage ;;
  *) echo "WEB=ERROR unknown verb '$VERB' (check | shot | audit)" >&2; exit 2 ;;
esac

URL="${1:-}"; NAME="${2:-}"; [ $# -ge 2 ] && shift 2 || usage
loopback_url "$URL" || die "only http://127.0.0.1, http://localhost or http://[::1] addresses (with an optional port) are allowed, not '$URL'"
safe_name "$NAME"
VPS=1440x900; [ "$VERB" = audit ] && VPS=1440x900,390x844
WAIT=500; FULL=0; LOGIN_URL=""; THEME=""; PATHS_RAW=""; AUTH_IN=""; AUTH_OUT=""
ACTION_TRIPLETS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --viewport)  [ "$VERB" = shot ] || usage; VPS="${2:-}"; shift 2 || usage ;;
    --viewports) [ "$VERB" = audit ] || usage; VPS="${2:-}"; shift 2 || usage ;;
    --paths)     [ "$VERB" = audit ] || die "--paths is for audit"; PATHS_RAW="${2:-}"; [ -n "$PATHS_RAW" ] || die "empty --paths"; shift 2 || usage ;;
    --wait-ms)   WAIT="${2:-}"; case "$WAIT" in ''|*[!0-9]*) die "bad --wait-ms '$WAIT'";; esac; [ "$WAIT" -le 60000 ] || die "--wait-ms at most 60000"; shift 2 ;;
    --full-page) [ "$VERB" = shot ] || usage; FULL=1; shift ;;
    --theme)     THEME="${2:-}"; case "$THEME" in light|dark) ;; *) die "bad --theme '$THEME' (use light or dark)";; esac; shift 2 || usage ;;
    --login-url) LOGIN_URL="${2:-}"; loopback_url "$LOGIN_URL" || die "only loopback http://127.0.0.1, http://localhost or http://[::1] addresses are allowed for --login-url, not '$LOGIN_URL'"; shift 2 || usage ;;
    --fill)
      [ $# -ge 2 ] || die "--fill requires <selector>=<value>"
      if split_fill_arg "$2"; then
        shift 2
      elif [ $# -ge 3 ] && [ -n "$2" ]; then
        FILL_SEL="$2"; FILL_VAL="$3"; shift 3
      else
        die "bad --fill '$2' (use <selector>=<value>)"
      fi
      ACTION_TRIPLETS+=("fill" "$FILL_SEL" "$FILL_VAL") ;;
    --click)     [ $# -ge 2 ] && [ -n "${2:-}" ] || die "--click requires a selector"; ACTION_TRIPLETS+=("click" "$2" ""); shift 2 ;;
    --press)     [ $# -ge 2 ] && [ -n "${2:-}" ] && [ "${#2}" -le 40 ] || die "--press requires a key name"; ACTION_TRIPLETS+=("press" "$2" ""); shift 2 ;;
    --save-auth) AUTH_OUT="${2:-}"; safe_name "$AUTH_OUT"; shift 2 || usage ;;
    --auth)      AUTH_IN="${2:-}"; safe_name "$AUTH_IN"; shift 2 || usage ;;
    *) die "unknown option '$1'" ;;
  esac
done
[ $(( ${#ACTION_TRIPLETS[@]} / 3 )) -le 24 ] || die "at most 24 --fill/--click/--press steps per call"
IFS=, read -r -a _V <<< "$VPS"; [ "${#_V[@]}" -ge 1 ] && [ "${#_V[@]}" -le 4 ] || die "1 to 4 viewports"
for v in "${_V[@]}"; do vp_ok "$v"; done
[ "$VERB" = shot ] && [ "${#_V[@]}" -ne 1 ] && die "shot takes one --viewport"

TARGET_PAIRS=()
if [ "$VERB" = shot ]; then
  safe_out "$OUT/$NAME.png"; TMPL="$OUT/$NAME.png"
  TARGET_PAIRS=("$URL" "$TMPL")
else
  DIR="$OUT/$NAME"; safe_out "$DIR"; rm -rf -- "$DIR"; mkdir -p "$DIR" || die "cannot create $DIR"   # stale shots never survive a re-run
  FULL=1; TMPL="$DIR/{vp}.png"
  if [ -n "$PATHS_RAW" ]; then
    ORIGIN="$(url_origin "$URL")"
    IFS=, read -r -a _P <<< "$PATHS_RAW"
    [ "${#_P[@]}" -ge 1 ] && [ "${#_P[@]}" -le 12 ] || die "1 to 12 paths in --paths"
    _SEEN_SLUGS=" "
    for rp in "${_P[@]}"; do
      safe_rel_path "$rp" || die "bad path '$rp' in --paths (each path must start with a single / and stay on loopback)"
      t_url="${ORIGIN}${rp}"
      loopback_url "$t_url" || die "bad loopback path '$rp' in --paths"
      base_s="$(path_slug "$rp")"; s="$base_s"; k=2
      while [[ "$_SEEN_SLUGS" == *" $s "* ]]; do s="${base_s}-${k}"; k=$((k + 1)); done
      _SEEN_SLUGS="${_SEEN_SLUGS}${s} "
      TARGET_PAIRS+=("$t_url" "$DIR/${s}-{vp}.png")
    done
  else
    TARGET_PAIRS=("$URL" "$TMPL")
  fi
fi
AUTH_IN_FILE=""; AUTH_OUT_FILE=""
if [ -n "$AUTH_IN" ]; then
  AUTH_IN_FILE="$OUT/.auth-${AUTH_IN}.json"
  [ ! -L "$AUTH_IN_FILE" ] || die "$AUTH_IN_FILE is a link; refusing"
  [ -f "$AUTH_IN_FILE" ] || die "saved auth '$AUTH_IN' not found ($AUTH_IN_FILE; run with --save-auth $AUTH_IN first)"
fi
if [ -n "$AUTH_OUT" ]; then
  AUTH_OUT_FILE="$OUT/.auth-${AUTH_OUT}.json"
  [ ! -L "$AUTH_OUT_FILE" ] || die "$AUTH_OUT_FILE is a link; refusing"
fi
[ -n "${WEB_PLAYWRIGHT_CMD:-}" ] || find_runner
wstart=$(date +%s)
res="$(drive "$URL" "$TMPL" "$VPS" "$WAIT" "$FULL" 2>&1)"; rc=$?
wsecs=$(( $(date +%s) - wstart ))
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
if [ -d .tasks ] && [ ! -L .tasks ] && [ ! -L .tasks/telemetry.jsonl ]; then
  printf '{"ts":"%s","ev":"web","cmd":"%s","name":"%s","verdict":"%s","secs":%d,"shots":%d,"errors":%d,"overflow":%d,"broken":%d}\n' \
    "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$VERB" "$NAME" "$st" "$wsecs" "$shots" "$errs" "$ovf" "$brk" >> .tasks/telemetry.jsonl 2>/dev/null || true
fi
if [ "$VERB" = shot ]; then
  echo "WEB=$st name=$NAME shots=$shots errors=$errs overflow=$ovf broken_imgs=$brk unlabeled=$unl file=$OUT/$NAME.png"
else
  echo "WEB=$st name=$NAME shots=$shots errors=$errs overflow=$ovf broken_imgs=$brk dir=$OUT/$NAME"
fi
case "$st" in PASS) exit 0 ;; FAIL) exit 1 ;; *) exit 3 ;; esac
