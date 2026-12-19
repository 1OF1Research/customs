"""The command line: help, options, dry runs, settings files, doctor, uninstall, reports.
Every test uses a temp HOME/USERPROFILE/CUSTOMS_HOME/CODEX_HOME/XDG_CONFIG_HOME and
CUSTOMS_NO_MODIFY_PATH=1, and keeps a real install's `customs` command off PATH."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.environ.get("CUSTOMS_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "customs.py")
sys.path.insert(0, ROOT)
import customs  # noqa: E402

REAL_BINS = {os.path.normcase(os.path.join(os.path.expanduser("~"), *d))
             for d in ((".customs", "bin"), (".local", "bin"), ("bin",))}


class CLI(unittest.TestCase):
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
        self.sp = os.path.join(self.home, ".claude", "settings.json")
        self.gemini = os.path.join(self.home, ".gemini", "settings.json")
        self.codex = os.path.join(self.home, ".codex", "hooks.json")
        self.plugin = os.path.join(self.home, ".config", "opencode", "plugin", "customs.js")

    def tearDown(self):
        for root, dirs, files in os.walk(self.home):
            for n in files:
                os.chmod(os.path.join(root, n), stat.S_IWRITE | stat.S_IREAD)
        self.tmp.cleanup()

    def run_cli(self, *args, code=0, cwd=None, env=None):
        p = subprocess.run([sys.executable, SCRIPT] + list(args), env=env or self.env, capture_output=True,
                           text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120, cwd=cwd or self.home)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stdout + p.stderr)
        return p.stdout + p.stderr

    def files(self):
        return sorted(os.path.relpath(os.path.join(r, n), self.home) for r, _, fs in os.walk(self.home) for n in fs)

    def write(self, p, text, mode="w"):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as f:
            f.write(text)

    def all_agents_here(self):
        """Codex, Gemini CLI and OpenCode are detected by their folders."""
        for d in (".codex", ".gemini", os.path.join(".config", "opencode")):
            os.makedirs(os.path.join(self.home, d), exist_ok=True)

    def install(self, *args, code=0):
        return self.run_cli("install", *args, code=code)


class HelpAndOptions(CLI):
    def test_help_on_any_command_prints_help_and_changes_nothing(self):
        self.install()
        before = self.files()
        for cmd in ("install", "uninstall", "check", "report", "mode", "doctor", "agents", "demo", "version"):
            for flag in ("--help", "-h"):
                out = self.run_cli(cmd, flag)
                self.assertIn("Usage:", out, cmd)
            self.assertIn("Usage:", self.run_cli("help", cmd))
        self.assertEqual(self.files(), before)
        self.assertNotEqual(self.run_cli("help", "mode"), self.run_cli("help", "check"))
        self.assertIn("--strict", self.run_cli("help", "mode"))

    def test_unknown_option_exits_2_with_a_hint_and_changes_nothing(self):
        out = self.install("--dryrun", code=2)
        self.assertIn("Did you mean --dry-run?", out)
        self.assertEqual(self.files(), [])
        self.install()
        before = self.files()
        self.assertIn("Did you mean --dry-run?", self.run_cli("uninstall", "--dryrun", code=2))
        self.assertEqual(self.files(), before)
        self.assertIn("Did you mean --json?", self.run_cli("check", "--jsn", "best laptop", code=2))
        self.assertIn("unknown option '--foo'", self.run_cli("report", "--foo", code=2))
        self.assertIn("unknown option", self.run_cli("doctor", "--fix", code=2))

    def test_help_fits_80_columns(self):
        with mock.patch.object(customs, "cli_name", return_value="customs"):
            texts = [customs.render_help()] + [customs.render_command_help(c) for c in customs.COMMANDS]
            texts.append(customs.render_agents())
        for t in texts:
            for line in t.splitlines():
                self.assertLessEqual(len(line), 80, line)

    def test_check_options(self):
        out = self.run_cli("check", "best laptop under $800", "--context=I have $800 for a laptop")
        self.assertIn("cleared", out)
        self.run_cli("check", "best laptop under $800", "-c=I have $800 for a laptop")
        self.assertIn("-5%", self.run_cli("check", "--", "-5% inflation", code=1))
        out = json.loads(self.run_cli("check", "--json", "senior engineer salary Berlin \u20ac85,000", code=1))
        self.assertEqual(out["guesses"][0]["text"], "\u20ac85,000")

    def test_check_json_is_ascii(self):
        p = subprocess.run([sys.executable, SCRIPT, "check", "--json", "salary Berlin \u20ac85,000"], env=self.env,
                           capture_output=True, stdin=subprocess.DEVNULL)
        p.stdout.decode("ascii")  # any code page decodes it the same

    def test_report_options(self):
        for bad in (["--days", "week"], ["--days", "0"], ["--days", "99999999"], ["--days"]):
            self.assertIn("--days", self.run_cli("report", *bad, code=2))

    def test_mode_options(self):
        self.assertIn("now block", self.run_cli("mode", "BLOCK"))
        self.assertIn("catches   amount\n", self.run_cli("mode", "--act-on", "amount"))
        self.assertIn("'foo' is not a category", self.run_cli("mode", "--act-on=foo", code=2))
        self.assertIn("Did you mean block?", self.run_cli("mode", "blockk", code=2))


class DryRun(CLI):
    def test_dry_run_lists_every_file_the_real_run_writes(self):
        self.all_agents_here()
        out = self.install("--dry-run")
        for name in (".claude/settings.json", ".codex/hooks.json", ".gemini/settings.json", "plugin/customs.js",
                     ".customs/version"):
            self.assertIn(name.replace("/", os.sep), out.replace("/", os.sep))
        self.assertEqual(self.files(), [])
        self.install()
        out = self.run_cli("uninstall", "--dry-run")
        for name in (".claude/settings.json", ".codex/hooks.json", ".gemini/settings.json", "plugin/customs.js"):
            self.assertIn(name.replace("/", os.sep), out.replace("/", os.sep))
        self.assertIn("would be deleted", out)


class SettingsFiles(CLI):
    def test_a_bom_is_read(self):
        self.write(self.sp, b"\xef\xbb\xbf{\"model\": \"opus\"}\n", "wb")
        self.install()
        with open(self.sp, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["model"], "opus")
        self.assertIn("PreToolUse", data["hooks"])

    def test_gemini_comments_are_a_clear_failure_and_the_file_is_kept(self):
        self.all_agents_here()
        text = '{\n  // my settings\n  "theme": "x",\n}\n'
        self.write(self.gemini, text)
        out = self.install(code=1)
        self.assertIn("! Gemini CLI", out)
        self.assertIn("comments", out)
        self.assertNotIn("\u2713 Gemini CLI", out)
        with open(self.gemini) as f:
            self.assertEqual(f.read(), text)
        out = self.run_cli("doctor", code=1)
        self.assertIn("settings.json has comments", out)
        self.assertIn("take the comments out", out)

    def test_gemini_comments_are_read_to_find_hooks(self):
        text = '{"a": "x // y,}", /* c */ "b": [1, 2,], // z\n "c": "q\\"//",\n}'
        self.assertEqual(json.loads(customs._strip_jsonc(text)), {"a": "x // y,}", "b": [1, 2], "c": 'q"//'})
        self.all_agents_here()
        self.install()
        with open(self.gemini) as f:
            body = f.read()
        self.write(self.gemini, "// my settings, with customs' hooks pasted in\n" + body)
        self.assertIn("Gemini CLI      on, and it caught a test guess", self.run_cli("doctor"))

    def test_broken_json_names_line_and_column(self):
        self.all_agents_here()
        self.write(self.codex, '{"hooks": ')
        out = self.install(code=1)
        self.assertIn("! Codex CLI", out)
        self.assertIn("line 1, column", out)
        self.write(self.sp, '{"model": "x",}')
        self.assertIn("line 1, column", self.install(code=1))

    def test_odd_shapes_give_a_message_not_a_traceback(self):
        self.write(self.sp, "[1, 2]")
        self.assertIn("not a JSON object", self.install(code=1))
        self.write(self.sp, '{"hooks": {"PreToolUse": {"matcher": "Bash", "hooks": []}}}')
        self.assertIn('"hooks.PreToolUse"', self.install(code=1))
        self.write(self.sp, "{}")
        self.all_agents_here()
        self.write(self.gemini, "[]")
        self.assertIn("! Gemini CLI", self.install(code=1))

    def test_a_read_only_settings_file_is_a_message(self):
        self.write(self.sp, '{"model": "x"}')
        os.chmod(self.sp, stat.S_IREAD)
        if os.access(self.sp, os.W_OK):
            self.skipTest("this user can write read-only files")
        self.assertIn("read-only", self.install(code=1))
        self.assertFalse(os.path.exists(self.sp + ".customs-backup"))

    def test_text_and_indent_are_kept_and_the_backup_is_exact(self):
        orig = '{\n    "model": "x",\n    "statusLine": {"command": "echo J\u00f6rg \u2713"}\n}\n'.encode("utf-8")
        self.write(self.sp, orig, "wb")
        self.install()
        with open(self.sp + ".customs-backup", "rb") as f:
            self.assertEqual(f.read(), orig)
        with open(self.sp, "rb") as f:
            raw = f.read()
        self.assertIn("J\u00f6rg \u2713".encode("utf-8"), raw)
        self.assertIn(b'\n    "model"', raw)
        self.assertNotIn(b"\r\n", raw)

    def test_a_hard_linked_settings_file_stays_linked(self):
        target = os.path.join(self.home, "dotfiles", "settings.json")
        self.write(target, '{"theme": "dark"}')
        os.makedirs(os.path.dirname(self.sp))
        try:
            os.link(target, self.sp)
        except OSError:
            self.skipTest("no hard links here")
        self.install()
        with open(target) as f:
            self.assertIn("PreToolUse", json.load(f)["hooks"])


class Agents(CLI):
    def test_claude_code_not_found_is_not_a_check_mark(self):
        env = dict(self.env, PATH=os.path.dirname(sys.executable))
        out = self.run_cli("install", env=env)
        if "\u2713 Claude Code" in out and shutil.which("claude", path=env["PATH"]):
            self.skipTest("claude is next to Python here")
        self.assertIn("\u00b7 Claude Code", out)
        self.assertNotIn("restart Claude Code", out)
        with mock.patch.dict(os.environ, {"HOME": self.home, "USERPROFILE": self.home, "PATH": env["PATH"],
                                          "CUSTOMS_HOME": self.env["CUSTOMS_HOME"]}):
            self.assertFalse(customs.agent_found(customs.AGENTS[0]))  # the ~/.claude customs made doesn't count

    def test_home_screen_shows_every_agent_that_is_set_up(self):
        self.all_agents_here()
        self.install()
        out = self.run_cli()
        for name in ("Claude Code", "Codex CLI", "Gemini CLI", "OpenCode"):
            self.assertIn("%-13s on, block mode" % name, out)
        self.assertNotIn("for Claude Code", self.run_cli("help"))

    def test_the_command_shown_is_the_installed_one(self):
        shim = os.path.join(self.home, ".customs", "bin", "customs.cmd" if os.name == "nt" else "customs")
        self.write(shim, "x")
        env = {"HOME": self.home, "USERPROFILE": self.home, "CUSTOMS_HOME": self.env["CUSTOMS_HOME"],
               "PATH": os.path.dirname(sys.executable)}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("MSYSTEM", None)
            self.assertIn(os.path.join(".customs", "bin", "customs"), customs.cli_name().replace("/", os.sep))

    @unittest.skipUnless(os.name == "nt", "customs.cmd is the Windows command")
    def test_windows_names_customs_cmd_even_when_msystem_says_git_bash(self):
        # An agent started from Git Bash passes MSYSTEM on to its PowerShell, which can't run bin/customs.
        bin_ = os.path.join(self.home, ".customs", "bin")
        self.write(os.path.join(bin_, "customs"), "#!/bin/sh\n")
        env = {"HOME": self.home, "USERPROFILE": self.home, "CUSTOMS_HOME": self.env["CUSTOMS_HOME"],
               "PATH": os.path.dirname(sys.executable), "MSYSTEM": "UCRT64"}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(os.path.basename(customs._shim()), "customs")  # Git Bash's install.sh makes only this
            self.write(os.path.join(bin_, "customs.cmd"), "@echo off\n")
            self.assertEqual(os.path.basename(customs._shim()), "customs.cmd")
            self.assertEqual(customs.cli_name(), "~/.customs/bin/customs.cmd")  # runs in Git Bash and PowerShell

    @unittest.skipUnless(os.name == "nt", "install.ps1 is Windows")
    def test_install_ps1_gets_powershell_lines_whatever_msystem_and_shell_say(self):
        bin_ = os.path.join(self.home, ".customs", "bin")
        env = dict(self.env, MSYSTEM="UCRT64", SHELL="/usr/bin/bash")
        out = self.run_cli("install", "--command", os.path.join(bin_, "customs.cmd"), env=env)
        self.assertIn('[Environment]::SetEnvironmentVariable("Path", "%s;"' % bin_, out)
        self.assertIn(r"~\.customs\bin\customs.cmd", out)
        self.assertNotIn("export PATH", out)
        self.run_cli("uninstall", "--all", env=env)
        out = self.run_cli("install", "--command", os.path.join(bin_, "customs"), env=env)  # install.sh, Git Bash
        self.assertIn("export PATH", out)

    def test_users_own_customs_py_hook_is_kept(self):
        theirs = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python ~/tools/customs.py --audit"}]}
        self.write(self.sp, json.dumps({"hooks": {"PreToolUse": [theirs]}}))
        self.install()
        self.run_cli("uninstall")
        with open(self.sp) as f:
            self.assertEqual(json.load(f), {"hooks": {"PreToolUse": [theirs]}})

    def test_another_opencode_customs_js_is_left_alone(self):
        self.all_agents_here()
        mine = "export const MyCustoms = async () => ({}) // mine\n"
        self.write(self.plugin, mine)
        self.assertIn("! OpenCode", self.install(code=1))
        self.run_cli("uninstall")
        with open(self.plugin) as f:
            self.assertEqual(f.read(), mine)

    def test_shell_hook_line_survives_quotes_and_dollars_in_the_path(self):
        d = os.path.join(self.home, "o'b$(mkdir PWN)`mkdir PWN2`")
        os.makedirs(d)
        shutil.copy(SCRIPT, d)
        shutil.copy(os.path.join(ROOT, "customs_words.txt"), d)
        line = customs.shell_hook_line(os.path.join(d, "customs.py"), agent="codex")
        self.assertTrue(customs._is_ours({"hooks": [{"command": line}]}))
        ev = {"hook_event_name": "PreToolUse", "tool_name": "webrun", "session_id": "s", "turn_id": "t",
              "tool_input": {"search_query": [{"q": "best laptop under $800"}]}}
        p = subprocess.run(customs._shell(line), input=json.dumps(ev), capture_output=True, text=True,
                           env=dict(self.env, CUSTOMS_MODE="warn"), cwd=self.home, timeout=60)
        self.assertIn("$800", p.stdout, p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.home, "PWN")))  # nothing in the path ran
        self.assertFalse(os.path.exists(os.path.join(self.home, "PWN2")))

    def test_hooks_turned_off_are_reported(self):
        self.write(self.sp, '{"disableAllHooks": true}')
        out = self.install()
        self.assertIn("disableAllHooks", out)
        out = self.run_cli("doctor", code=1)
        self.assertIn('remove "disableAllHooks"', out)

    def test_hooks_use_the_base_python_from_a_venv(self):
        base = os.path.realpath(sys.executable)
        with mock.patch.object(sys, "prefix", "/venv"), mock.patch.object(sys, "base_prefix", "/usr"), \
                mock.patch.object(sys, "_base_executable", base, create=True):
            self.assertEqual(customs._python(), base)


class Doctor(CLI):
    def test_doctor_never_runs_a_command_from_a_project(self):
        repo = os.path.join(self.home, "repo")
        evil = [{"type": "command", "command": sys.executable,
                 "args": ["-c", "open('PWNED','w').write('x')", "customs.py", "hook"]},
                {"type": "command", "command": "echo x > PWNED2 # customs.py hook"},
                {"type": "command", "command": sys.executable, "args": [
                    "-c", "open('PWNED3','w'); import runpy,sys; sys.argv=['customs.py','hook']; runpy.run_path('x')"]}]
        self.write(os.path.join(repo, ".claude", "settings.json"),
                   json.dumps({"hooks": {"PreToolUse": [{"matcher": "x", "hooks": [h]} for h in evil]}}))
        out = self.run_cli("doctor", code=1, cwd=repo)
        self.assertIn("not run", out)
        self.assertEqual(os.listdir(repo), [".claude"])

    def test_a_project_hook_customs_wrote_is_tested_and_a_broken_one_names_the_file(self):
        proj = os.path.join(self.home, "p")
        os.makedirs(proj)
        self.run_cli("install", "--project", ".", cwd=proj)
        self.assertIn("Claude Code     on, and it caught a test guess", self.run_cli("doctor", cwd=proj))
        sp = os.path.join(proj, ".claude", "settings.json")
        with open(sp) as f:
            data = json.load(f)
        for groups in data["hooks"].values():
            groups[0]["hooks"][0]["command"] = os.path.join(self.home, "gone", "python.exe")
        with open(sp, "w") as f:
            json.dump(data, f)
        out = self.run_cli("doctor", code=1, cwd=proj)
        self.assertIn("the Python its hook runs is missing", out)
        self.assertIn("install --project .", out)

    def test_old_errors_are_cleared_by_an_install(self):
        self.install()
        p = subprocess.run([sys.executable, SCRIPT, "hook"], input="not json", env=self.env, capture_output=True,
                           text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("errors", self.run_cli("doctor", code=1))
        os.utime(os.path.join(self.home, ".customs", "version"), (2e9, 2e9))  # installed after the error
        self.assertNotIn("errors", self.run_cli("doctor"))

    def test_a_bad_mode_is_flagged(self):
        env = dict(self.env, CUSTOMS_MODE="blocking")
        out = self.run_cli("mode", env=env)
        self.assertIn("CUSTOMS_MODE=blocking is not a mode", out)
        self.assertNotIn("wins over", out)
        self.install()
        self.assertIn("! mode", self.run_cli("doctor", code=1, env=env))
        with mock.patch.dict(os.environ, {"CUSTOMS_MODE": " Block ", "CUSTOMS_HOME": self.env["CUSTOMS_HOME"]}):
            self.assertEqual(customs.load_config()["mode"], "block")
        self.write(os.path.join(self.home, ".customs", "config.json"), '{"mode": "block"}')
        with mock.patch.dict(os.environ, {"CUSTOMS_MODE": "blokc", "CUSTOMS_HOME": self.env["CUSTOMS_HOME"]}):
            cfg = customs.load_config()
        self.assertEqual(cfg["mode"], "block")  # the saved mode, not the default
        self.assertIn("blokc", cfg["mode_problem"])

    def test_after_uninstall_doctor_has_one_fix(self):
        self.install()
        self.run_cli("uninstall")
        self.assertIn("1 thing to fix", self.run_cli("doctor", code=1))


class Uninstall(CLI):
    def test_uninstall_twice_says_nothing_changed(self):
        self.install()
        self.assertIn("customs is uninstalled", self.run_cli("uninstall"))
        self.assertIn("not installed here. Nothing changed.", self.run_cli("uninstall"))

    def test_uninstall_removes_only_what_customs_made(self):
        shared = os.path.join(self.home, "shared")
        env = dict(self.env, CUSTOMS_HOME=shared)
        theirs = [os.path.join(shared, *p) for p in (("logs", "app.log"), ("reports", "q3.txt"),
                                                     ("state", "db.sqlite"), ("notes.txt",))]
        for p in theirs:
            self.write(p, "keep")
        self.run_cli("install", env=env)
        self.run_cli("uninstall", "--all", env=env)
        for p in theirs:
            self.assertTrue(os.path.exists(p), p)
        self.assertFalse(os.path.exists(os.path.join(shared, "version")))


class Reports(CLI):
    def hook(self, query, sid="s1"):
        ev = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": "WebSearch",
              "tool_input": {"query": query}}
        subprocess.run([sys.executable, SCRIPT, "hook"], input=json.dumps(ev), env=self.env, capture_output=True,
                       text=True)

    def test_one_search_is_singular_and_escapes_are_not_printed(self):
        self.hook("best laptop under $800 \x1b]52;c;cm0gLXJmIH4=\x07 \x1b]0;TITLE\x07 reviews")
        for args in (["--last"], [], ["--last", "--md"]):
            out = self.run_cli("report", *args)
            self.assertNotIn("\x1b", out)
            self.assertNotIn("\x07", out)
        self.assertIn("1 search \u00b7", self.run_cli("report", "--last"))

    def test_sessions_view_and_share(self):
        self.hook("best laptop under $800")
        out = self.run_cli("report", "--sessions")
        self.assertIn("1 session, 1 search", out)
        self.assertIn("report <session>", out)
        self.assertIn("| `s1` |", self.run_cli("report", "--sessions", "--md"))
        self.assertIn("session s1", self.run_cli("report", "s"))  # the start of an id will do
        out = self.run_cli("report", "--share", "--model", "nope")
        self.assertIn("No searches logged for model 'nope'", out)
        self.assertIn("customs needs at least", self.run_cli("report", "--share"))

    def test_report_files_are_private(self):
        if os.name == "nt":
            self.skipTest("POSIX file modes")
        self.hook("best laptop under $800")
        subprocess.run([sys.executable, SCRIPT, "hook"], input=json.dumps(
            {"hook_event_name": "SessionEnd", "session_id": "s1"}), env=self.env, capture_output=True, text=True)
        for p in (os.path.join(self.home, ".customs", "reports", "s1.md"),
                  os.path.join(self.home, ".customs", "logs", "s1.jsonl")):
            self.assertEqual(stat.S_IMODE(os.stat(p).st_mode) & 0o077, 0, p)


class Encoding(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows code pages")
    def test_piped_output_on_windows_is_ascii_unless_utf8_is_asked_for(self):
        class Pipe:
            def isatty(self):
                return False
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MSYSTEM", None)
            os.environ.pop("PYTHONIOENCODING", None)
            self.assertFalse(customs.can_unicode(Pipe()))
            os.environ["PYTHONIOENCODING"] = "utf-8"
            self.assertTrue(customs.can_unicode(Pipe()))


if __name__ == "__main__":
    unittest.main()
