# Changelog

## Unreleased

### Removed

* **cli:** drop the `trlint` console script and the `trlint-disable` comment prefix; use `yontu` and `yontu-disable`.

## [0.22.0](https://github.com/senrecep/yontu/compare/v0.21.0...v0.22.0) (2026-12-28)


### Added

* **cli:** compare --fail-on exits 1 on the chosen warnings ([#125](https://github.com/senrecep/yontu/issues/125)) ([1d36d43](https://github.com/senrecep/yontu/commit/1d36d43fa861736ab8ae921eedddd8f935e5401d))


### Fixed

* **compare:** catch three or more values and names that trade places ([#123](https://github.com/senrecep/yontu/issues/123)) ([06391a8](https://github.com/senrecep/yontu/commit/06391a8537258f513eb339617157d48ce35d69a7))
* **compare:** drop three false alarms found on real texts ([#127](https://github.com/senrecep/yontu/issues/127)) ([1160470](https://github.com/senrecep/yontu/commit/1160470aba55047869f4d4044bbc1f09bccbf678))

## [0.21.0](https://github.com/senrecep/yontu/compare/v0.20.3...v0.21.0) (2026-12-27)


### Added

* **cli:** compare --strict exits 1 on a warning ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))
* **cli:** lint several files, --strict, a GitHub Action and pre-commit hooks ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))
* **compare:** report meaning changes that keep every word count ([#121](https://github.com/senrecep/yontu/issues/121)) ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))

## [0.20.3](https://github.com/senrecep/yontu/compare/v0.20.2...v0.20.3) (2026-12-27)


### Fixed

* **skill:** startup log and foreign-spelling regexes no longer look like shell commands to the directory scanner ([8a71b88](https://github.com/senrecep/yontu/commit/8a71b8830473e26792eebfc93309c69069227b0b))

## [0.20.2](https://github.com/senrecep/yontu/compare/v0.20.1...v0.20.2) (2026-12-11)


### Fixed

* **mcp:** deep JSON is a parse error, errors do not echo long input, list arguments are capped ([bc9cb7d](https://github.com/senrecep/yontu/commit/bc9cb7d7ed0f21e1132ab31b3bdeaaaaa8f1985c))

## [0.20.1](https://github.com/senrecep/yontu/compare/v0.20.0...v0.20.1) (2026-12-11)


### Fixed

* **mcp:** a tools/call over HTTP stops at YONTU_HTTP_DEADLINE ([1bc2931](https://github.com/senrecep/yontu/commit/1bc29316d59c2cec7dee6219e074e1433bcf7710))


### Changed

* lint, fix, stats and compare stay linear on crafted long input ([982f109](https://github.com/senrecep/yontu/commit/982f1094f5a4eab741883e8cb5dd19e310781a32))

## [0.20.0](https://github.com/senrecep/yontu/compare/v0.19.0...v0.20.0) (2026-12-10)


### ⚠ BREAKING CHANGES

* **tdk:** rule id ST-41 is gone. A config that names it in enable or rules now exits 2 (bilinmeyen kural); name YZ-10 instead. The post-edit hook drops such a config whole and runs with none, so every other override in it is ignored until ST-41 is taken out. An inline <!-- yontu-disable ST-41 --> no longer silences anything; write YZ-10 there. The forms ST-41 reported (paylaşıcaz, gelicem) now come as tdk warnings, not stil notes, so --layer, --min-level and the hook's level setting see them differently.

### Added

* **ai-iz:** announcement, demonstration and padding families after the 0.19.0 report ([feaa807](https://github.com/senrecep/yontu/commit/feaa8074c8859a07feb4abcfeaf02e85d7b3953c))
* **tdk:** DA-01 reads pronoun + de by verb agreement ([a4a338b](https://github.com/senrecep/yontu/commit/a4a338b12ad284ab8351836f6e280632de508dd3))
* **tdk:** YZ-10 carries the whole spoken-future family; ST-41 retired ([deea6b8](https://github.com/senrecep/yontu/commit/deea6b84895fff9773319afb089e62e6e5f3fd60))


### Fixed

* **ai-iz:** AI-C16 starts its match at a word boundary ([648f308](https://github.com/senrecep/yontu/commit/648f308263527b860529beda3fe0efdf538349b2))
* **sadakat:** SD-07 iletisi neden uyarı olduğunu söyler; KS-12 rehberi şirket istisnasını yazar ([172af32](https://github.com/senrecep/yontu/commit/172af32d507b3545ed3d6c21e175672ebe524ad5))


### Changed

* the e-mail mask starts at the start of its run ([4d1e58f](https://github.com/senrecep/yontu/commit/4d1e58fe52b0fb903fac9c98949e43045f3afe78))

## [0.19.0](https://github.com/senrecep/yontu/compare/v0.18.0...v0.19.0) (2026-12-10)


### Added

* **tdk:** spoken future by verb stem, more pronouns in DA-01, DD-08 after an apostrophe ([678ede3](https://github.com/senrecep/yontu/commit/678ede36f2fc9f0747c32891e57be7d810423b31))


### Fixed

* **tdk:** read a long digit run before an apostrophe without crashing ([4885563](https://github.com/senrecep/yontu/commit/48855633184be02ae83bf732065431d95063ff35))

## [0.18.0](https://github.com/senrecep/yontu/compare/v0.17.0...v0.18.0) (2026-12-09)


### Added

* **tdk:** KS-12 zamire ve cins ada gelen ekte kesme ([15ae6f5](https://github.com/senrecep/yontu/commit/15ae6f53cc1d1fce42bcdf7be70c935fac87ce8f))
* **yogunluk:** YS-A95 ve YS-A96 genişler, varsayılan açık ([a2343af](https://github.com/senrecep/yontu/commit/a2343af9e770a54f82103032a4354f3411f42f1f))


### Fixed

* **mcp:** enable içinde "all" her kapalı kuralı açar ([0461a6d](https://github.com/senrecep/yontu/commit/0461a6d4c67a930e812f3d766109b203ebf5ecea))
* **sadakat:** yazım düzeltmesi yeni bağ ya da olumsuzluk sayılmaz ([82da292](https://github.com/senrecep/yontu/commit/82da292f4d69f57634c7c69fce953f97a93dd33f))

## [0.17.0](https://github.com/senrecep/yontu/compare/v0.16.1...v0.17.0) (2026-12-09)


### Added

* **ai-iz:** AI-A1C tek "kritik/hayati önem taşır" kalıbı ([d8ce3b4](https://github.com/senrecep/yontu/commit/d8ce3b45628d954762c7e3eed2785f33fc797301))
* **tdk:** DA-01 zamire bitişik yazılan "de" bağlacı ([1ec7290](https://github.com/senrecep/yontu/commit/1ec7290b2c866ae48e57f3cd66ab7d1cc3658a24))
* **tdk:** YZ-10 ve ST-41 söylendiği gibi yazılan gelecek zaman eki ([c3e2ac3](https://github.com/senrecep/yontu/commit/c3e2ac38e0395fb7e62fad244513eac6700fd14b))
* **yogunluk:** YS-A95 ve YS-A96 varsayılan kapalı hafif fiil kalıpları ([375b783](https://github.com/senrecep/yontu/commit/375b7836617797e3fd673220f1a56a23b9ade5b1))


### Fixed

* **ai-iz:** AI-B12 "Bu, ... anlamına gelir" biçimini yakalar ([768ac22](https://github.com/senrecep/yontu/commit/768ac22593bb1740e2effadcfb90001e51f3b962))

## [0.16.1](https://github.com/senrecep/yontu/compare/v0.16.0...v0.16.1) (2026-12-09)


### Fixed

* **lint:** çünki is a misspelling of çünkü ([ef38981](https://github.com/senrecep/yontu/commit/ef3898158b79b070be3666abc28e57063c2059fd))
* **mcp:** answer an oversized request before closing the connection ([f3f8c67](https://github.com/senrecep/yontu/commit/f3f8c6702e8aac3831416d6da1adc90b51191733))
* **plugin:** English listing text for yontu and yontu-lite ([718ace7](https://github.com/senrecep/yontu/commit/718ace72f593ab2abbeafb621edbaaef5c73c634))

## [0.16.0](https://github.com/senrecep/yontu/compare/v0.15.0...v0.16.0) (2026-12-09)


### Added

* **deploy:** container for the hosted MCP server ([126a5c7](https://github.com/senrecep/yontu/commit/126a5c7f46ad027daf65fb2ef11c8ed7c2708dca))
* **mcp:** Streamable HTTP transport (yontu mcp --http) ([9629dbf](https://github.com/senrecep/yontu/commit/9629dbfb2a8ce48e57e7643260f4d754125a5631))
* **plugin:** hooks and MCP server that Codex can run, Agent Plugins manifests, Copilot hook files ([35d20f4](https://github.com/senrecep/yontu/commit/35d20f48b90cc62be1dbad9c547da334568c1409))


### Changed

* **lint:** linear masking and quote search on crafted text ([39a773f](https://github.com/senrecep/yontu/commit/39a773fa9b880c86ce21a0ad694d2f4151f1f427))

## [0.15.0](https://github.com/senrecep/yontu/compare/v0.14.0...v0.15.0) (2026-12-09)


### Added

* **release:** attach one zip per plugin folder for claude.ai's Upload plugin ([ceb2704](https://github.com/senrecep/yontu/commit/ceb2704443d3d17960c09ccd6bfab83f1a801926))

## [0.14.0](https://github.com/senrecep/yontu/compare/v0.13.0...v0.14.0) (2026-12-09)


### Added

* **plugin:** one self-contained folder per plugin under plugins/ ([1d9b3c2](https://github.com/senrecep/yontu/commit/1d9b3c26ae2ff556a00cf5b87a8778d08f7399a9))

## [0.13.0](https://github.com/senrecep/yontu/compare/v0.12.0...v0.13.0) (2026-12-07)


### Added

* **site:** JSON-LD for yontu-english, llms.txt and plainer intro text ([9ed9b08](https://github.com/senrecep/yontu/commit/9ed9b0844ff998043167bf05a718ca631c2020bb))


### Fixed

* **fidelity:** compare flags a changed day inside a year (3 Mart 2024 -&gt; 4 Mart 2024) ([0a26ccd](https://github.com/senrecep/yontu/commit/0a26ccd589361039e66dfb4a7fb57790168b2350))
* point package and registry homepages at the website ([34f65df](https://github.com/senrecep/yontu/commit/34f65dfc29180d54a334b22f488a05d959863753))
* **site:** registry links name one server, sameAs keeps only pages for people ([66855df](https://github.com/senrecep/yontu/commit/66855dfb3195b49b562b1119c72da2f681a92374))

## [0.12.0](https://github.com/senrecep/yontu/compare/v0.11.0...v0.12.0) (2026-12-07)


### Added

* **contracts:** allow yontu.hook stop_text, stop_active and stop_output ([dac3f7f](https://github.com/senrecep/yontu/commit/dac3f7f7f4430e73b62631cf0f77668b9b14eeb4))
* **english:** --lang-report and the lang_report MCP tool ([c37b336](https://github.com/senrecep/yontu/commit/c37b3364720b2f922d71c554162d9fc370329256))
* **english:** MCP prompts humanize and tighten ([979ac61](https://github.com/senrecep/yontu/commit/979ac613d253cd0f87c23f2cdaed0dd5945c96c8))
* **english:** one guide per genre and the genre checklist ([935339a](https://github.com/senrecep/yontu/commit/935339a137fbcf17cb6426f0cd3cfcfb2a5925a6))
* **english:** safe autofix for four wordy phrases (--fix, --write, fix_text) ([6ad4a11](https://github.com/senrecep/yontu/commit/6ad4a11c42bf6e1e9e6702527a0ee922aff4d24f))
* **english:** slash commands /yontu-english:humanize and /yontu-english:lint ([85de11e](https://github.com/senrecep/yontu/commit/85de11e599bceb9f533acdf06b5b3dd75bd134f9))
* **english:** Stop hook in the plugin and hook files for other agents ([23c5511](https://github.com/senrecep/yontu/commit/23c5511b41e0a48fffa4e5f3f09ad0fa740279c9))
* **mcp:** Server takes prompt_text so another package can serve prompts ([ec35447](https://github.com/senrecep/yontu/commit/ec3544788da2e6c926c900d9b5c95da5a4482693))

## [0.11.0](https://github.com/senrecep/yontu/compare/v0.10.0...v0.11.0) (2026-12-06)


### Added

* **yontu:** six ai-iz rules mined from the calibration corpora (AI-C19 to AI-C25, without AI-C22) ([#63](https://github.com/senrecep/yontu/issues/63)) ([1d538e9](https://github.com/senrecep/yontu/commit/1d538e9a82ae2b23bb9aaaa62607182843b247e3))


### Fixed

* **calibration:** Turkish blog prompts matched to the human developer blogs ([#62](https://github.com/senrecep/yontu/issues/62)) ([a6f5601](https://github.com/senrecep/yontu/commit/a6f56019aa6978d9eb7b56f0b3f6af69775c6331))

## [0.10.0](https://github.com/senrecep/yontu/compare/v0.9.0...v0.10.0) (2026-12-06)


### Added

* **english:** four more mined rules (EAI-14 to EAI-17) ([#60](https://github.com/senrecep/yontu/issues/60)) ([9021df5](https://github.com/senrecep/yontu/commit/9021df52c92d60e1ac11ea01d0dc3106586c41db))

## [0.9.0](https://github.com/senrecep/yontu/compare/v0.8.0...v0.9.0) (2026-12-06)


### Added

* **english:** two rules mined from the calibration corpus (EAI-12, EAI-13) ([#58](https://github.com/senrecep/yontu/issues/58)) ([fc1a9ee](https://github.com/senrecep/yontu/commit/fc1a9ee70a2e8731c1b7d120daf3bc3d9c5cb1b4))

## [0.8.0](https://github.com/senrecep/yontu/compare/v0.7.0...v0.8.0) (2026-12-06)


### Added

* **calibration:** English calibration corpus and first measurement ([#56](https://github.com/senrecep/yontu/issues/56)) ([8e1b293](https://github.com/senrecep/yontu/commit/8e1b29347ba12495845e873ff849babe9d3d1fca))

## [0.7.0](https://github.com/senrecep/yontu/compare/v0.6.0...v0.7.0) (2026-12-06)


### Added

* **hook:** AI-E15 session template repetition in the stop hook ([#51](https://github.com/senrecep/yontu/issues/51)) ([f655974](https://github.com/senrecep/yontu/commit/f655974c9962be72cf0664f3d391862e8416f57c))
* **metrics:** lint --deep with morphological figures from zeyrek ([#53](https://github.com/senrecep/yontu/issues/53)) ([205378d](https://github.com/senrecep/yontu/commit/205378d65e2a05a7e3311fed432258687d122685))
* **rules:** ST-39 project glossary and ST-40 mixed suffix spelling ([#52](https://github.com/senrecep/yontu/issues/52)) ([914078a](https://github.com/senrecep/yontu/commit/914078a7517477a2103077bdd960c168b5e6a94e))

## [0.6.0](https://github.com/senrecep/yontu/compare/v0.5.0...v0.6.0) (2026-12-06)


### Added

* **rules:** BK-23 compounds TDK writes apart, from the dictionary index ([#49](https://github.com/senrecep/yontu/issues/49)) ([75f5a58](https://github.com/senrecep/yontu/commit/75f5a58c09041d775e14ac1e1d6aa39244a5236f))

## [0.5.0](https://github.com/senrecep/yontu/compare/v0.4.1...v0.5.0) (2026-12-06)


### Added

* **rules:** DZ-09 circumflex pairs from the TDK dictionary index ([#47](https://github.com/senrecep/yontu/issues/47)) ([bafa01e](https://github.com/senrecep/yontu/commit/bafa01e0f41464e410ba32bd0ad6fac728b9550f))

## [0.4.1](https://github.com/senrecep/yontu/compare/v0.4.0...v0.4.1) (2026-12-06)


### Fixed

* **rules:** DD-07 reads English -er words and spelled-out acronyms ([#43](https://github.com/senrecep/yontu/issues/43)) ([1ed5d84](https://github.com/senrecep/yontu/commit/1ed5d84b13a3b1642898cff07de3be5ad041ccff))
* **rules:** first Turkish calibration round (teknik, commit) ([#40](https://github.com/senrecep/yontu/issues/40)) ([5f4d9d1](https://github.com/senrecep/yontu/commit/5f4d9d194653d39cf035779a3695404f3bfc487a))
* **rules:** second calibration round (akademik, haber, blog, hukuk, ui) ([#44](https://github.com/senrecep/yontu/issues/44)) ([145b262](https://github.com/senrecep/yontu/commit/145b262f7ca86926006f78a3ce6b71c0d429c449))

## [0.4.0](https://github.com/senrecep/yontu/compare/v0.3.0...v0.4.0) (2026-12-05)


### Added

* **contracts:** add SEAM_API and the import allowlist for sibling packages ([#14](https://github.com/senrecep/yontu/issues/14)) ([01a8d3b](https://github.com/senrecep/yontu/commit/01a8d3bd5c9e21dc32f1a9874d3337d68a277da9))
* **mcp:** open the MCP transport and hook helpers to other language packages ([#19](https://github.com/senrecep/yontu/issues/19)) ([065faa4](https://github.com/senrecep/yontu/commit/065faa45485d23128f5fd8d4aea3f19ea1770b3c))
* **skill:** point English text from the yontu description to yontu-english ([#23](https://github.com/senrecep/yontu/issues/23)) ([8f4c759](https://github.com/senrecep/yontu/commit/8f4c759003707d873fd532ddaee48d5ddcb278be))


### Fixed

* **hook:** gate on the linter's sentence languages, not a file-level share ([#26](https://github.com/senrecep/yontu/issues/26)) ([94438d1](https://github.com/senrecep/yontu/commit/94438d1ea20f0d186d16ce83076920f72803cf39))
* **hook:** tighter Turkish gate for English files, ASCII Turkish back, hook time bounded ([#29](https://github.com/senrecep/yontu/issues/29)) ([08f912d](https://github.com/senrecep/yontu/commit/08f912dfa8269aa24db69d2a00611ee3a2484872))
* **lang:** a capital I opening an English word is no Turkish evidence ([#17](https://github.com/senrecep/yontu/issues/17)) ([fecfc72](https://github.com/senrecep/yontu/commit/fecfc72acd89cdfacf287f8d4caa0b681698186c))

## [0.3.0](https://github.com/senrecep/yontu/compare/v0.2.0...v0.3.0) (2026-12-04)


### Added

* **lang:** add the language report to the CLI, API and MCP server ([#11](https://github.com/senrecep/yontu/issues/11)) ([7323c96](https://github.com/senrecep/yontu/commit/7323c96836d90f3540ba7cf02ae5eec2595e04be))
* **lang:** label sentences TR, EN, MIXED or UNKNOWN ([#10](https://github.com/senrecep/yontu/issues/10)) ([f93bb31](https://github.com/senrecep/yontu/commit/f93bb318235d8941d0f3e4674f914ce4fdc40ff0))


### Fixed

* **lang:** stop capital It/In/If from counting as Turkish ([#9](https://github.com/senrecep/yontu/issues/9)) ([84c0635](https://github.com/senrecep/yontu/commit/84c06357a35456446ee84c8837a3b594ac1346b2))
* **tdk:** read English tech words by pronunciation in MI-02 and KS-07V ([#7](https://github.com/senrecep/yontu/issues/7)) ([7908349](https://github.com/senrecep/yontu/commit/79083490aba5c4c3876fa22d2619421de8a593cb))

## [0.2.0](https://github.com/senrecep/yontu/compare/v0.1.0...v0.2.0) (2026-11-06)


### Added

* **linter:** cut false positives and add rules for missed patterns ([727237d](https://github.com/senrecep/yontu/commit/727237d2aa2cffa86ba8238cc5387b96a2868e70))
* **site:** use chisel logo for mark, favicon and social card ([a7f8b85](https://github.com/senrecep/yontu/commit/a7f8b8541d8eb3c8cb133286b8a8b185a9ef1f7f))

## 0.1.0 (2026-11-06)


### Added

* **linter:** add stdlib Turkish linter, fidelity check, MCP server and hooks ([f3948bd](https://github.com/senrecep/yontu/commit/f3948bdf4a8b7f80b14672b19c8b60f037e36f4e))
* **plugin:** add Claude plugin, commands and agent integrations ([a097943](https://github.com/senrecep/yontu/commit/a097943a6c87a30cd586ff35ffa6ba7cc41218b1))
* **skill:** add yontu skill, style references and genre guides ([fdda655](https://github.com/senrecep/yontu/commit/fdda65539b7f5030000c58926144133a6deb084e))

## Initial feature set

Notes written by hand before the first release (0.1.0). release-please prepends every release entry above this section from conventional commits and adds the `# Changelog` title. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

### Added

- Agent skill `yontu`: `SKILL.md` with rewrite, review, write and concise modes, nine reference files (AI patterns, genres, TDK spelling and punctuation, connectives, sentence types, concision, over-correction, examples, sources) and one guide per genre under `references/turler/`. `SKILL.md` opens with a fixed checklist and a table that says which file to read when; `turler.md` is an index, so the agent reads only the guide for its genre.
- Linter with four layers: `tdk` (spelling and punctuation, each rule citing its TDK source), `ai-iz` (AI and translation patterns with `hakem` or `hipotez` evidence labels), `stil` (genre fit) and `yogunluk` (concision, always `info`).
- Safe autofix for deterministic `tdk` rules only (`lint --fix`, `--write`).
- 28 genre profiles under 17 registers, including `hukuk`. Selected with `--register` and `--tur`, or detected from the file name and content.
- Fidelity gate `yontu compare OLD NEW`: new numbers, dates, names, URLs or code are errors; dropped items, dropped claim words (garanti, ücretsiz, indirim, iade and similar), changes in negation, modality or evidence strength, and new first person or cause are warnings.
- Commands `stats`, `rules`, `explain` and `profiles`.
- Project config `.yontu.json` and inline `yontu-disable` / `yontu-enable` comments.
- Two console scripts, `yontu` and `trlint`, for the same CLI. Python 3.9+, standard library only, no network at runtime.
- MCP server `yontu mcp` (stdio) with 8 tools and 2 prompts. It lists `lint_text`, `compare_texts` and `get_style_guide` by default; `YONTU_MCP_TOOLS=full` lists all 8. `get_style_guide` takes a genre id or a reference name and returns a reference as a section list, then one section. `lint_text` returns trimmed findings unless `detail: true`.
- The wheel ships `SKILL.md` and every reference file, so `get_style_guide` works after `pip install`.
- Hooks (`yontu hook`) for post-edit or stop events, depending on the agent: Claude Code, Codex, Cursor, Gemini CLI, Copilot and Antigravity. See `integrations/README.md` for which event each agent gets. Off switches `YONTU_DISABLE=1` and `.yontu-ignore`.
- Claude Code marketplace with two plugins: `yontu` (skill, MCP server, hooks, commands) and `yontu-lite` (skill only). The slash commands set `disable-model-invocation`, so they stay out of the model's listing.
- Gemini CLI extension, MCP Registry `server.json`, and config files for 13 agents plus a generic `AGENTS.md` snippet under `integrations/`.
- `scripts/install.sh`: links or copies the skill into local agent folders. Dry run unless `--apply`. `--profile standard` also prints the hook config to merge by hand, `--profile full` the hook and MCP configs.
- `docs/CONTEXT.md`: what yontu adds to an agent's context and when.

### Known issues

- Register detection without `--register` or `--tur` falls back to `notr` for most texts. Pass the genre when you know it.
- KS-03 (apostrophe before `-lI`, `-cI`, `-sIz`) is an `error` only for the names in `ozel_adlar.json`. Other capitalized words go to KS-03B, an `error` without autofix that is lowered to `warning` in `sohbet`, `teknik` and `commit`. The Stop hook lints replies as `sohbet`, so a misspelled unlisted Turkish name in mid-sentence passes it. KS-03S catches the sentence-initial case as a `warning`.
- KS-11 is an `error` only on document nouns (madde, fıkra, bent, ek, bölüm, sayfa and similar). Other lowercase nouns go to KS-11B, a `warning` without autofix, because a brand written in lowercase keeps its apostrophe (yemeksepeti'nden).
- The Stop hook skips replies under 8 words and replies that are not mostly Turkish.
- AI-A5B ("Bu bağlamda,") and AI-A9 still run in `akademik`, where human writers use them too. They are `info` and wait for calibration.
- AI-L3B flags "bu yolculukta öğrendiğim" even when the journey is literal.
- ST-31 flags superlatives that are not claims ("En iyi sonuç için", "en taze hâliyle"). It is `info`.
- The rules added last (AI-A11, AI-D16, AI-D17, AI-D18, AI-L4, the second form of AI-B13) are `hipotez` and `info`. They were checked on test samples only.
- No `ai-iz` rule has the `veri` evidence label yet. Thresholds are not calibrated against a human corpus: the test fixtures hold 3 human-register reference texts per register, written for the project, far below the 50 that calibration needs.
