"""yontu-english hooks: one sample payload per agent, the EAI-09 default, kill switches, Stop."""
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
from yontu_english import engine, hook

TR_LOG = tr_hook.log  # the real one, for the log prefix test

CHATBOT = "The release notes are below.\n\nI hope this helps! Let me know if you need anything else.\n"
INFO_ONLY = "The report delves into the intricate tapestry of local history in the valley.\n"
CLEAN = "Run the tests before you open a pull request. The script prints one line per file.\n"
TURKISH = "Toplantı yarın saat üçte başlayacak. Herkesin gelmesi gerekiyor, gündem uzun.\n"
SWITCHES = ("YONTU_DISABLE", "YONTU_ENGLISH_DISABLE", "YONTU_ENGLISH_HOOK_LEVEL", "YONTU_HOOK_LEVEL",
            "CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR", "YONTU_ENGLISH_STOP_MODE", "YONTU_STOP_MODE")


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

    def test_yontu_log_lines_carry_the_english_prefix(self):
        err = io.StringIO()
        with mock.patch.object(tr_hook, "log", TR_LOG), mock.patch("sys.stderr", err):
            self.run_hook("hermes", {"cwd": self.tmp, "tool_name": "write_file", "args": {"path": self.doc}})
        self.assertEqual(err.getvalue(), "")
        msg = hook.log.call_args[0][0]
        self.assertTrue(msg.startswith("yontu-english, doc.md: 1 finding."), msg)


class Selection(Base):
    def test_item_shows_the_fix(self):
        f = {"line": 3, "match": "due to the fact that", "message": "Wordy", "id": "EDN-02",
             "suggestion": "because", "fix": "because"}
        self.assertTrue(hook._item(f).endswith("(EDN-02) -> because"))
        self.assertTrue(hook._item(dict(f, fix=None)).endswith("Suggestion: because"))

    def test_quiet_files(self):
        for name, text in (("tr.md", TURKISH), ("clean.md", CLEAN), ("info.md", INFO_ONLY),
                           ("code.py", CHATBOT)):
            self.assertEqual(self.claude(self.write(name, text)), {}, name)
        self.assertEqual(self.claude(os.path.join(self.tmp, "missing.md")), {})

    def test_unknown_sentences_are_linted(self):
        # lang_report labels this line unknown, not en; the engine lints it, so the hook must too
        out = self.claude(self.write("list.md", "- As an AI language model.\n"))
        self.assertIn("EAI-09", out["hookSpecificOutput"]["additionalContext"])

    def test_size_budget_skips_and_keeps_going(self):
        paths = [self.write("big1.md", CLEAN * 10), self.write("big2.md", CLEAN * 10), self.doc]
        with mock.patch.object(hook, "MAX_TOTAL_BYTES", len(CLEAN) * 15):
            out = self.run_hook("claude", {"cwd": self.tmp, "tool_name": "Write", "tool_input": {"paths": paths}})
        self.assertIn("doc.md: 1 finding.", out["hookSpecificOutput"]["additionalContext"])
        self.assertTrue(any("budget" in c[0][0] for c in hook.log.call_args_list))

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

    def test_fails_open(self):
        self.assertEqual(json.loads(hook.run("claude", "post-edit", "{not json")), {})
        self.assertEqual(self.run_hook("claude", ["a list"]), {})


REPLY = "The build passed on all three platforms. I hope this helps, and the logs are attached.\n"
CAVEAT = "As an AI language model, I cannot browse. The page you sent is not in my context.\n"


