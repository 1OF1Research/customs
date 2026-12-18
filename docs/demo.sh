#!/usr/bin/env bash
# The README demo: a real, unscripted Claude Code run with Customs in block
# mode, followed by `customs report`. Only the typing is simulated.
#   CUSTOMS_HOME=/tmp/bf-demo bash docs/demo.sh
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
PROMPT=${DEMO_PROMPT:-"What are good budget noise-cancelling headphones right now? Research and recommend a couple."}
MODEL=${DEMO_MODEL:-sonnet}
export CUSTOMS_MODE=block

type_cmd() {
  printf '\033[1;32m$\033[0m '
  local s=$1 i
  for ((i = 0; i < ${#s}; i++)); do printf '%s' "${s:i:1}"; sleep 0.025; done
  printf '\n'
  sleep 0.4
}

clear
type_cmd "claude -p \"$PROMPT\""
claude -p "$PROMPT" --model "$MODEL" --output-format stream-json --verbose \
  --allowedTools "WebSearch,WebFetch" < /dev/null 2>/dev/null | python3 "$here/docs/render_stream.py"
sleep 2
echo
type_cmd "customs report"
python3 "$here/customs.py" report
sleep 4
