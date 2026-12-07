# Gemini CLI

## Extension (skill and MCP in one step)

The repository root is a Gemini CLI extension (`gemini-extension.json`).

```
gemini extensions install https://github.com/senrecep/yontu
```

Local checkout: `gemini extensions link /path/to/yontu`. The extension loads `skills/yontu` and starts the MCP server with `python3`, so nothing else needs to be on PATH.

The extension also contains the Claude Code `hooks/hooks.json`. Gemini CLI skips its `PostToolUse` and `Stop` entries as unknown event names. `SessionEnd` is a Gemini event name too, so that entry may load, but its arguments use `${CLAUDE_PLUGIN_ROOT}`, which Gemini CLI is not known to expand; this was not tested. The install prompt still says the extension has hooks.

## Skill only

```
scripts/install.sh --gemini --apply
```

Or `gemini skills install https://github.com/senrecep/yontu --path skills/yontu`.

## MCP only

Merge `settings.json` into `~/.gemini/settings.json` or `.gemini/settings.json`, or run `gemini mcp add -s user yontu yontu mcp`.

Gemini CLI starts no MCP server, user-level ones included, in a folder you have not trusted. `gemini mcp list` then shows the server as `Disabled`.

## yontu-english

The English package has no Gemini CLI extension. `gemini extensions install` takes a repository or a local path and reads `gemini-extension.json` at its root, with no option for a subfolder (checked with `gemini extensions install --help`, Gemini CLI 0.68.0, 2026-12-05), so the root extension stays Turkish only. Add the MCP server by hand: merge `settings.english.json` into the same settings file, or run `gemini mcp add -s user yontu-english yontu-english mcp`. Install the command with `pipx install yontu-english`. For the skill, use `scripts/install.sh --skill yontu-english --gemini --apply`. For the hooks, merge the `AfterTool` and `AfterAgent` events of `hooks.settings.english.json` into the same settings file. Its entries are named `yontu-english`, run `yontu-english hook`, report only English sentences and behave like yontu's hooks below. With the stock rules every chatbot phrase in a reply is advisory, so the English `AfterAgent` hook only reports, even with `YONTU_ENGLISH_STOP_MODE=block`.

## Hooks (opt-in)

Merge `hooks.settings.json` into the same settings file.

- `AfterTool` on `write_file|replace` returns `hookSpecificOutput.additionalContext`. Gemini appends it to the tool result inside `<hook_context>`.
- `AfterAgent` returns `systemMessage` by default, shown to you only. With `YONTU_STOP_MODE=block` it returns `decision: deny`, which makes Gemini send the reason as a new request. It stays quiet when `stop_hook_active` is true.
- Gemini fingerprints project hooks and asks before running a changed one.

## Status

- `settings.json`: `gemini mcp list` shows `yontu ... Connected` in a trusted folder.
- `settings.english.json` shape: `gemini mcp list` shows `yontu-english ... Connected` next to `yontu` (Gemini CLI 0.68.0, 2026-12-05, isolated `HOME`, with `python3 <checkout>/english/yontu-english/scripts/yontu_english` in place of `yontu-english`, since the package was not on PyPI then).
- Extension: `gemini extensions validate` passes, and `gemini mcp list` shows `yontu ... Connected` with the extension linked (Gemini CLI 0.58.0, 2026-11-06).
- Hook field names (`tool_input`, `prompt_response`, `stop_hook_active`, `hookSpecificOutput.additionalContext`, `decision: deny`) and tool names `write_file`, `replace`: read from the Gemini CLI 0.58.0 source. Not run in a live session.
