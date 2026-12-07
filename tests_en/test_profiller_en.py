"""profiles_en: register and genre data, register and genre detection."""
import re
import unittest

import ortak_en  # noqa: F401  (sets sys.path)
from yontu_english import engine, profiles_en

# Turkish words the Turkish detector uses (dosya, içerik, notr); none may leak into English output
_TURKISH = re.compile(r"dosya|içerik|icerik|notr|nötr|bayrak")


class Algilama(unittest.TestCase):
    def test_file_names(self):
        self.assertEqual(profiles_en.resolve(None, "", "README.md"), ("docs", "readme", "filename"))
        self.assertEqual(profiles_en.resolve(None, "", "x/CHANGELOG.md"), ("docs", "changelog", "filename"))
        self.assertEqual(profiles_en.resolve(None, "", "docs/guide/setup.md"), ("docs", "reference", "filename"))
        self.assertEqual(profiles_en.resolve(None, "", ".git/COMMIT_EDITMSG"), ("commit", "commit", "filename"))
        self.assertEqual(profiles_en.resolve(None, "Plain words.", "notes.md"), ("neutral", None, "default"))

    def test_content(self):
        self.assertEqual(profiles_en.resolve(None, "fix(cli): read stdin\n\nBody.")[0], "commit")
        docs = "## Install\n\nRun `pip install x` and pass `--fast`.\n\n```\nx --fast\n```\n"
        reg, genre, how = profiles_en.resolve(None, docs)
        self.assertEqual((reg, genre), ("docs", "reference"))
        self.assertRegex(how, r"^content \d\.\d\d$")
        blog = "Last week I moved my notes to a new app. I like it so far, and my desk is cleaner.\n"
        self.assertEqual(profiles_en.resolve(None, blog)[0], "blog")

    def test_empty_text_is_neutral(self):
        self.assertEqual(profiles_en.resolve(None, ""), ("neutral", None, "default"))
        self.assertEqual(engine.lint("")["register"], "neutral")

    def test_argument_wins_and_unknown_is_an_error(self):
        self.assertEqual(profiles_en.resolve("blog", "", "README.md"), ("blog", "blog", "argument"))
        with self.assertRaises(ValueError):
            profiles_en.resolve("teknik", "")

    def test_detected_by_is_english(self):
        for args in ((None, "", "README.md"), (None, "fix: x\n"), (None, ""), ("docs", ""),
                     (None, "## Install\n\nRun `pip install x` with `--y`.\n")):
            self.assertIsNone(_TURKISH.search(profiles_en.resolve(*args)[2]), args)

    def test_registers(self):
        self.assertEqual(sorted(profiles_en.profiles()["registers"]), ["blog", "commit", "docs", "neutral"])
        self.assertTrue(profiles_en.register_data("neutral").get("ai_info"))
        self.assertEqual(profiles_en.register_data("nope"), {})

    def test_cache_is_keyed_by_full_path(self):
        profiles_en.registers()
        self.assertTrue(all(k.endswith("profiles_en.json") and len(k) > len("profiles_en.json")
                            for k in profiles_en._cache))


class Genres(unittest.TestCase):
    def test_ten_genres_and_their_registers(self):
        g = profiles_en.genres()
        self.assertEqual(len(g), 10)
        self.assertEqual(sorted(k for k, v in g.items() if v["register"] == "commit"), ["commit", "pr", "review"])
        for reg, data in profiles_en.registers().items():
            d = data.get("default_genre")
            self.assertTrue(d is None or g[d]["register"] == reg, reg)

    def test_rule_tables_and_defaults(self):
        ids = set(r.id for r in engine.all_rules())
        for gid, data in profiles_en.genres().items():
            for rid, value in (data.get("rules") or {}).items():
                self.assertIn(rid, ids, gid)
                self.assertIn(value, ("off", "on"), gid)
                if value == "on":
                    self.assertEqual(engine.rule_by_id(rid).evidence, "hipotez", gid)
            self.assertLessEqual(set(data), {"name", "register", "sentence_words", "sentence_max", "rules"}, gid)
        for reg, data in profiles_en.registers().items():
            d = profiles_en.genre_data(data.get("default_genre"))
            self.assertEqual(set(d) - {"name", "register"}, set(), reg)  # a default genre changes nothing

    def test_register_data_is_unchanged(self):
        self.assertEqual(profiles_en.register_data("docs")["sentence_words"], [8, 24])
        self.assertEqual(profiles_en.register_data("docs")["sentence_max"], 40)
        self.assertNotIn("sentence_words", profiles_en.register_data("neutral"))

    def test_genre_and_alias(self):
        self.assertEqual(profiles_en.resolve(None, "", None, "howto"), ("docs", "howto", "argument"))
        self.assertEqual(profiles_en.resolve(None, "", "README.md", "Tutorial"), ("docs", "howto", "argument"))
        for alias, gid in (("guide", "howto"), ("release-notes", "changelog"), ("api", "reference"),
                           ("pull-request", "pr"), ("code-review", "review"), ("mail", "email"),
                           ("slack", "chat")):
            self.assertEqual(profiles_en.canonical_genre(alias), gid)
        self.assertEqual(profiles_en.resolve("docs", "", "README.md"), ("docs", "reference", "argument"))

    def test_unknown_genre_suggests(self):
        with self.assertRaisesRegex(ValueError, r"unknown genre: howtoo \(did you mean: howto; known: "):
            profiles_en.canonical_genre("howtoo")
        with self.assertRaisesRegex(ValueError, r"^unknown genre: zzz \(known: blog, "):
            profiles_en.resolve(None, "", None, "zzz")

    def test_register_genre_conflict(self):
        with self.assertRaisesRegex(ValueError, "genre email belongs to register neutral, not docs"):
            profiles_en.resolve("docs", "", None, "email")
        # not both the caller's own: the register wins, the genre falls back to its default
        self.assertEqual(profiles_en.resolve("docs", "", None, "email", strict=False), ("docs", "reference", "argument"))
        self.assertEqual(profiles_en.resolve("docs", "", None, "howto", strict=False), ("docs", "howto", "argument"))

    def test_lookup(self):
        reg = profiles_en.lookup("commit")  # a register first, not the commit genre
        self.assertEqual((reg["kind"], reg["genres"]), ("register", ["commit", "pr", "review"]))
        for name in ("COMMIT", " Commit "):
            self.assertEqual(profiles_en.lookup(name)["kind"], "register", name)
        self.assertEqual(profiles_en.lookup("Docs")["id"], "docs")
        g = profiles_en.lookup("tutorial")
        self.assertEqual((g["kind"], g["id"], g["register"]), ("genre", "howto", "docs"))
        self.assertEqual(g["register_data"]["sentence_max"], 40)
        with self.assertRaises(ValueError):
            profiles_en.lookup("news")


class NeutralRegister(unittest.TestCase):
    def test_ai_info_lowers_ai_and_style(self):
        for layer in ("ai", "style"):
            rule = engine.Rule({"id": "X", "layer": layer, "evidence": "hakem", "level": "warning"})
            self.assertEqual(engine.resolve_level(rule, "docs", {}), 2, layer)
            self.assertEqual(engine.resolve_level(rule, "neutral", {}), 1, layer)


if __name__ == "__main__":
    unittest.main()
