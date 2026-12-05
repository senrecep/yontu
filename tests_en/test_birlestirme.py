"""Two engines on one mixed document (plan 07 step 4). Nothing merges their output; this
test puts the findings of yontu and yontu-english side by side and checks that each stays
in its own sentences and that they do not overlap."""
import glob
import io
import os
import unittest

from ortak_en import FIX, ROOT
import yontu
from yontu import lang_report
from yontu_english import engine, fidelity_en

KARISIK = sorted(glob.glob(os.path.join(ROOT, "tests", "fixtures", "karisik", "*.md")))


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def unit_at(units, pos):
    return next((u for u in units if u["start"] <= pos < u["end"]), None)


def pair(path):
    body = read(path).split("\n", 1)[1]
    once = body.split("=== önce\n", 1)[1].split("=== sonra\n", 1)[0].strip()
    return once, body.split("=== sonra\n", 1)[1].strip()


class Birlestirme(unittest.TestCase):
    def runs(self):
        for path in KARISIK:
            text = read(path)
            units = lang_report(text)["spans"]
            en_doc = engine.Context(text, None, {}).en_doc
            yield (os.path.basename(path), units, en_doc, yontu.lint(text)["findings"],
                   engine.lint(text)["findings"])

    def test_each_engine_stays_in_its_units(self):
        n_tr = n_en = 0
        for name, units, en_doc, tr, en in self.runs():
            for f in tr:
                u = unit_at(units, f["start"])
                self.assertTrue(u is None or u["lang"] in ("tr", "mixed", "unknown"), (name, f))
                n_tr += 1
            for f in en:
                # by design (plan 03) the English runner also covers UNKNOWN units, and a
                # sentence with no evidence at all counts as unknown in an English text
                # the English hook keeps only findings inside an en unit: one between units is lost
                u = unit_at(units, f["start"])
                self.assertIsNotNone(u, (name, f))
                self.assertIn(engine._lang(u, en_doc), ("en", "unknown"), (name, f))
                n_en += 1
        self.assertGreater(n_tr, 0)
        self.assertGreater(n_en, 0)

    def test_findings_do_not_overlap_outside_shared_units(self):
        # UNKNOWN units are shared by design: yontu keeps tdk there and caps the rest to
        # info, yontu-english caps ai and style to info. Anywhere else an overlap is a
        # routing bug, not something to dedupe.
        for name, units, en_doc, tr, en in self.runs():
            def shared(f):
                u = unit_at(units, f["start"])
                return u is not None and (u["lang"] == "unknown" or engine._lang(u, en_doc) == "unknown")
            for a in tr:
                for b in en:
                    if a["start"] < b["end"] and b["start"] < a["end"]:
                        self.assertTrue(shared(a) and shared(b), (name, a, b))

    def test_triggers_in_the_other_language_are_not_reported(self):
        # tr-en-capraz.md carries each engine's trigger in the other language's sentence:
        # "I hope this helps" (EAI-09) inside the Turkish one, "orjinal" (YZ-01) inside an
        # English one. Both fire there when routing breaks; with routing intact neither does.
        text = read(os.path.join(ROOT, "tests", "fixtures", "karisik", "tr-en-capraz.md"))
        units = lang_report(text)["spans"]
        self.assertEqual([u["lang"] for u in units], ["tr", "en", "en", "en"])
        tr_end, en_start = units[0]["end"], units[1]["start"]
        tr = yontu.lint(text)["findings"]
        en = engine.lint(text)["findings"]
        self.assertEqual([(f["id"], f["start"] < tr_end) for f in tr], [("BK-01", True)])
        self.assertEqual([(f["id"], f["start"] >= en_start) for f in en], [("EAI-09", True)])


class KarisikSadakat(unittest.TestCase):
    def test_english_negation_is_caught_in_a_mixed_pair(self):
        paths = sorted(glob.glob(os.path.join(FIX, "sadakat-karisik", "*.txt")))
        self.assertTrue(paths)
        for path in paths:
            once, sonra = pair(path)
            res = fidelity_en.compare(once, sonra)
            # the whole list: the changed Turkish sentence ("beş" -> "altı") adds no English
            # finding, and the negation count is the English sentence's alone. yontu.compare
            # does not report a changed number word today (plan 03 facts) either
            self.assertEqual([(f["id"], f["level"], f["message"]) for f in res["findings"]],
                             [("SD-07", "error", "Number of negations changed: 1 -> 0.")], path)


if __name__ == "__main__":
    unittest.main()
