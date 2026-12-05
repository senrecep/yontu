"""lang_en: English case mapping, placeholders, words and sentences."""
import re
import unittest

import ortak_en  # noqa: F401  (sys.path)
from yontu_english import lang_en


def sentences(text):
    return [text[s:e] for s, e in lang_en.split_sentences(text)]


class Metin(unittest.TestCase):
    def test_en_lower(self):
        self.assertEqual(lang_en.en_lower("It's In INFO"), "it's in info")
        self.assertEqual(lang_en.en_lower("İt"), "İt")  # no Turkish dotted I; length kept

    def test_abbreviations_do_not_end_a_sentence(self):
        self.assertEqual(sentences("Mr. Smith said so. Dr. Who left."),
                         ["Mr. Smith said so.", "Dr. Who left."])
        self.assertEqual(len(sentences("Use a tool, e.g. grep. It works.")), 2)
        self.assertEqual(len(sentences("See No. 5 here. Then stop.")), 2)

    def test_ambiguous_word_still_ends_a_sentence(self):
        self.assertEqual(sentences("I said no. Then we left."), ["I said no.", "Then we left."])

    def test_headings_and_list_items_are_units(self):
        self.assertEqual(sentences("# Install\n- Run it\n- Stop it"), ["# Install", "- Run it", "- Stop it"])

    def test_words(self):
        self.assertEqual(lang_en.words("naïve café don’t"), ["naïve", "café", "don’t"])
        self.assertEqual(lang_en.words("It's 3.5 times"), ["It's", "3.5", "times"])

    def test_expand_uses_english_letters(self):
        self.assertIsNone(re.search(lang_en.expand("%Bnaive%E"), "naïve"))
        # ï and é are letters, so no false word boundary inside naïve or café
        self.assertIsNone(re.search(lang_en.expand("%Bve%E"), "naïve"))
        self.assertIsNone(re.search(lang_en.expand("%Bcaf%E"), "café"))
        self.assertIsNotNone(re.search(lang_en.expand("%Bcafé%E"), "a café."))
        self.assertIsNotNone(re.search(lang_en.expand("don%At"), "don’t"))
        self.assertEqual(lang_en.expand("%N"), "%N")  # no proper-name list in English


if __name__ == "__main__":
    unittest.main()
