"""MCP over Streamable HTTP: stateless, JSON responses only, stdlib only.

    yontu mcp --http [--host 127.0.0.1] [--port 8080]

POST on an MCP path answers with application/json (no SSE stream). Notifications and client
responses get 202 with no body. GET, DELETE and the other methods on an MCP path get 405;
GET /healthz gets 200; every other path, /.well-known/* included, gets 404. The server never
answers 401: a 401 or an OAuth metadata document makes claude.ai start a sign-in flow.

Each POST gets a fresh Server, so one client's initialize never decides another client's
output. The protocol version comes from the MCP-Protocol-Version header (2025-03-26 when it is
absent), except on initialize, which negotiates as on stdio. A version outside PROTOCOLS
gets 400. JSON-RPC batches get 400 (removed from the spec in 2025-06-18).

Limits: Content-Length is required (411) and capped at MAX_BODY (413); each string argument
is capped at MAX_TEXT characters, and at MAX_RUN characters without whitespace; at most YONTU_HTTP_SLOTS requests (default 4) run at once
and the rest get 503. deep mode is off. A tools/call runs in a worker process; one that is not
done after YONTU_HTTP_DEADLINE seconds (default 20) gets a JSON-RPC error (-32001) and its worker
is killed, so it stops using CPU and frees its slot. The log holds the method, the tool name, the status
and the time taken; never text, arguments, headers or client addresses. A dropped connection
logs only the exception type. An object with no id that is not a well-formed notification
gets 400.

Origin: claude.ai's backend Origin is not documented, so the check is off by default and only
counts requests that carry an Origin. YONTU_HTTP_ORIGINS (comma-separated) turns on the check:
then an Origin outside the list gets 403.
"""
import json
import multiprocessing
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import mcp

MAX_BODY = 256 * 1024
DRAIN_MAX = 1024 * 1024  # bytes of an unread body dropped before close
DRAIN_TIME = 2.0  # seconds spent on that at most
MAX_TEXT = 50000
# a string this long with no whitespace is a data blob or minified code, not text to lint. The
# engines mask long runs, but a pattern that runs before that mask (the path mask on a.a.a.
# was quadratic once) and the prose-like runs it leaves open still see the whole run: keep
# this cap as the second guard for the hosted server
MAX_RUN = 1000
MAX_ITEMS = 200  # list arguments (enable, layers): rule ids and layer names
DEADLINE = 20.0  # seconds a tools/call may run (YONTU_HTTP_DEADLINE)
MAX_DEADLINE = 3600.0  # Connection.poll overflows on inf


def _deadline(value):
    """A deadline in seconds from YONTU_HTTP_DEADLINE or make_server: a number above 0 and at
    most MAX_DEADLINE, else ValueError, so a bad setting stops the server at start."""
    try:
        d = float(value)
    except (TypeError, ValueError):
        d = None
    if d is None or not 0 < d <= MAX_DEADLINE:
        raise ValueError("YONTU_HTTP_DEADLINE must be a number of seconds above 0 and at most "
                         "%g, not %r" % (MAX_DEADLINE, value))
    return d
START_WAIT = 60.0  # seconds a new worker process may take to start
SLOT_WAIT = 0.5  # seconds a request waits for a free slot before 503
DEFAULT_PROTOCOL = "2025-03-26"  # the spec's value when MCP-Protocol-Version is absent
HEALTH = "/healthz"
_METHODS = ("initialize", "ping", "tools/list", "tools/call", "prompts/list", "prompts/get")


def yontu_server():
    """yontu's Server for HTTP. A connector user cannot set YONTU_MCP_TOOLS, so all nine tools
    are listed unless it is set to something other than full. lint_text loses its deep
    argument: zeyrek is slow and not part of the hosted service."""
    full = os.environ.get("YONTU_MCP_TOOLS", "full").strip().lower() == "full"

    def tools(mode=None):
        out = mcp.tools(mode or ("full" if full else None))
        for t in out:
            if t["name"] == "lint_text":
                t["inputSchema"]["properties"].pop("deep", None)
        return out
    return mcp.Server(tools=tools)


def _guard(msg):
    """Error text for a tools/call or prompts/get the hosted server refuses, else None."""
    params = msg.get("params")
    args = params.get("arguments") if isinstance(params, dict) else None
    if not isinstance(args, dict):
        return None
    if msg.get("method") == "tools/call" and "deep" in args:
        return ("deep is not available on the HTTP server. Install yontu[deep] and run "
                "'yontu lint --deep' locally.")
    for key, value in sorted(args.items()):
        if isinstance(value, list):
            if len(value) > MAX_ITEMS or not all(isinstance(v, str) and len(v) <= MAX_RUN for v in value):
                return ("argument %s takes a list of at most %d short strings." % (key, MAX_ITEMS))
            continue
        if isinstance(value, str) and len(value) > MAX_TEXT:
            return ("argument %s has %d characters; the HTTP server takes at most %d. Split the "
                    "text into parts, or run yontu locally (pip install yontu) for longer texts."
                    % (key, len(value), MAX_TEXT))
        if isinstance(value, str) and max(map(len, value.split()), default=0) > MAX_RUN:
            return ("argument %s has a string of more than %d characters with no space (a data "
                    "blob or minified code?). Remove it, or run yontu locally." % (key, MAX_RUN))
    return None


