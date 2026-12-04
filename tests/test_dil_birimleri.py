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

    def test_mixed_sentence_keeps_turkish_findings(self):
        text = "In the end, it is fine; herşey yolunda."
        self.assertEqual(langs(text), ["mixed"])
        self.assertIn("BK-01", [f["id"] for f in engine.lint(text)["findings"]])

    def test_turkish_name_in_english_stays_english(self):
        text = "This tool was written by Recep Şen in Iğdır, and it is fast when you want it."
        self.assertEqual(langs(text), ["en"])
        self.assertEqual(engine.lint(text)["findings"], [])

    def test_hard_evidence(self):
        from yontu import textutil as tu
        self.assertEqual(tu.hard_evidence("cache'i temizle, PR'da yaz"), (2, 0))
        self.assertEqual(tu.hard_evidence("it's done, don't stop, I'm here, we'll see"), (0, 4))
        self.assertEqual(tu.hard_evidence("Recep Şen wrote it"), (0, 0))

    def test_unknown_and_inherit(self):
        self.assertEqual(langs("Kodu test ettik."), ["unknown"])
        self.assertEqual(langs("Bu belgede yöntemi anlattık. Kodu test ettik."), ["tr", "tr"])
        self.assertEqual(langs("Kubernetes pods crashed again, restart loop, OOMKilled, "
                               "nothing works here."), ["unknown"])

    def test_unknown_caps_ai_and_style_not_tdk(self):
        text = "Kodu test ettik."
        reg, tur, _ = profiller.resolve(None, None, text, None)
        ctx = engine.Context(text, reg, tur, {})
        fs = [{"layer": "ai-iz", "level": "warning", "start": 0},
              {"layer": "stil", "level": "warning", "start": 5},
              {"layer": "tdk", "level": "error", "start": 0}]
        self.assertEqual([f["level"] for f in engine._cap_unknown(fs, ctx)],
                         ["info", "info", "error"])

    def test_style_measures_skip_the_same_sentences(self):
        from yontu import ozel
        text = ("Bu paragraf Türkçe yazıldı ve kısa tutuldu. The build is green and it is "
                "fast when you want it. Sonra Türkçe devam ediyoruz.")
        reg, tur, _ = profiller.resolve(None, None, text, None)
        ctx = engine.Context(text, reg, tur, {})
        en = [u["start"] for u in engine.lang_units(ctx)["units"] if u["lang"] == "en"]
        self.assertEqual(len(en), 1)
        kept = [s for s, _, _ in ozel._prose_sentences(ctx, units=True)]
        self.assertNotIn(en[0], kept)
        self.assertEqual(len(kept), 2)


if __name__ == "__main__":
    unittest.main()
