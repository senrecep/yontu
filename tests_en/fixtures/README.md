# English fixtures

All files here were written for this project. Nothing is collected from third parties.

- `human/` holds human-register reference texts for the English rules, three per register: `docs-1.md`, `docs-2.md`, `docs-3.md`, `commit-1.md`, `commit-2.md`, `commit-3.md`, `blog-1.md`, `blog-2.md`, `blog-3.md`. The maintainer writes them by hand. They are not machine-written, and an agent does not add or edit them. The v0.1 budget applies to each one: no warning, and at most one info per rule.
- `ai/` holds two AI-style samples per register (`docs-1.md`, `docs-2.md`, `commit-1.md`, `commit-2.md`, `blog-1.md`, `blog-2.md`). They are hand-written imitations that carry the target patterns, not text produced by a model.
- `fidelity/` holds before and after pairs, one per file, with a `# title · register` line and `=== before` and `=== after` sections. The "after" text must not add a fact, number, name, date, example or claim, and `compare` must report no error for it.
- `sadakat-karisik/` holds before and after pairs that mix Turkish and English, with `=== önce` and `=== sonra` sections. Unlike `fidelity/`, the "after" text breaks fidelity on purpose. `karisik-1.txt` changes two things: it removes an English negation ("will not" to "will") and changes a Turkish number word ("beş" to "altı"). `test_birlestirme.py` expects exactly one finding, the English SD-07 error. No finding is expected for the Turkish number word: neither compare reports a changed Turkish number word today.
- `masking.md` hides rule triggers in front matter, code, URLs, paths, quotes and comments. With every rule turned on it gets no finding.
- `false-alarms.txt` holds one case per line: a rule id, a text the rule must leave alone and a text it must still catch.
- `test_rules.json` holds two rules used only by `test_engine_en.py`.

The register of a `human/` or `ai/` file is the part of its name before the first dash; the tests pass it to `lint`.

Template for a `human/` file: plain text of 80 to 300 words in the register, as a person would write it for this project. A commit file starts with a Conventional Commits subject line, then a blank line and a body. A docs file may use headings, lists and code blocks. A blog file is first person and runs as prose.

Rules for new files: one file per case, UTF-8, LF line endings.
