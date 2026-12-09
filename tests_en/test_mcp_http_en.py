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
            port = int(re.search(r":(\d+) /mcp", line).group(1))
            res = post(port, 1, "initialize", {"protocolVersion": V})["result"]
            self.assertEqual(res["serverInfo"]["name"], "yontu-english")
        finally:
            p.terminate()
            p.wait(10)
            p.stderr.close()
        self.assertEqual(p.returncode, 0)  # SIGTERM ends it cleanly


class Speed(unittest.TestCase):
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
