#!/bin/sh
# Start customs.py with a real Python 3.9+ on macOS, Linux and Windows (Git Bash).
# Used by the Claude Code plugin. The interpreter found is cached, so later
# calls start Python directly. If no Python is found, it does nothing: a
# missing Python must never break the agent's searches.
# -I (isolated): a json.py or runpy.py in the project folder is never imported.
root=$(cd "$(dirname "$0")/.." && pwd)
home=${CUSTOMS_HOME:-$HOME/.customs}
cache="$home/.python"

# customs installed with its installer too: that hook checks each search, so this one steps
# aside. Otherwise every search would be checked, logged and reported twice.
for f in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" \
         "${CLAUDE_PROJECT_DIR:-.}/.claude/settings.json" "${CLAUDE_PROJECT_DIR:-.}/.claude/settings.local.json"; do
  if [ -f "$f" ] && grep -q 'customs\.py' "$f" 2>/dev/null; then
    cat >/dev/null  # drain the hook input
    exit 0
  fi
done

if [ -f "$cache" ]; then
  IFS= read -r py < "$cache"
  if [ -n "$py" ] && [ -x "$py" ]; then
    exec "$py" -I "$root/customs.py" "$@"
  fi
fi

for cand in python3 python "py -3"; do
  # Windows Store "python" stubs exist on PATH but don't run Python: probe it.
  exe=$($cand -I -c 'import sys; assert sys.version_info >= (3, 9); print(sys.executable)' 2>/dev/null </dev/null) || continue
  [ -n "$exe" ] || continue
  if command -v cygpath >/dev/null 2>&1; then exe=$(cygpath -u "$exe"); fi
  mkdir -p "$home" 2>/dev/null && printf '%s\n' "$exe" > "$cache" 2>/dev/null
  exec "$exe" -I "$root/customs.py" "$@"
done

# No Python 3.9+: tell the user once, then stay out of the way.
if [ ! -f "$home/.no-python-warned" ]; then
  mkdir -p "$home" 2>/dev/null && : > "$home/.no-python-warned" 2>/dev/null
  cat >/dev/null  # drain the hook input
  printf '%s\n' '{"systemMessage": "customs is installed but found no Python 3.9 or newer, so searches are not checked. Install Python 3 (python.org) and restart Claude Code."}'
fi
exit 0
