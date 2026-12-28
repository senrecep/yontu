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
  # x-release-please-start-version
  version: "0.12.0"
  # x-release-please-end
  language: "en"
  cli: "yontu-english"
---

# yontu-english

Make English prose read like a careful person wrote it for its reader: cut chatbot residue,
stock AI phrasing and wordy filler, and keep the register. Never change what the text says.

## Checklist (do every step, even for short texts)

1. Pick the register and the genre (`Y profiles`; see below). Never guess one.
2. Lint the input: `Y lint IN.md --genre ID` (or `--register ID` when no genre fits).
3. Read `references/genres/ID.md` (one short file), or the register guide
   `references/REGISTER.md` (`neutral` has none). A review task stops here and reports
   the findings.
4. Write the rewrite to `OUT.md` under the hard rules below.
5. Lint the new text. For each `ai` id from step 2 still there, note "fixed" or "kept:
   reason". Run `Y compare IN.md OUT.md` and fix every `error`. A warning (a dropped item, a
   changed unit or limit, traded values, a flipped word) stays only if the meaning is
   unchanged. Skip this and the run is unfinished.
6. Return the text of `OUT.md` only.

`Y` means `python3 "${CLAUDE_SKILL_DIR}/scripts/yontu_english"` (or `yontu-english` on
`PATH`). Type it in full each time; never set a shell variable. If none runs, follow the
references by hand. Write temp files with your file tools in the working directory and
delete them at the end. MCP only: `lint_text`, `compare_texts`, `get_style_guide` (topic =
`docs`, `commit`, `blog`, `genres/ID` for a genre guide, `ai-patterns` or `skill`; `neutral` has no guide);
`YONTU_ENGLISH_MCP_TOOLS=full` lists all 9 tools. The user can start a run with the MCP prompts
`humanize` and `tighten` or the commands `/yontu-english:humanize` and `/yontu-english:lint`.

| Command | Use |
|---|---|
| `Y lint FILE --genre ID` | Findings with layer, id, level, evidence, suggestion |
| `Y compare OLD NEW` | Fidelity gate: new or lost numbers, dates, names, negation, modality; changed units, traded values, flipped meaning words |
| `Y explain ID` | One rule: source, evidence, model era, examples |
| `Y profiles [ID]` | The registers and genres, or one of them |

No rule is an `error`. `Y lint FILE --fix` (add `--write` to save it) or the MCP tool `fix_text`
changes only four wordy phrases: "due to the fact that" to "because", "for the purpose of"
to "for", "at this point in time" to "at this point", and "in order to" to "to" where it
opens a clause. A fix that changes a number, name, negation or modality in its sentence is
skipped. Nothing else is fixed for you. `ai` findings are `warning` or `info`;
evidence `hipotez` is a weak hint. `style` and `density` findings are always `info`. One
match in a long text is normal; act on density and on several patterns together.

## Register

Detect, never ask: user words or flags, then the file name (`COMMIT_EDITMSG` commit,
`README*` readme, `CHANGELOG*` changelog, a `.md` file under `docs/` docs), then content
cues. Low confidence: `neutral`, which keeps the checks but lowers chatbot residue to `info`.
Content cues pick only `docs`, `commit`, `blog` or `neutral`, never `email` or `chat`, and
`I` or `my` pull a text toward `blog`, a pasted chatbot answer too. Pass `--genre` for mail,
chat and anything the cues misread.

Genres, by register: `docs` has `reference` (default), `readme`, `howto`, `changelog`;
`commit` has `commit` (default), `pr`, `review`; `blog` has `blog`; `neutral` has `email`
and `chat`. `--genre` sets the register; with a `--register` that does not match it, lint
stops. A register set in `.yontu-english.json` wins over `--genre`: a genre of another
register then falls back to that register's default.

The linter checks English sentences only. Turkish and mixed sentences in the same file are
left to yontu, so a mixed document needs both skills, each on its own sentences.

## Hard rules

- Fidelity: keep every claim. Add no facts, numbers, dates, names, examples, causes or
  claims. Keep hedges and modality (`may`, `should`, `likely`), negation, voice, terms,
  Markdown, links and lists. Missing information: `[placeholder]`.
- Masking: never edit front matter, code, URLs, paths or quotations. Lint skips code, URLs,
  paths and `>` blockquotes for every rule, and text in double or single quotes for EAI-01,
  EAI-09, EAI-19 and EST-04 (references/ai-patterns.md, Quotations).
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
- [references/genres.md](references/genres.md): the ten genres, what each changes in lint,
  and one guide per genre in `references/genres/`.
- [references/ai-patterns.md](references/ai-patterns.md): where each `ai` rule comes from;
  read it to explain a finding. Sources are cited by revision; no text is copied.
