# Claude Desktop

## MCP

Settings, Developer, Edit Config, then merge `claude_desktop_config.json`:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

Use absolute paths. The app does not read your shell PATH. If you installed with pipx, `command` can be the absolute path of `yontu` (for example `/Users/YOU/.local/bin/yontu`) with `args: ["mcp"]`. On Windows use `python` and a Windows path. Restart the app fully after editing.

Logs: `~/Library/Logs/Claude/mcp*.log`.

## Skill

Build the zip with `scripts/package-skill.sh` (it must contain `yontu/SKILL.md`) and upload it as described in [claude-ai](../claude-ai/) (Customize, then Skills). The frontmatter uses only spec fields, which the upload requires.

## yontu-english

For English text, copy the MCP entry above, rename the key to `yontu-english` and run `yontu-english mcp` in place of `yontu mcp` (`pipx install yontu-english`). See [yontu-english](../README.md#yontu-english). There is no English hook for this agent.

## Hooks

None.

## Status

Config shape from the MCP docs. The server itself is the same one verified in Claude Code. Not run in Claude Desktop.
