# Contracts

The seams between yontu and packages built on it, such as `yontu-english`. A package outside `skills/yontu` may import from `yontu` only the names in the allowlist below. Everything else in `yontu` can change in any release.

`tests/test_dikis.py` reads the tables in this file. It checks that every allowed name exists and that its signature matches the one written here, so a signature cannot change without this file changing in the same pull request. Whether the change also needs a new `SEAM_API` value and a new "Since" is a review decision (see below); the test does not decide it.

## Allowlist

| Name | Signature | Since |
|---|---|---|
| `yontu.lang_report` | `(text)` | 0.3.0 |
| `yontu.textutil.build_mask` | `(text)` | 0.1.0 |
| `yontu.textutil.apply_mask` | `(text, mask)` | 0.1.0 |
| `yontu.textutil.code_spans` | `(text, inline=True)` | 0.1.0 |
| `yontu.textutil.split_paragraphs` | `(text)` | 0.1.0 |
| `yontu.textutil.LineIndex` | `(text)` | 0.1.0 |
| `yontu.textutil.nfc` | `(text)` | 0.1.0 |
| `yontu.fidelity.number_keys` | `(raw)` | 0.1.0 |
| `yontu.anlam.meaning_changes` | `(old, new, spec)` | 0.22.0 |
| `yontu.mcp.Server` | `(handlers=None, tools=None, prompts=None, info=None, prompt_text=None)` | 0.12.0 |
| `yontu.mcp.serve` | `(inp=None, out=None, server=None)` | 0.4.0 |
| `yontu.mcp_http.serve_http` | `(routes, host='127.0.0.1', port=8080)` | 0.16.0 |
| `yontu.hook.base_dir` | `(payload)` | 0.2.0 |
| `yontu.hook.read_only_tool` | `(payload)` | 0.2.0 |
| `yontu.hook.edited_paths` | `(payload)` | 0.2.0 |
| `yontu.hook.disabled` | `(dirs)` | 0.2.0 |
| `yontu.hook.post_edit_output` | `(fmt, payload, msg)` | 0.2.0 |
| `yontu.hook.stop_text` | `(payload)` | 0.1.0 |
| `yontu.hook.stop_active` | `(payload)` | 0.1.0 |
| `yontu.hook.stop_output` | `(fmt, msg, trigger, active, mode)` | 0.1.0 |

"Since" is the first release that has the name with this signature. It is raised to a later release when a package built on it must have a fix made there. A package that imports a name pins `yontu` at or above the largest "Since" among the names it uses, and at or above the release that first had its `SEAM_API` value.

`yontu.anlam.meaning_changes` finds values that traded places, numbers whose unit or bound changed, and meaning words that flipped or fell out of a sentence that stayed. It holds no word and no message of any language: a package passes its word lists as `spec` (the shape is in the module docstring) and turns the neutral results into its own findings.

`yontu.mcp.Server` and `serve` carry the JSON-RPC transport: a package passes its own `handlers` (tool name to a function of the arguments dict; a `ValueError` becomes a tool result with `isError`), `tools` (a function of `mode`: `None` returns the default set, `"full"` returns every schema), `prompts` (its own prompt specs, or `[]`; a server with no prompts does not advertise the capability), `info` (`name`, `title`, `version`, `instructions`) and `prompt_text` (a function `(name, args) -> str` that builds the text of its prompts; a `ValueError` from it becomes the JSON-RPC error -32602). A server built with its own `prompts` and no `prompt_text` answers -32602 to every `prompts/get`, as it did before 0.12.0. `yontu.mcp_http.serve_http` serves the same `Server` over Streamable HTTP: `routes` maps a path such as `/mcp` to a function that returns a new `Server`, called once per POST. The `yontu.hook` names read an agent's hook payload, check the shared kill switches (`YONTU_DISABLE`, `.yontu-ignore`) and shape the post-edit and Stop replies per agent; none of them holds Turkish text. `stop_text` reads the last reply from any agent's field, or else from the transcript. `stop_active` is true when the agent is already continuing. `stop_output` takes `mode` as `advisory`, `context` or `block`, acts only when `trigger and not active`, and returns `{}` when `msg` is None. For Antigravity it returns `{}` when it does not act, so the caller must put `{"decision": "allow"}` in its place.

