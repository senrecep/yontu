# Claude Code

The repository root is a Claude Code marketplace with three plugins, one folder each under `plugins/`: `yontu` (full), `yontu-lite` (skill only) and `yontu-english` (the English package, see below). Each folder is self-contained, so it can also be submitted to a plugin directory or uploaded as a zip.

```
/plugin marketplace add senrecep/yontu
/plugin install yontu@yontu
```

Local checkout: `claude --plugin-dir /path/to/yontu/plugins/yontu`.

The plugin gives you:

- the `yontu` skill
- the `yontu` MCP server (`plugins/yontu/.mcp.json`), tools appear as `mcp__plugin_yontu_yontu__<tool>`
- `/yontu:turkcelestir` and `/yontu:yontu-lint`
- three hooks (`plugins/yontu/hooks/hooks.json`): `PostToolUse` on `Write|Edit|MultiEdit`, `Stop`, and `SessionEnd`, which deletes the session's AI-E15 record

## Skill only

The marketplace also lists `yontu-lite`: the skill alone, no MCP server, no hooks, no commands. It costs about 185 tokens of always-on context, against about 210 for the full plugin before its MCP server is counted (`claude plugin details`, Claude Code 2.1.336).

```
/plugin install yontu-lite@yontu
```

Install `yontu` or `yontu-lite`, not both, or the skill is listed twice. `yontu-english` can sit next to either.

Without the plugin system, `scripts/install.sh --claude --apply` links `skills/yontu` to `~/.claude/skills/yontu`. No MCP, no hooks.

The two slash commands set `disable-model-invocation`, so their descriptions stay out of the model's skill listing. Run them by name.

The MCP server lists 3 tools by default. Claude Code shows the model only listed tools, so for the other 6, add `"env": {"YONTU_MCP_TOOLS": "full"}` to the server entry in a hand-written MCP config to list all 9. The plugin's own `.mcp.json` uses the default.

## yontu-english

The `yontu-english` plugin is `plugins/yontu-english/`, built from the English package in `english/yontu-english/`: the `yontu-english` skill, the `yontu-english` MCP server (`plugin:yontu-english:yontu-english` in `claude mcp list`), a `PostToolUse` hook on `Write|Edit|MultiEdit` and a `Stop` hook on the last reply. Its slash commands are `/yontu-english:humanize` and `/yontu-english:lint`.

```
/plugin install yontu-english@yontu
```

The plugin carries its own copy of the yontu engine, so an English plugin update can lag a yontu fix until the next English release. Removing the plugin with `/plugin uninstall yontu-english@yontu` and installing it again fetches the current `main`.

It does not need `pip install yontu`: the engine is in `skills/yontu-english/scripts/yontu` inside the plugin, as real files. The hooks report only chatbot residue (`EAI-09`) by default; `YONTU_ENGLISH_HOOK_LEVEL=info` widens them. The Stop hook lints the English sentences of the last reply and shows them as a `systemMessage`; `YONTU_ENGLISH_STOP_MODE=context|block` exists, but with the stock rules every chatbot phrase in a reply is advisory, so it still only reports. `YONTU_ENGLISH_DISABLE=1` or a `.yontu-english-ignore` file turns off these hooks alone, and `YONTU_DISABLE=1` or `.yontu-ignore` turns off both packages. The server lists 3 tools; `YONTU_ENGLISH_MCP_TOOLS=full` lists all 9.

## Hooks without the plugin

Add to `~/.claude/settings.json` or `.claude/settings.json`, with your own path:

```json
{
  "hooks": {
    "PostToolUse": [
      { "matcher": "Write|Edit|MultiEdit",
        "hooks": [{ "type": "command", "command": "python3",
                    "args": ["/path/to/yontu/skills/yontu/scripts/yontu", "hook", "--format", "claude", "--event", "post-edit"],
                    "timeout": 15 }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python3",
                    "args": ["/path/to/yontu/skills/yontu/scripts/yontu", "hook", "--format", "claude", "--event", "stop"],
                    "timeout": 15 }] }
    ],
    "SessionEnd": [
      { "hooks": [{ "type": "command", "command": "python3",
                    "args": ["/path/to/yontu/skills/yontu/scripts/yontu", "hook", "--format", "claude", "--event", "session-end"],
                    "timeout": 15 }] }
    ]
  }
}
```

## Stop modes

| `YONTU_STOP_MODE` | Output | Effect |
|---|---|---|
| `advisory` (default) | `systemMessage` | You see the findings. Claude does not |
| `context` | `systemMessage` plus `additionalContext` | Claude gets the findings and continues once |
| `block` | `decision: block` | Claude must continue and fix |

`context` and `block` act only on TDK errors or chatbot artifacts, and never when `stop_hook_active` is true.

## Verified

- `claude plugin validate . --strict` and `claude plugin validate plugins/<name> --strict --profile directory` pass for all three plugins (2026-12-09, Claude Code 2.1.339).
- All three plugins installed from a local marketplace in a clean config (2026-12-09, Claude Code 2.1.339). `claude plugin details` lists for `yontu` 3 skills (the skill and two commands), 3 hooks and 1 MCP server; for `yontu-lite` 1 skill; for `yontu-english` 3 skills, 2 hooks and 1 MCP server. The plugin cache holds no symlinks, and the cached `yontu_english` lints and answers MCP `initialize` with `python3 -I`.
- `yontu-lite` installed from a local marketplace in a clean config (2026-11-06, Claude Code 2.1.318). `claude plugin details` showed one skill, about 129 tokens always on and 1.6k on invoke.
- `claude --plugin-dir <copy> mcp list` shows `plugin:yontu:yontu ... Connected`.
- `tests/test_hook.py` runs the exact argv from `plugins/yontu/hooks/hooks.json` with sample payloads.
