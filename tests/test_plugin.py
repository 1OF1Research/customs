"""The Claude Code plugin (plugin/) must ship exactly the customs that the installers ship."""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugin")


def words(*names):
    out = set()
    for n in names:
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            out.update(w.strip() for w in f if w.strip() and not w.startswith("#"))
    return out


class Plugin(unittest.TestCase):
    def test_plugin_customs_is_the_same_file(self):
        with open(os.path.join(ROOT, "customs.py"), "rb") as a, open(os.path.join(PLUGIN, "customs.py"), "rb") as b:
            self.assertEqual(a.read().replace(b"\r\n", b"\n"), b.read().replace(b"\r\n", b"\n"),
                             "plugin/customs.py is stale: copy customs.py into plugin/")

    def test_plugin_word_list_is_the_same_words_in_small_files(self):
        parts = sorted(n for n in os.listdir(PLUGIN) if n.startswith("customs_words.") and n.endswith(".txt"))
        self.assertTrue(parts)
        self.assertEqual(words("customs_words.txt"), words(*["plugin/" + p for p in parts]))
        for p in parts:  # the plugin directory holds text files over 256 KiB for review
            self.assertLess(os.path.getsize(os.path.join(PLUGIN, p)), 256 * 1024, p)

    def test_marketplace_points_at_the_plugin_folder(self):
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(m["plugins"][0]["source"], "./plugin")
        with open(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            p = json.load(f)
        self.assertTrue(os.path.exists(os.path.join(PLUGIN, p["icon"])))
        self.assertEqual(p["network"]["hosts"], [])  # customs reaches no host: said so for directory review

    def test_plugin_readme_says_how_to_install_it(self):
        with open(os.path.join(PLUGIN, "README.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("claude plugin marketplace add HedayatFarahi/customs", text)
        self.assertIn("claude plugin install customs@customs", text)

    def test_report_command_has_no_inline_shell_or_preapproved_tools(self):
        with open(os.path.join(PLUGIN, "commands", "report.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("!`", text)
        self.assertNotIn("allowed-tools", text)


if __name__ == "__main__":
    unittest.main()


class InstalledSmoke(unittest.TestCase):
    """Runs tests/smoke_installed.py (the CI installer check) against a fresh install, locally too."""

    def test_installed_hook_blocks_a_guess(self):
        import subprocess
        import sys
        import tempfile
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, ".claude"))
        env = dict(os.environ, HOME=home, USERPROFILE=home, CUSTOMS_HOME=os.path.join(home, ".customs"),
                   CODEX_HOME=os.path.join(home, ".codex"), XDG_CONFIG_HOME=os.path.join(home, ".config"),
                   PYTHONIOENCODING="utf-8")
        subprocess.run([sys.executable, os.path.join(ROOT, "customs.py"), "install"], env=env,
                       capture_output=True, stdin=subprocess.DEVNULL, check=True)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "smoke_installed.py"),
                            os.path.join(home, ".claude", "settings.json")], env=env, capture_output=True,
                           stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace"))


class PluginSkill(unittest.TestCase):
    def test_plugin_skill_is_the_same_file(self):
        # Claude chats load only the plugin's skills (no hooks): this copy is what they get.
        with open(os.path.join(ROOT, "skills", "customs", "SKILL.md"), "rb") as a, \
                open(os.path.join(PLUGIN, "skills", "customs", "SKILL.md"), "rb") as b:
            self.assertEqual(a.read().replace(b"\r\n", b"\n"), b.read().replace(b"\r\n", b"\n"),
                             "plugin/skills/customs/SKILL.md is stale: copy skills/customs/SKILL.md there")


@unittest.skipUnless(__import__("shutil").which("sh"), "needs sh")
class PluginStepsAside(unittest.TestCase):
    """With customs' own hook in Claude Code's settings, the plugin's hook checks nothing, so a
    search isn't checked, logged and reported twice."""

    def run_plugin_hook(self, settings):
        import subprocess, sys, tempfile  # noqa: E401
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, ".claude"))
            if settings is not None:
                with open(os.path.join(home, ".claude", "settings.json"), "w", encoding="utf-8") as f:
                    f.write(settings)
            py = os.path.join(home, ".customs", ".python")
            os.makedirs(os.path.dirname(py))
            with open(py, "w", encoding="utf-8") as f:
                f.write(sys.executable.replace("\\", "/") + "\n")
            env = dict(os.environ, HOME=home, CUSTOMS_HOME=os.path.join(home, ".customs"), CUSTOMS_MODE="block",
                       CLAUDE_PROJECT_DIR=home)
            env.pop("CLAUDE_CONFIG_DIR", None)
            event = json.dumps({"hook_event_name": "PreToolUse", "session_id": "p", "tool_name": "WebSearch",
                                "tool_input": {"query": "best laptop under $800"}})
            p = subprocess.run(["sh", os.path.join(PLUGIN, "hooks", "run.sh"), "hook"], input=event, env=env,
                               capture_output=True, text=True, timeout=60)
            return p.stdout

    def test_alone_it_checks_the_search(self):
        self.assertIn('"deny"', self.run_plugin_hook(None))

    def test_beside_the_installed_hook_it_steps_aside(self):
        hook = '{"hooks": {"PreToolUse": [{"hooks": [{"command": "python ~/.customs/customs.py hook"}]}]}}'
        self.assertEqual(self.run_plugin_hook(hook).strip(), "")


class OldPluginCopies(unittest.TestCase):
    """A customs plugin from before 0.4.7 doesn't step aside for customs' own hook: customs names it."""

    def copies(self, version):
        import sys, tempfile  # noqa: E401
        from unittest import mock
        sys.path.insert(0, ROOT)
        import customs
        with tempfile.TemporaryDirectory() as home:
            meta = os.path.join(home, ".claude", "plugins", "synced", "abc_def", "customs", ".claude-plugin")
            os.makedirs(meta)
            with open(os.path.join(meta, "plugin.json"), "w", encoding="utf-8") as f:
                json.dump({"name": "customs", "version": version}, f)
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                return customs._customs_plugins(), customs._old_plugins()

    def test_an_old_synced_copy_is_named(self):
        found, old = self.copies("0.4.3")
        self.assertEqual(found, [("customs@synced", "0.4.3")])
        self.assertEqual(old, [("customs@synced", "0.4.3")])

    def test_a_current_copy_is_fine(self):
        self.assertEqual(self.copies("0.4.11")[1], [])
