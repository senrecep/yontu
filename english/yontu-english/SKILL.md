---
name: yontu-english
description: >-
  English prose only. Flags AI-writing patterns and style issues in English text with
  evidence-labelled, capped findings, and checks that a rewrite keeps numbers, dates,
  names, negation and modality. Use when writing, reviewing or rewriting English docs,
  READMEs, commit and PR text, or blog posts. Diagnoses only: not an AI detector, no
  detector bypass, no grammar or spelling checks (use Harper or LanguageTool for those).
  For Turkish text or Turkish spans in a mixed document, use the yontu skill.
license: MIT
compatibility: >-
  Works from the references alone. Optional offline linter needs Python 3.9+ (no network).
metadata:
  version: "0.1.0"  # x-release-please-version
  language: "en"
  cli: "yontu-english"
---

# yontu-english

Make English prose read like a careful person wrote it for its reader: cut chatbot residue,
stock AI phrasing and wordy filler, and keep the register. Never change what the text says.

## Checklist (do every step, even for short texts)

1. Pick the register: `docs`, `commit`, `blog` or `neutral` (see below). Never guess one.
2. Lint the input: `Y lint IN.md --register ID`.
3. Read `references/ID.md` (one short file; `neutral` has none). `review` stops here and
   reports the findings.
4. Write the rewrite to `OUT.md` under the hard rules below.
5. Lint the new text. For each `ai` id from step 2 still there, note "fixed" or "kept:
   reason". Run `Y compare IN.md OUT.md` and fix every `error`. Skip this and the run is
   unfinished.
6. Return the text of `OUT.md` only.

`Y` means `python3 "${CLAUDE_SKILL_DIR}/scripts/yontu_english"` (or `yontu-english` on
`PATH`). Type it in full each time; never set a shell variable. If none runs, follow the
references by hand. Write temp files with your file tools in the working directory and
delete them at the end. MCP only: `lint_text`, `compare_texts`, `get_style_guide` (topic =
`docs`, `commit`, `blog`, `ai-patterns` or `skill`; `neutral` has no guide).

| Command | Use |
|---|---|
| `Y lint FILE --register ID` | Findings with layer, id, level, evidence, suggestion |
| `Y compare OLD NEW` | Fidelity gate: new or lost numbers, dates, names, negation, modality |
| `Y explain ID` | One rule: source, evidence, model era, examples |
| `Y profiles` | The registers |

No rule is an `error` and none is fixed for you. `ai` findings are `warning` or `info`;
evidence `hipotez` is a weak hint. `style` and `density` findings are always `info`. One
match in a long text is normal; act on density and on several patterns together.

## Register

Detect, never ask: user words or flags, then the file name (`COMMIT_EDITMSG` commit,
`README*` and `CHANGELOG*` docs, a `.md` file under `docs/` docs), then content cues. Low
confidence: `neutral`, which keeps the checks but lowers chatbot residue to `info`.

The linter checks English sentences only. Turkish and mixed sentences in the same file are
left to yontu, so a mixed document needs both skills, each on its own sentences.

## Hard rules

- Fidelity: keep every claim. Add no facts, numbers, dates, names, examples, causes or
  claims. Keep hedges and modality (`may`, `should`, `likely`), negation, voice, terms,
  Markdown, links and lists. Missing information: `[placeholder]`.
- Masking: never edit front matter, code, URLs, paths or quotations.
- Do not swap one stock phrase for another. Cut chatbot residue (`I hope this helps`, `Let
  me know if`) outright; it was written to the person who asked, not to the reader.
- Prefer the plain verb: `is` over `serves as`, `can` over `is able to`, `because` over
  `due to the fact that`.
- Do not add an opener or a summary that was not there ("In conclusion", "Overall").
- Not a detector: never claim a text is or is not machine-written, and never rewrite to
  evade a detector.

## References

- [references/docs.md](references/docs.md): documentation, READMEs, changelogs.
- [references/commit.md](references/commit.md): commit messages and pull request text.
- [references/blog.md](references/blog.md): blog posts and personal writing.
- [references/ai-patterns.md](references/ai-patterns.md): where each `ai` rule comes from;
  read it to explain a finding. Sources are cited by revision; no text is copied.
