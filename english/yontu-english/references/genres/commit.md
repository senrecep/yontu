# Commit message · commit

Id: `commit`. Register: `commit`. Linter: `yontu-english lint --genre commit`. The default genre of `commit`, picked for `COMMIT_EDITMSG`; guide only.

- Reader: a maintainer reading `git log` months later, and tools that parse the subject.
- Sentences: a subject of about 50 characters; body lines wrap at 72.
- Address: none.
- Mood and tense: imperative subject ("fix the crash"), with the repository's own type prefix if it has one.
- Structure: subject, blank line, body with why the change was needed. Git comment lines are not checked.
- Cut: EAI-09, EAI-13, EAI-14, EDN-02, EDN-05.
- Keep: issue numbers, file and function names, flags and limits.
- Typical AI errors: "This commit is able to" (EDN-05), a trailing thank-you, a long subject. The linter does not check the thank-you or the subject length.

> Before: fix: this commit is able to fix the crash due to the fact that the config path was wrong

After: fix: stop the crash caused by a wrong config path
