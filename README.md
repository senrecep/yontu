<p align="center">
  <a href="https://senrecep.github.io/yontu/"><img src="https://raw.githubusercontent.com/senrecep/yontu/main/site/public/og.png" alt="yontu: Carves your agent's Turkish. Leaves the meaning alone." width="100%"></a>
</p>

# yontu

<!-- mcp-name: io.github.senrecep/yontu -->

**Turkish humanizer and TDK linter for AI agents. It carves your agent's Turkish and leaves the meaning alone.**

[![PyPI](https://img.shields.io/pypi/v/yontu)](https://pypi.org/project/yontu/) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Ask an AI agent for Turkish and you often get translated English: a stock opener, sentence after sentence ending in `-mAktAdIr`, a stray apostrophe in `Türkçe'de`. yontu gives the agent rules written for Turkish and checks spelling and punctuation against the Türk Dil Kurumu (TDK) rules. It then compares the rewrite with the original so that no number, date or name slips in. It works with Claude Code, Codex, Cursor, Gemini CLI, claude.ai and other MCP clients. The name comes from *yontmak*, to carve.

[Türkçe README](README.tr.md) · [Website](https://senrecep.github.io/yontu/) · [Install guide](https://senrecep.github.io/yontu/install/) · [For English text: yontu-english](https://senrecep.github.io/yontu/english/)

## Before and after

A formal email that opens with "I hope this email finds you well", word for word in Turkish:

> Sayın Ayşe Yılmaz,
>
> Umarım bu e-posta sizi iyi bulur. Sizinle, 12 Kasım tarihinde gerçekleştirilmesi planlanan proje değerlendirme toplantısı hakkında iletişime geçmek istedim. Toplantıya ilişkin olarak, sunum dosyasının tarafınızca 10 Kasım tarihine kadar tarafımıza iletilmesi hususunda desteğinizi rica ederim. Herhangi bir sorunuz olması durumunda benimle iletişime geçmekten lütfen çekinmeyin. Zaman ayırdığınız için şimdiden çok teşekkür ederim.

The same email after a rewrite with yontu:

> Sayın Ayşe Yılmaz,
>
> 12 Kasım'da yapılması planlanan proje değerlendirme toplantısı için sunum dosyasını 10 Kasım'a kadar bize iletmenizi rica ederim. Sorunuz olursa bana yazabilirsiniz. Zaman ayırdığınız için teşekkür ederim.

Both dates, the request and the thanks are still there. The translated opener, "hususunda" and "çekinmeyin" (do not hesitate) are gone. The pair comes from [ornekler.md](skills/yontu/references/ornekler.md), which has nine more, from an academic abstract to a UI error.

If the rewrite had moved the meeting to 14 November, the comparison would have failed and the agent would have had to revert the edit (`hata` is an error, `uyarı` a warning):

```
$ yontu compare before.md after.md
hata SD-02 Yeni tarih: 14 Kasım'da
uyarı SD-06 Çıkarılan öğe (tarih): 12 Kasım
uyarı SD-10 Birinci şahıs eklendi: 1 → 2.
sadakat: 1 hata, 2 uyarı
```

## What it does

![Three steps: yontu lints the text, your agent rewrites it, yontu compares the two. An error sends the edit back.](https://raw.githubusercontent.com/senrecep/yontu/main/site/public/flow-en.png)

- Finds the AI and translation patterns of Turkish: suffix chains, calques, wrappers such as "bir şekilde", chatbot sign-offs.
- Checks spelling and punctuation. Every `tdk` rule names the TDK section or dictionary entry it comes from.
- Fits the text to its genre. It knows 28, from court petition to commit message, because `-mAktAdIr` is normal in an abstract and stands out in a blog post.
- Guards the facts. `yontu compare` fails when a rewrite adds a number, date, name, URL or code span.
- Runs on your machine with no dependencies and no network calls. A [hosted MCP server](#hosted-mcp-server) is there if you would rather not install anything.

yontu is not an AI detector, and passing one is not a goal. See [Limitations](#limitations).

## Quick start

### Claude Code (skill, MCP server, hooks)

```
/plugin marketplace add senrecep/yontu
/plugin install yontu@yontu
```

Then hand it a text or a file:

```
/yontu:turkcelestir metin.md     # translate or rewrite, then lint and compare
/yontu:yontu-lint metin.md       # report only
```

### claude.ai, nothing to install

[Add the yontu connector](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp), choose Add, then turn it on in a chat from the `+` menu. Text you check this way goes to the [hosted server](#hosted-mcp-server), which keeps none of it.

### Any agent that reads skill folders

```
npx skills add senrecep/yontu
```

This copies the skill only: no MCP server, no hooks.

### CLI

```
pipx install yontu          # puts yontu on PATH
uvx yontu lint metin.md     # no install
pipx install "yontu[deep]"  # optional: lint --deep, needs Python 3.10+
```

From a checkout, without installing: `python3 skills/yontu/scripts/yontu lint metin.md`.

Other agents, local and hosted MCP setup, team installs: [Install in detail](#install-in-detail).

## Why

Most humanizers target English. Their rules come from lists such as Wikipedia's "Signs of AI writing", built on English words like "delve" and "tapestry". Run them on Turkish and they find almost nothing. A few patterns, such as the em dash, carry over, but only with a Turkish rule behind them (TDK allows the dash for dialogue only). Most Turkish AI text fails in other ways:

- `-mAktAdIr` at the end of every sentence, and long `-ArAk` chains
- calques such as `önemli bir rol oynamaktadır` and `bu bağlamda`
- wrappers that replace a case suffix: "konusunda", "hususunda", "bir şekilde"
- chatbot leftovers: `Umarım bu e-posta sizi iyi bulur`, `Umarım yardımcı olur`
- spelling and punctuation errors that a careful Turkish writer would not make: `herşey`, a comma before "ve", `Türkçe'de`

Turkish also changes shape with context. An academic abstract, an ad, a blog post, a README, a commit message and a court petition each have their own sentence length, formality, pronouns and connectives. A rule that fixes one breaks another: `-mAktAdIr` is normal in an abstract and a tell in a blog post. Word choice matters as much: `hızlı bir şekilde` is usually just "hızla".

yontu encodes these as rules with sources, per-genre profiles and a word list, and gives the agent a workflow that keeps the meaning intact.

## What's in the box

| Part | What it is |
|---|---|
| Skill | `skills/yontu/`: `SKILL.md`, nine reference files and one guide per genre in `references/turler/`. Works without Python |
| Linter | Python 3.9+, standard library only, no network. Layers `tdk`, `ai-iz`, `stil`, `yogunluk` |
| Profiles | 28 genres (tür) under 17 registers: sentence length, density, formality, pronouns, mood and tense, connectives, vocabulary, punctuation, structure |
| Fidelity gate | `yontu compare OLD NEW` fails when a rewrite adds a number, date, name, URL or code span, and warns when it drops one, changes negation or modality, changes a unit or limit, swaps two values or flips a meaning word |
| MCP server | `yontu mcp`, stdio or Streamable HTTP (`--http`), hand-written JSON-RPC, no SDK. Nine tools and two prompts. A hosted copy runs at `https://yontu.senrecep.com/mcp` ([Hosted MCP server](#hosted-mcp-server)) |
| Hooks | Post-edit, Stop and session-end hooks, depending on the agent: Claude Code, Codex, Cursor, Gemini CLI, Copilot, Antigravity and Hermes (on Hermes the hook only logs). The plugin runs all three in Claude Code and Codex. The switches that turn them off or change what they report are in [integrations/](integrations/README.md#hook-behavior) |
| Plugins | `plugins/yontu` (skill, hooks, MCP server), `plugins/yontu-lite` (skill only) and `plugins/yontu-english`, for Claude Code, Codex, Copilot and other agents that read Claude or Agent Plugins 1.0 manifests |

## yontu English

[yontu-english](english/yontu-english/README.md) is the English sibling package in this repository. It flags chatbot residue, stock AI phrasing, style drift and wordy phrases in English prose, labels each finding with its evidence, and checks that a rewrite keeps numbers, dates, names, negation and modality. It is not an AI detector and does no grammar or spelling checks. It checks only English sentences and leaves Turkish ones to yontu, so the two can run on the same file.

It has four registers (`docs`, `commit`, `blog`, `neutral`) and ten genres under them (`--genre`), a safe fix for four wordy phrases (`--fix`), `--lang-report`, the MCP prompts `humanize` and `tighten`, and the slash commands `/yontu-english:humanize` and `/yontu-english:lint`. Its MCP server has 9 tools with the same names as yontu's. On stdio it lists three; set `YONTU_ENGLISH_MCP_TOOLS=full` to list all nine. Over HTTP and at the hosted `https://yontu.senrecep.com/en/mcp` all nine are listed. It does less than yontu: no `--deep`, no TDK, no Gemini CLI extension and no session-end hook. Spelling and grammar are left to Harper or LanguageTool.

```
/plugin install yontu-english@yontu      # Claude Code: skill, MCP server, hooks, slash commands
pipx install yontu-english               # CLI and MCP server
claude mcp add yontu-english -- uvx yontu-english mcp   # MCP server only
scripts/install.sh --skill yontu-english --claude --apply   # skill folder only
```

Use the plugin or the skill folder in Claude Code, not both, or the skill is listed twice.

## Install in detail

Every route with its steps: [senrecep.github.io/yontu/install/](https://senrecep.github.io/yontu/install/). The table under [Per provider and surface](#per-provider-and-surface) sums it up.

### MCP server on your machine

```bash
claude mcp add yontu -- uvx yontu mcp
claude mcp add yontu-english -- uvx yontu-english mcp   # English text
```

Other clients:

```json
{
  "mcpServers": {
    "yontu": { "command": "uvx", "args": ["yontu", "mcp"] },
    "yontu-english": { "command": "uvx", "args": ["yontu-english", "mcp"] }
  }
}
```

On stdio each server lists three tools; [Tools](#tools) names the variable that lists all nine. Over HTTP, `yontu mcp --http --port 8080` serves Streamable HTTP on `http://127.0.0.1:8080/mcp` and lists all nine tools (`yontu-english mcp --http` does the same for English). [deploy/mcp](deploy/mcp/README.md) has a container that serves yontu on `/mcp` and yontu-english on `/en/mcp`.

### Hosted MCP server

A hosted copy of both servers runs with no sign-in and no install. Use it from claude.ai, Claude Desktop, the Claude mobile apps, Claude Code or any client that takes a Streamable HTTP URL.

| Server | URL | claude.ai, one click | Team and Enterprise Owner |
|---|---|---|---|
| yontu (Turkish) | `https://yontu.senrecep.com/mcp` | [Add yontu](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) | [Add for the organization](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) |
| yontu-english | `https://yontu.senrecep.com/en/mcp` | [Add yontu-english](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) | [Add for the organization](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) |

- claude.ai: the link opens the custom connector dialog with the name and the URL filled in. Choose Add, then turn the connector on in a chat from the `+` menu. The Free plan allows one custom connector. A connector added on claude.ai also works in Claude Desktop and the mobile apps, because Anthropic's cloud makes the connection; mobile was not tested.
- Claude Code: signed in with a claude.ai subscription, it loads the account's connectors. With an API key, add the servers directly:

  ```bash
  claude mcp add --transport http yontu https://yontu.senrecep.com/mcp
  claude mcp add --transport http yontu-english https://yontu.senrecep.com/en/mcp
  ```

- Other clients: give the URL to any client that takes a Streamable HTTP server. Both `server.json` files list it under `remotes` in the MCP Registry.

Over HTTP all nine tools are listed. Text sent to the hosted server leaves your machine. The server keeps no text and logs no address ([privacy](https://senrecep.github.io/yontu/privacy/), [terms](https://senrecep.github.io/yontu/terms/)). For text that must stay local, use the stdio server.

<details>
<summary>Limits of the hosted server</summary>

Full list: [deploy/mcp](deploy/mcp/README.md).

- Each string argument may hold at most 50,000 characters, with no run of more than 1,000 characters without whitespace, so a long URL or a data URI in the text is refused. The request body may be at most 256 KiB.
- `deep: true` is off.
- A tool call that runs longer than 20 seconds ends with an error.
- Four requests run at once. When all four are busy, the server answers `503` with `Retry-After`. A client that connects from its own machine (Claude Code, an editor, a script) may send 10 requests per 10 seconds, then gets `429` for 10 seconds; claude.ai is exempt from this limit.
- claude.ai cuts tool results at about 150,000 characters, so send a long text with many findings in parts.
- MCP protocol versions 2024-11-05 to 2025-11-25 work. A client that speaks only 2026-07-28 cannot connect.

</details>

### claude.ai skill and plugin upload

<details>
<summary>Marketplace, zip upload and team sync</summary>

In claude.ai, Customize > Plugins > Add marketplace takes `senrecep/yontu`; install `yontu-lite` and `yontu-english`. Hooks and local MCP servers do not run in chat, so for MCP add the hosted connector above. Without the marketplace, the [releases](https://github.com/senrecep/yontu/releases) attach the zips (the plugin zips since v0.15.0 and yontu-english-v0.6.0): `yontu-plugin.zip`, `yontu-lite-plugin.zip` and `yontu-skill.zip` on yontu releases, `yontu-english-plugin.zip` and `yontu-english-skill.zip` on yontu-english releases. Add > Upload plugin takes a plugin zip, and Customize > Skills takes a skill zip. The skill runs the linter only when code execution is on. On Team and Enterprise an Owner syncs a one-file private repository instead. The skill was not tried in the mobile apps. Steps: [integrations/claude-ai](integrations/claude-ai/README.md).

</details>

### Per provider and surface

What each route gives you. Steps, dates and what was tested: [senrecep.github.io/yontu/install/](https://senrecep.github.io/yontu/install/).

| Where | Skill | Hooks | MCP | Route |
|---|---|---|---|---|
| Claude Code (terminal, desktop app, IDE) | yes | yes | yes | `/plugin install yontu@yontu` |
| claude.ai, Claude Desktop and mobile chat | yes | no | remote connector; Claude Desktop also takes a local stdio server ([integrations/claude-desktop](integrations/claude-desktop/README.md)) | Customize > Plugins > Add marketplace `senrecep/yontu` |
| Cowork | yes | yes | local sessions | the same plugin page |
| Claude Team and Enterprise | yes | yes | yes | private marketplace synced by an Owner |
| ChatGPT workspace | yes | no | hosted URL as a custom MCP server, not tested | admin imports `senrecep/yontu` from GitHub |
| Codex CLI, ChatGPT desktop | yes | yes, after you trust them in `/hooks` | yes | `codex plugin marketplace add senrecep/yontu` |
| Gemini CLI | yes | by hand | yes | `gemini extensions install https://github.com/senrecep/yontu` |
| Antigravity | yes | unclear | yes | `agy plugin import claude` |
| Cursor | yes | not tested | not tested | `npx plugins add senrecep/yontu -t cursor` |
| VS Code, Copilot CLI | yes | post-edit hook, not tested | not tested | `chat.plugins.marketplaces`, `copilot plugin marketplace add` |
| Several agents at once | yes | per agent | per agent | `npx plugins add senrecep/yontu` |
| Hermes Agent | yes | no (the hook only logs) | by hand | `scripts/install.sh --hermes --apply`, MCP from [integrations/hermes](integrations/hermes/README.md) |
| OpenCode, Cline, Windsurf, Zed | by hand | no | by hand | the config file in `integrations/<agent>/` |
| Other skill-folder agents | yes | no | by hand | `npx skills add senrecep/yontu` |
| Any remote MCP client | no | no | hosted URL | `https://yontu.senrecep.com/mcp`, `https://yontu.senrecep.com/en/mcp` |

For yontu-english, the `yontu-english` plugin goes next to `yontu` on the same routes; agents set up by hand use `yontu-english mcp` and the `*.english.*` files in [integrations/](integrations/README.md), which also has the config files, exact paths and the version each was tested on.

### Install profiles

| Profile | What loads | Claude Code | Other agents |
|---|---|---|---|
| `lite` | the skill; it runs the linter through the shell | `/plugin install yontu-lite@yontu` | `scripts/install.sh --<agent> --profile lite --apply` |
| `standard` | `lite` plus hooks | use `full` | `--profile standard` also prints the hook config to merge |
| `full` | `standard` plus the MCP server | `/plugin install yontu@yontu` | `--profile full` prints the hook and MCP configs |

`install.sh` is a dry run without `--apply` and writes only the skill folder. In Claude Code, install `yontu` or `yontu-lite`, not both; `yontu-english` can sit next to either.

Context cost: about 210 tokens always on for the full plugin before its MCP tools, about 185 for lite, and about 4,000 tokens for a whole blog rewrite. Numbers, method and what loads when: [docs/CONTEXT.md](docs/CONTEXT.md).

## Tools

| MCP tool | What it does |
|---|---|
| `lint_text` | Findings with layer, rule id, level, span and suggestion (`detail: true` returns every field) |
| `compare_texts` | Fidelity gate between two versions |
| `get_style_guide` | Guidance for one genre by tür id, or a reference file: its section list first, then one section |
| `fix_text` | Applies safe `tdk` fixes only |
| `text_stats` | Sentence length, readability, density |
| `explain_rule` | Message, source and examples for a rule id |
| `list_profiles` | All registers and genres |
| `get_profile` | Thresholds for one genre or register |
| `lang_report` | Language of each sentence (`tr`, `en`, `mixed`, `unknown`) and the masked regions; runs no rules |

On stdio the server lists the first three tools by default. Set `YONTU_MCP_TOOLS=full` in its env to list all nine (`YONTU_ENGLISH_MCP_TOOLS=full` for yontu-english). It answers the other six either way, but most clients show the model only listed tools. Over HTTP, and on the hosted server, both servers list all nine.

Prompts: `turkcelestir` (translate or adapt into Turkish), `yogunlastir` (tighten a text).

## CLI

```
yontu lint FILE... [--register SLUG] [--tur ID] [--layer tdk,ai-iz] [--min-level warning] [--format json]
yontu lint FILE --fix [--write]     # safe tdk fixes only; --write saves the file
yontu lint FILE --format json --lang-report  # adds the language of each sentence
yontu lint FILE --deep              # adds morphological figures (needs yontu[deep])
yontu compare OLD NEW               # fidelity gate; --strict exits 1 on a warning too
yontu compare OLD NEW --fail-on SD-15,SD-17,SD-18,SD-19  # exits 1 on these warnings only (and on every error)
yontu stats FILE                    # sentence length, Ateşman readability, density
yontu rules [--layer tdk]           # list rules
yontu explain AI-E6                 # one rule with source and examples
yontu profiles [ID]                 # genres and registers
yontu lint FILE --enable ID         # turn on a rule that is off by default (an id, a tag or all)
yontu lint FILE --config PATH       # read settings from this .yontu.json
yontu mcp [--http --port 8080]      # MCP server, stdio by default
yontu hook --format AGENT --event post-edit|stop|session-end  # what the hooks run; see integrations/
yontu --version
```

In CI, use `yontu compare OLD NEW --fail-on SD-15,SD-17,SD-18,SD-19` rather than `--strict`. On 100 rewrites by a model told to keep the meaning (60 Turkish, 40 English), `--strict` would have stopped 51 and this list 9 ([measurement](docs/calibration.md#false-alarms-on-faithful-rewrites-2026-12-28)). Changes in negation and modality (SD-07, SD-08) then only warn in Turkish, so read the warnings too.

`compare`, `stats`, `rules`, `explain` and `profiles` also take `--format json`.

`--min-level` hides findings below the given level (`info`, `warning`, `error`). `--lang-report` adds a `lang_report` key to the JSON output: the language of each sentence (`tr`, `en`, `mixed`, `unknown`) and the masked regions. The format is in [docs/lang-report.md](docs/lang-report.md). `--deep` adds a `deep` key (a summary line in text output) with the share of sentences with a passive verb, the share of words with an `-(y)An` participle, the share of sentences whose last word has a finite verb reading (a tense or mood), and MATTR (window 50), MTLD and Yule's K over lemmas. It uses the optional analyzer [zeyrek](https://pypi.org/project/zeyrek/) (MIT), installed with `yontu[deep]`; without it `--deep` exits with 2. These figures add no finding: their false positive rate on human text is not measured yet. The MCP tool `lint_text` takes `deep: true` for the same figures. `FILE` can be `-` for standard input. `lint` and `compare` exit with 1 when they report an `error` (with `--strict`, a `warning` too), and with 2 on a usage error. `compare --fail-on ID` exits with 1 on a warning with that id and lets the other warnings pass; for example, SD-17 is a changed unit, currency or limit, SD-18 is two values that traded places, and SD-19 is a flipped meaning word or a lost condition.

Without `--register` or `--tur`, yontu guesses the register from the content and falls back to `notr`, where every style rule is `info`.

Project settings go in `.yontu.json` (keys `register`, `tur`, `enable`, `rules`, `terimler`). `terimler` is the project glossary: with `[{"terim": "dağıtım", "esdeger": ["deployment", "deploy"]}]`, a document that uses more than one of these terms gets an ST-39 finding at the first use of each term other than `dağıtım`. Silence a rule in place with `<!-- yontu-disable-next-line KS-01 -->`, or a range with `<!-- yontu-disable KS-01 -->` and `<!-- yontu-enable KS-01 -->`.

### pre-commit and GitHub Actions

Both run `lint` and need yontu 0.21.0 or later; replace `vX.Y.Z` with a [release tag](https://github.com/senrecep/yontu/releases). `yontu` fails on `error` findings. No English rule is an `error`, so `yontu-english` needs `--strict` to fail; the pre-commit hook sets it.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/senrecep/yontu
    rev: vX.Y.Z
    hooks:
      - id: yontu
        files: \.tr\.md$
      - id: yontu-english
        exclude: \.tr\.md$
```

```yaml
# .github/workflows/prose.yml
steps:
  - uses: actions/checkout@v7
  - uses: senrecep/yontu@vX.Y.Z
    with:
      files: |
        README.tr.md
        docs/*.tr.md
  - uses: senrecep/yontu@vX.Y.Z
    with:
      language: en
      args: --strict --min-level warning
      files: README.md
```

`files` in the action takes one git pathspec per line, and only tracked files are checked. The action needs `python3` on the runner and installs nothing.

## Profiles

`--register` picks the register, `--tur` the genre. A genre implies its register.

| Register | Genres (`--tur`) |
|---|---|
| `akademik` | `akademik-ozet`, `akademik-giris`, `akademik-tartisma`, `tez` |
| `resmi` | `dilekce`, `resmi-yazi` |
| `hukuk` | `hukuk` (contract, ruling, regulation, privacy notice) |
| `haber` | `haber` |
| `deneme` | `kose` |
| `blog` | `blog`, `linkedin` |
| `teknik` | `teknik-dok`, `readme`, `changelog` |
| `commit` | `commit` |
| `ui` | `ui-buton`, `ui-hata`, `ui-bos` |
| `pazarlama` | `reklam`, `e-ticaret` |
| `sosyal` | `x`, `instagram` |
| `kurumsal` | `resmi-eposta`, `basin-bulteni` |
| `is-eposta` | `is-eposta` |
| `sozlu` | `sunum` |
| `edebi` | `edebi` |
| `sohbet` | `sohbet` |
| `notr` | none: all style rules at `info` |

`hukuk` and `edebi` get the `tdk` layer and the fidelity gate only. The skill does not rewrite them unless asked.

## Rule layers

| Layer | What it checks | Levels |
|---|---|---|
| `tdk` | Spelling and punctuation from the TDK Yazım Kılavuzu and Güncel Türkçe Sözlük | `error`, `warning`, `info`. The only layer with autofix |
| `ai-iz` | AI and translation patterns | `warning` or `info`, never fixed |
| `stil` | Fit to the genre profile | mostly `info` |
| `yogunluk` | Wordy phrasing, light verbs, wrappers | always `info` |

Every `tdk` rule names the TDK Yazım Kılavuzu section or Güncel Türkçe Sözlük entry it comes from. The links are in `skills/yontu/references/kaynaklar.md`. Autofix runs only on deterministic rules with near-zero false positives (`herşey` → "her şey", `Türkçe'de` → "Türkçede"). Dictionary redirects are never autofixed.

Every `ai-iz` rule carries an evidence label: `veri` (measured on a corpus), `hakem` (agreed by reviewers) or `hipotez` (observed, not measured). A `hipotez` rule never goes above `info`, and a `hakem` rule never goes above `warning`. The current rule set has no `veri` rules yet; see [ROADMAP.md](ROADMAP.md).

The corpus is public: [yontu-derlem](https://github.com/senrecep/yontu-derlem). For Turkish it holds human texts written before 2022-11-30, the day ChatGPT was released, and 2,450 answers from 7 model families. You can use it to repeat the measurements in [docs/calibration.md](docs/calibration.md): how often a rule fires in human text, and how well it separates human text from model text. Each human text keeps the license of its source.

Run `yontu rules` for the full list and `yontu explain ID` for any rule.

## Limitations

- Not an AI detector. yontu reports patterns. A finding does not mean a text was machine-written, and a clean report does not mean it was not. Passing a detector is not a goal.
- Heuristics. The `ai-iz`, `stil` and `yogunluk` rules are regular expressions and counts over surface forms, with no morphological analysis (`--deep` only adds figures). Expect false positives, mostly at `info`.
- Partly calibrated. Sentence bands and density thresholds come from the literature and from review. Two calibration rounds measured every rule on human text in the `teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk` and `ui` registers ([docs/calibration.md](docs/calibration.md#first-round-2026-12-06), [second round](docs/calibration.md#second-round-2026-12-06)); other registers are not measured, and their rules stay at `info` or `warning`.
- No dictionary. The linter catches known misspellings, not every misspelling.
- `compare` does not understand the text. It counts and matches surface forms from closed word lists, so a clean result does not prove that the meaning stayed. It does not read tense, person, antonyms outside its lists, "first" and "last", a question turned into a statement, or names that trade places between two sentences. A faithful synonym can also cause a warning. Read the rewrite yourself where the facts matter.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New rules need a source, an evidence label and fixtures. Turkish examples of clean human writing in any genre are the most useful contribution: they are what calibration needs.

## Credits

- Türk Dil Kurumu: Yazım Kuralları and Güncel Türkçe Sözlük.
- [turkish-humanify](https://github.com/durmazoguzhan/turkish-humanify) by Oguzhan Durmaz (MIT) and [turkce-humanizer](https://github.com/bushrabeg/turkce-humanizer) by bushrabeg (MIT), whose ideas were rewritten and checked against TDK.
- Wikipedia's "Signs of AI writing", for the structure of the pattern catalog.
- Full source list: `skills/yontu/references/kaynaklar.md`.

## Listed on

[![mcptry](https://mcptry.com/badge/io.github.senrecep/yontu)](https://mcptry.com/servers/io.github.senrecep/yontu) [![yontu MCP on mcprush](https://mcprush.com/badge/yontu-mcp/score.svg)](https://mcprush.com/to/yontu-mcp?ref=badge) [![M8ven Score](https://m8ven.ai/badge/mcp/senrecep/yontu)](https://m8ven.ai/mcp/senrecep/yontu?s=readme)

## License

MIT. See [LICENSE](LICENSE).
