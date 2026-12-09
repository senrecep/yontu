"""Regression tests for forms the linter used to miss."""
import unittest

from ortak import engine


def hits(text, rid, **kw):
    return [f for f in engine.lint(text, **kw)["findings"] if f["id"] == rid]


class TestKacirilan(unittest.TestCase):
    def test_b12_comma_and_long_clause(self):
        # the guide's own form "Bu, ... anlamına gelir": the comma and a clause over 30 characters
        with_comma = ("Bu, eğitimin geleceğinin yeniden şekilleneceği anlamına gelir. "
                      "Bu, öğretmenlerin yeni araçlara alışması gerektiği anlamına gelir.")
        self.assertTrue(hits(with_comma, "AI-B12"))
        self.assertTrue(hits(with_comma.replace("Bu,", "Bu"), "AI-B12"))
        # one use stays silent: the rule counts, min 2
        self.assertEqual(hits(with_comma.split(". ")[0] + ".", "AI-B12"), [])

    def test_da01_pronoun_conjunction(self):
        text = "Bende geldim. Sizde geldiniz mi?"
        found = hits(text, "DA-01")
        self.assertEqual([f["match"] for f in found], ["Bende", "Sizde"])
        self.assertEqual([f["suggestion"] for f in found], ["Ben de", "Siz de"])
        # a suggestion, not an autofix: the locative reading cannot be ruled out
        self.assertEqual(engine.fix(text), text)
        # imperatives come from a closed verb list; "sende dursun" stays a locative
        self.assertEqual([f["suggestion"] for f in hits("Sende gel bizimle. Sizde deneyin.", "DA-01")],
                         ["Sen de", "Siz de"])
        for t in ("Kitap sende dursun, gel.", "Sende gül var mı?", "Sende git kurulu mu?", "Sende bak mı var?"):
            self.assertEqual(hits(t, "DA-01"), [], t)

    def test_a1c_single_and_yield(self):
        self.assertTrue(hits("Yedek almak hayati önem taşır.", "AI-A1C"))
        # once AI-A1 counts the repeat, the single-use rule steps back
        text = "Yedek almak hayati önem taşır. Test de kritik bir rol oynar."
        self.assertTrue(hits(text, "AI-A1"))
        self.assertEqual(hits(text, "AI-A1C"), [])

    def test_yz10_spoken_future(self):
        # YZ-10 keeps the a/e stems the Kılavuz names; ST-41 takes the rest at info
        text = "Seni beklicem. Onu çok sevicek. Yarın gelicem. Sıcak bir gün, çabucak geçti."
        self.assertEqual([f["suggestion"] for f in hits(text, "YZ-10")], ["bekleyeceğim"])
        found = hits(text, "ST-41")
        self.assertEqual([f["suggestion"] for f in found], ["sevecek", "geleceğim"])
        self.assertEqual([f["level"] for f in found], ["info", "info"])
        self.assertEqual(engine.fix(text), text)


if __name__ == "__main__":
    unittest.main()
