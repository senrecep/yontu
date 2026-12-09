# Integrations

yontu ships three things. Each agent can use any subset.

| Part | What it is | How it gets installed |
|---|---|---|
| Skill | `skills/yontu/` (SKILL.md, references, offline linter); the English skill is `english/yontu-english/` | `scripts/install.sh` (`--skill yontu-english` for the English one), `npx skills add`, or a copy; for claude.ai, the zip from `scripts/package-skill.sh` (`--skill yontu-english` for the English one) |
| MCP server | `yontu mcp`, stdio, no dependencies | one config entry per agent, see below |
| Hooks | `yontu hook --format <agent> --event post-edit\|stop\|session-end` | Claude Code plugin, or a manual hook file |

Hooks come only with the Claude Code plugin or with a hook file you add yourself. `npx skills add` copies the skill, nothing else. `install.sh` writes only the skill folder; with `--profile standard` or `full` it also prints the hook and MCP config to merge by hand.

## Context cost

Pick the smallest setup that does the job. Token figures are estimates: the skill rows are Claude Code's `claude plugin details` figures, the MCP rows are characters / 3.6; [docs/CONTEXT.md](../docs/CONTEXT.md) has the full table.

| Profile | What loads | Always in context | Claude Code |
|---|---|---|---|
| lite | skill only; the skill runs the linter through the shell | about 185 tokens (skill description) | `/plugin install yontu-lite@yontu`, or `install.sh --profile lite` |
| standard | lite plus the hooks | same; hooks add nothing until they report | `install.sh --profile standard` |
| full | standard plus the MCP server (3 tools) | about 210 plus 100 for the MCP instructions, and up to 823 for tool schemas if the agent loads them upfront | `/plugin install yontu@yontu` |

The MCP server lists `lint_text`, `compare_texts` and `get_style_guide`. Set `YONTU_MCP_TOOLS=full` in its env to list all 9 tools (about 1,840 tokens of schemas). The server still answers the other 6 when called, but most clients show the model only listed tools, so set the variable if you need `fix_text`, `text_stats`, `explain_rule`, `list_profiles`, `get_profile` or `lang_report`.

## The `yontu` command

The configs here call `yontu`. Make it available in one of these ways:

- `pipx install yontu` (or `pip install --user yontu`). Puts `yontu` on PATH.
- No install: replace `yontu` with `python3 /path/to/yontu/skills/yontu/scripts/yontu`. In JSON configs that means `"command": "python3"` and the script path as the first argument.

GUI apps (Claude Desktop, some IDEs) often do not see your shell PATH. Use absolute paths there.

## yontu-english

The English package `yontu-english` installs the same way, with its own names. It can sit next to yontu: each package lints only its own language.

- Command: `yontu-english mcp` (`pipx install yontu-english`), or without an install `python3 /path/to/yontu/english/yontu-english/scripts/yontu_english mcp`. That folder holds a `scripts/yontu` link to `skills/yontu/scripts/yontu`, so no `yontu` install is needed either. On a clone made without symlinks (`core.symlinks=false`, the Windows default) `scripts/yontu` is a plain text file: a repository checkout then falls back to `skills/yontu/scripts`, but a copied skill needs `pip install yontu` (the plugin in `plugins/yontu-english` carries its own copy).
- Server name `yontu-english`. It lists `lint_text`, `compare_texts` and `get_style_guide`, the same names as yontu, so the agent must keep tools apart by server; `YONTU_ENGLISH_MCP_TOOLS=full` lists all 9. It also serves the prompts `humanize` and `tighten`.
- Files: `codex/config.english.toml`, `gemini-cli/settings.english.json`, `opencode/opencode.english.json`. For any other agent, copy its yontu MCP entry, rename the key to `yontu-english` and run `yontu-english mcp` in place of `yontu mcp`.
- Hooks: the `yontu-english` plugin runs a post-edit and a Stop hook in Claude Code. For other agents, merge these events into the agent's hook config next to yontu's: `codex/hooks.english.json` (post-edit, Stop), `gemini-cli/hooks.settings.english.json` (post-edit, AfterAgent), `cursor/hooks.english.json` and `copilot/hooks.english.json` (post-edit only), `antigravity/hooks.english.json` (Stop only, disabled). Hermes, OpenCode, Windsurf, Cline, Zed and Claude Desktop have no English hook.
- Skill: `scripts/install.sh --skill yontu-english` or `npx skills add https://github.com/senrecep/yontu/tree/main/english/yontu-english` (a local clone path to that folder was tested; the GitHub URL form was not). Before the `.well-known/agent-skills/yontu-english` link existed, `npx skills add senrecep/yontu` offered only the yontu skill; what it offers now is not tested.

