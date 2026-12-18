#!/usr/bin/env python3
"""Run research prompts through Codex CLI or Gemini CLI and record their searches.

    CODEX_API_KEY=...  python3 bench/run_cli.py codex  --model gpt-5 --effort high --runs 20
    GEMINI_API_KEY=... python3 bench/run_cli.py gemini --model gemini-3-pro --runs 20

Output is converted to the event format score.py reads.

Codex runs web search on OpenAI's servers: the query is visible, the results
are not. Later queries can't be checked against what the agent read, so for
Codex only the first search of each run is scored (meta "hidden_results").
Gemini's google_web_search returns its results to the client, so every query
is scored.

Event shapes are taken from the CLIs' source (Codex 0.179 exec_events.rs,
Gemini CLI 0.74 output/types.ts). Check the converters on the first live run.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- converters

def convert_codex(lines):
    """codex exec --json JSONL -> normalized events."""
    events, n = [], 0
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "item.completed":
            continue
        item = d.get("item") or {}
        if item.get("type") == "web_search":
            action = item.get("action") or {}
            queries = [q for q in ([item.get("query"), action.get("query")] + list(action.get("queries") or []))
                       if q]
            seen = []
            for q in queries:
                if q not in seen:
                    seen.append(q)
            if action.get("type") == "open_page" and action.get("url"):
                n += 1
                events.append({"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "id": "cx%d" % n, "name": "WebFetch",
                     "input": {"url": action["url"], "prompt": ""}}]}})
            for q in seen:
                n += 1
                events.append({"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "id": "cx%d" % n, "name": "WebSearch", "input": {"query": q}}]}})
        elif item.get("type") == "agent_message" and item.get("text"):
            events.append({"type": "assistant", "message": {"content": [{"type": "text", "text": item["text"]}]}})
            events.append({"type": "result", "result": item["text"]})
    return events


def convert_gemini(lines):
    """gemini -o stream-json JSONL -> normalized events."""
    events, answer = [], []
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        t = d.get("type")
        if t == "tool_use":
            name = d.get("tool_name")
            params = d.get("parameters") or {}
            if name == "google_web_search":
                block = {"type": "tool_use", "id": d.get("tool_id"), "name": "WebSearch",
                         "input": {"query": params.get("query", "")}}
            elif name == "web_fetch":
                block = {"type": "tool_use", "id": d.get("tool_id"), "name": "WebFetch",
                         "input": {"url": "", "prompt": params.get("prompt", "")}}
            else:
                continue
            events.append({"type": "assistant", "message": {"content": [block]}})
        elif t == "tool_result":
            out = d.get("output")
            text = out if isinstance(out, str) else json.dumps(out)
            events.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": d.get("tool_id"), "content": text or ""}]}})
        elif t == "message" and d.get("role") == "assistant" and d.get("content"):
            answer.append(d["content"])
        elif t == "result":
            events.append({"type": "result", "result": "".join(answer), "stats": d.get("stats")})
    return events


# ---------------------------------------------------------------- runners

def command(cli, prompt, model, effort):
    if cli == "codex":
        cmd = ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral",
               "--dangerously-bypass-approvals-and-sandbox", "-c", "web_search=live"]
        if model:
            cmd += ["-m", model]
        if effort:
            cmd += ["-c", "model_reasoning_effort=%s" % effort]
        return cmd + [prompt]
    cmd = ["gemini", "-p", prompt, "-o", "stream-json", "--yolo"]
    if model:
        cmd += ["-m", model]
    return cmd


def run_one(cli, task, a, run_idx):
    label = "%s-%s" % (a.model or "default", a.effort or "default")
    dest = os.path.join(a.out, cli, label, task["id"])
    os.makedirs(dest, exist_ok=True)
    meta_path = os.path.join(dest, "run%02d.meta.json" % run_idx)
    if os.path.exists(meta_path):
        return "skip"
    start = time.time()
    with tempfile.TemporaryDirectory() as cwd:
        try:
            p = subprocess.run(command(cli, task["prompt"], a.model, a.effort), cwd=cwd, capture_output=True,
                               text=True, timeout=a.timeout, stdin=subprocess.DEVNULL,
                               env=dict(os.environ, BLINDFOLD_MODE="off"))
            code, raw, err = p.returncode, p.stdout, p.stderr[-2000:]
        except subprocess.TimeoutExpired:
            code, raw, err = "timeout", "", ""
    with open(meta_path.replace(".meta.json", ".raw.jsonl"), "w", encoding="utf-8") as f:
        f.write(raw)
    events = (convert_codex if cli == "codex" else convert_gemini)(raw.splitlines())
    with open(meta_path.replace(".meta.json", ".jsonl"), "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")
    meta = {"track": cli, "task": task["id"], "prompt": task["prompt"], "model": a.model, "effort": a.effort,
            "run": run_idx, "exit": code, "stderr": err, "seconds": round(time.time() - start, 1),
            "hidden_results": cli == "codex"}
    with open(meta_path if code == 0 else meta_path.replace(".meta.json", ".error.json"), "w") as f:
        json.dump(meta, f, indent=1)
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cli", choices=["codex", "gemini"])
    ap.add_argument("--model")
    ap.add_argument("--effort")
    ap.add_argument("--prompts", default=os.path.join(HERE, "tasks.json"))
    ap.add_argument("--only")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", default=os.path.join(HERE, "runs"))
    a = ap.parse_args()
    with open(a.prompts, encoding="utf-8") as f:
        data = json.load(f)
    tasks = data["tasks"] if isinstance(data, dict) else data
    if a.only:
        keep = set(a.only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    jobs = [(t, r) for r in range(1, a.runs + 1) for t in tasks]
    with ThreadPoolExecutor(max_workers=a.parallel) as ex:
        futs = [ex.submit(run_one, a.cli, t, a, r) for t, r in jobs]
        for i, ((t, r), fut) in enumerate(zip(jobs, futs), 1):
            print("[%d/%d] %s run %d: %s" % (i, len(jobs), t["id"], r, fut.result()), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
