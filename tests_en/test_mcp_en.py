"""yontu-english MCP server: a stdio session against the real process, over yontu's transport."""
import json
import os
import subprocess
import sys
import unittest

from ortak_en import PKG, ROOT
from yontu_english import mcp

ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
ENV.pop("PYTHONPATH", None)
ENV.pop("YONTU_ENGLISH_MCP_TOOLS", None)
TOOLS = {"lint_text", "compare_texts", "get_style_guide"}
TOOLS_FULL = TOOLS | {"explain_rule", "list_profiles", "get_profile", "text_stats", "lang_report", "fix_text"}
TEXT = "I hope this helps! Let me know if you need anything else."
FIX_TEXT = "The job failed due to the fact that the disk was full. We cache it in order to save time."


def session(messages, env=None):
    """Send messages to a fresh server, return {id: response}."""
    lines = [json.dumps(m) for m in messages]
    p = subprocess.run([sys.executable, "-B", PKG, "mcp"], input=("\n".join(lines) + "\n").encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env or ENV, cwd=ROOT, timeout=60)
    assert p.returncode == 0, p.stderr
    return dict((r["id"], r) for r in map(json.loads, p.stdout.decode("utf-8").splitlines()))


def req(mid, method, params=None):
    msg = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def init():
    return [req(0, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                  "clientInfo": {"name": "test", "version": "1"}}),
            {"jsonrpc": "2.0", "method": "notifications/initialized"}]


def call(mid, name, args=None):
    return req(mid, "tools/call", {"name": name, "arguments": args or {}})


