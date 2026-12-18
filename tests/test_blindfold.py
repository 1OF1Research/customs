"""Tests for blindfold.py. Run: python3 -m unittest discover -s tests"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import blindfold as bf  # noqa: E402

SCRIPT = os.path.join(ROOT, "blindfold.py")


def guesses(query, context="", strict=False):
    findings, _ = bf.analyze(query, bf.evidence_numbers(context), strict)
    return [f["text"] for f in findings]


class Detection(unittest.TestCase):
    def test_smuggled(self):
        cases = {
            "used Peloton bike price around $400": ["$400"],
            "median rent San Francisco 1 bedroom $3,000-$3,500": ["$3,000", "$3,500"],
            "is 45% of startups profitable": ["45%"],
            "seed round size 2.5 million median": ["2.5 million"],
            "h100 rental under 2 dollars per hour": ["2 dollars"],
            "saas churn 5-7 percent": ["5", "7 percent"],
            "\"$447\" peloton": ["$447"],
            "average salary ~€55k berlin": ["€55k"],
            "laptops under 1000": ["1000"],
            "market size between 40 and 60 billion": ["40", "60 billion"],
            "market size 40 to 60 billion dollars": ["40", "60 billion dollars"],
        }
        for q, want in cases.items():
            with self.subTest(q=q):
                self.assertEqual(guesses(q), want)

    def test_clean(self):
        for q in [
            "used peloton bike price distribution 2026",
            "top 10 CRM tools for startups",
            "gpt-4o vs claude pricing per 1M tokens",
            "iphone 15 pro max price",
            "covid-19 vaccine efficacy study",
            "december 12 2026 hacker news",
            "python 3.12 release notes",
            "1080p monitor reviews",
            "rent prices 2020-2024 trend",
            "5 best budget laptops",
            "meeting at 10:30 timezone",
        ]:
            with self.subTest(q=q):
                self.assertEqual(guesses(q), [])

    def test_strict_flags_bare_numbers(self):
        self.assertEqual(guesses("iphone 15 pro max price", strict=True), ["15"])

    def test_grounded_in_user_words(self):
        self.assertEqual(guesses("used peloton price $447", "my friend paid 447 dollars"), [])
        self.assertEqual(guesses("used peloton price $450", "my friend paid 447 dollars"), ["$450"])

    def test_grounded_with_rounding_and_magnitudes(self):
        self.assertEqual(guesses("revenue 1.2 million", "revenue was 1,234,567"), [])
        self.assertEqual(guesses("revenue $3m", "about 3 million users"), [])
        self.assertEqual(guesses("revenue $4m", "about 3 million users"), ["$4m"])

    def test_strip_guesses(self):
        q = "used Peloton bike price around $400"
        f, _ = bf.analyze(q, set())
        self.assertEqual(bf.strip_guesses(q, f), "used Peloton bike price")
        q = "median rent SF $3,000-$3,500 per month"
        f, _ = bf.analyze(q, set())
        self.assertEqual(bf.strip_guesses(q, f), "median rent SF per month")
        q = "market size between 40 and 60 billion"
        f, _ = bf.analyze(q, set())
        self.assertEqual(bf.strip_guesses(q, f), "market size")


def line(**d):
    return json.dumps(d) + "\n"


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home")
        self.transcript = os.path.join(self.tmp.name, "sess.jsonl")
        with open(self.transcript, "w") as f:
            f.write(line(type="user", message={"role": "user", "content": "What does a used Peloton cost?"}))
            # The model's own text and thinking are NOT evidence.
            f.write(line(type="assistant", message={"role": "assistant", "content": [
                {"type": "thinking", "thinking": "probably $450"},
                {"type": "text", "text": "I expect about $450."}]}))
            # Tool results ARE evidence.
            f.write(line(type="user", message={"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1",
                 "content": [{"type": "text", "text": "Listings: $375, $520, $1,145"}]}]}))

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload, mode="warn", stdin=None):
        env = dict(os.environ, BLINDFOLD_HOME=self.home, BLINDFOLD_MODE=mode)
        env.pop("BLINDFOLD_STRICT", None)
        base = {"session_id": "s1", "transcript_path": self.transcript, "cwd": self.tmp.name}
        data = stdin if stdin is not None else json.dumps(dict(base, **payload))
        p = subprocess.run([sys.executable, SCRIPT, "hook"], input=data, env=env,
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def search(self, query, mode="warn", tool="WebSearch", key="query"):
        return self.run_hook({"hook_event_name": "PreToolUse", "tool_name": tool,
                              "tool_input": {key: query}}, mode)

    def test_clean_query_no_output(self):
        self.assertIsNone(self.search("used peloton bike resale prices"))

    def test_number_from_tool_result_is_grounded(self):
        self.assertIsNone(self.search("used peloton $520 listing", mode="block"))

    def test_number_only_in_model_text_is_flagged(self):
        out = self.search("used peloton around $450", mode="block")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_warn(self):
        out = self.search("used peloton around $450")
        hso = out["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", hso)  # does not change permission flow
        self.assertIn("$450", hso["additionalContext"])
        self.assertIn("Blindfold", out["systemMessage"])

    def test_block_then_identical_retry_passes(self):
        out = self.search("used peloton around $450", mode="block")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("used peloton", out["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(self.search("used peloton around $450", mode="block"))

    def test_rewrite(self):
        out = self.search("used peloton price around $450", mode="rewrite")
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["updatedInput"], {"query": "used peloton price"})
        self.assertNotIn("permissionDecision", hso)

    def test_rewrite_falls_back_to_block_when_nothing_left(self):
        out = self.search("$450", mode="rewrite")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_off(self):
        self.assertIsNone(self.search("used peloton around $450", mode="off"))

    def test_webfetch_url_and_prompt(self):
        out = self.run_hook({"hook_event_name": "PreToolUse", "tool_name": "WebFetch", "tool_input": {
            "url": "https://duckduckgo.com/html/?q=peloton+price+%24450",
            "prompt": "Confirm the price is around $450"}}, mode="rewrite")
        new = out["hookSpecificOutput"]["updatedInput"]
        self.assertEqual(new["url"], "https://duckduckgo.com/html/?q=peloton+price")
        self.assertEqual(new["prompt"], "Confirm the price")

    def test_mcp_list_of_queries(self):
        out = self.run_hook({"hook_event_name": "PreToolUse", "tool_name": "mcp__exa__web_search",
                             "tool_input": {"queries": ["peloton resale", "peloton $450 used"]}},
                            mode="rewrite")
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["queries"],
                         ["peloton resale", "peloton used"])

    def test_user_prompt_submit_grounds_numbers(self):
        self.run_hook({"hook_event_name": "UserPromptSubmit", "prompt": "is $610 a fair price?"})
        self.assertIsNone(self.search("used peloton $610 fair price", mode="block"))

    def test_subagent_transcript_is_evidence(self):
        sub = os.path.join(self.tmp.name, "sess", "subagents")
        os.makedirs(sub)
        with open(os.path.join(sub, "agent-x.jsonl"), "w") as f:
            f.write(line(type="user", message={"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t9", "content": "sold for $699"}]}))
        self.assertIsNone(self.search("peloton sold $699", mode="block"))

    def test_log_and_report(self):
        self.search("used peloton bike resale prices")
        self.search("used peloton around $450", mode="rewrite")
        self.run_hook({"hook_event_name": "SessionEnd", "reason": "other"})
        with open(os.path.join(self.home, "reports", "s1.md")) as f:
            report = f.read()
        self.assertIn("Searches checked: **2**", report)
        self.assertIn("Smuggled guesses: **1** (50%)", report)
        self.assertIn("sent as `used peloton`", report)
        self.assertFalse(os.path.exists(os.path.join(self.home, "state", "s1.json")))

    def test_fails_open_on_garbage(self):
        self.assertIsNone(self.run_hook({}, stdin="not json"))
        self.assertTrue(os.path.exists(os.path.join(self.home, "errors.log")))


class Install(unittest.TestCase):
    def test_install_merges_and_uninstall_restores(self):
        with tempfile.TemporaryDirectory() as proj:
            sp = os.path.join(proj, ".claude", "settings.json")
            os.makedirs(os.path.dirname(sp))
            other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo hi"}]}
            with open(sp, "w") as f:
                json.dump({"model": "x", "hooks": {"PreToolUse": [other]}}, f)
            run = lambda *a: subprocess.run([sys.executable, SCRIPT] + list(a),  # noqa: E731
                                            capture_output=True, text=True, check=True)
            run("install", "--project", proj)
            run("install", "--project", proj)  # idempotent
            with open(sp) as f:
                s = json.load(f)
            self.assertEqual(s["model"], "x")
            self.assertEqual(len(s["hooks"]["PreToolUse"]), 2)
            self.assertEqual(len(s["hooks"]["SessionEnd"]), 1)
            run("uninstall", "--project", proj)
            with open(sp) as f:
                s = json.load(f)
            self.assertEqual(s, {"model": "x", "hooks": {"PreToolUse": [other]}})


if __name__ == "__main__":
    unittest.main()
