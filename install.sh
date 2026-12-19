#!/usr/bin/env sh
# customs installer for macOS, Linux and Git Bash (PowerShell: see install.ps1).
#   curl -fsSL https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.sh | sh
# Options:  ... | sh -s -- --dry-run      or:  sh install.sh --dry-run
#   --dry-run                 show every file and setting it would change, and change nothing
#   --project DIR             install into that project's .claude/settings.json instead of ~/.claude
# The same, and more, as environment variables:
#   CUSTOMS_REF=v0.4.0        git branch or tag to install from (default: the latest release)
#   CUSTOMS_PROJECT=/path     install into that project's .claude/settings.json instead of ~/.claude
#   CUSTOMS_SOURCE=dir|url    where to fetch files from (default: GitHub at CUSTOMS_REF)
#   CUSTOMS_DRY_RUN=1         show every file and setting it would change, and change nothing
#   CUSTOMS_NO_MODIFY_PATH=1  don't link `customs` into ~/.local/bin or ~/bin
# It never edits your shell profile. Read it first:  curl -fsSL <this url> | less
# Update: run the same line again. Remove everything:  customs uninstall
set -eu

# Default: the latest GitHub release (GitHub counts its downloads: that is how installs are
# counted, with nothing sent from customs itself). If no release can be reached, main is
# used, and the installer says so.
RAW="https://raw.githubusercontent.com/HedayatFarahi/customs"
if [ -n "${CUSTOMS_REF:-}" ]; then SRC="${CUSTOMS_SOURCE:-$RAW/$CUSTOMS_REF}"
else SRC="${CUSTOMS_SOURCE:-https://github.com/HedayatFarahi/customs/releases/latest/download}"; fi
FALLBACK=""
[ -z "${CUSTOMS_SOURCE:-}" ] && [ -z "${CUSTOMS_REF:-}" ] && FALLBACK="$RAW/main"
DIR="${CUSTOMS_HOME:-$HOME/.customs}"
DRY="${CUSTOMS_DRY_RUN:-}"
[ "$DRY" = 0 ] && DRY=""

fail() { printf '\n  customs: %s\n\n' "$1" >&2; exit 1; }

PROJECT="${CUSTOMS_PROJECT:-}"
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --project=*) PROJECT=${1#--project=} ;;
    --project)  # with no folder after it: this one, as with `customs install --project`
      if [ $# -gt 1 ] && [ "${2#-}" = "$2" ]; then PROJECT=$2; shift; else PROJECT=.; fi ;;
    -h|--help)
      printf '%s\n' "usage: sh install.sh [--dry-run] [--project DIR]" \
        "   or: curl -fsSL <url>/install.sh | sh -s -- [--dry-run] [--project DIR]" \
        "  --dry-run      show every file and setting it would change, and change nothing" \
        "  --project DIR  install into that project's .claude/settings.json instead of ~/.claude"
      exit 0 ;;
    *) fail "unknown option '$1', so nothing was changed. Options: --dry-run, --project DIR (sh install.sh --help)" ;;
  esac
  shift
done

# Git Bash: Windows Python gets C:/... paths. MSYS leaves some /c/... paths unconverted
# (one with an apostrophe, as in C:\Users\O'Brien), and Python can't open those.
CYG=""
command -v cygpath >/dev/null 2>&1 && CYG=1
winpath() { if [ -n "$CYG" ]; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
# The same for customs' own folder. Not CODEX_HOME or XDG_CONFIG_HOME: Codex and OpenCode read those
# themselves, unconverted, so customs must write where they will look.
[ -n "$CYG" ] && [ -n "${CUSTOMS_HOME:-}" ] && CUSTOMS_HOME=$(winpath "$CUSTOMS_HOME") && export CUSTOMS_HOME
sq() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }  # quote for sh

# Prints the Python to keep using. From an activated venv, the Python it was made from:
# `customs` must keep working after the venv is deleted (the hooks use that one too).
PROBE='import os, sys
assert sys.version_info >= (3, 9)
p, venv = sys.executable, os.path.normcase(os.path.abspath(sys.prefix)) + os.sep
if sys.prefix != sys.base_prefix:
    names = ["python%d.%d" % sys.version_info[:2], "python3", "python", "python.exe"]
    for c in [getattr(sys, "_base_executable", "")] + [os.path.join(sys.base_prefix, d, n) for d in ("bin", "") for n in names]:
        if c and os.path.isfile(c) and not os.path.normcase(os.path.abspath(c)).startswith(venv):
            p = c
            break
