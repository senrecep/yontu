"""MCP over HTTP (yontu.mcp_http): a real server on an ephemeral port, driven with urllib."""
import http.client
import io
import json
import multiprocessing
import os
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

from ortak import ROOT  # noqa: F401  (puts the package on sys.path)
from yontu import mcp, mcp_http

TEXT = "Herkes birşey söyledi ama kimse dinlemedi, bu yüzden toplantı uzadı."
V = "2025-11-25"
N = 50000


def fit(s):
    return (s * (N // len(s) + 1))[:N]


# 50,000 characters each; before the fix, lint took from seconds to minutes on most of them
ADVERSARIAL = {
    "long word": fit("abcçdefgğhıijklmnoöprsştuüvyz"),
    "apostrophe every 7": fit("kitapl'"),
    "punctuation, no space": fit("ali,veli.ayşe;fatma:can!ece?"),
    "common words": fit("ve bu bir de ile çok daha "),
    "short sentences": fit("Ali geldi. Bu iyi. "),
    "combining marks": fit("e\u0301i\u0307o\u0308"),
    "crlf": fit("Bu bir satır.\r\n"),
    "newlines": "\n" * N,
    "space newline": fit(" \n"),
    "paragraphs": fit("a\n\n"),
    "list": fit("- a\n"),
    "tdk fixes": fit("Herşey birşey. "),
    "99-letter words": fit("ğ" * 99 + " "),
    "english in turkish": fit("Bu iyi.\n\nThis is fine and it works.\n\n"),
    "dots, no space": fit("a."),
    "hyphens, no space": fit("a-"),
    "numbers, no space": fit("1."),
    "braces": fit("{a}"),
    "density hits on one line": fit("olarak "),
    "last-paragraph rule": fit("sonuç olarak ")[:-3] + "\n\nx",
}


def spin(args):
    while True:
        pass


def spinning_server():
    """lint_text never returns (module level: a worker process imports it)."""
    return mcp.Server(handlers=dict(mcp.HANDLERS, lint_text=spin))


def start(test, routes=None, **kw):
    """Serve on 127.0.0.1:0 in a thread; stopped when the test ends. Its log goes to a buffer."""
    quiet = mock.patch("sys.stderr", io.StringIO())
    quiet.start()
    test.addCleanup(quiet.stop)
    srv = mcp_http.make_server(routes or {"/mcp": mcp_http.yontu_server}, port=0, **kw)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def stop():
        srv.shutdown()
        srv.server_close()
        t.join(5)
    test.addCleanup(stop)
    return srv


def send(srv, method, path, body=None, headers=None):
    """(status, headers, parsed JSON or raw bytes)."""
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path),
                                 data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, hdrs, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        status, hdrs, raw = exc.code, exc.headers, exc.read()
    try:
        return status, hdrs, json.loads(raw.decode("utf-8")) if raw else raw
    except ValueError:
        return status, hdrs, raw


def rpc(srv, mid, method, params=None, version=V, path="/mcp", headers=None):
    msg = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    h = {"Content-Type": "application/json"}
    if version:
        h["MCP-Protocol-Version"] = version
    h.update(headers or {})
    return send(srv, "POST", path, msg, h)


class Rotalar(unittest.TestCase):
    def setUp(self):
        self.srv = start(self)

    def test_initialize_negotiates_and_ignores_the_version_header(self):
        st, h, body = rpc(self.srv, 1, "initialize", {"protocolVersion": "2025-06-18"},
                          version="2099-01-01")
        self.assertEqual(st, 200)
        self.assertEqual(h["Content-Type"], "application/json")
        self.assertEqual(body["result"]["protocolVersion"], "2025-06-18")
        self.assertNotIn("Mcp-Session-Id", h)
        st, _, body = rpc(self.srv, 2, "initialize", {"protocolVersion": "2099-01-01"})
        self.assertEqual(body["result"]["protocolVersion"], mcp.PROTOCOLS[0])

    def test_tools_list_has_all_nine_without_deep(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("YONTU_MCP_TOOLS", None)
            st, _, body = rpc(self.srv, 1, "tools/list")
        self.assertEqual(st, 200)
        tools = body["result"]["tools"]
        self.assertEqual(len(tools), 9)
        self.assertEqual(set(t["name"] for t in tools), set(mcp.HANDLERS))
        for t in tools:
            self.assertTrue(t["annotations"]["readOnlyHint"], t["name"])
            self.assertEqual(t["annotations"]["title"], t["title"])
        lint = next(t for t in tools if t["name"] == "lint_text")
        self.assertNotIn("deep", lint["inputSchema"]["properties"])

    def test_tools_env_default_lists_three(self):
        with mock.patch.dict(os.environ, {"YONTU_MCP_TOOLS": "default"}):
            _, _, body = rpc(self.srv, 1, "tools/list")
        self.assertEqual(len(body["result"]["tools"]), 3)

    def test_lint_text(self):
        st, _, body = rpc(self.srv, 1, "tools/call", {"name": "lint_text", "arguments": {"text": TEXT}})
        self.assertEqual(st, 200)
        res = body["result"]
        self.assertFalse(res["isError"])
        self.assertIn("BK-01", json.dumps(res["structuredContent"]["findings"]))

    def test_version_from_the_header(self):
        call = {"name": "compare_texts", "arguments": {"old": "a", "new": "a"}}
        _, _, body = rpc(self.srv, 1, "tools/call", call, version=None)  # 2025-03-26
        self.assertNotIn("structuredContent", body["result"])
        _, _, body = rpc(self.srv, 2, "tools/call", call, version="2025-06-18")
        self.assertIn("structuredContent", body["result"])
        st, _, body = rpc(self.srv, 3, "tools/call", call, version="2026-07-28")
        self.assertEqual(st, 400)
        self.assertEqual(body["error"]["code"], -32600)

    def test_notification_and_client_response_get_202(self):
        h = {"Content-Type": "application/json", "MCP-Protocol-Version": V}
        for msg in ({"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {"jsonrpc": "2.0", "id": 7, "result": {}}):
            st, _, body = send(self.srv, "POST", "/mcp", msg, h)
            self.assertEqual((st, body), (202, b""))

    def test_malformed_object_without_id_400(self):
        h = {"Content-Type": "application/json", "MCP-Protocol-Version": V}
        for msg in ({"foo": 1}, {"jsonrpc": "1.0", "method": "x"}, {"jsonrpc": "2.0", "method": 3}):
            st, _, body = send(self.srv, "POST", "/mcp", msg, h)
            self.assertEqual((st, body["error"]["code"]), (400, -32600), msg)

    def test_unread_body_ends_the_connection(self):
        """A body the server does not read must not run as a second request on the connection."""
        import socket
        smuggled = b"GET /healthz HTTP/1.1\r\nHost: x\r\n\r\n"
        for method, path in (("POST", "/nope"), ("POST", "/.well-known/oauth-protected-resource"),
                             ("POST", "/healthz"), ("GET", "/mcp"), ("DELETE", "/mcp")):
            with socket.create_connection(("127.0.0.1", self.srv.server_address[1]), timeout=10) as c:
                c.sendall(b"%s %s HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n%s"
                          % (method.encode(), path.encode(), len(smuggled), smuggled))
                got = b""
                while True:
                    chunk = c.recv(65536)
                    if not chunk:
                        break
                    got += chunk
            self.assertEqual(got.count(b"HTTP/1.1 "), 1, (method, path, got))
            self.assertIn(b"Connection: close", got)

    def test_get_delete_and_others_405(self):
        for m in ("GET", "DELETE", "PUT", "OPTIONS"):
            st, h, _ = send(self.srv, m, "/mcp")
            self.assertEqual(st, 405, m)
            self.assertEqual(h["Allow"], "POST")
        self.assertEqual(send(self.srv, "GET", "/mcp?x=1")[0], 405)

    def test_unknown_paths_404_never_401(self):
        for path in ("/", "/sse", "/mcp/", "/.well-known/oauth-protected-resource",
                     "/.well-known/oauth-protected-resource/mcp",
                     "/.well-known/oauth-authorization-server", "/register", "/authorize"):
            for m in ("GET", "POST"):
                st = send(self.srv, m, path, b"{}" if m == "POST" else None)[0]
                self.assertEqual(st, 404, (m, path))

    def test_healthz(self):
        st, _, body = send(self.srv, "GET", "/healthz")
        self.assertEqual((st, body), (200, {"status": "ok"}))
        self.assertEqual(send(self.srv, "POST", "/healthz", b"{}")[0], 405)

    def test_batch_and_bad_json_400(self):
        h = {"MCP-Protocol-Version": V}
        st, _, body = send(self.srv, "POST", "/mcp", [{"jsonrpc": "2.0", "id": 1, "method": "ping"}], h)
        self.assertEqual((st, body["error"]["code"]), (400, -32600))
        st, _, body = send(self.srv, "POST", "/mcp", b"{nope", h)
        self.assertEqual((st, body["error"]["code"]), (400, -32700))
        st, _, body = send(self.srv, "POST", "/mcp", b"3", h)
        self.assertEqual(st, 400)
        # Python 3.12 raises RecursionError on deep nesting; it must be a parse error, not a drop
        deep = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":' + b"[" * 60000 + b"]" * 60000 + b"}"
        st, _, body = send(self.srv, "POST", "/mcp", deep, h)
        self.assertIn(st, (200, 400))

    def test_errors_do_not_echo_long_input(self):
        _, _, body = rpc(self.srv, 1, "tools/call", {"name": "n" * 5000, "arguments": {}})
        self.assertLess(len(json.dumps(body)), 400)
        _, _, body = rpc(self.srv, 2, "m" * 5000)
        self.assertLess(len(json.dumps(body)), 400)

    def test_list_arguments_are_capped(self):
        _, _, body = rpc(self.srv, 1, "tools/call", {"name": "lint_text", "arguments": {
            "text": TEXT, "enable": ["x" * 120] * (mcp_http.MAX_ITEMS + 1)}})
        self.assertTrue(body["result"]["isError"])
        _, _, body = rpc(self.srv, 2, "tools/call", {"name": "lint_text", "arguments": {
            "text": TEXT, "enable": ["all"], "layers": ["tdk"]}})
        self.assertFalse(body["result"]["isError"])

    def test_body_limits(self):
        st, _, _ = send(self.srv, "POST", "/mcp", b"x" * (mcp_http.MAX_BODY + 1))
        self.assertEqual(st, 413)
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=10)
        self.addCleanup(conn.close)
        conn.putrequest("POST", "/mcp")
        conn.endheaders()
        self.assertEqual(conn.getresponse().status, 411)

    def test_oversized_body_still_gets_its_reply(self):
        # the client keeps sending after the server has answered; without the drain the
        # server's close resets the connection and the 413 is lost (seen on macOS)
        import socket
        body = b"x" * (mcp_http.MAX_BODY * 3)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.addCleanup(sock.close)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)  # keep most of the body unsent
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
        sock.settimeout(10)
        sock.connect(("127.0.0.1", self.srv.server_address[1]))
        sock.sendall(b"POST /mcp HTTP/1.1\r\nHost: t\r\nContent-Type: application/json\r\n"
                     b"Content-Length: %d\r\n\r\n" % len(body))
        sent = 0
        try:
            while sent < len(body):
                sent += sock.send(body[sent:sent + 65536])
        except OSError:
            pass
        reply = b""
        while True:
            try:
                chunk = sock.recv(65536)
            except ConnectionResetError:
                break
            if not chunk:
                break
            reply += chunk
        self.assertTrue(reply.startswith(b"HTTP/1.1 413"), reply[:60])

    def test_text_cap_is_a_tool_error(self):
        big = "a" * (mcp_http.MAX_TEXT + 1)
        st, _, body = rpc(self.srv, 1, "tools/call", {"name": "lint_text", "arguments": {"text": big}})
        self.assertEqual(st, 200)
        self.assertTrue(body["result"]["isError"])
        self.assertIn("50000", body["result"]["content"][0]["text"])
        st, _, body = rpc(self.srv, 2, "prompts/get", {"name": "yogunlastir", "arguments": {"text": big}})
        self.assertEqual(body["error"]["code"], -32602)
        ok = (TEXT + " ") * (mcp_http.MAX_TEXT // (len(TEXT) + 1))
        _, _, body = rpc(self.srv, 3, "tools/call", {"name": "lang_report", "arguments": {"text": ok}})
        self.assertFalse(body["result"]["isError"])
        run = "x" * (mcp_http.MAX_RUN + 1)
        _, _, body = rpc(self.srv, 4, "tools/call", {"name": "lint_text", "arguments": {"text": run}})
        self.assertTrue(body["result"]["isError"])
        self.assertIn("no space", body["result"]["content"][0]["text"])

    def test_deep_is_refused(self):
        _, _, body = rpc(self.srv, 1, "tools/call",
                         {"name": "lint_text", "arguments": {"text": TEXT, "deep": True}})
        self.assertTrue(body["result"]["isError"])
        self.assertIn("yontu[deep]", body["result"]["content"][0]["text"])
        _, _, body = rpc(self.srv, 2, "tools/call",
                         {"name": "lint_text", "arguments": {"text": TEXT, "deep": False}})
        self.assertIn("yontu[deep]", body["result"]["content"][0]["text"])

    def test_origin_is_counted_not_refused_by_default(self):
        st, _, _ = rpc(self.srv, 1, "ping", headers={"Origin": "https://example.com"})
        self.assertEqual(st, 200)
        self.assertEqual(self.srv.origin_count, 1)

    def test_log_has_no_text(self):
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            rpc(self.srv, 1, "tools/call", {"name": "lint_text", "arguments": {"text": TEXT}},
                headers={"Origin": "https://example.com"})
            rpc(self.srv, 2, "tools/call", {"name": "Herkes birşey", "arguments": {}})
            # the server thread logs after the reply is sent, so wait for its line
            end = time.monotonic() + 5
            while "tools/call other 200" not in err.getvalue() and time.monotonic() < end:
                time.sleep(0.01)
        log = err.getvalue()
        self.assertIn("tools/call lint_text 200", log)
        self.assertIn("tools/call other 200", log)
        for leak in ("Herkes", "birşey", "127.0.0.1", "example.com"):
            self.assertNotIn(leak, log)

    def test_errors_log_no_text_or_address(self):
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            with mock.patch.object(mcp.Server, "dispatch", side_effect=ValueError("Herkes birşey")):
                _, _, body = rpc(self.srv, 1, "ping")
            try:
                raise ConnectionResetError("peer 127.0.0.1")
            except ConnectionResetError:
                self.srv.handle_error(None, ("127.0.0.1", 5555))
        self.assertEqual(body["error"]["code"], -32603)
        log = err.getvalue()
        self.assertIn("ping failed: ValueError", log)
        self.assertIn("connection error: ConnectionResetError", log)
        for leak in ("Herkes", "127.0.0.1", "Traceback"):
            self.assertNotIn(leak, log)

    def test_parallel_calls_match(self):
        texts = [TEXT, "Bu bir deneme metnidir.", "Herkes birşey söyledi.", TEXT]
        want = [rpc(self.srv, i, "tools/call", {"name": "lint_text", "arguments": {"text": t}})[2]
                for i, t in enumerate(texts)]
        got = [None] * len(texts)

        def run(i):
            got[i] = rpc(self.srv, i, "tools/call", {"name": "lint_text", "arguments": {"text": texts[i]}})[2]
        threads = [threading.Thread(target=run, args=(i,)) for i in range(len(texts))]
        for t in threads:
            t.start()
        for t in threads:
            t.join(60)
        self.assertEqual(got, want)


class Sinirlar(unittest.TestCase):
    def test_busy_server_503(self):
        srv = start(self, slots=1)
        srv.slots.acquire()
        try:
            st, h, _ = rpc(srv, 1, "ping")
        finally:
            srv.slots.release()
        self.assertEqual(st, 503)
        self.assertEqual(h["Retry-After"], "1")
        self.assertEqual(rpc(srv, 2, "ping")[0], 200)

    def test_origin_allowlist_403(self):
        srv = start(self, origins=["https://claude.ai"])
        self.assertEqual(rpc(srv, 1, "ping", headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(rpc(srv, 2, "ping", headers={"Origin": "https://claude.ai"})[0], 200)
        self.assertEqual(rpc(srv, 3, "ping")[0], 200)

    def test_two_routes(self):
        info = {"name": "other", "title": "other", "version": "1", "instructions": ""}
        srv = start(self, {"/mcp": mcp_http.yontu_server,
                           "/en/mcp": lambda: mcp.Server({}, lambda mode=None: [], [], info)})
        _, _, body = rpc(srv, 1, "initialize", {"protocolVersion": V}, path="/en/mcp")
        self.assertEqual(body["result"]["serverInfo"]["name"], "other")
        _, _, body = rpc(srv, 1, "initialize", {"protocolVersion": V})
        self.assertEqual(body["result"]["serverInfo"]["name"], "yontu")


class Sure(unittest.TestCase):
    def test_bad_deadline_stops_the_server_at_start(self):
        for bad in ("abc", "0", "-1", "inf", "nan", "1e9"):
            with self.subTest(bad), self.assertRaises(ValueError):
                mcp_http._deadline(bad)
        self.assertEqual(mcp_http._deadline("2.5"), 2.5)

    def test_deadline_kills_the_worker_and_frees_the_slot(self):
        srv = start(self, {"/mcp": spinning_server}, slots=1, deadline=1)
        t0 = time.monotonic()
        st, _, body = rpc(srv, 1, "tools/call", {"name": "lint_text", "arguments": {"text": TEXT}})
        self.assertEqual(st, 200)
        self.assertEqual(body["error"]["code"], -32001)
        self.assertLess(time.monotonic() - t0, 10)
        self.assertEqual(multiprocessing.active_children(), [])  # killed: no CPU left burning
        _, _, body = rpc(srv, 2, "tools/call", {"name": "fix_text", "arguments": {"text": TEXT}})
        self.assertIn("bir şey", body["result"]["content"][0]["text"])  # the one slot is free

    def test_worker_is_kept_and_closed(self):
        srv = start(self)
        for i in range(2):
            self.assertIn("result", rpc(srv, i, "tools/call", {"name": "lint_text",
                                                               "arguments": {"text": TEXT}})[2])
        self.assertEqual(len(srv.workers.idle), 1)
        proc = srv.workers.idle[0][0]
        srv.workers.close()
        self.assertFalse(proc.is_alive())


class Hiz(unittest.TestCase):
    """Crafted text the hosted server accepts: each case took seconds or minutes before."""

    def test_adversarial_inputs_lint_fast(self):
        from yontu import engine
        for name, text in sorted(ADVERSARIAL.items()):
            t0 = time.monotonic()
            engine.lint(text, config={"enable": ["all"]})
            with self.subTest(name):
                self.assertLess(time.monotonic() - t0, 3.0)

    def test_long_word_fix_stats_compare_fast(self):
        from yontu import engine, fidelity, metrics
        text = ADVERSARIAL["long word"]
        for fn in (engine.fix, metrics.stats, lambda t: fidelity.compare(t, t[:-1] + "x")):
            t0 = time.monotonic()
            fn(text)
            self.assertLess(time.monotonic() - t0, 3.0)

    def test_mixed_runs_compare_fast(self):
        from yontu import fidelity
        for run in ("a1", "a_", "a.", "a-"):
            text = fit(run)
            t0 = time.monotonic()
            fidelity.compare(text, text[:-1] + "x")
            with self.subTest(run):
                self.assertLess(time.monotonic() - t0, 3.0)

    def test_prose_run_without_spaces_is_not_masked(self):
        from yontu import engine, textutil
        text = "Liste:" + ",".join(["elma", "armut", "muz", "kiraz"] * 6) + ".\n"
        self.assertGreater(len(text), textutil.LONG_RUN)
        self.assertEqual(sum(f["id"] == "SP-02" for f in engine.lint(text)["findings"]), 23)  # as on 0.20.0
        self.assertTrue(all(textutil.build_mask("a{b:c;}" * 20)))  # minified code stays masked

    def test_mixed_quotes_is_linear(self):
        from types import SimpleNamespace
        from yontu import ozel
        for t in ("“a " * 5000 + '"b" “c”', '"' + "kelime " * 5000 + '"'):
            t0 = time.monotonic()
            list(ozel.mixed_quotes({}, SimpleNamespace(text=t)))
            self.assertLess(time.monotonic() - t0, 2.0)
        hit = list(ozel.mixed_quotes({}, SimpleNamespace(text="“a " * 50 + '"b" “c”')))
        self.assertEqual(len(hit), 1)

    def test_masking_is_linear(self):
        from yontu import textutil
        for t in ("<a " * 16000, "`a " * 16000, "{{ " * 16000, "a." * 25000, "a-" * 25000,
                  "{a}" * 16000, "{x/" * 16000, "{" * 50000):
            t0 = time.monotonic()
            textutil.build_mask(t)
            textutil.code_spans(t)
            self.assertLess(time.monotonic() - t0, 2.0, t[:3])
        t = "{{site.url}}/assets/a.png ve //cdn.example.com/x.js"
        self.assertEqual(textutil.apply_mask(t, textutil.build_mask(t)).split(),
                         ["ve"])  # a path after a template brace, a // path
        self.assertEqual(textutil.code_spans("```\n`a`\n```\n`b` `c`"),
                         [(0, 11), (12, 15), (16, 19)])


if __name__ == "__main__":
    unittest.main()
