# Language report

`yontu lint FILE --format json --lang-report`, the `lang_report` MCP tool and `yontu.lang_report(text)` return the language of each sentence and the regions the linter masks. They run no rules. `yontu.lint(text, lang_report=True)` adds the same object under `lang_report`.

```json
{
  "contract": 1,
  "backend": "heuristic-v1",
  "spans": [
    {"start": 0, "end": 24, "unit": "sentence", "lang": "tr", "confidence": 1.0,
     "evidence": {"words": 4, "tr": 3, "en": 0, "hard_tr": 0, "hard_en": 0}}
  ],
  "protected": [
    {"start": 30, "end": 51, "kind": "url"}
  ]
}
```

## Fields

`contract` is the version of this format. Adding a field does not change it; changing what a field means does.

`backend` names the classifier. `heuristic-v1` uses word lists and spelling signs, with no model and no network.

`spans` lists the sentences in text order. They do not overlap, and there can be gaps between them (blank lines, masked code). A gap is not classified.

- `unit` is `sentence`. `clause` is reserved for a later backend and is not produced now.
- `lang` is one of:
  - `tr`: Turkish. All rules run.
  - `en`: English. The Turkish rules' findings are dropped.
  - `mixed`: reads as English but holds a hard Turkish sign: a lowercase word with ğ, ı or ş, or a Turkish suffix after an apostrophe (`cache'i`). Turkish words without those letters do not make a sentence `mixed`. All rules run.
  - `unknown`: leans English but is not clearly English, and its paragraph and the text are not clearly Turkish. `tdk` findings keep their level; `ai-iz` and `stil` findings drop to `info`.
- `confidence` is between 0 and 1: the gap between Turkish and English evidence per word, plus 0.3 for each hard sign on the winning side. A sentence that took its paragraph's or the text's language is labelled `tr` and carries that confidence.
- `evidence` holds the counts behind the decision: `words`, `tr` and `en` (list words and Turkish letters), and `hard_tr` and `hard_en` (signs that do not depend on word lists: a lowercase word with ğ, ı or ş, a Turkish suffix after an apostrophe, an English contraction). Its keys may grow.

`protected` lists the masked regions, where no rule looks. A protected region can sit inside a span. `kind` is one of `code`, `url`, `email`, `path`, `html`, `comment`, `quote` (a Markdown blockquote line), `frontmatter` and `placeholder`.

## Offsets

`start` and `end` are code point offsets into the text after Unicode NFC normalization, with CRLF line endings mapped back to the original text. They are not UTF-16 units or bytes: a JavaScript client must convert them for characters outside the Basic Multilingual Plane. NFC changes are not mapped back, the same as for findings.