print(p)'
PY=""
for cand in python3 python "py -3"; do
  # Windows Store "python" stubs exist on PATH but don't run Python: probe each one.
  if out=$($cand -c "$PROBE" 2>/dev/null </dev/null); then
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
fetch_first() {  # fetch_first DEST: customs.py from SRC, or else from main, which then supplies every file
  if [ -z "$FALLBACK" ]; then get "$SRC" customs.py "$1"; return; fi
  get "$SRC" customs.py "$1" 2>/dev/null && return 0
  get "$FALLBACK" customs.py "$1" || return 1
  printf '\n  customs: no release could be reached at %s.\n  Installing from main instead, which may hold changes not released yet.\n' "$SRC" >&2
  SRC=$FALLBACK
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
if [ -n "$PROJECT" ]; then set -- --project "$(winpath "$PROJECT")"; else set --; fi

if [ -n "$DRY" ]; then
  TMP=$(mktemp -d 2>/dev/null || mktemp -d -t customs)
  trap 'rm -rf "$TMP"' EXIT
  fetch_first "$TMP/customs.py" || fail "could not get customs.py from $SRC"
  "$PY" "$(winpath "$TMP/customs.py")" install --dry-run --script "$(winpath "$DIR/customs.py")" $ARGS "$(winpath "$CMD")" "$@"
  printf '  %s  would be written\n' "$DIR/customs.py" "$DIR/customs_words.txt" "$DIR/bin/customs"
  [ -n "$LINK" ] && printf '  %s  would link to %s\n' "$LINK" "$DIR/bin/customs"
  echo ''
  exit 0
fi

mkdir -p "$DIR"
fetch_first "$DIR/customs.py.new" || { rm -f "$DIR/customs.py.new"; fail "could not get customs.py from $SRC"; }
# A cut-off download or an HTML error page must not replace a working copy.
if ! err=$("$PY" -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$(winpath "$DIR/customs.py.new")" 2>&1); then
  rm -f "$DIR/customs.py.new"
  fail "the downloaded customs.py is not valid Python, so nothing was changed: $(printf '%s' "$err" | tail -n 1)"
fi
{ get "$SRC" customs_words.txt "$DIR/customs_words.txt.new" && [ -s "$DIR/customs_words.txt.new" ]; } \
  || { rm -f "$DIR"/*.new; fail "could not get customs_words.txt from $SRC"; }
# A release lists each file's SHA-256 in SHA256SUMS. When there is one, both files must match it.
if get "$SRC" SHA256SUMS "$DIR/SHA256SUMS.new" 2>/dev/null; then
  "$PY" -c "import hashlib,os,sys; w={l.split()[1].lstrip('*'): l.split()[0].lower() for l in open(sys.argv[1], encoding='utf-8') if len(l.split()) == 2}; sys.exit(any(w.get(os.path.basename(f)[:-4]) != hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sys.argv[2:]))" \
    "$(winpath "$DIR/SHA256SUMS.new")" "$(winpath "$DIR/customs.py.new")" "$(winpath "$DIR/customs_words.txt.new")" \
    || { rm -f "$DIR"/*.new; fail "the downloaded files don't match the release's SHA256SUMS, so nothing was changed. Try again in a minute."; }
fi
rm -f "$DIR/SHA256SUMS.new"
mv "$DIR/customs.py.new" "$DIR/customs.py"
mv "$DIR/customs_words.txt.new" "$DIR/customs_words.txt"
chmod +x "$DIR/customs.py"

mkdir -p "$DIR/bin"
printf '#!/bin/sh\nexec %s %s "$@"\n' "$(sq "$PY")" "$(sq "$(winpath "$DIR/customs.py")")" > "$DIR/bin/customs"
chmod +x "$DIR/bin/customs"
if [ -n "$LINK" ]; then
  mkdir -p "$(dirname "$LINK")" && ln -sf "$DIR/bin/customs" "$LINK" 2>/dev/null || CMD="$DIR/bin/customs"
  # Git Bash: PowerShell and cmd skip a file with no extension or fail on it, so put a .cmd beside it.
  if [ -n "$CYG" ] && [ "$CMD" = "$LINK" ]; then
    printf '@"%s" "%s" %%*\r\n' "$(cygpath -w "$PY")" "$(cygpath -w "$DIR/customs.py")" > "$LINK.cmd"
  fi
fi

"$PY" "$(winpath "$DIR/customs.py")" install $ARGS "$(winpath "$CMD")" "$@"
