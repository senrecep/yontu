# Register: docs

When to read: before rewriting documentation, a README, a changelog or a reference page. The linter uses this register for `README*`, `CHANGELOG*` and Markdown files under `docs/`.

## Reader and goal

The reader came to do something: install, configure, call an API, fix an error. Every sentence should help that task. Lead with what the reader does or gets, then the detail.

## Sentences

The band is 8 to 24 words on average, at most 40 in one sentence (EST-01, EST-07). The numbers are not measured yet, so the findings stay at `info`. Prefer the imperative for steps ("Run the tests") and the present tense for facts ("The command prints one line per file").

## Cut

- Chatbot residue (EAI-09): `I hope this helps`. It is a `warning` here. Also at `info` (EAI-19): `Let me know if you have any questions`, `Certainly!`, `Hope this clarifies`, `I'd be happy to help`. A bare "Let me know if" is left alone because people write it too.
- Didactic asides (EAI-07): "It's important to note that". State the fact.
- Inflated verbs (EAI-02, from two in a text): "serves as", "stands as". Write "is".
- Wordy phrases (EDN-01 to EDN-05): "in order to", "due to the fact that", "is able to".
- Emoji at the start of headings or list items (EST-05).

## Keep

Commands, flags, paths, version numbers and error messages exactly as they are; the linter masks code, so a finding never points inside it. Keep warnings and limits ("does not work on Windows"), and keep the order of steps.

## Example

Before: `This tool serves as a powerful solution that is able to check your files. I hope this helps!`

After: `This tool checks your files.`
