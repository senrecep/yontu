"""profiles_en: register data and register detection."""
import re
import unittest

import ortak_en  # noqa: F401  (sets sys.path)
from yontu_english import engine, profiles_en

# Turkish words the Turkish detector uses (dosya, içerik, notr); none may leak into English output
_TURKISH = re.compile(r"dosya|içerik|icerik|notr|nötr|bayrak")


class Algilama(unittest.TestCase):
    def test_file_names(self):
        self.assertEqual(profiles_en.resolve(None, "", "README.md"), ("docs", "filename"))
        self.assertEqual(profiles_en.resolve(None, "", "x/CHANGELOG.md")[0], "docs")
        self.assertEqual(profiles_en.resolve(None, "", "docs/guide/setup.md")[0], "docs")
        self.assertEqual(profiles_en.resolve(None, "", ".git/COMMIT_EDITMSG"), ("commit", "filename"))
        self.assertEqual(profiles_en.resolve(None, "Plain words.", "notes.md"), ("neutral", "default"))

    def test_content(self):
        self.assertEqual(profiles_en.resolve(None, "fix(cli): read stdin\n\nBody.")[0], "commit")
        docs = "## Install\n\nRun `pip install x` and pass `--fast`.\n\n```\nx --fast\n```\n"
        reg, how = profiles_en.resolve(None, docs)
        self.assertEqual(reg, "docs")
        self.assertRegex(how, r"^content \d\.\d\d$")
        blog = "Last week I moved my notes to a new app. I like it so far, and my desk is cleaner.\n"
        self.assertEqual(profiles_en.resolve(None, blog)[0], "blog")

    def test_empty_text_is_neutral(self):
        self.assertEqual(profiles_en.resolve(None, ""), ("neutral", "default"))
        self.assertEqual(engine.lint("")["register"], "neutral")

    def test_argument_wins_and_unknown_is_an_error(self):
        self.assertEqual(profiles_en.resolve("blog", "", "README.md"), ("blog", "argument"))
        with self.assertRaises(ValueError):
            profiles_en.resolve("teknik", "")

    def test_detected_by_is_english(self):
        for args in ((None, "", "README.md"), (None, "fix: x\n"), (None, ""), ("docs", ""),
                     (None, "## Install\n\nRun `pip install x` with `--y`.\n")):
            self.assertIsNone(_TURKISH.search(profiles_en.resolve(*args)[1]), args)

    def test_registers(self):
        self.assertEqual(sorted(profiles_en.profiles()), ["blog", "commit", "docs", "neutral"])
        self.assertTrue(profiles_en.register_data("neutral").get("ai_info"))
        self.assertEqual(profiles_en.register_data("nope"), {})

    def test_cache_is_keyed_by_full_path(self):
        profiles_en.registers()
        self.assertTrue(all(k.endswith("profiles_en.json") and len(k) > len("profiles_en.json")
                            for k in profiles_en._cache))


class NeutralRegister(unittest.TestCase):
    def test_ai_info_lowers_ai_and_style(self):
        for layer in ("ai", "style"):
            rule = engine.Rule({"id": "X", "layer": layer, "evidence": "hakem", "level": "warning"})
            self.assertEqual(engine.resolve_level(rule, "docs", {}), 2, layer)
            self.assertEqual(engine.resolve_level(rule, "neutral", {}), 1, layer)


if __name__ == "__main__":
    unittest.main()
