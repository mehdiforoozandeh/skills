#!/bin/bash
# afk.sh - away-from-keyboard state for one Claude Code session.
#
# The agent runs:
#   afk.sh on                start AFK for this session
#   afk.sh wait "<what>"     a background job or agent will wake the session; let the
#                            next stop through once
#   afk.sh blocked "<what>"  nothing is left that does not need the user; let stops through
#   afk.sh off | status
# Hooks run (with the hook JSON on stdin):
#   afk.sh hook-stop         Stop: while AFK, block the stop and send the agent back to work
#   afk.sh hook-prompt       UserPromptSubmit: the user is back, so AFK ends
#
# State: ~/.claude/afk/<session id>, one key=value per line. Session id comes from the
# hook JSON or from $CLAUDE_CODE_SESSION_ID.
set -uo pipefail
DIR="$HOME/.claude/afk"; CAP="${AFK_CAP:-100}"
cmd="${1:-status}"; shift || true

IN=""
get() { sed -n "s/^$1=//p" "$F" 2>/dev/null | tail -1; }
put() {
  mkdir -p "$DIR"; touch "$F"
  grep -v "^$1=" "$F" > "$F.tmp" 2>/dev/null; echo "$1=$2" >> "$F.tmp"; mv "$F.tmp" "$F"
}
now() { date -u +%Y-%m-%dT%H:%MZ; }

case "$cmd" in
  hook-stop|hook-prompt) IN=$(cat); SID=$(jq -r '.session_id // empty' <<<"$IN" 2>/dev/null) ;;
  *) SID="${CLAUDE_CODE_SESSION_ID:-}" ;;
esac
[ -n "$SID" ] || { [[ "$cmd" == hook-* ]] && exit 0; echo "afk: no session id" >&2; exit 2; }
F="$DIR/$SID"

case "$cmd" in
  on)
    mkdir -p "$DIR"; : > "$F"
    put since "$(now)"; put state working; put stops 0
    echo "AFK on for session $SID since $(get since). Stops will be sent back to work until 'afk.sh blocked' or the user's next message."
    grep -q 'afk.sh hook-stop' "$HOME/.claude/settings.json" 2>/dev/null \
      || echo "WARNING: the AFK Stop hook is not in ~/.claude/settings.json, so AFK ends when this turn ends. Tell the user." ;;
  wait)
    [ -f "$F" ] || { echo "afk: not AFK"; exit 0; }
    put state waiting; put note "$*"; echo "AFK: the next stop goes through once. Waiting on: $*" ;;
  blocked)
    [ -f "$F" ] || { echo "afk: not AFK"; exit 0; }
    put state blocked; put note "$*"; echo "AFK: blocked on the user. Stops go through. $*" ;;
  off) rm -f "$F"; echo "AFK off" ;;
  status) [ -f "$F" ] && cat "$F" || echo "not AFK" ;;
  hook-prompt)
    # A background-task wake-up or another agent's report is not the user coming back.
    p=$(jq -r '.prompt // ""' <<<"$IN" 2>/dev/null | sed 's/^[[:space:]]*//' | head -c 40)
    case "$p" in "<task-notification"*|"<agent-message"*|"<side-sessions"*|"<ci-monitor"*|"<system-reminder"*) exit 0 ;; esac
    rm -f "$F" ;;
  hook-stop)
    [ -f "$F" ] || exit 0
    state=$(get state); n=$(get stops); n=${n:-0}
    case "$state" in
      blocked|capped) exit 0 ;;
      waiting) put state working; put stops 0; exit 0 ;;
    esac
    if [ "$n" -ge "$CAP" ]; then
      put state capped
      jq -n --arg r "AFK: $CAP returns to work in a row without a wait or a block. Stop now. Write the report, say the cap was reached, and list what is left." '{decision:"block", reason:$r}'
      exit 0
    fi
    put stops $((n+1))
    jq -n --arg r "AFK ($((n+1))/$CAP): the user is away. Do not stop. Continue with the next action on the roadmap in the goals file that does not need the user; recenter first if you are unsure what it is. If a background job or agent will wake you, run: ~/.claude/skills/afk/scripts/afk.sh wait \"<what>\" and then stop. If every open action needs the user, run: ~/.claude/skills/afk/scripts/afk.sh blocked \"<what>\" and then write the report." '{decision:"block", reason:$r}' ;;
  *) echo "afk: unknown command '$cmd'" >&2; exit 2 ;;
esac
