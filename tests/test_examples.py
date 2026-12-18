"""Tests for examples/: the integration patterns must run and do what they say.
Run: python3 -m unittest discover -s tests"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")
sys.path.insert(0, EX)
import python_guard  # noqa: E402
import tool_loop  # noqa: E402

_HOME = tempfile.mkdtemp(prefix="customs-examples-")
_SAVED = {}


def setUpModule():
    # Fresh CUSTOMS_HOME so a user's config (mode, act_on) can't change the results.
    for k in ("CUSTOMS_HOME", "CUSTOMS_MODE", "CUSTOMS_STRICT", "CUSTOMS_ACT_ON"):
        _SAVED[k] = os.environ.pop(k, None)
    os.environ["CUSTOMS_HOME"] = _HOME


def tearDownModule():
    for k, v in _SAVED.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    shutil.rmtree(_HOME, ignore_errors=True)


def run(cmd):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                       env=env, timeout=120)
    text = lambda b: b.decode("utf-8", "replace").replace("\r\n", "\n")
    return p.returncode, text(p.stdout), text(p.stderr)


class PythonGuard(unittest.TestCase):
    Q, ASKED, GIVEN = "best laptop under $800", "which laptop should I buy?", "my budget is $800"

    def guard(self, query, context, mode):
        sent = []
        out = python_guard.guarded_search(query, context, lambda q: sent.append(q) or ["r"],
                                          mode=mode, show=lambda line: None)
        return out, sent

    def test_cleared_searches_as_written(self):
        for mode in python_guard.MODES:
            out, sent = self.guard(self.Q, self.GIVEN, mode)
            self.assertEqual((out["action"], sent), ("searched", [self.Q]))

    def test_warn_searches_as_written(self):
        out, sent = self.guard(self.Q, self.ASKED, "warn")
        self.assertEqual((out["action"], sent), ("warned", [self.Q]))
        self.assertIn("is an amount nobody gave", out["check"]["display"])

    def test_block_sends_nothing_and_has_instruction(self):
        out, sent = self.guard(self.Q, self.ASKED, "block")
        self.assertEqual((out["action"], out["query"], sent), ("blocked", None, []))
        self.assertIn('Search instead: "best laptop"', out["check"]["instruction"])

    def test_rewrite_sends_neutral(self):
        out, sent = self.guard(self.Q, self.ASKED, "rewrite")
        self.assertEqual((out["action"], sent), ("rewrote", ["best laptop"]))
        out, sent = self.guard("is the iPhone 16 overpriced", "should I buy an iPhone 16?", "rewrite")
        self.assertEqual(sent, ["the iPhone 16 price"])

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            self.guard(self.Q, self.ASKED, "observe")

    def test_demo_runs(self):
        code, out, err = run([sys.executable, os.path.join(EX, "python_guard.py")])
        self.assertEqual(code, 0, err)
        self.assertIn("-> searching: best laptop\n", out)
        self.assertEqual(out.count("action: blocked"), 2)


class ToolLoop(unittest.TestCase):
    def test_model_retries_with_neutral_query(self):
        out = tool_loop.run("which laptop should I buy?", tool_loop.ScriptedModel("best laptop under $800"),
                            search_fn=lambda q: "pages for " + q, log=lambda line: None)
        self.assertEqual(out["searched"], ["best laptop"])
        first_result = out["messages"][2]["content"]
        self.assertTrue(first_result.startswith("customs: this search contains a guess"))

    def test_given_value_is_searched(self):
        out = tool_loop.run("my budget is $800, which laptop?", tool_loop.ScriptedModel("best laptop under $800"),
                            search_fn=lambda q: "pages for " + q, log=lambda line: None)
        self.assertEqual(out["searched"], ["best laptop under $800"])

    def test_tool_output_counts_as_evidence(self):
        res_text, res = tool_loop.guard_tool_call(
            {"name": "web_search", "arguments": {"query": "laptops under $1,299"}},
            ["which laptop?", "Review: the XPS 14 costs $1,299."], lambda q: "ok")
        self.assertEqual((res["verdict"], res_text), ("clear", "ok"))

    def test_script_runs(self):
        code, out, err = run([sys.executable, os.path.join(EX, "tool_loop.py")])
        self.assertEqual(code, 0, err)
        self.assertIn("searched: ['best laptop']", out)


def _git_sh():
    """A POSIX sh; on Windows prefer Git Bash's over WSL's bash.exe."""
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), r"C:\Program Files\Git"):
            for p in (os.path.join(base, "Git", "bin", "sh.exe"), os.path.join(base, "bin", "sh.exe")):
                if os.path.exists(p):
                    return p
        return None
    return shutil.which("sh")


SH, NODE = _git_sh(), shutil.which("node")
PS = shutil.which("pwsh") or shutil.which("powershell")


class OtherLanguages(unittest.TestCase):
    """The shell and Node examples, when those tools are installed."""

    def check_demo(self, out):
        self.assertIn("-> searching: best laptop\n", out)
        self.assertIn("-> searching: the iPhone 16 price", out)
        self.assertIn("-> not searched", out)
        self.assertIn('"$800" is an amount nobody gave', out)

    @unittest.skipUnless(NODE, "node not installed")
    def test_node(self):
        code, out, err = run([NODE, os.path.join(EX, "node_guard.mjs")])
        self.assertEqual(code, 0, err)
        self.check_demo(out)

    @unittest.skipUnless(SH, "sh not installed")
    def test_sh(self):
        code, out, err = run([SH, os.path.join(EX, "cli_guard.sh").replace("\\", "/")])
        self.assertEqual(code, 0, err)
        self.check_demo(out)
        self.assertTrue(out.rstrip().endswith("-> searching: best laptop under $800"))

    @unittest.skipUnless(PS, "PowerShell not installed")
    def test_powershell(self):
        code, out, err = run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              os.path.join(EX, "cli_guard.ps1")])
        self.assertEqual(code, 0, err)
        self.check_demo(out)


if __name__ == "__main__":
    unittest.main()
