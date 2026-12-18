#!/usr/bin/env python3
"""Render Claude Code's stream-json output as a readable terminal transcript.

    claude -p "question" --output-format stream-json --verbose | python3 docs/render_stream.py

Every search, customs message and answer shown comes from the event stream, in the
layout of docs/readme/session-*.svg: '● Web Search("…")', the hook's message under
'⎿  PreToolUse:WebSearch says:', Claude Code's hook error, then the answer. A call is
printed once its result arrives, so a caught search gets a red dot and a search that
ran gets a green one. Red means caught; nothing else is red.
"""

import json
import re
import sys
import textwrap

RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[38;5;242m"
RED, GREEN, INK = "\033[38;2;255;77;61m", "\033[38;2;34;197;94m", "\033[97m"
WIDTH = 80


def out(s=""):
    sys.stdout.write(s + "\n")
    sys.stdout.flush()


def wrapped(first, rest, text, width=WIDTH):
    lines = textwrap.wrap(text, width - len(rest), break_on_hyphens=False) or [""]
    return [first + lines[0]] + [rest + ln for ln in lines[1:]]


def color_customs(s):
    """[█] red, 'customs' bold, quoted guesses red, as customs prints them."""
    s = s.replace("[\u2588]", BOLD + "[" + RED + "\u2588" + RESET + BOLD + "]" + RESET, 1)
    s = re.sub(r"\bcustoms\b", BOLD + "customs" + RESET, s, count=1)
    return re.sub(r'"[^"]*"', lambda m: RED + m.group(0) + RESET, s)


def main():
    calls = {}          # tool_use id -> {"name", "arg", "says": [...]}
    last_id = None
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
                    calls[b.get("id")] = {"name": b["name"], "arg": inp.get("query") or inp.get("url") or "",
                                          "says": []}
                    last_id = b.get("id")
                elif b.get("type") == "text" and b.get("text", "").strip():
                    answer = b["text"].strip()
        elif t == "system" and isinstance(d.get("content"), str) and "customs" in d["content"]:
            # Claude Code reports a hook's stderr as "PreToolUse:WebSearch says: ..." lines.
            if last_id in calls:
                calls[last_id]["says"] += [re.sub(r"^\S+ says: ", "", ln) for ln in d["content"].splitlines()]
        elif t == "user" and isinstance(content, list):
            for b in content:
                call = calls.pop(b.get("tool_use_id"), None) if b.get("type") == "tool_result" else None
                if not call:
                    continue
                c = b.get("content")
                text = c if isinstance(c, str) else " ".join(
                    x.get("text", "") for x in (c or []) if isinstance(x, dict))
                caught = bool(call["says"]) or (b.get("is_error") and "customs" in text)
                label = "Web Search" if call["name"] == "WebSearch" else "Fetch"
                out()
                for k, ln in enumerate(wrapped("", "  ", '%s("%s")' % (label, call["arg"]), WIDTH - 2)):
                    if k == 0:
                        ln = (RED if caught else GREEN) + "\u25cf" + RESET + " " + BOLD + label + RESET + ln[len(label):]
                    out(ln if k == 0 else "  " + ln.lstrip())
                for k, said in enumerate(call["says"]):
                    lead = "PreToolUse:WebSearch says: " if k == 0 else ""
                    for j, ln in enumerate(wrapped("", "", lead + said, WIDTH - 5)):
                        if j == 0 and lead:
                            out("  \u23bf  " + DIM + lead + RESET + color_customs(ln[len(lead):]))
                        else:
                            out("     " + color_customs(ln))
                if b.get("is_error"):
                    out("  \u23bf  " + RED + text.strip().splitlines()[0][:WIDTH - 5] + RESET)
                elif not call["says"]:
                    n = text.count('"title"')
                    out("  " + DIM + "\u23bf  " + (("%d results" % n) if n else "done") + RESET)
        elif t == "result":
            res = d.get("result") or answer
            out()
            lines = []
            for para in res.strip().splitlines():
                para = re.sub(r"\*\*(.*?)\*\*", r"\1", para)
                para = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", para)
                lines += textwrap.wrap(para, WIDTH - 2) or [""]
            for k, ln in enumerate(lines[:6]):
                out((INK + "\u25cf" + RESET + " " if k == 0 else "  ") + ln)
            if len(lines) > 6:
                out("  " + DIM + "\u2026" + RESET)


if __name__ == "__main__":
    main()
