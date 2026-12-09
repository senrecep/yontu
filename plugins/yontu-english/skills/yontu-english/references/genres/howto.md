# How-to guide · docs

Id: `howto`. Register: `docs`. Linter: `yontu-english lint --genre howto`. Aliases: `tutorial`, `guide`.

- Reader: someone in the middle of a task, reading one step at a time.
- Sentences: 8 to 20 words on average, at most 40. Steps are shorter than reference prose.
- Address: "you", or the bare imperative.
- Mood and tense: imperative for each step ("Run the tests").
- Structure: a numbered list of steps, one action each, with the expected result after it.
- Cut: EAI-07, EDN-01, EDN-05, and any step that only restates the heading.
- Keep: the order of steps, every command and every warning.
- Typical AI errors: "In order to" before each step, a summary of the steps at the end.
- Unmeasured: the 8 to 20 band is a guess from the `docs` band.

> Before: In order to install the package, you will need to run the install command, and it's important to note that you are able to pass a flag.

After: To install the package, run the install command. You can pass a flag.
