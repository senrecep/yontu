# Fixtures

All files here were written for this project. Nothing is collected from third parties.

- `insan/` holds human-register reference texts, written in a natural human register per genre. They are not machine-written, and they are not samples from real publications. Rules must stay silent on them.
- `sadakat/` holds before and after pairs written for the project. The "after" text must not add a fact the "before" text lacks.
- The AI-style samples (`ai-metin-*.md`) are written to show typical machine patterns.
- `karisik/` holds short texts that mix Turkish and English, or carry no clear language, for the sentence language decision shared by the linter, the hook and the style measures (`tests/test_karisik.py`). The English suite runs both engines on them too.
- `tdk-ornekler.txt`, `yanlis-bicimler.txt` and `maskeleme.md` are test cases for TDK forms and for masking code and quotes.

Rules for new files: one file per case, UTF-8, LF line endings.
