"""scripts/tdk_sozluk.py: deriving circumflex pairs offline, from a tiny index."""
import io
import json
import os
import sys
import unittest

from ortak import PKG, ROOT, engine

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import tdk_sozluk as ts  # noqa: E402

INDEX = [{"madde": w} for w in (
    "kâğıt", "kâğıtçı", "imkân", "imkânsız", "kar", "kâr", "asker", "askerî", "nefis", "nefsî",
    "mekân", "mekanik", "fen", "fennî", "zekâ", "Kâmil", "abadi kâğıt", "a, A", "rüzgâr", "rüzgârgülü")]


class TdkSozluk(unittest.TestCase):
    def test_derive_keeps_only_safe_pairs(self):
        pairs, dropped = ts.derive(INDEX, taken={"zeka"})
        self.assertEqual(pairs, {"kağıt": "kâğıt", "kağıtçı": "kâğıtçı", "imkan": "imkân",
                                 "imkansız": "imkânsız", "rüzgar": "rüzgâr",
                                 "rüzgargülü": "rüzgârgülü"})
        self.assertEqual(dropped["headword"], ["kar"])         # kar is a word of its own
        self.assertEqual(dropped["inflected"], ["askeri", "fenni", "nefsi"])  # asker-i, fen-ni, nefs-i
        self.assertEqual(dropped["prefix"], ["mekan"])         # mekanik starts with it
        self.assertEqual(dropped["taken"], ["zeka"])

    def test_diff(self):
        self.assertEqual(ts.diff({"a": "â", "b": "x"}, {"b": "y", "c": "ç"}),
                         (["c"], ["a"], ["b"]))

    def test_committed_rule_matches_snapshot(self):
        with io.open(ts.RULES, encoding="utf-8") as fh:
            data = json.load(fh)
        snap = data["snapshot"]
        self.assertEqual(snap["source"], ts.URL)
        self.assertRegex(snap["date"], r"^\d{4}-\d\d-\d\d$")
        rule = next(r for r in data["rules"] if r["id"] == ts.RULE_ID)
        self.assertIn(snap["date"], rule["source"])
        self.assertTrue(rule["map"])
        self.assertFalse(set(rule["map"]) & ts.map_keys(data["rules"]))  # no rule overlaps
        for wrong, right in rule["map"].items():
            self.assertEqual(right.translate(ts.STRIP), wrong)

    def test_capital_never_fixed(self):
        # a name at a sentence or line start is still flagged, never rewritten
        for text in ("Kamil geldi.", "Saygılarımla,\nKamil Başaran", "Erkan dün geldi."):
            self.assertEqual(engine.fix(text), text)
        self.assertEqual(engine.fix("Dün Zekai Bey geldi."), "Dün Zekai Bey geldi.")
        self.assertEqual(engine.fix("Bu imkansız."), "Bu imkânsız.")

    def test_script_outside_runtime(self):
        self.assertFalse(ts.__file__.startswith(PKG))


if __name__ == "__main__":
    unittest.main()
