# Genres

When to read: before you pick `--genre` for a text. A genre belongs to one register and narrows it: a sentence band, or a rule turned off or on. Every band and rule table here is `hipotez`: none is measured, so the findings they add stay at `info`.

Pick the register first, then the genre: `yontu-english profiles` lists both, and `yontu-english lint FILE --genre ID` sets both. A genre that changes nothing in lint is marked "guide only": its value is the guide.

| Genre | Register | Default of | Lint changes | File name |
|---|---|---|---|---|
| [`reference`](genres/reference.md) | docs | docs | guide only | |
| [`readme`](genres/readme.md) | docs | | guide only | `README*` |
| [`howto`](genres/howto.md) | docs | | sentence band 8 to 20 words | |
| [`changelog`](genres/changelog.md) | docs | | guide only | `CHANGELOG*` |
| [`commit`](genres/commit.md) | commit | commit | guide only | `COMMIT_EDITMSG` |
| [`pr`](genres/pr.md) | commit | | EAI-10 on | |
| [`review`](genres/review.md) | commit | | EST-05 off | |
| [`blog`](genres/blog.md) | blog | blog | guide only | |
| [`email`](genres/email.md) | neutral | | sentence band 6 to 20 words | |
| [`chat`](genres/chat.md) | neutral | | sentence band 3 to 16 words | |

Aliases: `tutorial` and `guide` are `howto`, `release-notes` is `changelog`, `api` is `reference`, `pull-request` is `pr`, `code-review` is `review`, `mail` is `email`, `slack` is `chat`.

A register given on the command line or in the config wins over a genre from elsewhere: a genre of another register then falls back to the register's default. Only a `--register` and a `--genre` given together that do not match are an error. Git comment lines (`#`) are dropped only for the `commit` genre and for `COMMIT_EDITMSG`, so a heading in a pull request body is still checked.
