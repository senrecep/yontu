# Contributing

Issues and pull requests are welcome in English or Turkish.

## Setup

No dependencies. Python 3.9 or newer is enough. The optional `--deep` mode needs zeyrek (`pip install "zeyrek>=0.2.0"`, Python 3.10+); without it the zeyrek tests in `tests/test_derin.py` are skipped and the rest run.

```
git clone https://github.com/senrecep/yontu
cd yontu
python3 -m unittest discover -s tests
python3 -m unittest discover -s tests_en
```

Run both suites on the oldest supported Python too (3.9) before you open a pull request. If you change a plugin or marketplace file, run `claude plugin validate . --strict` from the repository root and `claude plugin validate plugins/<name> --strict --profile directory` for each plugin. The folders under `plugins/` carry generated copies of the skills and the engine: after a change to `skills/yontu` or `english/yontu-english`, run `python3 scripts/build-plugins.py` and commit the result with the change. To run the tests before every commit, enable the repository hook once: `git config core.hooksPath .githooks`.

The CLI runs from the checkout without installing:

```
python3 skills/yontu/scripts/yontu lint FILE
```

## Layout

| Path | Contents |
|---|---|
| `skills/yontu/SKILL.md` | The skill: workflow, hard rules, output format |
| `skills/yontu/references/` | Reference files the agent reads on demand |
| `skills/yontu/references/turler/` | One guide per genre (tür); `turler.md` is the index |
| `skills/yontu/scripts/yontu/` | The Python package: engine, CLI, MCP server, hooks |
| `skills/yontu/scripts/yontu/data/` | `rules_tdk.json`, `rules_ai.json`, `lexicon.json` (concision), `profiles.json`, `ozel_adlar.json` (proper names for KS-03), `fiiller.json` (verb stems for YZ-10 and ST-41) |
| `tests/`, `tests/fixtures/` | unittest suite, human-register reference texts per genre, before and after pairs |
| `integrations/<agent>/` | Config and hook files per agent |
| `english/yontu-english/` | The English package yontu-english: engine, data, skill, server.json |
| `tests_en/`, `tests_en/fixtures/` | unittest suite for the English package |
| `contracts/` | The yontu names the English package may import (README.md allowlist) |

There is one copy of the Turkish code. `pyproject.toml` packages `skills/yontu/scripts/yontu` directly, with `SKILL.md` and `references/` inside the wheel. The English package has its own pyproject under `english/yontu-english/`.

## Adding or changing a rule

Each rule is a JSON object in `data/`. Before you open a pull request:

1. Give it a unique `id`, a `layer` (`tdk`, `ai-iz`, `stil` or `yogunluk`), a `level` and an `evidence` label.
2. Cite a `source`. A `tdk` rule must use `evidence: "kaynak"` and name the TDK Yazım Kılavuzu section or the Güncel Türkçe Sözlük entry. For a dictionary entry, add the date you checked it (`gts, 2026-11-05 sorgusu`).
3. Respect the level ceilings:
   - Only the `tdk` layer may use `error` or carry an autofix.
   - Autofix only where the rule is deterministic and false positives are near zero. Never autofix a dictionary redirect.
   - `hipotez` rules and every `yogunluk` rule stay at `info`. `hakem` rules go up to `warning` at most.
   - A rule moves above that ceiling only after calibration on human text (see [ROADMAP.md](ROADMAP.md)).
4. Add `examples.pos` (text the rule must catch) and `examples.neg` (text it must leave alone). Every rule needs at least one `pos` example. The suite checks both lists. A rule that reads the project config, such as ST-39 with the `terimler` glossary, puts the config its examples need in `test_config`.
5. Run the clean human-register fixtures in `tests/fixtures/insan/` and make sure the new rule does not fire there. A rule that flags clean text needs a narrower pattern or a lower level.
6. Write the `message` and `suggestion` in Turkish that passes `yontu lint --layer tdk` with no errors.

The code stays standard library only and makes no network calls at runtime.

### Dictionary pairs (DZ-09, BK-23)

DZ-09 (circumflex) and BK-23 (compounds written apart) are generated; do not edit their `map` by hand. To refresh them from the Güncel Türkçe Sözlük:

