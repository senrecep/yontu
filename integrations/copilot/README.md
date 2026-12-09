# GitHub Copilot (CLI, VS Code agent mode, cloud agent)

## Plugin

Copilot CLI reads this repository's `.claude-plugin/marketplace.json`:

```
copilot plugin marketplace add senrecep/yontu
copilot plugin install yontu@yontu
copilot plugin install yontu-english@yontu
```

Each plugin folder has a root `plugin.json` in the Agent Plugins 1.0 format, and Copilot reads that one before `.claude-plugin/plugin.json`. In that format it takes the skill from `skills/` and the MCP servers from `mcp.json`. Hooks and slash commands come only from the `com.github.copilot/` folder. Each plugin with hooks ships the `postToolUse` hook of `hooks.json` below there, as one `command` with `${PLUGIN_ROOT}` set in `env`, and a copy of its commands. No `agentStop` hook, for the reason under Hooks. These were not run in a Copilot session.

On 2026-12-09 (Copilot CLI 1.0.123, a local checkout in place of `senrecep/yontu`): both installs reported one skill, and `copilot mcp get yontu` and `copilot mcp get yontu-english` showed the servers from `mcp.json`. No Copilot session was started, so the servers were not started by Copilot.

VS Code: with `chat.plugins.enabled` on, add `"chat.plugins.marketplaces": ["senrecep/yontu"]` to the settings, or run `npx plugins add senrecep/yontu -t vscode`. VS Code's docs give the same Agent Plugins rule for hooks, and say VS Code fills in `${PLUGIN_ROOT}` in the hook command. Not tested.

## Skill

Copilot reads `.github/skills/`, `.claude/skills/` and `.agents/skills/` in the project, and `~/.copilot/skills/` and `~/.agents/skills/` globally.

```
scripts/install.sh --codex --apply    # links ~/.agents/skills/yontu
```

## MCP

- VS Code: copy `mcp.json` to `.vscode/mcp.json`. The key is `servers`, not `mcpServers`.
- Copilot CLI: merge `mcp-config.json` into `~/.copilot/mcp-config.json`.

## yontu-english

For English text, add a second MCP server entry next to the `yontu` one and name it `yontu-english`. Its command is the absolute path of `yontu-english` (`pipx install yontu-english`) with the argument `mcp`, or `python3` with `/path/to/yontu/english/yontu-english/scripts/yontu_english` and `mcp`. For the hook, merge the `postToolUse` entry of `hooks.english.json` into the same hook file as yontu's, or save it as `yontu-english.json` next to `yontu.json`. It runs `yontu-english hook` after a tool call and reports only English sentences. There is no English `agentStop` hook, for the reason given under Hooks. See [yontu-english](../README.md#yontu-english).

## Hooks

Copy `hooks.json` to `.github/hooks/yontu.json` (the cloud agent reads it from the default branch) or to `~/.copilot/hooks/yontu.json` for the CLI.

- `postToolUse` returns `{"additionalContext": ...}` with findings for an edited prose file. Copilot sends `toolArgs` as a JSON string, and yontu decodes it.
- The hook has no matcher, so it runs after every tool. yontu returns `{}` for read-only tools and for files that are not `.md`, `.mdx`, `.markdown` or `.txt`.
- No `agentStop` hook is shipped. Copilot's only stop output that reaches the model is `decision: block`, which forces another turn. With `YONTU_STOP_MODE=block`, `yontu hook --format copilot --event stop` returns it, and stays quiet when `stop_hook_active` is true. In the default advisory mode the stop hook only logs to stderr, and the model sees nothing.

## Status

- Hook file shape, event names, `toolArgs` as a string and `additionalContext`: from the GitHub docs. Not run.
- Copilot's edit tool names and the fields inside `.vscode/mcp.json` and `~/.copilot/mcp-config.json`: not tested yet.
