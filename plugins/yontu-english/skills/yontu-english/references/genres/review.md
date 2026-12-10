# Code review comment · commit

Id: `review`. Register: `commit`. Linter: `yontu-english lint --genre review`. Alias: `code-review`.

- Reader: the author of the change, reading one comment next to one line.
- Sentences: one or two, about the line they sit on.
- Address: "you" or "we", never the third person.
- Mood and tense: present tense for what the code does, a question or a suggestion for what to change.
- Structure: the problem, then the fix or a question. A label such as "nit:" is fine.
- Cut: EAI-07, EAI-09, EDN-05, praise for the question.
- Keep: the line, the case that fails and any blocking marker.
- Typical AI errors: "Great question!" (EAI-19), "It's worth noting that" before a plain fact (EAI-07, at `info`: people write it in docs too).
- Unmeasured: EST-05 is off because review tools use emoji markers on purpose; nothing else is measured on review text.

> Before: Great question! It's worth noting that this loop is able to run twice when the cache is empty.

After: This loop runs twice when the cache is empty.
