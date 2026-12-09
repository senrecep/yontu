"""Hosted MCP server: yontu on /mcp, yontu-english on /en/mcp, /healthz, one process.

Listens on 0.0.0.0:$PORT (default 8080). The other settings are the env variables in
deploy/mcp/README.md.
"""
import os
import sys

from yontu.mcp_http import serve_http, yontu_server
from yontu_english.mcp import http_server

if __name__ == "__main__":
    sys.exit(serve_http({"/mcp": yontu_server, "/en/mcp": http_server},
                        os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT") or 8080)))
