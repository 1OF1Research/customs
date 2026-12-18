"""Gemini CLI adapter: the same checks behind BeforeAgent / BeforeTool / AfterTool."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "customs.py")
sys.path.insert(0, ROOT)
import customs  # noqa: E402


class GeminiHook(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()

    def hook(self, event, mode="block", sid="g1"):
        event = dict(event, session_id=sid, cwd=".")
        env = dict(os.environ, CUSTOMS_HOME=self.home, CUSTOMS_MODE=mode)
        env.pop("NO_COLOR", None)  # Gemini gets plain text even when colour is allowed
        p = subprocess.run([sys.executable, SCRIPT, "hook"], input=json.dumps(event).encode(),
                           env=env, capture_output=True)
        self.assertEqual(p.returncode, 0)  # never block Gemini by crashing
        return json.loads(p.stdout) if p.stdout.strip() else None

    def search(self, query, mode="block", sid="g1"):
        return self.hook({"hook_event_name": "BeforeTool", "tool_name": "google_web_search",
                          "tool_input": {"query": query}}, mode, sid)

    def test_block_denies_with_a_short_instruction(self):
        out = self.search("used peloton bike sell for 500")
        self.assertEqual(out["decision"], "deny")
        self.assertIn('"500" is an amount nobody gave', out["systemMessage"])
        self.assertNotIn("\033", out["systemMessage"])  # Gemini shows escape codes literally
        self.assertIn('Search instead: "used peloton bike"', out["reason"])
        self.assertLess(len(out["reason"]), 260)  # shown to the user as the tool error, so keep it short
        self.assertIn("Gemini", self.search("best laptop under $800", "warn", "g2")["systemMessage"])

    def test_number_the_user_gave_stays(self):
        self.hook({"hook_event_name": "BeforeAgent", "prompt": "I was offered €85,000 in Berlin. Fair?"})
        self.assertIsNone(self.search("senior engineer salary Berlin €85,000"))

    def test_number_from_a_result_stays(self):
        self.hook({"hook_event_name": "AfterTool", "tool_name": "google_web_search",
                   "tool_input": {"query": "used peloton prices"},
                   "tool_response": {"llmContent": "Listings show the original Bike at $520."}})
        self.assertIsNone(self.search("used peloton $520 listing"))

    def test_rewrite_changes_the_query_and_tells_the_model_after(self):
        q = {"query": "best budget noise cancelling headphones under $100"}
        out = self.search(q["query"], "rewrite", "g3")
        self.assertEqual(out["hookSpecificOutput"]["tool_input"]["query"], "best budget noise cancelling headphones")
        after = self.hook({"hook_event_name": "AfterTool", "tool_name": "google_web_search", "tool_input": q,
                           "tool_response": {"llmContent": "results"}}, "rewrite", "g3")
        self.assertIn("customs removed", after["hookSpecificOutput"]["additionalContext"])

    def test_page_question_and_other_tools_are_never_blocked(self):
        out = self.hook({"hook_event_name": "BeforeTool", "tool_name": "web_fetch",
                         "tool_input": {"prompt": "Is the iPhone 16 Pro still around $999? https://apple.com"}})
        self.assertNotIn("decision", out)
        self.assertIsNone(self.hook({"hook_event_name": "BeforeTool", "tool_name": "read_file",
                                     "tool_input": {"path": "x"}}))
        self.assertIsNone(self.hook({"hook_event_name": "BeforeTool", "tool_name": "google_web_search",
                                     "tool_input": "not a dict"}))


class PricedBareNumbers(unittest.TestCase):
    def test_bare_number_after_price_words_is_an_amount(self):
        for q in ("used peloton bike sell for 500", "iphone 15 worth 600", "apartment rent costs 1200 Lisbon",
                  "college student laptop budget 800 1000 reviews"):  # Codex live run, Dec 18, 2026
            self.assertEqual(customs.check(q, "what does it cost?")["verdict"], "held", q)
        r = customs.check("college student laptop budget 800 1000 reviews", "which laptop?")
        self.assertEqual(r["neutral"], "college student laptop budget reviews")

    def test_counts_and_names_stay_numbers(self):
        for q in ("fortune 500 companies list", "how much does it cost 10 people", "wedding costs 150 guests NYC",
                  "sell for 2 days shipping",
                  # a spec, not a price (Codex live run, Dec 18, 2026)
                  "Apple MacBook Air M4 official price 13 inch", "laptop price 15-inch", 'monitor price 27" 4k',
                  "federal budget 2026", "best budget laptop 2026", "wedding budget 50 people"):
            self.assertEqual(customs.check(q, "what does it cost?")["verdict"], "clear", q)


if __name__ == "__main__":
    unittest.main()
