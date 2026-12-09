# yontu: agent guide

Turkish humanizer and TDK linter. An agent skill, an offline Python CLI (`yontu`), a stdio MCP server and hooks. Standard library only, Python 3.9+. [CONTRIBUTING.md](CONTRIBUTING.md) has the full contributor rules; this file is the short version for coding agents.

## Layout

| Path | Contents |
|---|---|
| `skills/yontu/SKILL.md` | The skill: checklist, hard rules, output format |
| `skills/yontu/references/` | Reference files read on demand; `turler/` holds one guide per genre (tür) |
| `skills/yontu/scripts/yontu/` | The package: `engine.py`, `cli.py`, `mcp.py`, `mcp_http.py` (`yontu mcp --http`), `hook.py`, `fidelity.py`, `metrics.py`, `profiller.py`, `textutil.py`, `paths.py` |
| `skills/yontu/scripts/yontu/data/` | `rules_tdk.json`, `rules_ai.json`, `lexicon.json`, `profiles.json`, `ozel_adlar.json` |
| `contracts/` | Seams for packages built on yontu: import allowlist, `SEAM_API`, finding and compare schemas, level policy (`contracts/README.md`) |
| `english/yontu-english/` | The English package `yontu-english` (the source of the `yontu-english` plugin): `pyproject.toml`, `README.md` (the PyPI page), `SKILL.md`, `server.json`, `plugin/` (the hand-written files of the `yontu-english` plugin: `.claude-plugin/plugin.json`, the Agent Plugins `plugin.json` and `mcp.json`, hooks, the Codex copy of the hooks in `com.openai/hooks/`, the Copilot copy of the post-edit hook and the commands in `com.github.copilot/`, `.mcp.json`, the slash commands, its README), `references/` (`ai-patterns.md`, the source record of the `ai` rules, and one guide per register: `docs.md`, `commit.md`, `blog.md`; `genres.md` and one guide per genre in `genres/`), `scripts/yontu_english/`. It imports from `yontu` only the names in `contracts/README.md` |
| `english/yontu-english/scripts/yontu_english/` | `engine.py`, `cli.py`, `mcp.py` (on `yontu.mcp.Server`), `hook.py` (post-edit and Stop, on `yontu.hook` helpers), `fidelity_en.py`, `stats_en.py`, `profiles_en.py`, `ozel_en.py`, `lang_en.py`, `paths.py`; `data/` holds `rules_en.json`, `lexicon_en.json`, `profiles_en.json` |
| `tests/` | unittest suite; `tests/ortak.py` holds shared paths and loaders |
| `tests/fixtures/` | `insan/` (human-register reference texts per genre), `sadakat/` (before and after pairs), `karisik/` (mixed Turkish and English texts, also read by the English suite), plus `tdk-ornekler.txt`, `yanlis-bicimler.txt`, `maskeleme.md`, AI-style samples |
| `tests_en/` | English suite; `tests_en/ortak_en.py` holds shared paths and loaders; `tests_en/fixtures/README.md` lists the English fixtures |
| `integrations/<agent>/` | Config and hook files per agent; status table in `integrations/README.md` |
| `.claude-plugin/marketplace.json` | The marketplace: one entry per folder in `plugins/` |
| `plugins/<name>/` | One self-contained plugin per folder (`yontu`, `yontu-lite`, `yontu-english`). In `yontu` and `yontu-lite` the hand-written files are `.claude-plugin/plugin.json` (Claude Code), the root `plugin.json` and `mcp.json` (the Agent Plugins 1.0 form that Codex and other agents read), `com.openai/hooks/hooks.json` (the hooks for Codex, with `${PLUGIN_ROOT}`), `com.github.copilot/` (the post-edit hook in Copilot's format and a copy of `commands/`, for Copilot CLI and VS Code; `tests/test_entegrasyon.py` keeps these in step with the Claude files), `README.md`, `hooks/`, `.mcp.json` and `commands/`; `scripts/build-plugins.py` writes `skills/`, `LICENSE` and `.claude-plugin/icon.png`. `plugins/yontu-english` is generated whole; its own files come from `english/yontu-english/plugin/`, so a change to them is an English change |
| `docs/research/` | Dated background notes, not rule sources. Fix spelling only; keep the findings as dated |

There is one hand-written copy of the code. `pyproject.toml` packages `skills/yontu/scripts/yontu` and ships `SKILL.md` and `references/` inside the wheel. `english/yontu-english/scripts/yontu` is a link to that folder, so copies of the English package (skill zip, `install.sh --copy`) carry yontu; the English wheel lists its packages and leaves it out. On a clone made without symlinks (`core.symlinks=false`, the Windows default) `scripts/yontu` is a plain text file: a repository checkout then falls back to `skills/yontu/scripts`, but a copied skill needs `pip install yontu`.

The plugin directory, claude.ai sync and `git-subdir` sources ship only a plugin's own folder and refuse links that leave it. So each folder under `plugins/` holds real copies of its skill and of the yontu engine, written by `python3 scripts/build-plugins.py`. Never edit those copies: change `skills/yontu` or `english/yontu-english`, then run the script and commit its output in the same commit. `tests/test_entegrasyon.py` runs `build-plugins.py --check` and fails on a stale copy. release-please bumps the version lines in the copies too (`release-please-config.json`).

## Commands

Run both suites on the newest and the oldest supported Python:

```
python3 -m unittest discover -s tests
python3 -m unittest discover -s tests_en
docker run --rm -v "$PWD":/w -w /w python:3.9-slim python -m unittest discover -s tests      # and -s tests_en
```

All must stay green (Turkish suite 451 tests, English suite 218 tests today). Run the CLI from the checkout without installing:

```
python3 skills/yontu/scripts/yontu lint FILE [--tur ID] [--layer tdk] [--format json]
python3 skills/yontu/scripts/yontu compare OLD NEW
python3 english/yontu-english/scripts/yontu_english lint FILE [--register docs] [--genre howto] [--layer ai] [--format json]
python3 english/yontu-english/scripts/yontu_english compare OLD NEW
```

Turkish text you write (docs, rule messages, fixtures) must pass `lint` with no errors. CI runs it on `README.tr.md`, `skills/yontu/SKILL.md` and `docs/ENGLISH.tr.md`. English text in `english/yontu-english/` must pass `yontu-english lint` with no warnings or errors; CI runs it on that package's `SKILL.md`, `README.md`, `references/*.md`, `plugin/README.md` and `plugin/commands/*.md`, and on `docs/ENGLISH.md`. After changing `.claude-plugin/` or `plugins/`, run `claude plugin validate . --strict` and, for each plugin, `claude plugin validate plugins/<name> --strict --profile directory`.

## Rule layers and limits

Each rule is a JSON object with a unique `id`, a `layer`, a `level` and an `evidence` label.

| Layer | Limit |
|---|---|
| `tdk` | The only layer that may be `error` or carry an autofix. Needs `evidence: "kaynak"` and a `source` naming the Yazım Kılavuzu section or Güncel Türkçe Sözlük entry (with the date checked) |
| `ai-iz` | At most `warning`, never fixed. `hipotez` stays at `info`; `hakem` goes up to `warning` |
| `stil` | At most `warning`, mostly `info`. Never fixed |
| `yogunluk` | Always `info`. Never fixed |

Autofix only where the rule is deterministic and false positives are near zero. Never autofix a dictionary redirect. A rule rises above its ceiling only after calibration on human text (see [ROADMAP.md](ROADMAP.md)). `tests/test_kurallar.py` enforces these limits.

English rules (`EAI-`, `EST-`, `EDN-` ids) use their own layers, with the same ceilings in `contracts/policy.json`. None is `error`. Only `density` rules may carry a `fixes` table (lowercased match to replacement; `fix_clause_start` keys are fixed only where they open a clause), and `engine.fix` skips any fix that fails `fidelity_en.compare` on its sentence. `tests_en/test_kurallar_en.py` checks every pair.

| Layer | Limit |
|---|---|
| `ai` | At most `warning`. `hipotez` stays at `info`; `hakem` goes up to `warning` |
| `style` | At most `warning`, `info` today |
| `density` | Always `info` |

Each English rule also has `model_era` (an open range like `2023+` or a closed one like `2023-2025`; `null` only for `style` and `density`), `first_seen` and `last_verified` (ISO dates) and `fp_risk` (`low`, `medium`, `high`). A Wikipedia `source` names its `oldid`. `tests_en/test_kurallar_en.py` enforces these fields.

Every rule needs `examples.pos` (text it must catch, at least one) and `examples.neg` (text it must leave alone). After a change, check that the clean files in `tests/fixtures/insan/` (Turkish) or `tests_en/fixtures/human/` (English, once the maintainer adds it) stay silent.

## Rules for changes

- No new dependencies in the core package. No network calls at runtime. A build-time script may use the network only if it is kept out of the runtime path.
- Keep the diff small. Do not refactor next to the change.
- A new genre needs a profile in `profiles.json`, a guide `references/turler/<id>.md` and a row in `references/turler.md`. An English genre needs an entry under `genres` in `profiles_en.json`, a guide `english/yontu-english/references/genres/<id>.md` with a `> Before:` and `After:` pair, a row in `references/genres.md` and the new file in the `files` list of `.well-known/agent-skills/index.json`; `tests_en/test_turler_en.py` and `tests/test_entegrasyon.py` check them.
- Before and after pairs (`references/ornekler.md`, `tests/fixtures/sadakat/`) must pass `yontu compare` with no errors. The "after" text may not add a fact, number, name, date, example or claim.
- Fixtures: one file per case, UTF-8, LF line endings. `insan/` holds human-register reference texts written for the project, not collected from third parties. Do not add machine-written text to it.
- When a fact changes (test count, rule count, agent status), update every doc that states it: `README.md`, `README.tr.md`, `integrations/README.md`, `CHANGELOG.md`.
- Repository prose follows yontu's own rules: plain words, no hype, no em dash inside a sentence, no bold-label bullet lists.
- Commits use Conventional Commits, for example `fix(tdk): KS-02 dil adlarında kesme`. Do not commit secrets or local agent state (`.omc/`, `.claude/settings.local.json`).
