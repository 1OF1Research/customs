#!/usr/bin/env sh
# Blindfold installer for macOS and Linux (Windows: see install.ps1).
#   curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.sh | sh
# Options (environment variables):
#   BLINDFOLD_REF=main          git branch or tag to install from
#   BLINDFOLD_PROJECT=/path     install into that project's .claude/settings.json instead of ~/.claude
#   BLINDFOLD_SOURCE=dir|url    where to fetch files from (default: GitHub at BLINDFOLD_REF)
set -eu

REF="${BLINDFOLD_REF:-main}"
SRC="${BLINDFOLD_SOURCE:-https://raw.githubusercontent.com/hedayat-farahi786/blindfold/${REF}}"
DIR="${BLINDFOLD_HOME:-$HOME/.blindfold}"

PY=""
for cand in python3 python; do
  if out=$($cand -c 'import sys; assert sys.version_info >= (3, 8); print(sys.executable)' 2>/dev/null); then
    PY=$out; break
  fi
done
[ -n "$PY" ] || { echo "Blindfold needs Python 3.8+. Install it (python.org, or your package manager) and run this again." >&2; exit 1; }

fetch() {  # fetch NAME DEST
  case "$SRC" in
    http://*|https://*)
      if command -v curl >/dev/null 2>&1; then curl -fsSL "$SRC/$1" -o "$2"; else wget -qO "$2" "$SRC/$1"; fi ;;
    *) cp "$SRC/$1" "$2" ;;
  esac
}

mkdir -p "$DIR"
fetch blindfold.py "$DIR/blindfold.py.new"
"$PY" -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$DIR/blindfold.py.new"
fetch blindfold_words.txt "$DIR/blindfold_words.txt.new"
mv "$DIR/blindfold.py.new" "$DIR/blindfold.py"
mv "$DIR/blindfold_words.txt.new" "$DIR/blindfold_words.txt"
chmod +x "$DIR/blindfold.py"

if [ -n "${BLINDFOLD_PROJECT:-}" ]; then
  "$PY" "$DIR/blindfold.py" install --project "$BLINDFOLD_PROJECT"
else
  "$PY" "$DIR/blindfold.py" install
fi

# A `blindfold` command on PATH.
mkdir -p "$DIR/bin"
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$PY" "$DIR/blindfold.py" > "$DIR/bin/blindfold"
chmod +x "$DIR/bin/blindfold"
if [ -d "$HOME/.local/bin" ]; then
  ln -sf "$DIR/bin/blindfold" "$HOME/.local/bin/blindfold"
  echo "Command: blindfold"
else
  echo "Command: $DIR/bin/blindfold  (add $DIR/bin to your PATH to type just 'blindfold')"
fi
echo 'Try it:  blindfold check "used Peloton price around $400"'