def _worker(conn, routes):
    """Worker process: answer each (path, version, msg) read from conn until the pipe closes."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C stops the server, which kills its workers
    conn.send("ready")
    while True:
        try:
            path, version, msg = conn.recv()
        except EOFError:
            return
        srv = routes[path]()
        srv.quiet = True
        srv.protocol = version
        conn.send(srv.handle(msg))


class Workers(object):
    """Worker processes for tools/call, started when needed and kept for the next call; there
    are never more busy ones than slots. A call that runs past the deadline gets its worker
    killed: a thread cannot be stopped, and a lint left running would keep using CPU."""

    def __init__(self, routes, deadline):
        self.routes, self.deadline = routes, deadline
        self.idle, self.lock = [], threading.Lock()
        self.ctx = multiprocessing.get_context("spawn")  # never fork a threaded server

    def _start(self):
        here, there = self.ctx.Pipe()
        proc = self.ctx.Process(target=_worker, args=(there, self.routes), daemon=True)
        proc.start()
        there.close()
        try:
            if here.poll(START_WAIT) and here.recv() == "ready":
                return proc, here
        except (EOFError, OSError):
            pass
        self._kill((proc, here))
        raise EOFError("worker did not start")

    def call(self, path, version, msg):
        """The response to the tools/call msg, run in a worker process within the deadline."""
        with self.lock:
            w = self.idle.pop() if self.idle else None
        try:
            w = w or self._start()
            w[1].send((path, version, msg))
            if w[1].poll(self.deadline):
                resp = w[1].recv()
                with self.lock:
                    self.idle.append(w)
                return resp
            resp = mcp._error(msg.get("id"), -32001, "the call did not finish within %g seconds and "
                              "was stopped. Send a shorter text, or run yontu locally." % self.deadline)
        except Exception:  # a broken pipe or anything else: the worker is killed, never leaked
            resp = mcp._error(msg.get("id"), -32603, "internal error")
        if w:
            self._kill(w)
        return resp

    @staticmethod
    def _kill(w):
        w[0].kill()
        w[0].join()
        w[1].close()

    def close(self):
        with self.lock:
            idle, self.idle = self.idle, []
        for w in idle:
            self._kill(w)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "yontu"
    sys_version = ""
    timeout = 15  # socket read timeout against slow clients

    def log_message(self, *args):  # the default logs the client address and path
        pass

    def _send(self, code, body=None, headers=()):
        data = b"" if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        if self.close_connection:  # tell a pooling proxy not to reuse this socket
            self.send_header("Connection", "close")
        if data:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data and self.command != "HEAD":
            self.wfile.write(data)

    def _path(self):
        return urlsplit(self.path).path

    def _body_length(self):
        try:
            return max(0, int(self.headers.get("Content-Length", "0")))
        except ValueError:
            return 0

    def finish(self):
        if self.close_connection and getattr(self, "_unread", 0):
            self._linger(self._unread)
        super().finish()

    def _linger(self, n):
        """Drop part of an unread body before closing. Closing a socket with unread input
        sends a reset, and a client still sending its body then loses the reply (413, 404)."""
        try:
            self.wfile.flush()
            self.connection.shutdown(1)  # socket.SHUT_WR; the module stays free of socket imports
            end = time.monotonic() + DRAIN_TIME
            left = min(n, DRAIN_MAX)
            while left > 0:
                wait = end - time.monotonic()
                if wait <= 0:
                    break
                self.connection.settimeout(wait)
                chunk = self.connection.recv(min(65536, left))
                if not chunk:
                    break
                left -= len(chunk)
        except OSError:
            pass

    def _not_post(self):
        self._unread = self._body_length()
        if self.headers.get("Content-Length", "0") != "0" or self.headers.get("Transfer-Encoding"):
            self.close_connection = True  # the body is not read: it must not become the next request
        path = self._path()
        if path == HEALTH and self.command in ("GET", "HEAD"):
            return self._send(200, {"status": "ok"})
        if path in self.server.routes or path == HEALTH:
            return self._send(405, headers=[("Allow", "GET" if path == HEALTH else "POST")])
        return self._send(404)

    do_GET = do_HEAD = do_DELETE = do_PUT = do_PATCH = do_OPTIONS = _not_post

    def do_POST(self):
        t0 = time.monotonic()
        method, tool, status = "-", "-", self._post()
        if isinstance(status, tuple):
            status, method, tool = status
        if status != 404:
            sys.stderr.write("%s %s %d %dms\n" % (method, tool, status,
                                                  (time.monotonic() - t0) * 1000))
            sys.stderr.flush()

    def _post(self):
        """Answer one POST. Returns the status, or (status, method, tool) once known."""
        keep = self.close_connection
        self.close_connection = True  # until the body is read, an unread body ends the connection
        self._unread = self._body_length()
        factory = self.server.routes.get(self._path())
        if factory is None:
            code = 405 if self._path() == HEALTH else 404
            self._send(code, headers=[("Allow", "GET")] if code == 405 else ())
            return 404  # not logged
        origin = self.headers.get("Origin")
        if origin is not None:
            allowed = self.server.origins
            if allowed is not None and origin not in allowed:
                self._send(403, mcp._error(None, -32600, "origin not allowed"))
                return 403
            if allowed is None:
                self.server.count_origin()
        if self.headers.get("Transfer-Encoding"):
            self._send(411)
            return 411
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._send(411)
            return 411
        if n < 0:
            self._send(400, mcp._error(None, -32700, "parse error"))
            return 400
        if n > MAX_BODY:
            self._send(413, mcp._error(None, -32600, "request body over %d bytes" % MAX_BODY))
            return 413
        try:
            raw = self.rfile.read(n)
            self._unread = 0
            self.close_connection = keep
            msg = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError):  # RecursionError: deep nesting
            self._send(400, mcp._error(None, -32700, "parse error"))
            return 400
        if isinstance(msg, list):
            self._send(400, mcp._error(None, -32600, "batch requests are not supported"))
            return 400
        if not isinstance(msg, dict):
            self._send(400, mcp._error(None, -32600, "invalid request"))
            return 400
        if "id" not in msg and not (msg.get("jsonrpc") == "2.0" and isinstance(msg.get("method"), str)):
            self._send(400, mcp._error(None, -32600, "invalid request"))
            return 400
        method = msg.get("method") if msg.get("method") in _METHODS else "other"
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
        tool = params.get("name") if method == "tools/call" else "-"
        if method == "tools/call" and not (isinstance(tool, str) and tool in mcp.HANDLERS):
            tool = "other"  # client-controlled: only a known tool name reaches the log
        version = self.headers.get("MCP-Protocol-Version")
        if method != "initialize":
            version = version or DEFAULT_PROTOCOL
            if version not in mcp.PROTOCOLS:
                self._send(400, mcp._error(None, -32600, "unsupported MCP-Protocol-Version"))
                return 400, method, tool
        refused = _guard(msg) if "id" in msg else None
        if refused and method == "tools/call":
            self._send(200, {"jsonrpc": "2.0", "id": msg.get("id"), "result": {
                "content": [{"type": "text", "text": refused}], "isError": True}})
            return 200, method, tool
        if refused:
            self._send(200, mcp._error(msg.get("id"), -32602, refused))
            return 200, method, tool
        if not self.server.slots.acquire(timeout=SLOT_WAIT):
            self._send(503, headers=[("Retry-After", "1")])
            return 503, method, tool
        try:
            if method == "tools/call":
                resp = self.server.workers.call(self._path(), version, msg)
            else:
                srv = factory()
                srv.quiet = True
                if method != "initialize":
                    srv.protocol = version
                resp = srv.handle(msg)
        finally:
            self.server.slots.release()
        if resp is None:
            self._send(202)
            return 202, method, tool
        self._send(200, resp)
        return 200, method, tool


class HTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """The default prints the client address and a traceback; log the exception type only."""
        sys.stderr.write("connection error: %s\n" % sys.exc_info()[0].__name__)
        sys.stderr.flush()

    def server_close(self):
        super().server_close()
        self.workers.close()

    def count_origin(self):
        with self._lock:
            self.origin_count += 1
            n = self.origin_count
        if n == 1 or n % 100 == 0:
            sys.stderr.write("requests with an Origin header (not checked): %d\n" % n)


def make_server(routes, host="127.0.0.1", port=8080, slots=None, origins=None, deadline=None):
    """A bound server, not yet serving. routes maps a path such as /mcp to a function that
    returns a new mcp.Server; a module-level one, since tools/call runs it in a worker process.
    slots, origins and deadline default to YONTU_HTTP_SLOTS (4), YONTU_HTTP_ORIGINS (unset: no
    Origin check) and YONTU_HTTP_DEADLINE (20 seconds)."""
    srv = HTTPServer((host, port), Handler)
    srv.routes = dict(routes)
    srv.slots = threading.BoundedSemaphore(slots or int(os.environ.get("YONTU_HTTP_SLOTS") or 4))
    if origins is None:
        origins = [o.strip() for o in os.environ.get("YONTU_HTTP_ORIGINS", "").split(",") if o.strip()]
    srv.origins = frozenset(origins) or None
    if deadline is None:
        deadline = os.environ.get("YONTU_HTTP_DEADLINE") or DEADLINE
    srv.workers = Workers(srv.routes, _deadline(deadline))
    srv.origin_count = 0
    srv._lock = threading.Lock()
    return srv


def serve_http(routes, host="127.0.0.1", port=8080):
    """Serve routes ({path: server factory}) until SIGTERM or Ctrl-C."""
    srv = make_server(routes, host, port)
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))  # PID 1 in a container ignores it otherwise
    sys.stderr.write("MCP over HTTP, host %s port %d, paths %s\n" % (host, srv.server_address[1],
                                                           " ".join(sorted(srv.routes))))
    sys.stderr.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0