## Status per agent

| Agent | Skill | MCP | Hooks | yontu-english | Folder |
|---|---|---|---|---|---|
| Claude Code | verified | verified | verified (plugin) | verified (plugin, local marketplace) | [claude-code](claude-code/) |
| Codex CLI | documented | config parsed by `codex mcp list` | output checked against the 0.142.0 schemas, not run in a session | documented (`config.english.toml`, `hooks.english.json`) | [codex](codex/) |
| Cursor | documented | documented | `postToolUse` documented, tool names not tested yet | MCP generic snippet; `hooks.english.json` documented | [cursor](cursor/) |
| Gemini CLI | verified (extension) | verified (`gemini mcp list`) | fields read from the 0.58.0 source, not run in a session | MCP verified (`gemini mcp list`), no extension; `hooks.settings.english.json` documented | [gemini-cli](gemini-cli/) |
| Antigravity | documented | documented | Stop only, from the reference in `agy`, not run | MCP generic snippet; `hooks.english.json` documented, not run | [antigravity](antigravity/) |
| Hermes | documented | documented | none (no feedback hook) | generic snippet | [hermes](hermes/) |
| OpenCode | documented | verified (`opencode mcp list`) | none | documented (`opencode.english.json`) | [opencode](opencode/) |
| Windsurf | documented | path not tested yet | none | generic snippet | [windsurf](windsurf/) |
| GitHub Copilot | documented | standard VS Code shape | `postToolUse` documented, not tested | MCP generic snippet; `hooks.english.json` documented | [copilot](copilot/) |
| Cline | documented | documented | none | generic snippet | [cline](cline/) |
| Zed | not tested yet | documented | none | generic snippet | [zed](zed/) |
| claude.ai web and mobile | zip upload, code execution needed; mobile not tested yet | remote connector planned, not live | none | zip upload, not tested yet | [claude-ai](claude-ai/) |
| Claude Desktop | zip upload | documented | none | zip upload, not tested yet | [claude-desktop](claude-desktop/) |
| Any other agent | `AGENTS.md` snippet | any stdio MCP client | none | generic snippet | [generic](generic/) |

"verified" means run against the installed tool on 2026-11-06 (Claude Code, Codex 0.142.0, Gemini CLI 0.58.0, OpenCode); for the yontu-english column, on 2026-12-05 (Claude Code 2.1.336, Gemini CLI 0.68.0). "generic snippet" means the rule above. "documented" means taken from the agent's docs, not run. The protocol side of the MCP server is covered by `tests/test_mcp.py`, and every hook format by `tests/test_hook.py`.

## Hook behavior

- `post-edit` reads the edited `.md`, `.mdx`, `.markdown` or `.txt` file from disk and reports at most 3000 characters.
- `stop` lints the last assistant reply with the `sohbet` register.
- Both report findings only in the Turkish and mixed sentences of the text (the linter's own sentence languages; code is masked first). English and unknown sentences are left out. Text that is Turkish as a whole, also when typed without Turkish letters, is linted in full. In other text only the sentences with Turkish evidence are reported: a word with ğ, ı or ş, a Turkish suffix after an apostrophe, or more Turkish words than English ones, where all-caps words such as API or MIT do not count. Text with no such sentence is skipped. One `post-edit` call reads at most 512 KB across all the files it names.
- By default only TDK `error` findings and clear chatbot artifacts (`AI-E6`, `AI-E7`, `AI-E8`) are reported. `YONTU_HOOK_LEVEL=warning` or `info` widens this.
- With `YONTU_HOOK_LEVEL=info`, `stop` also keeps a per-session record of each Turkish reply's opening and closing shape (the first words of the first and last sentence, numbers and names masked) and reports `AI-E15` when one shape is in at least 3 of the last 5 replies. The record holds shapes and a short hash, never reply text, and only the last 10 replies. It is a file named by a hash of the session id in `yontu-oturum-<uid>` under the system temp folder, never in the project. The Claude Code `SessionEnd` hook (`--event session-end`) deletes it; on other agents, and after a crash, each write deletes records older than 24 hours. A payload without a session id is not recorded. `{"rules": {"AI-E15": "off"}}` in `.yontu.json` turns it off.
- Stop is advisory by default. `YONTU_STOP_MODE=context` (Claude Code) feeds the findings back to the model, `YONTU_STOP_MODE=block` asks the agent to continue. Neither acts when the agent is already continuing from a stop hook.
- Off switch: `YONTU_DISABLE=1`, or a `.yontu-ignore` file in the project or any parent directory.
- Any internal error prints `{}` and exits 0, so a hook never breaks the agent.
