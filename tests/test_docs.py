"""The docs must tell people things that work: safe erase, Windows commands, every agent, plugin commands."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import customs  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def outside_details(text):
    return re.sub(r"<details>.*?</details>", "", text, flags=re.S)


class Readme(unittest.TestCase):
    def setUp(self):
        self.text = read("README.md")

    def test_erase_advice_removes_the_hooks_too(self):
        # Deleting ~/.customs by hand leaves hooks that error on every search.
        self.assertNotIn("delete it to erase it all", self.text)
        self.assertIn("`customs uninstall --all`", self.text)

    def test_uninstall_is_shown_outside_the_collapsed_sections(self):
        self.assertIn("`customs uninstall`", outside_details(self.text))

    def test_strict_has_its_undo(self):
        self.assertIn("customs mode --no-strict", self.text)

    def test_session_mode_has_a_powershell_form(self):
        self.assertIn("$env:CUSTOMS_MODE='block'", self.text)

    def test_plugin_users_get_their_commands(self):
        self.assertIn("/customs:mode", self.text)
        self.assertIn("claude plugin uninstall customs@customs", self.text)

    def test_commands_it_names_are_options_customs_takes(self):
        for cmd, opt in re.findall(r"`customs (\w+) (--[\w-]+)", self.text):
            self.assertIn(cmd, customs.OPTIONS, cmd)
            self.assertIn(opt, customs.OPTIONS[cmd], "customs %s %s" % (cmd, opt))


class Examples(unittest.TestCase):
    FILES = ("cli_guard.sh", "cli_guard.ps1", "node_guard.mjs", "python_guard.py", "tool_loop.py")

    def test_no_example_says_only_claude_code_has_a_hook(self):
        for name in self.FILES:
            text = read("examples", name)
            self.assertNotIn("only Claude Code has a native", text.replace("\n", " ").replace("Only", "only"), name)

    def test_windows_python_commands_use_the_py_launcher(self):
        for doc in (("examples", "README.md"), ("CONTRIBUTING.md",)):
            self.assertIn("py -3 ", read(*doc), "/".join(doc))
        self.assertIn("py -3 examples/python_guard.py", read("examples", "README.md"))


class Contributing(unittest.TestCase):
    def test_adapter_table_names_every_hooked_agent_and_real_functions(self):
        text = read("CONTRIBUTING.md")
        for agent in ("Claude Code", "Codex CLI", "Gemini CLI", "OpenCode"):
            self.assertRegex(text, r"\n\| %s \|" % re.escape(agent))
        table = text.split("| Agent | What its hook sends | Look at |", 1)[1].split("\n\n", 1)[0]
        for row in table.strip().splitlines()[1:]:
            look_at = row.strip().strip("|").split("|")[-1]
            for name in re.findall(r"`(\w+)`", look_at):
                self.assertTrue(hasattr(customs, name), name)


class Plugin(unittest.TestCase):
    DIR = os.path.join(ROOT, "plugin", "commands")

    def test_each_command_runs_a_customs_command_without_inline_shell(self):
        names = sorted(n for n in os.listdir(self.DIR) if n.endswith(".md"))
        self.assertIn("mode.md", names)
        for n in names:
            text = read("plugin", "commands", n)
            self.assertNotIn("!`", text, n)
            self.assertNotIn("allowed-tools", text, n)
            m = re.search(r'sh "\$\{CLAUDE_PLUGIN_ROOT\}/hooks/run\.sh" (\w+)', text)
            self.assertTrue(m, n)
            self.assertIn(m.group(1), customs.COMMANDS, n)

    def test_plugin_readme_lists_every_command(self):
        text = read("plugin", "README.md")
        for n in os.listdir(self.DIR):
            if n.endswith(".md"):
                self.assertIn("/customs:" + n[:-3], text, n)


class Skill(unittest.TestCase):
    """skills/<name>/SKILL.md, as Claude and the Agent Skills spec expect it."""

    def test_frontmatter(self):
        root = os.path.join(ROOT, "skills")
        for name in os.listdir(root):
            text = read("skills", name, "SKILL.md")
            m = re.match(r"---\n(.*?)\n---\n", text, re.S)
            self.assertTrue(m, name)
            fields = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
            self.assertEqual(fields.get("name"), name)
            self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
            self.assertTrue(0 < len(fields.get("description", "")) <= 1024)
            self.assertNotRegex(text, r"<[a-zA-Z]+>")  # no XML tags
            self.assertLess(len(text.splitlines()), 500)

    def test_frontmatter_parses_as_strict_yaml(self):
        # Lenient loaders (Claude Code, Codex, Gemini CLI, OpenCode) read anything; strict YAML, as on
        # GitHub, rejects an unquoted value with ": " or " #" in it, or one that starts with a YAML indicator.
        for name in os.listdir(os.path.join(ROOT, "skills")):
            front = re.match(r"---\n(.*?)\n---\n", read("skills", name, "SKILL.md"), re.S).group(1)
            for line in front.splitlines():
                self.assertRegex(line, r"^[a-z][a-z0-9_-]*: \S", line)  # one key: value per line
                value = line.split(": ", 1)[1]
                if value[0] in "'\"":
                    self.assertTrue(value.endswith(value[0]) and len(value) > 1, line)
                    continue
                self.assertNotIn(": ", value, "quote this value: " + line)
                self.assertNotIn(" #", value, "quote this value: " + line)
                self.assertNotIn(value[0], "-?:,[]{}#&*!|>%@`", line)
                self.assertFalse(value.endswith(":"), line)


class Changelog(unittest.TestCase):
    def test_newest_comes_first(self):
        # Unreleased work, or else the version customs.py says it is, heads the changelog.
        heads = re.findall(r"^## (.+)$", read("CHANGELOG.md"), re.M)
        version = re.search(r'__version__ = "([^"]+)"', read("customs.py")).group(1)
        self.assertTrue(heads[0] == "Unreleased" or heads[0].startswith(version + " "), heads[0])


if __name__ == "__main__":
    unittest.main()


class InstallGuide(unittest.TestCase):
    def test_skill_on_the_page_is_skill_md_exactly(self):
        # Chats install the skill from INSTALL.md's copy: a second fetch often fails there.
        page = read("INSTALL.md")
        m = re.search(r"<!-- customs skill start -->\n~~~markdown\n(.*?)\n~~~\n<!-- customs skill end -->", page, re.S)
        self.assertIsNotNone(m, "INSTALL.md lost its copy of the skill")
        self.assertEqual(m.group(1), read("skills", "customs", "SKILL.md").replace("\r\n", "\n").rstrip("\n"),
                         "INSTALL.md's copy of the skill is stale: copy skills/customs/SKILL.md into it")


class WebCopy(unittest.TestCase):
    def test_the_install_guide_on_the_website_is_install_md(self):
        # Chat apps that can't open github.com (Gemini) read the guide from the website.
        self.assertEqual(read("docs", "install.txt").replace("\r\n", "\n"), read("INSTALL.md").replace("\r\n", "\n"),
                         "docs/install.txt is stale: copy INSTALL.md to docs/install.txt")