class Session(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = session(init() + [
            req(1, "tools/list"),
            req(2, "prompts/list"),
            call(10, "lint_text", {"text": TEXT, "register": "docs"}),
            call(11, "compare_texts", {"old": "We met on 3 March.", "new": "We met on 5 March."}),
            call(12, "get_style_guide", {"topic": "skill"}),
            call(13, "lint_text", {"text": TEXT, "bogus": 1}),
            call(14, "lint_text", {}),
            call(15, "lint_text", {"text": TEXT, "register": "legal"}),
            call(16, "get_style_guide", {"topic": "nope"}),
            call(19, "get_style_guide", {"topic": "howto"}),
            call(20, "lint_text", {"text": TEXT, "genre": "chat"}),
            call(21, "lint_text", {"text": TEXT, "genre": "nope"}),
            req(17, "tools/call", {"name": "spell_check", "arguments": {"text": TEXT}}),
            req(30, "prompts/get", {"name": "humanize", "arguments": {"text": TEXT, "genre": "howto"}}),
            req(31, "prompts/get", {"name": "tighten", "arguments": {}}),
            req(32, "prompts/get", {"name": "tighten", "arguments": {"text": TEXT, "register": "legal"}}),
            req(33, "prompts/get", {"name": "humanize",
                                    "arguments": {"text": TEXT, "register": "docs", "genre": "email"}}),
            req(34, "prompts/get", {"name": "nope", "arguments": {"text": TEXT}}),
            req(35, "prompts/get", {"name": "turkcelestir", "arguments": {"text": TEXT}}),
            req(18, "nope"),
        ])

    def test_initialize_names_the_english_server(self):
        res = self.r[0]["result"]
        self.assertEqual(res["serverInfo"]["name"], "yontu-english")
        self.assertEqual(res["serverInfo"]["title"], "yontu-english")
        self.assertTrue(res["instructions"].startswith("yontu-english checks English prose"))
        self.assertIn("English only", res["instructions"])
        self.assertEqual(res["capabilities"], {"tools": {"listChanged": False}, "prompts": {"listChanged": False}})

    def test_default_tool_list_is_small(self):
        listed = self.r[1]["result"]["tools"]
        self.assertEqual(set(t["name"] for t in listed), TOOLS)
        self.assertLess(len(json.dumps(listed)), 3500)
        lint = [t for t in listed if t["name"] == "lint_text"][0]["inputSchema"]["properties"]
        self.assertEqual(lint["layers"]["items"]["enum"], ["ai", "style", "density"])
        self.assertNotIn("tur", lint)
        guide = [t for t in listed if t["name"] == "get_style_guide"][0]["description"]
        self.assertIn("register guide (blog, commit, docs), a genre guide (changelog, chat, email, howto, pr, "
                      "readme, reference, review, or genres/ID for any genre), 'ai-patterns' for", guide)
        self.assertNotIn("enum", [t for t in listed if t["name"] == "get_style_guide"][0]["inputSchema"]["properties"]["topic"])

    def test_prompts(self):
        listed = self.r[2]["result"]["prompts"]
        self.assertEqual([p["name"] for p in listed], ["humanize", "tighten"])
        for p in listed:
            self.assertEqual([(a["name"], a["required"]) for a in p["arguments"]],
                             [("text", True), ("register", False), ("genre", False)])
        res = self.r[30]["result"]
        self.assertEqual(res["description"], listed[0]["description"])
        msg = res["messages"][0]["content"]["text"]
        self.assertTrue(msg.endswith("\n" + TEXT))
        self.assertIn('Register docs (Documentation), genre howto. Call get_style_guide(topic="genres/howto").', msg)
        self.assertIn("compare_texts", msg)
        for mid, part in ((31, "missing argument: text"), (32, "unknown register: legal"),
                          (33, "genre email belongs to register neutral"), (34, "unknown prompt: nope"),
                          (35, "unknown prompt: turkcelestir")):
            self.assertEqual(self.r[mid]["error"]["code"], -32602, mid)
            self.assertIn(part, self.r[mid]["error"]["message"], mid)

    def test_lint_finds_the_chatbot_residue(self):
        res = self.r[10]["result"]
        self.assertFalse(res["isError"])
        ids = [f["id"] for f in res["structuredContent"]["findings"]]
        self.assertIn("EAI-09", ids)
        self.assertNotIn("start", res["structuredContent"]["findings"][0])  # slim form
        self.assertNotIn("note", res["structuredContent"])

    def test_unlinted_text_says_so(self):
        self.assertIn("not linted", mcp.t_lint({"text": "I hope this helps."})["note"])
        self.assertNotIn("note", mcp.t_lint({"text": ""}))

    def test_compare_flags_a_new_number(self):
        res = self.r[11]["result"]["structuredContent"]
        self.assertGreaterEqual(res["errors"], 1)

    def test_style_guide_returns_the_skill(self):
        self.assertIn("yontu-english", self.r[12]["result"]["content"][0]["text"])

    def test_genres(self):
        self.assertTrue(self.r[19]["result"]["content"][0]["text"].startswith("# How-to guide · docs"))
        res = self.r[20]["result"]["structuredContent"]
        self.assertEqual((res["register"], res["genre"]), ("neutral", "chat"))
        self.assertTrue(self.r[21]["result"]["isError"])
        self.assertIn("unknown genre: nope", self.r[21]["result"]["content"][0]["text"])

    def test_bad_arguments_are_tool_errors(self):
        for mid, part in ((13, "unknown argument: bogus"), (14, "missing argument: text"),
                          (15, "unknown register: legal"), (16, "unknown topic: nope")):
            res = self.r[mid]["result"]
            self.assertTrue(res["isError"], mid)
            self.assertIn(part, res["content"][0]["text"], mid)

    def test_protocol_errors(self):
        self.assertEqual(self.r[17]["error"]["code"], -32602)  # an unknown tool
        self.assertEqual(self.r[18]["error"]["code"], -32601)

    def test_full_tool_list(self):
        r = session(init() + [req(1, "tools/list")], env=dict(ENV, YONTU_ENGLISH_MCP_TOOLS="full"))
        self.assertEqual(set(t["name"] for t in r[1]["result"]["tools"]), TOOLS_FULL)

    def test_turkish_variable_does_not_widen_the_list(self):
        r = session(init() + [req(1, "tools/list")], env=dict(ENV, YONTU_MCP_TOOLS="full"))
        self.assertEqual(set(t["name"] for t in r[1]["result"]["tools"]), TOOLS)

    def test_hidden_tools_still_callable(self):
        r = session(init() + [call(1, "explain_rule", {"id": "EAI-09"}), call(2, "list_profiles"),
                              call(3, "text_stats", {"text": TEXT}),
                              call(4, "lang_report", {"text": TEXT}),
                              call(5, "get_profile", {"id": "pull-request"}),
                              call(6, "fix_text", {"text": FIX_TEXT, "register": "docs"})])
        self.assertEqual(r[1]["result"]["structuredContent"]["id"], "EAI-09")
        self.assertIn("docs", r[2]["result"]["structuredContent"]["registers"])
        self.assertIn("howto", r[2]["result"]["structuredContent"]["genres"])
        self.assertEqual(r[5]["result"]["structuredContent"]["register_data"]["name"], "Commit message")
        self.assertEqual(r[3]["result"]["structuredContent"]["sentences"], 2)
        self.assertTrue(r[4]["result"]["structuredContent"]["spans"])
        res = r[6]["result"]["structuredContent"]
        self.assertEqual(res["text"], FIX_TEXT.replace("due to the fact that", "because"))
        self.assertTrue(res["changed"])
        self.assertEqual([(f["id"], f["match"]) for f in res["remaining"]], [("EDN-01", "in order to")])
        self.assertEqual((res["counts"]["info"], res["skipped"]), (1, []))

    def test_fix_changed_is_against_nfc(self):
        nfd = "The cafe\u0301 is closed. It stays closed for the rest of the summer season."
        res = mcp.t_fix({"text": nfd})
        self.assertEqual(res["text"], nfd.replace("e\u0301", "\u00e9"))
        self.assertFalse(res["changed"])


class InProcess(unittest.TestCase):
    def test_lint_filters(self):
        res = mcp.t_lint({"text": TEXT, "register": "docs", "min_level": "warning", "layers": ["style"]})
        self.assertEqual(res["findings"], [])
        res = mcp.t_lint({"text": TEXT, "register": "docs", "detail": True})
        self.assertIn("start", res["findings"][0])
        self.assertEqual(res["counts"]["warning"], 1)

    def test_prompt_lines_follow_the_profile(self):
        msg = mcp.prompt_text("tighten", {"text": TEXT, "genre": "howto"})
        self.assertIn("Sentences average 8-20 words, at most 40.", msg)
        msg = mcp.prompt_text("tighten", {"text": "Fix the cache key", "register": "commit"})
        self.assertIn('genre commit. Call get_style_guide(topic="genres/commit").', msg)
        self.assertNotIn("Sentences average", msg)  # the commit register sets no band
        msg = mcp.prompt_text("humanize", {"text": TEXT})
        self.assertIn("Register neutral (Neutral (not detected)).\n", msg)
        self.assertNotIn("get_style_guide", msg)
        with self.assertRaises(KeyError):
            mcp.prompt_text("nope", {"text": TEXT})

    def test_every_handler_has_a_schema(self):
        self.assertEqual(set(mcp.HANDLERS), set(t["name"] for t in mcp.all_tools()))


if __name__ == "__main__":
    unittest.main()
