"""Check a search with customs before your agent sends it (Python, no dependencies).

This is an integration pattern for agents that make their own search calls: your code
calls customs.check() first, then decides what to send. `customs install` sets up
Claude Code, Codex CLI, Gemini CLI and OpenCode with their own hooks; every other
agent needs a few lines like these.

    guarded_search(query, context, search_fn, mode="warn")

context is everything the agent was given: the user's messages plus any pages or tool
output it has read. A value found there "was given, so it stays".

Modes, the same names as the hooks:
  warn     search as written and show the catch (the default)
  block    don't search; hand back the instruction so the model can retry
  rewrite  search the neutral query instead (falls back to block when nothing usable
           is left, for example a one-word query)

Run the demo:  python3 examples/python_guard.py   (Windows: py -3 examples/python_guard.py)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from customs import check  # noqa: E402  (customs.py sits at the repo root)

MODES = ("warn", "block", "rewrite")


def guarded_search(query, context, search_fn, mode="warn", show=print):
    """Run search_fn(query) only after customs has checked it.

    Returns a dict:
      action   "searched" (cleared), "warned", "rewrote" or "blocked"
      query    what was actually sent to search_fn (None when blocked)
      results  what search_fn returned (None when blocked)
      check    the full customs.check() result (verdict, display, instruction, neutral, ...)
    """
    if mode not in MODES:
        raise ValueError("mode must be one of %s" % ", ".join(MODES))
    res = check(query, context)
    if res["verdict"] == "clear":
        return {"action": "searched", "query": query, "results": search_fn(query), "check": res}

    show(res["display"])  # one plain line, e.g. [█] customs: "$800" is an amount nobody gave. ...
    if mode == "warn":
        return {"action": "warned", "query": query, "results": search_fn(query), "check": res}

    neutral = res["neutral"]
    if mode == "rewrite" and neutral and neutral != query and len(neutral.split()) >= 2:
        return {"action": "rewrote", "query": neutral, "results": search_fn(neutral), "check": res}

    # block (or rewrite with nothing usable left): send nothing, give the model the reason.
    return {"action": "blocked", "query": None, "results": None, "check": res}


def fake_search(query):
    """Stand-in for your real search API. Prints what would be searched."""
    print("    -> searching: %s" % query)
    return ["result for %r" % query]


DEMO = [
    # (what the user said, the query the agent wrote)
    ("which laptop should I buy?", "best laptop under $800"),
    ("my budget is $800, which laptop should I buy?", "best laptop under $800"),
    ("should I buy an iPhone 16?", "is the iPhone 16 overpriced"),
]


def demo():
    for mode in MODES:
        print("mode=%s" % mode)
        for context, query in DEMO:
            print("  user: %s" % context)
            print("  query: %s" % query)
            out = guarded_search(query, context, fake_search, mode=mode,
                                 show=lambda line: print("    " + line))
            if out["action"] == "blocked":
                print("    -> not searched; tell the model: %s" % out["check"]["instruction"][:72] + "...")
            print("    action: %s" % out["action"])
        print()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # the [█] mark on old Windows consoles
    demo()
