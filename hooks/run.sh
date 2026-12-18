#!/bin/sh
# Start blindfold.py with a real Python 3.8+ on macOS, Linux and Windows (Git Bash).
# Used by the Claude Code plugin. The interpreter found is cached, so later
# calls start Python directly. If no Python is found, it does nothing: a
# missing Python must never break the agent's searches.
root=$(cd "$(dirname "$0")/.." && pwd)
home=${BLINDFOLD_HOME:-$HOME/.blindfold}
cache="$home/.python"

if [ -f "$cache" ]; then
  IFS= read -r py < "$cache"
  if [ -n "$py" ] && [ -x "$py" ]; then
    exec "$py" "$root/blindfold.py" "$@"
  fi
fi

for cand in python3 python "py -3"; do
  # Windows Store "python" stubs exist on PATH but don't run Python: probe it.
  exe=$($cand -c 'import sys; assert sys.version_info >= (3, 8); print(sys.executable)' 2>/dev/null </dev/null) || continue
  [ -n "$exe" ] || continue
  if command -v cygpath >/dev/null 2>&1; then exe=$(cygpath -u "$exe"); fi
  mkdir -p "$home" 2>/dev/null && printf '%s\n' "$exe" > "$cache" 2>/dev/null
  exec "$exe" "$root/blindfold.py" "$@"
done

# No Python 3.8+: tell the user once, then stay out of the way.
if [ ! -f "$home/.no-python-warned" ]; then
  mkdir -p "$home" 2>/dev/null && : > "$home/.no-python-warned" 2>/dev/null
  cat >/dev/null  # drain the hook input
  printf '%s\n' '{"systemMessage": "Blindfold is installed but found no Python 3.8+, so search checks are off. Install Python 3 (python.org) and restart Claude Code."}'
fi
exit 0
