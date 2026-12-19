"""Regressions from the December 2026 audit: detection, suggestions and per-session state.
Run: python3 -m unittest discover -s tests"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "customs.py")
sys.path.insert(0, ROOT)
import customs as bf  # noqa: E402

ACT = ("amount", "loaded")


def held(query, context=""):
    acted, _, _ = bf.analyze(query, bf.Evidence.from_text(context), ACT)
    return [f["text"] for f in acted]


def neutral(query, context=""):
    acted, _, _ = bf.analyze(query, bf.Evidence.from_text(context), ACT)
    return bf.strip_guesses(query, acted)


class NumberWords(unittest.TestCase):
    """CC-1, DET-11: a budget the user gave in words is theirs."""

    def test_word_amounts_ground_the_query(self):
        for q, ctx in [
            ("used car under $1,500", "I have about fifteen hundred bucks to spend on a used car in Phoenix."),
            ("rent under $2,000 Austin", "My budget is two grand a month for a 1-bedroom in Austin."),
            ("rent under $2,000", "2 grand a month for rent"),
            ("condo price $500,000", "We can spend half a million on a condo"),
            ("salary $120,000 taxes", "I make 120 grand"),
            ("best laptop under $1,000", "best laptop under a thousand dollars"),
            ("best TV under $800", "eight hundred dollars for a TV"),
            ("salary $85,000 good", "I make eighty-five thousand"),
            ("budget $1,500 car", "one thousand five hundred for a car"),
            ("mortgage rate 6.5%", "my mortgage rate is six and a half percent"),
        ]:
            with self.subTest(q=q):
                self.assertEqual(held(q, ctx), [])

    def test_word_parser(self):
        self.assertEqual(bf.word_numbers("two and a half million"), {2500000.0})
        self.assertEqual(bf.word_numbers("twenty-five hundred"), {2500.0})
        self.assertEqual(bf.word_numbers("a used car"), set())  # "a" alone is no number
        self.assertEqual(bf.word_numbers("the Grand Canyon"), set())

    def test_no_new_grounding(self):
        self.assertEqual(held("5G phone under $5,000", "I want a 5G phone"), ["$5,000"])
        self.assertEqual(held("used car $1", "I want a used car"), ["$1"])

    def test_top_one_percent_names_a_group(self):
        self.assertEqual(held("income top 1% US", "what income puts you in the top one percent in the US?"), [])
        self.assertEqual(held("ChatGPT use top 10% adults", "What share of US adults have used ChatGPT?"), ["10%"])


class Ranges(unittest.TestCase):
    """CC-2, DET-1: both ends of a range go, and no "-95k" is ever left to exclude pages."""

    def test_both_bounds_are_caught(self):
        ask = "what do senior engineers make in Berlin"
        for q, want in [("senior engineer salary Berlin 85k-95k", ["85k", "95k"]),
                        ("salary Berlin $85k-95k", ["$85k", "95k"]),
                        ("salary Berlin 85K-95K", ["85K", "95K"]),
                        ("salary Berlin 85,000-95,000", ["85,000", "95,000"]),
                        ("salary Berlin $85,000-95,000", ["$85,000", "95,000"])]:
            with self.subTest(q=q):
                self.assertEqual(held(q, ask), want)
                self.assertNotIn("-", neutral(q, ask))
        self.assertEqual(neutral("teacher salary Ohio 50k-60k"), "teacher salary Ohio")
        self.assertEqual(neutral("laptop $800-1000 best", "what laptop should I buy?"), "laptop best")

    def test_ids_and_locators_stay_clear(self):
        for q in ["gpt-4 vs gpt-5", "CVE-2024-3094 xz backdoor", "CVE-2021-44228 log4j", "RFC-7231 semantics",
                  "pages 10-20 of the report summary", "top 5-10 best laptops", "call 555-0100, then"]:
            with self.subTest(q=q):
                self.assertEqual(held(q), [])

    def test_zero_to_sixty(self):
        self.assertEqual(held("Tesla Model Y 0 to 60 mph", "How fast is a Model Y?"), [])
        self.assertEqual(held("Porsche Taycan 0 to 100 km/h time", "How fast is a Taycan?"), [])
        self.assertEqual(held("salary range 0 to 100k"), ["0", "100k"])  # money ranges stay together


class Magnitudes(unittest.TestCase):
    """DET-2: "salary 150k" is as much a guess as "salary 150000"; "200k tokens" is not."""

    def test_money_magnitudes(self):
        for q, want in [("senior engineer salary Berlin 85k", ["85k"]), ("house price 500k Denver", ["500k"]),
                        ("Tesla market cap $1.2T", ["$1.2T"]), ("OpenAI valuation 300B", ["300B"]),
                        ("house price 1.2m London", ["1.2m"])]:
            with self.subTest(q=q):
                self.assertEqual(held(q), want)

    def test_counts_and_names_are_not_money(self):
        for q in ["GPT-4 128k context cost", "Claude API cost 200k tokens", "OpenAI API price per 1M tokens",
                  "best 4k TV price", "10k gold chain price", "14k white gold ring price", "10k race entry fee cost",
                  "Honda Civic 60k miles worth", "401k match average salary", "457b plan cost", "3M stock price",
                  "10m hdmi cable price", "1T SSD price", "Mistral 7B hosting price",
                  "best cloud GPU for LLM fine-tuning 7B LoRA cost comparison 2026"]:
            with self.subTest(q=q):
                self.assertEqual(held(q), [])


class Currencies(unittest.TestCase):
    """DET-7, DET-8, DET-9, DET-10."""

    def test_regional_dollars_go_whole(self):
        for q, want in [("rent Toronto 1 bedroom C$2,400", "rent Toronto 1 bedroom"),
                        ("rent Sydney 1 bedroom A$600 per week", "rent Sydney 1 bedroom per week"),
                        ("rent Hong Kong HK$15,000", "rent Hong Kong"), ("rent Sao Paulo R$3.000", "rent Sao Paulo"),
                        ("salary Bangalore ₹25 lakh", "salary Bangalore"), ("salary Paris 55 000 €", "salary Paris"),
                        ("salary Zurich CHF 120'000", "salary Zurich")]:
            with self.subTest(q=q):
                self.assertEqual(neutral(q), want)

    def test_more_currencies(self):
        for q in ["rent Dubai AED 6000", "rent Beijing 5000 RMB", "rent Beijing 5000 yuan", "salary Warsaw 15000 zł",
                  "salary Bangalore Rs 25 lakh", "Mumbai flat price 1.5 crore", "salary Stockholm 45 000 kr",
                  "gas price 3.49 California", "coffee costs 5.50 Seattle"]:
            with self.subTest(q=q):
                self.assertTrue(held(q))
        for q in ["Audi RS 3 price", "top 10 100 meter sprinters", "Stockholm 2 rum 12 lägenhet",
                  "k8s 1.31 price changes", "Minecraft 1.20.4 price", "Ozempic 0.25 mg price"]:
            with self.subTest(q=q):
                self.assertEqual(held(q), [])
        self.assertEqual(neutral("electricity cost 0.10 per kWh Texas"), "electricity cost per kWh Texas")

    def test_grouped_thousands_ground(self):
        self.assertEqual(held("salary Paris €85,000 offer fair", "I was offered 85 000 € in Paris. Fair?"), [])
        self.assertEqual(held("salary Zurich CHF 120,000 offer", "I got an offer of CHF 120'000 in Zurich"), [])
        self.assertEqual(held("rent Berlin €1.200", "Ich zahle 1200 € Miete in Berlin"), [])
        self.assertEqual(held("rent Berlin €1.200", "Miete Berlin?"), ["€1.200"])


class Labels(unittest.TestCase):
    """DET-4, DET-13: workload sizes and keyboard sizes say what to look up."""

    def test_workload_sizes(self):
        for q, ctx in [("PostgreSQL query performance 10 million rows", "my postgres queries are slow"),
                       ("Kafka throughput 1 million messages per second benchmark", "How fast is Kafka?"),
                       ("Redis 7.2 memory usage 1 million keys", "How much memory does Redis use?")]:
            with self.subTest(q=q):
                self.assertEqual(held(q, ctx), [])
        for q in ["GPT-4 trained on 13 trillion tokens", "Threads 100 million users", "Postgres table 10 million rows",
                  "Roman Empire population 60 million"]:
            with self.subTest(q=q):
                self.assertTrue(held(q))

    def test_keyboard_sizes(self):
        self.assertEqual(held("mechanical keyboard 65% vs 75%", "which keyboard layout should I get?"), [])
        self.assertEqual(held("board approval 65%"), ["65%"])
        self.assertEqual(held("65% of keyboard users prefer"), ["65%"])


class Loaded(unittest.TestCase):
    """DET-3, OC-2, DET-12."""

    def test_described_symptoms_and_quantities(self):
        for q, ctx in [("why is my internet so slow", "My internet is slow, how can I fix it?"),
                       ("why is my laptop so slow after update", "My laptop got slower after the update"),
                       ("why is my python script using so much memory", "my python script uses a lot of memory"),
                       ("why is npm install taking so long", "npm install is slow"),
                       ("why are there so many node_modules files", "node_modules is huge")]:
            with self.subTest(q=q):
                self.assertEqual(held(q, ctx), [])
        self.assertTrue(held("why is my internet so slow"))
        self.assertTrue(held("why is Peloton so expensive", "What's a used Peloton worth?"))

    def test_documented_events(self):
        for q in ["Silicon Valley Bank collapse 2023 explained", "Theranos fraud trial verdict",
                  "2008 financial crisis Lehman collapse", "FTX collapse what happened"]:
            with self.subTest(q=q):
                self.assertEqual(held(q, "Tell me what happened"), [])
        self.assertEqual(held("housing market collapse coming", "Should I buy a house?"), ["collapse"])
        self.assertEqual(held("why egg prices fell 2025 wholesale collapse analysis"), ["collapse"])
        # Neither "trends" salad nor "housing market coming": the noun is the topic, so warn, never rewrite.
        self.assertIsNone(bf.check("housing market collapse coming", "Should I buy a house?")["neutral"])

    def test_readable_suggestions(self):
        for q, want in [("is crypto staking a scam", "crypto staking reviews"),
                        ("electrician hourly wage Chicago $45 an hour", "electrician hourly wage Chicago"),
                        ("BMW 330i lease $450 a month", "BMW 330i lease per month"),
                        ("plumber earns 80000 a year Florida", "plumber salary per year Florida"),
                        ("laptop for 1000 dollars best", "laptop best"),
                        ("90% of startups fail statistic source", "startups fail statistic source")]:
            with self.subTest(q=q):
                self.assertEqual(neutral(q), want)


class State(unittest.TestCase):
    """SEC-7, SEC-8, OC-3, SEC-14, OC-4."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"CUSTOMS_HOME": os.path.join(self.tmp, ".customs")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_noise_is_not_kept_and_state_is_capped(self):
        ev = bf.Evidence()
        ev.add("id 550e8400-e29b-41d4-a716-446655440000 sha 9f86d081884c7d65 postgresql " + "x" * 40, "tool")
        self.assertIn("postgresql", ev.words)
        self.assertFalse([w for w in ev.words if len(w) > 30 or w in ("9f86d081884c7d65", "446655440000")])
        st = bf.load_state("cap")
        with mock.patch.object(bf, "MAX_STATE_WORDS", 3), mock.patch.object(bf, "MAX_STATE_NUMBERS", 2):
            ev = bf.Evidence(words=["old"])
            for text in ("one 1", "two 2", "three 3"):
                ev.add(text, "tool")
            bf.store_evidence(st, ev)
        self.assertEqual(st["words"], ["one", "two", "three"])  # the oldest go first
        self.assertEqual(st["evidence"], [2.0, 3.0])

    def test_unchanged_state_is_not_rewritten(self):
        cfg = {"mode": "warn", "act_on": ACT}
        inp = {"session_id": "same", "tool_name": "WebSearch", "tool_input": {"query": "rent trends Austin"}}
        bf.handle_userpromptsubmit({"session_id": "same", "prompt": "rent in Austin?"}, cfg)
        p = bf.state_path("same")
        before = os.path.getmtime(p)
        time.sleep(0.05)
        with mock.patch.object(bf, "write_json", side_effect=AssertionError("rewritten")):
            bf.handle_pretooluse(inp, cfg)
        self.assertEqual(os.path.getmtime(p), before)

    def test_huge_prompt_is_capped(self):
        with mock.patch.object(bf, "MAX_PROMPT", 10):
            bf.handle_userpromptsubmit({"session_id": "big", "prompt": "short one " + "uniqueword " * 5}, {})
        self.assertNotIn("uniqueword", bf.load_state("big")["user_words"])

    def test_old_state_is_pruned(self):
        cfg = {"mode": "warn", "act_on": ACT}
        bf.handle_userpromptsubmit({"session_id": "old", "prompt": "hi"}, cfg)
        old = time.time() - bf.STATE_MAX_AGE - 60
        os.utime(bf.state_path("old"), (old, old))
        marker = os.path.join(bf.path("state"), ".pruned")
        bf.handle_userpromptsubmit({"session_id": "new", "prompt": "hi"}, cfg)
        self.assertTrue(os.path.exists(bf.state_path("old")))  # pruned at most once a day
        yesterday = time.time() - 86400 - 60
        os.utime(marker, (yesterday, yesterday))
        bf.handle_userpromptsubmit({"session_id": "new", "prompt": "hi again"}, cfg)
        self.assertFalse(os.path.exists(bf.state_path("old")))
        self.assertTrue(os.path.exists(bf.state_path("new")))

    def test_parallel_blocks_are_all_remembered(self):
        cfg = {"mode": "block", "act_on": ACT}
        real = bf.gather_evidence
        nested = []

        def gather(inp, st):  # another search blocks and saves while this one is deciding
            if not nested:
                nested.append(1)
                bf.handle_pretooluse({"session_id": "race", "tool_name": "WebSearch",
                                      "tool_input": {"query": "used bike price $300"}}, cfg)
            return real(inp, st)

        with mock.patch.object(bf, "gather_evidence", gather):
            bf.handle_pretooluse({"session_id": "race", "tool_name": "WebSearch",
                                  "tool_input": {"query": "used bike price $450"}}, cfg)
        self.assertEqual(len(bf.load_state("race")["blocked"]), 2)

    def test_gemini_style_events_carry_the_model(self):
        bf.handle_gemini_beforetool({"session_id": "oc", "tool_name": "websearch", "model": "mimo-v2.6-flash-free",
                                     "tool_input": {"query": "rent Austin $1,500"}}, {"mode": "warn", "act_on": ACT})
        with open(bf.path("logs", "oc.jsonl"), encoding="utf-8") as f:
            self.assertEqual(json.loads(f.readline())["model"], "mimo-v2.6-flash-free")


