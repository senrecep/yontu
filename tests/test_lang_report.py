"""Language report contract (docs/lang-report.md): engine.lang_report, lint and the CLI flag."""
import json
import subprocess
import sys
import unittest

from ortak import PKG, engine

UNIT_KEYS = {"start", "end", "unit", "lang", "confidence", "evidence"}
TEXT = ("Bu cümle Türkçe yazıldı.\nThe build is green and it is fast when you want it.\n\n"
        "```\nx = 1\n```\nAyrıntı https://example.com/a adresinde.")


def check(rep, text):
    """Hand-written schema check: the rules a reader of the contract relies on."""
    assert set(rep) == {"contract", "backend", "spans", "protected"}, rep.keys()
    assert rep["contract"] == 1 and rep["backend"] == "heuristic-v1"
    last = 0
    for s in rep["spans"]:
        assert set(s) == UNIT_KEYS, s
        assert s["unit"] in ("sentence", "clause")
        assert s["lang"] in ("tr", "en", "mixed", "unknown")
        assert 0 <= s["confidence"] <= 1
        assert last <= s["start"] < s["end"] <= len(text), s  # sorted, no overlap
        last = s["end"]
    for p in rep["protected"]:
        assert set(p) == {"start", "end", "kind"}
        assert 0 <= p["start"] < p["end"] <= len(text)


class TestContract(unittest.TestCase):
    def test_shape_and_order(self):
        rep = engine.lang_report(TEXT)
        check(rep, TEXT)
        self.assertEqual([s["lang"] for s in rep["spans"]], ["tr", "en", "tr"])

    def test_protected_kinds(self):
        rep = engine.lang_report(TEXT)
        got = [(TEXT[p["start"]:p["end"]], p["kind"]) for p in rep["protected"]]
        self.assertIn(("```\nx = 1\n```", "code"), got)
        self.assertIn(("https://example.com/a", "url"), got)

    def test_crlf_offsets_point_into_the_original(self):
        crlf = TEXT.replace("\n", "\r\n")
        rep = engine.lang_report(crlf)
        check(rep, crlf)
        lf = engine.lang_report(TEXT)
        for a, b in zip(rep["spans"], lf["spans"]):
            self.assertEqual(crlf[a["start"]:a["end"]].replace("\r\n", "\n"),
                             TEXT[b["start"]:b["end"]])
        url = [p for p in rep["protected"] if p["kind"] == "url"][0]
        self.assertEqual(crlf[url["start"]:url["end"]], "https://example.com/a")

    def test_gaps_are_allowed(self):
        rep = engine.lang_report("Birinci cümle.\n\n\nİkinci cümle.")
        self.assertEqual(len(rep["spans"]), 2)
        self.assertLess(rep["spans"][0]["end"], rep["spans"][1]["start"])

    def test_empty(self):
        self.assertEqual(engine.lang_report("")["spans"], [])

    def test_lint_flag(self):
        self.assertNotIn("lang_report", engine.lint(TEXT))
        res = engine.lint(TEXT, lang_report=True)
        self.assertEqual(res["lang_report"], engine.lang_report(TEXT))


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        p = subprocess.run([sys.executable, PKG, "lint", "-"] + list(args),
                           input=TEXT.encode("utf-8"), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
        return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8")

    def test_json(self):
        code, out, _ = self.run_cli("--lang-report", "--format", "json")
        check(json.loads(out)["lang_report"], TEXT)

    def test_needs_json(self):
        code, out, err = self.run_cli("--lang-report")
        self.assertEqual(code, 2)
        self.assertIn("--format json", err)
        code, out, err = self.run_cli("--lang-report", "--format", "json", "--fix")
        self.assertEqual(code, 2)
        self.assertIn("--fix", err)


if __name__ == "__main__":
    unittest.main()
