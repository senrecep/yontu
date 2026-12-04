"""scripts/calibrate.py: manifest checks, output schema, no text leaks, no network in runtime."""
import ast
import contextlib
import glob
import hashlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

from ortak import FIX, PKG, ROOT, engine, insan

_spec = importlib.util.spec_from_file_location(
    "calibrate", os.path.join(ROOT, "scripts", "calibrate.py"))
cal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cal)

HEAD = "\t".join(cal.COLUMNS) + "\n"


def _run(*argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return cal.main(list(argv))


def _row(path, reg, sha, date="2021-05-01"):
    return "\t".join([path, reg, "tr", "test", "project", date, sha, "yes"]) + "\n"


class Kalibrasyon(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.texts, self.parts = [], {}
        rows = HEAD
        for name, reg, text in insan(names=True):
            if reg not in ("teknik", "commit"):
                continue
            src = os.path.join(FIX, "insan", name + ".md")
            shutil.copy(src, os.path.join(self.dir, name + ".md"))
            with open(src, "rb") as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            rows += _row(name + ".md", reg, sha)
            key = (reg, cal.part(sha))
            self.parts[key] = self.parts.get(key, 0) + 1
            self.texts.append(text)
        self.write(rows)

    def write(self, manifest):
        with io.open(os.path.join(self.dir, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write(manifest)

    def test_schema_and_every_rule(self):
        out = os.path.join(self.dir, "out.json")
        self.assertEqual(_run("--derlem", self.dir, "--cikti", out), 0)
        with io.open(out, encoding="utf-8") as fh:
            d = json.load(fh)
        self.assertEqual(len(d["kurallar"]), len(engine.all_rules()))
        self.assertTrue({"schema", "yontu", "commit", "corpus", "kurallar"} <= set(d))
        got = dict(((reg, p), c["texts"]) for reg, ps in d["corpus"].items() for p, c in ps.items())
        self.assertEqual(got, self.parts)
        self.assertEqual(len(set(p for _, p in self.parts)), 2)  # the fixtures reach both parts
        cell_keys = {"raw", "raw_1k", "p50", "p95", "p99", "lint", "published", "published_1k"}
        for entry in d["kurallar"].values():
            self.assertTrue({"layer", "evidence", "level", "registers"} <= set(entry))
            self.assertEqual(set(entry["registers"]), set(d["corpus"]))
            for reg, parts in entry["registers"].items():
                self.assertEqual(set(parts), set(d["corpus"][reg]))
                for cell in parts.values():
                    self.assertEqual(set(cell), cell_keys)
                    self.assertLessEqual(cell["p50"], cell["p95"])
                    self.assertLessEqual(cell["p95"], cell["p99"])
                    self.assertLessEqual(cell["published"], cell["lint"])
        # raw counts ignore level resolution, so a default-off or capped rule still counts
        self.assertTrue(any(c["raw"] for e in d["kurallar"].values()
                            for p in e["registers"].values() for c in p.values()))

    def test_no_text_in_output(self):
        out = os.path.join(self.dir, "out.json")
        _run("--derlem", self.dir, "--cikti", out)
        with io.open(out, encoding="utf-8") as fh:
            body = fh.read()
        self.assertNotIn('"match"', body)
        self.assertNotIn('"message"', body)
        for text in self.texts:
            words = text.split()
            for i in range(len(words) - 3):
                self.assertNotIn(" ".join(words[i:i + 4]), body)

    def test_split_is_fixed_by_hash(self):
        self.assertEqual(cal.part("0" * 64), "ayrilmis")
        self.assertEqual(cal.part("0" * 63 + "9"), "gelistirme")
        shares = [cal.part(hashlib.sha256(str(i).encode()).hexdigest()) for i in range(1000)]
        self.assertTrue(250 < shares.count("ayrilmis") < 350)

    def test_manifest_checks(self):
        good = open(os.path.join(self.dir, "manifest.tsv"), encoding="utf-8").read()
        first = good.split("\n")[1].split("\t")
        bad = {
            "date": _row(first[0], first[1], first[6], date="2023-01-02"),
            "no date": _row(first[0], first[1], first[6], date="2021"),
            "compact date": _row(first[0], first[1], first[6], date="20210501"),
            "impossible date": _row(first[0], first[1], first[6], date="2021-02-30"),
            "sha": _row(first[0], first[1], "0" * 64),
            "register": _row(first[0], "yok", first[6]),
        }
        for why, row in bad.items():
            self.write(HEAD + row)
            with self.assertRaises(ValueError, msg=why):
                cal.read_manifest(self.dir)
        self.write(HEAD + good.split("\n", 1)[1] + good.split("\n")[1] + "\n")
        with self.assertRaises(ValueError, msg="duplicate"):
            cal.read_manifest(self.dir)
        self.write("\ufeff" + good)  # a BOM from a spreadsheet export is fine
        self.assertEqual(len(cal.read_manifest(self.dir)), len(self.texts))
        self.write("path\tregister\n")
        self.assertEqual(_run("--derlem", self.dir, "--sayim"), 2)

    def test_limit_report(self):
        cells = {"teknik": {"gelistirme": {"published_1k": 0.6}, "ayrilmis": {"published_1k": 0.1}}}
        res = {"kurallar": {"X": {"layer": "ai-iz", "registers": cells},
                            "T": {"layer": "tdk", "registers": cells}}}
        self.assertEqual(cal.over_limit(res, "gelistirme", 0.5), [("X", "teknik", 0.6)])
        self.assertEqual(cal.over_limit(res, "ayrilmis", 0.5), [])

    def test_percentile(self):
        self.assertEqual(cal.percentile([], 50), 0.0)
        self.assertEqual(cal.percentile([3, 1, 2, 4], 50), 2)
        self.assertEqual(cal.percentile(list(range(1, 101)), 95), 95)
        self.assertEqual(cal.percentile(list(range(1, 101)), 99), 99)


class AgYok(unittest.TestCase):
    """The runtime package stays offline; only scripts/ may ever use the network."""

    def test_runtime_imports_no_network(self):
        banned = ("urllib", "http", "socket")
        for path in glob.glob(os.path.join(PKG, "*.py")):
            with io.open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                for name in names:
                    self.assertNotIn(name.split(".")[0], banned,
                                     "%s imports %s" % (os.path.basename(path), name))


if __name__ == "__main__":
    unittest.main()
