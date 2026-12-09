---
description: Lint English text with yontu-english
disable-model-invocation: true
argument-hint: "[file path] [--genre ID] [--layer ai,style,density]"
---

Lint the English text named below with yontu-english and report the findings.

Input: $ARGUMENTS

Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/yontu-english/scripts/yontu_english" lint <file> [--genre ID] [--layer ai,style,density]`,
or call the yontu-english MCP tool `lint_text` with the file's text.

Report:
- the detected register and genre, and how they were detected
- warnings, grouped by rule, with their lines
- a count of info findings, not the full list, unless the user asks for it.

Do not edit the file. Offer `lint --fix --write` for the safe wordy-phrase fixes only.
