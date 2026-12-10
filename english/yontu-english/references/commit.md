# Register: commit

When to read: before writing or rewriting a commit message or pull request text. The linter uses this register for `COMMIT_EDITMSG` and for text that opens with a Conventional Commits type such as `fix:` or `feat(cli):`.

## Reader and goal

The reader is a maintainer reading the log months later. They want what changed and why, in that order. In a commit message (the `commit` genre and `COMMIT_EDITMSG`), lines starting with `#` (Git comments) are not checked; in `pr` and `review` text they are headings and are checked.

## Shape

- Subject: one line, imperative, no full stop: "fix(cli): read config from the parent directory".
- Body, if any: why the change was needed, what it does not cover, how it was tested.
- No sales words ("powerful", "seamless"), no thanks, no sign-off.

## Cut

- Chatbot residue (EAI-09): `I hope this helps` where the sentence ends within two words. Also at `info` (EAI-19): a longer clause after it, as in `I hope this helps reviewers follow the change`, and `Here is the commit message you asked for`.
- Summary openers (EAI-11): "In conclusion," anywhere, "To sum up,", "To summarize,", "In closing," or "Overall," at the start of any paragraph but the first.
- Tacked-on effects (EAI-13): ", causing stale pages". Give the effect its own sentence, or drop it if the subject says it.
- Purpose on a bare "so" (EAI-14): "Wrap the fields so they stay in one column", "so the next run skips the disk", "so callers get the error". Say the reason once, in the body. "so we", "do so", a "so" after a negation and a past form ("so users saw") are left alone; a number, a code span or a parenthesis before "so" does not stop the finding ("Bump the pool to 16 so the workers stop waiting").
- Wordy phrases (EDN-01 to EDN-05).
- Emoji at the start of list items (EST-05, from three in a text). Bold-label lists (EAI-10) are not flagged in this register, except under `--genre pr`; short lists are normal in a commit.

## Keep

Issue numbers, file names, function names, flags and version numbers exactly. Keep "does not", "only" and other limits: they tell the reader what the change leaves alone.

## Example

Before: `This commit is able to fix the issue due to the fact that the config path was wrong. Let me know if you need anything else.`

After: `fix(config): look for the config file in parent directories`
