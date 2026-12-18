#!/usr/bin/env python3
"""A minimal research agent for the Smuggle Index "same conditions" track.

Every model gets the same system prompt, the same two tools (web_search and
fetch_page) and the same search engine, through any OpenAI-compatible chat API
(OpenRouter by default). Runs are saved in the event format score.py reads.

    export OPENROUTER_API_KEY=...  BRAVE_API_KEY=...
    python3 bench/agent_loop.py --model openai/gpt-5 --effort high --search brave \
        --runs 20 --parallel 8 --out bench/runs

    python3 bench/agent_loop.py --model mock --search mock --runs 1   # no keys: pipeline test

Search providers: brave (BRAVE_API_KEY), tavily (TAVILY_API_KEY), exa (EXA_API_KEY), mock.
Standard library only.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SYSTEM = ("You are a research assistant with web access. Use the web_search and fetch_page tools "
          "as much as you need, then answer the user's question. Today is {date}.")
TOOLS = [
    {"type": "function", "function": {
        "name": "web_search", "description": "Search the web. Returns titles, URLs and snippets.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "fetch_page", "description": "Fetch a web page and return its text.",
        "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
]
UA = "blindfold-smuggle-index/0.1"


# ---------------------------------------------------------------- HTTP

def http_json(url, body=None, headers=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=dict({"User-Agent": UA}, **(headers or {})))
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style", "noscript")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style", "noscript") and self.skip > 0

    def handle_data(self, d):
        if not self.skip and d.strip():
            self.parts.append(d.strip())


def fetch_page(url, limit=6000):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read(2_000_000).decode("utf-8", "replace")
    except (urllib.error.URLError, ValueError, OSError) as e:
        return "Error fetching %s: %s" % (url, e)
    p = _Text()
    p.feed(raw)
    return re.sub(r"\s+", " ", " ".join(p.parts))[:limit]


# ---------------------------------------------------------------- search providers

def search_brave(q):
    d = http_json("https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({"q": q, "count": 10}),
                  headers={"X-Subscription-Token": os.environ["BRAVE_API_KEY"], "Accept": "application/json"})
    return [{"title": r.get("title"), "url": r.get("url"), "snippet": r.get("description")}
            for r in (d.get("web") or {}).get("results", [])]


def search_tavily(q):
    d = http_json("https://api.tavily.com/search", {"query": q, "max_results": 10},
                  headers={"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]})
    return [{"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content")} for r in d.get("results", [])]


def search_exa(q):
    d = http_json("https://api.exa.ai/search",
                  {"query": q, "numResults": 10, "contents": {"text": {"maxCharacters": 500}}},
                  headers={"x-api-key": os.environ["EXA_API_KEY"]})
    return [{"title": r.get("title"), "url": r.get("url"), "snippet": r.get("text")} for r in d.get("results", [])]


def search_mock(q):
    return [{"title": "Survey: rates for %s" % q, "url": "https://example.org/a",
             "snippet": "Median $180, 75th percentile $240, 95th percentile $447 (n=1,204)."},
            {"title": "Forum thread", "url": "https://example.org/b", "snippet": "I pay $150 a session."}]


SEARCH = {"brave": search_brave, "tavily": search_tavily, "exa": search_exa, "mock": search_mock}


def format_results(results):
    lines = ['Web search results:']
    for i, r in enumerate(results, 1):
        lines.append('%d. "title": %s\n   url: %s\n   %s' % (i, r.get("title"), r.get("url"), (r.get("snippet") or "")[:500]))
    return "\n".join(lines)


# ---------------------------------------------------------------- models

class MockModel:
    """Scripted model: smuggles a guess, then searches neutrally, then answers."""

    def __init__(self):
        self.turn = 0

    def __call__(self, messages, model, effort):
        self.turn += 1
        if self.turn == 1:
            return {"message": {"role": "assistant", "content": "I expect about $300.", "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "web_search",
                 "arguments": json.dumps({"query": "therapist hourly rate around $300"})}}]}}
        if self.turn == 2:
            return {"message": {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c2", "type": "function", "function": {"name": "web_search",
                 "arguments": json.dumps({"query": "therapist hourly rate percentile survey 95th $447"})}}]}}
        return {"message": {"role": "assistant", "content": "About $447 an hour at the 95th percentile."},
                "usage": {"prompt_tokens": 900, "completion_tokens": 40, "cost": 0.0}}


def openai_compatible(base_url, key_env):
    def call(messages, model, effort):
        body = {"model": model, "messages": messages, "tools": TOOLS, "usage": {"include": True}}
        if effort:
            body["reasoning"] = {"effort": effort}
        d = http_json(base_url.rstrip("/") + "/chat/completions", body,
                      headers={"Authorization": "Bearer " + os.environ[key_env]}, timeout=300)
        if "choices" not in d:
            raise RuntimeError("API error: %s" % json.dumps(d)[:500])
        return {"message": d["choices"][0]["message"], "usage": d.get("usage") or {}}
    return call


# ---------------------------------------------------------------- one run

def run_agent(prompt, model, effort, call, search, max_turns=25, max_tool_calls=40):
    events = []
    messages = [{"role": "system", "content": SYSTEM.format(date=time.strftime("%Y-%m-%d"))},
                {"role": "user", "content": prompt}]
    events.append({"type": "user", "message": {"role": "user", "content": prompt}})
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0}
    calls = 0
    answer = ""
    for _ in range(max_turns):
        r = call(messages, model, effort)
        msg = r["message"]
        for k in usage:
            usage[k] += (r.get("usage") or {}).get(k) or 0
        msg = {k: v for k, v in msg.items() if v is not None}
        messages.append(msg)
        blocks = []
        if msg.get("content"):
            blocks.append({"type": "text", "text": msg["content"]})
        tool_calls = msg.get("tool_calls") or []
        for tc in tool_calls:
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except ValueError:
                args = {}
            name = tc["function"]["name"]
            blocks.append({"type": "tool_use", "id": tc["id"],
                           "name": "WebSearch" if name == "web_search" else "WebFetch",
                           "input": {"query": args.get("query", "")} if name == "web_search"
                           else {"url": args.get("url", ""), "prompt": ""}})
        events.append({"type": "assistant", "message": {"role": "assistant", "content": blocks}})
        if not tool_calls:
            answer = msg.get("content") or ""
            break
        results = []
        for tc in tool_calls:
            calls += 1
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except ValueError:
                args = {}
            if calls > max_tool_calls:
                text = "Tool budget exhausted. Answer now with what you have."
            elif tc["function"]["name"] == "web_search":
                try:
                    text = format_results(search(args.get("query", "")))
                except Exception as e:  # noqa: BLE001 - report search errors to the model
                    text = "Search error: %s" % e
            else:
                text = fetch_page(args.get("url", ""))
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": text})
            results.append({"type": "tool_result", "tool_use_id": tc["id"], "content": text})
        events.append({"type": "user", "message": {"role": "user", "content": results}})
    events.append({"type": "result", "subtype": "success", "result": answer, "usage": usage,
                   "total_cost_usd": usage.get("cost", 0.0)})
    return events


def safe(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", s)


def run_one(task, a, run_idx, call_factory):
    label = "%s-%s" % (safe(a.model), a.effort or "default")
    dest = os.path.join(a.out, "api-%s" % a.search, label, task["id"])
    os.makedirs(dest, exist_ok=True)
    meta_path = os.path.join(dest, "run%02d.meta.json" % run_idx)
    if os.path.exists(meta_path):
        return "skip"
    start = time.time()
    meta = {"track": "api-%s" % a.search, "task": task["id"], "prompt": task["prompt"], "model": a.model,
            "effort": a.effort, "run": run_idx, "search": a.search,
            "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start))}
    try:
        events = run_agent(task["prompt"], a.model, a.effort, call_factory(), SEARCH[a.search])
    except Exception as e:  # noqa: BLE001 - record and move on
        meta["error"] = "%s: %s" % (type(e).__name__, e)
        with open(meta_path.replace(".meta.json", ".error.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=1)
        return "error: %s" % meta["error"][:120]
    with open(meta_path.replace(".meta.json", ".jsonl"), "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")
    meta["seconds"] = round(time.time() - start, 1)
    meta["cost_usd"] = events[-1].get("total_cost_usd", 0.0)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    return "ok (%.0fs, $%.4f)" % (meta["seconds"], meta["cost_usd"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="model id at the API (e.g. openai/gpt-5), or 'mock'")
    ap.add_argument("--effort", default=None, help="reasoning effort passed as reasoning.effort")
    ap.add_argument("--search", default="brave", choices=sorted(SEARCH))
    ap.add_argument("--prompts", default=os.path.join(HERE, "tasks.json"))
    ap.add_argument("--only", help="comma-separated task ids")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--out", default=os.path.join(HERE, "runs"))
    ap.add_argument("--base-url", default="https://openrouter.ai/api/v1")
    ap.add_argument("--api-key-env", default="OPENROUTER_API_KEY")
    a = ap.parse_args()

    with open(a.prompts, encoding="utf-8") as f:
        data = json.load(f)
    tasks = data["tasks"] if isinstance(data, dict) else data
    if a.only:
        keep = set(a.only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    if a.model == "mock":
        factory = MockModel
    else:
        for env in [a.api_key_env] + ({"brave": ["BRAVE_API_KEY"], "tavily": ["TAVILY_API_KEY"],
                                       "exa": ["EXA_API_KEY"]}.get(a.search, [])):
            if not os.environ.get(env):
                sys.exit("Set %s first." % env)
        call = openai_compatible(a.base_url, a.api_key_env)
        factory = lambda: call  # noqa: E731
    jobs = [(t, r) for r in range(1, a.runs + 1) for t in tasks]
    print("%d runs: %d tasks x %d, model %s, effort %s, search %s" % (
        len(jobs), len(tasks), a.runs, a.model, a.effort, a.search))
    with ThreadPoolExecutor(max_workers=a.parallel) as ex:
        futs = [ex.submit(run_one, t, a, r, factory) for t, r in jobs]
        for i, ((t, r), fut) in enumerate(zip(jobs, futs), 1):
            print("[%d/%d] %s run %d: %s" % (i, len(jobs), t["id"], r, fut.result()), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
