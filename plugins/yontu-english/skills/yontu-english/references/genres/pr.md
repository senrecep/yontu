# Pull request description · commit

Id: `pr`. Register: `commit`. Linter: `yontu-english lint --genre pr`. Alias: `pull-request`.

- Reader: a reviewer deciding what to read first and what to test.
- Sentences: short paragraphs and lists; the `commit` register has no band.
- Address: "we" or none.
- Mood and tense: present tense for what the change does, past tense for what was tested.
- Structure: what and why, how it was tested, what is left out.
- Cut: EAI-03, EAI-09, EAI-10, EDN-01 to EDN-05.
- Keep: issue links, test commands and every known gap.
- Typical AI errors: a list where each item opens with a bold label and a colon, a closing line on quality.
- Unmeasured: EAI-10 is on here although `commit` turns it off; EAI-13 and EAI-14 were mined from commit messages and are not measured on PR text.

> Before: This PR serves as a comprehensive overhaul of the parser, highlighting our commitment to quality.

After: This PR rewrites the parser.
