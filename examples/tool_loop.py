"""customs inside an LLM tool-calling loop (framework-agnostic, no SDK, no dependencies).

The pattern: before you execute a `web_search` tool call, run customs.check() on the
query. If it is caught, don't search. Return a tool result whose text is the
`instruction` field (the same one `customs check --json` prints), so the model reads
why and retries with the neutral query on its next turn.

This is an integration pattern, not a hook: `customs install` sets up Claude Code,
Codex CLI, Gemini CLI and OpenCode with their own hooks. Where it plugs in, roughly:
  - Anthropic Messages API: when a `tool_use` block named web_search arrives, send back
    a `tool_result` block with content=instruction (and is_error=True if you like).
  - OpenAI-style chat/responses APIs: answer the tool call with a "tool" message (or
    function_call_output) whose content is the instruction.
  - LangChain / other frameworks: wrap your search tool's function with guard_tool_call.
The model below is a scripted stand-in so the example runs offline.

Run it:  python3 examples/tool_loop.py   (Windows: py -3 examples/tool_loop.py)
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from customs import check  # noqa: E402


def guard_tool_call(call, evidence, search_fn):
    """Execute one tool call; web_search goes through customs first.

    call      {"name": ..., "arguments": {"query": ...}}
    evidence  list of texts the agent was given: user messages and earlier tool results
    Returns (tool_result_text, check_result_or_None).
    """
    if call["name"] != "web_search":
        return "unknown tool %r" % call["name"], None
    query = call["arguments"]["query"]
    res = check(query, "\n".join(evidence))
    if res["verdict"] == "held":
        return res["instruction"], res  # nothing searched; the model sees why
    return search_fn(query), res


def fake_search(query):
    print("    -> searching: %s" % query)
    return "Top results for %r: (pages would go here)" % query


class ScriptedModel:
    """Pretends to be an LLM. First turn: a search with a guess in it. When a tool result
    says `Search instead: "..."`, it retries with that query, as a real model is told to."""

    def __init__(self, first_query):
        self.first_query = first_query

    def next(self, messages):
        last = messages[-1]
        if last["role"] == "user":
            return {"tool_call": {"name": "web_search", "arguments": {"query": self.first_query}}}
        m = re.search(r'Search instead: "([^"]+)"', last["content"])
        if m:
            return {"tool_call": {"name": "web_search", "arguments": {"query": m.group(1)}}}
        return {"text": "Here is what the sources say."}


def run(user_message, model, search_fn=fake_search, max_turns=4, log=print):
    messages = [{"role": "user", "content": user_message}]
    evidence = [user_message]  # what the agent was given; tool output counts too
    searched = []
    for _ in range(max_turns):
        step = model.next(messages)
        if "text" in step:
            log("  model: %s" % step["text"])
            break
        call = step["tool_call"]
        messages.append({"role": "assistant", "tool_call": call})
        log("  model calls web_search(%r)" % call["arguments"]["query"])
        result, res = guard_tool_call(call, evidence, search_fn)
        if res and res["verdict"] == "held":
            log("    %s" % res["display"])
            log("    tool result to model: %s..." % result[:70])
        else:
            searched.append(call["arguments"]["query"])
            evidence.append(result)  # pages the agent read become evidence
        messages.append({"role": "tool", "content": result})
    return {"messages": messages, "searched": searched}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    print("user: which laptop should I buy?")
    out = run("which laptop should I buy?", ScriptedModel("best laptop under $800"))
    print("searched: %s" % out["searched"])
