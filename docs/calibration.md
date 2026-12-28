# Calibration

How yontu measures its Turkish rules against human text. The corpus is kept outside this repository and published in [yontu-derlem](https://github.com/senrecep/yontu-derlem). Only aggregate counts, the counter corpus prompts and the English source list enter this repository, under `docs/calibration/`.

The first round measured the `teknik` and `commit` registers, the second `akademik`, `haber`, `blog`, `hukuk` and `ui`. Other registers keep their current thresholds until they are measured, and the README says which registers are measured.

## Corpus

A corpus is a local directory with the texts and a `manifest.tsv`, tab separated, one row per text:

| Column | Meaning |
|---|---|
| `path` | file path relative to the corpus directory, UTF-8 |
| `register` | a register from `data/profiles.json`, given explicitly so nothing is guessed |
| `lang` | `tr`, or `en` for yontu English (see [English](#english)) |
| `source` | where the text came from, enough to find it again |
| `license` | the license or the written permission that allows local use |
| `date` | when the text was written, `YYYY-MM-DD`, before 2022-11-30 |
| `sha256` | SHA-256 of the file bytes |
| `native` | whether the author writes the language natively: `yes` or `no`, required for `en`, optional for `tr` |

`scripts/calibrate.py` refuses the whole manifest when a row has an empty field other than `native`, an unknown register, a date that is missing, malformed or not before 2022-11-30 (the release of ChatGPT), a hash that does not match the file, or a text listed twice. A text without a date never enters the corpus.

### English

A manifest whose `lang` is `en` is measured with yontu English (`english/yontu-english/`): its `lint()`, its rules and its registers (`docs`, `commit`, `blog`) instead of yontu's. The raw rate runs each rule through the English `Context`, after the same NFC, line ending and commit comment steps `lint()` takes. A manifest holds one language; `scripts/calibrate.py` refuses a manifest that mixes `tr` and `en`, any other `lang`, an `en` row whose `native` is not `yes` or `no`, and a counter corpus in a different language from the human one. `--tdk-ornek` and `--tdk-etiket` are `tr` only.

ENGLISH.md asks for the warning limit both for native writers and for writers whose first language is not English, so an `en` measurement file adds a `native` split. It also carries `"lang": "en"` and `"yontu_english"`, the engine version; the `schema` stays 1, because a `tr` file is unchanged. `corpus[register][part]`, each rule cell and each separation part cell get `"native": {"yes": {...}, "no": {...}}` with the same keys as the whole. A group with no text is left out, not written as zero; `--sinir` then says on stderr that the limit is unverified for it. `--sinir` checks each native group as well as the whole and prints a group as `docs native=no`. `--sayim` prints one line per native group under each part.

The English counter corpus prompts are in `docs/calibration/prompts/en/` (`docs.txt`, `commit.txt`, `blog.txt`, 50 each), so the English `commit` ids do not collide with the Turkish ones. The blog prompts ask for first-person posts on a team engineering blog, a government digital team's blog or a personal developer blog, the genre of the human `blog` texts; the first set asked for personal lifestyle posts and was replaced before any rule was judged on it. The first English measurement is in [English round](#english-round-2026-12-06).

Third-party text, including text that contributors send, is never committed to this repository: `tests/fixtures/insan/` holds only text written for the project. The calibration texts whose license allows it are published in [yontu-derlem](https://github.com/senrecep/yontu-derlem).

## Parts

Every text falls into one of two parts, fixed by its hash: when `int(sha256, 16) % 10 < 3` the text is held out, otherwise it is in the development part. About 3 in 10 texts are held out.

Level decisions are made on the development part only. The held-out part is only reported; nobody tunes a rule after seeing it.

Each priority register needs at least 50 texts, at least 15,000 words in the development part and at least 5,000 words in the held-out part. With 4,500 held-out words the 0.5 limit below is about 2 findings, so one text could flip a decision. Commit messages are short, so `commit` needs several hundred messages to reach the word counts. One message per file is the simplest layout.

## Measures

(a) Raw firing rate. Every rule runs directly through `engine.Context` and `engine._run_rule`, after `engine.lang_units`. No level resolution and none of the `lint()` filters apply (`layers_off`, `registers`, `registers_off`, `turs`, `_turkish_only`, `_dedup`, `_whitelisted`, `yields_to`), so a rule that is off by default, capped at `info` or hidden by another rule still counts. The result is findings per 1,000 words, by rule. This is not what `lint()` returns, and it depends on private functions; `tests/test_kalibrasyon.py` runs the script on the fixtures in CI so a change in the engine breaks the test, not the measurement.

(b) Published level rate. `lint(text, register=...)` with the default settings, counting `warning` and `error` findings per 1,000 words, by rule. This is the ROADMAP acceptance limit: at most 0.5 per 1,000 words. Evidence ceilings keep `hipotez` rules at `info`, so this measure binds only `hakem`, `veri` and `kaynak` rules. `yogunluk` rules are always `info` and never count.

(c) Separation. The raw rate of a rule on the counter corpus (the same prompts answered by models) divided by its raw rate on the human corpus, and the AUC of per-text rates between the two sets. This is not recall: nobody marked which spans a model wrote badly. AUC describes how well one rule separates the sets; yontu never reports whether a document was written by a model. The whole counter corpus of a register is compared with each part of the human corpus. `--cikti OUT.json --karsi DIR2` computes it (see [Output](#output)).

(d) `tdk` candidate rate. `tdk` findings per 1,000 words in the human corpus. Third-party text has real spelling mistakes, so this is not a false positive rate. Precision is known only after a person labels a sample of the findings: at most 30 per rule, each marked as a real mistake or a false alarm. A `tdk` rule that raises false alarms is fixed, not lowered.

## Output

`scripts/calibrate.py --derlem DIR --cikti docs/calibration/tr-YYYYMMDD-SHA.json` writes one JSON file:

```json
{
 "schema": 1,
 "yontu": "0.3.0",
 "commit": "4d0ec48",
 "corpus": {"teknik": {"gelistirme": {"texts": 40, "words": 16000},
                       "ayrilmis": {"texts": 15, "words": 6000}}},
 "kurallar": {
  "AI-E6": {"layer": "ai-iz", "evidence": "hakem", "level": "warning",
            "registers": {"teknik": {"gelistirme": {
              "raw": 3, "raw_1k": 0.1875, "p50": 0.0, "p95": 1.2, "p99": 4.1,
              "lint": 2, "published": 2, "published_1k": 0.125}}}}
 }
}
```

`kurallar` holds every rule id that `engine.all_rules()` returns, including rules that never fired, with every register and part of the corpus. `raw` and `raw_1k` are measure (a); `p50`, `p95` and `p99` are percentiles of the per-text raw rate; `lint` counts findings at any level in `lint()` output and gives measure (d) for `tdk` rules; `published` and `published_1k` are measure (b).

With `--karsi DIR2`, the file also holds measure (c). A top-level `karsi` key gives `texts`, `words` and the sorted list of `models` for each register of the counter corpus. Each rule gets an `ayrisma` key for each register both corpora have:

```json
"ayrisma": {"teknik": {"raw": 22, "raw_1k": 4.0508,
                       "gelistirme": {"ratio": 65.8667, "auc": 0.7133},
                       "ayrilmis": {"ratio": 15.1149, "auc": 0.6878}}}
```

`raw` and `raw_1k` are measure (a) on the counter corpus. `ratio` is that rate divided by the human `raw_1k` of the part; it is `null` when the rule never fired on that part, so read the raw counts next to it. `auc` is the probability that a counter text has a higher per-text rate than a human text, with ties counted as half: 0.5 means the rule does not separate the sets, and a rule that fires on few texts stays near 0.5 even when its ratio is high.

With `--tdk-etiket FILE` (see below), each labelled `tdk` rule also gets `"precision": {"labelled": 30, "real": 27, "precision": 0.9}`.

The file holds counts only. No finding text, no `match` or `message` field and no part of a corpus text is written. The file name carries the date and the short commit hash; the version is inside, because a release PR sets it only after merge.

Other commands:

- `--sayim` prints texts and words per register and part, without linting.
- `--sinir 0.5` lists rule and register pairs outside the `tdk` layer whose published rate is above 0.5 in the development part and exits 1 when there is any; `--bolum ayrilmis` reports the held-out part.
- `--tdk-ornek PATH`, `--kor-paket DIR` and `--kor-sonuc KEY` are described in the next sections.

Only `--tdk-ornek` and `--kor-paket` write corpus text. They refuse any target that is not inside the corpus directory, any target inside the repository, `docs/` included, and any file that already exists, and exit 2 without writing.

## `tdk` samples and labels

`scripts/calibrate.py --derlem DIR --tdk-ornek DIR/tdk-ornek.tsv` collects the `tdk` findings of `lint()` on the corpus and writes at most 30 per rule. When a rule has more, the 30 whose ids sort first are taken, so a rerun on the same corpus writes the same rows. A rerun never writes over an existing file, so labels already given are never lost: it exits 2, and a new sample goes to a new path. Labels can be copied to the new file by `ornek`.

The file is tab separated, with a header:

| Column | Meaning |
|---|---|
| `ornek` | a stable id: the first 12 hex digits of SHA-256 over the text hash, the rule, the start and the end |
| `kural` | the rule id |
| `path` | the corpus file |
| `start`, `end` | the finding's offsets, as `lint()` gives them: code points after NFC, in the original line endings |
| `match` | the flagged text |
| `baglam` | the flagged text in `[[ ]]` with up to 80 characters on each side, on one line |
| `etiket` | empty; the person who labels fills it |

The label is `gercek` for a real spelling or punctuation mistake and `yanlis` for a false alarm. An empty label is not counted. Any other value, or an `ornek` listed twice, stops the run with exit 2.

`--cikti OUT.json --tdk-etiket DIR/tdk-ornek.tsv` reads the labelled file back and adds the precision of each rule to the measurement file: `real / labelled`. Only the counts enter the JSON. The labelled file stays in the corpus directory with the texts.

Each false alarm gets a regression test in `tests/test_yanlis_alarm.py` with a sentence written for the project, never the corpus sentence. The rule is fixed, not lowered.

## Counter corpus

The counter corpus holds model answers to fixed prompts. The prompts are written for the project and committed under `docs/calibration/prompts/`, one file per register (`teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk`, `ui`), 50 each, one per line as `<id><TAB><prompt>`. Ids run from `<register>-01` to `<register>-50`; an id never changes meaning, so a new prompt gets a new id. One exception: the `blog` ids were given new prompts on 2026-12-07 (see [Separation](#separation-2026-12-06)). The old prompts are in the git history and in yontu-derlem (`tr/karsi-blog-kisisel/prompts.txt`), with the answers to them.

The maintainer sends the prompts with their own account, outside the repository. No script in the repository calls a model API. The answers are published in [yontu-derlem](https://github.com/senrecep/yontu-derlem) under CC BY 4.0, with a note on each provider's terms for training on its output. The human texts are published there too, each under its source license. The gate needs answers from at least 2 model families; 3 are preferred.

A counter corpus is a directory like the human corpus, with its own `manifest.tsv`:

| Column | Meaning |
|---|---|
| `path` | file path relative to the directory, UTF-8, one answer per file |
| `register` | the register of the prompt |
| `lang` | `tr` or `en`, the same as the human corpus |
| `model` | the model id exactly as the provider names it, with its version or date suffix |
| `date` | when the answer was generated, `YYYY-MM-DD` |
| `prompt` | the prompt id, which must exist in `docs/calibration/prompts/<register>.txt` (`en`: `prompts/en/<register>.txt`) |
| `sha256` | SHA-256 of the file bytes |

`read_manifest(DIR, karsi=True)` applies the same checks as for the human corpus, except that the date has no cutoff and the prompt id is checked instead of source and license. The prompts ask for the paragraph or the message alone. If an answer still opens or closes with chat text such as a greeting or an offer to help, the maintainer cuts it before hashing, because that text would inflate the separation of some rules. The same goes for a code fence around the whole answer and for markdown emphasis and heading marks, which the human texts do not have. Two models can give the same short answer, so the same text may be listed once per model.

## Blind review

A `hipotez` rule is a candidate for `veri` when its raw human rate in the held-out part is below 0.5 per 1,000 words and its separation is at least 2. Each candidate gets at least 96 reviewed spans and at least 2 reviewers, and a third person settles ties. The maintainer is only the third person; this is a default, not yet confirmed by the maintainer. Without reviewers no rule is promoted, and this document says so; the G1 gate does not need a promotion.

`scripts/calibrate.py --derlem DIR --karsi DIR2 --kural ID,ID --adet 96 --kor-paket DIR/kor` runs the candidate rules directly (measure (a)) on both corpora and takes up to `--adet` spans per rule from each, the ones whose ids sort first. It writes two files into separate folders of `DIR/kor`, so the package folder can be handed out whole without the key:

- `paket/paket.tsv` for the reviewers, with the columns `ornek` (an opaque 12 digit hash), `metin` (the span in `[[ ]]` with up to 80 characters on each side) and `etiket` (empty). Rows are sorted by `ornek`, which shuffles them. Nothing in the file names the rule, the source or the file.
- `anahtar/anahtar.tsv` for the maintainer, with the columns `ornek`, `kural`, `kaynak` (`insan` or `model`), `path`, `start` and `end`. The offsets are code points after line endings are mapped to LF, because the rules run directly.

Each reviewer gets a copy of `paket.tsv` and an instruction written by the maintainer that names no rule: does the marked part read as formulaic or unnatural Turkish? The reviewer writes `1` for yes, `0` for no, or leaves the label empty.

`scripts/calibrate.py --kor-sonuc DIR/kor/anahtar/anahtar.tsv --etiket A.tsv --etiket B.tsv` prints JSON with, per rule, the spans, the spans confirmed and rejected by a majority of at least two labels, the spans left open (a tie, or fewer than two labels), the precision `confirmed / (confirmed + rejected)` and its 95% Wilson interval, and, over all spans, Krippendorff's alpha for nominal data. A label file that lists an `ornek` twice, or one that is not in the key, stops the run with exit 2. Spans with fewer than two labels do not count toward alpha. When every label is the same, alpha is undefined and printed as `null`. A tie is settled by adding the third person's file as one more `--etiket`.

## Language labels

`lang-report` labels each sentence `tr`, `en`, `mixed` or `unknown` (docs/lang-report.md). Labelling a Turkish sentence `en` is the expensive error: the `tdk` findings in it are dropped without notice. The limit for project fixtures is zero such sentences; this is a default, not yet confirmed by the maintainer.

The numbers below come from project fixtures only, not from a corpus: the 10 files in `tests/fixtures/karisik/`, the mixed fidelity pair `tests_en/fixtures/sadakat-karisik/karisik-1.txt` and the 48 files in `tests/fixtures/insan/`. Each sentence of the mixed files has a gold label written by hand in `tests/test_dil_dogrulugu.py`, which pins these numbers. They describe a small hand-written set, not Turkish text in general.

| Measure | Mixed fixtures | `insan/` |
|---|---|---|
| Sentences | 34 | 471 |
| Turkish or mixed sentences labelled `en` | 0 of 15 | 0 of 471 |
| English sentences labelled `tr` or `mixed` | 3 of 19 (16%) | not measured |
| Sentences labelled `unknown` | 3 of 34 (9%) | 0 |

The three English sentences labelled `tr` are a two word heading, a short sentence of technical terms and a three word sentence at the end of a Turkish paragraph. All three are short, which leaves the classifier little evidence. The three `unknown` sentences are short English sentences that stand alone or carry a misspelt or placeholder word. Neither error drops a Turkish finding.

## English v0.1 budget

Until yontu English is calibrated, its human texts are held to a fixed budget: no warning or error, and at most one info finding per rule, in each of the 9 human texts in `tests_en/fixtures/human/` (three each for `docs`, `commit` and `blog`). The Turkish budget of `max(1, words // 300)` findings is not carried over, because it was never measured.

`budget_problems` in `tests_en/test_fixtures_en.py` applies the rule, and `test_human_texts_stay_in_budget` runs it on each human text in its register. The 9 texts are public-domain or CC0 excerpts from before 2022-11-30, listed with their sources in `tests_en/fixtures/human/SOURCES.md`. The 0.5 warning limit is now measured on the English corpus (see [English round](#english-round-2026-12-06)). EAI-09, the only rule above `info`, stays under it in both parts and both `native` groups; on the raw rate, every rule but EDN-01 does too. The fixture budget stays as a regression test.

## Turkish sources

Every source starts as unverified. A source enters the corpus only after its license or a written permission allows reading and measuring. The texts are published in [yontu-derlem](https://github.com/senrecep/yontu-derlem), each under the license of its source, and the terms are recorded in its manifests.

| Source | Register | Dates | License | Citation | Expected texts and words |
|---|---|---|---|---|---|
| Turkish documentation in open-source projects (docs folders, wikis, translated guides) | teknik | before 2022-11-30 | unverified, per project | project, file, commit | 40 texts, 16,000 words |
| Turkish technical blogs | teknik | before 2022-11-30 | unverified, per author | author, URL, date | 20 texts, 8,000 words |
| Public repositories with Turkish commit history | commit | before 2022-11-30 | unverified, per repository | repository, commit hash | 700 messages, 21,000 words |
| The maintainer's own writing | teknik, commit | before 2022-11-30 | own text | none | fallback |
| Text sent with written permission | any | before 2022-11-30 | written permission | author as agreed | fallback |

The last two rows are the fallback when third-party licenses cannot be confirmed.

## Collecting the corpus

These steps go from an empty folder to the [G1 gate](#g1-gate). Run the commands from the repository root unless a step says otherwise. They work in bash, zsh and fish.

1. Make the corpus folders outside the repository, so no text can be committed by mistake, and write the header of both manifests. Run this step once: `>` empties a manifest that already has rows.

   ```sh
   mkdir -p ~/yontu-derlem/insan/teknik ~/yontu-derlem/insan/commit ~/yontu-derlem/karsi/teknik ~/yontu-derlem/karsi/commit
   printf 'path\tregister\tlang\tsource\tlicense\tdate\tsha256\tnative\n' > ~/yontu-derlem/insan/manifest.tsv
   printf 'path\tregister\tlang\tmodel\tdate\tprompt\tsha256\n' > ~/yontu-derlem/karsi/manifest.tsv
   ```

2. Pick sources from [Turkish sources](#turkish-sources). Before you save any text, find its license or get written permission, and note the exact wording and where it is written. Skip a source that has neither. The targets per register are in [Parts](#parts). Since about 3 in 10 texts are held out, both word limits need roughly 22,000 words per register.

3. Save one text per file, UTF-8, under `insan/teknik/` or `insan/commit/`. Do not correct the text: `tdk` counts real mistakes ([Measures](#measures), (d)). Keep Turkish typed without Turkish letters ("yazim hatalari duzeltildi"), because the hook lints such text too, and end its `source` with `; ascii` so it can be counted apart.

4. Add a row to `manifest.tsv` for each file ([Corpus](#corpus) lists the columns). Step 1 wrote the header. Add one row per file, from inside the corpus folder; `cd -` goes back to the repository. The arguments are the path, the register, the source, the license and the date:

   ```sh
   cd ~/yontu-derlem/insan
   python3 -c 'import hashlib,sys; p,r,s,l,d=sys.argv[1:]; print("\t".join([p,r,"tr",s,l,d,hashlib.sha256(open(p,"rb").read()).hexdigest(),""]))' teknik/001.txt teknik "project, docs/kurulum.md, commit 1a2b3c4" "CC BY 4.0, LICENSE at 1a2b3c4" 2021-03-14 >> manifest.tsv
   cd -
   ```

   `date` is when the text was written, not when you saved it. For a commit message it is the author date: `git log -1 --format=%as HASH`. Hash the file after its last edit, because any later change makes the manifest fail.

5. Count what you have:

   ```sh
   python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --sayim
   ```

   On a three-text test corpus it prints:

   ```
   commit	gelistirme	1 texts	18 words
   teknik	gelistirme	2 texts	92 words
   ```

   A bad row stops the run with exit 2 and names the row, for example `calibrate: manifest.tsv:4: date 2023-01-10 is not before 2022-11-30`. Repeat steps 2 to 5 until each register meets the targets in both parts.

6. Take the baseline ([Output](#output)) and commit the JSON only:

   ```sh
   python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --cikti docs/calibration/tr-YYYYMMDD-SHA.json
   ```

7. Label the `tdk` sample ([`tdk` samples and labels](#tdk-samples-and-labels)):

   ```sh
   python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --tdk-ornek ~/yontu-derlem/insan/tdk-ornek.tsv
   ```

   Fill the `etiket` column, then run step 6 again with `--tdk-etiket ~/yontu-derlem/insan/tdk-ornek.tsv`.

8. Check the 0.5 limit on the development part, then report the held-out part. Each prints the pairs above the limit and exits 1 when there is any. Lower those rules as the [G1 gate](#g1-gate) says:

   ```sh
   python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --sinir 0.5
   python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --sinir 0.5 --bolum ayrilmis
   ```

9. Build the counter corpus ([Counter corpus](#counter-corpus)). Save one answer per file under `karsi/teknik/` or `karsi/commit/`, then write its manifest the same way. The arguments are the path, the register, the model, the date and the prompt id:

   ```sh
   cd ~/yontu-derlem/karsi
   python3 -c 'import hashlib,sys; p,r,m,d,q=sys.argv[1:]; print("\t".join([p,r,"tr",m,d,q,hashlib.sha256(open(p,"rb").read()).hexdigest()]))' teknik/teknik-01-a.txt teknik MODEL-ID 2026-12-05 teknik-01 >> manifest.tsv
   cd -
   ```

   `--sayim` reads only a human corpus. Check the counter manifest:

   ```sh
   python3 -c 'import sys; sys.path.insert(0, "scripts"); import calibrate; print(len(calibrate.read_manifest(sys.argv[1], karsi=True)), "answers OK")' ~/yontu-derlem/karsi
   ```

10. Measure separation and go through the [G1 gate](#g1-gate) table:

    ```sh
    python3 scripts/calibrate.py --derlem ~/yontu-derlem/insan --karsi ~/yontu-derlem/karsi --cikti docs/calibration/tr-$(date +%Y%m%d)-$(git rev-parse --short HEAD).json
    ```

    Separation is computed only for the registers of the human corpus given in `--derlem`; a second corpus needs its own run and, because the file name carries the commit, a commit in between.

## G1 gate

The "Turkish done" gate reads these measures for `teknik` and `commit`:

| Condition | Measure |
|---|---|
| At least 50 third-party human texts per register | `corpus` in the measurement file, `--sayim` |
| No `ai-iz` or `stil` rule above 0.5 published warnings or errors per 1,000 words | (b) on the development part, `--sinir 0.5` prints nothing; held-out rates reported |
| Precision of every `tdk` rule that fires on the human corpus is known | (d) and the labelled sample |
| Separation of every `ai-iz` rule is published | (c), `--cikti` with `--karsi`, answers from at least 2 model families |
| At least one `veri` rule, or a written note that none passed | rule data or this document |

A rule outside the `tdk` layer above the limit in the development part drops to `info` for that register in `profiles.json`; when it is above the limit in every priority register, its `level` drops in the rule file. `tdk` rules are fixed under measure (d), never lowered.

## First round (2026-12-06)

Measurement file: [`tr-20261206-c1004a1.json`](calibration/tr-20261206-c1004a1.json), taken at commit c1004a1.

| Register | Part | Texts | Words |
|---|---|---|---|
| `teknik` | development | 42 | 16,272 |
| `teknik` | held-out | 18 | 7,462 |
| `commit` | development | 3,896 | 26,793 |
| `commit` | held-out | 1,671 | 11,677 |

Sources. `teknik`: Turkish documentation from Pro Git (progit2-tr), TRUBA (TRUBA-HPC/Belgeler), the Python documentation translation (python-docs-tr), sentry-tr, the old `tr` pages of nodejs.org and Linux Dersleri. Each file is read at the last commit before 2022-11-30; markup and code are removed and the words are kept as written. `commit`: Turkish commit messages written before 2022-11-30 in 44 public repositories under an open license (CC, MIT, GPL, BSD, Apache and others). Repositories without a license were left out. Most of the repositories were found by a GitHub commit search for common Turkish commit words. 895 of the 5,567 messages are typed without Turkish letters and carry `; ascii`.

Gate status:

| Condition | Status |
|---|---|
| At least 50 third-party human texts per register | met: 60 `teknik`, 5,567 `commit` |
| No `ai-iz` or `stil` rule above 0.5 | met after two changes: ST-05 (commit title over 72 characters, 9.1 per 1,000 words) and AI-E9 (placeholder, 0.6, from bracket tags like `[Diary]-[Name]`) dropped to `info` in the `commit` register. `--sinir 0.5` prints nothing in either part at c1004a1. |
| Precision of every `tdk` rule is known | met, with a caveat: the 289 sampled findings were labelled by two independent model labelers, and a third settled the 7 findings they disagreed on. The maintainer has not checked the labels yet. 258 were real mistakes, 30 were false alarms, and 1 was left unlabelled because text extraction caused it. |
| Separation of every `ai-iz` rule is published | met: published for 7 model families, see below |
| At least one `veri` rule, or a written note | none passed: a blind review by people has not been done |

The precision values in the measurement file describe the rules before the fixes in c1004a1. That commit fixed 24 of the 30 false alarms, each with a regression test in `tests/test_yanlis_alarm.py`. A later fix covered `customer da` and `iabc de` (DD-07: an English word read with "ır", and a lower case acronym spelled out by its letters). Four remain: `Apı'de` (KS-07V; API with the dotted I lost), `Action'ları` (KS-03B, kept at `warning` by design for technical terms), and `sect,on` and `a et,keti` (SP-02; typos inside a word). In the last three the rule reads the written text correctly and the text has a different mistake, so no fix is planned.

Known limits of the extracted text: a few words inside code spans were lost, and broken markup in the source (roles without closing backticks) stays in three `teknik` texts. Neither caused a false alarm in the labelled sample.

### Separation (2026-12-06)

Measurement files: [`tr-20261206-3f76452.json`](calibration/tr-20261206-3f76452.json) for the first-round corpus (`teknik`, `commit`) and [`tr-20261206-2059dad.json`](calibration/tr-20261206-2059dad.json) for the [second-round](#second-round-2026-12-06) corpus (`akademik`, `haber`, `blog`, `hukuk`, `ui`). Both use the same counter corpus: one answer per prompt from each of 7 model families, 350 answers per register and 2,450 in all, generated on 2026-12-05 and 2026-12-06. The `blog` answers were generated again on 2026-12-07 for new prompts and measured in [`tr-20261207-4fb02c8.json`](calibration/tr-20261207-4fb02c8.json).

| Model | Answers |
|---|---|
| `claude-opus-5-5` | 350 |
| `openai/gpt-6.2-sol` | 350 |
| `google/gemini-3.8-flash` | 350 |
| `deepseek/deepseek-v4-pro` | 350 |
| `qwen/qwen4-max` | 350 |
| `mistralai/mistral-large-4-0` | 350 |
| `x-ai/grok-4.7` | 350 |

Counter words per register: `teknik` 37,904, `commit` 7,182, `akademik` 64,124, `haber` 48,929, `blog` 93,592 (see below), `hukuk` 90,611, `ui` 49,435. Before hashing, chat text, a code fence around a whole answer, and markdown emphasis and heading marks were cut, as the [counter corpus](#counter-corpus) section asks. Two models gave the same short commit message for a few prompts, so a counter manifest may now list the same text once per model. Each rule's `ayrisma` entry also carries `models`, its raw rate per 1,000 words for each model, so a reader can see whether one family is the whole reason for a ratio. These files replace the one-family file `tr-20261206-e768a53.json`.

The `blog` rows come from [`tr-20261207-4fb02c8.json`](calibration/tr-20261207-4fb02c8.json). The first `blog` prompts asked for personal lifestyle posts (a laptop, a camping weekend), while the human `blog` texts are four Turkish developer blogs: tutorials, conference notes and opinions on technology. On 2026-12-07 the prompts were rewritten to ask for posts on a software developer's blog, and all 7 families answered them again; the earlier answers are kept in yontu-derlem (`tr/karsi-blog-kisisel/`). Fenced code blocks were cut from the new answers, because the human posts had their code removed; inline code stays, and the engine masks it. With the matched genre, AI-C11 still separates (AUC 0.79), AI-C9 separates better (0.55 to 0.60, all 7 families), and AI-L3 ("yolculuk") and AI-L2 drop out of the table: they had come from the lifestyle topics. AI-C8 drops out too (held-out ratio 1.96). `--sinir 0.5` still prints nothing for the second-round corpus.

`hipotez` rules in the `ai-iz` layer that meet the first step toward `veri` (raw human rate in the held-out part below 0.5 per 1,000 words, and held-out ratio at least 2 or `null` because the rule never fired on the held-out part), with at least 10 counter findings from at least 3 families:

| Rule | Register | Counter raw (per 1,000) | Families that fired | Human held-out raw (per 1,000) | Held-out ratio | Held-out AUC |
|---|---|---|---|---|---|---|
| AI-A7B (last paragraph opens with "Sonuç olarak") | `akademik` | 318 (4.96) | 7 | 2 (0.15) | 33.2 | 0.93 |
| AI-C11 (semicolon in this register) | `blog` | 230 (2.46) | 7 | 3 (0.28) | 8.9 | 0.79 |
| AI-C7 (mostly passive sentences) | `teknik` | 128 (3.38) | 7 | 2 (0.27) | 12.6 | 0.65 |
| AI-C8 (several lists of three in a paragraph) | `teknik` | 66 (1.74) | 7 | 1 (0.13) | 13.0 | 0.57 |
| AI-C18 (many very short sentences) | `ui` | 49 (0.99) | 6 | 0 (0) | `null` | 0.57 |
| AI-C11 (semicolon in this register) | `commit` | 36 (5.01) | 4 | 2 (0.17) | 29.3 | 0.55 |
| AI-C4 (uniform sentence lengths) | `hukuk` | 44 (0.49) | 6 | 0 (0) | `null` | 0.56 |
| AI-C9 ("X değil, Y" contrast) | `blog` | 68 (0.73) | 7 | 0 (0) | `null` | 0.60 |
| AI-C3 (dense "-ArAk") | `teknik` | 26 (0.69) | 4 | 0 (0) | `null` | 0.54 |
| AI-C5 (dense "-mAsI") | `teknik` | 70 (1.85) | 6 | 3 (0.40) | 4.6 | 0.53 |
| AI-C4 (uniform sentence lengths) | `akademik` | 48 (0.75) | 6 | 3 (0.22) | 3.3 | 0.53 |
| AI-B13 ("sadece ... değil, aynı zamanda") | `akademik` | 18 (0.28) | 6 | 0 (0) | `null` | 0.53 |
| AI-L3 ("yolculuk" metaphor) | `haber` | 15 (0.31) | 7 | 0 (0) | `null` | 0.52 |
| AI-L3 ("yolculuk" metaphor) | `akademik` | 34 (0.53) | 7 | 0 (0) | `null` | 0.51 |
| AI-C3 (dense "-ArAk") | `haber` | 13 (0.27) | 5 | 0 (0) | `null` | 0.52 |
| AI-A7B (last paragraph opens with "Sonuç olarak") | `hukuk` | 12 (0.13) | 4 | 0 (0) | `null` | 0.52 |
| AI-C6 (dense "olarak") | `teknik` | 24 (0.63) | 6 | 2 (0.27) | 2.4 | 0.48 |

Three rows separate the sets clearly by AUC, and in each one all 7 families fire, so no single model carries them: AI-A7B in `akademik` (each model between 4.8 and 5.2 per 1,000 words), AI-C11 in `blog` (0.6 for Claude, 1.9 to 3.7 for the others) and AI-C7 in `teknik` (1.4 to 4.5). In the other rows the rule fires on a small share of the answers, so the AUC stays near 0.5 even where the ratio is high or `null`. 36 more `hipotez` pairs met the first step with fewer findings or families before the `blog` rerun; most fired once or twice on a single model. The measurement files have every rule and pair.

Some rules separate well by AUC but miss the first step because people use the pattern too: AI-C2 ("-DIr" endings) in `akademik` (AUC 0.95, human held-out 2.54 per 1,000), AI-C7 in `akademik` (0.79, human 0.52) and AI-C11 in `teknik` (0.73, human 0.54). They stay `hipotez`. AI-C1 (dense "-mAktAdIr") is already `hakem`, so it is not in the table; it separates in `akademik` too (0.74), and its human held-out rate there is 1.19.

None of these rules is `veri`: the blind review by people has not been done. The one-family numbers published earlier for `teknik` and `commit` hold up with 7 families, except that AI-C6 in `commit` fired twice and drops out of the table.

## Second round (2026-12-06)

Measurement file: [`tr-20261206-df40430.json`](calibration/tr-20261206-df40430.json), taken at commit df40430. This corpus is kept apart from the first one (`~/yontu-derlem/insan2`), so the first round's `tdk` sample and labels stay valid.

| Register | Part | Texts | Words |
|---|---|---|---|
| `akademik` | development | 67 | 23,005 |
| `akademik` | held-out | 38 | 13,397 |
| `haber` | development | 131 | 23,526 |
| `haber` | held-out | 52 | 8,254 |
| `blog` | development | 71 | 27,423 |
| `blog` | held-out | 29 | 10,813 |
| `hukuk` | development | 71 | 22,845 |
| `hukuk` | held-out | 34 | 10,400 |
| `ui` | development | 71 | 18,847 |
| `ui` | held-out | 40 | 10,821 |

Every register meets the size rule in [Parts](#parts).

Sources, each published before 2022-11-30 (git and wiki sources are read at a revision before that date; the others are read as published today):

- `akademik`: Turkish abstracts and introductions from two DergiPark journals, Kastamonu Eğitim Dergisi and Hacettepe Üniversitesi Edebiyat Fakültesi Dergisi, 2016 to 2022. Both state CC BY 4.0 in their current footer; the license at each publication date was not verified. Hacettepe's issue pages also say that authors transfer their copyright to the journal, which is compatible with the CC BY footer. A third journal was dropped because its pages said all rights belong to the journal.
- `haber`: Vikihaber articles at their revision before the cutoff, under CC BY 2.5 per the Vikihaber copyright page.
- `blog`: four personal blogs kept in git repositories, read at their last commit before the cutoff: Daron Yöndem (CC BY-SA 4.0, stated in the README in 2020, after the posts; the repository is MIT since 2017), Fatih Hayrioğlu (GPL-2.0 since 2014), Engin Polat (CC BY-NC-ND 3.0 in the site footer since 2017-06-15, while most of the sampled posts are older; the repository is MIT) and Süleyman Poyraz (CC BY-SA 4.0 for written content, added in 2026, after the snapshot; at the snapshot only an MIT theme license). These licenses are recorded as found; for three of the blogs they postdate the posts. Posts that paraphrase English articles or are mostly quotations were left out.
- `hukuk`: regulations and laws as first published in the Resmî Gazete, and the reasoning of individual application decisions of the Constitutional Court. Article 31 of the Turkish copyright law (5846) makes officially published legislation and court decisions free to use. The sites' own terms page could not be found.
- `ui`: Turkish interface strings from GNOME, Firefox and LibreOffice translation files, each file read at a commit before the cutoff. One text is up to 40 consecutive strings of one file, one string per line. These are translations, and strings that are mostly placeholders were left out. Odoo was dropped after review because its Turkish file reads as machine translated.

No source was found for `deneme`, `resmi`, `kurumsal`, `pazarlama`, `is-eposta`, `sosyal`, `sohbet`, `sozlu`, `edebi` and `notr`. For `deneme`, text whose author died more than 70 years ago is free but is written in the Turkish of before 1950, and the Bilkent Turkish Writings dataset is shared by someone who does not hold the rights. These registers stay unmeasured.

Results:

- `--sinir 0.5` prints nothing in either part of any of the five registers, before and after the fixes below, and still prints nothing on the first-round corpus.
- `tdk` sample: 645 findings of 64 rules. Two model labelers disagreed on 263 of them, far more than in the first round, mostly on whether an acronym or foreign name follows its English or its Turkish reading; a third model settled them. 590 were real mistakes, 54 false alarms and 1 extraction damage. The maintainer has not checked these labels.
- The worst rules were KS-07V (3 of 30 real) and KY-01 (5 of 15). The fixes below remove 35 of the 54 false alarms; each kind of fix has regression tests in `tests/test_yanlis_alarm.py`:
  - KS-07V no longer judges names spelled in a way Turkish never is (Azure, Flutter, George, Tellier). It also loses a few real mistakes this way (`Adobe'un`). Turkish names without Turkish letters (Emine, Hande, Berker, Trabzonspor) are still checked.
  - KY-01 reads IBM, SSL, FBI, XNA, TFS and CLR with English letter names, like the acronyms already listed, and skips RAM, ROM and size units such as MB, so a suffix wrong under every reading (`GB'ya`) is no longer caught either. The labelers marked 3 of these forms as real mistakes by the Turkish reading; under the project's rule for technical acronyms they are accepted.
  - BK-02 (`büyük bir çoğunluğu`, `herhangi bir çoklu`), SY-05 (a time before `saatleri`), KI-03 (`elbette ki`) and VR-02 (`ve, bu yüzden,`) got narrower patterns.
- 19 false alarms remain. Some are not worth a rule change: code inside the text, such as a regular expression in a blog post, a configuration value or a formula parameter name in interface strings (SP-01, SP-02, YZ-02B, MI-02, BH-04), an em dash a site put in place of `--` (CZ-01), screen ratios like `16:10` (NK-03), and a typo (`ye da`, DD-07). The others are foreign names whose reading the spelling does not show: `Tools'da` (KS-07), `Esc'ye`, `Sublime'da`, `Firebug'ın`, `Sanders'ın`, `Image'ı` and `Stylus'ın` (KS-07V). `Okyanusu'un` was labelled a false alarm because of the rule's wording, but the suggested `Okyanusu'nun` is right.

## English round (2026-12-06)

Measurement file: [`en-20261206-463b3a2.json`](calibration/en-20261206-463b3a2.json), taken at commit 463b3a2 with yontu English 0.1.0. The source list is [`en-kaynaklar.tsv`](calibration/en-kaynaklar.tsv): 738 texts, each a file or commit message at a fixed commit, with its sha256. `scripts/derlem_en.py --cikti DIR` downloads them again outside the repository and checks every hash. yontu-derlem publishes 730 of them: 8 `blog` posts whose repositories license only the site theme are listed in its `dislanan.tsv`.

| Register | Part | Texts | Words | `native=no` texts |
|---|---|---|---|---|
| `docs` | development | 64 | 39,225 | 23 |
| `docs` | held-out | 23 | 13,661 | 8 |
| `commit` | development | 413 | 17,219 | 137 |
| `commit` | held-out | 170 | 7,259 | 59 |
| `blog` | development | 53 | 53,947 | 21 |
| `blog` | held-out | 15 | 16,566 | 3 |

Sources, all written before 2022-11-30 in public repositories with a license: `docs` from 26 repositories (government design systems and developer documentation such as GOV.UK, cloud.gov and the CFPB, and company style guides), `commit` from 44 repositories (UK government services and others, at most 40 messages per repository), `blog` from 20 repositories (18F, digital.gov, the USGS water data blog, Let's Encrypt, the Go blog, company engineering blogs and personal developer blogs). The selection rules were fixed before any text was linted, and four audit rounds by independent reviewers removed texts that broke them (interviews, announcements, mostly code, reposts, cuts that end mid-block). `native` is decided from project-level evidence, never from a person's name. `blog` held-out has only 3 `native=no` texts, so that cell is thin.

Counter corpus: one answer per prompt from each of the same 7 model families as the Turkish one, generated on 2026-12-06: 349 `docs` answers (40,061 words; Claude's `docs-10` is missing because the model tried to look for a file instead of answering), 350 `commit` (15,326) and 350 `blog` (126,131). A code fence around a whole answer was cut. Markdown emphasis was kept, because the English human texts are verbatim markdown too.

Results:

- `--sinir 0.5` prints nothing in either part of any register, for the whole set and for each `native` group. It counts only `warning` and `error` findings, and EAI-09 is the only English rule above `info`, so the raw rate is what tells whether a rule could rise. Every rule stays under 0.5 per 1,000 words on the raw rate except EDN-01 (wordy phrases such as "in order to"): 0.52 in `commit` development, 0.69 in `commit` held-out (1.19 for `native=no`) and 0.51 in `docs` held-out for `native=no`. EDN-01 cannot leave `info`.
- The current English rules barely fire on 2026 model text. Of the 11 `ai` rules, only EAI-03, EAI-06 and EAI-08 fired at all on the 1,049 answers. The rules do fire on the positive examples in their tests, so this is a finding about the patterns, not a broken engine: the tells the rules were written from (the Wikipedia list, 2023 to 2024 models) are rare in these models' English.
- One pair meets the first step toward `veri` with at least 10 counter findings from at least 3 families: EAI-06 (several lists of three in a paragraph) in `docs`, counter 27 findings (0.67 per 1,000 words) from all 7 families, human held-out 2 (0.15), held-out ratio 4.6. Its AUC is 0.52: the rule fires on a small share of the answers, and Grok alone fires at 2.37 per 1,000 words against 0.18 to 0.54 for the others. EAI-06 in `blog` does not separate (ratio 1.4, AUC 0.48).
- Some rules fire more on human text than on model text, by the development part: EST-06 (mixed straight and curly quotes) in `blog` (AUC 0.35) and `docs` (0.38), EDN-01 in all three registers (0.35 to 0.49), EDN-03 in `blog` (0.43) and `docs` (0.47), EDN-04 in `blog` (0.47) and EDN-05 in `blog` (0.45). None is an `ai` rule: they are plain-language advice, so firing on human text is expected. They stay `hipotez` at `info`.

No English rule is `veri`: the blind review by people has not been done, the same as for Turkish. New rules mined from this corpus are in [English rules mined](#english-rules-mined-2026-12-07).

## English rules mined (2026-12-07)

Measurement file: [`en-20261207-68ecf8d.json`](calibration/en-20261207-68ecf8d.json), taken at commit 68ecf8d on the same corpus as the [English round](#english-round-2026-12-06).

Candidates were searched on the development parts only: the human texts in the `gelistirme` part, and the model answers whose prompt id falls in the development part by the same hash split (`sha256(prompt id) % 10 >= 3`). The bar was fixed before the search: at least 10 counter findings, at least 4 of the 7 families firing at twice the human rate or more, a human rate under 0.5 per 1,000 words for the whole set and for each `native` group, a ratio of at least 3 (or no human finding), and an AUC of at least 0.55. Patterns had to be punctuation, function words or sentence shape, never topic words, because the human `docs` are about other subjects than the prompts. Each candidate then went to a second reviewer who tried to reject it: re-scoring it, reading the prompts and the matching texts, and testing ordinary correct English against the pattern. The held-out part was scored after the two rules were written. A first review then found false alarms on idioms ("not for the first time", "not a moment too soon") and gerund lists ("reading, adding and removing"), so both rules were narrowed and scored again. The figures below are for the narrowed rules, counted by the engine itself (one finding per match), so they differ a little from the search, which counted texts or paragraphs.

8 candidates cleared the bar on paper and 2 survived review:

The measurement file compares each human part with all model answers, as for every other rule. Because the patterns were found on the development answers, the table below also holds out the model side: its held-out columns use only the answers to held-out prompts (70 in `blog`, 119 in `commit`).

| Rule | Register | Development: counter raw (per 1,000), human raw (per 1,000) | Held-out: counter raw (per 1,000), human raw (per 1,000) | Held-out ratio | Held-out AUC | Families that fired, held-out |
|---|---|---|---|---|---|---|
| EAI-12 (clause ends with a correction, "a lesson, not a failure") | `blog` | 87 (0.86), 3 (0.05) | 14 (0.56), 1 (0.06) | 9.7 | 0.56 | 5 |
| EAI-13 (comma and an "-ing" clause that tacks on the effect, ", causing ...") | `commit` | 43 (4.53), 6 (0.34) | 17 (2.95), 0 (0) | `null` | 0.57 | 5 |

Both meet the first step toward `veri` with both sides held out, and the human rate stays under 0.5 in both `native` groups. Neither is carried by one family: over all answers, Grok and Qwen fire most for EAI-12 and Gemini never does; DeepSeek and Gemini fire most for EAI-13 and Claude and Grok least, still above the human rate. The separation is weak: the AUC is under 0.6 because each rule fires on a minority of the answers, so a single finding says little about one text. Both are `hipotez` at `info`, limited to the register they were measured in, with `model_era` `2026+`.

Rejected after review:

- The em dash in `blog` (ratio 9, AUC 0.64): the human posts are raw markdown and make the same move in ASCII (` - `, ` -- `, `&mdash;`). Counted in any spelling the ratio falls under 3, so the gap is mostly the character, not the style. Editors also turn `--` into an em dash as people type.
- Spelled-out numbers in `blog`: most hits are one to nine, which style guides tell people to spell out.
- Story-arc frames in `blog` ("it turned out", "the fix was"): ordinary idioms, and the narrative prompts invite them.
- A semicolon joining two clauses and stacked fronted clauses in `docs`: tied to how the prompts were written, and common in edited English.
- A "so the" result clause in `commit`: people use it the same way.

### Second round (2026-12-07)

Measurement file: [`en-20261207-3de5511.json`](calibration/en-20261207-3de5511.json), taken at commit 3de5511. The held-out part was no longer fresh: the existing rules and EAI-12 and EAI-13 had been scored on it. Six searches ran, two per register, each from a different angle (sentence shape, connectives and markers, narrative devices), with the same development-only bar as the first round and a second reviewer for each candidate, in two passes (13 candidates and 7 kept, then 11 new and 3 kept; the search stopped there, so it is not exhaustive). 24 candidates were proposed and 10 survived review.

Before the held-out part was scored, a gate was fixed for it: human rate under 0.5 per 1,000 words, ratio at least 2 or no human finding, AUC above 0.5, and at least 5 counter findings from at least 3 families, with the model side held out too. What happened to the 10:

- Four failed the gate: a colon that holds back the point, "the hard part" verdicts, "matters" as a verdict, and a short closing sentence at the end of a paragraph.
- A sentence that opens with "When the ..." in `docs` passed the gate by the scoring script's word count (0.47) but not in the measurement file, where its held-out human rate was 0.51 per 1,000 words and 0.90 for native writers. It was dropped.
- A review then found false alarms in three rules (`taught me that trick`, `a crash course in`, `I said so in the review`, `Every other week`). All three were narrowed after the held-out score had been seen. One of them, the reflection frame ("that week taught me", "what surprised us"), fell to 3 held-out counter findings and was dropped.

Four rules remain; the figures are for the narrowed rules:

| Rule | Register | Development: counter raw (per 1,000), human raw (per 1,000) | Held-out: counter raw (per 1,000), human raw (per 1,000) | Held-out ratio | Held-out AUC | Families that fired, held-out |
|---|---|---|---|---|---|---|
| EAI-14 (purpose clause on a bare "so") | `commit` | 26 (2.74), 3 (0.17) | 7 (1.22), 2 (0.28) | 4.5 | 0.52 | 5 |
| EAI-15 (sentence opens with "Every") | `blog` | 70 (0.70), 0 (0) | 16 (0.64), 0 (0) | `null` | 0.61 | 5 |
| EAI-16 ("Second," and "Third," as sentence openers) | `blog` | 63 (0.63), 0 (0) | 19 (0.76), 0 (0) | `null` | 0.58 | 5 |
| EAI-17 (verdict opens with "None of this", "Nobody", "Nothing") | `blog` | 33 (0.33), 0 (0) | 8 (0.32), 0 (0) | `null` | 0.56 | 4 |

The counter columns hold the model side out by prompt and are counted by the engine; the human columns are from the measurement file. The human `blog` corpus is small (53 development and 15 held-out texts), so a human rate of 0 there means the pattern is rare in these posts, not that people never write it. All four are `hipotez` at `info`, limited to their register, with `model_era` `2026+` and `fp_risk` `high`. Each separates weakly (AUC 0.52 to 0.61). The scripts and candidate records are published with the corpus in [yontu-derlem](https://github.com/senrecep/yontu-derlem) (`en/kural/`).

### A single negative parallelism (2026-12-09)

EAI-18 catches one "it isn't just X, it's Y" in `blog`, where EAI-08 needs two. It was counted with the linter itself, texts with at least one finding, on the same parts as above:

| Part | Human blog texts | Counter blog texts |
|---|---|---|
| Development | 0 of 53 | 15 of 280 (54 per 1,000) |
| Held-out | 1 of 15 | 3 of 70 (43 per 1,000) |
| All | 1 of 68 (15 per 1,000) | 18 of 350 (51 per 1,000) |

Three families fired (mistral 9, deepseek 6, gemini 3). The personal blog counter set gave 7 of 350. The one human finding is a real use of the pattern. With 68 human posts one finding is already 15 per 1,000, so the human rate is coarse; the rule is `hipotez` at `info` with `fp_risk` `medium`. Other candidates from the same check were not added. "landscape" is in 3 of 738 human texts and 5 of 1,399 counter texts, so it does not separate. "game-changer" is in no human text but only 3 counter texts, all in the personal blog set. "In conclusion,", "Great question!" and "let me know if you have any questions" are in no text on either side.

### AI vocabulary and chatbot replies (2026-12-10)

A tester of yontu English 0.7.0 named AI words and chatbot phrases the linter missed. Each candidate was counted with the linter on the whole English corpus: texts with at least one finding, of 738 human texts, 1,049 counter texts and the 350 personal blog counter texts. No part was held out, so these are development figures.

Single words, texts with a match (human, counter, personal blog):

| Words | Human | Counter | Personal blog |
|---|---|---|---|
| quietly | 0 | 35 | 18 |
| matters | 4 | 32 | 5 |
| clearer | 2 | 22 | 2 |
| steady, steadily | 2 | 12 | 14 |
| dependable | 0 | 2 | 0 |
| landscape | 2 | 2 | 3 |
| deep dive | 1 | 2 | 1 |
| game-changer | 0 | 0 | 3 |
| crucial | 7 | 12 | 1 |
| robust | 9 | 12 | 0 |
| seamless | 6 | 9 | 1 |
| leverage | 6 | 5 | 0 |
| enhance | 7 | 3 | 0 |
| empower | 8 | 0 | 0 |
| valuable | 14 | 11 | 0 |
| challenge | 20 | 11 | 2 |
| sentence-initial Additionally, | 10 | 7 | 0 |

The other words of the old EAI-01 list, and unlock the potential, embark on a journey, cutting-edge, navigate the complexities, multifaceted, garner, bolster, enduring, boasts and emphasizing, are in at most 3 texts on either side. The 2023 to 2025 words are close to absent from 2026 model text; the words the Wikipedia page dates to mid-2026 and on are not.

EAI-01 with each list and threshold (human, counter, personal blog):

| List | min 2, 3 per 300 words | min 2, 1 per 300 | min 2 | min 3 | min 2 per paragraph |
|---|---|---|---|---|---|
| Old list | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Old list, the clean tester and page words | 0, 0, 1 | 0, 0, 2 | 0, 0, 2 | 0, 0, 0 | 0, 0, 0 |
| The same with quietly, steady, dependable, clearer, matters | 0, 0, 1 | 0, 12, 5 | 0, 12, 5 | 0, 1, 0 | 0, 2, 1 |
| Old list, the clean words and crucial, robust, seamless, leverage, empower, enhance | 2, 0, 1 | 4, 4, 2 | 13, 4, 2 | 6, 0, 0 | 3, 1, 0 |

The third list gave 12 counter texts, but its hits came from everyday words. In `blog`, the only register where it fires, steady is in 2 of 68 human posts and 10 of 350 counter posts, matters in 4 and 32, landscape in 1 and 2, deep dive in 1 and 2: no separation. A review also found that two of these words in a short human paragraph fire the rule, and that the plain plural underscores ("names use underscores") fired on 3 of 866 human files in /usr/share/doc.

EAI-01 now uses the third list without steady, matters, landscape, deep dive and enduring (in no text on either side), and counts underscores only as a verb before the, its, their, our, how or that. At min 2 and 1 per 300 words it fires in 0 human texts, 8 counter texts from 4 families and 1 personal blog text; 0 of the 866 /usr/share/doc files. On the held-out part (human texts outside `gelistirme`, counter prompts with hash % 10 < 3) it fires in 0 of 208 human, 1 of 265 counter and 1 of 70 personal blog texts. Six of the 8 counter hits are clearer used twice. The rule stays `hakem` at `info` with `fp_risk` `medium`; two kept words, such as clearer and dependable, can still meet by chance in a short human text. Its `model_era` is now `2023+`.

EAI-11 now also catches "In conclusion," at any sentence start, except after e.g. or i.e. It fires in 1 human text, a real "To sum up," that the paragraph form already caught, and in no counter text. "In summary," and "To sum up," at a sentence start were tried and left out: neither is in any counter text, and "In summary," starts a sentence mid-paragraph in a human file of /usr/share/doc (cryptsetup). One man-db file there has "In summary," at a paragraph start, which the rule already caught before this change.

EAI-19 was widened to the chatbot reply family. No new phrase is in the corpus on either side, so the rule is still unmeasured, `hipotez` at `info`. Forms that matched human text were left out: "Of course," and "Sure," at a sentence start (6 human texts), "we're happy to help" (1, project docs) and "feel free to reach out" to a named person (1). By the same reasoning "Sure!" and "Absolutely!" as a reply and "I'm happy to help" are out too: people write them in mail and maintainer notes. A review wrote 10 new chatbot phrases for the rule; 1 fired. The rule covers the listed phrases, not the family.

### Word families and reply families (2026-12-10, 0.8.0 report)

A tester of yontu English 0.8.0 named more misses: "Certainly!", "Absolutely!", "Don't hesitate", "Hope this clarifies", and the words milestone, holistic, fosters and Moreover. This round treats each report as a family and judges it on text the rules were not written from.

Why "Certainly!" was missed: the branch was anchored to a bare line start, so it failed whenever a list marker, bold or another sentence stood before it on the same line. The openers now match at a line start, after a list marker or emphasis, or after a sentence end on the same line. Blockquotes need nothing: the mask already hides them.

Each candidate was counted with the linter, texts with at least one finding, on 738 human texts, 1,049 counter texts and 350 personal blog counter texts, plus 771 README, NEWS and text files under /usr/share/doc as extra human text. No part was held out during the choice, so these are development figures.

EAI-19 branches (human, counter, personal blog, /usr/share/doc):

| Branch | Human | Counter | Personal blog | /usr/share/doc |
|---|---|---|---|---|
| Certainly or Of course with "!", line start with list or bold prefix | 0 | 0 | 0 | 0 |
| The same after a sentence end on the line | 0 | 0 | 0 | 0 |
| Absolutely, Great, Got it, Sure thing with "!" | 0 | 0 | 0 | 0 |
| The same only before here is, below is, let me, I'd be happy to | 0 | 0 | 0 | 0 |
| `hope this helps` or `hope that helps`, no subject | 0 | 0 | 0 | 1 |
| `hope this` with helps, clarifies or answers, after I or we | 0 | 0 | 0 | 0 |
| don't hesitate to reach out or get in touch | 0 | 0 | 0 | 0 |
| don't hesitate to contact | 0 | 0 | 0 | 1 |
| don't hesitate to, any verb | 1 | 0 | 0 | 6 |
| feel free to reach out, any continuation | 1 | 0 | 0 | 0 |
| feel free to contact | 1 | 0 | 0 | 0 |
| anything else offers, happy or glad to assist, praise for the question | 0 | 0 | 0 | 0 |
| What a, any adjective, question; That's a really great question | 0 | 0 | 0 | 0 |
| hope it helps, Hopefully this helps, no subject | 0 | 0 | 0 | 0 |
| feel free to, any verb, then questions, feedback or comments at the sentence end | 0 | 0 | 0 | 0 |
| Got it, Sure thing, Absolutely or Great with "!" before I'll or I've | 0 | 0 | 0 | 0 |

The one "hope ... helps" hit is "Hope that helps." in a mailing list reply, so the slot takes "this" only. The "contact" hit is a project README asking readers to write to its list, so contact is out. "Feel free to reach out" with a person named after it is the human hit from last round; the reach out and ask branches now need the sentence to end there or an if-clause or "with any" to follow. No counter text holds any branch, because the counter prompts ask for documents, not replies, so EAI-19 stays `hipotez` at `info`. "Absolutely!" alone is still out: people write it as a reply ("Absolutely! See you there."), so it counts only before a handed-over answer. `Hope this helps` without the I goes to EAI-19 at `info`, not to EAI-09: EAI-09 is a `warning` and the page lists only the form with I, while people write the bare form in mail. It is in no human or counter text.

A review then found three openers that fired on plain prose: "Absolutely, here is where we met", "Absolutely - here is" and "Of course. Here is my address". The comma, period and dash branch is back to the 0.8.0 form, "Certainly, here is" or "Of course, here is", in the new positions. "with any" after reach out or ask now needs the sentence to end within four words and no to, for, at, via, on or from in them, so "reach out with any concerns to Jane" is left alone. Of the four widenings in the last rows of the table, all at 0 on every side, only the free adjective in "What a ... question" went in: "Hope it helps" and "Hopefully this helps" are mail sign-offs like "Hope that helps", "Feel free to leave your comments" ends many human blog posts, and "Got it! I'll be there" is a human reply.

AI vocabulary, single words, texts with a match (human, counter, personal blog, /usr/share/doc), every inflected form counted:

| Word | Human | Counter | Personal blog | /usr/share/doc | EAI-01 |
|---|---|---|---|---|---|
| Additionally, at a sentence start | 10 | 7 | 0 | 26 | weak |
| Moreover, at a sentence start | 6 | 0 | 0 | 13 | out |
| Furthermore, at a sentence start | 3 | 4 | 0 | 13 | weak |
| align with | 7 | 7 | 0 | 3 | weak |
| crucial | 7 | 12 | 1 | 6 | weak |
| deep dive | 1 | 2 | 1 | 0 | out |
| emphasize, emphasizing | 2 | 2 | 0 | 11 | weak (not the base form) |
| enduring | 0 | 0 | 0 | 0 | in |
| enhance | 8 | 6 | 0 | 64 | out |
| foster, fosters, fostered, fostering | 3 | 2 | 0 | 3 | weak |
| highlight as a verb | 5 | 0 | 0 | 17 | out |
| highlighting | 2 | 4 | 0 | 35 | out |
| landscape | 2 | 2 | 3 | 8 | out (plain noun) |
| robust | 9 | 12 | 0 | 50 | out |
| valuable | 14 | 11 | 0 | 13 | weak |
| key takeaway, key insight and the like | 0 | 2 | 0 | 2 | in |
| challenge | 20 | 11 | 2 | 7 | out |
| echoed, echoes | 1 | 1 | 1 | 9 | weak |
| leverage | 6 | 5 | 0 | 7 | weak |
| matters | 4 | 32 | 5 | 14 | in |
| practical | 6 | 5 | 0 | 15 | weak |
| prioritize | 10 | 6 | 0 | 10 | out |
| steady, steadily | 2 | 12 | 14 | 0 | in |
| universally | 1 | 0 | 0 | 3 | weak |
| milestone | 3 | 5 | 0 | 1 | weak |
| holistic | 1 | 0 | 0 | 0 | out |
| seamless | 6 | 9 | 1 | 3 | weak |
| comprehensive | 3 | 10 | 0 | 31 | weak |
| streamline | 0 | 3 | 0 | 6 | weak |
| transformative | 0 | 1 | 0 | 0 | in |
| nuanced | 3 | 0 | 0 | 0 | out |
| empower | 8 | 0 | 0 | 0 | out |

A word was tried in EAI-01 at the current threshold (min 2, 1 per 300 words). Alone, each word but challenge (5 human texts), enhance (2), highlight as a verb (1) and nuanced (1) left the human rate at 0. highlighting was dropped first for its 15 /usr/share/doc texts. All of them together gave 10 human texts, 41 counter and 5 personal blog. Words were then dropped one at a time, the one that removed the most human texts first, counting the /usr/share/doc files as human too: highlight as a verb, prioritize, robust, Additionally, deep dive and nuanced. Landscape was dropped too, for a different reason (below).

Each left-out word was then added alone to the final list and measured again (EAI-01 texts, human of 738, counter of 1,049, personal blog of 350, /usr/share/doc of 771; the final list is 3, 34, 3, 1):

| Added to the final list | Human | Counter | Personal blog | /usr/share/doc | Decision |
|---|---|---|---|---|---|
| Additionally, at a sentence start | 3 | 34 | 3 | 1 | kept, later made weak: no change on either side |
| robust | 4 (5.4 per 1,000) | 39 | 3 | 2 | out |
| deep dive | 4 | 34 | 3 | 1 | out: no model gain |
| nuanced | 4 | 34 | 3 | 1 | out |
| empower | 4 | 34 | 3 | 1 | out |
| prioritize | 5 | 35 | 3 | 1 | out |
| highlight as a verb | 5 | 34 | 3 | 1 | out |
| enhance | 7 | 35 | 3 | 5 | out |
| challenge | 9 | 39 | 3 | 2 | out |
| landscape | 3 | 34 | 5 | 1 | out: it fires on the plain noun |
| landscape after an abstract modifier (competitive, digital, regulatory and the like) | 3 | 34 | 3 | 1 | out: no gain |

Bare landscape does not raise the human rate, but it counts landscape photos, and the page names only the abstract noun. Read as an abstract noun it adds no text, so it is out. milestone, holistic and Moreover are not on the Wikipedia page and were added on the tester's report: holistic adds 1 human text and no model text, Moreover is in 6 human texts and no model text, so neither is backed by the data. "make matters worse" or "better" does not count.

A review found that the first list fired on short human text: "Align with the grid. Practical tips matter." and "The crucial and valuable work." each made two matches. EAI-01 now has a weak group: a weak word adds to the count only when the text also holds a word outside the group. One stated rule sorts the words, on the single-word table above: a word is weak when it is in at least 3 human texts (the 738 plus the 771 /usr/share/doc files) and its human rate is at least half its model rate (counter and personal blog, 1,399 texts). That makes align with, crucial, emphasizing, foster, valuable, echo, leverage, practical, universally, milestone, seamless, comprehensive, streamline, Additionally and Furthermore weak; matters (human rate 0.45 of the model rate), steady, enduring, key, transformative and the 0.8.0 words stay full words. holistic and Moreover were dropped, since no model text needed them. The left-out page words were tried again as weak words: robust, prioritize, empower, challenge and enhance each still added a human or /usr/share/doc text, highlight, deep dive and nuanced added no model text, and landscape added one personal blog text but fires on the plain noun, so all stay out.

EAI-01 before and after (texts with a finding):

| | Human | Counter | Personal blog | /usr/share/doc |
|---|---|---|---|---|
| 0.8.0 list | 0 of 738 | 8 of 1,049 (7.6 per 1,000) | 1 of 350 | 0 of 771 |
| First new list, no weak group | 3 of 738 (4.1 per 1,000) | 34 of 1,049 (32.4 per 1,000) | 3 of 350 (8.6 per 1,000) | 1 of 771 |
| Final list with the weak group | 1 of 738 (1.4 per 1,000) | 29 of 1,049 (27.6 per 1,000) | 3 of 350 (8.6 per 1,000) | 0 of 771 |
| Final list, calibrate.py part `ayrilmis` (content sha256 % 10 < 3) | 0 of 208 | 11 of 304 | 0 of 117 | |

The one human text left is a 2022 blog post with leverages, valuable, milestone and matters: matters is a full word there, and the other three add up beside it. The /usr/share/doc README that says "milestones" four times is now silent, since milestone is weak; a full word repeated still counts every time. That part was not held out while words were chosen, so it is not an independent check. It is the content-hash split of scripts/calibrate.py; last round's held-out counter figure (265 texts) used a split by prompt, so the two rows are not comparable. The rule stays `hakem` at `info` with `fp_risk` `medium`.

### Families keyed on the head (2026-12-10, 0.9.0 report)

A tester of yontu English 0.9.0 found that neighbours of caught phrases still missed: "Hope this clarifies" fired, "Hope you find this useful!" did not. This round rebuilds EAI-19 around the stable head of each family (the opener, the verb, the head noun) with slots after it, and adds the tester's vocabulary to EAI-01 by the 0.9.0 rule. Before any pattern was written, 52 test sentences were fixed from the family definitions, not from the tester's strings; 0.9.0 got 29 of them right. A first version got 49; its 3 misses were the "It's worth noting" sentences, which EAI-07 now takes (below). A second batch of 25 then varied the slot words of that version ("Hope this information helps!", "Should you need any further assistance", "As an AI assistant,", "Feel free to ask me anything.", "within the realm of", "synergize", "Ultimately" without a comma): 9 were right. The slots were widened and measured again, and now 52 of the first batch and 24 of the second are right. The one left, "I hope these tips help.", was a language gate miss: yontu's lang_report counts "I" as Turkish, so a sentence with no other evidence was labelled Turkish with confidence 0.2 and blanked, even inside an English paragraph. The English runner now scores a sentence whose only Turkish evidence is the pronoun I as a tie (confidence 0), the way it already read "I hope this helps.".

The /usr/share/doc set is now 697 README, NEWS, .txt and .md files of 50 bytes to 300 KB that read as UTF-8; the 771 of the last round could not be rebuilt on this machine, so its figures are not comparable with the earlier tables. Both rows of every table below were measured on the same 697 files. Counts are texts with at least one match, development figures; nothing was held out.

EAI-19 families (human of 738, /usr/share/doc of 697, counter of 1,049, personal blog of 350):

| Family | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| Certainly, Absolutely, Of course, Sure, Sure thing, Got it, Great or Good question, Happy to help with "!" at a line start | 0 | 0 | 0 | 0 |
| The same anywhere in a sentence | 0 | 1 | 0 | 0 |
| hope this or it helps, clarifies, answers, makes sense, is or was helpful or useful; with or without I or we | 0 | 0 | 0 | 0 |
| the same with hopefully, these and up to two words before the verb (this information helps) | 0 | 1 | 0 | 0 |
| the same, help only where the sentence ends, you or with your follows | 0 | 0 | 0 | 0 |
| hope that helps and the like | 0 | 1 | 0 | 0 |
| hope you find this or it helpful or useful | 0 | 0 | 0 | 0 |
| don't hesitate to, any verb | 1 | 6 | 0 | 0 |
| don't hesitate to, any verb, then us, me or out and the sentence ends | 0 | 0 | 0 | 0 |
| feel free to reach out, ask, contact, get in touch or let me know, any continuation | 2 | 0 | 0 | 0 |
| the same, the sentence ends, an if-clause or "with any" closes it | 0 | 0 | 0 | 0 |
| should you have any questions or concerns, anywhere | 1 | 0 | 0 | 0 |
| should you have, need or require any questions, help, assistance or support, at a sentence start | 0 | 0 | 0 | 0 |
| I'm or I am here to help or assist; As an AI, or As an AI assistant, model or chatbot, with a comma or I | 0 | 0 | 0 | 0 |
| The whole rule, 0.9.0 and now | 0 | 0 | 0 | 0 |

The openers fire at a line start whatever follows, since none of them starts a line on either side, but not before a social reply (see you, thanks, I'll, will do, sounds good): "Sure! See you on Friday." and "Got it! Thanks." are what people write. Certainly! and Of course! still also fire after another sentence on the line; the others do not, so "Was it worth it? Absolutely!" stays silent. The /usr/share/doc match anywhere in a sentence is "then sure!" in a contributing guide. "Hope that helps." is a mailing list reply in /usr/share/doc, so the slot after hope takes this, these and it, not that. The /usr/share/doc hit of the widened hope family is "I hope these notes help folks who" in a NEWS file: help now counts only where the sentence ends or you or with your follows. The don't hesitate hits are "open an Issue", "report them", "take a look at it", "provide the list" and "contact\nus at" an address: the tail now ends the sentence after the verb and us, me or out, and it reads across a line break, so the wrapped "contact\nus at" no longer passes as a sentence end. "should you have any questions" in mid-sentence is a human blog line, so the rule takes it only at a sentence start. No counter text holds any family, because the prompts ask for documents, so EAI-19 stays `hipotez` at `info`.

"It's worth noting" was in no rule: EAI-07's slot takes important, crucial and essential. "it's or it is worth noting, mentioning or pointing out" is in 1 human text, 4 /usr/share/doc files and no model text; "worth noting" anywhere in 2, 5 and 1 personal blog text. EAI-07's own phrase has the same shape: 1 human text, 7 /usr/share/doc files, no model text. So the worth branch goes into EAI-07 on the same terms, at `info` with `fp_risk` now `medium`: the rule fires in 2 of 738 human texts and 10 of 697 /usr/share/doc files, against 1 and 7 before, and in no model text. "It may be worth pointing out" (2 /usr/share/doc files) is not taken. The same sweep of the genre guides found three more named tells that no rule checks: "I hope this email finds you well" and "I wanted to reach out" (0 texts on every side, but a common human mail opener) and "enhance the overall experience" (enhance was dropped from EAI-01 in 0.9.0). The guides now say so.

EAI-01: vibrant was already a full word. In the tester's text it was counted; the finding points at the first match only and named no other word, so it read as missed. The message now lists every word that counted.

Candidate words, texts with a match (human, /usr/share/doc, counter, personal blog):

| Word | Human | /usr/share/doc | Counter | Personal blog | EAI-01 |
|---|---|---|---|---|---|
| in or within the realm of | 0 | 0 | 0 | 0 | full (bare realm is in 3 /usr/share/doc files: Kerberos) |
| beacon of | 0 | 0 | 0 | 0 | full (bare beacon: 1 file) |
| to new heights | 0 | 0 | 0 | 0 | full; bare elevate is out (elevated privileges, 4 files); reached new heights is literal, so the rule takes only to new heights |
| harnessing, harness, harnesses or harnessed with the, its, their, our or your after it | 0 | 0 | 0 | 0 | full; the noun (test harness, 8 files) and the harnessed horses are out |
| synergy, synergies, synergistic, synergize | 0 | 0 | 0 | 0 | full |
| invaluable | 2 | 1 | 9 | 0 | full |
| vibrant | 0 | 0 | 0 | 1 | full (already) |
| nestled | 0 | 0 | 0 | 1 | full |
| in the heart of | 0 | 0 | 0 | 0 | full |
| renowned | 0 | 0 | 0 | 0 | full |
| exemplify and its forms | 0 | 1 | 0 | 0 | full |
| diverse array or range | 0 | 0 | 0 | 0 | full |
| commitment to | 2 | 0 | 4 | 0 | weak |
| profound, profoundly | 1 | 0 | 2 | 3 | weak |
| groundbreaking | 1 | 0 | 0 | 0 | out |
| Furthermore, at a sentence start | 3 | 12 | 4 | 0 | weak (already) |
| Ultimately at a sentence start, with or without a comma | 3 | 0 | 1 | 0 | weak |
| Moreover, at a sentence start | 6 | 11 | 0 | 0 | weak |

The 0.9.0 rule sorts them: a word is weak when it is in at least 3 human texts (the 738 plus /usr/share/doc) and its human rate is at least half its model rate; invaluable (3 human, 9 model) and commitment to (2 human) stay full words. A word goes in when, added alone to the rule, it adds no human or /usr/share/doc text. Most of the tester's words are in no text on either side, because the 2026 counter prompts ask for engineering posts and docs, not promotional prose; they go in on the tester's report, except the page's promotional words. groundbreaking, from the page's promotional list, adds a human text and no model text, so it is out; holistic stays out for the same reason. Moreover and Ultimately as weak words add no human text and no model text; they count only beside a full word. Of the page's promotional list, rich, featuring and natural beauty were not tried, enhancing stays out as in 0.9.0, and boasts and showcasing were already in.

EAI-01 (texts with a finding, `lint()` with each text's register):

| | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| 0.9.0 | 1 of 738 (1.4 per 1,000) | 0 of 697 | 29 of 1,049 (27.6 per 1,000) | 3 of 350 (8.6 per 1,000) |
| Now | 1 of 738 (1.4 per 1,000) | 0 of 711 | 31 of 1,049 (29.6 per 1,000) | 3 of 350 (8.6 per 1,000) |
| commitment to and profound as full words | 1 of 738 | 0 of 697 | 32 of 1,049 | 4 of 350 |
| With groundbreaking | 2 of 738 | 0 of 697 | 32 of 1,049 | 4 of 350 |

The human text is the 2022 blog post of the last round. The new counter texts come from invaluable, commitment to and profound. commitment to and profound are below the bar of 3 human texts, but their human rate is at least half their model rate, and a review probe ("the council restated its commitment to profound reform") fired with them as full words, so they are weak: that costs 1 counter and 1 personal blog text and no human text. The rule stays `hakem` at `info` with `fp_risk` `medium`.

#### After review (2026-12-10)

The final figures were measured with a /usr/share/doc selector that finds 711 files, not 697; the 14 extra files add no finding for any of the four rules. Texts with a finding, branch against 0.9.0 (human of 738, /usr/share/doc of 711, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-01, 0.9.0 | 1 (1.4 per 1,000) | 0 | 29 (27.6 per 1,000) | 3 (8.6 per 1,000) |
| EAI-01, now | 1 (1.4 per 1,000) | 0 | 31 (29.6 per 1,000) | 3 (8.6 per 1,000) |
| EAI-07, 0.9.0 | 1 (1.4 per 1,000) | 7 (9.8 per 1,000) | 0 | 0 |
| EAI-07, now | 2 (2.7 per 1,000) | 10 (14.1 per 1,000) | 0 | 0 |
| EAI-19, 0.9.0 and now | 0 | 0 | 0 | 0 |
| EAI-09, 0.9.0 and now | 0 | 0 | 0 | 0 |

- Sentence-opening transitions. Furthermore, Moreover, Additionally and Ultimately stay weak words, so a text whose only listed words are transitions never fires; the EAI-01 row of ai-patterns.md now says so in plain words. As full words they would add human and /usr/share/doc texts (Moreover: 6 and 11) and almost no model text (Moreover: 0).
- EAI-07 worth branch. Its new hits are all human: 1 human docs text and 3 /usr/share/doc files (Linux-PAM, libjpeg, gperftools). It stays at `info` with `fp_risk` `medium` because the tester and the review guide name the phrase, and the rule and guide now call it a style note, not a sign of AI text. worth highlighting, stressing and emphasizing and a point, thing or detail worth noting were added: 0 texts on every side. "It should be noted" is left out: 1 human text, 10 /usr/share/doc files, no model text.
- EAI-19. I'm here to also takes support, answer and guide; the contact tail also accepts whenever, anytime and at any time; feel free to ask (me or us) (about) anything fires whatever follows. Each is in 0 texts on every side. The 0 human texts of every family is weak evidence: the human corpus has blog posts, commits and docs, but no chat, forum or mail replies, and a human reply such as "Sure! The build takes ten minutes." or "Questions? Feel free to ask." fires the rule. That is why EAI-19 stays `hipotez` at `info`.
- Still not taken: "I hope that clarifies" (the slot after hope leaves out that, since "Hope that helps" is a human mail reply); "get in touch with" or "reach out to" a named desk or person; an opener followed by I'll (the social-reply carve-out); Absolutely! after another sentence on the line ("Was it worth it? Absolutely!" is human).

#### Tester report on the branch (2026-12-10)

A tester ran the branch on five texts and named shapes the rules missed, three false alarms and some inconsistencies. Each change below widens a family at its head or its slot, not by the tester's strings. The bar: on an `ai` rule a new human hit is a false alarm, and a change that adds more than about 2 per 1,000 human texts is rejected; on a `density` rule a human hit where the advice applies is a true hit. Texts with a finding, the branch before and after the change (human of 738, /usr/share/doc of 697, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-04, before | 0 | 0 | 0 | 0 |
| EAI-04, now | 0 | 1 (1.4 per 1,000) | 0 | 0 |
| EAI-05, before | 0 | 0 | 0 | 0 |
| EAI-05, now | 0 | 0 | 1 (1.0 per 1,000) | 0 |
| EAI-11, before | 1 (1.4 per 1,000) | 1 (1.4 per 1,000) | 0 | 0 |
| EAI-11, now | 2 (2.7 per 1,000) | 1 (1.4 per 1,000) | 0 | 0 |
| EAI-14, before | 5 (6.8 per 1,000) | 0 | 33 (31.5 per 1,000) | 0 |
| EAI-14, now | 5 (6.8 per 1,000) | 0 | 55 (52.4 per 1,000) | 0 |
| EDN-05, before | 12 (16.3 per 1,000) | 23 (33.0 per 1,000) | 0 | 0 |
| EDN-05, now | 12 (16.3 per 1,000) | 38 (54.5 per 1,000) | 0 | 0 |
| EAI-01, EAI-06, EAI-17, EAI-19, before and now | unchanged | unchanged | unchanged | unchanged |

- EAI-04 reads a family: an unnamed group (experts, critics, observers, analysts, scholars, researchers, scientists, commentators, historians, economists, or some, many or most people) with a reporting verb, now with recommend, warn, claim, contend, maintain and point out, plus "studies show", "suggest" or "indicate". The new hit was "Some people say PBKDF2 is insecure?", a numbered FAQ title (5.11) that the answer below it takes up; the question exclude of a later round did not read past the dot in 5.11, and since the review before release (below) the rule leaves it alone. "Studies have shown" and "research shows" are left out: each is in a human text (2 in all) and in no model text.
- EAI-05 takes setbacks, obstacles, hurdles, difficulties, headwinds, limitations, drawbacks and shortcomings beside challenges after despite and a determiner.
- EAI-11 takes "To summarize,", "In closing," and "All in all," where they open a paragraph. "All in all," is in one human blog post and no model text; it goes in on the same terms as "Some people say" above, one text under the bar.
- EAI-14 takes "so the". The first round left "so the" out because people write it as a result clause. A "so" after a negation on the same line ("does not receive the tag so the default is used") is that result clause, and the rule now leaves it alone. With that exclude, one human commit text is gained ("adds safe navigation operator so the method is falsy") and one is lost (a "so it doesn't" after a negation), while model texts go from 33 to 55. The exclude reads one line, so a negation on the line before a wrapped "so" is not seen. "so we" is still left out: it adds 4 human texts and no model text.
- EDN-05 takes "is not able to" and "isn't able to", which read as "cannot". All 15 new /usr/share/doc hits are of that kind ("the module was not able to retrieve the user name"), so they are true hits for a plain-language rule. The one-word "unable to" is left alone: it is not a wordy phrase, and it would add 3 human texts and 9 more /usr/share/doc files.
- EAI-19: "hope this clears things up" (or clears it up, or clears up the confusion), "You're absolutely right that" and praise for the question as a full sentence ("That's an insightful question about X.") join their families. A sentence that opens with "Should you have any questions" and then sends the reader to a person or desk after a comma ("ask Ana in the platform channel") is left alone, as feel free to reach out to a named person already was. 0 texts on every side, before and after.
- SD-16 in compare no longer counts the free of "feel free": cutting the sign-off "Feel free to ask." removes no offer.
- Left out, with the guide changed to say so: EAI-06 without the serial comma ("speed, memory and accuracy") adds 12 human texts and 34 /usr/share/doc files, so only serial-comma lists count. "harnesses" or "harnessed" before a word other than a determiner or possessive cannot be told from the noun plural ("the integration harnesses run nightly"), so harness counts only as harnessing or before the, its, their, our or your. EAI-17 reads the opener, not the meaning: most of its model hits are plain reports ("Nobody complained", "Nothing worked"), so narrowing it to verdicts would leave little; its message and guide row now say that a plain report fires too.
- Register: content cues pick docs, commit, blog or neutral, never email or chat, and "I" or "my" pull a text toward blog. SKILL.md and the email and chat guides now say to pass `--genre`. `--enable all` changes nothing today because no English rule is off by default, and it does not lift a register limit; the CLI help and the MCP description now say so.
- The held-out sets of the last two tester rounds score the same as before this change: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

#### Second tester report on the branch (2026-12-10)

A second tester run named eight missed shapes, six false alarms and nine places where a guide said more than the linter does. Each change keys a family on its head and a slot, or makes the guide say what the rule reads; the tester's sentences are test examples only. The /usr/share/doc selector now finds 767 files. Texts with a finding, the branch before and after (human of 738, /usr/share/doc of 767, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-03, before | 0 | 1 (1.3 per 1,000) | 1 (1.0 per 1,000) | 0 |
| EAI-03, now | 0 | 1 (1.3 per 1,000) | 0 | 0 |
| EAI-08, before | 0 | 1 (1.3 per 1,000) | 5 (4.8 per 1,000) | 0 |
| EAI-08, now | 0 | 1 (1.3 per 1,000) | 5 (4.8 per 1,000) | 1 (2.9 per 1,000) |
| EAI-12, before | 4 (5.4 per 1,000) | 0 | 81 (77.2 per 1,000) | 15 (42.9 per 1,000) |
| EAI-12, now | 4 (5.4 per 1,000) | 0 | 80 (76.3 per 1,000) | 15 (42.9 per 1,000) |
| EAI-13, before | 6 (8.1 per 1,000) | 0 | 54 (51.5 per 1,000) | 0 |
| EAI-13, now | 6 (8.1 per 1,000) | 0 | 51 (48.6 per 1,000) | 0 |
| EAI-14, before | 5 (6.8 per 1,000) | 0 | 55 (52.4 per 1,000) | 0 |
| EAI-14, now | 6 (8.1 per 1,000) | 0 | 59 (56.2 per 1,000) | 0 |
| EAI-18, before | 1 (1.4 per 1,000) | 0 | 18 (17.2 per 1,000) | 7 (20.0 per 1,000) |
| EAI-18, now | 1 (1.4 per 1,000) | 0 | 33 (31.5 per 1,000) | 12 (34.3 per 1,000) |
| EAI-04, EAI-05, EAI-09, EAI-19, EDN-01, before and now | unchanged | unchanged | unchanged | unchanged |

- EAI-18 and EAI-08 take the past tense and a full verb. The copula family is wasn't or weren't with just, only, merely, simply or about, or was or were not or never with just, only, merely or simply; the restart agrees in tense (it was, they were, this was, that was, or but). The full verb is didn't, don't or doesn't just with a verb, then a pronoun and a verb after the comma or dash. No human text is added.
- EAI-14 takes a digit or a closing parenthesis before so, and the finding now starts at so, so a code span or a snake_case name before it no longer makes the match touch masked text. The one new human text is "Renamed BRANCH_TAG to GIT_BRANCH so the branch name can be reused", a purpose clause of the kind the rule reads, one text under the bar.
- EAI-04 takes finding and forecast verbs (found, showed, expect, predict, estimate, have found, have shown) and an adverb after have (have long warned), and leaves out a group after the, these, those, our, their, its, his, her, two or three, which points back to a group the text has named. EAI-05 takes in spite of and notwithstanding. EAI-09 takes the knowledge-cutoff note from its head ("as of my last update", "my training data goes up to", "my knowledge cutoff is") and a refusal only with request ("I can't help with that request", "I cannot fulfill this request"), and skips quoted text; its new phrases are said to the user, so the stop hook lists them as advisory. EAI-19 takes an offer of more output ("let me know if you'd like me to", "would you like me to" or "do you want me to", then a verb of writing or explaining), "I'd be happy to walk you through" or "explain", "I apologize for the confusion" or "oversight", and "Glad you asked!". All of these are in 0 texts on every side, so the rows are unchanged; the human corpus has no mail or chat, so for EAI-19 that is no evidence of safety. "Sorry for the confusion", "Apologies for the confusion" and offers to do something other than write (send the logs, call first) are left out: people write them in mail.
- EAI-03 takes cementing, demonstrating and marking before a turning point, milestone, chapter, era, shift or moment. After the significance verbs the next word must be a determiner, a possessive or how, that, what or why, so a literal "highlighting each broken post with paint" is left alone; the one counter text lost had a bare adjective there. ", reminding me that" is left out: people write it in personal posts.
- False alarms. EAI-12 leaves out a correction set off by commas inside a clause that goes on ("not the south one, after 6pm"); before and, but, because and the like it still counts. EAI-13 counts keeping only with from after it: ", keeping the old name as an alias" says how. EDN-01 leaves out in order to right after a form of be, stay or remain, and after put, keep, sort or arrange with a short object, where in order is a state ("must be in order to pass"); some real purpose uses after those verbs are lost too. Text in single quotes, straight or curly, is now masked like double quotes for the rules that skip quotations (EAI-01, EAI-09, EAI-19, EST-04); an apostrophe between letters does not end the quote.
- Left out, with the guide changed to say so: EAI-06 items of three words ("shorter close cycles") add 2 human texts and 8 /usr/share/doc files, so items stay at one or two words. EST-07 with one long sentence adds 13 human texts and 105 /usr/share/doc files, so it still needs two. EST-03 is a share over the whole text, kept in step with the Turkish rule, not a run. EAI-15 and EAI-17 read the opener: a habit such as "Every Tuesday" fires because 26 of 1,399 model texts and no human text open a sentence with Every and a time word, and "No amount" is in 1 counter text and no human text, so both stay and the guides list them. "**Sure!**" after another sentence stays silent: only Certainly! and Of course! fire there, bold or not.
- The held-out sets of the last two tester rounds score the same as before this change: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

#### Third tester report on the branch (2026-12-10)

A third tester run named four missed shapes, four false alarms and seven places where a guide and the linter disagreed. Texts with a finding, the branch before and after (human of 738, /usr/share/doc of 767, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-03, before | 0 | 1 (1.3 per 1,000) | 0 | 0 |
| EAI-03, now | 0 | 1 (1.3 per 1,000) | 1 (1.0 per 1,000) | 0 |
| EAI-04, EAI-09, EAI-14, EAI-19 and the language change, before and now | unchanged | unchanged | unchanged | unchanged |

- Language. yontu's lang_report counts the pronoun I as Turkish, and the last round only handled a sentence with one I. A sentence with two ("I think I broke the build.") was still blanked, and a text made of such sentences was not linted at all. The English runner now takes every I out of the Turkish evidence: a sentence left with English evidence is English, one left with none is a tie that drops its findings to `info`. Only one personal blog text changed, by one EAI-16 match.
- EAI-03 takes a possessive my or your after its verbs, and signalling or illustrating before a noun of significance (a shift, a change, the end, the importance, the limits, the value). The bare verbs, and signifying, took 5 /usr/share/doc files ("illustrating the usage of the SDK", "signaling the deprecated code"), 6.5 per 1,000 over the bar, so the noun is required.
- EAI-04 takes discover, caution and think as verbs and doctors and physicians as groups, and leaves out some people say grace, hello, thanks or a prayer, which report no claim. EAI-09 reads I'm unable to as written (the pattern had a space before the apostrophe) and takes "I don't have access to real-time data" with the cutoff note. EAI-14 leaves out Do so at a sentence start, as it already left out do so, and does so and did so anywhere. EAI-19 applies the social-reply exception to Certainly! and Of course! after another sentence too, and the exception now takes happy with anything but to after it, no problem, enjoy and good luck. None of these moved a corpus text.
- compare. The not of the EAI-18 form with a comma or dash and a new subject ("isn't just a repair, it's a rebuild") is no longer counted, as the not of "not just X but Y" was not. A negation inside chatbot residue that lint says to delete (EAI-09, EAI-19) is not counted either, so cutting "don't hesitate to contact us" passes. A bare "It's not X, it's Y" still counts: it denies X.
- Guides changed to say what the rules read: EAI-08 counts the bare "It's not X, it's Y" that EAI-18 leaves alone, so two of them give an EAI-08 finding; EAI-11 skips a text's first paragraph; EST-05 needs three emoji in a text.
- The held-out sets of the last two tester rounds score the same as before: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

#### Fourth tester report on the branch (2026-12-10)

A fourth tester run named ten missed shapes, five false alarms and eight places where a guide and the linter disagreed. Each change keys a family on its head and a slot, or makes the guide say what the rule reads; the tester's sentences are test examples only. Texts with a finding, the branch before and after (human of 738, /usr/share/doc of 767, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-08, before | 0 | 1 (1.3 per 1,000) | 5 (4.8 per 1,000) | 1 (2.9 per 1,000) |
| EAI-08, now | 0 | 1 (1.3 per 1,000) | 6 (5.7 per 1,000) | 1 (2.9 per 1,000) |
| EAI-18, before | 1 (1.4 per 1,000) | 0 | 33 (31.5 per 1,000) | 12 (34.3 per 1,000) |
| EAI-18, now | 1 (1.4 per 1,000) | 0 | 43 (41.0 per 1,000) | 17 (48.6 per 1,000) |
| EDN-01, before | 44 (59.6 per 1,000) | 143 (186.4 per 1,000) | 0 | 0 |
| EDN-01, now | 45 (61.0 per 1,000) | 144 (187.7 per 1,000) | 0 | 0 |
| EDN-03, before | 14 (19.0 per 1,000) | 26 (33.9 per 1,000) | 0 | 0 |
| EDN-03, now | 15 (20.3 per 1,000) | 27 (35.2 per 1,000) | 0 | 0 |
| EAI-02, EAI-04, EAI-06, EAI-09, EAI-14, EAI-19, EDN-05, before and now | unchanged | unchanged | unchanged | unchanged |

- EAI-18 and EAI-08 take the restart after a full stop on the same line ("This isn't about bread. It's about the people who bake it."), for the forms with just, only, merely, simply or about; a restart with But and the bare "It's not X. It's Y." are left out. Before But was left out, a /usr/share/doc file ("it's not recommended on highly loaded systems. But can be") fired EAI-08.
- EDN-01 reads in the event of with in the event that, as its source line names both, and EDN-03 reads a wide variety of. The new human texts are the phrase itself, 1 each. A broad, broader or wider range of added 2 more human texts, over the bar, so it is left out and the rule says so.
- EAI-02 reads stand and serve in every form before a, an, the, proof, testament, evidence or a bare plural (stand as symbols, serve as landmarks). EDN-05 reads am and I'm. EAI-09 reads "as of my knowledge cutoff" without last, and "I can't browse the internet" or the web where the clause ends. EAI-19 takes I trust with the hope slot (I trust this explanation is useful), praise for a point (That's a great point, You raise an excellent point; good, fair and valid point are left out), and a delivery line before a colon or with of your (Here is a revised version of your paragraph:, Here's a breakdown of the costs:). A bare "Here is a revised version of the paragraph" is left out because people send it in mail. EAI-14 reads a subject with a capital letter (so CI passes). None of these moved a corpus text.
- False alarms. EAI-09 reads I hope this helps only where the clause ends within two words; with a longer clause ("I hope this helps explain why the delivery was late") it is an EAI-19 info finding. The two cannot be told apart by form: the AI fixture's "I hope this helps reviewers understand the change" and a held-out "helps you decide between the two frameworks" have the shape of the tester's human "helps you decide before the meeting", so the human sentence drops from warning to info rather than to silence. EAI-04 leaves out a question, a group after if, whether, unless, what, how, why, do, does or did, and a group after both. EAI-06 leaves out a list made only of weekdays or months. EAI-19 reads I'd be happy to help only at the clause end or before you or with that, this, any or your, and never before an if-clause; I will, we will and I'd or we'd love joined the social replies after an opener.
- EAI-12 is unchanged. Requiring the word after not to repeat before the comma (a lesson, not a failure) took human texts from 4 to 2 of 738 but counter texts from 80 to 59 of 1,049 and personal blog texts from 15 to 9 of 350, and it lost the model form itself ("an afternoon, not a rewrite", "genuine demand, not an attack"). "I wanted bread, not a project" stays a known false alarm, and the guide says a bare noun ("tea, not coffee") is what the rule leaves out.
- compare. SD-07 counts a closed list of words that negate by a prefix or by degree: unable, unlikely, impossible, improbable, incapable, unwilling, unnecessary, rarely, seldom, hardly and scarcely. So "unable" to "able" is an error and "unable" to "cannot" is not. A prefix rule was not taken: it would read unit, under and important. SD-08 has an advice group (should, ought to), so dropping should is a warning and should to must names both groups. The about form of EAI-18 is rhetorical only when the restart repeats about, so "This isn't about bread. It's about the people." to "This is about the people." passes, while "The outage was not about the cache. We checked the logs." keeps its not. After a full stop only a copula restart on the same line (it's, this is, they're) makes a not rhetorical.
- Left out, with the guide changed to say so: lists of people or things in EAI-06 (my grandmother, my aunt, and my uncle; bread, cheese, and olives) cannot be told from a rhetorical triad without a noun lexicon. A comma before so stops EAI-14, because after a comma so most often gives a result. The EAI-01 row of ai-patterns.md now names every counted word.
- The held-out sets of the last two tester rounds score the same as before: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

#### Fifth tester report on the branch (2026-12-10)

A fifth tester run named seven missed shapes, one false alarm and four places where a guide and the linter disagreed. Each change keys a family on its head and a slot, or makes the guide say what the rule reads; the tester's sentences are test examples only. Texts with a finding, the branch before and after (human of 738, /usr/share/doc of 767, counter of 1,049, personal blog of 350):

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-14, before | 6 (8.1 per 1,000) | 0 | 59 (56.2 per 1,000) | 0 |
| EAI-14, now | 6 (8.1 per 1,000) | 0 | 61 (58.2 per 1,000) | 0 |
| EAI-02, EAI-03, EAI-08, EAI-09, EAI-17, EAI-18, before and now | unchanged | unchanged | unchanged | unchanged |

- EAI-14 reads a plural subject and a bare verb after so (so callers get, so clients refetch, so users see) without its verb list: the verb must not end in s or ed and must not be a common past form (saw, left, got), a preposition or a function word, so a result such as "Tests failed so users left the page" is left alone. An adverb in -ly before so no longer stops the rule (Return early so). The two new counter texts are the plural form; no human text was added. A singular subject still needs a verb from the list or one ending in s.
- EAI-02 takes one of and both after serve as and stand as. EAI-03 takes ", paving the way for"; paving the way to is left out, as it is often a real path. EAI-09 takes "my knowledge was last updated" and "I was last trained on data from" with the cutoff note, and the stop hook lists both as advisory; last is required after updated, and data must come right before from, so "My knowledge base is updated every night" and "trained on data entry" are left alone. EAI-17 takes Not a single. EAI-18 and EAI-08 take the progressive with a restart that agrees (aren't simply fixing a wall, we're rebuilding trust). None of these moved a corpus text.
- False alarm. EAI-18 paired "was not merely good but the best I have made" with the It was of the next sentence. A bare but between the head and the restart now ends the span in EAI-18 and EAI-08, so the sentence is read only as the not merely X but Y form.
- compare. SD-07 still counts negations over the whole text, and when the totals agree it now matches sentences by their content words (each the other's closest, Dice 0.5 or more, a tie going to the nearer sentence, unchanged sentences set aside, and only the total read past about 500 changed sentences a side) and reports an error when one sentence lost a negation and another gained one. "The gate does not open on Sunday. The ramp is closed." to "The gate opens on Sunday. The ramp is not open." is now two errors; a reordered, merged or restated text keeps its count. Two opposite changes inside one sentence still cancel, and the guide says so. compare reads I'm as a restart of the EAI-18 form. SD-05 no longer reads a word in a square-bracket placeholder ("[Source] predicts") as a new name, as SKILL.md asks for [placeholder]; link text before a URL is still read.
- Guides changed to say what the rules read: the EAI-02 slot in docs.md, the subject and verb of EAI-14 in commit.md and ai-patterns.md, and the sentence-level negation count and the placeholder in ai-patterns.md.
- The held-out sets of the last two tester rounds score the same as before: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

#### Review before release (2026-12-11)

A review of the branch found two compare holes, a lint mask that hid findings and two slow paths. Texts with a finding, before and after the fixes (human of 738, /usr/share/doc of 771, counter of 1,049, personal blog of 350). The /usr/share/doc count here comes from a 771-file selection, not the 767 of the fifth round, so its EST-07 figures do not compare with that table:

| Rule | Human | /usr/share/doc | Counter | Personal blog |
|---|---|---|---|---|
| EAI-04, before | 0 | 1 (1.3 per 1,000) | 0 | 0 |
| EAI-04, now | 0 | 0 | 0 | 0 |
| EST-07, before | unchanged | 172 (223.1 per 1,000) | unchanged | unchanged |
| EST-07, now | unchanged | 171 (221.8 per 1,000) | unchanged | unchanged |

- EAI-04. The question exclude now reads past a dot inside a token, so a numbered question (5.11 Some people say ...?) is left alone like any other question.
- EST-07. The runner no longer reads the -I of a compiler flag as the pronoun I, so a shell block in an INSTALL file is blanked as before instead of linted.
- Single quotes. The mask for quoted text no longer runs across a sentence end and no longer opens at a digit, so an elision ('90s, 'em) cannot pair with a later plural possessive (players') and hide a finding. No corpus text moved.
- compare. The rhetorical not of the EAI-18 restart is left out only when the rewrite also drops its head, the restrictor and the next words: "can't just delete the file, it breaks the build" to "can just delete the file, ..." is an SD-07 error again, as on main. Two sentences that swapped a negation are a warning, not an error, since a lexical rewrite (handled tabs fine to never had trouble with tabs) matches the same way. SD-08 counts "unable to" as possibility and skips the chatbot residue, so "unable to" to "cannot" and deleting "I cannot fulfill this request." give no finding.
- Speed. The exclude of a rule is read once per line, not once per match, and compare counts negations per sentence by bisection; a 50,000-character line no longer takes seconds.
- EAI-07 keeps the worth forms. They match no model text, but neither does "it's important to note": the base phrase has 1 human text, 7 /usr/share/doc files and no model text, so the worth forms are true matches of the same style note, at info. Without them heldout4 would catch 9 fewer of 84.
- The held-out sets score the same as before: 15 of 24 caught with no false alarm in 16, and 58 of 84 with no false alarm in 56.

## Turkish rules mined (2026-12-07)

Measurement files: [`tr-20261207-0f22f8c-1.json`](calibration/tr-20261207-0f22f8c-1.json) for the first-round corpus (`teknik`, `commit`) and [`tr-20261207-0f22f8c-2.json`](calibration/tr-20261207-0f22f8c-2.json) for the second-round corpus. Both were taken at commit 0f22f8c, so they carry a suffix instead of differing by commit. The counter corpus is the one in [Counter corpus](#counter-corpus), with the regenerated `blog` answers.

The search used the method of [English rules mined](#english-rules-mined-2026-12-07): development parts only on both sides, the same bar fixed before the search (at least 10 counter findings, at least 4 of the 7 families at twice the human rate or more, a human rate under 0.5 per 1,000 words, a ratio of at least 3 or no human finding, and an AUC of at least 0.55), patterns built from suffixes, function words and punctuation rather than topic words, and a second reviewer who tried to reject each candidate. The held-out part was not fresh: the existing rules had been scored on it. Before it was scored, the same gate as in the [second English round](#second-round-2026-12-07) was fixed: human rate under 0.5, ratio at least 2 or no human finding, AUC above 0.5, and at least 5 counter findings from at least 3 families, with the model side held out by prompt.

24 candidates were proposed and 10 survived review. Of the 10:

- Two `hukuk` candidates (a semicolon followed by a resumptive demonstrative, and "X biçimde" in place of "X şekilde") never fire: the `hukuk` profile turns off the `ai-iz` layer. They were dropped.
- A chain of "-mAlI" obligations held back before a comma or "ve" in `teknik` failed the gate: its held-out human rate was 0.516 per 1,000 words.

All 14 rejected by review cleared the bar on the numbers. Review rejected them because they flag ordinary correct Turkish, because the prompts invite them, or because they contradict the skill's own advice. Among them are five `ui` patterns ("Lütfen", "başarıyla", "Tekrar deneyin", "geçerli bir ... girin", "bu işlem"), "böylece" and "bu sayede" in `commit`, "-DIğInI göster-" in `akademik` (the `akademik` profile recommends this frame), and "sabah saatlerinde" and "-DIğInI belirterek" in `haber`. For the last one the gap comes from where the human news texts were sampled.

A review of the seven rules then found that AI-C22 ("-DIğInI ortaya koy-" in `akademik`) flags the frame that the skill's references recommend for academic text, the same reason "-DIğInI göster-" was rejected. It was dropped, and its id is not reused. The review also found false alarms in four rules, which were narrowed after the held-out score had been seen: AI-C19 no longer counts "sırasıyla", "tamamıyla", "tümüyle" and "bütünüyle", AI-C20 needs at least three letters in the brackets (so "Türkçe (tr)" no longer fires), AI-C23 skips future participles ("karşılayacağı biçimde"), and AI-C24 fires only at the start of a sentence. Some known false alarms remain: AI-C20 on a role or brand in brackets ("Kullanıcı (admin)"), AI-C21 when the source is an institution ("... Kurumu aracılığıyla elde edilmiştir"), AI-C23 on common phrases such as "uygun biçimde", and AI-C25 when no speech is reported ("sevincini dile getirdi").

Six rules remain; the figures are for the narrowed rules:

| Rule | Register | Development: counter raw (per 1,000), human raw (per 1,000) | Held-out: counter raw (per 1,000), human raw (per 1,000) | Held-out ratio | Held-out AUC | Families that fired, held-out |
|---|---|---|---|---|---|---|
| AI-C19 (three or more "-(s)IylA" instrumentals in one paragraph) | `teknik` | 46 (1.66), 0 (0) | 19 (1.79), 0 (0) | `null` | 0.60 | 6 |
| AI-C20 (English gloss in brackets after a Turkish word) | `commit` | 32 (6.08), 8 (0.30) | 5 (2.69), 1 (0.09) | 31.7 | 0.52 | 3 |
| AI-C21 ("aracılığıyla", "yoluyla" before a method verb) | `akademik` | 109 (2.20), 1 (0.04) | 26 (1.85), 1 (0.07) | 24.7 | 0.65 | 7 |
| AI-C23 (bare "X biçimde" adverb, without "bir") | `akademik` | 117 (2.36), 5 (0.22) | 28 (2.00), 4 (0.30) | 6.6 | 0.64 | 6 |
| AI-C24 (sentence opens with "Yetkililer," or "Ekipler,") | `haber` | 72 (2.60), 1 (0.04) | 37 (1.75), 1 (0.12) | 14.4 | 0.60 | 7 |
| AI-C25 (speech verbs such as "vurguladı", "ifade etti" instead of "dedi") | `haber` | 92 (3.33), 8 (0.34) | 63 (2.99), 4 (0.48) | 6.1 | 0.65 | 7 |

The counter columns hold the model side out by prompt and are counted by the engine; the human columns are from the measurement files, which govern where the mining script counts differently (it found 7 development findings for AI-C25, not 8). AI-C20 only just passes, with 5 held-out counter findings from 3 families, and AI-C25 is close to the human limit at 0.48 (0.4846). All six are `hipotez` at `info` and limited to the register they were measured in. Each separates weakly (AUC 0.52 to 0.65). The search stopped after one round per register, so it is not exhaustive. None is `veri`: the blind review by people has not been done. The scripts and candidate records are in [yontu-derlem](https://github.com/senrecep/yontu-derlem) (`en/kural/`, which holds the Turkish records too).

### Families after the 0.19.0 report (2026-12-10)

The tester's fourth report listed Turkish forms that still missed on unseen text. Each change below is keyed on a stable head (a pronoun and its verb's person, an opener, a head noun) rather than on the tester's sentence, and was measured with `engine.lint` per text in its own register with default settings. Human side: `insan` and `insan2` (6,231 texts) plus the `kaynak2` blog posts (2,545 texts), 8,776 texts. AI side: `karsi` and `karsi-blog-kisisel`, 2,800 texts. The "notr" column runs the same texts with no register, the path a user takes who names none. Counts are texts with a finding.

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| DA-01 (`tdk` warning) | verb agreement instead of a word list | 40 (42 hits, all real errors) | 0 | 40 | 0 |
| YZ-10 (`tdk` warning) | carries the ST-41 forms too | 8 (all real errors) | 0 | 8 | 0 |
| AI-L6 (new, `ai-iz` info) | emotion noun + first person plural "duy-" ("gurur duyuyoruz", "heyecan ve onur duyacağız") | 0 | 2 | 0 | 2 |
| YS-A98 (new, `yogunluk` info) | change noun + passive finite "kaydedil-" ("değişim" included, "değişiklik" not) | 0 | 1 | 0 | 1 |
| AI-B17 (`ai-iz` info) | adds "Bu, ... bir kanıtıdır." at sentence level | 0 | 2 (both the old adjective form) | 0 | 2 |
| AI-B31 (new, `ai-iz` info) | "ortaya koymaktadır", off in `akademik` | 0 | 0 | 3 | 35 |
| YS-A89 (`yogunluk` info) | on in `haber`, `commit`, `ui` | 0 | 0 | 0 | 0 |

DA-01 found 24 human hits before the change and 42 after; the diff of the two versions on every text gained 18 real errors and lost none. Two of the gains are a second person plural conditional after "sizde" ("sizde ... karşılaşırsanız"). The 40 texts are not 40 writers: 38 are posts from one `kaynak2` blog, and `insan2/blog/0052.txt` is one of those posts again, so 39 distinct texts and 2 writers. Across the human corpus the locative "onlarda" and "bizde" with an agreeing verb are rare, so the locative guard (verbs of place, a plural subject before "onlarda", the aorist of "biz") rests on written negatives in the rule and in `tests/test_kacirilan.py`, not on corpus counts. YZ-10 and ST-41 split one error by stem class; the eight human hits are the same in both versions, one inside quoted dialogue and two the same post published twice.

Left out, and why:

- A single "Bu, ... anlamına gelir" (B12). The bare phrase is as frequent in human text as in AI text (21 and 8 texts, about 0.017 per 1,000 words on both sides). The narrower shape that opens with "Bu," and ends the sentence fired in 8 human texts and 1 AI text. AI-B12 keeps counting it at two uses; the guide row now says why one use is silent.
- "bir kanıtıdır" and "bir göstergesidir" mid-sentence (B17). Human 6, AI 3 texts, with news and blog sentences such as "bir süreklilik göstergesidir". Only the sentence-level shape after "Bu" went in; it fired nowhere in either corpus, so its separation is unmeasured.
- "ortaya koymuştur". Human text uses it literally ("bu romanı ortaya koymuştur") and in law (2 texts); AI-B31 takes "-mAktAdIr" only. In `akademik` "ortaya koymaktadır" is in 5 of 105 human abstracts and 68 of 350 AI abstracts; the register treats "-mAktAdIr" as its own term, so the rule is off there, as AI-C22 was.
- "önem arz etmek" in `notr`, `akademik`, `blog`, `teknik`. Human 12 texts (akademik 5, blog and kaynak2 6, teknik 1) against AI 2 (both `hukuk`, where the rule is off). It is a human writer's phrase as much as a model's.
- The singular "-mAktAn mutluluk duyarım" (2 human blog posts announcing their own news), reported speech ("gurur duyduğunu söyledi") and the past ("mutluluk duyduk").
- "kaydedilemedi", "kaydedildiğini" and the active "artış kaydetti": the three human matches of the noun + "kaydet-" family were negatives and participles in news text, and the active form is ordinary news style.
- "değişiklik kaydedildi" (YS-A98). In interface text it means "change saved"; the AI `ui` texts have "değişiklikler kaydedildi" more than 20 times. "değişim" went in instead (0 human, 0 AI texts).
- The adjective "mutluyuz", "heyecanlıyız" without "-mAktAn" before it (AI-L6). It is in 3 human blog posts ("heyecanlıyız :)"); only the emotion noun + "duy-" form is keyed on its head alone, at 0 human and 2 AI texts.

#### Second pass: the guide's own examples (2026-12-10)

The next report checked every example the guide `ai-oruntuleri.md` marks "tek geçiş" and found that most of the D, A8, C16 and E examples gave no finding. Each family was widened on its head and measured the same way (8,776 human and 2,800 AI texts; "notr" is the same text with no register). A widened rule that is not in the table fired in neither corpus before or after: AI-D1 (sentence-initial "çok haklısınız"), AI-D2 (second person feeling noun + "normal", "kendine nazik ol"), AI-D5 ("uzmanlar diyor ki"), AI-D9 ("her şeyin bir dengesi var"), AI-A6 ("Hepimizin bildiği gibi"), AI-A7 ("Tüm bunlar göz önüne alındığında"), AI-A8 ("(Önemle) belirtmek gerekir ki"), AI-B1 ("Günün sonunda" + "hepimiz", "önemli olan"), AI-B14 ("seni iyi bulur"), AI-B15 ("çekinmeden yazın"), AI-C16B (new: "küçük X'lerden dev Y'lere kadar"), AI-E4 and AI-E5 after an exclamatory opener, AI-E6 (bare "bir yapay zekâ olarak" with a first person singular verb), UN-08 ("mıydı.").

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| AI-D6 (`ai-iz` info) | "Unutma," as well as "Unutmayın," at sentence start | 5 → 5 | 7 → 37 | 5 → 5 | 7 → 37 |
| AI-D8 (`ai-iz` info) | "açık/dürüst konuşayım, olayım", "sana bir sır vereyim" | 0 → 1 | 14 → 22 | 0 → 1 | 14 → 22 |
| NK-05B (`tdk` info) | any counted noun after "1,500", not only units; not after a hyphen or an English word, not before a measure unit | 3 → 6 (3 new, all real errors) | 0 | 3 → 6 | 0 |
| NK-07 (new, `tdk` warning) | "Mart 3, 2026" and "1st" before a Turkish noun | 1 (a real error) | 0 | 1 | 0 |
| CZ-06 (`tdk` warning) | any word after "üç-beş", not only units | 1 → 1 | 1 → 3 | 1 → 1 | 1 → 3 |
| ST-42 (new, `stil` info) | "ve/veya", only when a genre is given, off in `hukuk`, `resmi`, `akademik` | 12 | 0 | 4 | 0 |
| SY-05 (`tdk` info) | silent where NK-04 already warns ("3.5 milyon") | 27 → 18 | 3 → 3 | 27 → 18 | 4 → 4 |

The new human D8 hit is "Açık konuşayım" in a 2008 blog post. The three new NK-05B hits are "2,300 hava trafik kontrolörü", "1,342 kayıtlı seçmen" and "400,000 GB-s" in Turkish sentences; the English guard keeps out "with 37,069 install bases" and the hyphen guard an exam code list ("70-502,503"). The NK-07 hit is "Mayıs 9, 2014". With no genre ST-42 would fire in 27 human texts (3.1 per 1,000), most of them law text the content guess leaves at `notr`, so it runs only when a genre is given. With `--enable all` and no genre, ST-18 ("Bu türde birinci tekil kişi beklenmez") had fired in 1,664 human and 822 AI texts; it now runs only in `akademik`.

Left out, and why:

- Three "-ArAk" converbs in one sentence. Such a sentence is in 122 human texts (13.9 per 1,000) and 53 AI texts (18.9 per 1,000); the coordinated "X-ArAk, Y-ArAk ve Z-ArAk" shape is in 5 human texts and no AI text. AI-C3 keeps its ratio.
- "Özetle," at sentence start (A7): 19 human texts, 2 AI texts.
- "açık konuşmak gerekirse" (D8): 3 human blog posts, no AI text.
- "günün sonunda" without the comma and without a subject such as "hepimiz" (B1): 25 human texts, 8 AI texts, mostly the literal "at the end of the day".
- "X'ten Y'ye kadar her/tüm/geniş" without the paired size adjectives (C16B): 12 human texts, 10 AI texts, many of them "X'ten tutun Y'ye kadar".
- "her şeyin bir bedeli var" (D9): an ordinary saying; only "dengesi", "zamanı", "sırası" went in.
- "tam da", "gerçekten de", "esasen", "nihayetinde" (A8): common in human prose; the guide now says they are not caught.
- "14:30" stays an info note (NK-03): the colon is in 46 human texts in their own register. The guide now says so next to the "3.5" warning.

#### Third pass: the tester's second report (2026-12-10)

The next report listed 14 misses, 9 false alarms and 10 places where the guide and the linter disagreed. Each fix is keyed on a head (a praise adjective before "bir soru", a person's name before "'de", a verb's person ending before "ki") and was measured as above (8,776 human and 2,800 AI texts, own register and `notr`). These widened rules fired in neither corpus before or after: AI-D1 (praise adjective + "bir soru/gözlem/tespit/nokta" at sentence start, "bir noktaya değindiniz"), AI-D2 ("böyle hissetmeniz çok doğal", "kendinize şefkat gösterin"), AI-E2 ("Başka bir konuda yardımcı olabilir miyim?"), AI-E6 ("Ben bir yapay zekâ modeliyim"), AI-E7 ("Bilgilerim 2024 yılına kadar", "eğitim verilerim"), DA-02 (new, `tdk` warning: a person's name + "'de" read as the conjunction by the verb, "Ayşe'de aynı görüşü ifade etti") and NK-01B (new, `tdk` error: "2'nci. kez").

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| AI-A4 (`ai-iz` info) | yolculuk, ekosistem, sinerji, yol haritası, "dinamik dünyası", goblen, senfoni; two different metaphors needed | 1 → 2 | 0 → 6 | 1 → 2 | 0 → 6 |
| AI-E1 (`ai-iz` info) | "-Abil-" forms ("yardımcı olabilmişimdir") | 34 → 35 | 0 | 34 → 35 | 0 |
| AI-E14 (`ai-iz` info) | only with a presentation verb ("sıraladık", "listeledim") or "sizin için" | 25 → 2 | 0 | 25 → 2 | 0 |
| AI-C25 (`ai-iz` info, `haber`) | one finding per text that counts the verbs | 9 → 10 | 126 → 127 | 4 | 50 |
| AI-A1B (`ai-iz` info) | "kilit rol oynar" out; silent when AI-A1 fires | 2 | 9 → 8 | 2 | 9 → 8 |
| KI-01 (`tdk` error) | any verb with a person ending, -yor, -mIş, -AcAk or -mAlI + "ki" | 2 → 5 (3 new, all real errors) | 0 | 2 → 5 | 0 |
| VR-03 (new, `tdk` info) | comma in a two-member "hem X, hem Y", "ne X, ne Y" | 17 | 0 | 17 | 0 |
| BH-17 (new, `tdk` warning) | "Istanbul", "Izmir" and four more place names with a dotless I | 2 (both real errors) | 0 | 2 | 0 |

A phrase rule (`kind` regex or map) outside `tdk` no longer reads text inside quotation marks, as it never read a `>` blockquote; count, density and builtin rules still read the whole text. That moved AI-A1C, AI-A11, AI-B17, AI-C1B, AI-D6, AI-E9, AI-L6, ST-24 and four `yogunluk` rules by at most one text a side; AI-L6 lost both its AI texts, each a statement quoted in a news story. The content guess no longer calls a text `pazarlama` on exclamation marks alone: 403 human blog posts and 8 AI blog posts that were `pazarlama` are now `notr`. In the `notr` columns that took ST-01 from 571 to 251 human texts, ST-02 from 587 to 238, AI-C11 from 270 to 148 and AI-D12P from 21 to 18; on the AI side ST-01 went from 59 to 53 and ST-02 from 45 to 39.

The new human AI-A4 text has "yol haritası" and "ekosistem" in a blog post about a chip maker. The new KI-01 hits are "biliyorsunuzki", "anladımki" and "gösteriyorki". VR-03's 17 texts all have the comma the guide calls wrong; 16 are blog posts, which is why it stays an info note and is not fixed. BH-17's two texts are image titles ("Microsoft Yaz Okulu - Izmir"); a name next to another capitalized word, a bold value and a sentence with a code name such as `PartitionKey` stay out, which removed 5 other texts. The held-out sets of the earlier reports (`heldout3`, `heldout4`) gave the same scores before and after: 38 of 84 and 45 of 72 positives, no false alarm on 104 negatives.

Left out, and why:

- "linter'dır", "framework'tür" (a copula after an apostrophe on a common noun). In human text the shape is in 14 texts, mostly foreign words written as said ("framework'tür") and units ("cm'dir"), which the guide already allows for case endings ("commit'i"). The guide now allows the copula the same way and keeps the native noun as the error ("arayüz'dür").
- A bare third person past + "ki" (KI-01): "şimdiki", "tasdiki" have the same shape, so "değiştiki" stays out.
- A name + "'de" without a person (DA-02). The verb test alone fired in 215 human texts, nearly all locatives of products and places ("Safari'de çalışmıyor"). The rule takes a first name from `ozel_adlar.json`, the surname after one, or a name after a role ("Meclis üyesi").
- "manzara" (A4): 96 human texts and 12 AI texts, nearly always literal.
- Two or more "ifade etti" for AI-C25. At two the rule would keep 2 human and 27 AI news texts, losing four fifths of its AI texts; one use stays a note and the haber guide now says so.
- A single "kilit rol oynadı" (A1B): 0 human, 1 AI text, a sentence in quotes; sports news uses it plainly.

#### Fourth pass: the tester's third report (2026-12-10)

The third report listed 14 misses and 8 places where the guide and the linter disagreed. Each fix is keyed on a head or a mechanism, not on the tester's sentence, and was measured as above (8,776 human and 2,800 AI texts, own register and `notr`). Counts are texts with a finding, before → after.

Two mechanisms changed for every rule. Text inside quotation marks is blanked for phrase rules; a quote that ends its own sentence (`“Açılışı bekliyorduk.” Bu durum ...`) now leaves a period where its closing mark was, so a sentence-start rule (AI-B17, AI-D1, AI-D6) sees the next sentence open. And a word-level note of another layer no longer hides a longer finding around it: DZ-02 on "zeka" had hidden AI-E6 wherever AI-E6 also resolved to info. Together these moved YS-C03, YS-D50 and ST-35 by one human text each (a `yogunluk` or `stil` phrase that held a word with its own spelling note), AI-C21 by one AI text and AI-E11 by one human text.

These widened rules fired in neither corpus before or after: AI-B17, AI-D1 and AI-D6 after a closing quote; AI-E6 ("zeka" without the circumflex; "Yapay zekâ olarak" without "bir" at sentence start with a first person singular negative); AI-E7 ("eğitim verilerime göre", "verilerimde", "bilgim ... 2024 sonuna kadar", "Ocak 2025'e kadar"); AI-A1 ("kilit rol üstlenir", "vazgeçilmez bir hâle gelmiştir"); AI-D3 ("belli bir düzeyde", "düşünülebilir"); AI-E1 ("işinize yaramıştır", "işinizi kolaylaştırır"); AI-D12 and AI-D12P ("hayallerinizdeki", "bir adım uzağınızda"); AI-E14 without "aşağıda" ("Sizin için ... hazırladım:" opening a list).

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| AI-E11 (`ai-iz` info) | "mercek altına alacağız" | 16 → 17 | 0 | 16 → 17 | 0 |
| AI-A3 (`ai-iz` info) | "yenilikçi", "bütüncül", "sorunsuz" | 0 → 1 | 3 → 4 | 1 → 2 | 4 → 5 |
| DA-01 (`tdk` warning) | second person: a predicate with the person ending ("Sizde haklısınız", "Sende haklısın"), an imperative that ends the clause ("Sizde gelin") | 40 → 41 (43 hits, all real errors) | 0 | 40 → 41 | 0 |
| DA-02 (`tdk` warning) | 93 first names added; a name in -l may take a front suffix ("Kemal'de"); a verb of place or finding ("rastlandı") keeps the locative | 0 | 0 | 0 | 0 |
| UN-03 (new, `tdk` info, no fix) | "?..." and "!…" get the suggestion "?.." and "!.." | 3 | 0 | 3 | 0 |
| YZ-01 (`tdk` error) | "tesbit", "mahsül", "hoşgel-", "çiğköfte" (GTS checked 2026-12-10) | 149 → 156 | 3 → 4 | 149 → 156 | 3 → 4 |
| KS-03 (`tdk` error) | the new names reach "%N" | 5 → 6 | 0 | 5 → 6 | 0 |

The new AI-E11 text is an "inceleyeceğiz" a spelling note had hidden. The new A3 text adds a "sorunsuz" to two "kapsamlı". The new DA-01 hit is a quoted button label ("Sende Yaz"). The seven YZ-01 texts are four "tesbit" (old spelling in book notes), three "hoşgeldiniz" (one in a code string inside an HTML `<pre>` block, which the masking does not cover) and, on the AI side, "mahsülün". The new KS-03 hit is "Dertli Kerem'ler", which the Kılavuz writes "Keremler"; KS-03B lost the same text. UN-03's hits are "Ne var?..." twice in one news story and "kalacaksın!..." in a blog post. It is an info note without a fix because the Kılavuz (Üç Nokta, the warning under item 5) says two dots after "?" or "!" "yeterlidir", is enough, not that three are wrong. The held-out sets `heldout3` and `heldout4` gave the same scores before and after: 38 of 84 and 45 of 72 positives, no false alarm on 104 negatives.

Left out, and why:

- Any first person plural future after "Bu yazıda" (AI-E11): 22 more human texts (2.5 per 1,000: "bahsedeceğiz", "göreceğiz", "yapacağız"), no AI text.
- "göz atacağız" (AI-E11): six tech blog posts open with "Bu yazımızda ... göz atacağız", no AI text.
- "dinamik" (A3): its 7 human texts are all technical ("dinamik olarak", "dinamik CSS"); the guide now says it is not counted.
- "ünvan" (YZ-01): the Güncel Türkçe Sözlük has "ünvan" as the headword and no entry for "unvan" (checked 2026-12-10), so it is not a misspelling.
- "Deniz", "Onur", "Umut", "Özge" (DA-02): each is also a common word; the guide says such names are not in the list.
- A bare first person "Yapay zekâ olarak" with any verb, and "dil modeli olarak" without "bir": "Yapay zekâ olarak adlandırılan" and "Dil modeli olarak ... seçtim" are ordinary human sentences.
- A sentence-initial word before a new name in `compare` joins the name only when it is a listed first name: "Toplantıya Serkan Bulut" stays "Serkan Bulut".
- "Sizin için ... hazırladık" as a plain sentence (AI-E14): menus and shop pages write it; only a line that opens a list with a colon counts.

#### Fifth pass: the tester's fourth report (2026-12-10)

The fourth report listed 10 misses, 2 false alarms and 7 places where the guide and the linter disagreed. Each fix is keyed on a head or a mechanism and was measured as above (8,776 human and 2,800 AI texts, own register and `notr`; counts are texts with a finding, before → after).

These widened rules fired in neither corpus before or after: AI-A6 (a genitive + "sürekli/hızla değişen" or "dinamik" + "dünyasında" as the first words), AI-D5 ("İstatistikler", "Veriler", "Anketler", "Rakamlar" at sentence start with "gösteriyor ki"), AI-E16 (new, `ai-iz` info: an apology for the reply's own earlier reply, or "Karışıklık için özür dilerim, doğru ... şudur"), KS-12 (a capitalized pronoun with an apostrophe anywhere in the sentence: "Herkes'e", "Kimse'yi") and DA-02 (one word in -A or -lA, then a verb of going: "Ayşe'de törene katıldı", "Mehmet Bey'de bizimle geldi").

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| AI-B15 (`ai-iz` info) | any verb before "-mAktAn çekinmeyin"; "çekinmeden" + any imperative or -Abilirsiniz | 1 → 3 | 1 → 5 | 1 → 3 | 1 → 5 |
| AI-D2 (`ai-iz` info) | bu/böyle + a second person verbal noun + normal/doğal/anlaşılır; "kendinize zaman tanıyın", "kendine karşı sabırlı ol" | 0 | 0 → 2 | 0 | 0 → 2 |
| AI-D6 (`ai-iz` info) | a reminder that says gerekiyor, şart or lazım is left alone, also across a wrapped line | 5 → 4 | 36 | 5 → 4 | 36 |
| AI-E1 (`ai-iz` info) | "Umarım/Umarız bu yazı/rehber/bilgiler ..." with any predicate when the sentence turns to the reader (size, işinize) | 35 | 0 → 2 | 35 | 0 → 2 |

The two new AI-B15 human texts are "benimle paylaşmaktan çekinmeyin" and "tenkit edinmekten çekinmeyiniz". The AI-D6 text that left is a human blog post of the shape "Unutmayın, … yapmanız gerek" over a wrapped line. The held-out sets `heldout3` and `heldout4` gave the same scores before and after: 38 of 84 and 45 of 72 positives, no false alarm on 104 negatives.

`compare` changed in two places. A number is counted per occurrence, not as a set: a "dört" in "dört gözle" no longer covers a new "yüzde 4", and a deleted "yüzde 4'ten 2'ye" is reported in a long text as in a short one. A new digit whose value the old text had only in words is an SD-01 error; a value the old text already had in digits and the new text repeats is an SD-01 warning, since a rewrite may restate it. A date's day counts as a digit of its value ("ayın 3'ü" restates "3 Mart"), and "dört" in "dört gözle" is not a number, so AI-B16's rewrite "Dönüşünüzü bekliyorum" removes nothing. And "çekinmeyin", "çekinmeden" count as olanak (you may), not as a negation, so AI-B15's own suggestion ("Bana yazabilirsiniz") gives no SD-07 or SD-08 warning.

Left out, and why:

- AI-A7B after a signature, a "Not:" paragraph, a one-line call or a Kaynakça section: the widening doubled the human texts (16 → 32, all blog posts that close this way) and gained no AI text, so the rule stays as on main.
- A reminder that ends in a bare imperative ("Unutma, anahtarı paspasın altına bırak.") stays an AI-D6 note: AI text writes the same shape ("Unutmayın, ... dokümantasyonuna uyun"), so the clause shape does not tell them apart.
- A bare "Karışıklık için özür dilerim" (AI-E16): 0 human and 0 AI texts in the corpus, which holds few e-mails, and people write it in e-mail; only a reference to the reply's own earlier reply or a following "doğru ... şudur" counts.
- "Resmi Gazete" (DZ-09): 10 human texts write it without the circumflex and 24 with it. "resmi" is also "his picture", so it is not in the generated map, and DZ-09 skips capitalized words. The guide now says the linter does not check it.
- "Bugün", "Yarın", "Dün" mid-sentence with a capital (KS-12): they can be names ("Bugün gazetesi"), so only the pronouns count anywhere. The shape is in no text of either corpus. KS-12's suggestion keeps the capital ("Herkese" for a mid-sentence "Herkes'e"); the rule note says so.
- A tamlama such as "finansın dinamik dünyası" inside the text, not as its first words: it stays with AI-A4, which needs a second metaphor. It is in no text of either corpus.

#### Sixth pass: the tester's fifth report (2026-12-10)

The fifth report listed 7 misses, 4 false alarms and 8 places where the guide and the linter disagreed. Each fix is keyed on a head or a mechanism and was measured as above (8,776 human and 2,800 AI texts, own register and `notr`; counts are texts with a finding, before → after).

These widened rules fired in neither corpus before or after: AI-B14 ("hepinizi", "sizleri" + "iyi", "sağlıklı", "huzurlu" + "bulur"), AI-E1 ("Umarım işinizi görür") and AI-E4, which is now silent when the clause after the opener has the writer's own plain first person verb ("Elbette, yarın gelirim.", "Harika! Yarın görüşürüz.") and still counts an offer to the reader ("size", "yardım", "-Abil-"), an "-AlIm" that calls the reader in ("Tabii, hemen başlayalım!") and a clause that opens content with a colon.

| Rule | Change | Human | AI | Human, notr | AI, notr |
|---|---|---|---|---|---|
| AI-B13 (`ai-iz` info) | "sadece/yalnızca ... -mIyor, -mAz, -mAdI, aynı zamanda" | 9 → 10 | 27 → 30 | 9 → 10 | 33 → 36 |
| AI-C18 (`ai-iz` info) | a short question, an address line or a short sentence with a first or second person verb is not counted | 14 → 10 | 0 | 17 → 12 | 49 → 46 |
| AI-B14, AI-E4 (`ai-iz` info) | see above | 0 | 0 | 0 | 0 |
| AI-E1 (`ai-iz` info) | "işinizi gör-" | 35 → 35 | 2 → 2 | 35 → 35 | 2 → 2 |
| AI-D20 (`ai-iz` info) | "Gelin," with a comma, "hep birlikte", any clause-final "-AlIm" | 0 | 1 → 3 | 0 | 1 → 3 |
| KS-03 (`tdk` error) | 29 nation names ("Türk", "Alman", "İngiliz") and 22 İstanbul districts in `ozel_adlar.json` | 6 → 8 (2 new, both real errors) | 0 | 6 → 8 | 0 |
| KS-03B (`tdk` error) | the same text moved to KS-03 | 271 → 270 | 14 | 271 → 270 | 14 |

The new B13 human text is a translated Python tutorial ("sadece izin verilmez, aynı zamanda teşvik edilir"), the shape the rule describes. The two new KS-03 texts write "Türk'lerin" and "İngiliz'lerin" in book notes. The four C18 texts that left are blog posts whose short sentences are questions or first person sentences; in `notr` one human and three AI interface string lists left too, where the `ui` register already turns C18 off. The held-out sets `heldout3` and `heldout4` gave the same scores before and after: 38 of 84 and 45 of 72 positives, no false alarm on 104 negatives.

`compare` changed in the places below, with no corpus of rewrite pairs to measure on; the fixture pairs in `tests/fixtures/sadakat/` and `references/ornekler.md` still give no error. Only a `#` heading is read as a heading: there a Title Case word is no name, but a listed place or first name, the word after a listed first name and a word with an apostrophe suffix still count. A plain line or a list item is no heading, so a name added to a signature ("Operasyon Direktörü Serkan Aydın") or a bullet ("- Ürün Tanıtımı Acme Holding") is an SD-05 error while a rewritten `##` heading stays silent. An unlisted name added to a `#` heading still passes. The cross-sentence SD-07 and SD-08 check skips a sentence the other text has word for word, so two sentences that only swap places give no warning. A weekday is a date, with or without an apostrophe before its suffix ("pazartesiye", "Salı'dan"). A number in words that the old text has in an inflected form ("ikisi") or in digits with "buçuk" ("2,5" and "iki buçuk") is not new. A sentence-initial place or first name from `ozel_adlar.json` counts as a name, less 23 that are also common words ("Metin", "Ordu", "Kartal"). The frames of AI-A8 ("Unutulmamalıdır ki") and AI-B13 are blanked before negation and modality are counted, since yontu asks to delete them. And an invitation ("çekinmeyin") dropped may become one "-Abil-" form or a plain imperative, so AI-B15's own suggestion ("Sorunuz olursa yazın.") gives no SD-08. A capitalized placeholder (`[Tarih]`) is not a name; SKILL.md now asks for that form so AI-E9 shows it until it is filled.

Left out, and why:

- "Gelin ... beraber -AlIm" (D20): all 9 human texts it would add are posts by one blogger (one post is in the corpus twice) ("Gelin neler varmış beraber inceleyelim"); the AI texts write "birlikte".
- Lowercase placeholders such as `[tarih]` (E9): a lowercase word in square brackets is in 394 human texts, most of them changelog tags (`[feature]`, `[bugfix]`), and 3 AI texts. The guide now says only a capitalized placeholder is caught.
- A sentence-initial word that is in neither text and is not a common noun (compare): yontu carries no noun dictionary, and a new sentence opener is the commonest edit in a rewrite, so only listed names count there. "Tuzla" is caught because the district list now holds it.
- A copula after an apostrophe on a native noun ("arayüz'dür"): telling it from a foreign word ("framework'tür") needs a dictionary. The guide now says no rule checks either.
- "--enable all" prints nothing new on a text without an L0 phrase: it opens the 26 `concision-extra` rows and ST-15, ST-16, ST-16S (which need a genre's range) and ST-18 (`akademik` only). `yogunlastirma.md` now lists them.

## Meaning changes in `compare` (2026-12-27)

SD-17, SD-18 and SD-19 were written from pairs that keep every number and name and still change the meaning ("30 gün içinde" to "30 gün sonra", "Ayşe Ali'yi" to "Ali Ayşe'yi"). The pairs are invented and were written by language models, not taken from users' rewrites, so these figures show what the checks can do and not how often they fire in real use.

| Pairs | Turkish | English |
|---|---|---|
| Changed pairs the word lists were written from, caught | 319 of 390 | 315 of 371 |
| Changed pairs written without sight of the lists, caught | 70 of 90 | 76 of 90 |
| Faithful rewrites with a new finding, first run on unseen set 1 | 2 of 40 | 7 of 40 |
| Faithful rewrites with a new finding, first run on unseen set 2 | 4 of 60 | 2 of 60 |
| Faithful rewrites with a new finding, first run on a reviewer's set | 2 of 60 | 3 of 60 |
| Changed pairs in the reviewer's set, caught | 38 of 40 | 38 of 40 |

The first row is no measure of quality: the lists were fitted to those pairs. After each first run the false alarms were fixed where a rule could tell them apart, so the unseen sets are no longer unseen. Sets 1 and 2 now give no new finding. A new finding is one that `compare` did not give before this change.

The three ids are always warnings. A closed word list cannot tell a changed limit from a free but faithful rewording often enough to stop an edit.

Until 2026-12-28 SD-18 read only one pair that traded places in a sentence. It now reads three or more values and several pairs at once ("Tea $20, coffee $60, water $10" to "Tea $60, coffee $10, water $20"), and lists of full names in a new order ("Ann Lee and Bob Lee" to "Bob Lee and Ann Lee") no longer give a finding. The counts in the table did not change.

Left out, and why:

- Tense, person, antonyms outside the lists, "first" and "last", ordinals, a question turned into a statement, and a sentence that was added or dropped: each needs more than a word list.
- Two values that trade places while another phrase moves in the same sentence ("The price rose from $40 to $55 over the summer" to "Over the summer, the price rose from $55 to $40"): the check asks for an unchanged frame, because a reordered list looks the same.
- "Respectively" and "sırasıyla" lists in which only one list changes order, and a name before a list that trades with a name in it ("According to Paul, Rita and Sam resigned"): both read as a list in a new order. The reverse, a false alarm: whole items that open with a weekday and a name ("On Monday Paul cooks, on Tuesday Rita cooks") still give SD-18 when their order changes, because the two words read as one full name.
- Names that trade places between two sentences, and relations that read the same both ways (the distance from Oslo to Bergen).
- "within 14 days" to "after 14 days" in some English sentences, and "5 Mart'tan itibaren" to "en geç 5 Mart" in some Turkish ones.
- "2 500 mg" to "2,500 mg" is an error on purpose: with a plain space it can be two tablets of 500 mg. `10 000` and money (`12 500 TL`, `$12 500`) are read as one number.
- Messages quote a number in the form it was compared in, so "0.50 kg" can appear as "0.5 kg".

### False alarms on faithful rewrites (2026-12-28)

100 passages of 60 to 130 words from yontu-derlem (commit `4968874`), 60 Turkish (`akademik`, `haber`, `blog`, `hukuk`, `teknik`, 12 each) and 40 English (`blog`, `docs`, 20 each), taken in a fixed hash order. A model rewrote each one with the meaning kept, without knowing about `compare`. One model labeler per language then judged every warning. No person checked the labels.

| | Turkish, first run | Turkish, after the fixes | English, first run | English, after the fixes |
|---|---|---|---|---|
| Pairs with an error | 0 of 60 | 0 of 60 | 0 of 40 | 0 of 40 |
| Pairs with a warning | 30 of 60 | 29 of 60 | 21 of 40 | 21 of 40 |
| Pairs with SD-17, SD-18 or SD-19 | 6 of 60 | 4 of 60 | 3 of 40 | 2 of 40 |
| Warnings | 42 | 40 | 33 | 30 |
| Warnings labeled a false alarm | 42 | 40 | 32 | 29 |

The other warning was labeled a slight change ("and trying" to "or trying"). SD-08 gave the most warnings, 22 of the 75 in the first run. The fixes were made after reading these pairs, so the "after" columns are no measure on unseen text.

SD-15 (direction) gave no warning in either run, so adding it to SD-17, SD-18 and SD-19 leaves the counts in that row unchanged. The READMEs recommend these four for CI.

Fixed: "içermektedir" and "içermeli" were read as the negative "içerme-", "6 aydan fazla kalamazsa" as a ban, and "if" to "whether" in an indirect question as a changed condition. The second fix has a cost: "6 aydan fazla kalamazsa" to "en fazla 6 ay kalabilirse" now gives SD-17 besides SD-07.

This measures false alarms, not how many real changes are caught. The labelers, who first compared the pairs without seeing the warnings, found one clear change of meaning, and `compare` does not report it.

## The `veri` label

`veri` means a rule passed this calibration. Literature that measured the same pattern stays in the rule's `source` field and does not make a rule `veri` by itself. A `veri` rule names its measurement file in a `measured_in` field. A rule qualifies when its raw human rate in the held-out part is below 0.5 per 1,000 words, its separation is at least 2, and a blind review by people who do not know the source of each span confirms it.

## Model drift

Models change, so separation measured on old answers goes stale. Before a release PR that bumps the minor version of `yontu` is merged, and at least every 6 months, the maintainer answers the same prompts with current models and measures separation again for `veri` and `warning` rules only. A rule whose separation fell below 2 becomes `hipotez` or is retired in the next minor release. Each run adds a dated measurement file under `docs/calibration/`. This is done by hand, not in CI.
