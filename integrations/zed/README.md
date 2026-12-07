# Zed

## MCP

Merge `settings.json` into Zed's `settings.json` (`zed: open settings`). The key is `context_servers`.

## Skill

Zed reads `AGENTS.md` and `.rules` at the project root. The snippet in `../generic/AGENTS.md` works there. Skill folders (`.agents/skills`) are listed for Zed by the `skills` CLI, but Zed's own docs do not mention them: not tested yet.

## yontu-english

For English text, copy the MCP entry above, rename the key to `yontu-english` and run `yontu-english mcp` in place of `yontu mcp` (`pipx install yontu-english`). See [yontu-english](../README.md#yontu-english). There is no English hook for this agent.

## Hooks

None.

## Status

MCP shape from Zed's MCP docs. Not run.
