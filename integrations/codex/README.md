# Codex CLI

## Plugin (skill, hooks and MCP in one step)

Codex reads this repository's `.claude-plugin/marketplace.json`:

```
codex plugin marketplace add senrecep/yontu
codex plugin add yontu@yontu
codex plugin add yontu-english@yontu
```

Start a new session, then review the hooks in `/hooks`: Codex runs no plugin hook until you trust it, and asks again when a hook command changes. The plugin needs `python3` (3.9 or later) on PATH and nothing else; it does not use the `yontu` command or the files in this folder.

- Skill: `yontu` (or `yontu-english`). The slash commands of the Claude Code plugin do not show up in Codex.
- Hooks: `PostToolUse` (matcher `Write|Edit|MultiEdit`, which in Codex also matches `apply_patch`), `Stop`, and for `yontu` a `SessionEnd` hook with a 3 s timeout, the most Codex allows for that event. They run with `--format claude`, which prints the same fields as the `--format codex` of the `hooks.json` below, except under `YONTU_STOP_MODE=context`: that mode adds `additionalContext` to the Stop output, which Codex's Stop schema does not have, so keep it for Claude Code.
- MCP: the servers `yontu` and `yontu-english`, from the plugin's `mcp.json`.

`npx plugins add senrecep/yontu -t codex` also works. It installs all three plugins under its own marketplace name, `plugins-cli`, and rewrites `${CLAUDE_PLUGIN_ROOT}` to `${CODEX_PLUGIN_ROOT}`, which Codex does not set. Codex reads the hooks from `com.openai/hooks/hooks.json`, which names `${PLUGIN_ROOT}`, so the rewrite does not reach them.

## Skill

Codex reads `~/.agents/skills/` and `.agents/skills/` in the project.

```
scripts/install.sh --codex --apply
```

## MCP

Append `config.toml` to `~/.codex/config.toml`, or run:

```
codex mcp add yontu -- yontu mcp
```

Tools appear under the server name `yontu`.

## yontu-english

Append `config.english.toml` to the same file, or run `codex mcp add yontu-english -- yontu-english mcp`. The tools have the same names as yontu's (`lint_text`, `compare_texts`, `get_style_guide`) under the server name `yontu-english`. For the skill: `scripts/install.sh --skill yontu-english --codex --apply`. For the hooks, merge the `PostToolUse` and `Stop` events of `hooks.english.json` into the same `hooks.json` as yontu's. They run `yontu-english hook`, report only English sentences and behave like yontu's hooks below. With the stock rules every chatbot phrase in a reply is advisory, so the English Stop hook only reports, even with `YONTU_ENGLISH_STOP_MODE=block`.

## Hooks

Copy `hooks.json` to `~/.codex/hooks.json` (merge with an existing file) or to `<repo>/.codex/hooks.json` in a trusted project. Codex asks you to review each hook in `/hooks` before it runs, and again when the command changes.

- `PostToolUse` returns `hookSpecificOutput.additionalContext` with the findings for an edited `.md`, `.mdx`, `.markdown` or `.txt` file.
- `Stop` returns `systemMessage` only. The Stop output schema has no `additionalContext`. `YONTU_STOP_MODE=block` switches to `decision: block`.

## Status

- Plugin, on 2026-12-09 with Codex CLI 0.175.0 and a local checkout in place of `senrecep/yontu`: `codex plugin marketplace add` and `codex plugin add` worked for all three plugins. `codex app-server` listed the skill of each plugin (`skills/list`) and all five hooks with the plugin path filled in (`hooks/list`). `codex mcp list` showed both servers with the path filled in, and each answered `initialize`. Each hook command, run by hand with the environment Codex sets, exited 0. The same held after `npx plugins add -t codex` (1.3.10). No hook ran inside a Codex session.
- MCP config: parsed by `codex mcp list` with this file as the only config.
- `config.english.toml`: documented, not run (Codex was not installed on 2026-12-05).
- Output fields: checked against the JSON schemas embedded in Codex 0.142.0. `PostToolUse` allows `hookSpecificOutput.additionalContext`, Stop allows `decision`, `reason` and `systemMessage`. Input fields `last_assistant_message`, `stop_hook_active`, `tool_name`, `tool_input` come from the same schemas.
- Hook file layout: from the Codex docs. No hook has run in a Codex session.
- Edit tool name `apply_patch`: not tested yet. The matcher also lists `Write|Edit`, and the hook reads paths from `*** Update File:` lines in the patch.
- The top-level `"hooks"` key in a standalone `hooks.json`: not tested yet for the user-level file.
