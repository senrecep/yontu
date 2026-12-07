# Zed

## MCP

Merge `settings.json` into Zed's `settings.json` (`zed: open settings`). The key is `context_servers`.

## Skill

Zed reads `AGENTS.md` and `.rules` at the project root. The snippet in `../generic/AGENTS.md` works there. Skill folders (`.agents/skills`) are listed for Zed by the `skills` CLI, but Zed's own docs do not mention them: not tested yet.

## yontu-english

For English text, add a second MCP server entry next to the `yontu` one and name it `yontu-english`. Its command is the absolute path of `yontu-english` (`pipx install yontu-english`) with the argument `mcp`, or `python3` with `/path/to/yontu/english/yontu-english/scripts/yontu_english` and `mcp`. There is no English hook for this agent. See [yontu-english](../README.md#yontu-english).

## Hooks

None.

## Status

MCP shape from Zed's MCP docs. Not run.
