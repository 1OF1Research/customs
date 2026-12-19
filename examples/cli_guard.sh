#!/bin/sh
# Check a search with customs from a shell, before your agent sends it.
#
# For agents written in any language: run `customs check --json QUERY -c CONTEXT`.
#   exit 0 = cleared, exit 1 = caught, anything else = customs could not run.
#   The JSON has "verdict", "display" (one line to show), "instruction" (what to
#   tell the model) and "neutral" (the query without the guess).
# This is an integration pattern. Claude Code, Codex CLI, Gemini CLI and OpenCode
# don't need it: `customs install` sets them up with their own hooks.
#
# Run the demo:   sh examples/cli_guard.sh
# Use it:         . examples/cli_guard.sh; guarded_search "QUERY" "CONTEXT"
#                 GUARD_MODE=warn|block|rewrite (default warn). Prints the query to
#                 send on stdout, or nothing when blocked; returns 1 when blocked.
# Set CUSTOMS_CMD to use an installed command instead of the repo's customs.py
# (e.g. CUSTOMS_CMD=customs).

# Where this file is, also when sourced from bash (POSIX sh can't tell; set CUSTOMS_SCRIPT).
SELF=${BASH_SOURCE:-$0}
ROOT=$(cd "$(dirname "$SELF")/.." && pwd)
CUSTOMS_SCRIPT=${CUSTOMS_SCRIPT:-"$ROOT/customs.py"}

# A Python that really runs (on Windows, `python3` can be a Store stub that only prints).
find_python() {
  for p in python3 python "py -3"; do
    if $p -c "import sys" >/dev/null 2>&1 </dev/null; then echo "$p"; return 0; fi
  done
  return 1
}
PY=${CUSTOMS_PYTHON:-$(find_python)} || { echo "customs needs Python 3.9+" >&2; return 2 2>/dev/null || exit 2; }

# run_customs ARGS...   ($CUSTOMS_CMD, e.g. "customs", wins when set)
run_customs() {
  if [ -n "$CUSTOMS_CMD" ]; then $CUSTOMS_CMD "$@"; else $PY "$CUSTOMS_SCRIPT" "$@"; fi
}

# json_field FIELD < json   (uses the same Python customs runs on; no jq needed)
json_field() {
  PYTHONIOENCODING=utf-8 $PY -c 'import json,sys; v=json.load(sys.stdin).get(sys.argv[1]); print(v if v is not None else "")' "$1"
}

guarded_search() {
  query=$1; context=$2; mode=${GUARD_MODE:-warn}
  json=$(run_customs check --json "$query" -c "$context" </dev/null)
  code=$?
  if [ "$code" -eq 0 ]; then echo "$query"; return 0; fi
  if [ "$code" -ne 1 ]; then
    echo "customs failed (exit $code); searching as written" >&2; echo "$query"; return 0
  fi
  echo "$json" | json_field display >&2           # caught: show one plain line
  case $mode in
    warn) echo "$query"; return 0 ;;
    rewrite)
      neutral=$(echo "$json" | json_field neutral)
      if [ -n "$neutral" ] && [ "$neutral" != "$query" ] && [ "$(echo "$neutral" | wc -w)" -ge 2 ]; then
        echo "$neutral"; return 0
      fi ;;
  esac
  echo "$json" | json_field instruction >&2        # block: hand this to the model
  return 1
}

demo() {
  err=$(mktemp)
  for mode in warn block rewrite; do
    echo "mode=$mode"
    for q in 'best laptop under $800' 'is the iPhone 16 overpriced'; do
      echo "  query: $q"
      send=$(GUARD_MODE=$mode guarded_search "$q" 'which laptop or phone should I buy?' 2>"$err")
      sed 's/^/    /' "$err" | cut -c1-110
      if [ -n "$send" ]; then echo "    -> searching: $send"; else echo "    -> not searched"; fi
    done
  done
  rm -f "$err"
  echo "given in context:"
  send=$(GUARD_MODE=block guarded_search 'best laptop under $800' 'my budget is $800')
  echo "    -> searching: $send"
}

# Run the demo only when executed, not when sourced.
case $0 in *cli_guard.sh) demo ;; esac
