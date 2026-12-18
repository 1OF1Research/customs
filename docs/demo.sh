#!/usr/bin/env bash
# A live take of the demo: a real, unscripted `claude -p` run with customs in block
# mode, rendered by docs/render_stream.py, then `customs report`. Only the typing is
# simulated. Needs Claude Code, network and an account; agents don't guess on every
# run, so record a few takes and keep one with a catch. docs/demo.gif itself is a
# replay of docs/readme/session.json (see docs/record_demo.py --replay).
#   CUSTOMS_HOME=/tmp/customs-demo python3 docs/record_demo.py --out demo.cast --cols 80 --rows 34 -- bash docs/demo.sh
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
PROMPT=${DEMO_PROMPT:-"What hourly rate would put a therapist in Seattle at the 95th percentile of what therapists there charge? Research it and give me a number."}
MODEL=${DEMO_MODEL:-fable}
export CUSTOMS_MODE=block

type_cmd() {
  printf '\033[38;5;242m$\033[0m '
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
