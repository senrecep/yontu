"""Sentence language units: TR, EN, MIXED, UNKNOWN (engine.lang_units)."""
import unittest

from ortak import engine  # noqa: F401
from yontu import profiller


def units(text):
    reg, tur, _ = profiller.resolve(None, None, text, None)
    return engine.lang_units(engine.Context(text, reg, tur, {}))["units"]


def langs(text):
    return [u["lang"] for u in units(text)]


class TestUnits(unittest.TestCase):
    def test_turkish_and_english(self):
        self.assertEqual(langs("Bu cümle Türkçe yazıldı. The rest of this line is in English."),
                         ["tr", "en"])

    def test_unit_shape(self):
        u = units("Bu cümle Türkçe yazıldı.")[0]
        self.assertEqual(set(u), {"start", "end", "unit", "lang", "confidence", "evidence"})
        self.assertEqual(u["unit"], "sentence")
        self.assertTrue(0 <= u["confidence"] <= 1)

    def test_english_text(self):
        self.assertEqual(set(langs("Don't run the linter on generated files. It reads the text "
                                   "and reports what it finds when you want it to.")), {"en"})


if __name__ == "__main__":
    unittest.main()
