# Chat message · neutral

Id: `chat`. Register: `neutral`. Linter: `yontu-english lint --genre chat`. The linter never detects this genre from the text (a message with `I` in it reads as `blog`), so pass `--genre`. Alias: `slack`.

- Reader: a teammate reading between other messages.
- Sentences: 3 to 16 words on average.
- Address: "you", or none.
- Mood and tense: present tense, plain and direct.
- Structure: the answer first, then one line of why if needed.
- Cut: EAI-09, praise for the question, sign-offs.
- Keep: links, error text and names exactly.
- Typical AI errors: `Great question!` or `Certainly!` at the start, `I hope this helps!` or `Feel free to reach out if you have any questions` at the end (EAI-09, EAI-19).
- Unmeasured: the 3 to 16 band is a guess; `neutral` keeps chatbot residue at `info`.

<!-- yontu-english-disable-next-line EAI-09 -->
> Before: Great question! The build failed because the cache was stale. I hope this helps!

After: The build failed because the cache was stale.
