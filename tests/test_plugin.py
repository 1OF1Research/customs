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
