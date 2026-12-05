"""Both plugins installed: the yontu and yontu-english PostToolUse hooks on one edit (plan 07
step 5). Each hook runs as its plugin config starts it, with the payload on stdin. v0.1 has
no English Stop hook, so only post-edit is tested."""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from ortak_en import ROOT

MAX_CONTEXT = 3000  # per hook, decision 2 in plan 07: the two together add at most 6000
KARISIK = os.path.join(ROOT, "tests", "fixtures", "karisik")
ENGLISH = ("The release notes are below and the tests pass on every platform.\n\n"
           "I hope this helps! Let me know if you need anything else.\n")
_LINE = re.compile(r"^- (?:satır|line) (\d+):", re.M)


def fixture(name):
    with io.open(os.path.join(KARISIK, name), encoding="utf-8") as fh:
        return fh.read()


def _commands():
    """The PostToolUse command of each plugin, from its own config, with the plugin root filled in."""
    with io.open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
        plugins = dict((p["name"], p) for p in json.load(fh)["plugins"])
    with io.open(os.path.join(ROOT, "hooks", "hooks.json"), encoding="utf-8") as fh:
        tr = json.load(fh)["hooks"]
    out = {}
    for name, hooks in (("yontu", tr), ("yontu-english", plugins["yontu-english"]["hooks"])):
        root = os.path.normpath(os.path.join(ROOT, plugins[name]["source"]))
        cmd = hooks["PostToolUse"][0]["hooks"][0]
        out[name] = [sys.executable if cmd["command"] == "python3" else cmd["command"], "-B"] + [
            a.replace("${CLAUDE_PLUGIN_ROOT}", root) for a in cmd["args"]]
    return out


class IkiKanca(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = dict((k, v) for k, v in os.environ.items()
                        if not k.startswith("YONTU_") and k not in ("PYTHONPATH", "CLAUDE_PROJECT_DIR"))
        self.env["PYTHONIOENCODING"] = "utf-8"
        self.cmds = _commands()

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def both(self, path):
        """{plugin: additionalContext or None} for one Write of path."""
        payload = json.dumps({"hook_event_name": "PostToolUse", "cwd": self.tmp, "tool_name": "Write",
                              "tool_input": {"file_path": path}})
        out = {}
        for name, cmd in self.cmds.items():
            p = subprocess.run(cmd, input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True, env=self.env, cwd=self.tmp, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr)
            res = json.loads(p.stdout)
            out[name] = res["hookSpecificOutput"]["additionalContext"] if res else None
        return out

    def test_mixed_file_each_reports_its_own_lines(self):
        path = self.write("notlar.md", fixture("tr-en-kanca.md"))
        got = self.both(path)
        self.assertIn("BK-01", got["yontu"])
        self.assertNotIn("EAI-09", got["yontu"])
        self.assertIn("EAI-09", got["yontu-english"])
        self.assertNotIn("BK-01", got["yontu-english"])
        tr_lines = set(_LINE.findall(got["yontu"]))
        en_lines = set(_LINE.findall(got["yontu-english"]))
        self.assertTrue(tr_lines and en_lines)
        self.assertEqual(tr_lines & en_lines, set())

    def test_pure_files_leave_the_other_hook_quiet(self):
        tr = self.both(self.write("tr.md", fixture("tr-en-kanca.md").split("\n\n")[0] + "\n"))
        self.assertIn("BK-01", tr["yontu"])
        self.assertIsNone(tr["yontu-english"])
        en = self.both(self.write("en.md", ENGLISH))
        self.assertIsNone(en["yontu"])
        self.assertIn("EAI-09", en["yontu-english"])

    def test_context_budget(self):
        text = fixture("tr-en-kanca.md")
        got = self.both(self.write("uzun.md", "\n".join([text] * 80)))
        for name, msg in got.items():
            self.assertLessEqual(len(msg), MAX_CONTEXT, name)
        self.assertLessEqual(sum(len(m) for m in got.values()), 2 * MAX_CONTEXT)


if __name__ == "__main__":
    unittest.main()
