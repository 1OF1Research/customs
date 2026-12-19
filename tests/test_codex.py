"""Codex CLI: the same checks behind Codex's PreToolUse hook, where web search is the local `webrun` tool."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "customs.py")
sys.path.insert(0, ROOT)
import customs  # noqa: E402


class CodexHook(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()

    def hook(self, event, mode="block", sid="c1"):
        event = dict(event, session_id=sid, turn_id="t1", cwd=".", model="gpt-6-luna")
        env = dict(os.environ, CUSTOMS_HOME=self.home, CUSTOMS_MODE=mode)
        env.pop("NO_COLOR", None)
        p = subprocess.run([sys.executable, SCRIPT, "hook", "codex"], input=json.dumps(event).encode(),
                           env=env, capture_output=True)
        self.assertEqual(p.returncode, 0)  # never block Codex by crashing
        return json.loads(p.stdout) if p.stdout.strip() else None

    def search(self, *queries, mode="block", sid="c1"):
        return self.hook({"hook_event_name": "PreToolUse", "tool_name": "webrun",
                          "tool_input": {"search_query": [{"q": q} for q in queries], "response_length": "short"}},
                         mode, sid)

    def test_block_denies_with_the_instruction_as_reason(self):
        out = self.search("road bike reviews", "best road bike under $800")
        h = out["hookSpecificOutput"]
        self.assertEqual(h["permissionDecision"], "deny")
        self.assertIn('Search instead: "best road bike"', h["permissionDecisionReason"])
        self.assertIn("Only this one search was stopped", h["permissionDecisionReason"])
        self.assertNotIn("additionalContext", h)
        self.assertNotIn("\033", out["systemMessage"])

    def test_warn_tells_the_model_and_names_codex(self):
        out = self.search("best road bike under $800", mode="warn")
        self.assertIn("Codex", out["systemMessage"])
        self.assertIn("customs", out["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("permissionDecision", out["hookSpecificOutput"])

    def test_warn_quotes_each_guessed_query_and_says_web_search(self):
        # Codex batches queries: the note must quote the one each guess came from, in plain words.
        out = self.search("road bike reviews", "best road bike under $800", "road bike under $1200 RTINGS",
                          mode="warn")
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn('your web search "best road bike under $800" and "road bike under $1200 RTINGS" ran', ctx)
        self.assertNotIn("webrun", ctx)
        self.assertIn("customs stopped this web search", self.search("best road bike under $800")
                      ["hookSpecificOutput"]["permissionDecisionReason"])

    def test_rewrite_changes_only_the_guessed_query(self):
        out = self.search("road bike reviews", "best road bike under $800", mode="rewrite")
        qs = out["hookSpecificOutput"]["updatedInput"]["search_query"]
        self.assertEqual([q["q"] for q in qs], ["road bike reviews", "best road bike"])
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["response_length"], "short")

    def test_number_the_user_gave_stays(self):
        self.hook({"hook_event_name": "UserPromptSubmit", "prompt": "I was offered €85,000 in Berlin. Fair?"})
        self.assertIsNone(self.search("senior engineer salary Berlin €85,000"))

    def test_number_from_the_session_log_stays_and_the_models_own_does_not(self):
        log = os.path.join(self.home, "rollout.jsonl")
        lines = [
            {"type": "response_item", "payload": {"type": "message", "role": "user",
                                                  "content": [{"type": "input_text", "text": "Plan our offsite."}]}},
            {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "x",
                                                  "output": [{"type": "input_text", "text": "Budget: 4,200 euros."}]}},
            {"type": "response_item", "payload": {"type": "message", "role": "assistant",
                                                  "content": [{"type": "output_text", "text": "Maybe $900?"}]}},
        ]
        with open(log, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(x) for x in lines) + "\n")
        ev = {"hook_event_name": "PreToolUse", "tool_name": "webrun", "transcript_path": log}
        self.assertIsNone(self.hook(dict(ev, tool_input={"search_query": [{"q": "Lisbon offsite venue 4,200 euros"}]})))
        self.assertIsNotNone(self.hook(dict(ev, tool_input={"search_query": [{"q": "Lisbon offsite venue $900"}]})))

    def test_other_tools_are_left_alone(self):
        self.assertIsNone(self.hook({"hook_event_name": "PreToolUse", "tool_name": "exec",
                                     "tool_input": {"cmd": "echo $800"}}))
        self.assertIsNone(self.hook({"hook_event_name": "PreToolUse", "tool_name": "webrun",
                                     "tool_input": "not a dict"}))


class CodexInstall(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, PYTHONIOENCODING="utf-8",
                        XDG_CONFIG_HOME=os.path.join(self.home, ".config"),
                        CUSTOMS_HOME=os.path.join(self.home, ".customs"), CODEX_HOME=os.path.join(self.home, ".codex"))
        self.hooks = os.path.join(self.home, ".codex", "hooks.json")

    def run_customs(self, *args):
        return subprocess.run([sys.executable, SCRIPT] + list(args), env=self.env, capture_output=True,
                              stdin=subprocess.DEVNULL)

    def test_matcher_covers_web_search_and_mcp_search(self):
        import re
        for name in ("webrun", "web_search", "mcp__exa__web_search_exa"):
            self.assertTrue(re.match(customs.CODEX_MATCHER, name), name)
        for name in ("exec", "apply_patch", "Bash"):
            self.assertFalse(re.match(customs.CODEX_MATCHER, name), name)

    @unittest.skipUnless(shutil.which("codex"), "Codex is wired up only where it's detected")
    def test_install_adds_hooks_keeps_others_and_uninstall_removes_only_ours(self):
        os.makedirs(os.path.dirname(self.hooks))
        theirs = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo done"}]}]}}
        with open(self.hooks, "w", encoding="utf-8") as f:
            json.dump(theirs, f)
        out = self.run_customs("install").stdout.decode("utf-8")
        self.assertIn("Codex CLI", out)
        self.assertIn("/hooks", out)
        with open(self.hooks, encoding="utf-8") as f:
            cfg = json.load(f)
        cmd = cfg["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertIn("'hook','codex'", cmd)
        self.assertEqual(cfg["hooks"]["Stop"], theirs["hooks"]["Stop"])
        self.run_customs("uninstall")
        with open(self.hooks, encoding="utf-8") as f:
            self.assertEqual(json.load(f), theirs)


class CodexNotApprovedYet(unittest.TestCase):
    """Codex skips a hook nobody approved with /hooks and says nothing: doctor must tell."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, PYTHONIOENCODING="utf-8", NO_COLOR="1",
                        XDG_CONFIG_HOME=os.path.join(self.home, ".config"), CUSTOMS_NO_MODIFY_PATH="1",
                        CUSTOMS_HOME=os.path.join(self.home, ".customs"), CODEX_HOME=os.path.join(self.home, ".codex"))
        for k in ("CUSTOMS_MODE", "MSYSTEM"):
            self.env.pop(k, None)
        self.env["PATH"] = os.pathsep.join(d for d in self.env.get("PATH", "").split(os.pathsep)
                                           if ".customs" not in d and os.path.join(".local", "bin") not in d)
        os.makedirs(os.path.join(self.home, ".codex"))  # Codex is detected by its folder
        self.seen = os.path.join(self.home, ".customs", "codex-seen")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_customs(self, *args, stdin=None):
        return subprocess.run([sys.executable, SCRIPT] + list(args), env=self.env, capture_output=True,
                              input=stdin, timeout=120).stdout.decode("utf-8")

    def test_doctor_says_codex_has_not_run_the_hook_until_it_does(self):
        self.run_customs("install")
        self.assertIn("not run by Codex yet: approve it with /hooks", self.run_customs("doctor"))
        self.assertFalse(os.path.exists(self.seen))  # doctor's own test runs in a throwaway home
        self.run_customs("hook", "codex", stdin=json.dumps(
            {"hook_event_name": "UserPromptSubmit", "session_id": "c1", "prompt": "hi"}).encode())
        self.assertTrue(os.path.exists(self.seen))
        out = self.run_customs("doctor")
        self.assertNotIn("not run by Codex yet", out)
        self.assertRegex(out, r"Codex CLI\s+on, and it caught a test guess")
        self.run_customs("install")  # nothing changed in hooks.json, so Codex's approval still holds
        self.assertTrue(os.path.exists(self.seen))
        self.run_customs("uninstall")  # a changed hook needs /hooks again
        self.assertFalse(os.path.exists(self.seen))


if __name__ == "__main__":
    unittest.main()
