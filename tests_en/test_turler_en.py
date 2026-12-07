"""English genres: what each genre changes in lint (with the default genre as the control)
and genre resolution through the engine."""
import unittest

import ortak_en  # noqa: F401  (sets sys.path)
from yontu_english import engine, stats_en

POOL = ("the tool reads new files every day and sends the results to the team as a "
        "short report but keeps old records too").split()


def prose(n_words, n_sentences=5):
    out = []
    for i in range(n_sentences):
        ws = [POOL[(i * 3 + k) % len(POOL)] for k in range(n_words)]
        s = " ".join(ws)
        out.append(s[0].upper() + s[1:] + ".")
    return " ".join(out) + "\n"


LONG = prose(25)  # 25 words a sentence: inside docs [8,24] * 1.15, outside howto, email, chat
BOLD = "Changes in this branch.\n\n- **Parser:** reads stdin\n- **Output:** prints JSON\n- **Docs:** cover both\n"
EMOJI = "Changes in this branch.\n\n- ✅ Parser reads stdin\n- ✅ Output is JSON\n- 🚀 Docs cover both\n"


def ids(res):
    return [f["id"] for f in res["findings"]]


class Effects(unittest.TestCase):
    """Each genre that changes lint, against its register's default genre."""

    def test_howto_band(self):
        self.assertNotIn("EST-01", ids(engine.lint(LONG, "docs")))
        self.assertIn("EST-01", ids(engine.lint(LONG, genre="howto")))

    def test_email_and_chat_bands(self):
        self.assertNotIn("EST-01", ids(engine.lint(LONG, "neutral")))
        for g in ("email", "chat"):
            res = engine.lint(LONG, genre=g)
            self.assertEqual((res["register"], res["genre"]), ("neutral", g))
            self.assertIn("EST-01", ids(res), g)

    def test_pr_turns_eai10_on(self):
        self.assertNotIn("EAI-10", ids(engine.lint(BOLD, "commit")))
        self.assertIn("EAI-10", ids(engine.lint(BOLD, genre="pr")))
        self.assertIn("EAI-10", ids(engine.lint(BOLD, "docs")))

    def test_review_turns_est05_off(self):
        self.assertIn("EST-05", ids(engine.lint(EMOJI, "commit")))
        self.assertNotIn("EST-05", ids(engine.lint(EMOJI, genre="review")))

    def test_guide_only_genres_change_nothing(self):
        for g in ("readme", "changelog"):
            self.assertEqual(engine.lint(LONG + BOLD, genre=g)["findings"],
                             engine.lint(LONG + BOLD, "docs")["findings"], g)

    def test_stats_band_reads_the_genre(self):
        self.assertEqual(stats_en.stats(LONG, genre="howto")["band"], {"sentence_words": [8, 20], "sentence_max": 40})
        self.assertEqual(stats_en.stats(LONG, "docs")["band"]["sentence_words"], [8, 24])
        res = stats_en.stats(LONG, genre="chat")
        self.assertEqual((res["genre"], res["band"]), ("chat", {"sentence_words": [3, 16], "sentence_max": None}))


class Resolution(unittest.TestCase):
    def test_lint_reports_the_genre(self):
        self.assertEqual(engine.lint(LONG, "docs")["genre"], "reference")
        self.assertIsNone(engine.lint("Plain words.")["genre"])
        self.assertEqual(engine.lint(LONG, filename="README.md")["genre"], "readme")

    def test_explicit_conflict_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "belongs to register neutral, not docs"):
            engine.lint(LONG, "docs", genre="email")

    def test_config_gives_way(self):
        # a register and a genre from different places: the register wins, the genre falls back
        self.assertEqual(engine.lint(LONG, "docs", {"genre": "email"})["genre"], "reference")
        self.assertEqual(engine.lint(LONG, None, {"register": "docs"}, genre="email")["genre"], "reference")
        self.assertEqual(engine.lint(LONG, None, {"register": "docs", "genre": "chat"})["genre"], "reference")
        self.assertEqual(engine.lint(LONG, None, {"register": "docs", "genre": "howto"})["genre"], "howto")
        self.assertEqual(engine.lint(LONG, None, {"genre": "chat"})["register"], "neutral")

    def test_config_genre_is_checked(self):
        engine.check_config({"genre": "tutorial"})
        for bad in ({"genre": "howtoo"}, {"genre": 3}):
            with self.assertRaises(ValueError):
                engine.check_config(bad)

    def test_git_comments_only_in_a_commit_message(self):
        # a Markdown heading in a PR body is text, not a git comment
        pr = "Add the parser to the build.\n\n# I hope this helps with the review\n"
        self.assertIn("EAI-09", ids(engine.lint(pr, genre="pr")))
        self.assertNotIn("EAI-09", ids(engine.lint(pr, genre="commit")))
        self.assertNotIn("EAI-09", ids(engine.lint(pr, filename=".git/COMMIT_EDITMSG")))


if __name__ == "__main__":
    unittest.main()
