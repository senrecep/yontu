# Email · neutral

Id: `email`. Register: `neutral`. Linter: `yontu-english lint --genre email`. The linter never detects this genre from the text (a message with `I` in it reads as `blog`), so pass `--genre`. Alias: `mail`.

- Reader: one person or a small group who will act on it or file it.
- Sentences: 6 to 20 words on average.
- Address: "you"; a short greeting and a short close.
- Mood and tense: present tense, with the request in the imperative or as a question.
- Structure: the request or the news first, then what the reader needs to act on it.
- Cut: EAI-09, EAI-19, EDN-01 to EDN-05, an opening line about the reader's well-being.
- Keep: dates, amounts, names and deadlines exactly.
- Typical AI errors: "I hope this email finds you well", "I wanted to reach out". The linter checks neither: people open their own mail with them, so read them yourself.
- Unmeasured: the 6 to 20 band is a guess; `neutral` keeps chatbot residue at `info`.

<!-- yontu-english-disable-next-line EAI-09 EAI-19 -->
> Before: I wanted to reach out about the invoice for March, and I hope this helps with your review of it.

After: I am writing about the invoice for March, for your review of it.
