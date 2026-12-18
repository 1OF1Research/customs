#!/usr/bin/env python3
"""Render Claude Code's stream-json output as a readable terminal transcript.

    claude -p "question" --output-format stream-json --verbose | python3 docs/render_stream.py

Used to record the README demo from a real, unscripted `claude -p` run: every
search, Blindfold verdict and answer shown comes from the event stream.
"""

import json
import re
import sys
import textwrap

DIM, BOLD, RED, GREEN, YEL, CYAN, RESET = ("\033[2m", "\033[1m", "\033[31m", "\033[32m",
                                           "\033[33m", "\033[36m", "\033[0m")
WIDTH = 108


def out(s=""):
    sys.stdout.write(s + "\n")
    sys.stdout.flush()


def main():
    pending = {}
    answer = ""
    for line in sys.stdin:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        t = d.get("type")
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        content = msg.get("content")
        if t == "assistant" and isinstance(content, list):
            for b in content:
                if b.get("type") == "tool_use" and b.get("name") in ("WebSearch", "WebFetch"):
                    inp = b.get("input") or {}
                    arg = inp.get("query") or inp.get("url") or ""
                    pending[b.get("id")] = arg
                    out("%s●%s %sWebSearch%s(%s)" % (GREEN, RESET, BOLD, RESET, arg[:WIDTH - 14])
                        if b["name"] == "WebSearch" else
                        "%s●%s %sWebFetch%s(%s)" % (GREEN, RESET, BOLD, RESET, arg[:WIDTH - 13]))
                elif b.get("type") == "text" and b.get("text", "").strip():
                    answer = b["text"].strip()
        elif t == "user" and isinstance(content, list):
            for b in content:
                if b.get("type") != "tool_result" or b.get("tool_use_id") not in pending:
                    continue
                c = b.get("content")
                text = c if isinstance(c, str) else " ".join(
                    x.get("text", "") for x in (c or []) if isinstance(x, dict))
                if "[Blindfold]" in text:
                    m = re.search(r'contains (.*?)\. Searching', text)
                    why = m.group(1) if m else "a guessed answer"
                    out("  %s⎿  ✋ Blindfold blocked this search:%s %s" % (RED, RESET, why))
                    m = re.search(r"For example: '(.*?)'", text)
                    if m:
                        out("     %sSuggested neutral query:%s %s" % (DIM, RESET, m.group(1)))
                else:
                    n = text.count('"title"')
                    out("  %s⎿  %s%s" % (DIM, ("%d results" % n) if n else "done", RESET))
        elif t == "result":
            res = d.get("result") or answer
            out()
            lines = []
            for para in res.strip().splitlines():
                para = re.sub(r"\*\*(.*?)\*\*", BOLD + r"\1" + RESET, para)
                para = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", para)
                lines += textwrap.wrap(para, WIDTH - 2) or [""]
            for ln in lines[:6]:
                out("  " + ln)
            if len(lines) > 6:
                out("  %s…%s" % (DIM, RESET))


if __name__ == "__main__":
    main()
