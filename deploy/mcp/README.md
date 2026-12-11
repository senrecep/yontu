# Hosted MCP server

One container serves both MCP servers over Streamable HTTP:

| Path | Server |
|---|---|
| `/mcp` | yontu (Turkish) |
| `/en/mcp` | yontu-english |
| `/healthz` | `200` with `{"status": "ok"}` for the health check |

The public URLs are `https://yontu.senrecep.com/mcp` and `https://yontu.senrecep.com/en/mcp`, deployed with Dokploy on 2026-12-09. Both answered `initialize`, `tools/list` (9 tools) and `lint_text` over HTTPS that day. The same day both were added as custom connectors in a claude.ai organization: claude.ai detected No sign-in, and a chat called all nine Turkish tools and the English `lint_text` and `compare_texts`.

## Build and run

Build from the repository root. The image installs both packages from this checkout, not from PyPI, so it runs the code of the commit it was built from.

```
docker build -f deploy/mcp/Dockerfile -t yontu-mcp .
docker run --rm -p 8080:8080 yontu-mcp
```

The build needs BuildKit (the default builder since Docker 23): the Dockerfile uses `RUN --mount` and `Dockerfile.dockerignore`. The base image is `python:3.12-slim` pinned by digest; the server runs as `nobody` and the image has no compiler. pip fetches setuptools at build time to build the two wheels, and the runtime image installs them with `--no-index`.

Without Docker, from a checkout or a pip install:

```
yontu mcp --http --host 127.0.0.1 --port 8080           # yontu on /mcp
yontu-english mcp --http --host 127.0.0.1 --port 8080   # yontu-english on /mcp
python3 deploy/mcp/serve.py                             # both, as in the image
```

