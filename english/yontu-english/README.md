# yontu-english

<!-- mcp-name: io.github.senrecep/yontu-english -->

yontu-english checks English prose offline for chatbot residue, stock AI phrasing, style drift and wordy phrases. Each finding names its rule, its level and its evidence, and a fidelity gate checks that a rewrite keeps the numbers, dates, names, negation and modality of the original. It is the English sibling of [yontu](https://github.com/senrecep/yontu), which does the same for Turkish. Overview page: <https://senrecep.github.io/yontu/english/>. Standard library only, Python 3.9+, no network.

## Install

```
pipx install yontu-english
yontu-english lint README.md
yontu-english compare old.md new.md
```

`pip install yontu-english` works too. It pulls in yontu 0.16.0 or later, which holds the shared hook and MCP code. Every route, by provider and surface: <https://senrecep.github.io/yontu/install/>.

In Claude Code, the plugin brings the skill, the MCP server, the post-edit and Stop hooks and the slash commands `/yontu-english:humanize` and `/yontu-english:lint`, and it does not need pip. It can sit next to the yontu or yontu-lite plugin:

```
/plugin install yontu-english --marketplace senrecep/yontu
```

On Claude Code before 2.1.275, run `/plugin marketplace add senrecep/yontu` first, then `/plugin install yontu-english@yontu`.

The plugin is the folder `plugins/yontu-english` of the repository. It carries its own copy of the yontu engine, so the same folder also works as a zip upload on claude.ai or in an organization's synced marketplace. Each [yontu-english release](https://github.com/senrecep/yontu/releases) attaches `yontu-english-plugin.zip` (Add > Upload plugin) and `yontu-english-skill.zip` (Customize > Skills; the linter runs only with code execution on).

In Codex CLI: `codex plugin marketplace add senrecep/yontu`, then `codex plugin add yontu-english@yontu`. In Copilot CLI: `copilot plugin marketplace add senrecep/yontu`, then `copilot plugin install yontu-english@yontu`. `npx plugins add senrecep/yontu` installs the yontu plugins into every agent it finds.

Other agents can use it four ways:

- MCP server on stdio: `uvx yontu-english mcp`. Tools: `lint_text`, `compare_texts`, `get_style_guide`; set `YONTU_ENGLISH_MCP_TOOLS=full` for all 9, adding `fix_text`, `text_stats`, `lang_report`, `explain_rule`, `list_profiles` and `get_profile`. Prompts: `humanize` and `tighten`, each with `text` and an optional `register` or `genre`.
- MCP server over HTTP: `yontu-english mcp --http --port 8080` serves Streamable HTTP on `/mcp` and lists all 9 tools, since a remote client cannot set the variable above (set it to `default` for three). Text sent to it leaves your machine. The image that serves yontu and yontu-english together is in [`deploy/mcp/`](https://github.com/senrecep/yontu/blob/main/deploy/mcp/README.md) in the repository.
- Hosted MCP server: `https://yontu.senrecep.com/en/mcp`, with no sign-in and all 9 tools. On claude.ai, add it as a custom connector ([one click](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp)); it then works in Claude Desktop and the mobile apps too. In Claude Code with an API key: `claude mcp add --transport http yontu-english https://yontu.senrecep.com/en/mcp`. Each string argument may hold at most 50,000 characters, with no run of more than 1,000 characters without whitespace, and a call that runs past 20 seconds ends with an error. Text sent there leaves your machine; see the [privacy](https://senrecep.github.io/yontu/privacy/) and [terms](https://senrecep.github.io/yontu/terms/) pages.
- Hooks: `yontu-english hook --format claude --event post-edit` (or `--event stop` for the last reply) reads the agent's hook payload on stdin. The post-edit hook checks only `.md`, `.mdx`, `.markdown` and `.txt` files, up to 5 files and 512 KiB per edit. `--format` also takes `codex`, `cursor`, `gemini`, `antigravity`, `copilot` and `hermes`. The plugin sets it up in Claude Code and Codex; for Cursor, Gemini CLI, Copilot and Antigravity (or Codex without the plugin), merge the `hooks*.english.json` file under `integrations/<agent>/` into their hook config by hand. By default it reports only chatbot residue such as `I hope this helps`; `YONTU_ENGLISH_HOOK_LEVEL=info` adds the other `ai` findings; `warning` adds only `ai` rules that `.yontu-english.json` raises to warning. `YONTU_ENGLISH_STOP_MODE=context` or `block` lets the Stop hook push back on strict findings; with the stock rules it only reports. Turn it off with `YONTU_ENGLISH_DISABLE=1` or a `.yontu-english-ignore` file; `YONTU_DISABLE=1` and `.yontu-ignore` turn off the yontu hooks too.
- Skill: the `SKILL.md` and `references/` in the [repository](https://github.com/senrecep/yontu/tree/main/english/yontu-english). Install it from a checkout with `scripts/install.sh --claude --skill yontu-english --apply` (or another agent flag; without `--apply` it only prints what it would do), or with `npx skills add https://github.com/senrecep/yontu/tree/main/english/yontu-english` (a local clone path to that folder was tested; the GitHub URL form was not).

## CLI

```
yontu-english lint FILE... [--strict] [--register docs|commit|blog|neutral] [--genre ID] [--layer ai,style] [--min-level warning] [--format json]
yontu-english lint FILE --fix [--write]   # safe fixes for wordy phrases; --write saves the file
yontu-english lint FILE --format json --lang-report  # adds the language of each sentence
yontu-english lint FILE --config PATH     # read settings from this .yontu-english.json
yontu-english compare OLD NEW             # fidelity gate; --strict exits 1 on a warning too
yontu-english compare OLD NEW --fail-on SD-15,SD-17,SD-18,SD-19  # exits 1 on these warnings only (and on every error)
yontu-english stats FILE                  # sentence length and wordy-phrase density
yontu-english rules                       # list the rules
yontu-english explain EAI-09              # one rule with its source and examples
yontu-english profiles [ID]               # registers and genres
yontu-english mcp [--http --port 8080]    # MCP server
yontu-english hook --format AGENT --event post-edit|stop
```

`FILE` can be `-` for standard input. `compare`, `stats`, `rules`, `explain` and `profiles` also take `--format json`. `yontu-english profiles` lists the ten genres.

## Limits

Not an AI detector: a finding says a pattern is there, not who wrote the text. No grammar or spelling checks; use Harper or LanguageTool for those. Only English sentences are checked: Turkish and mixed sentences in the same file are left to yontu, and both tools take the language of each sentence from the same report.

`compare` matches surface forms from closed word lists, so a clean result does not prove that the meaning stayed, and a faithful synonym can cause a warning. In CI, use `--fail-on SD-15,SD-17,SD-18,SD-19` rather than `--strict`: on 40 rewrites by a model told to keep the meaning, `--strict` would have stopped 21 and this list 3 ([measurement](https://github.com/senrecep/yontu/blob/main/docs/calibration.md#false-alarms-on-faithful-rewrites-2026-12-28)). A changed number of negations (SD-07) is still an error; a change in modality (SD-08) then only warns. What `compare` does not read is listed under "Meaning" in `references/ai-patterns.md`.

## License

MIT
