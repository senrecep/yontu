# Changelog

## [0.12.1](https://github.com/senrecep/yontu/compare/yontu-english-v0.12.0...yontu-english-v0.12.1) (2026-12-28)


### Fixed

* **english:** require yontu 0.22.0 so an upgrade brings the multi-value swap fix ([466216e](https://github.com/senrecep/yontu/commit/466216e92819d3554370896ce9dae2bcf26690a0))

## [0.12.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.11.0...yontu-english-v0.12.0) (2026-12-28)


### Added

* **cli:** compare --fail-on exits 1 on the chosen warnings ([#125](https://github.com/senrecep/yontu/issues/125)) ([1d36d43](https://github.com/senrecep/yontu/commit/1d36d43fa861736ab8ae921eedddd8f935e5401d))


### Fixed

* **compare:** catch three or more values and names that trade places ([#123](https://github.com/senrecep/yontu/issues/123)) ([06391a8](https://github.com/senrecep/yontu/commit/06391a8537258f513eb339617157d48ce35d69a7))
* **compare:** drop three false alarms found on real texts ([#127](https://github.com/senrecep/yontu/issues/127)) ([1160470](https://github.com/senrecep/yontu/commit/1160470aba55047869f4d4044bbc1f09bccbf678))

## [0.11.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.10.1...yontu-english-v0.11.0) (2026-12-27)


### Added

* **cli:** compare --strict exits 1 on a warning ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))
* **cli:** lint several files, --strict, a GitHub Action and pre-commit hooks ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))
* **compare:** report meaning changes that keep every word count ([#121](https://github.com/senrecep/yontu/issues/121)) ([2441842](https://github.com/senrecep/yontu/commit/244184243d9b53b010e60764770894d59bd4bcd2))

## [0.10.1](https://github.com/senrecep/yontu/compare/yontu-english-v0.10.0...yontu-english-v0.10.1) (2026-12-11)


### Changed

* **english:** lint, fix and compare stay linear on crafted long input ([7126d05](https://github.com/senrecep/yontu/commit/7126d05ba7d56757d97a76d2c6ee248fdefd67bc))

## [0.10.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.9.0...yontu-english-v0.10.0) (2026-12-10)


### Added

* **english:** key EAI-19 families on their head and widen EAI-01 after the 0.9.0 report ([c7c1dfd](https://github.com/senrecep/yontu/commit/c7c1dfd2c84fbf40516bc8e9effaf072f9255105))
* **english:** widen EAI-19 and EAI-07; compare reads negation by sentence and prefix ([c3ea84c](https://github.com/senrecep/yontu/commit/c3ea84cd75d78dfc5fa49e81a3ffb92f396a63b8))


### Fixed

* **english:** take the pronoun "I" out of the Turkish evidence of a sentence ([2d40e39](https://github.com/senrecep/yontu/commit/2d40e3951d350b5ba07e419cc5eacbf31466e29c))

## [0.9.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.8.0...yontu-english-v0.9.0) (2026-12-10)


### Added

* **english:** read EAI-01 and EAI-19 as families after the 0.8.0 tester report ([790e73e](https://github.com/senrecep/yontu/commit/790e73ea4ecae606f8aaa15bf45d489cd54d80ee))

## [0.8.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.7.0...yontu-english-v0.8.0) (2026-12-09)


### Added

* **english:** widen EAI-01, EAI-11 and EAI-19 after the 0.7.0 tester report ([7e33f6e](https://github.com/senrecep/yontu/commit/7e33f6e1ab20c3825487765bfb503239f97bacfd))


### Fixed

* **english:** enable accepts "all" ([749851a](https://github.com/senrecep/yontu/commit/749851a70ad2514f0a081121683c004d6e7e9c7d))

## [0.7.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.6.1...yontu-english-v0.7.0) (2026-12-09)


### Added

* **english:** EAI-18 flags a single "isn't just X, it's Y" in blog posts ([572420d](https://github.com/senrecep/yontu/commit/572420dbd7ea91a0427c02837d814d2615fc6a35))
* **english:** EAI-19 marks a chatbot sign-off or praise for the question ([952aa07](https://github.com/senrecep/yontu/commit/952aa07dccdcfebcd873392cc34da848d96b641b))


### Fixed

* **english:** docs and commit guides no longer promise EAI-09 catches "let me know" ([636329c](https://github.com/senrecep/yontu/commit/636329cdab3e3120d54b360982b3fb8a249a5339))

## [0.6.1](https://github.com/senrecep/yontu/compare/yontu-english-v0.6.0...yontu-english-v0.6.1) (2026-12-09)


### Fixed

* **english:** negative parallelism with a dash, and the compare_texts description ([fbd11b0](https://github.com/senrecep/yontu/commit/fbd11b03c40858eb23cd98fa98cc6c6341e271d1))

## [0.6.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.5.0...yontu-english-v0.6.0) (2026-12-09)


### Added

* **english:** plugin hooks and MCP server that Codex can run, plus Copilot hook files ([821e63d](https://github.com/senrecep/yontu/commit/821e63d1de2c044295716984b2a448e67f486b6a))
* **english:** yontu-english mcp --http ([98ccd19](https://github.com/senrecep/yontu/commit/98ccd195c5f59431c41f2c99debc95e198e3df00))


### Changed

* **english:** linear quote search in mixed_quotes ([8e5b12a](https://github.com/senrecep/yontu/commit/8e5b12a23019e5b1f36bf11c96d20195199520e2))

## [0.5.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.4.1...yontu-english-v0.5.0) (2026-12-09)


### Added

* **english:** ship yontu-english as a self-contained plugin folder ([4fb423a](https://github.com/senrecep/yontu/commit/4fb423abf5ffa632daec62d733d53c95259b4929))

## [0.4.1](https://github.com/senrecep/yontu/compare/yontu-english-v0.4.0...yontu-english-v0.4.1) (2026-12-07)


### Fixed

* **english:** compare flags a changed day inside a year (March 3, 2024 -&gt; March 4, 2024) ([14e73ef](https://github.com/senrecep/yontu/commit/14e73efaf6f6714c0886114f1c5fe271266471d8))
* point package and registry homepages at the website ([34f65df](https://github.com/senrecep/yontu/commit/34f65dfc29180d54a334b22f488a05d959863753))

## [0.4.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.3.0...yontu-english-v0.4.0) (2026-12-07)


### ⚠ BREAKING CHANGES

* **english:** stats JSON key tur is now genre

### Added

* **english:** --lang-report and the lang_report MCP tool ([c37b336](https://github.com/senrecep/yontu/commit/c37b3364720b2f922d71c554162d9fc370329256))
* **english:** genres for lint, stats, profiles and the MCP server ([5ade8d0](https://github.com/senrecep/yontu/commit/5ade8d01cc4873f503cab73b23460cde0e3ab5ec))
* **english:** MCP prompts humanize and tighten ([979ac61](https://github.com/senrecep/yontu/commit/979ac613d253cd0f87c23f2cdaed0dd5945c96c8))
* **english:** one guide per genre and the genre checklist ([935339a](https://github.com/senrecep/yontu/commit/935339a137fbcf17cb6426f0cd3cfcfb2a5925a6))
* **english:** safe autofix for four wordy phrases (--fix, --write, fix_text) ([6ad4a11](https://github.com/senrecep/yontu/commit/6ad4a11c42bf6e1e9e6702527a0ee922aff4d24f))
* **english:** slash commands /yontu-english:humanize and /yontu-english:lint ([85de11e](https://github.com/senrecep/yontu/commit/85de11e599bceb9f533acdf06b5b3dd75bd134f9))
* **english:** Stop hook for the last reply ([0a8288e](https://github.com/senrecep/yontu/commit/0a8288e6dacc7e63444165c966dfb130fe925b4e))
* **mcp:** Server takes prompt_text so another package can serve prompts ([ec35447](https://github.com/senrecep/yontu/commit/ec3544788da2e6c926c900d9b5c95da5a4482693))


### Fixed

* **english:** in order to after inline code is no clause start ([131e18a](https://github.com/senrecep/yontu/commit/131e18a2ab535755df8c1c01856268a67736fe01))
* **english:** stop hook catches a bare sign-off, mention masks stop at a sentence end ([37ba033](https://github.com/senrecep/yontu/commit/37ba0336498146bf1b763ff8cde9688eacffceb3))

## [0.3.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.2.0...yontu-english-v0.3.0) (2026-12-06)


### Added

* **english:** four more mined rules (EAI-14 to EAI-17) ([#60](https://github.com/senrecep/yontu/issues/60)) ([9021df5](https://github.com/senrecep/yontu/commit/9021df52c92d60e1ac11ea01d0dc3106586c41db))

## [0.2.0](https://github.com/senrecep/yontu/compare/yontu-english-v0.1.0...yontu-english-v0.2.0) (2026-12-06)


### Added

* **english:** two rules mined from the calibration corpus (EAI-12, EAI-13) ([#58](https://github.com/senrecep/yontu/issues/58)) ([fc1a9ee](https://github.com/senrecep/yontu/commit/fc1a9ee70a2e8731c1b7d120daf3bc3d9c5cb1b4))

## 0.1.0 (2026-12-05)


### Miscellaneous

* **english:** first release ([#34](https://github.com/senrecep/yontu/issues/34)) ([13e9a08](https://github.com/senrecep/yontu/commit/13e9a08549a3260ccaa337f716e43266fac99403))
