"""scripts/tdk_sozluk.py: deriving circumflex pairs offline, from a tiny index."""
import io
import json
import os
import re
import sys
import unittest

from ortak import PKG, ROOT, engine

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import tdk_sozluk as ts  # noqa: E402
from yontu import textutil as tu  # noqa: E402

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

    def test_derive_compounds(self):
        index = [{"madde": w} for w in (
            "veri", "taban", "veri tabanı", "arama", "ara", "mal", "ara mal", "boş", "alan",
            "boşalmak", "boş alan", "her", "gün", "her gün", "kar", "yağı", "kar yağı",
            "karyağı", "ön", "izleme", "ön izleme", "önizlemeci", "ön deyi", "deyi",
            "vız", "vız vız", "vızvız böceği", "işemek", "iş", "eri", "iş eri", "yada", "taşı",
            "yada taşı", "güler", "yüz", "güler yüz", "tamtam", "tam", "tamına", "tam tamına",
            "azalmak", "az", "alıcı", "az alıcı", "bira", "an", "bir an", "bir anda")]
        pairs, dropped = ts.derive_compounds(index, taken={"hergün"}, rewritten={"yada"})
        self.assertEqual(pairs, {"veritabanı": "veri tabanı", "güleryüz": "güler yüz",
                                 "vızvızböceği": "vızvız böceği"})
        self.assertEqual(dropped["headword"], ["karyağı", "vızvız"])  # joined in vızvız böceği
        # arama-lar, azal-ıcı, bira-n-da, boşal-an, işe-r-im, tamtam-ı-na, ön-de-yim
        self.assertEqual(dropped["inflected"],
                         ["aramal", "azalıcı", "biran", "biranda", "boşalan", "işeri", "tamtamına",
                          "öndeyi"])
        self.assertEqual(dropped["prefix"], ["önizleme"])  # önizlemeci starts with it
        self.assertEqual(dropped["taken"], ["hergün", "yadataşı"])  # DD-02 would rewrite yada

    def test_verb_stems(self):
        index = [{"madde": w} for w in (
            "gelmek", "beklemek", "görüşmek", "patlamak", "sağlamak", "sağlıcakla", "patlıcan",
            "kucak", "Kemal", "ağır başlı")]
        stems, skip = ts.verb_stems(index)
        self.assertEqual(stems, ["bekle", "gel", "görüş", "patla", "sağla"])
        self.assertEqual(skip, ["sağlıcakla"])  # sağla-y-acak-la read as a verb form
        # the committed list carries the same shape
        with io.open(os.path.join(PKG, "data", "fiiller.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        kokler = data["kokler"].split()
        self.assertEqual(kokler, sorted(set(kokler)))
        self.assertTrue(set(["gel", "et", "bekle", "kaldırıl"]) <= set(kokler))
        self.assertIn("2026-12-06", data["source"])

    def test_attested(self):
        pairs = {"veritabanı": "veri tabanı", "önizleme": "ön izleme", "abuksabuk": "abuk sabuk"}
        texts = [["bu", "veritabanında"], ["ön", "izlemeyi", "aç"]]
        self.assertEqual(ts.attested(pairs, texts),
                         {"veritabanı": "veri tabanı", "önizleme": "ön izleme"})

    def test_harmony(self):
        self.assertTrue(ts._fits("kod", "a"))
        self.assertFalse(ts._fits("ilk", "a"))      # ilk-e
        self.assertFalse(ts._fits("ada", "a"))      # ada-ya
        self.assertTrue(ts._fits("ada", "ya"))
        self.assertFalse(ts._fits("kitap", "da"))   # kitap-ta

    def test_lookup_matches_regex(self):
        # one-word map rules are looked up word by word; the result must equal the regex
        words = {"imkan": "imkân", "imkansız": "imkânsız", "kağıt": "kâğıt", "ab": "a b"}
        texts = ["imkansızlık imkan2 imkanı kağıtçı xkağıt kağıt'ı", "ab abc abç 3ab ab_c",
                 "imkansız imkans imkanlar\nkağıt-kalem"]
        for suffix in (True, False):
            d = {"id": "T-1", "layer": "tdk", "kind": "map", "map": words, "suffix": suffix}
            look = engine.Rule(d)
            self.assertIsNotNone(look.lookup)
            rx = re.compile(tu.expand("%B(" + engine._trie(words) + ")" +
                                      ("([%L]*)" if suffix else "()") + "%E"))
            for text in texts:
                got = [(m.span(1), m.span(2)) for m in engine._lookup_hits(look, text)]
                want = [(m.span(1), m.span(2)) for m in rx.finditer(text)]
                self.assertEqual(got, want, (suffix, text))

    def test_diff(self):
        self.assertEqual(ts.diff({"a": "â", "b": "x"}, {"b": "y", "c": "ç"}),
                         (["c"], ["a"], ["b"]))

    def test_committed_rule_matches_snapshot(self):
        with io.open(ts.RULES, encoding="utf-8") as fh:
            data = json.load(fh)
        snap = data["snapshot"]
        self.assertEqual(snap["source"], ts.URL)
        self.assertRegex(snap["date"], r"^\d{4}-\d\d-\d\d$")
        for rid in (ts.RULE_ID, ts.COMPOUND_ID):
            rule = next(r for r in data["rules"] if r["id"] == rid)
            self.assertIn(snap["date"], rule["source"])
            self.assertTrue(rule["map"])
            self.assertFalse(set(rule["map"]) & ts.map_keys(data["rules"], rid))  # no overlap
            for wrong, right in rule["map"].items():
                if rid == ts.RULE_ID:
                    self.assertEqual(right.translate(ts.STRIP), wrong)
                else:
                    self.assertEqual(right.count(" "), 1)
                    self.assertEqual(right.replace(" ", ""), wrong)

    def test_capital_never_fixed(self):
        # a name at a sentence or line start is still flagged, never rewritten
        for text in ("Kamil geldi.", "Saygılarımla,\nKamil Başaran", "Erkan dün geldi."):
            self.assertEqual(engine.fix(text), text)
        self.assertEqual(engine.fix("Dün Zekai Bey geldi."), "Dün Zekai Bey geldi.")
        self.assertEqual(engine.fix("Bu imkansız."), "Bu imkânsız.")

    def test_explain_cuts_long_map(self):
        d = engine.rule_data("BK-23")
        self.assertEqual(len(d["map"]), 10)
        self.assertGreater(d["map_size"], 1000)
        self.assertNotIn("map_size", engine.rule_data("DZ-06"))

    def test_script_outside_runtime(self):
        self.assertFalse(ts.__file__.startswith(PKG))


if __name__ == "__main__":
    unittest.main()
