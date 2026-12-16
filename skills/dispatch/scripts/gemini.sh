#!/bin/bash
# gemini.sh - run a Gemini agent (Antigravity CLI, `agy`) as a subagent of Claude Code.
#
# Usage: gemini.sh [-d DIR] [-m MODEL] [-b BRIEF_FILE] [-w] ["prompt text"]
#
#   -d DIR    the agent's workspace  (default: cwd)
#   -m MODEL  an ID from `agy models`            (default: gemini-4-hydrogen-medium)
#   -b FILE   put the contents of FILE before the prompt
#   -w        let it edit files and run sandboxed commands in DIR; use a worktree
#
# stdout: the answer.  stderr: one line of time and tokens, then any agy notices.
# Exit 0 on success, 1 on agent error or an empty answer, 2 on bad arguments.
#
# Read-only uses deny rules, not `--mode plan`. A tool that needs approval ends a
# headless run with an empty answer and status SUCCESS. A denied tool lets it go on.

set -uo pipefail

DIR="$PWD"; MODEL="gemini-4-hydrogen-medium"; BRIEF=""; WRITE=0
while getopts "d:m:b:wh" opt; do
  case "$opt" in
    d) DIR="$OPTARG" ;;
    m) MODEL="$OPTARG" ;;
    b) BRIEF="$OPTARG" ;;
    w) WRITE=1 ;;
    h) sed -n '2,16p' "$0"; exit 0 ;;
    *) exit 2 ;;
  esac
done
shift $((OPTIND - 1))

PROMPT="$*"
if [ -n "$BRIEF" ]; then
  [ -r "$BRIEF" ] || { echo "gemini: cannot read brief file '$BRIEF'" >&2; exit 2; }
  PROMPT="$(cat "$BRIEF")

$PROMPT"
fi
[ -n "${PROMPT//[[:space:]]/}" ] || { echo "gemini: empty prompt" >&2; exit 2; }
[ -d "$DIR" ] || { echo "gemini: no such directory '$DIR'" >&2; exit 2; }
command -v agy >/dev/null || { echo "gemini: agy not on PATH" >&2; exit 2; }

# The agent can read outside DIR, and what it reads goes to Google. Deny the private paths.
DENY=()
for p in .ssh .aws .config .gnupg .netrc .git-credentials .zshrc .zprofile .zsh_history \
         Library .claude/projects .claude/skills/hpc-workspace .claude/skills/slurm-hpc; do
  DENY+=("read_file($HOME/$p)")
done
MODE=(--mode auto --sandbox)
[ "$WRITE" -eq 1 ] || { MODE=(); DENY+=("write_file(*)" "command(*)"); }
SETTINGS=$(jq -cn '{permissions: {deny: $ARGS.positional}}' --args "${DENY[@]}")

ERR=$(mktemp); trap 'rm -f "$ERR"' EXIT
OUT=$(cd "$DIR" && agy -p "$PROMPT" --model "$MODEL" --output-format json \
        --settings "$SETTINGS" ${MODE[@]+"${MODE[@]}"} </dev/null 2>"$ERR")
ANSWER=$(jq -r '.response // ""' <<<"$OUT" 2>/dev/null)

jq -r --arg m "$MODEL" '"gemini[\($m)] \(.duration_seconds|round)s · in \(.usage.input_tokens) (cache \(.usage.cache_read_tokens)) out \(.usage.output_tokens) · \(.status) · \(.conversation_id)"' <<<"$OUT" >&2 2>/dev/null
cat "$ERR" >&2

if [ "$(jq -r '.status' <<<"$OUT" 2>/dev/null)" != "SUCCESS" ] || [ -z "${ANSWER//[[:space:]]/}" ]; then
  echo "gemini: no answer" >&2
  jq -r '.error // empty' <<<"$OUT" >&2 2>/dev/null
  exit 1
fi
printf '%s\n' "$ANSWER"
