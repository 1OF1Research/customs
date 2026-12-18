#!/usr/bin/env sh
# customs installer for macOS, Linux and Git Bash (PowerShell: see install.ps1).
#   curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh
# Options (environment variables):
#   CUSTOMS_REF=v0.4.0        git branch or tag to install from (default: the latest release)
#   CUSTOMS_PROJECT=/path     install into that project's .claude/settings.json instead of ~/.claude
#   CUSTOMS_SOURCE=dir|url    where to fetch files from (default: GitHub at CUSTOMS_REF)
#   CUSTOMS_DRY_RUN=1         show every file and setting it would change, and change nothing
#   CUSTOMS_NO_MODIFY_PATH=1  don't link `customs` into ~/.local/bin or ~/bin
# It never edits your shell profile. Read it first:  curl -fsSL <this url> | less
# Update: run the same line again. Remove everything:  customs uninstall
set -eu

# Default: the latest GitHub release (GitHub counts its downloads: that is how installs are
# counted, with nothing sent from customs itself). Before the first release, main is used.
RAW="https://raw.githubusercontent.com/HedayatFarahi/customs"
if [ -n "${CUSTOMS_REF:-}" ]; then SRC="${CUSTOMS_SOURCE:-$RAW/$CUSTOMS_REF}"
else SRC="${CUSTOMS_SOURCE:-https://github.com/HedayatFarahi/customs/releases/latest/download}"; fi
FALLBACK=""
[ -z "${CUSTOMS_SOURCE:-}" ] && [ -z "${CUSTOMS_REF:-}" ] && FALLBACK="$RAW/main"
DIR="${CUSTOMS_HOME:-$HOME/.customs}"
DRY="${CUSTOMS_DRY_RUN:-}"
[ "$DRY" = 0 ] && DRY=""

fail() { printf '\n  customs: %s\n\n' "$1" >&2; exit 1; }

PY=""
for cand in python3 python "py -3"; do
  # Windows Store "python" stubs exist on PATH but don't run Python: probe each one.
  if out=$($cand -c 'import sys; assert sys.version_info >= (3, 9); print(sys.executable)' 2>/dev/null </dev/null); then
    [ -n "$out" ] && { PY=$out; break; }
  fi
done
[ -n "$PY" ] || fail "needs Python 3.9 or newer. Install it (python.org, or your package manager), then run this again."
if command -v cygpath >/dev/null 2>&1; then PY=$(cygpath -u "$PY"); fi

get() {  # get BASE NAME DEST
  case "$1" in
    http://*|https://*)
      if command -v curl >/dev/null 2>&1; then curl -fsSL "$1/$2" -o "$3"
      elif command -v wget >/dev/null 2>&1; then wget -qO "$3" "$1/$2"
      else return 1; fi ;;
    *) cp "$1/$2" "$3" ;;
  esac
}
fetch() {  # fetch NAME DEST: the latest release, or main if there is no release yet
  get "$SRC" "$1" "$2" 2>/dev/null || { [ -n "$FALLBACK" ] && get "$FALLBACK" "$1" "$2"; }
}

# Where `customs` goes: the first of ~/.local/bin or ~/bin that is already on
# PATH. If neither is, customs prints the one line to add.
LINK=""
if [ -z "${CUSTOMS_NO_MODIFY_PATH:-}" ]; then
  for d in "$HOME/.local/bin" "$HOME/bin"; do
    case ":$PATH:" in
      *":$d:"*)
        # Never replace another program's `customs`.
        if [ -e "$d/customs" ] && [ ! -L "$d/customs" ] && ! grep -q 'customs\.py' "$d/customs" 2>/dev/null; then continue; fi
        LINK="$d/customs"; break ;;
    esac
  done
fi
CMD="${LINK:-$DIR/bin/customs}"
ARGS="--command"
[ -n "${CUSTOMS_PROJECT:-}" ] && set -- --project "$CUSTOMS_PROJECT" || set --

if [ -n "$DRY" ]; then
  TMP=$(mktemp -d 2>/dev/null || mktemp -d -t customs)
  trap 'rm -rf "$TMP"' EXIT
  fetch customs.py "$TMP/customs.py" || fail "could not get customs.py from $SRC"
  "$PY" "$TMP/customs.py" install --dry-run --script "$DIR/customs.py" $ARGS "$CMD" "$@"
  printf '  %s  would be written\n' "$DIR/customs.py" "$DIR/customs_words.txt" "$DIR/bin/customs"
  [ -n "$LINK" ] && printf '  %s  would link to %s\n' "$LINK" "$DIR/bin/customs"
  echo ''
  exit 0
fi

mkdir -p "$DIR"
fetch customs.py "$DIR/customs.py.new" || { rm -f "$DIR/customs.py.new"; fail "could not get customs.py from $SRC"; }
# A cut-off download or an HTML error page must not replace a working copy.
"$PY" -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$DIR/customs.py.new" 2>/dev/null \
  || { rm -f "$DIR/customs.py.new"; fail "the downloaded customs.py is not valid Python; nothing was changed. Try again in a minute."; }
fetch customs_words.txt "$DIR/customs_words.txt.new" || { rm -f "$DIR"/*.new; fail "could not get customs_words.txt from $SRC"; }
mv "$DIR/customs.py.new" "$DIR/customs.py"
mv "$DIR/customs_words.txt.new" "$DIR/customs_words.txt"
chmod +x "$DIR/customs.py"

mkdir -p "$DIR/bin"
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$PY" "$DIR/customs.py" > "$DIR/bin/customs"
chmod +x "$DIR/bin/customs"
if [ -n "$LINK" ]; then
  mkdir -p "$(dirname "$LINK")" && ln -sf "$DIR/bin/customs" "$LINK" 2>/dev/null || CMD="$DIR/bin/customs"
fi

"$PY" "$DIR/customs.py" install $ARGS "$CMD" "$@"