class Stop(Base):
    def stop(self, fmt="claude", text=REPLY, **extra):
        env = extra.pop("env", {})
        payload = dict({"cwd": self.tmp, "last_assistant_message": text}, **extra)
        return self.run_hook(fmt, payload, event="stop", **env)

    def test_advisory_by_default(self):
        out = self.stop()
        self.assertEqual(set(out), {"systemMessage"})
        self.assertIn("yontu-english, last reply: 1 finding.", out["systemMessage"])
        self.assertIn("(EAI-09)", out["systemMessage"])

    def test_eai09_in_a_reply_never_acts(self):
        # a sign-off or a cutoff or AI-identity caveat is normal in a chat reply
        for text in (REPLY, CAVEAT, "I'm sorry, but I can't help with that request.\n"):
            for mode in ("block", "context"):
                with mock.patch.dict(os.environ, {"YONTU_ENGLISH_STOP_MODE": mode}):
                    out = self.stop(text=text)
                self.assertEqual(set(out), {"systemMessage"}, (text, mode))
                self.assertIn("EAI-09", out["systemMessage"])

    def test_advisory_list_matches_eai09(self):
        # a new EAI-09 phrase must be sorted into ADVISORY or left strict on purpose
        self.assertEqual("%B(?:" + "|".join(hook.ADVISORY) + ")%E", engine.rule_by_id("EAI-09").d["pattern"])

    def test_strict_findings_act(self):
        with mock.patch.object(hook, "ADVISORY", ()):
            with mock.patch.dict(os.environ, {"YONTU_ENGLISH_STOP_MODE": "block"}):
                out = self.stop(text=CAVEAT)
                self.assertEqual(out["decision"], "block")
                self.assertIn("EAI-09", out["reason"])
                self.assertNotIn("decision", self.stop(text=CAVEAT, stop_hook_active=True))
                self.assertEqual(self.stop("gemini", CAVEAT)["decision"], "deny")
                self.assertEqual(self.stop("antigravity", CAVEAT)["decision"], "continue")
            with mock.patch.dict(os.environ, {"YONTU_ENGLISH_STOP_MODE": "context"}):
                out = self.stop(text=CAVEAT)
            self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "Stop")
            self.assertNotIn("decision", out)
            self.assertNotIn("decision", self.stop(text=CAVEAT, env={"YONTU_STOP_MODE": "block"}))

    def test_named_phrases_are_masked(self):
        for text in ('Use "I hope this helps" as the test string. The rule should flag it.\n',
                     "Use 'I hope this helps' as the test string. The rule should flag it.\n",
                     "Use `I hope this helps` as the test string. The rule should flag it.\n",
                     "I hope this helps -> delete it. That line was left by the model.\n"):
            self.assertEqual(self.stop(text=text), {}, text)
        # apostrophes in contractions do not open a quote
        out = self.stop(text="I don't have the logs. I hope this helps, it's all I found.\n")
        self.assertIn("EAI-09", out["systemMessage"])

    def test_arrow_mask_stops_at_a_sentence_end(self):
        # the left of x -> y is one phrase, not the sentences before it
        for text in ("As an AI language model I cannot browse the page you sent. Map old -> new.\n",
                     "I renamed it. As an AI language model I cannot browse. Map a -> b.\n"):
            self.assertIn("EAI-09", self.stop(text=text)["systemMessage"], text)

    def test_bare_sign_off_at_the_end(self):
        # "I" counts as Turkish evidence, so these short sentences tie; they are still English
        for text in ("The build now passes on Python 3.9. I hope this helps.\n",
                     "I hope this helps! The build now passes.\n",
                     "I updated the parser and added two tests. I hope this helps!\n"):
            self.assertIn("EAI-09", self.stop(text=text)["systemMessage"], text)

    def test_config_genre_is_ignored(self):
        # a reply is linted as neutral with no genre, whatever genre the config sets for files
        self.write(".yontu-english.json", json.dumps({"genre": "chat"}))
        with mock.patch.object(engine, "lint", wraps=engine.lint) as lint:
            self.assertIn("EAI-09", self.stop()["systemMessage"])
        self.assertNotIn("genre", lint.call_args[1]["config"])
        self.assertIsNone(lint.call_args[1].get("genre"))

    def test_turkish_reply_is_left_to_yontu(self):
        self.assertEqual(self.stop(text=TURKISH + "Umarım işine yarar.\n"), {})

    def test_antigravity_always_decides(self):
        self.assertEqual(self.stop("antigravity", CLEAN), {"decision": "allow"})
        self.assertEqual(self.stop("antigravity"), {"decision": "allow"})  # advisory: logged only
        self.assertIn("EAI-09", tr_hook.log.call_args[0][0])
        self.assertEqual(json.loads(hook.run("antigravity", "stop", "{bad")), {"decision": "allow"})
        self.assertEqual(json.loads(hook.run("claude", "stop", "{bad")), {})

    def test_transcript_fallback(self):
        path = self.write("t.jsonl", json.dumps({"type": "assistant", "message": {
            "role": "assistant", "content": [{"type": "text", "text": REPLY}]}}) + "\n")
        out = self.run_hook("claude", {"cwd": self.tmp, "transcript_path": path}, event="stop")
        self.assertIn("EAI-09", out["systemMessage"])

    def test_switches_and_limits(self):
        for env in ({"YONTU_DISABLE": "1"}, {"YONTU_ENGLISH_DISABLE": "1"}):
            self.assertEqual(self.stop(env=env), {}, env)
        self.write(".yontu-english-ignore", "")
        self.assertEqual(self.stop(), {})
        os.remove(os.path.join(self.tmp, ".yontu-english-ignore"))
        self.assertEqual(self.stop(text=REPLY * (hook.MAX_BYTES // len(REPLY) + 1)), {})
        self.assertEqual(self.stop(text=CLEAN), {})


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
