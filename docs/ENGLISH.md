# yontu English

[Türkçe](ENGLISH.tr.md)

![yontu English: Lints your agent's English. Keeps the facts in place.](../site/public/og-english.png)

This page summarizes the decisions behind yontu English, the second product in this repository. yontu, the Turkish humanizer and TDK linter, stays the main product. The website page is at <https://senrecep.github.io/yontu/english/>.

## What it is

yontu English is an offline, evidence-labelled AI-pattern and style linter for agent output in English, with a fidelity gate on rewrites. It is not an AI detector: a finding says a pattern is there, not who wrote the text.

The package lives in [english/yontu-english/](../english/yontu-english/README.md). It has 31 rules in three layers (`ai`, `style`, `density`), three registers (`docs`, `commit`, `blog`) plus `neutral` for text it cannot place, and ten genres under those registers (`--genre`), and `yontu-english compare OLD NEW` fails a rewrite that adds a number, date, name, URL or code span or changes the number of negations. It ships a CLI, an MCP server, a post-edit hook, a Stop hook and a plugin with two slash commands. The MCP server runs on stdio or over Streamable HTTP (`yontu-english mcp --http`) and serves the prompts `humanize` and `tighten`. On stdio it lists `lint_text`, `compare_texts` and `get_style_guide`, and all 9 tools with `YONTU_ENGLISH_MCP_TOOLS=full`; over HTTP it lists all 9. A hosted copy runs at `https://yontu.senrecep.com/en/mcp` with no sign-in. The plugin installs in Claude Code (`/plugin marketplace add senrecep/yontu`, then `/plugin install yontu-english@yontu`), in Codex (`codex plugin marketplace add senrecep/yontu`, then `codex plugin add yontu-english@yontu`) and in Copilot CLI (`copilot plugin marketplace add senrecep/yontu`, then `copilot plugin install yontu-english@yontu`). It is also on PyPI: `pipx install yontu-english`.

## Name

The display name is "yontu English", with the brand in lower case. Every identifier is `yontu-english`: the PyPI distribution, the CLI command, the skill, the Claude Code plugin and the MCP server name. The MCP Registry entry is `io.github.senrecep/yontu-english`. The import package is `yontu_english`.

The configuration file (`.yontu-english.json`) and the suppression comments (`<!-- yontu-english-disable -->` and its variants) have their own names. In a file that mixes Turkish and English, a comment meant for one linter must not silence the other.

Names that were considered and dropped: a separate brand name for the English tool, and `yontu-en`, which reads like a profile of yontu rather than a product.

## One repository, two packages

yontu English is a second package in the same repository, not a separate repository. It has its own version. Its changelog is [english/yontu-english/CHANGELOG.md](../english/yontu-english/CHANGELOG.md), and release-please tags its releases as `yontu-english-vX.Y.Z`, from 0.1.0 on. It imports from `yontu` only the names listed in [contracts/README.md](../contracts/README.md), so the rule runner, the MCP transport and the hook helpers exist once. Someone who installs yontu English also installs the Turkish data; that cost is small. The packages split into two repositories only if their contributors or release pace drift apart.

## Turkish first

The English work started only after the Turkish side could tell the language of each sentence. That report is documented in [lang-report.md](lang-report.md). Both linters read the same report: yontu checks Turkish sentences, yontu English checks English ones, and the two can run on the same file.

## Scope

Grammar and spelling are out of scope: articles, prepositions, agreement and tense are not checked. Harper or LanguageTool do that work. If English grammar ever comes into scope, it waits until the Turkish product passes its "Turkish done" gate, described in [calibration.md](calibration.md).

## Rule levels

No English rule is an error. Rules in the `ai` layer are at most a warning and are never fixed automatically. The only autofix is in the `density` layer: `yontu-english lint FILE --fix` (or the MCP tool `fix_text`) shortens four wordy phrases, "due to the fact that", "for the purpose of", "at this point in time", and "in order to" where it opens a clause. Before each fix it runs the fidelity gate on the sentence, which checks numbers, names, negation and modality, and skips the fix if anything changed. The agent or the writer makes every other change. Each rule carries an evidence label. A rule whose pattern has not been tested stays at info. A rule whose pattern a reviewed source confirms can reach warning; today one rule does, the check for chatbot reply text left in a document. The label that means "measured on our own benchmark" is given only after that benchmark exists and the rule passes it.

## How rules are measured

The measurement method is fixed before any result is published:

- No third-party corpus text enters the repository. A download script fetches each corpus from a fixed URL with a checksum and keeps it outside the repository. Only the script and aggregate measures are committed.
- For each rule, the report gives how often it fires per 1,000 words in human text and in model text, and the ratio of the two. That ratio is called separation, not recall. Recall is reported only on a subset where people marked the target patterns by hand.
- An untested rule rises above info, and any rule earns the measured label, only if it stays under the same warning limit as the Turkish calibration in [ROADMAP.md](../ROADMAP.md), both for native writers and for writers whose first language is not English.
- Register thresholds come from the distribution in human text, are then frozen, and are reported on a held-out part of the corpus.
- In the blind review, raters do not know the source of a text or which rule flagged it. A language model does not write reference labels or decide false positives.
- Each `ai` rule is measured again in every release. A pattern that models stop overusing is retired.

The first measurement is published in [calibration.md](calibration.md#english-round-2026-12-06): 738 human texts against 1,049 answers from 7 model families. No rule publishes findings above the warning limit for either group of writers, and on the raw rate only EDN-01 (wordy phrases) goes over it, so it stays at info. The current `ai` rules barely fire on 2026 model text. Six rules mined from the corpus's development part, EAI-12 to EAI-17, separate model text weakly on the held-out part (AUC 0.52 to 0.61; see [the first](calibration.md#english-rules-mined-2026-12-07) and [the second round](calibration.md#second-round-2026-12-07)); they stay at info until the blind review. No rule has the measured label yet, because the blind review by people is still open. The corpus is published in [yontu-derlem](https://github.com/senrecep/yontu-derlem).
