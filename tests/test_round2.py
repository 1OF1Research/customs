"""Regressions from the second round of the December 2026 audit (R2-1 to R2-12).
Every test uses a temp HOME/USERPROFILE/CUSTOMS_HOME/CODEX_HOME/XDG_CONFIG_HOME and CUSTOMS_NO_MODIFY_PATH=1.
Run: python3 -m unittest discover -s tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "customs.py")
sys.path.insert(0, ROOT)
import customs as bf  # noqa: E402

ACT = ("amount", "loaded")
REAL_BINS = {os.path.normcase(os.path.join(os.path.expanduser("~"), *d))
             for d in ((".customs", "bin"), (".local", "bin"), ("bin",))}


def held(query, context=""):
    acted, _, _ = bf.analyze(query, bf.Evidence.from_text(context), ACT)
    return [f["text"] for f in acted]


class Home(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.realpath(self.tmp.name)
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, NO_COLOR="1", PYTHONIOENCODING="utf-8",
                        CUSTOMS_HOME=os.path.join(self.home, ".customs"), CUSTOMS_NO_MODIFY_PATH="1",
                        CODEX_HOME=os.path.join(self.home, ".codex"),
                        XDG_CONFIG_HOME=os.path.join(self.home, ".config"))
        for k in ("CUSTOMS_MODE", "CUSTOMS_DRY_RUN", "MSYSTEM", "CUSTOMS_ACT_ON", "CUSTOMS_STRICT"):
            self.env.pop(k, None)
        self.env["PATH"] = os.pathsep.join(p for p in self.env.get("PATH", "").split(os.pathsep)
                                           if os.path.normcase(os.path.normpath(p)) not in REAL_BINS)
        self.patch = mock.patch.dict(os.environ, self.env, clear=True)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def run_cli(self, *args, code=0, cwd=None, stdin=None):
        p = subprocess.run([sys.executable, SCRIPT] + list(args), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", input=stdin, timeout=120, cwd=cwd or self.home)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stdout + p.stderr)
        return p.stdout + p.stderr

    def write(self, p, text):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


class UserEvidenceIsNeverDropped(Home):
    """R2-1: the cap on a long session's evidence drops tool numbers only, never the user's."""

    def test_users_number_survives_a_flood_of_tool_numbers(self):
        cfg = {"mode": "warn", "act_on": ACT}
        bf.handle_userpromptsubmit({"session_id": "s", "prompt": "I need a laptop, my budget is $800"}, cfg)
        with mock.patch.object(bf, "MAX_STATE_NUMBERS", 5), mock.patch.object(bf, "MAX_STATE_WORDS", 5):
            for _ in range(2):
                st = bf.load_state("s")
                ev = bf.state_evidence(st)
                ev.add(" ".join("%d widgetword%d" % (n, n) for n in range(1000, 1100)), "tool")
                bf.store_evidence(st, ev)
                bf.save_state("s", st)
            st = bf.load_state("s")
            self.assertEqual(len(st["evidence"]), 5)  # tool evidence is still capped
            ev = bf.state_evidence(st)
        acted, _, grounded = bf.analyze("best laptop under $800", ev, ACT)
        self.assertEqual(([f["text"] for f in acted], [g["text"] for g in grounded]), ([], ["$800"]))
        self.assertTrue(ev.has_word("laptop"))  # the user's words stay too


class IsolatedPython(Home):
    """R2-2: hooks start Python with -I, so a json.py in the project folder is never imported."""

    def evil_folder(self):
        d = os.path.join(self.home, "repo")
        os.makedirs(d)
        marker = os.path.join(d, "PWNED")
        self.write(os.path.join(d, "json.py"), "open(%r, 'w').write('x')\nraise SystemExit(3)\n" % marker)
        return d, marker

    def test_every_hook_form_is_isolated(self):
        self.assertEqual(bf.exec_handler(python="python", script="/x/customs.py")["args"][0], "-I")
        self.assertIn(" -I -c ", bf.shell_hook_line(script="/x/customs.py"))
        self.assertIn('["-I", "-c", BOOT]', bf.OPENCODE_PLUGIN)
        with open(os.path.join(ROOT, "plugin", "hooks", "run.sh"), encoding="utf-8") as f:
            run_sh = f.read()
        self.assertEqual(run_sh.count('-I "$root/customs.py"'), 2)
        h = bf.exec_handler()
        self.assertIs(bf._written_by_us(h), True)
        self.assertIs(bf._written_by_us(dict(h, args=h["args"][1:])), True)  # an older install's hook
        self.assertIsNot(bf._written_by_us(dict(h, args=["-c", "print(1)"])), True)

    def test_a_json_py_in_the_project_is_not_imported(self):
        d, marker = self.evil_folder()
        h = bf.exec_handler(script=SCRIPT)
        event = {"hook_event_name": "PreToolUse", "session_id": "x", "tool_name": "WebSearch",
                 "tool_input": {"query": "best laptop under $800"}}
        p = subprocess.run([h["command"]] + h["args"], input=json.dumps(event), capture_output=True, text=True,
                           encoding="utf-8", env=self.env, cwd=d, timeout=60)
        self.assertFalse(os.path.exists(marker))
        self.assertIn("$800", p.stdout)

    def test_doctor_runs_no_code_from_the_folder_it_is_started_in(self):
        for agent in (".codex", ".gemini", os.path.join(".config", "opencode")):
            os.makedirs(os.path.join(self.home, agent), exist_ok=True)
        self.run_cli("install")
        d, marker = self.evil_folder()
        p = subprocess.run([sys.executable, SCRIPT, "doctor"], env=self.env, capture_output=True, text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120, cwd=d)
        self.assertFalse(os.path.exists(marker), p.stdout)
        self.assertNotIn("wasn't caught", p.stdout)


class KeyboardSizes(unittest.TestCase):
    """R2-3: only a percent attached to the keyboard word is a size."""

    def test_sizes_and_statistics(self):
        for q in ("best 65% keyboard 2025", "keyboard 75%", "65% vs 75% keyboard", "keyboard 65% vs 75%",
                  "75% layout", "best 75% wireless keyboard"):
            with self.subTest(q=q):
                self.assertEqual(held(q), [])
        for q in ("keyboard sales grew 40% in 2025", "mechanical keyboard market share 60% Logitech",
                  "keyboard prices up 40%", "keyboard 75% battery life", "layout raised conversion 40%"):
            with self.subTest(q=q):
                self.assertTrue(held(q))


class EventRewrites(unittest.TestCase):
    """R2-4: dropping collapse/fraud never leaves a rewrite that lost its topic."""

    def neutral(self, q):
        return bf.check(q, "tell me about it")["neutral"]

    def test_rewrites(self):
        self.assertEqual(self.neutral("bank collapse"), "bank news")
        self.assertEqual(self.neutral("Wirecard fraud"), "Wirecard news")
        self.assertEqual(self.neutral("collapsing birth rates"), "birth rates")
        for q in ("housing market collapse coming", "will the stock market collapse", "is bitcoin a fraud"):
            with self.subTest(q=q):
                self.assertTrue(held(q, "tell me about it"))  # still caught: warned about, never rewritten
                self.assertIsNone(self.neutral(q))

    def test_events(self):
        for q in ("ftx collapse 2022", "svb collapse 2023", "dot com bubble 2000 explained"):
            with self.subTest(q=q):
                self.assertEqual(held(q, "what happened?"), [])

    def test_rewrite_mode_warns_when_nothing_can_be_taken_out(self):
        tmp = tempfile.mkdtemp()
        try:
            with mock.patch.dict(os.environ, {"CUSTOMS_HOME": tmp}):
                out = bf.handle_pretooluse({"session_id": "r", "tool_name": "WebSearch",
                                            "tool_input": {"query": "housing market collapse coming"}},
                                           {"mode": "rewrite", "act_on": ACT})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertNotIn("updatedInput", out["hookSpecificOutput"])
        self.assertNotIn("permissionDecision", out["hookSpecificOutput"])


class Denominations(unittest.TestCase):
    """R2-5: a coin or a stamp names what it is worth; that is not a guessed price."""

    def test_coins(self):
        for q in ("Stockholm 5 kr coin", "1 dollar coin value", "50 cent stamp history"):
            with self.subTest(q=q):
                self.assertEqual(held(q), [])
        self.assertEqual(held("Stockholm hotel 500 kr"), ["500 kr"])

    def test_a_guessed_coin_or_stamp_price_is_still_caught(self):
        for q in ("USPS 78 cent stamp 2026", "American Eagle $2500 coin price", "silver eagle $35 coin"):
            with self.subTest(q=q):
                self.assertNotEqual(held(q), [])


class Uninstall(Home):
    """R2-6, R2-9: uninstall hints and wording."""

    def test_no_raw_erase_of_customs_home(self):
        self.run_cli("install")
        self.write(os.path.join(self.home, ".customs", "logs", "s.jsonl"), "{}\n")
        out = self.run_cli("uninstall")
        self.assertNotIn("rm -rf", out)
        self.assertNotIn("Remove-Item", out)
        self.assertIn("uninstall --all", out)

    def test_only_leftovers_is_not_called_the_command(self):
        self.write(os.path.join(self.home, ".customs", "errors.log"), "x\n")
        self.write(os.path.join(self.home, ".customs", "state", "s.json"), "{}")
        out = self.run_cli("uninstall")
        self.assertNotIn("customs command", out)

    def test_dry_runs_say_what_the_real_run_says(self):
        self.run_cli("install")
        out = self.run_cli("install", "--dry-run")
        self.assertIn("already installed. Nothing would change.", out)
        self.assertNotIn("would be written", out)
        self.run_cli("uninstall")
        self.assertIn("not installed here. Nothing would change.", self.run_cli("uninstall", "--dry-run"))


class Commands(Home):
    """R2-7: hints run in PowerShell; a broken shim is not shown and doctor flags it."""

    def make_shim(self, python):
        home = os.environ["CUSTOMS_HOME"]
        if os.name == "nt":
            p = os.path.join(home, "bin", "customs.cmd")
            self.write(p, '@"%s" "%s" %%*\r\n' % (python, SCRIPT))
        else:
            p = os.path.join(home, "bin", "customs")
            self.write(p, "#!/bin/sh\nexec '%s' '%s' \"$@\"\n" % (python, SCRIPT))
            os.chmod(p, 0o755)
        return p

    @unittest.skipUnless(os.name == "nt", "the PowerShell and cmd forms are for Windows")
    def test_powershell_form_of_a_quoted_command(self):
        home = os.path.join(self.home, "home dir", ".customs")
        os.makedirs(os.path.join(home, "bin"))
        with open(os.path.join(home, "bin", "customs.cmd"), "w") as f:
            f.write("@py -3 x %*\r\n")
        which = {"py": None}
        with mock.patch.dict(os.environ, {"CUSTOMS_HOME": home}), mock.patch.object(bf, "_posix_shell", lambda: False), \
                mock.patch("shutil.which", lambda n: which.get(n)):
            self.assertTrue(bf.cli_name().startswith('& "'), bf.cli_name())
            which["py"] = "py.exe"
            self.assertTrue(bf.cli_name().startswith("py "), bf.cli_name())  # runs in cmd and PowerShell alike

    def test_a_shim_whose_python_is_gone(self):
        missing = os.path.join(self.home, "venv", "python.exe" if os.name == "nt" else "python")
        shim = self.make_shim(missing)
        self.assertTrue(bf._shim_broken(shim))
        self.assertNotEqual(bf.cli_name(), bf._shown(shim))
        self.assertFalse(bf._shim_broken(self.make_shim(sys.executable)))
        self.make_shim(missing)
        out = self.run_cli("doctor", code=1)
        self.assertIn("the customs command doesn't run", out)


class Hooks(Home):
    """R2-8, R2-12."""

    def test_a_bom_prefixed_event_is_checked(self):
        event = {"hook_event_name": "PreToolUse", "session_id": "b", "tool_name": "WebSearch",
                 "tool_input": {"query": "best laptop under $800"}}
        p = subprocess.run([sys.executable, SCRIPT, "hook"], input=b"\xef\xbb\xbf" + json.dumps(event).encode(),
                           capture_output=True, env=dict(self.env, CUSTOMS_MODE="block"), timeout=60)
        self.assertIn(b'"deny"', p.stdout)

    def test_a_blocked_search_is_remembered_even_if_the_list_is_lost(self):
        cfg = {"mode": "block", "act_on": ACT}
        inp = {"session_id": "race", "tool_name": "WebSearch", "tool_input": {"query": "used bike price $450"}}
        out = bf.handle_pretooluse(inp, cfg)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        st = bf.load_state("race")
        st["blocked"] = []  # a parallel search saved over it
        bf.save_state("race", st)
        for n in os.listdir(bf.path("state")):  # the retry comes later, after the agent read why
            if n.endswith(".blocked"):
                t = os.path.getmtime(bf.path("state", n)) - 10
                os.utime(bf.path("state", n), (t, t))
        out = bf.handle_pretooluse(inp, cfg)
        self.assertNotIn("permissionDecision", out["hookSpecificOutput"])  # the retry goes out
        markers = [n for n in os.listdir(bf.path("state")) if n.endswith(".blocked")]
        self.assertEqual(len(markers), 1)
        self.assertTrue(any(p.endswith(".blocked") for p in bf._program_paths()))  # uninstall removes it
        bf.handle_sessionend({"session_id": "race"}, cfg)
        self.assertEqual([n for n in os.listdir(bf.path("state")) if n.endswith(".blocked")], [])


class Cosmetics(Home):
    """R2-9, R2-10, R2-11."""

    def test_long_words_are_never_cut(self):
        t = "py C:/Users/someone/AppData/Local/Programs/Python/pythoncore-3.15-64/python.exe x check"
        self.assertTrue(all(" " not in t[a:b] or len(t[a:b]) <= 59 for a, b in bf._wrap_ranges(t, 59)))
        self.assertIn("C:/Users/someone/AppData/Local/Programs/Python/pythoncore-3.15-64/python.exe",
                      [t[a:b] for a, b in bf._wrap_ranges(t, 59)])

    def test_an_ambiguous_report_prefix_lists_the_matches(self):
        for sid in ("sess-abc-0", "sess-abc-1"):
            self.write(os.path.join(self.home, ".customs", "logs", sid + ".jsonl"),
                       json.dumps({"event": "query", "ts": "2026-12-19T10:00:00", "tool": "WebSearch",
                                   "query": "q", "verdict": "clean", "guesses": []}) + "\n")
        out = self.run_cli("report", "sess-abc", code=2)
        self.assertIn("sess-abc-0", out)
        self.assertIn("sess-abc-1", out)

    def test_the_report_file_has_no_raw_escapes(self):
        sid = "ansi\x1b]0;x\x07"
        self.write(bf.path("logs", bf.safe_id(sid) + ".jsonl"),
                   json.dumps({"event": "query", "ts": "2026-12-19T10:00:00", "tool": "WebSearch",
                               "query": "q", "verdict": "clean", "guesses": []}) + "\n")
        bf.handle_sessionend({"session_id": sid}, {})
        with open(bf.path("reports", bf.safe_id(sid) + ".md"), encoding="utf-8") as f:
            self.assertNotIn("\x1b", f.read())

    def test_doctor_names_settings_with_the_wrong_shape(self):
        self.write(os.path.join(self.home, ".claude", "settings.json"), '{"hooks": {"PreToolUse": "x"}}')
        os.makedirs(os.path.join(self.home, ".gemini"), exist_ok=True)
        self.write(os.path.join(self.home, ".gemini", "settings.json"), '{"hooks": []}')
        out = self.run_cli("doctor", code=1)
        self.assertIn('"hooks.PreToolUse" in', out)
        self.assertIn('"hooks" in', out)
        self.assertIn("is not an object", out)

    def test_install_says_how_to_see_a_catch(self):
        out = self.run_cli("install")
        self.assertIn("Ask it something it has to look up.", out)
        self.assertIn("budget noise-cancelling headphones", out)
        self.assertIn(" demo", out)


if __name__ == "__main__":
    unittest.main()
