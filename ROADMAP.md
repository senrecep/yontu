# Roadmap

Planned work. Order is rough priority. Nothing here has a date.

The English product, yontu English, has its own summary: [docs/ENGLISH.md](docs/ENGLISH.md) ([Türkçe](docs/ENGLISH.tr.md)).

## Calibration corpus

Outside `teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk` and `ui`, every style threshold comes from the literature or from review and is not measured against human Turkish text. `hipotez` rules stay at `info`, and no rule has the `veri` label yet.

- First round: `teknik` and `commit`, measured on 2026-12-06 (results in `docs/calibration.md`); separation is published for 7 model families across all 7 measured registers (the blind review is still open). `docs/calibration.md` defines the corpus manifest, the measures and the split; `scripts/calibrate.py` runs them. The texts are published in [yontu-derlem](https://github.com/senrecep/yontu-derlem); this repository commits only aggregate counts, under `docs/calibration/`.
- Second round: `akademik`, `haber`, `blog`, `hukuk` and `ui`, measured on 2026-12-06. No licensed source was found for the other registers, `deneme` included.
- Collect at least 50 human texts from third parties for each register not yet measured. `tests/fixtures/insan/` holds 3 human-register reference texts per register today, written for the project, enough to catch false positives in tests but not to calibrate. The registers left need a source with a clear license; `deneme` needs modern essays under an open license, since public-domain essays are written in the Turkish of before 1950.
- Acceptance: a rule may produce at most 0.5 `warning` or `error` findings per 1,000 words on that corpus. A rule above that drops to `info`.
- Done: counter corpus, 50 prompts per register answered by 7 model families (2,450 Turkish and 1,049 English answers, published in [yontu-derlem](https://github.com/senrecep/yontu-derlem)). Rules mined from the development parts shipped as `hipotez` at `info`: AI-C19 to AI-C25 without AI-C22 (yontu 0.11.0) and EAI-12 to EAI-17 (yontu English 0.2.0 and 0.3.0).
- Next: the blind review by people. No rule has passed it, so no rule is `veri`.
- Passing calibration is the only way a rule can rise above its evidence ceiling.

## Static TDK dictionary

The linter knows a fixed list of misspellings. A word list built from the Güncel Türkçe Sözlük and the Yazım Kılavuzu index at build time would catch more.

- Started: `scripts/tdk_sozluk.py` reads the Güncel Türkçe Sözlük headword index and writes the circumflex pairs (`imkan` to `imkân`) into rule DZ-09 and the compounds TDK writes apart (`veritabanı` to `veri tabanı`) into rule BK-23. It is the only script that uses the network, and runtime stays offline. The full index stays in `.cache/tdk/` and is not committed: the dictionary is TDK's and carries no license, so only derived pairs are shipped.
- The snapshot date is in `rules_tdk.json` (`snapshot`) and in DZ-09's `source`. The script reports pairs added and removed against the committed rule.
- Compounds written apart that TDK joins (`hiç bir` to `hiçbir`), checked on 2026-12-06 against the local corpora: 119 joined headwords split into two headwords that appear apart in the corpora. The frequent ones are real phrases (`tek bir`, `ki bir`, `ocak ayı`, `da var`), and the true misspellings among them (`hiç bir`, `bir çok`, `bir kaç`, `her hangi`, `alt yapı`) are already in BK-02, BK-16 and the hand-written lists. Most of the rest can be read both ways (`büyük şehir`, `kısa yol`, `son bahar`). No pair was added; a new one needs a person to confirm that the apart form has no phrase reading.
- Redirect entries, checked on 2026-12-06 through the per-entry API (`gts?ara=`). A spelling redirect carries the sense `343 <target>` (`makina` to `makine`, `abi` to `ağabey`). It was found in 2 of 658 entries fetched, and both were already known; `makina` is in YZ-02. A sense starting with `►` is a pointer to a synonym or a Turkish equivalent (`aniden ► ansızın`, `arzu ► istek`), not a spelling, and must never be flagged. The server slows down after a few hundred requests, so a full pass over the index is not practical. Redirects stay hand-written, without autofix.
- The Yazım Kılavuzu index has no known endpoint yet.

## Morphology: `--deep`

Some metrics need real morphological analysis: passive voice, `-(y)An` participles, verb-final ratio, and stem-based lexical richness (MATTR, MTLD, Yule's K).

- Started: `yontu lint --deep` (and `deep: true` on the MCP tool `lint_text`) reports these six figures through the optional analyzer zeyrek (`pip install "yontu[deep]"`, Python 3.10+). The code is in `derin.py`; the default mode stays standard library only and never imports zeyrek.
- The figures produce no finding yet. On the clean texts in `tests/fixtures/insan/`, the passive share reaches 0.83 in `akademik`, 0.67 in `haber`, 1.0 in `hukuk` and 0.58 in `teknik`, so a passive threshold would flag normal formal Turkish.
- Pending: measure the false positive rate of the analyzer (zeyrek does not disambiguate; `derin.py` documents how it picks among readings) before any metric becomes a finding, and before any finding leaves `info`.

## Glossary consistency

Long technical texts often switch between a Turkish term and its English original, or between two Turkish terms, for the same thing.

- Done: the project glossary is the `terimler` key in `.yontu.json`. ST-39 (`stil`, `info`) reports each term other than the glossary term when one concept appears under several terms in a document. It reads the config, so it stays silent without a glossary. The MCP `lint_text` tool takes no config, so there it finds nothing.
- Done: ST-40 (`stil`, `info`) reports a word given the same ending once after an apostrophe and once joined in the same document (`deploy'u`, `deployu`). The ending written after the apostrophe is the evidence that the joined word is inflected, and it must follow the stem's spelled vowels, so `Apple`, `login` or `deployment` do not match. An English word that reads as the stem plus a fitting ending still does when the text has both (`checkin` next to `check'in`), and a stem whose ending follows its pronunciation (`server'ı`, `serverı`) is not reported. A different ending (`deploy'u`, `deployda`) is not reported.
- Next: two spellings of the same ending (`deploy'u`, `deploy'yu`). Vowel harmony on English words follows how they are said, so this needs the pronunciation readings the KS rules use.

## Session template repetition

A single reply can look clean while every reply in a session opens and closes the same way.

- Started: with `YONTU_HOOK_LEVEL=info` the stop hook keeps the opening and closing shape of the last 10 Turkish replies per session, in the system temp folder, and rule AI-E15 (`info`, `hipotez`) reports a shape found in at least 3 of the last 5. The record holds no reply text. Claude Code's `SessionEnd` hook deletes it, and each write deletes records older than 24 hours.
- Next: a shape is the first words of a sentence, so a template that changes its second word (`İstersen bunu`, `İstersen testleri`) is missed. Measure how often human chat sessions repeat a shape before the rule leaves `info`.

## One call for both languages: `yontu-multilingual`

Today a mixed document goes to two tools, yontu for its Turkish sentences and yontu English for its English ones. Both read the same sentence decision (`yontu.lang_report`), and `tests_en/test_birlestirme.py` checks that their findings never land in the same sentence. A single entry point that runs both is opened only when all three hold:

1. The `contract` value in `docs/lang-report.md` stays the same across two consecutive yontu minor releases (`git show v<version>:docs/lang-report.md` at both tags).
2. A measurement shows that agents rarely load both skills for a mixed document, or at least 3 open issues ask for one call (`gh issue list --search "multilingual in:title,body" --state open`).
3. `tests_en/test_birlestirme.py` has not broken in two releases (CI history).
