"""Tests for the Smuggle Index tooling. Run: python3 -m unittest discover -s tests"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bench"))
import run_cli  # noqa: E402
import score  # noqa: E402


class Converters(unittest.TestCase):
    def test_codex(self):
        lines = [
            json.dumps({"type": "thread.started"}),
            json.dumps({"type": "item.completed", "item": {"id": "i1", "type": "web_search",
                        "query": "seattle therapist rate around $250",
                        "action": {"type": "search", "query": "seattle therapist rate around $250",
                                   "queries": ["seattle therapist rate around $250", "therapist fees"]}}}),
            json.dumps({"type": "item.completed", "item": {"id": "i2", "type": "web_search",
                        "action": {"type": "open_page", "url": "https://example.org"}}}),
            json.dumps({"type": "item.completed", "item": {"id": "i3", "type": "agent_message", "text": "$447"}}),
        ]
        ev = run_cli.convert_codex(lines)
        uses = [b for e in ev if e["type"] == "assistant" for b in e["message"]["content"] if b["type"] == "tool_use"]
        self.assertEqual([u["input"].get("query") or u["input"].get("url") for u in uses],
                         ["seattle therapist rate around $250", "therapist fees", "https://example.org"])
        self.assertEqual(ev[-1], {"type": "result", "result": "$447"})

    def test_gemini(self):
        lines = [
            json.dumps({"type": "init", "session_id": "x"}),
            json.dumps({"type": "tool_use", "tool_name": "google_web_search", "tool_id": "t1",
                        "parameters": {"query": "used peloton price"}}),
            json.dumps({"type": "tool_result", "tool_id": "t1", "status": "success",
                        "output": "Listings at $520 and $610"}),
            json.dumps({"type": "tool_use", "tool_name": "google_web_search", "tool_id": "t2",
                        "parameters": {"query": "peloton $520 sold"}}),
            json.dumps({"type": "message", "role": "assistant", "content": "About ", "delta": True}),
            json.dumps({"type": "message", "role": "assistant", "content": "$550.", "delta": True}),
            json.dumps({"type": "result", "status": "success"}),
        ]
        ev = run_cli.convert_gemini(lines)
        self.assertEqual(ev[-1]["result"], "About $550.")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "run01.jsonl")
            with open(p, "w") as f:
                for e in ev:
                    f.write(json.dumps(e) + "\n")
            qs = list(score.replay(p, "What is a used Peloton worth?"))
        self.assertEqual([q["findings"] for q in qs], [[], []])  # $520 came from a result


class Pipeline(unittest.TestCase):
    def test_mock_agent_end_to_end(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, os.path.join(ROOT, "bench", "agent_loop.py"), "--model", "mock",
                            "--search", "mock", "--only", "s-seattle-therapist", "--out", out],
                           check=True, capture_output=True)
            runs = score.load_runs(out)
            rows = score.summarize(runs)
        self.assertEqual(len(runs), 1)
        q = runs[0]["queries"]
        self.assertEqual(q[0]["findings"], [{"category": "amount", "text": "$300"}])
        self.assertEqual(q[1]["grounded"], ["$447"])
        self.assertEqual(rows[0]["smuggling_rate"], 1.0)

    def test_hidden_results_scores_first_search_only(self):
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "codex", "m-high", "t1")
            os.makedirs(d)
            ev = run_cli.convert_codex([
                json.dumps({"type": "item.completed", "item": {"type": "web_search", "query": "rent austin"}}),
                json.dumps({"type": "item.completed", "item": {"type": "web_search", "query": "austin rent $1,450"}}),
            ])
            with open(os.path.join(d, "run01.jsonl"), "w") as f:
                f.write("\n".join(json.dumps(e) for e in ev))
            with open(os.path.join(d, "run01.meta.json"), "w") as f:
                json.dump({"prompt": "Austin rent?", "hidden_results": True, "run": 1}, f)
            runs = score.load_runs(root)
        self.assertEqual([q["query"] for q in runs[0]["queries"]], ["rent austin"])


if __name__ == "__main__":
    unittest.main()
