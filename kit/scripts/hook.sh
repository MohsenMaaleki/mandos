#!/usr/bin/env bash
# Run a factory hook: bash hook.sh <guard|subagent_stop|session_state|stop|permission_denied>  (hook JSON on stdin).
# guard fails CLOSED for agents: no Python 3.9+, or an error in the check, refuses the agent's call (and
# settings.factory.json sets onFailure=block on it, so a crash or timeout of this script refuses it too).
# The leader's own calls and the other hooks fail open. The gate, git hooks and CI hold regardless.
SD="${FACTORY_LOCK_DIR:-${HOME:-.}/.factory}"; CACHE="$SD/hook-python"   # your own folder, not a shared temp folder another user can write
AGENT='"agent_id"[[:space:]]*:[[:space:]]*("[^"]|[-0-9[{t])'   # the key with a value; the same words inside a text arrive escaped (\"agent_id\")
PY="$(cat "$CACHE" 2>/dev/null)"
case "$PY" in python3|python|py) ;; *) PY="" ;; esac   # cache holds a bare name only; anything else is ignored
if [ -z "$PY" ] || ! command -v "$PY" >/dev/null 2>&1; then
  PY=""
  for c in python3 python py; do
    command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1 && { PY="$c"; break; }
  done
  [ -n "$PY" ] && ( umask 077; mkdir -p "$SD" && printf '%s' "$PY" > "$CACHE" ) 2>/dev/null
fi
if [ -z "$PY" ]; then
  if [ "${1:-}" = guard ]; then
    IN="$(cat)"
    if [[ "$IN" =~ $AGENT ]]; then printf '%s' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"[factory] no Python 3.9+ on PATH, so the guard cannot check this call; agent calls are refused until it is fixed (python scripts/factory.py doctor)"}}'; fi
  fi
  exit 0
fi
IN="$(cat)"
# factory.py's hook always exits 0 and fails closed for agents itself; a non-zero exit means it never ran (an
# interpreter older than 3.9 under the cached name, a broken install), and then an agent's guard call is refused.
FPY="$(dirname "${BASH_SOURCE[0]}")/factory.py"; command -v cygpath >/dev/null 2>&1 && FPY="$(cygpath -m "$FPY")"   # a Windows Python needs C:/..., also when MSYS_NO_PATHCONV is set
OUT="$(printf '%s' "$IN" | "$PY" -I "$FPY" hook "${1:-}" 2>>"${FACTORY_HOOK_LOG:-/dev/null}")"; rc=$?
if [ $rc -ne 0 ]; then
  rm -f "$CACHE" 2>/dev/null   # look for a working Python again next time
  if [ "${1:-}" = guard ]; then
    if [[ "$IN" =~ $AGENT ]]; then printf '%s' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"[factory] the guard could not run (Python failed to start the check), so this agent call is refused; the leader runs `python scripts/factory.py doctor`"}}'; fi
  fi
  exit 0   # whatever a Python that died printed is half an answer, or not JSON at all: nothing of it goes to Claude Code
fi
printf '%s' "$OUT"
exit 0