## Environment

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8080` | Port to listen on |
| `HOST` | `0.0.0.0` | Address to listen on (`serve.py` only) |
| `YONTU_HTTP_SLOTS` | `4` | Requests that run at once; a request that finds no free slot within 0.5 s gets `503` with `Retry-After: 1` |
| `YONTU_HTTP_DEADLINE` | `20` | Seconds a `tools/call` may run, above 0 and at most 3600 (another value stops the server at start). Each call runs in a worker process (one per busy slot, kept for the next call); a call still running at the deadline gets a JSON-RPC error `-32001` and its worker is killed, so it stops using CPU and frees its slot |
| `YONTU_HTTP_ORIGINS` | unset | Comma-separated Origin allowlist. Unset: no check, and the log counts the requests that carry an Origin. Set: an Origin outside the list gets `403` |
| `YONTU_MCP_TOOLS` | `full` | Over HTTP all nine yontu tools are listed. `default` lists three |
| `YONTU_ENGLISH_MCP_TOOLS` | `full` | The same for yontu-english |

## What the server does

It is stateless. Every POST gets a fresh server object, with no `Mcp-Session-Id`, and the answer is one `application/json` body, never an SSE stream. Notifications and client responses get `202` with no body. An object with no `id` that is not a well-formed notification gets `400`. A request to any other path or method is answered without reading its body, and that connection is then closed (`Connection: close`). GET, DELETE and the other methods on an MCP path get `405`. Every other path gets `404`, including every `/.well-known/*` path, and the server never answers `401`: either one can make claude.ai start an OAuth sign-in against a server that has none.

The protocol version comes from the `MCP-Protocol-Version` header, or `2025-03-26` when the header is missing; `initialize` negotiates as on stdio. Versions 2024-11-05 to 2025-11-25 are served. The 2026-07-28 version (no `initialize`, `server/discover`, `_meta` on every request) is not implemented: a request with that header gets `400`. The spec has clients that speak both versions fall back after a `4xx`; a client that speaks only 2026-07-28 cannot use this server. JSON-RPC batches get `400`.

Limits per request: a `Content-Length` header is required (`411`; Cloudflare turns a chunked body into one with a length, so only a direct caller sees it) and the body may be at most 256 KiB (`413`). A list argument (`enable`, `layers`) may hold at most 200 strings of at most 1,000 characters, and JSON nested too deeply for the parser gets `400`. Each string argument may be at most 50,000 characters, and may not hold a run of more than 1,000 characters with no whitespace (a data blob or minified code, not text to lint). Both come back as a tool error that says what to do. `deep` mode is off. The socket times out after 15 seconds without data.

Crafted input of 50,000 characters (one long word, thousands of short lines or blank lines, a finding every few characters) takes at most about 3 seconds per tool call in local tests, and time grows in step with the length. A request holds one slot for that time, and never for longer than `YONTU_HTTP_DEADLINE`. Cloudflare also limits each client address to 10 requests per 10 seconds, except claude.ai's (see Rate limits).

A 50,000-character Turkish text full of findings gave a `lint_text` result of about 300,000 characters with protocol 2025-06-18 or later, where the result is sent twice (as text and as `structuredContent`), and about 160,000 with 2025-03-26. claude.ai cuts tool results at about 150,000 characters, so long texts with many findings should be sent in parts.

## Logs and privacy

The server writes one line per POST to standard error: the method, the tool name (only a known one), the status and the time taken. A tool that fails in an unexpected way logs its exception type, and a connection that drops logs `connection error` with the exception type. It never logs text, arguments, headers, tracebacks or client addresses. The text a client sends still leaves the user's machine and passes through the reverse proxy (and Cloudflare, if its proxy is on), so those must not log request bodies: keep Traefik access logs off or without bodies, and do not turn on request body logging in Cloudflare. For text that must stay local, use the stdio server (`yontu mcp`).

## Dokploy

Create an application from this repository with build type `dockerfile`, Dockerfile path `deploy/mcp/Dockerfile` and the repository root as the build context. Point the domain `yontu.senrecep.com` at container port 8080 with HTTPS on port 443; claude.ai does not connect to a URL with another port. The image has a `HEALTHCHECK` on `/healthz`.

The server handles SIGTERM, so a redeploy stops it at once instead of waiting for the kill timeout.

## Cloudflare

`yontu.senrecep.com` goes through the Cloudflare proxy since 2026-12-11. Cloudflare ends TLS, so it sees the request text in transit; body logging is off. The setup, on the Free plan:

- An `A` record for `yontu.senrecep.com`, proxied. Claude's connectors use IPv4 only, and a name that resolves to a private or CGNAT address is refused.
- A configuration rule sets SSL to Full (strict) for this host only, so the other names in the zone keep their mode. The origin serves the full Let's Encrypt chain. A reset TLS handshake or a missing intermediate certificate has been reported to make claude.ai fall back to OAuth discovery.
- A custom rule skips Browser Integrity Check, the security level challenge, User Agent blocking, hotlink protection and zone lockdown for this host: an MCP client is not a browser and cannot pass a challenge.
- Bot Fight Mode is off. It cannot be skipped by a rule, and it can answer Anthropic's requests with `403`, so it must stay off for this zone.
- Traefik allows only Cloudflare's address ranges on this host (`ipAllowList`), so a request sent straight to the origin address gets `403` and cannot go around the rules above.
- Traefik also refuses a body over 300,000 bytes (`buffering`), before the server's own 256 KiB check.
- Do not redirect `/mcp` to another host.

## Rate limits

A Cloudflare rate limiting rule allows each client address 10 requests per 10 seconds on this host, then answers `429` for 10 seconds. Claude Code, editors and scripts that connect from the user's machine fall under it.

Every claude.ai connector call comes from Anthropic's outbound ranges, `160.79.104.0/21` and `153.61.208.0/20`, so a per-address limit would throttle all claude.ai users together. A custom rule lets those two ranges skip the rate limiting phase. The Free plan does not allow an address condition inside the rate limiting rule itself, which is why the exception sits in a custom rule. For claude.ai traffic the limit is the concurrency cap (`YONTU_HTTP_SLOTS`), the deadline and the size limits above.

The container is limited to 768 MiB of memory and 4 CPUs in Dokploy, one CPU per slot, so a busy server cannot starve the other applications on the host.

## Before announcing it

Add the URL as a custom connector in claude.ai with no sign-in and check three things. Does it connect without asking for OAuth? Reports in anthropics/claude-ai-mcp issue 457 describe connectors that forced OAuth on a server with no auth. Does a tool call work? And is an Origin header present (the log counts it)?
