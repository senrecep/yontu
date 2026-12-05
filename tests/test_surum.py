"""scripts/check-versions.py: every version location agrees, and a mismatch exits 1."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from ortak import ROOT

SCRIPT = os.path.join(ROOT, "scripts", "check-versions.py")


def run(*args):
    return subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True, encoding="utf-8")


def _copy():
    """A temporary copy of the files check-versions.py reads."""
    tmp = tempfile.mkdtemp()
    for rel in ("scripts", ".claude-plugin", "skills", "pyproject.toml", "server.json", "gemini-extension.json"):
        src = os.path.join(ROOT, rel)
        dst = os.path.join(tmp, rel)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("references", "__pycache__", "data"))
        else:
            shutil.copy(src, dst)
    return tmp


class TestSurum(unittest.TestCase):
    def test_repository_is_consistent(self):
        r = run()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_tag_mismatch_fails(self):
        r = run("--tag", "v99.0.0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("differs", r.stderr)

    def test_unknown_tag_prefix(self):
        self.assertEqual(run("--tag", "foo-v1.0.0").returncode, 2)
        self.assertEqual(run("--tag", "1.0.0").returncode, 2)
        self.assertEqual(run("--tag", "vx").returncode, 2)

    def test_english_group(self):
        """A yontu-english package forms its own group, checked apart from yontu."""
        tmp = _copy()
        try:
            cur = run().stdout.split()[-1]
            en = os.path.join(tmp, "skills", "yontu-english")
            os.makedirs(os.path.join(en, "scripts", "yontu_english"))
            files = {
                "pyproject.toml": '[project]\nname = "yontu-english"\nversion = "0.1.0"\n',
                "scripts/yontu_english/__init__.py": '__version__ = "0.1.0"\n',
                "server.json": json.dumps({"version": "0.1.0", "packages": [{"version": "0.1.0"}]}),
                "SKILL.md": '---\nname: yontu-english\nmetadata:\n  version: "0.1.0"\n---\n',
            }
            for rel, body in files.items():
                with open(os.path.join(en, rel), "w", encoding="utf-8") as fh:
                    fh.write(body)
            script = os.path.join(tmp, "scripts", "check-versions.py")

            def go(*args):
                return subprocess.run([sys.executable, script] + list(args),
                                      capture_output=True, text=True, encoding="utf-8")
            r = go()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("yontu-english:", r.stdout)
            # a Turkish release leaves the English group on its own version
            self.assertEqual(go("--tag", "v" + cur).returncode, 0)
            self.assertEqual(go("--tag", "yontu-english-v0.1.0").returncode, 0)
            r = go("--tag", "yontu-english-v0.2.0")
            self.assertEqual(r.returncode, 1)
            self.assertIn("yontu-english/pyproject.toml", r.stderr)
            with open(os.path.join(en, "server.json"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"version": "0.1.0", "packages": [{"version": "0.0.9"}]}))
            r = go("--tag", "v" + cur)
            self.assertEqual(r.returncode, 1)
            self.assertIn("yontu-english/server.json packages[0].version", r.stderr)
        finally:
            shutil.rmtree(tmp)

    def test_drift_is_reported(self):
        tmp = _copy()
        try:
            path = os.path.join(tmp, "server.json")
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            data["packages"][0]["version"] = "0.0.1"
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            r = subprocess.run([sys.executable, os.path.join(tmp, "scripts", "check-versions.py")],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 1)
            self.assertIn("server.json packages[0].version", r.stderr)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
