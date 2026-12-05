# Calibration

How yontu measures its Turkish rules against human text. The corpus stays on the maintainer's machine; only aggregate counts enter the repository, under `docs/calibration/`.

Scope for the first round: the `teknik` and `commit` registers. Other registers keep their current thresholds until they are measured, and the README says which registers are measured.

## Corpus

A corpus is a local directory with the texts and a `manifest.tsv`, tab separated, one row per text:

| Column | Meaning |
|---|---|
| `path` | file path relative to the corpus directory, UTF-8 |
| `register` | a register from `data/profiles.json`, given explicitly so nothing is guessed |
| `lang` | `tr` |
| `source` | where the text came from, enough to find it again |
| `license` | the license or the written permission that allows local use |
| `date` | when the text was written, `YYYY-MM-DD`, before 2022-11-30 |
| `sha256` | SHA-256 of the file bytes |
| `native` | whether the author writes the language natively; used for English only |

`scripts/calibrate.py` refuses the whole manifest when a row has an empty field other than `native`, an unknown register, a date that is missing, malformed or not before 2022-11-30 (the release of ChatGPT), a hash that does not match the file, or a text listed twice. A text without a date never enters the corpus.

Third-party text, including text that contributors send, stays in the local corpus. It is never committed: `tests/fixtures/insan/` holds only text written for the project.

## Parts

Every text falls into one of two parts, fixed by its hash: when `int(sha256, 16) % 10 < 3` the text is held out, otherwise it is in the development part. About 3 in 10 texts are held out.

Level decisions are made on the development part only. The held-out part is only reported; nobody tunes a rule after seeing it.

Each priority register needs at least 50 texts, at least 15,000 words in the development part and at least 5,000 words in the held-out part. With 4,500 held-out words the 0.5 limit below is about 2 findings, so one text could flip a decision. Commit messages are short, so `commit` needs several hundred messages to reach the word counts. One message per file is the simplest layout.

## Measures

(a) Raw firing rate. Every rule runs directly through `engine.Context` and `engine._run_rule`, after `engine.lang_units`. No level resolution and none of the `lint()` filters apply (`layers_off`, `registers`, `registers_off`, `turs`, `_turkish_only`, `_dedup`, `_whitelisted`, `yields_to`), so a rule that is off by default, capped at `info` or hidden by another rule still counts. The result is findings per 1,000 words, by rule. This is not what `lint()` returns, and it depends on private functions; `tests/test_kalibrasyon.py` runs the script on the fixtures in CI so a change in the engine breaks the test, not the measurement.

(b) Published level rate. `lint(text, register=...)` with the default settings, counting `warning` and `error` findings per 1,000 words, by rule. This is the ROADMAP acceptance limit: at most 0.5 per 1,000 words. Evidence ceilings keep `hipotez` rules at `info`, so this measure binds only `hakem`, `veri` and `kaynak` rules. `yogunluk` rules are always `info` and never count.

(c) Separation. The raw rate of a rule on the counter corpus (the same prompts answered by models) divided by its raw rate on the human corpus, and the AUC of per-text rates between the two sets. This is not recall: nobody marked which spans a model wrote badly. AUC describes how well one rule separates the sets; yontu never reports whether a document was written by a model.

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

The file holds counts only. No finding text, no `match` or `message` field and no part of a corpus text is written. The file name carries the date and the short commit hash; the version is inside, because a release PR sets it only after merge.

Other commands:

- `--sayim` prints texts and words per register and part, without linting.
- `--sinir 0.5` lists rule and register pairs outside the `tdk` layer whose published rate is above 0.5 in the development part and exits 1 when there is any; `--bolum ayrilmis` reports the held-out part.

## Turkish sources

Every source starts as unverified. A source enters the corpus only after its license or a written permission allows local reading and measuring. Texts are not redistributed, but the terms are still recorded.

| Source | Register | Dates | License | Citation | Expected texts and words |
|---|---|---|---|---|---|
| Turkish documentation in open-source projects (docs folders, wikis, translated guides) | teknik | before 2022-11-30 | unverified, per project | project, file, commit | 40 texts, 16,000 words |
| Turkish technical blogs | teknik | before 2022-11-30 | unverified, per author | author, URL, date | 20 texts, 8,000 words |
| Public repositories with Turkish commit history | commit | before 2022-11-30 | unverified, per repository | repository, commit hash | 700 messages, 21,000 words |
| The maintainer's own writing | teknik, commit | before 2022-11-30 | own text | none | fallback |
| Text sent with written permission | any | before 2022-11-30 | written permission | author as agreed | fallback |

The last two rows are the fallback when third-party licenses cannot be confirmed.

## G1 gate

The "Turkish done" gate reads these measures for `teknik` and `commit`:

| Condition | Measure |
|---|---|
| At least 50 third-party human texts per register | `corpus` in the measurement file, `--sayim` |
| No `ai-iz` or `stil` rule above 0.5 published warnings or errors per 1,000 words | (b) on the development part, `--sinir 0.5` prints nothing; held-out rates reported |
| Precision of every `tdk` rule that fires on the human corpus is known | (d) and the labelled sample |
| Separation of every `ai-iz` rule is published | (c) |
| At least one `veri` rule, or a written note that none passed | rule data or this document |

A rule outside the `tdk` layer above the limit in the development part drops to `info` for that register in `profiles.json`; when it is above the limit in every priority register, its `level` drops in the rule file. `tdk` rules are fixed under measure (d), never lowered.

## The `veri` label

`veri` means a rule passed this calibration. Literature that measured the same pattern stays in the rule's `source` field and does not make a rule `veri` by itself. A `veri` rule names its measurement file in a `measured_in` field. A rule qualifies when its raw human rate in the held-out part is below 0.5 per 1,000 words, its separation is at least 2, and a blind review by people who do not know the source of each span confirms it.
