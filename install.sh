#!/usr/bin/env sh
# Blindfold installer: downloads one Python file and adds it as a Claude Code hook.
#   curl -fsSL https://raw.githubusercontent.com/hedayat-farahi786/blindfold/main/install.sh | sh
# Options (environment variables):
#   BLINDFOLD_REF=main          git branch or tag to install from
#   BLINDFOLD_PROJECT=/path     install into that project's .claude/settings.json instead of ~/.claude
set -eu

REF="${BLINDFOLD_REF:-main}"
URL="https://raw.githubusercontent.com/hedayat-farahi786/blindfold/${REF}/blindfold.py"
DIR="${BLINDFOLD_HOME:-$HOME/.blindfold}"

command -v python3 >/dev/null 2>&1 || { echo "Blindfold needs python3 (3.8+). Install it and retry." >&2; exit 1; }

mkdir -p "$DIR"
if command -v curl >/dev/null 2>&1; then
  curl -fsSL "$URL" -o "$DIR/blindfold.py.new"
else
  wget -qO "$DIR/blindfold.py.new" "$URL"
fi
python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$DIR/blindfold.py.new"
mv "$DIR/blindfold.py.new" "$DIR/blindfold.py"
chmod +x "$DIR/blindfold.py"

if [ -n "${BLINDFOLD_PROJECT:-}" ]; then
  python3 "$DIR/blindfold.py" install --project "$BLINDFOLD_PROJECT"
else
  python3 "$DIR/blindfold.py" install
fi

# Optional `blindfold` command on PATH.
if [ -d "$HOME/.local/bin" ]; then
  ln -sf "$DIR/blindfold.py" "$HOME/.local/bin/blindfold"
  echo "Command: blindfold (in ~/.local/bin)"
else
  echo "Command: python3 $DIR/blindfold.py"
fi
