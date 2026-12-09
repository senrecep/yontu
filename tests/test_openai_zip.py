"""scripts/build-openai-zip.py: the yontu-lite zip for the OpenAI skills-only track."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

from ortak import ROOT

BUILD = os.path.join(ROOT, "scripts", "build-openai-zip.py")


class OpenAIZip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "o.zip")
        subprocess.run([sys.executable, BUILD, cls.out], check=True, stdout=subprocess.PIPE)
        with zipfile.ZipFile(cls.out) as z:
            cls.infos = z.infolist()
            cls.names = z.namelist()
            cls.unpacked = os.path.join(cls.tmp, "u")
            z.extractall(cls.unpacked)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def test_manifest_and_skill(self):
        with open(os.path.join(self.unpacked, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            self.assertTrue(json.load(fh)["description"].strip())
        self.assertIn("skills/yontu/SKILL.md", self.names)
        self.assertIn(".claude-plugin/icon.png", self.names)
        self.assertIn("LICENSE", self.names)

    def test_no_claude_only_parts(self):
        for n in self.names:
            self.assertNotIn("${CLAUDE_", n)
            for bad in ("hooks/", ".mcp.json", "mcp.json", "commands/", "__pycache__", ".pyc"):
                self.assertNotIn(bad, n)
            self.assertNotEqual(n, "plugin.json")
        for i in self.infos:
            with open(os.path.join(self.unpacked, i.filename), "rb") as fh:
                self.assertNotIn(b"${CLAUDE_", fh.read(), i.filename)
        with open(os.path.join(self.unpacked, "skills", "yontu", "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("`python3 scripts/yontu`", text)

    def test_no_symlinks_and_sorted(self):
        for i in self.infos:
            self.assertFalse(stat.S_ISLNK(i.external_attr >> 16), i.filename)
        self.assertEqual(self.names, sorted(self.names))

    def lint(self, script, cwd):
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        out = subprocess.run([sys.executable, "-I", script, "lint", "-"],
                             input="Bu bir deneme cümlesidir.\n".encode("utf-8"),
                             cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertIn(out.returncode, (0, 1), out.stderr.decode("utf-8"))
        self.assertFalse(out.stderr.strip(), out.stderr.decode("utf-8"))
        self.assertIn("<stdin>:", out.stdout.decode("utf-8"))

    def test_bundled_linter_runs(self):
        skill = os.path.join(self.unpacked, "skills", "yontu")
        self.lint(os.path.join(skill, "scripts", "yontu"), self.tmp)  # full path, any folder
        self.lint("scripts/yontu", skill)  # the relative form SKILL.md gives, from the skill folder

    def test_deterministic(self):
        again = os.path.join(self.tmp, "again.zip")
        subprocess.run([sys.executable, BUILD, again], check=True, stdout=subprocess.PIPE)
        with open(self.out, "rb") as a, open(again, "rb") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
