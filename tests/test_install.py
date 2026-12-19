"""install.sh and install.ps1, run for real in a temp home with a local CUSTOMS_SOURCE.
Every run uses a temp HOME/USERPROFILE (so customs goes in its .customs) and CUSTOMS_NO_MODIFY_PATH=1, so
nothing outside the temp folder (PATH, the registry, ~/.claude) is touched."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.environ.get("CUSTOMS_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = shutil.which("sh")
PS = shutil.which("powershell") if os.name == "nt" else None
RELEASE = "https://github.com/HedayatFarahi/customs/releases/latest/download"
RAW = "https://raw.githubusercontent.com/HedayatFarahi/customs"
REAL_BINS = {os.path.normcase(os.path.join(os.path.expanduser("~"), *d))  # where a real install's command is
             for d in ((".customs", "bin"), (".local", "bin"), ("bin",))}


def sums(folder, names=("customs.py", "customs_words.txt")):
    lines = []
    for n in names:
        with open(os.path.join(folder, n), "rb") as f:
            lines.append("%s  %s\n" % (hashlib.sha256(f.read()).hexdigest(), n))
    with open(os.path.join(folder, "SHA256SUMS"), "w", newline="\n") as f:
        f.writelines(lines)


class Installers:
    """Shared tests; subclasses say how to run their installer."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src")
        os.makedirs(self.src)
        for n in ("customs.py", "customs_words.txt"):
            shutil.copy(os.path.join(ROOT, n), self.src)

    def tearDown(self):
        self.tmp.cleanup()

    def env(self, home, **extra):
        os.makedirs(home, exist_ok=True)
        env = dict(os.environ, HOME=home, USERPROFILE=home, NO_COLOR="1", CUSTOMS_NO_MODIFY_PATH="1",
                   CODEX_HOME=os.path.join(home, ".codex"), XDG_CONFIG_HOME=os.path.join(home, ".config"),
                   CUSTOMS_SOURCE=self.src)
        # No CUSTOMS_HOME: the installers' own default, home/.customs, is what is tested.
        for k in ("CUSTOMS_HOME", "CUSTOMS_REF", "CUSTOMS_DRY_RUN", "CUSTOMS_PROJECT", "CUSTOMS_MODE", "MSYSTEM"):
            env.pop(k, None)
        # Never reach a real install's `customs` command.
        env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                                      if os.path.normcase(os.path.normpath(p)) not in REAL_BINS)
        env.update(extra)
        return {k: v for k, v in env.items() if v is not None}

    def run_installer(self, env, script=None):
        p = subprocess.run(self.command(script), env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=180)
        return p.returncode, p.stdout + p.stderr

    def run_shim(self, home, env):
        p = subprocess.run(self.shim(os.path.join(home, ".customs", "bin")) + ["version"], env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def test_odd_home_folder_and_checksums(self):
        # A home like C:\Users\Jörg O'Brien: the command must still run (INST-1, INST-2).
        home = os.path.join(self.tmp.name, "home dir", "J\u00f6rg O'Brien")
        env = self.env(home)
        sums(self.src)
        code, out = self.run_installer(env)
        self.assertEqual(code, 0, out)
        code, out = self.run_shim(home, env)
        self.assertEqual((code, out.split()[:1]), (0, ["customs"]), out)
        # Files that don't match SHA256SUMS never replace a working copy (INST-14, SEC-5).
        installed = os.path.join(home, ".customs", "customs.py")
        with open(installed, "rb") as f:
            before = f.read()
        with open(os.path.join(self.src, "customs.py"), "a") as f:
            f.write("\n# tampered\n")
        code, out = self.run_installer(env)
        self.assertEqual(code, 1, out)
        self.assertIn("SHA256SUMS", out)
        with open(installed, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual([n for n in os.listdir(os.path.dirname(installed)) if n.endswith(".new")], [])

    def test_no_release_falls_back_to_main_for_every_file_and_says_so(self):
        release, main = os.path.join(self.tmp.name, "release"), os.path.join(self.tmp.name, "raw", "main")
        os.makedirs(release)
        shutil.copytree(self.src, main)
        with open(os.path.join(release, "customs_words.txt"), "w") as f:
            f.write("from the release\n")  # customs.py is missing there
        script = os.path.join(self.tmp.name, os.path.basename(self.installer))
        with open(self.installer, encoding="utf-8") as f:
            text = f.read()
        fwd = lambda p: p.replace("\\", "/")  # noqa: E731
        text = text.replace(RELEASE, fwd(release)).replace(RAW, fwd(os.path.dirname(main)))
        code = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
        self.assertEqual([ln for ln in code if "github" in ln.lower()], [])  # it can't download anything
        with open(script, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        home = os.path.join(self.tmp.name, "home")
        code, out = self.run_installer(self.env(home, CUSTOMS_SOURCE=None), script)
        self.assertEqual(code, 0, out)
        self.assertIn("Installing from main instead", out)
        with open(os.path.join(home, ".customs", "customs_words.txt"), "rb") as a, \
                open(os.path.join(main, "customs_words.txt"), "rb") as b:
            self.assertEqual(a.read(), b.read())

    def test_installed_from_a_venv_keeps_working_after_it_is_deleted(self):
        # R2-I3 (INST-8): the command must run the Python the venv was made from, not the venv's.
        venv = os.path.join(self.tmp.name, "venv")
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", venv], check=True, timeout=180)
        scripts = os.path.join(venv, "Scripts" if os.name == "nt" else "bin")
        home = os.path.join(self.tmp.name, "home")
        env = self.env(home)
        # Activated: the venv's Python comes first, and no other Python (or py launcher) can be found.
        others = [d for d in env["PATH"].split(os.pathsep) if d and not any(
            os.path.isfile(os.path.join(d, n)) for n in ("py.exe", "python.exe", "python3.exe"))]
        code, out = self.run_installer(dict(env, VIRTUAL_ENV=venv, PATH=os.pathsep.join([scripts] + others)))
        self.assertEqual(code, 0, out)
        shutil.rmtree(venv)
        code, out = self.run_shim(home, env)
        self.assertEqual((code, out.split()[:1]), (0, ["customs"]), out)


@unittest.skipUnless(SH, "needs sh")
class InstallSh(Installers, unittest.TestCase):
    installer = os.path.join(ROOT, "install.sh")

    def command(self, script=None, *args):
        return [SH, script or self.installer] + list(args)

    def shim(self, bin_dir):
        return [SH, os.path.join(bin_dir, "customs")]

    def test_flags_are_used_and_unknown_ones_change_nothing(self):
        # R2-I2: `sh install.sh --dry-run` did a real install, and unknown flags were ignored.
        home = os.path.join(self.tmp.name, "home dir", "O'Brien")
        env = self.env(home)
        # Codex and OpenCode "installed": stand-in commands, so the dry run lists their files on any machine.
        fake = os.path.join(self.tmp.name, "agents-bin")
        os.makedirs(fake)
        for n in ("codex", "opencode"):
            path = os.path.join(fake, n + (".cmd" if os.name == "nt" else ""))
            with open(path, "w") as f:
                f.write("@exit /b 0\r\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n")
            os.chmod(path, 0o755)
        env["PATH"] = fake + os.pathsep + env["PATH"]
        project = os.path.join(self.tmp.name, "proj")
        os.makedirs(project)
        p = subprocess.run(self.command(None, "--dryrun"), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("unknown option '--dryrun'", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(home, ".customs")))
        p = subprocess.run(self.command(None, "--dry-run", "--project", project), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120)
        out = p.stdout + p.stderr
        self.assertEqual(p.returncode, 0, out)
        self.assertIn("would be", out)
        self.assertIn("proj", out)  # the project's .claude/settings.json
        self.assertNotIn("C:/c/", out)
        self.assertEqual(os.listdir(home), [])
        self.assertFalse(os.path.exists(os.path.join(project, ".claude")))
        p = subprocess.run(self.command(None, "--dry-run"), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120)
        out = (p.stdout + p.stderr).replace("\\", "/")
        for f in ("~/.codex/hooks.json", "~/.config/opencode/plugin/customs.js"):  # not C:/c/Users/...
            self.assertIn(f + "  would be created", out)
        self.assertEqual(os.listdir(home), [])


@unittest.skipUnless(PS, "needs Windows PowerShell")
class InstallPs1(Installers, unittest.TestCase):
    installer = os.path.join(ROOT, "install.ps1")

    def command(self, script=None):
        return [PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script or self.installer]

    def shim(self, bin_dir):
        return ["cmd", "/c", os.path.join(bin_dir, "customs.cmd")]

    def test_the_command_it_prints_runs_in_cmd_and_in_powershell(self):
        # R2-I4 (INST-9): from CMD, powershell -c "irm ... | iex" printed a command CMD can't run.
        home = os.path.join(self.tmp.name, "home dir", "O'Brien")
        env = self.env(home)
        hint = re.compile(r"Run it as  (.+) doctor")
        if not self.installer.isascii():
            self.skipTest("a .cmd file is read in the console's code page")
        launcher = os.path.join(self.tmp.name, "from_cmd.cmd")
        with open(launcher, "w", encoding="ascii") as f:
            f.write("@powershell -NoProfile -ExecutionPolicy Bypass -c \"Get-Content -Raw -LiteralPath '%s' | iex\"\r\n"
                    % self.installer)
        for shell, start, run in (
                ("cmd", ["cmd", "/d", "/c", launcher], lambda c: 'cmd /d /s /c "%s version"' % c),
                ("powershell", self.command(), lambda c: [PS, "-NoProfile", "-Command", c + " version"])):
            with self.subTest(shell=shell):
                p = subprocess.run(start, env=env, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", stdin=subprocess.DEVNULL, timeout=180)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                m = hint.search(p.stdout)
                self.assertTrue(m, p.stdout)
                r = subprocess.run(run(m.group(1)), env=env, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", stdin=subprocess.DEVNULL, timeout=60)
                self.assertEqual((r.returncode, r.stdout.split()[:1]), (0, ["customs"]), (m.group(1), r.stdout, r.stderr))

    def test_from_an_agent_started_in_git_bash_it_still_prints_powershell_lines(self):
        # The agent's PowerShell inherits MSYSTEM and SHELL from Git Bash; install.ps1 still runs in PowerShell.
        home = os.path.join(self.tmp.name, "home")
        code, out = self.run_installer(self.env(home, MSYSTEM="UCRT64", SHELL="/usr/bin/bash"))
        self.assertEqual(code, 0, out)
        self.assertIn("[Environment]::SetEnvironmentVariable", out)
        self.assertNotIn("export PATH", out)
        self.assertIn("Your PATH was left unchanged (CUSTOMS_NO_MODIFY_PATH is set).", out)
        self.assertIn("customs.cmd", out)


if __name__ == "__main__":
    unittest.main()