```
python3 scripts/tdk_sozluk.py --indir   # fetches the headword index into .cache/tdk/
python3 scripts/tdk_sozluk.py           # reports pairs added and removed, and pairs left out
python3 scripts/tdk_sozluk.py --yaz     # writes both rules and the snapshot date
```

BK-23 keeps only the pairs seen in real text: pass `--derlem DIR` (repeatable) with the local calibration corpora to choose them again. The corpus text is only read; the rule gets the pairs, never the text. Without `--derlem` the script keeps the pairs already in BK-23. Of about 15,800 compounds in the dictionary, most are terms nobody writes joined, and the rare ones gave most of the false alarms.

`python3 scripts/tdk_sozluk.py --fiil` writes `data/fiiller.json`: the stems of the `-mak`/`-mek` headwords, which YZ-10 and ST-41 use to tell a future written as said (`gelicem`, `beklicem`) from a noun of the same shape (`kucak`, `çabucak`), and the few headwords that still read as such a form (`sağlıcakla`), which the rules skip.

`.cache/` is ignored by git; never commit the index. A pair is left out when the form without the circumflex is a word of its own (`kar`), looks like a word plus a common ending (`askeri`), starts another word (`mekan`, `mekanik`) or is already in another rule. For compounds, a joined form is also left out when it reads as a stem plus endings (`aramal` in `aramalar`, `boşalan` from `boşalmak`, `kodadır`, `biranda`, `elişi`), with a rough vowel harmony check. Read the added pairs before you commit them, and run the clean fixtures as in step 5.

## Profiles and examples

Profiles live in `data/profiles.json`. A change to a threshold needs a reason: a measured source or a fixture that shows the problem.

Each genre has exactly one guide, `references/turler/<id>.md`, and a row in `turler.md`. A new genre needs both. The suite checks that every profile has its guide and that the examples in it pass the linter.

Before and after pairs (`references/ornekler.md`, `tests/fixtures/sadakat/`) must pass `yontu compare` with no errors. The "after" text may not add a fact, number, name, date, example or claim that the "before" text lacks.

## Releasing

Releases are automated with release-please. Commit messages on `main` use Conventional Commits (`feat:`, `fix:`, `perf:`; `feat!:` or a `BREAKING CHANGE:` footer for breaking changes). After each push, `.github/workflows/release.yml` opens or updates a release PR that bumps the version in every file (`scripts/check-versions.py` lists them and CI fails if they drift) and prepends the entry to `CHANGELOG.md`. Merging that PR tags `vX.Y.Z` for `yontu`, creates the GitHub release and publishes to PyPI and the MCP Registry, and attaches the wheel, sdist, `yontu-skill.zip` and `SHA256SUMS` to the release.

The first release is 0.1.0 through `"initial-version"` in `release-please-config.json`; later versions follow the commit types. A release PR made with the default `GITHUB_TOKEN` does not start CI; close and reopen it, or merge with admin rights. If a publish job fails, use "Re-run failed jobs"; "Re-run all jobs" skips publishing because the release already exists.

Before a release PR that bumps the minor version of `yontu` is merged, the maintainer runs the model drift measurement in `docs/calibration.md` (section Model drift).

