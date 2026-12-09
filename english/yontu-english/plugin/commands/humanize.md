---
description: Rewrite English text to remove AI tells, then lint and check fidelity
disable-model-invocation: true
argument-hint: "[file path or text] [--genre ID]"
---

Rewrite the English input below so it reads as written by a person for its real reader, using the yontu-english skill.

Input: $ARGUMENTS

If the input is a file path, read the file. If it names a genre with `--genre`, use that genre;
otherwise let the linter detect the register and genre, and say which ones it used.

1. Lint the text with the yontu-english MCP tool `lint_text` (or `python3 "${CLAUDE_PLUGIN_ROOT}/skills/yontu-english/scripts/yontu_english" lint --genre ID -`).
2. Read the guide for the genre, if it has one, with `get_style_guide(topic="genres/ID")`.
3. Rewrite only what the `ai` and `style` findings and the guide point to. Keep every fact, number, date, name, negation, modality and hedge. Add nothing.
4. Run `compare_texts` with the original as old and your final text as new.
   Revert any edit it reports as `error`. Check each `warning` by hand.
5. Return only the final text. If the input was a file, show the text and ask before writing it back.