@unittest.skipUnless(shutil.which("node"), "needs node to run the OpenCode plugin")
class OpenCodePluginEvents(unittest.TestCase):
    """OC-3, OC-4: the plugin sends the model and cwd, and a deleted session's state goes with it."""

    def test_model_cwd_and_session_deleted(self):
        d = tempfile.mkdtemp()
        try:
            plugin = os.path.join(d, "customs.mjs")
            with open(plugin, "w", encoding="utf-8") as f:
                f.write(bf.OPENCODE_PLUGIN.replace("__CUSTOMS_PYTHON__", sys.executable.replace("\\", "/"))
                        .replace("__CUSTOMS_SCRIPT__", SCRIPT.replace("\\", "/")))
            runner = os.path.join(d, "run.mjs")
            with open(runner, "w", encoding="utf-8") as f:
                f.write("""
import { pathToFileURL } from "node:url"
import { existsSync } from "node:fs"
const { Customs } = await import(pathToFileURL(process.argv[2]).href)
const p = await Customs({ directory: "/work/proj" })
await p["chat.message"]({ sessionID: "ses1", model: { providerID: "opencode", modelID: "mimo-v2.6-flash-free" } },
                        { parts: [{ type: "text", text: "rent in Austin?" }] })
await p["tool.execute.before"]({ tool: "websearch", sessionID: "ses1", callID: "c1" }, { args: { query: "rent Austin trends" } })
await p.event({ event: { type: "session.idle", properties: { sessionID: "ses1" } } })
console.log("after idle: " + existsSync(process.argv[3]))
await p.event({ event: { type: "session.deleted", properties: { info: { id: "ses1" } } } })
""")
            home = os.path.join(d, ".customs")
            env = dict(os.environ, CUSTOMS_HOME=home, CUSTOMS_MODE="warn")
            state = os.path.join(home, "state", "ses1.json")
            r = subprocess.run(["node", runner, plugin, state], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("after idle: true", r.stdout)  # idle comes after every turn: the state stays
            with open(os.path.join(home, "logs", "ses1.jsonl"), encoding="utf-8") as f:
                row = json.loads(f.readline())
            self.assertEqual((row["model"], row["cwd"]), ("mimo-v2.6-flash-free", "/work/proj"))
            self.assertFalse(os.path.exists(state))  # session.deleted removed it
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
