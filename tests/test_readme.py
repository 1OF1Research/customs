"""The README's agent table must say exactly what customs itself reports."""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AgentTable(unittest.TestCase):
    def test_readme_table_matches_customs_agents(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        m = re.search(r"<!-- agents:start[^>]*-->\n(.*?)\n<!-- agents:end -->", readme, re.S)
        self.assertIsNotNone(m, "README needs the agents:start / agents:end markers")
        out = subprocess.run([sys.executable, os.path.join(ROOT, "customs.py"), "agents", "--md"],
                             capture_output=True, stdin=subprocess.DEVNULL,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        norm = lambda s: "\n".join(ln.rstrip() for ln in s.strip().splitlines())  # noqa: E731
        self.assertEqual(norm(m.group(1)), norm(out.stdout.decode("utf-8")),
                         "Run `customs agents --md` and paste it between the markers")


if __name__ == "__main__":
    unittest.main()
