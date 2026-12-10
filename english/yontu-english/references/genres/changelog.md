# Changelog · docs

Id: `changelog`. Register: `docs`. Linter: `yontu-english lint --genre changelog`. Alias: `release-notes`. Picked for `CHANGELOG*` files; guide only.

- Reader: a user checking what changed before an upgrade.
- Sentences: short entries, often fragments in a list.
- Address: none.
- Mood and tense: past tense or a bare verb ("Fixed", "Add"), the same in every entry.
- Structure: one heading per version and date, then entries grouped by kind (added, changed, fixed).
- Cut: EDN-03, EAI-01, and entries that praise the release instead of naming the change.
- Keep: version numbers, dates, issue numbers and breaking changes, first and exact.
- Typical AI errors: "a wide range of improvements" (EDN-03), "enhance the overall experience". The linter does not check enhance: people use it in release notes as often as models do.
- Unmeasured: the genre keeps the `docs` band; list entries are not prose, so the band and rhythm rules mostly stay quiet here.

> Before: This release introduces a wide range of improvements to the parser that are designed to enhance the overall experience.

After: This release improves the parser.
