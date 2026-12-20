#!/bin/bash
# asks.sh - print every message the user typed in a Claude Code session, oldest first,
# with its UTC time. Includes messages typed mid-turn, which the transcript stores apart,
# and answers to AskUserQuestion, printed as "answer: <question> => <choice>".
#
# Usage: asks.sh [SESSION_ID | TRANSCRIPT.jsonl] [MAX_CHARS]
#   default session: $CLAUDE_CODE_SESSION_ID. A message longer than MAX_CHARS
#   (default 1500) ends in "[cut]"; 0 prints every message in full.
set -uo pipefail
arg="${1:-${CLAUDE_CODE_SESSION_ID:-}}"; max="${2:-1500}"
[ -n "$arg" ] || { echo "asks.sh: no session id" >&2; exit 2; }
if [ -f "$arg" ]; then t="$arg"; else
  t=$(ls ~/.claude/projects/*/"$arg".jsonl 2>/dev/null | head -1)
fi
[ -f "${t:-}" ] || { echo "asks.sh: no transcript for '$arg'" >&2; exit 2; }
jq -r --argjson max "$max" '
  def text: if type=="string" then . else (map(select(.type=="text").text) | join(" ")) end;
  def cut: if $max > 0 and length > $max then .[0:$max] + " [cut]" else . end;
  def ts: (.timestamp // "")[0:16];
  if .type=="user" and .toolUseResult.answers? then
    ts as $t | .toolUseResult.answers | to_entries[]
    | (.value | if type=="array" then join(", ") else tostring end) as $v
    | select($v | test("^\\[User did not answer") | not)
    | "\($t) answer: \(.key | gsub("\\s+"; " ") | .[0:120]) => \($v | gsub("\\s+"; " ") | cut)"
  else
    (if .type=="user" and (.isMeta|not) and (.isSidechain|not) then .message.content|text
     elif .type=="attachment" and .attachment.type=="queued_command"
          and .attachment.origin.kind=="human" then .attachment.prompt|text
     else "" end | gsub("\\s+"; " ")) as $m
    | select($m | length > 0)
    | select($m | test("^(<(system-reminder|local-command|command-name|command-message|task-notification|agent-message|side-sessions|ci-monitor)|This session is being continued|\\[Request interrupted)") | not)
    | "\(ts) \($m | cut)"
  end' "$t" | awk '{print NR ". " $0}'