`yontu.lang_report` returns the report described in [docs/lang-report.md](../docs/lang-report.md); `tests/test_lang_report.py` checks it. Other packages read the language of a sentence only through that report.

## Forbidden

These stay private to the Turkish package, even though Python can import them:

- the modules `yontu.engine` and `yontu.ozel`: each language package has its own rule runner;
- `yontu.textutil.tr_lower`, `split_sentences`, `words`, `ABBREVIATIONS`, `syllables` and `atesman`: sentence splitting, word splitting and lowercasing are language rules;
- any name that starts with an underscore.

A language package does not define its own `share`, `english` or `_english_spans`: the language of a sentence comes from `yontu.lang_report` only, so the two packages never disagree about it.

## SEAM_API

`yontu.SEAM_API` is an integer. It changes when a name in the allowlist is removed or renamed, or when its signature or meaning changes in a way old callers cannot use.

| SEAM_API | First yontu release |
|---|---|
| 1 | 0.4.0 |

When it changes, the commit is `feat!:`, and the same pull request updates this table, the allowlist, the dependent package's required value and its `yontu` lower bound; both packages ship in the same release PR. Adding a name does not change `SEAM_API`, but its "Since" raises the lower bound of any package that imports it.

## Identifiers

Every name a user or an agent sees, per package. The two packages never share one, except the kill switches noted in the table.

| Surface | yontu | yontu-english |
|---|---|---|
| PyPI package, CLI | `yontu` | `yontu-english` |
| Import name | `yontu` | `yontu_english` |
| MCP Registry | `io.github.senrecep/yontu` | `io.github.senrecep/yontu-english` |
| MCP server key and `serverInfo.name` | `yontu` | `yontu-english` |
| Full tool list variable | `YONTU_MCP_TOOLS` | `YONTU_ENGLISH_MCP_TOOLS` |
| Config file | `.yontu.json` | `.yontu-english.json` |
| Disable comment | `yontu-disable` family | `yontu-english-disable` family |
| Hook kill switch | `YONTU_DISABLE`, `.yontu-ignore` | `YONTU_DISABLE` and `.yontu-ignore` turn off both packages; `YONTU_ENGLISH_DISABLE` and `.yontu-english-ignore` turn off only yontu-english |
| Hook level | `YONTU_HOOK_LEVEL` | `YONTU_ENGLISH_HOOK_LEVEL` |
| Stop mode | `YONTU_STOP_MODE` | `YONTU_ENGLISH_STOP_MODE` |
| Release tag | `vX.Y.Z` | `yontu-english-vX.Y.Z` |
| Skill zip | `yontu-skill.zip` | `yontu-english-skill.zip` |
| Claude Code plugin | `yontu`, `yontu-lite` | `yontu-english` |
| MCP prompts | `turkcelestir`, `yogunlastir` | `humanize`, `tighten` |
| Slash commands | `/yontu:turkcelestir`, `/yontu:yontu-lint` | `/yontu-english:humanize`, `/yontu-english:lint` |
| Genre flag, config key | `--tur`, `tur` | `--genre`, `genre` |

## Schemas and policy

- [finding.schema.json](finding.schema.json): one lint finding, in the slim form (MCP `lint_text` default) and the detail form (CLI JSON, `yontu.lint()`, `lint_text` with `detail: true`). Extra keys are allowed, because builtin rules add their own.
- [compare.schema.json](compare.schema.json): the result of `yontu.compare` and the `compare_texts` MCP tool.
- [policy.json](policy.json): the level ceilings by evidence and by layer, for both languages. A finding's level starts at the rule's level, register, genre and config overrides may raise or lower it, and it is then capped at the lower of its evidence ceiling and its layer ceiling. With two rule runners, this table is what keeps them from drifting apart.
- [check.py](check.py): a standard-library checker for the JSON Schema subset these files use.

## When to extract a shared core

No `yontu-core` package until one of these happens: a third language package starts; the allowlist grows past 25 names; or the same bug is fixed separately in two packages in two releases in a row.
