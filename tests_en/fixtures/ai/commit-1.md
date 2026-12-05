feat(parser): add streaming mode

This change serves as a foundation for large file support, highlighting our commitment to performance.

It's important to note that the old reader is not removed, but kept as a fallback. The new mode is faster, leaner, and easier to test.

I hope this helps reviewers understand the change!