The English package `yontu-english` lives under `english/yontu-english/` and has its own release: tag `yontu-english-vX.Y.Z`, changelog `english/yontu-english/CHANGELOG.md`, versions bumped in the files of that folder, in the `yontu-english` entry of `.claude-plugin/marketplace.json` and in `plugins/yontu-english/`. Its first version is 0.1.0 (`"initial-version"`), but release-please skips a package with no user-facing commits: the first English release needs a `feat:` or `fix:` commit under `english/yontu-english/`, or one with a `Release-As: 0.1.0` footer that touches only files under `english/yontu-english/` or `tests_en/`. release-please applies the footer to every package whose files the commit touches, so a footer commit that also edits a root file such as `AGENTS.md` or `.claude-plugin/marketplace.json` would set `yontu` to 0.1.0 too. Both packages share one release PR on the branch `release-please--branches--main`. The first push to `main` after the second package was added opens that PR and leaves the old single-package PR (#15, on `release-please--branches--main--components--yontu`) open: close it and remove its `autorelease: pending` label (`gh pr close 15 --comment "superseded by the combined release PR" && gh pr edit 15 --remove-label "autorelease: pending"`), or merge #15 before the second package lands. Later English `feat:` and `fix:` commits join the combined PR, so create the `pypi-english` environment and the PyPI publisher before the first such commit reaches `main`, and check it first with `npx release-please release-pr --dry-run`. The root package excludes that folder and `plugins/yontu-english` (`exclude-paths`), so English commits do not bump `yontu`. The English plugin's own files (hooks, commands, `.mcp.json`, README, `plugin.json`) live in `english/yontu-english/plugin/`; edit them there and run `scripts/build-plugins.py`, so the change counts as English. The shared PR means a `SEAM_API` change ships both at once. A change that touches both packages goes in two commits, one per package, so each changelog gets only its own entry. Shared files outside `english/yontu-english/` (`contracts/`, the marketplace entry, `.well-known/`, workflows) count toward `yontu`; give English-only changes there a `chore:`, `ci:` or `docs:` type so they bump nothing.

When a `yontu-english` release is created, the `*-english` jobs in `release.yml` run the two test suites, build the English wheel, sdist and `yontu-english-skill.zip`, smoke-test the wheel against a `yontu` wheel built from the same commit, wait until the `yontu` version that `english/yontu-english/pyproject.toml` requires is on PyPI, then publish to PyPI (environment `pypi-english`) and the MCP Registry (`english/yontu-english/server.json`) and attach the files to the release.

Manual release of `yontu-english`, when the workflow cannot publish (for example the first version, before the trusted publisher exists). The tag and the GitHub release still come from the release-please PR; the tools below live on the maintainer's machine, not in the package:

```
python -m build english/yontu-english --outdir dist-en
twine upload dist-en/*        # a PyPI API token scoped to yontu-english
sh scripts/package-skill.sh --skill yontu-english yontu-english-skill.zip
gh release upload yontu-english-v0.1.0 dist-en/* yontu-english-skill.zip
cd english/yontu-english && mcp-publisher login github && mcp-publisher publish
```

A manual first upload creates the PyPI project. Then add a trusted publisher in the project settings (workflow `release.yml`, environment `pypi-english`) and delete the API token. Check the release with `curl -s -o /dev/null -w '%{http_code}' https://pypi.org/pypi/yontu-english/json` (200), `gh release view yontu-english-v0.1.0` and `curl -s 'https://registry.modelcontextprotocol.io/v0/servers?search=io.github.senrecep/yontu-english'`.

One-time setup by the repository owner:

1. PyPI: add a pending publisher at https://pypi.org/manage/account/publishing/ with project `yontu`, owner `senrecep`, repository `yontu`, workflow `release.yml`, environment `pypi`.
2. PyPI: the same for `yontu-english`, with environment `pypi-english`. Skip it if the first version goes out by the manual path above; add a normal trusted publisher after that upload instead.
3. GitHub: create the environments `pypi`, `pypi-english` and `mcp-registry` (Settings > Environments). Both packages publish to the MCP Registry through `mcp-registry`. A required reviewer on `pypi` or `pypi-english` is optional and adds a manual approval before upload.
4. GitHub: turn on "Allow GitHub Actions to create and approve pull requests" (Settings > Actions > General). release-please cannot open its PR without it.

Listings in plugin and MCP directories (Anthropic, OpenAI, Cursor, Copilot, Cline, Glama and others) are covered in [docs/PUBLISHING.md](docs/PUBLISHING.md).

## Human text

The most useful contribution is clean Turkish text written by people, in any genre: abstracts, news, documentation, e-mails, UI strings, commit messages. Calibration needs at least 50 texts per register. Send only text you have the right to share, and say where it came from and when it was written; text from after 2022-11-30 cannot be used. Third-party text is never committed to this repository. It goes into the calibration corpus, which is published in [yontu-derlem](https://github.com/senrecep/yontu-derlem) when the text's license allows it (see `docs/calibration.md`).

## Writing style for this repository

Docs, messages and commit text follow the rules yontu enforces: plain words, no hype, no em dash inside a sentence, no bold-label bullet lists. Turkish text must pass `yontu lint`.

Commit messages use Conventional Commits, for example `fix(tdk): KS-02 dil adlarında kesme`.
