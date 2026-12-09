# yontu-english

<!-- mcp-name: io.github.senrecep/yontu-english -->

yontu-english checks English prose offline for chatbot residue, stock AI phrasing, style drift and wordy phrases. Each finding names its rule, its level and its evidence, and a fidelity gate checks that a rewrite keeps the numbers, dates, names, negation and modality of the original. It is the English sibling of [yontu](https://github.com/senrecep/yontu), which does the same for Turkish. Overview page: <https://senrecep.github.io/yontu/english/>. Standard library only, Python 3.9+, no network.

## Install

```
pipx install yontu-english
yontu-english lint README.md
yontu-english compare old.md new.md
```

`pip install yontu-english` works too. It pulls in yontu 0.16.0 or later, which holds the shared hook and MCP code.

In Claude Code, the plugin brings the skill, the MCP server, the post-edit and Stop hooks and the slash commands `/yontu-english:humanize` and `/yontu-english:lint`, and it does not need pip. It can sit next to the yontu or yontu-lite plugin:

```
/plugin install yontu-english --marketplace senrecep/yontu
```

On Claude Code before 2.1.275, run `/plugin marketplace add senrecep/yontu` first, then `/plugin install yontu-english@yontu`.

The plugin is the folder `plugins/yontu-english` of the repository. It carries its own copy of the yontu engine, so the same folder also works as a zip upload on claude.ai or in an organization's synced marketplace.

Other agents can use it four ways:

- MCP server on stdio: `uvx yontu-english mcp`. Tools: `lint_text`, `compare_texts`, `get_style_guide`; set `YONTU_ENGLISH_MCP_TOOLS=full` for all 9, adding `fix_text`, `text_stats`, `lang_report`, `explain_rule`, `list_profiles` and `get_profile`. Prompts: `humanize` and `tighten`, each with `text` and an optional `register` or `genre`.
- MCP server over HTTP: `yontu-english mcp --http --port 8080` serves Streamable HTTP on `/mcp` and lists all 9 tools, since a remote client cannot set the variable above (set it to `default` for three). Text sent to it leaves your machine. The image that serves yontu and yontu-english together is in `deploy/mcp/` in the repository; a hosted copy at `https://yontu.senrecep.com/en/mcp` is planned but not live yet.
- Hooks: `yontu-english hook --format claude --event post-edit` (or `--event stop` for the last reply) reads the agent's hook payload on stdin. `--format` also takes `codex`, `cursor`, `gemini`, `antigravity`, `copilot` and `hermes`. The plugin sets it up in Claude Code and Codex; for Cursor, Gemini CLI, Copilot and Antigravity (or Codex without the plugin), merge the `hooks*.english.json` file under `integrations/<agent>/` into their hook config by hand. By default it reports only chatbot residue such as `I hope this helps`; `YONTU_ENGLISH_HOOK_LEVEL=info` adds the other `ai` findings; `warning` adds only `ai` rules that `.yontu-english.json` raises to warning. Turn it off with `YONTU_ENGLISH_DISABLE=1` or a `.yontu-english-ignore` file; `YONTU_DISABLE=1` and `.yontu-ignore` turn off the yontu hooks too.
- Skill: the `SKILL.md` and `references/` in the [repository](https://github.com/senrecep/yontu/tree/main/english/yontu-english).

## Limits

Not an AI detector: a finding says a pattern is there, not who wrote the text. No grammar or spelling checks; use Harper or LanguageTool for those. Only English sentences are checked: Turkish and mixed sentences in the same file are left to yontu, and both tools take the language of each sentence from the same report.

## License

MIT
