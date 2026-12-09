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


if __name__ == "__main__":
    unittest.main()
