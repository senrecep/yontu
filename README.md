<p align="center">
  <a href="https://senrecep.github.io/yontu/"><img src="https://raw.githubusercontent.com/senrecep/yontu/main/site/public/mark.svg" alt="yontu" width="120" height="120"></a>
</p>

# yontu

<!-- mcp-name: io.github.senrecep/yontu -->

**Turkish humanizer, TDK linter and style guide for AI agents. Türkçe metni yontar: biçim verir, inceltir.**

yontu is a Turkish humanizer (Türkçe humanizer) and TDK spelling and punctuation linter, shipped as an agent skill, an offline CLI and an MCP server. It flags AI and translation patterns in Turkish text, checks spelling and punctuation against the Türk Dil Kurumu (TDK) rules, and fits wording to the genre the text is written for. It works with Claude Code, Codex, Cursor, Gemini CLI and any MCP client. English humanizers do little for Turkish, so every rule here was written for Turkish.

[Türkçe README](README.tr.md) · [Website](https://senrecep.github.io/yontu/) · [yontu English website](https://senrecep.github.io/yontu/english/)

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
| Fidelity gate | `yontu compare OLD NEW` fails when a rewrite adds a number, date, name, URL or code span, and warns when it drops one or changes negation or modality |
| MCP server | `yontu mcp`, stdio, hand-written JSON-RPC, no SDK |
| Hooks | Post-edit or stop hooks, depending on the agent: Claude Code, Codex, Cursor, Gemini CLI, Copilot, Antigravity. Details in `integrations/`. The English package has a post-edit hook and a Stop hook. Both read the same seven hook formats; the Claude Code plugin sets up both |

## Before and after

From `skills/yontu/references/ornekler.md` (README genre):

> yontu: Türkçe Metinler İçin Modern Ve Güçlü Bir Linter
>
> yontu, Türkçe metinlerinizi analiz ederek yazım hatalarını, noktalama sorunlarını ve yapay zekâ izlerini tespit eden, modern, güçlü ve kullanıcı dostu bir araçtır. Projenin temel amacı, yazım kalitenizi bir üst seviyeye taşımaktır!
>
> Kullanım: Analiz işlemini gerçekleştirmek için aşağıdaki komutu kolayca çalıştırabilirsiniz: `yontu lint metin.md`

```text
yontu: Türkçe metinler için linter

yontu, Türkçe metindeki yazım hatalarını, noktalama sorunlarını ve yapay zekâ izlerini bulan
bir linterdir.

Kullanım: `yontu lint metin.md`
```

Kept: the name, the three things it finds, the command. Dropped: the adjective triad, the exclamation, "kolayca". The title moved to sentence case. Nothing was added.

## Quick start

Every route, by provider and surface, with its steps: [senrecep.github.io/yontu/install/](https://senrecep.github.io/yontu/install/). The table under [Per provider and surface](#per-provider-and-surface) sums it up.

### Claude Code (skill, MCP server, hooks)

```
/plugin marketplace add senrecep/yontu
/plugin install yontu@yontu
```

Skill, hooks and MCP server in one step. Commands: `/yontu:turkcelestir`, `/yontu:yontu-lint`.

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

### MCP server

```bash
claude mcp add yontu -- uvx yontu mcp
```

Other clients:

```json
{
  "mcpServers": {
    "yontu": { "command": "uvx", "args": ["yontu", "mcp"] }
  }
}
```

Over HTTP: `yontu mcp --http --port 8080` serves Streamable HTTP on `http://127.0.0.1:8080/mcp` and lists all nine tools. [deploy/mcp](deploy/mcp/README.md) has a container that serves yontu on `/mcp` and yontu-english on `/en/mcp`. A hosted copy runs at `https://yontu.senrecep.com/mcp` (Turkish) and `https://yontu.senrecep.com/en/mcp` (English), with no sign-in, for a claude.ai custom connector or any remote MCP client. [Add it to claude.ai](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) in one click (English: [yontu-english](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp)). Text sent to a remote server leaves your machine, so keep the stdio server for text that must stay local.

### Per provider and surface

What each route gives you. Steps, dates and what was tested: [senrecep.github.io/yontu/install/](https://senrecep.github.io/yontu/install/).

| Where | Skill | Hooks | MCP | Route |
|---|---|---|---|---|
| Claude Code (terminal, desktop app, IDE) | yes | yes | yes | `/plugin install yontu@yontu` |
| claude.ai, Claude Desktop and mobile chat | yes | no | remote connector | Customize > Plugins > Add marketplace `senrecep/yontu` |
| Cowork | yes | yes | local sessions | the same plugin page |
| Claude Team and Enterprise | yes | yes | yes | private marketplace synced by an Owner |
| ChatGPT workspace | yes | no | not yet | admin imports `senrecep/yontu` from GitHub |
| Codex CLI, ChatGPT desktop | yes | yes, after you trust them in `/hooks` | yes | `codex plugin marketplace add senrecep/yontu` |
| Gemini CLI | yes | by hand | yes | `gemini extensions install https://github.com/senrecep/yontu` |
| Antigravity | yes | unclear | yes | `agy plugin import claude` |
| Cursor | yes | not tested | not tested | `npx plugins add senrecep/yontu -t cursor` |
| VS Code, Copilot CLI | yes | post-edit hook, not tested | not tested | `chat.plugins.marketplaces`, `copilot plugin marketplace add` |
| Several agents at once | yes | per agent | per agent | `npx plugins add senrecep/yontu` |
| Other skill-folder agents | yes | no | by hand | `npx skills add senrecep/yontu` |

"Not yet" means the surface supports the part but yontu's plugin files do not work there today. For yontu-english, the `yontu-english` plugin goes next to `yontu` on the same routes; agents set up by hand use `yontu-english mcp` and the `*.english.*` files in [integrations/](integrations/README.md), which also has the config files, exact paths and the version each was tested on.

### Install profiles

| Profile | What loads | Claude Code | Other agents |
|---|---|---|---|
| `lite` | the skill; it runs the linter through the shell | `/plugin install yontu-lite@yontu` | `scripts/install.sh --<agent> --profile lite --apply` |
| `standard` | `lite` plus hooks | use `full` | `--profile standard` also prints the hook config to merge |
| `full` | `standard` plus the MCP server | `/plugin install yontu@yontu` | `--profile full` prints the hook and MCP configs |

`install.sh` is a dry run without `--apply` and writes only the skill folder. In Claude Code, install `yontu` or `yontu-lite`, not both; `yontu-english` can sit next to either.

Context cost: about 210 tokens always on for the full plugin before its MCP tools, about 185 for lite, and about 4,000 tokens for a whole blog rewrite. Numbers, method and what loads when: [docs/CONTEXT.md](docs/CONTEXT.md).

## yontu English

[yontu-english](english/yontu-english/README.md) is the English sibling package in this repository. It flags chatbot residue, stock AI phrasing, style drift and wordy phrases in English prose, labels each finding with its evidence, and checks that a rewrite keeps numbers, dates, names, negation and modality. It is not an AI detector and does no grammar or spelling checks. It checks only English sentences and leaves Turkish ones to yontu, so the two can run on the same file.

It has four registers (`docs`, `commit`, `blog`, `neutral`) and ten genres under them (`--genre`), a safe fix for four wordy phrases (`--fix`), `--lang-report`, the MCP prompts `humanize` and `tighten`, and the slash commands `/yontu-english:humanize` and `/yontu-english:lint`. Its MCP server has 9 tools, like yontu's. It does less than yontu: no `--deep`, no TDK, no Gemini CLI extension and no session-end hook. Spelling and grammar are left to Harper or LanguageTool.

```
/plugin install yontu-english@yontu      # Claude Code: skill, MCP server, hooks, slash commands
pipx install yontu-english               # CLI and MCP server
scripts/install.sh --skill yontu-english --claude --apply   # skill folder only
```

Use the plugin or the skill folder in Claude Code, not both, or the skill is listed twice.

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

The server lists the first three tools by default. Set `YONTU_MCP_TOOLS=full` in its env to list all nine. It answers the other six either way, but most clients show the model only listed tools.

Prompts: `turkcelestir` (translate or adapt into Turkish), `yogunlastir` (tighten a text).

## CLI

```
yontu lint FILE [--register SLUG] [--tur ID] [--layer tdk,ai-iz] [--min-level warning] [--format json]
yontu lint FILE --fix [--write]     # safe tdk fixes only; --write saves the file
yontu lint FILE --format json --lang-report  # adds the language of each sentence
yontu lint FILE --deep              # adds morphological figures (needs yontu[deep])
yontu compare OLD NEW               # fidelity gate
yontu stats FILE                    # sentence length, Ateşman readability, density
yontu rules [--layer tdk]           # list rules
yontu explain AI-E6                 # one rule with source and examples
yontu profiles [ID]                 # genres and registers
```

`--min-level` hides findings below the given level (`info`, `warning`, `error`). `--lang-report` adds a `lang_report` key to the JSON output: the language of each sentence (`tr`, `en`, `mixed`, `unknown`) and the masked regions. The format is in [docs/lang-report.md](docs/lang-report.md). `--deep` adds a `deep` key (a summary line in text output) with the share of sentences with a passive verb, the share of words with an `-(y)An` participle, the share of sentences whose last word has a finite verb reading (a tense or mood), and MATTR (window 50), MTLD and Yule's K over lemmas. It uses the optional analyzer [zeyrek](https://pypi.org/project/zeyrek/) (MIT), installed with `yontu[deep]`; without it `--deep` exits with 2. These figures add no finding: their false positive rate on human text is not measured yet. The MCP tool `lint_text` takes `deep: true` for the same figures. `FILE` can be `-` for standard input. `lint` and `compare` exit with 1 when they report an `error`, and with 2 on a usage error.

Without `--register` or `--tur`, yontu guesses the register from the content and falls back to `notr`, where every style rule is `info`.

Project settings go in `.yontu.json` (keys `register`, `tur`, `enable`, `rules`, `terimler`). `terimler` is the project glossary: with `[{"terim": "dağıtım", "esdeger": ["deployment", "deploy"]}]`, a document that uses more than one of these terms gets an ST-39 finding at the first use of each term other than `dağıtım`. Silence a rule in place with `<!-- yontu-disable-next-line KS-01 -->`, or a range with `<!-- yontu-disable KS-01 -->` and `<!-- yontu-enable KS-01 -->`.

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

Run `yontu rules` for the full list and `yontu explain ID` for any rule.

## Limitations

- Not an AI detector. yontu reports patterns. A finding does not mean a text was machine-written, and a clean report does not mean it was not. Passing a detector is not a goal.
- Heuristics. The `ai-iz`, `stil` and `yogunluk` rules are regular expressions and counts over surface forms, with no morphological analysis (`--deep` only adds figures). Expect false positives, mostly at `info`.
- Partly calibrated. Sentence bands and density thresholds come from the literature and from review. Two calibration rounds measured every rule on human text in the `teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk` and `ui` registers ([docs/calibration.md](docs/calibration.md#first-round-2026-12-06), [second round](docs/calibration.md#second-round-2026-12-06)); other registers are not measured, and their rules stay at `info` or `warning`.
- No dictionary. The linter catches known misspellings, not every misspelling.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New rules need a source, an evidence label and fixtures. Turkish examples of clean human writing in any genre are the most useful contribution: they are what calibration needs.

## Credits

- Türk Dil Kurumu: Yazım Kuralları and Güncel Türkçe Sözlük.
- [turkish-humanify](https://github.com/durmazoguzhan/turkish-humanify) by Oguzhan Durmaz (MIT) and [turkce-humanizer](https://github.com/bushrabeg/turkce-humanizer) by bushrabeg (MIT), whose ideas were rewritten and checked against TDK.
- Wikipedia's "Signs of AI writing", for the structure of the pattern catalog.
- Full source list: `skills/yontu/references/kaynaklar.md`.

## License

MIT. See [LICENSE](LICENSE).
