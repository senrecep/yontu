"""contracts/: the allowlist other packages may import, the schemas and the level policy."""
import collections
import importlib
import importlib.util
import inspect
import io
import json
import os
import re
import unittest

from ortak import ROOT, engine, read
import yontu
from yontu import mcp

CONTRACTS = os.path.join(ROOT, "contracts")
_spec = importlib.util.spec_from_file_location("check", os.path.join(CONTRACTS, "check.py"))
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


def _table(heading):
    """Rows of the first table under '## heading' in contracts/README.md, code ticks removed."""
    with io.open(os.path.join(CONTRACTS, "README.md"), encoding="utf-8") as fh:
        body = fh.read().split("\n## " + heading + "\n", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in body.split("\n") if l.startswith("|")][2:]
    return [[c.strip().strip("`") for c in r.strip("|").split("|")] for r in rows]


def _resolve(dotted):
    mod, _, name = dotted.rpartition(".")
    return getattr(importlib.import_module(mod), name)


def _version(v):
    return tuple(int(x) for x in v.split("."))


class IzinListesi(unittest.TestCase):
    def test_names_exist_with_their_signature(self):
        rows = _table("Allowlist")
        self.assertGreaterEqual(len(rows), 8)
        for name, sig, since in rows:
            self.assertTrue(name.startswith("yontu."), name)
            self.assertNotIn("._", name, "private names are never allowed: " + name)
            obj = _resolve(name)
            self.assertEqual(str(inspect.signature(obj)), sig, name)
            # "Since" is a shipped release or the next one, which the SEAM_API table names
            nxt = _version(_table("SEAM_API")[-1][1])
            self.assertLessEqual(_version(since), max(_version(yontu.__version__), nxt), name)

    def test_forbidden_names_are_not_allowed(self):
        allowed = set(r[0] for r in _table("Allowlist"))
        for mod in ("yontu.engine", "yontu.ozel"):
            self.assertFalse([n for n in allowed if n.startswith(mod + ".")], mod)
        with io.open(os.path.join(CONTRACTS, "README.md"), encoding="utf-8") as fh:
            body = fh.read().split("\n## Forbidden\n", 1)[1].split("\n## ", 1)[0]
        line = next(l for l in body.split("\n") if l.startswith("- `yontu.textutil."))
        names = re.findall(r"`(?:yontu\.textutil\.)?(\w+)`", line.split(":", 1)[0])
        self.assertIn("tr_lower", names)
        textutil = importlib.import_module("yontu.textutil")
        for name in names:
            self.assertTrue(hasattr(textutil, name), name)
            self.assertNotIn("yontu.textutil." + name, allowed)

    def test_seam_api_table(self):
        rows = _table("SEAM_API")
        self.assertEqual(int(rows[-1][0]), yontu.SEAM_API)
        self.assertEqual([int(r[0]) for r in rows], list(range(1, len(rows) + 1)))
        # the first release of the current value is never older than any "Since" it covers
        since = max(_version(r[2]) for r in _table("Allowlist"))
        self.assertGreaterEqual(_version(rows[-1][1]), since)


class Semalar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.finding = check.load("finding.schema.json")
        cls.text = read("ai-metin-blog.md")

    def form(self, name):
        return {"$ref": "#/$defs/" + name, "$defs": self.finding["$defs"]}

    def test_lint_findings_match_the_detail_form(self):
        res = yontu.lint(self.text)
        self.assertTrue(res["findings"])
        for f in res["findings"]:
            self.assertEqual(check.validate(f, self.form("detail")), [], f["id"])

    def test_mcp_findings_match_the_slim_form(self):
        res = mcp.t_lint({"text": self.text})
        self.assertTrue(res["findings"])
        for f in res["findings"]:
            self.assertEqual(check.validate(f, self.form("slim")), [], f["id"])
        for f in mcp.t_lint({"text": self.text, "detail": True})["findings"]:
            self.assertEqual(check.validate(f, self.form("detail")), [], f["id"])

    def test_compare_matches_its_schema(self):
        schema = check.load("compare.schema.json")
        res = yontu.compare("Toplantı 3 Mayıs'ta yapıldı.", "Toplantı 4 Mayıs'ta yapıldı, 5 kişi geldi.")
        self.assertTrue(res["findings"])
        self.assertEqual(check.validate(res, schema), [])
        self.assertEqual(check.validate(mcp.t_compare({"old": "a", "new": "b"}), schema), [])

    def test_checker_rejects_bad_findings(self):
        good = yontu.lint(self.text)["findings"][0]
        missing = dict(good)
        del missing["message"]
        self.assertTrue(check.validate(missing, self.form("detail")))
        self.assertTrue(check.validate(dict(good, level="fatal"), self.form("detail")))
        self.assertTrue(check.validate(dict(good, line="3"), self.form("detail")))
        self.assertTrue(check.validate(dict(good, line=True), self.form("detail")))
        for bad in ({"oneOf": []}, {"properties": {"a": {"minimum": 1}}},
                    {"$ref": "#/$defs/a", "required": ["x"], "$defs": {"a": {}}},
                    {"type": "int"}, {"$ref": "#/$defs/nope"}):
            with self.assertRaises(ValueError, msg=str(bad)):
                check.validate({}, bad)

    def test_english_directive_is_not_read(self):
        def ids(text):
            return [f["id"] for f in yontu.lint(text)["findings"] if f["layer"] == "tdk"]
        text = "Herkez geldi.\n"
        self.assertTrue(ids(text))
        self.assertEqual(ids("<!-- yontu-english-disable -->\n" + text), ids(text))
        self.assertEqual(ids("<!-- yontu-disable -->\n" + text), [])


class Politika(unittest.TestCase):
    def test_turkish_ceilings_match_the_engine(self):
        with io.open(os.path.join(CONTRACTS, "policy.json"), encoding="utf-8") as fh:
            pol = json.load(fh)["tr"]
        self.assertEqual(set(pol["layers"]), set(engine.LAYERS))
        self.assertEqual(set(pol["evidence"]), set(engine.EVIDENCE_CAP))
        lv = engine.LEVELS
        for ev, cap in engine.EVIDENCE_CAP.items():
            self.assertEqual(lv[pol["evidence"][ev]], cap, ev)
        stub = collections.namedtuple("Stub", "layer evidence")
        for layer in engine.LAYERS:  # every pair, also ones no rule uses yet (veri)
            for ev in engine.EVIDENCE_CAP:
                want = min(lv[pol["evidence"][ev]], lv[pol["layers"][layer]])
                self.assertEqual(engine._cap(stub(layer, ev)), want, (layer, ev))
        for rule in engine.all_rules():
            want = min(lv[pol["evidence"][rule.evidence]], lv[pol["layers"][rule.layer]])
            # forcing error through config shows the ceiling and nothing else
            got = engine.resolve_level(rule, "teknik", None, {"rules": {rule.id: "error"}})
            self.assertEqual(got, want, rule.id)

    def test_english_policy_has_no_error_outside_tdk(self):
        with io.open(os.path.join(CONTRACTS, "policy.json"), encoding="utf-8") as fh:
            en = json.load(fh)["en"]
        self.assertNotIn("error", list(en["layers"].values()) + list(en["evidence"].values()))
        self.assertEqual(en["layers"]["density"], "info")


if __name__ == "__main__":
    unittest.main()
