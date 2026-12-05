"""Sentence language units: TR, EN, MIXED, UNKNOWN (engine.lang_units)."""
import unittest

from ortak import engine  # noqa: F401
from yontu import profiller, textutil


def units(text):
    reg, tur, _ = profiller.resolve(None, None, text, None)
    return engine.lang_units(engine.Context(text, reg, tur, {}))["units"]


def langs(text):
    return [u["lang"] for u in units(text)]


class TestUnits(unittest.TestCase):
    def test_capital_i_word_is_no_turkish_evidence(self):
        # "Install" lowers to "ınstall" in Turkish; that ı is not Turkish evidence
        self.assertEqual(textutil.share("Install the Index now."), (4, 0, 1))
        self.assertEqual(textutil.share("## Install")[1], 0)
        self.assertEqual(textutil.share("KAPI açık")[1], 2)  # all caps stays Turkish
        self.assertEqual(textutil.share("Işık yandı.")[1], 2)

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
        self.assertEqual(tu.hard_evidence("cache'i temizle, PR'da yaz, Ahmet'in, Ayşe'yi"), (4, 0))
        self.assertEqual(tu.hard_evidence("ma'am, o'clock, Hawai'i, façade, über, garçon"), (0, 0))
        self.assertEqual(tu.hard_evidence("it's done, don't stop, I'm here, we'll see"), (0, 4))
        self.assertEqual(tu.hard_evidence("Recep Şen wrote it"), (0, 0))

    def test_unknown_and_inherit(self):
        # no English evidence: Turkish as before; some English but not enough: UNKNOWN
        self.assertEqual(langs("Kodu test ettik."), ["tr"])
        self.assertEqual(langs("Fix it now."), ["unknown"])
        self.assertEqual(langs("Bu belgede yöntemi anlattık. Fix it now."), ["tr", "tr"])

    def test_unknown_caps_ai_and_style_not_tdk(self):
        text = "Fix it now."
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
        # the old word test called this MIXED sentence English; the shared decision keeps it
        text = "Bu paragraf Türkçe yazıldı. In the end, it is fine; herşey yolunda."
        ctx = engine.Context(text, reg, tur, {})
        engine.lang_units(ctx)
        self.assertEqual(len(ozel._prose_sentences(ctx, units=True)), 2)

    def test_english_docs_stay_silent(self):
        for text in ("Yes ma'am, the train leaves at 10:30 and we will be on it with the team.",
                     'The linter flags misspellings such as "herşey", which should be two words.',
                     "We will meet at the café near the old façade of the station. It is the "
                     "place where we had dinner last time. Meet at 12:30 sharp."):
            self.assertEqual(engine.lint(text)["findings"], [], text)

    def test_mixed_sentence_does_not_open_the_whole_text(self):
        text = ("Done , thanks!\n\nSee you at seven tomorrow in the main office, and the "
                "rest herşey is fine with you.")
        self.assertEqual([f["id"] for f in engine.lint(text)["findings"]], ["BK-01"])

    def test_short_turkish_keeps_warning(self):
        levels = [f["level"] for f in engine.lint("Bilgi kesme tarihim 2023.", register="blog")
                  ["findings"] if f["id"] == "AI-E7"]
        self.assertEqual(levels, ["warning"])


if __name__ == "__main__":
    unittest.main()
