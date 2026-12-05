"""yontu-english post-edit hook: one sample payload per agent, the EAI-09 default, kill switches."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ortak_en import PKG, ROOT
from yontu import hook as tr_hook
from yontu_english import hook

CHATBOT = "The release notes are below.\n\nI hope this helps! Let me know if you need anything else.\n"
INFO_ONLY = "The report delves into the intricate tapestry of local history in the valley.\n"
CLEAN = "Run the tests before you open a pull request. The script prints one line per file.\n"
TURKISH = "Toplantı yarın saat üçte başlayacak. Herkesin gelmesi gerekiyor, gündem uzun.\n"
SWITCHES = ("YONTU_DISABLE", "YONTU_ENGLISH_DISABLE", "YONTU_ENGLISH_HOOK_LEVEL", "YONTU_HOOK_LEVEL",
            "CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = dict((k, v) for k, v in os.environ.items() if k not in SWITCHES)
        for patcher in (mock.patch.dict(os.environ, env, clear=True), mock.patch.object(hook, "log"),
                        mock.patch.object(tr_hook, "log")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.doc = self.write("doc.md", CHATBOT)

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def run_hook(self, fmt, payload, event="post-edit", **env):
        with mock.patch.dict(os.environ, env):
            return json.loads(hook.run(fmt, event, json.dumps(payload)))

    def claude(self, path, **env):
        return self.run_hook("claude", {"hook_event_name": "PostToolUse", "cwd": self.tmp,
                                        "tool_name": "Write", "tool_input": {"file_path": path}}, **env)


class Formats(Base):
    def test_claude(self):
        out = self.claude(self.doc)
        self.assertEqual(set(out), {"hookSpecificOutput"})
        spec = out["hookSpecificOutput"]
        self.assertEqual(spec["hookEventName"], "PostToolUse")
        self.assertIn("yontu-english, doc.md: 1 finding.", spec["additionalContext"])
        self.assertIn('- line 3: "I hope this helps"', spec["additionalContext"])
        self.assertIn("(EAI-09)", spec["additionalContext"])

    def test_codex_apply_patch(self):
        patch = "*** Begin Patch\n*** Update File: doc.md\n@@\n-old\n+new\n*** End Patch\n"
        out = self.run_hook("codex", {"hook_event_name": "PostToolUse", "cwd": self.tmp,
                                      "tool_name": "apply_patch", "tool_input": {"command": patch}})
        self.assertIn("EAI-09", out["hookSpecificOutput"]["additionalContext"])

    def test_cursor(self):
        out = self.run_hook("cursor", {"hook_event_name": "postToolUse", "workspace_roots": [self.tmp],
                                       "tool_name": "Write", "tool_input": {"file_path": "doc.md"}})
        self.assertIn("EAI-09", out["additional_context"])
        self.assertEqual(self.run_hook("cursor", {"hook_event_name": "afterFileEdit", "file_path": self.doc}), {})

    def test_copilot_tool_args_string(self):
        out = self.run_hook("copilot", {"cwd": self.tmp, "toolName": "edit",
                                        "toolArgs": json.dumps({"path": self.doc})})
        self.assertIn("EAI-09", out["additionalContext"])
        self.assertEqual(self.run_hook("copilot", {"cwd": self.tmp, "toolName": "view",
                                                   "toolArgs": json.dumps({"path": self.doc})}), {})

    def test_gemini(self):
        out = self.run_hook("gemini", {"hook_event_name": "AfterTool", "cwd": self.tmp,
                                       "tool_name": "write_file", "tool_input": {"file_path": self.doc}})
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "AfterTool")
        self.assertIn("EAI-09", out["hookSpecificOutput"]["additionalContext"])

    def test_no_feedback_channel(self):
        ag = {"workspacePaths": [self.tmp], "toolCall": {"name": "write_to_file", "args": {"TargetFile": self.doc}}}
        self.assertEqual(self.run_hook("antigravity", ag), {})
        self.assertEqual(self.run_hook("hermes", {"cwd": self.tmp, "tool_name": "write_file",
                                                  "args": {"path": self.doc}}), {})
        self.assertIn("EAI-09", tr_hook.log.call_args[0][0])  # yontu's post_edit_output logs it


class Selection(Base):
    def test_quiet_files(self):
        for name, text in (("tr.md", TURKISH), ("clean.md", CLEAN), ("info.md", INFO_ONLY),
                           ("code.py", CHATBOT)):
            self.assertEqual(self.claude(self.write(name, text)), {}, name)
        self.assertEqual(self.claude(os.path.join(self.tmp, "missing.md")), {})

    def test_turkish_spans_are_not_reported(self):
        path = self.write("mixed.md", TURKISH + "\n" + CHATBOT)
        msg = self.claude(path)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("1 finding.", msg)

    def test_eai09_is_reported_in_the_neutral_register(self):
        # neutral lowers EAI-09 to info; the hook selects it by id, not by level
        self.write(".yontu-english.json", json.dumps({"register": "neutral"}))
        self.assertIn("EAI-09", self.claude(self.doc)["hookSpecificOutput"]["additionalContext"])

    def test_broken_config_is_ignored(self):
        self.write(".yontu-english.json", "{broken")
        self.assertIn("EAI-09", self.claude(self.doc)["hookSpecificOutput"]["additionalContext"])

    def test_level_widens(self):
        path = self.write("info.md", INFO_ONLY)
        self.assertEqual(self.claude(path, YONTU_ENGLISH_HOOK_LEVEL="warning"), {})
        out = self.claude(path, YONTU_ENGLISH_HOOK_LEVEL="info")
        self.assertIn("EAI-01", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.claude(path, YONTU_HOOK_LEVEL="info"), {})  # the Turkish variable

    def test_message_is_bounded(self):
        path = self.write("long.md", "\n\n".join([CHATBOT] * 60))
        msg = self.claude(path, YONTU_ENGLISH_HOOK_LEVEL="info")["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(msg), hook.MAX_CONTEXT)
        self.assertIn("more findings not shown.", msg)


class Switches(Base):
    def test_shared_and_own_switches(self):
        for env in ({"YONTU_DISABLE": "1"}, {"YONTU_ENGLISH_DISABLE": "1"}):
            self.assertEqual(self.claude(self.doc, **env), {}, env)

    def test_ignore_files(self):
        sub = os.path.join(self.tmp, "a", "b")
        os.makedirs(sub)
        nested = os.path.join(sub, "doc.md")
        shutil.copy(self.doc, nested)
        self.assertIn("hookSpecificOutput", self.claude(nested))
        for name in (".yontu-ignore", ".yontu-english-ignore"):
            marker = self.write(name, "")
            self.assertEqual(self.claude(nested), {}, name)
            os.remove(marker)

    def test_stop_is_a_no_op(self):
        out = self.run_hook("claude", {"cwd": self.tmp, "last_assistant_message": CHATBOT}, event="stop")
        self.assertEqual(out, {})
        self.assertIn("no stop hook", hook.log.call_args[0][0])

    def test_fails_open(self):
        self.assertEqual(json.loads(hook.run("claude", "post-edit", "{not json")), {})
        self.assertEqual(self.run_hook("claude", ["a list"]), {})


class Cli(unittest.TestCase):
    def test_hook_subcommand(self):
        tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "a.md")
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(CHATBOT)
        env = dict((k, v) for k, v in os.environ.items() if k not in SWITCHES and k != "PYTHONPATH")
        p = subprocess.run([sys.executable, "-B", PKG, "hook", "--format", "claude", "--event", "post-edit"],
                           input=json.dumps({"cwd": tmp, "tool_name": "Write", "tool_input": {"file_path": path}}),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
                           env=env, cwd=ROOT, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("EAI-09", json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
