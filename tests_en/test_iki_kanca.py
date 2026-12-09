"""Both plugins installed: the yontu and yontu-english PostToolUse hooks on one edit (plan 07
step 5), and their Stop hooks on one reply. Each hook runs as its plugin config starts it,
with the payload on stdin."""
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


def _commands(event="PostToolUse"):
    """The command of each plugin for event, from its own config, with the plugin root filled in.
    A plugin with no entry for the event gets its PostToolUse command with --event stop."""
    with io.open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
        plugins = dict((p["name"], p) for p in json.load(fh)["plugins"])
    out = {}
    for name in ("yontu", "yontu-english"):
        root = os.path.normpath(os.path.join(ROOT, plugins[name]["source"]))
        with io.open(os.path.join(root, "hooks", "hooks.json"), encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
        h = (hooks.get(event) or hooks["PostToolUse"])[0]["hooks"][0]
        # one shell string (Codex drops args); an exec form (command + args) is joined into one,
        # so this test runs whichever form each plugin ships. Run it with this interpreter
        cmd = " ".join([h["command"]] + ['"%s"' % a if "${" in a else a for a in h.get("args", [])])
        assert cmd.startswith("python3 "), cmd
        cmd = '"%s" -B%s' % (sys.executable,
                             cmd[len("python3"):].replace("${CLAUDE_PLUGIN_ROOT}", root))
        if event == "Stop":
            cmd = cmd.replace("--event post-edit", "--event stop")
        out[name] = cmd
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

    def both(self, *paths):
        """{plugin: additionalContext or None} for one edit of paths."""
        payload = json.dumps({"hook_event_name": "PostToolUse", "cwd": self.tmp, "tool_name": "Write",
                              "tool_input": {"paths": list(paths)}})
        out = {}
        for name, res in self.run_all(self.cmds, payload).items():
            out[name] = res["hookSpecificOutput"]["additionalContext"] if res else None
        return out

    def run_all(self, cmds, payload):
        out = {}
        for name, cmd in cmds.items():
            # bytes both ways: the hooks print UTF-8, whatever the parent's locale is
            p = subprocess.run(cmd, shell=True, input=payload.encode("utf-8"), stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, env=self.env, cwd=self.tmp, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
            out[name] = json.loads(p.stdout.decode("utf-8"))
        return out

    def test_mixed_file_each_reports_its_own_lines(self):
        # tr-en-capraz.md holds each engine's trigger in the other language's line. Each hook
        # filters by sentence language on top of its engine, so a routing break shows here
        # only when both layers break; test_birlestirme pins the engines alone
        for name in ("tr-en-kanca.md", "tr-en-capraz.md"):
            got = self.both(self.write(name, fixture(name)))
            self.assertIn("BK-01", got["yontu"], name)
            self.assertIn("EAI-09", got["yontu-english"], name)
            self.assertEqual(set(_LINE.findall(got["yontu"])), {"1"}, name)
            self.assertEqual(set(_LINE.findall(got["yontu-english"])), {"3"}, name)

    def test_pure_files_leave_the_other_hook_quiet(self):
        tr = self.both(self.write("tr.md", fixture("tr-en-kanca.md").split("\n\n")[0] + "\n"))
        self.assertIn("BK-01", tr["yontu"])
        self.assertIsNone(tr["yontu-english"])
        en = self.both(self.write("en.md", ENGLISH))
        self.assertIsNone(en["yontu"])
        self.assertIn("EAI-09", en["yontu-english"])

    def test_mixed_reply_each_reports_its_own_lines(self):
        reply = fixture("tr-en-kanca.md")
        got = self.run_all(_commands("Stop"), json.dumps({"hook_event_name": "Stop", "cwd": self.tmp,
                                                          "last_assistant_message": reply}))
        tr, en = got["yontu"]["systemMessage"], got["yontu-english"]["systemMessage"]
        self.assertIn("BK-01", tr)
        self.assertNotIn("EAI-09", tr)
        self.assertIn("EAI-09", en)
        self.assertNotIn("BK-01", en)
        self.assertEqual(set(_LINE.findall(tr)), {"1"})
        self.assertEqual(set(_LINE.findall(en)), {"3"})

    def test_context_budget(self):
        # five long files: each hook's per-file reports together run past MAX_CONTEXT, so
        # each message must come out cut to exactly the cap (shorter means the cap was not hit)
        text = "\n".join([fixture("tr-en-kanca.md")] * 80)
        paths = [self.write("uzun-notlar-%d.md" % i, text) for i in range(5)]
        got = self.both(*paths)
        for name, msg in got.items():
            self.assertEqual(len(msg), MAX_CONTEXT, name)
        self.assertLessEqual(sum(len(m) for m in got.values()), 2 * MAX_CONTEXT)


if __name__ == "__main__":
    unittest.main()
