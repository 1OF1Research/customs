"""OpenCode: `customs install` writes a plugin that sends OpenCode's events to customs.py."""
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


class OpenCodePlugin(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, PYTHONIOENCODING="utf-8",
                        XDG_CONFIG_HOME=os.path.join(self.home, ".config"),
                        CUSTOMS_HOME=os.path.join(self.home, ".customs"), CODEX_HOME=os.path.join(self.home, ".codex"))
        self.plugin = os.path.join(self.home, ".config", "opencode", "plugin", "customs.js")

    def run_customs(self, *args):
        return subprocess.run([sys.executable, SCRIPT] + list(args), env=self.env, capture_output=True,
                              stdin=subprocess.DEVNULL)

    @unittest.skipUnless(shutil.which("opencode"), "OpenCode is installed only where it's detected")
    def test_install_writes_the_plugin_and_uninstall_removes_it(self):
        self.run_customs("install")
        with open(self.plugin, encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("__CUSTOMS_", text)  # both paths filled in
        self.assertIn('"tool.execute.before"', text)
        self.run_customs("uninstall")
        self.assertFalse(os.path.exists(self.plugin))
        self.assertFalse(os.path.exists(os.path.join(self.home, ".config")))  # nothing left behind

    @unittest.skipUnless(shutil.which("node"), "needs node to parse the plugin")
    def test_plugin_is_valid_javascript(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "customs.mjs")
        with open(p, "w", encoding="utf-8") as f:
            f.write(customs.OPENCODE_PLUGIN)
        r = subprocess.run(["node", "--check", p], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))

    def test_opencode_tool_names_get_the_same_checks(self):
        env = dict(os.environ, CUSTOMS_HOME=tempfile.mkdtemp(), CUSTOMS_MODE="block")
        event = {"hook_event_name": "BeforeTool", "session_id": "oc", "tool_name": "websearch",
                 "agent_name": "OpenCode", "tool_input": {"query": "best laptop under $800"}}
        p = subprocess.run([sys.executable, SCRIPT, "hook"], input=json.dumps(event).encode(), env=env,
                           capture_output=True)
        out = json.loads(p.stdout)
        self.assertEqual(out["decision"], "deny")
        self.assertIn('Search instead: "best laptop"', out["reason"])


if __name__ == "__main__":
    unittest.main()
