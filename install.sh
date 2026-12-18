#!/usr/bin/env sh
# Customs installer for macOS and Linux (Windows: see install.ps1).
#   curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh
# Options (environment variables):
#   CUSTOMS_REF=main          git branch or tag to install from
#   CUSTOMS_PROJECT=/path     install into that project's .claude/settings.json instead of ~/.claude
#   CUSTOMS_SOURCE=dir|url    where to fetch files from (default: GitHub at CUSTOMS_REF)
set -eu

REF="${CUSTOMS_REF:-main}"
SRC="${CUSTOMS_SOURCE:-https://raw.githubusercontent.com/HedayatFarahi/customs/${REF}}"
DIR="${CUSTOMS_HOME:-$HOME/.customs}"

PY=""
for cand in python3 python; do
  if out=$($cand -c 'import sys; assert sys.version_info >= (3, 8); print(sys.executable)' 2>/dev/null); then
    PY=$out; break
  fi
done
[ -n "$PY" ] || { echo "Customs needs Python 3.8+. Install it (python.org, or your package manager) and run this again." >&2; exit 1; }

fetch() {  # fetch NAME DEST
  case "$SRC" in
    http://*|https://*)
      if command -v curl >/dev/null 2>&1; then curl -fsSL "$SRC/$1" -o "$2"; else wget -qO "$2" "$SRC/$1"; fi ;;
    *) cp "$SRC/$1" "$2" ;;
  esac
}

mkdir -p "$DIR"
fetch customs.py "$DIR/customs.py.new"
"$PY" -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$DIR/customs.py.new"
fetch customs_words.txt "$DIR/customs_words.txt.new"
mv "$DIR/customs.py.new" "$DIR/customs.py"
mv "$DIR/customs_words.txt.new" "$DIR/customs_words.txt"
chmod +x "$DIR/customs.py"

if [ -n "${CUSTOMS_PROJECT:-}" ]; then
  "$PY" "$DIR/customs.py" install --project "$CUSTOMS_PROJECT"
else
  "$PY" "$DIR/customs.py" install
fi

# A `customs` command on PATH.
mkdir -p "$DIR/bin"
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$PY" "$DIR/customs.py" > "$DIR/bin/customs"
chmod +x "$DIR/bin/customs"
if [ -d "$HOME/.local/bin" ]; then
  ln -sf "$DIR/bin/customs" "$HOME/.local/bin/customs"
  echo "Command: customs"
else
  echo "Command: $DIR/bin/customs  (add $DIR/bin to your PATH to type just 'customs')"
fi
echo ''
echo 'See what it catches:   customs demo'
echo 'Then restart Claude Code, ask a research question, and run: customs report'
