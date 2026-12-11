"""yontu-english over yontu's HTTP transport: a server on an ephemeral port, and the CLI flag."""
import io
import json
import os
import re
import subprocess
import sys
import threading
import unittest
import urllib.request
from unittest import mock

from ortak_en import PKG, ROOT
from yontu import mcp_http
from yontu_english import mcp

V = "2025-11-25"
TEXT = "I hope this helps! Let me know if you need anything else."
N = 50000


def fit(s):
    return (s * (N // len(s) + 1))[:N]


# 50,000 characters each; before the fix, lint took from seconds to minutes on most of them
ADVERSARIAL = {
    "long word": "a" * N,
    "turkish letters": fit("abcçdefgğhıijklmnoöprsştuüvyz"),
    "apostrophe every 7": fit("kitapl'"),
    "punctuation, no space": fit("ali,veli.ayşe;fatma:can!ece?"),
    "common words": fit("the and of to a in is that "),
    "turkish words": fit("ve bu bir de ile çok daha "),
    "short sentences": fit("He came. It is good. "),
    "combining marks": fit("e\u0301i\u0307o\u0308"),
    "crlf": fit("This is a line.\r\n"),
    "newlines": "\n" * N,
    "space newline": fit(" \n"),
    "paragraphs": fit("a\n\n"),
    "list": fit("- a\n"),
    "fixes": fit("In order to go. "),
    "fixes, one sentence": fit("in order to "),
    "blanks before an arrow": "in order to" + " " * (N - 13) + "->",
    "99-letter words": fit("q" * 99 + " "),
    "dots, no space": fit("a."),
    "hyphens, no space": fit("a-"),
    "numbers, no space": fit("1."),
    "braces": fit("{a}"),
}


def post(port, mid, method, params=None, path="/mcp"):
    msg = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(msg).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "MCP-Protocol-Version": V})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


class Http(unittest.TestCase):
    def setUp(self):
        quiet = mock.patch("sys.stderr", io.StringIO())
        quiet.start()
        self.addCleanup(quiet.stop)
        srv = mcp_http.make_server({"/en/mcp": mcp.http_server}, port=0)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.port = srv.server_address[1]

    def test_session(self):
        res = post(self.port, 1, "initialize", {"protocolVersion": V}, "/en/mcp")["result"]
        self.assertEqual(res["serverInfo"]["name"], "yontu-english")
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("YONTU_ENGLISH_MCP_TOOLS", None)
            tools = post(self.port, 2, "tools/list", path="/en/mcp")["result"]["tools"]
        self.assertEqual(set(t["name"] for t in tools), set(mcp.HANDLERS))
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        res = post(self.port, 3, "tools/call", {"name": "lint_text", "arguments": {"text": TEXT}},
                   "/en/mcp")["result"]
        self.assertFalse(res["isError"])
        self.assertTrue(res["structuredContent"]["findings"])
        prompts = post(self.port, 4, "prompts/list", path="/en/mcp")["result"]["prompts"]
        self.assertEqual(set(p["name"] for p in prompts), {"humanize", "tighten"})

    def test_tool_env_default_lists_three(self):
        with mock.patch.dict(os.environ, {"YONTU_ENGLISH_MCP_TOOLS": "default"}):
            tools = post(self.port, 1, "tools/list", path="/en/mcp")["result"]["tools"]
        self.assertEqual(len(tools), 3)

    def test_stdio_server_keeps_its_default(self):
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("YONTU_ENGLISH_MCP_TOOLS", None)
            self.assertEqual(len(mcp.server().dispatch("tools/list", {})["tools"]), 3)
            self.assertEqual(len(mcp.server(full=True).dispatch("tools/list", {})["tools"]), 9)


class Cli(unittest.TestCase):
    def test_mcp_http_flag(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        env.pop("PYTHONPATH", None)
        p = subprocess.Popen([sys.executable, "-B", PKG, "mcp", "--http", "--port", "0"], cwd=ROOT, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            line = p.stderr.readline().decode("utf-8")
            port = int(re.search(r"port (\d+), paths /mcp", line).group(1))
            res = post(port, 1, "initialize", {"protocolVersion": V})["result"]
            self.assertEqual(res["serverInfo"]["name"], "yontu-english")
            # tools/call runs in a worker process, which must start from this entry point too
            res = post(port, 2, "tools/call", {"name": "lint_text", "arguments": {"text": TEXT}})["result"]
            self.assertTrue(res["structuredContent"]["findings"])
        finally:
            p.terminate()
            p.wait(10)
            p.stderr.close()
        self.assertEqual(p.returncode, 0)  # SIGTERM ends it cleanly


class Speed(unittest.TestCase):
    def test_adversarial_inputs_lint_fast(self):
        import time
        from yontu_english import engine
        for name, text in sorted(ADVERSARIAL.items()):
            t0 = time.monotonic()
            engine.lint(text, config={"enable": ["all"]})
            with self.subTest(name):
                self.assertLess(time.monotonic() - t0, 3.0)

    def test_long_word_fix_stats_compare_fast(self):
        import time
        from yontu_english import engine, fidelity_en, stats_en
        text = ADVERSARIAL["long word"]
        for fn in (engine.fix, stats_en.stats, lambda t: fidelity_en.compare(t, t[:-1] + "x")):
            t0 = time.monotonic()
            fn(text)
            self.assertLess(time.monotonic() - t0, 3.0)

    def test_mixed_runs_compare_fast(self):
        import time
        from yontu_english import fidelity_en
        for run in ("a1", "a_", "a.", "a-"):
            text = fit(run)
            t0 = time.monotonic()
            fidelity_en.compare(text, text[:-1] + "x")
            with self.subTest(run):
                self.assertLess(time.monotonic() - t0, 3.0)

    def test_mixed_quotes_is_linear(self):
        """Crafted text the hosted server accepts; before the fix it took minutes."""
        import time
        from types import SimpleNamespace
        from yontu_english import ozel_en
        for t in ("“a " * 5000 + '"b" “c”', '"' + "word " * 5000 + '"'):
            t0 = time.monotonic()
            list(ozel_en.mixed_quotes({}, SimpleNamespace(text=t)))
            self.assertLess(time.monotonic() - t0, 2.0)
        self.assertEqual(len(list(ozel_en.mixed_quotes({}, SimpleNamespace(text="“a " * 50 + '"b" “c”')))), 1)


if __name__ == "__main__":
    unittest.main()
