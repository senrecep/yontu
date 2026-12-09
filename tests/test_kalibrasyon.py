"""scripts/calibrate.py: manifest checks, output schema, no text leaks, tdk samples and labels,
the blind review package and its scoring, the counter corpus prompts, no network in runtime."""
import ast
import collections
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


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _tsv(path):
    return cal._tsv(path)


# written for this test: 35 tdk mistakes of one rule, more than one sample holds
YANLIS = "".join("Toplantı %d bitti, herşey yolunda.\n" % i for i in range(35))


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

    def test_separation(self):
        karsi = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, karsi)
        src = os.path.join(FIX, "ai-metin-blog.md")
        shutil.copy(src, os.path.join(karsi, "a.md"))
        with io.open(os.path.join(karsi, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write("\t".join(cal.COUNTER_COLUMNS) + "\n" + "\t".join(
                ["a.md", "teknik", "tr", "model-x", "2026-11-02", "teknik-01", _sha(src)]) + "\n")
        out = os.path.join(self.dir, "out.json")
        self.assertEqual(_run("--derlem", self.dir, "--karsi", karsi, "--cikti", out), 0)
        with io.open(out, encoding="utf-8") as fh:
            d = json.load(fh)
        self.assertEqual(set(d["karsi"]), {"teknik"})
        self.assertEqual(d["karsi"]["teknik"]["texts"], 1)
        self.assertEqual(d["karsi"]["teknik"]["models"], ["model-x"])
        raw, words = cal.raw_counts(cal.read_manifest(karsi, karsi=True)[0]["text"], "teknik", True)
        self.assertEqual(d["karsi"]["teknik"]["words"], words)
        fired = 0
        for rid, entry in d["kurallar"].items():
            self.assertEqual(set(entry["ayrisma"]), {"teknik"})  # commit has no counter text
            cell = entry["ayrisma"]["teknik"]
            self.assertEqual(cell["raw"], raw[rid])
            self.assertEqual(set(cell) - {"raw", "raw_1k", "models"}, set(d["corpus"]["teknik"]))
            self.assertEqual(cell["models"], {"model-x": cell["raw_1k"]})  # one model holds it all
            for prt, sep in cell.items():
                if prt in ("raw", "raw_1k", "models"):
                    continue
                human = entry["registers"]["teknik"][prt]["raw_1k"]
                if human:
                    self.assertAlmostEqual(sep["ratio"], cell["raw_1k"] / human, places=3)
                else:
                    self.assertIsNone(sep["ratio"])
                self.assertTrue(0 <= sep["auc"] <= 1)
                fired += sep["auc"] > 0.5
        self.assertTrue(fired)  # the model fixture fires rules the human fixtures do not
        with io.open(out, encoding="utf-8") as fh:
            body = fh.read()
        with io.open(src, encoding="utf-8") as fh:
            words_ = fh.read().split()
        for i in range(len(words_) - 3):
            self.assertNotIn(" ".join(words_[i:i + 4]), body)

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
        rows = good.split("\n")
        cells = rows[2].split("\t")
        cells[2] = ""
        self.write("\n".join(rows[:2] + ["\t".join(cells)] + rows[3:]))
        with self.assertRaisesRegex(ValueError, r"manifest\.tsv:3: empty lang"):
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


class TdkOrnek(unittest.TestCase):
    """Step 7: tdk samples stay in the corpus directory; labels come back as counts only."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        path = os.path.join(self.dir, "yanlis.md")
        with io.open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(YANLIS.replace("\n", "\r\n"))  # lint() offsets keep CRLF; the context must too
        with io.open(os.path.join(self.dir, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write(HEAD + _row("yanlis.md", "teknik", _sha(path)))
        self.out = os.path.join(self.dir, "etiket", "tdk-ornek.tsv")  # the folder is created

    def test_at_most_30_per_rule_and_stable(self):
        self.assertEqual(_run("--derlem", self.dir, "--tdk-ornek", self.out), 0)
        names, rows = _tsv(self.out)
        self.assertEqual(tuple(names), cal.SAMPLE_COLUMNS)
        per_rule = collections.Counter(r["kural"] for r in rows)
        self.assertTrue(per_rule)
        self.assertLessEqual(max(per_rule.values()), cal.TDK_SAMPLE)
        self.assertEqual(max(per_rule.values()), cal.TDK_SAMPLE)  # 35 mistakes, capped
        self.assertTrue(all(engine.rule_by_id(r).layer == "tdk" for r in per_rule))
        self.assertTrue(all("[[%s]]" % r["match"] in r["baglam"] and not r["etiket"] for r in rows))
        with io.open(self.out, encoding="utf-8") as fh:
            first = fh.read()
        again = os.path.join(self.dir, "etiket", "tdk-ornek-2.tsv")
        self.assertEqual(_run("--derlem", self.dir, "--tdk-ornek", again), 0)
        with io.open(again, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), first)  # a rerun keeps the sample and its ids

    def test_never_overwrites(self):
        manifest = os.path.join(self.dir, "manifest.tsv")
        for target in (manifest, os.path.join(self.dir, "yanlis.md")):
            before = _sha(target)
            self.assertEqual(_run("--derlem", self.dir, "--tdk-ornek", target), 2, target)
            self.assertEqual(_sha(target), before, target)

    def test_refuses_targets_outside_the_corpus(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other)
        docs = os.path.join(ROOT, "docs", "calibration", "tdk-ornek-test.tsv")
        for target in (docs, os.path.join(ROOT, "tdk-ornek-test.tsv"),
                       os.path.join(other, "x.tsv"), self.dir,
                       os.path.join(self.dir, "..", os.path.basename(other), "x.tsv")):
            self.assertEqual(_run("--derlem", self.dir, "--tdk-ornek", target), 2, target)
            self.assertFalse(os.path.exists(target) and not os.path.isdir(target), target)
        self.assertEqual(os.listdir(other), [])
        self.assertEqual(_run("--derlem", self.dir, "--karsi", other, "--sinir", "0.5"),
                         2)  # --karsi needs --cikti or --kor-paket
        # a corpus inside the repository cannot carry its text into docs/ either
        self.assertEqual(_run("--derlem", os.path.join(ROOT, "docs"), "--tdk-ornek", docs), 2)
        self.assertFalse(os.path.exists(docs))

    def test_refuses_a_corpus_inside_the_repository(self):
        inner = tempfile.mkdtemp(dir=ROOT)  # a valid corpus kept under the checkout
        self.addCleanup(shutil.rmtree, inner)
        for name in ("yanlis.md", "manifest.tsv"):
            shutil.copy(os.path.join(self.dir, name), inner)
        self.assertEqual(len(cal.read_manifest(inner)), 1)
        for argv in (("--tdk-ornek", os.path.join(inner, "t.tsv")),
                     ("--kural", "YZ-01", "--kor-paket", os.path.join(inner, "kor"))):
            self.assertEqual(_run("--derlem", inner, *argv), 2, argv)
        self.assertEqual(sorted(os.listdir(inner)), ["manifest.tsv", "yanlis.md"])
        os.remove(os.path.join(inner, "manifest.tsv"))  # the guard refuses before the manifest is read
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cal.main(["--derlem", inner, "--tdk-ornek",
                                       os.path.join(inner, "t.tsv")]), 2)
        self.assertIn("inside the repository", err.getvalue())

    def test_labels_give_precision_and_no_text(self):
        _run("--derlem", self.dir, "--tdk-ornek", self.out)
        names, rows = _tsv(self.out)
        rid = rows[0]["kural"]
        mine = [r for r in rows if r["kural"] == rid]
        for i, r in enumerate(mine):
            r["etiket"] = "yanlis" if i < 3 else "gercek"
        mine[-1]["etiket"] = ""  # not labelled yet: does not count
        cal.write_tsv(self.out, names, rows)
        out = os.path.join(self.dir, "out.json")
        self.assertEqual(_run("--derlem", self.dir, "--cikti", out, "--tdk-etiket", self.out), 0)
        with io.open(out, encoding="utf-8") as fh:
            body = fh.read()
        n = len(mine) - 1
        self.assertEqual(json.loads(body)["kurallar"][rid]["precision"],
                         {"labelled": n, "real": n - 3, "precision": round((n - 3.0) / n, 4)})
        self.assertNotIn("herşey", body)
        self.assertNotIn("Toplantı", body)
        labelled = _sha(self.out)
        self.assertEqual(_run("--derlem", self.dir, "--tdk-ornek", self.out), 2)
        self.assertEqual(_sha(self.out), labelled)  # a rerun never wipes the labels
        cal.write_tsv(self.out, names, rows + rows[-1:])  # a duplicated row
        self.assertEqual(_run("--derlem", self.dir, "--cikti", out, "--tdk-etiket", self.out), 2)
        rows[0]["etiket"] = "belki"
        cal.write_tsv(self.out, names, rows)
        self.assertEqual(_run("--derlem", self.dir, "--cikti", out, "--tdk-etiket", self.out), 2)


class KarsiDerlem(unittest.TestCase):
    """Step 9: the prompts and the counter corpus manifest."""

    def test_prompt_files(self):
        for reg in ("teknik", "commit", "akademik", "haber", "blog", "hukuk", "ui"):
            path = os.path.join(cal.PROMPTS, reg + ".txt")
            with io.open(path, encoding="utf-8") as fh:
                rows = [line.rstrip("\n").split("\t") for line in fh]
            self.assertEqual([r[0] for r in rows], ["%s-%02d" % (reg, i) for i in range(1, 51)])
            self.assertTrue(all(len(r) == 2 and len(r[1]) > 40 for r in rows), reg)
            self.assertEqual(len(set(r[1] for r in rows)), 50, reg)
            self.assertEqual(cal.prompt_ids(reg), set(r[0] for r in rows))

    def test_counter_manifest(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        src = os.path.join(FIX, "ai-metin-blog.md")
        shutil.copy(src, os.path.join(d, "a.md"))
        head = "\t".join(cal.COUNTER_COLUMNS) + "\n"

        def manifest(prompt, date="2026-11-02"):
            with io.open(os.path.join(d, "manifest.tsv"), "w", encoding="utf-8") as fh:
                fh.write(head + "\t".join(["a.md", "teknik", "tr", "model-x-2026", date, prompt,
                                           _sha(src)]) + "\n")
        manifest("teknik-07")  # a model answer is written after the cutoff
        self.assertEqual(cal.read_manifest(d, karsi=True)[0]["prompt"], "teknik-07")
        with self.assertRaises(ValueError):
            cal.read_manifest(d)  # not a human corpus: no source or license
        for bad in (("teknik-51",), ("commit-07",), ("teknik-07", "2026-13-01")):
            manifest(*bad)
            with self.assertRaises(ValueError, msg=bad):
                cal.read_manifest(d, karsi=True)
        # the same answer from two models is two observations; twice from one model is an error
        shutil.copy(src, os.path.join(d, "b.md"))
        for model, ok in (("model-y", True), ("model-x-2026", False)):
            with io.open(os.path.join(d, "manifest.tsv"), "w", encoding="utf-8") as fh:
                fh.write(head + "".join("\t".join([f, "teknik", "tr", m, "2026-11-02", "teknik-07",
                                                    _sha(src)]) + "\n"
                                        for f, m in (("a.md", "model-x-2026"), ("b.md", model))))
            if ok:
                self.assertEqual(len(cal.read_manifest(d, karsi=True)), 2)
            else:
                with self.assertRaises(ValueError):
                    cal.read_manifest(d, karsi=True)


class KorDegerlendirme(unittest.TestCase):
    """Step 10: the blind package hides rule and source; the result counts votes and alpha."""

    def test_alpha_hand_computed(self):
        # units (1,1) (1,1) (0,0) (1,0) (0,0); the last unit has one value and does not count.
        # coincidences o11 = 4, o00 = 4, o01 = o10 = 1; n1 = n0 = 5, n = 10
        # alpha = 1 - (n - 1) * (o01 + o10) / (n0 * n1 + n1 * n0) = 1 - 9 * 2 / 50 = 0.64
        units = [[1, 1], [1, 1], [0, 0], [1, 0], [0, 0], [1, None]]
        self.assertAlmostEqual(cal.alpha_nominal(units), 0.64)
        self.assertAlmostEqual(cal.alpha_nominal([[1, 1, 1], [0, 0, 0]]), 1.0)
        self.assertIsNone(cal.alpha_nominal([[1, 1], [1, 1]]))  # one value everywhere

    def test_wilson(self):
        # p = 0.8, z = 1.96: (0.8 + 0.19208 -+ 1.96 * sqrt(0.016 + 0.009604)) / 1.38416
        self.assertEqual(cal.wilson(8, 10), [0.4902, 0.9433])
        self.assertIsNone(cal.wilson(0, 0))

    def test_auc_hand_computed(self):
        # pairs (model, human): 3>1, 3>2, 2>1, 2=2 counts half; 3.5 of 4
        self.assertEqual(cal.auc([3, 2], [1, 2]), 0.875)
        self.assertEqual(cal.auc([0, 0], [0, 0, 0]), 0.5)
        self.assertEqual(cal.auc([0], [5]), 0.0)
        self.assertIsNone(cal.auc([], [1]))

    def test_package_same_text_two_models_once(self):
        src = os.path.join(FIX, "ai-metin-blog.md")
        with io.open(src, encoding="utf-8") as fh:
            text = fh.read()
        row = {"text": text, "register": "teknik", "sha256": _sha(src)}
        rows = [dict(row, path="a.md", model="m1"), dict(row, path="b.md", model="m2")]
        rules = sorted(r for r, n in cal.raw_counts(text, "teknik").items()
                       if n and engine.rule_by_id(r).layer == "ai-iz")
        package, key = cal.blind_package([("model", rows)], rules, 50)
        ids = [r["ornek"] for r in package]
        self.assertTrue(ids)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(r["path"] for r in key), {"a.md"})

    def test_package_hides_rule_and_source(self):
        hum, karsi = tempfile.mkdtemp(), tempfile.mkdtemp()
        for d in (hum, karsi):
            self.addCleanup(shutil.rmtree, d)
        src = os.path.join(FIX, "ai-metin-blog.md")
        shutil.copy(src, os.path.join(karsi, "a.md"))
        with io.open(os.path.join(karsi, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write("\t".join(cal.COUNTER_COLUMNS) + "\n" + "\t".join(
                ["a.md", "teknik", "tr", "model-x", "2026-11-02", "teknik-01", _sha(src)]) + "\n")
        h = os.path.join(FIX, "insan", "teknik.md")
        shutil.copy(h, os.path.join(hum, "t.md"))
        with io.open(os.path.join(hum, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write(HEAD + _row("t.md", "teknik", _sha(h)))
        rows = cal.read_manifest(karsi, karsi=True)
        raw = cal.raw_counts(rows[0]["text"], "teknik")
        rules = sorted(r for r, n in raw.items() if n and engine.rule_by_id(r).layer == "ai-iz")[:2]
        self.assertTrue(rules)
        out = os.path.join(hum, "kor")
        self.assertEqual(_run("--derlem", hum, "--karsi", karsi, "--kural", ",".join(rules),
                              "--adet", "2", "--kor-paket", out), 0)
        names, package = _tsv(os.path.join(out, "paket", "paket.tsv"))
        self.assertEqual(names, ["ornek", "metin", "etiket"])
        _, key = _tsv(os.path.join(out, "anahtar", "anahtar.tsv"))
        self.assertEqual(os.listdir(os.path.join(out, "paket")), ["paket.tsv"])
        self.assertEqual(sorted(r["ornek"] for r in package), sorted(r["ornek"] for r in key))
        self.assertEqual([r["ornek"] for r in package], sorted(r["ornek"] for r in package))
        per = collections.Counter((r["kural"], r["kaynak"]) for r in key)
        self.assertLessEqual(max(per.values()), 2)
        self.assertTrue(any(k == "model" for _, k in per))
        with io.open(os.path.join(out, "paket", "paket.tsv"), encoding="utf-8") as fh:
            body = fh.read()
        for word in rules + ["insan", "model", "a.md", "t.md"]:
            self.assertNotIn(word, body)
        self.assertEqual(_run("--derlem", hum, "--kural", rules[0], "--kor-paket",
                              os.path.join(ROOT, "docs", "kor-test")), 2)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "docs", "kor-test")))
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cal.main(["--derlem", hum, "--kural", "YOK-99", "--kor-paket",
                                       os.path.join(hum, "kor-yok")]), 2)
        self.assertIn("unknown rule", err.getvalue())
        # a linked folder inside the corpus must not carry the text out
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside)
        linked = os.path.join(hum, "kor2")
        os.makedirs(linked)
        for name in ("paket", "anahtar"):
            os.symlink(outside, os.path.join(linked, name))
        self.assertEqual(_run("--derlem", hum, "--kural", rules[0], "--kor-paket", linked), 2)
        self.assertEqual(os.listdir(outside), [])

    def test_result(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        key = os.path.join(d, "anahtar.tsv")
        cal.write_tsv(key, ("ornek", "kural", "kaynak"), [
            {"ornek": "a", "kural": "R1", "kaynak": "insan"},
            {"ornek": "b", "kural": "R1", "kaynak": "model"},
            {"ornek": "c", "kural": "R1", "kaynak": "insan"},
            {"ornek": "d", "kural": "R2", "kaynak": "model"},
            {"ornek": "e", "kural": "R2", "kaynak": "insan"}])
        votes = {"A": {"a": "1", "b": "1", "c": "0", "d": "1", "e": "1"},
                 "B": {"a": "1", "b": "0", "c": "0", "d": "", "e": "1"}}
        paths = []
        for who, v in sorted(votes.items()):
            paths.append(os.path.join(d, who + ".tsv"))
            cal.write_tsv(paths[-1], ("ornek", "metin", "etiket"),
                          [{"ornek": o, "etiket": e} for o, e in sorted(v.items())])
        res = cal.blind_result(key, paths)
        # R1: a confirmed, b a tie (left open), c rejected
        # R2: d has one vote (left open, one reviewer never decides alone), e confirmed
        r1, r2 = res["kurallar"]["R1"], res["kurallar"]["R2"]
        self.assertEqual((r1["confirmed"], r1["rejected"], r1["open"]), (1, 1, 1))
        self.assertEqual(r1["precision"], 0.5)
        self.assertEqual((r2["confirmed"], r2["open"], r2["precision"]), (1, 1, 1.0))
        # pairable units a (1,1), b (1,0), c (0,0), e (1,1): o11 = 4, o00 = 2, o10 = o01 = 1;
        # n1 = 5, n0 = 3, n = 8; alpha = 1 - 7 * 2 / (5 * 3 * 2) = 1 - 14 / 30 = 0.5333
        self.assertEqual(res["alpha"], 0.5333)
        self.assertEqual(_run("--kor-sonuc", key, "--etiket", paths[0]), 2)
        cal.write_tsv(paths[1], ("ornek", "etiket"), [{"ornek": "a", "etiket": "1"},
                                                      {"ornek": "a", "etiket": "0"}])
        self.assertEqual(_run("--kor-sonuc", key, "--etiket", paths[0], "--etiket", paths[1]), 2)
        cal.write_tsv(paths[1], ("ornek", "etiket"), [{"ornek": "z", "etiket": "1"}])
        self.assertEqual(_run("--kor-sonuc", key, "--etiket", paths[0], "--etiket", paths[1]), 2)


# written for this test: a docs paragraph that keeps a chatbot reply line (EAI-09, a warning)
CHAT = ("Run the installer and pick a folder for the data files. I hope this helps! "
        "The service starts on port 8080 after that.\n")


class Ingilizce(unittest.TestCase):
    """lang en: the English engine measures the corpus, split by native yes and no."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        rows = HEAD
        for i, name in enumerate(("docs-1", "docs-2", "docs-3", "commit-1")):
            src = os.path.join(ROOT, "tests_en", "fixtures", "human", name + ".md")
            shutil.copy(src, os.path.join(self.dir, name + ".md"))
            rows += self.row(name + ".md", name.split("-")[0], _sha(src), "yes" if i % 2 else "no")
        with io.open(os.path.join(self.dir, "c.md"), "w", encoding="utf-8") as fh:
            fh.write(CHAT)
        rows += self.row("c.md", "docs", _sha(os.path.join(self.dir, "c.md")), "no")
        self.good = rows
        self.write(rows)

    @staticmethod
    def row(path, reg, sha, native, lang="en"):
        return "\t".join([path, reg, lang, "test", "CC0", "2021-05-01", sha, native]) + "\n"

    def write(self, manifest):
        with io.open(os.path.join(self.dir, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write(manifest)

    def test_english_engine_and_native_split(self):
        _, en, _ = cal._en()
        out = os.path.join(self.dir, "out.json")
        self.assertEqual(_run("--derlem", self.dir, "--cikti", out), 0)
        with io.open(out, encoding="utf-8") as fh:
            body = fh.read()
        d = json.loads(body)
        self.assertEqual(d["lang"], "en")
        self.assertEqual(d["yontu_english"], cal._en()[0].__version__)
        self.assertEqual(set(d["kurallar"]), set(r.id for r in en.all_rules()))
        prt = cal.part(_sha(os.path.join(self.dir, "c.md")))
        cell = d["kurallar"]["EAI-09"]["registers"]["docs"][prt]
        ctx = cal._context(CHAT, "docs", "en")[1]
        self.assertEqual(len(en._run_rule(en.rule_by_id("EAI-09"), ctx)), 1)
        self.assertGreaterEqual(cell["raw"], 1)
        self.assertGreaterEqual(cell["published"], 1)  # EAI-09 is a warning in lint()
        self.assertGreaterEqual(cell["native"]["no"]["published"], 1)
        for reg, parts in d["corpus"].items():
            for p, c in parts.items():
                self.assertEqual(sum(g["texts"] for g in c["native"].values()), c["texts"])
                self.assertEqual(sum(g["words"] for g in c["native"].values()), c["words"])
        self.assertNotIn("I hope this helps", body)

    def test_separation_and_limit(self):
        karsi = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, karsi)
        with io.open(os.path.join(karsi, "a.md"), "w", encoding="utf-8") as fh:
            fh.write(CHAT)
        with io.open(os.path.join(karsi, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write("\t".join(cal.COUNTER_COLUMNS) + "\n" + "\t".join(
                ["a.md", "docs", "en", "model-x", "2026-11-02", "docs-01",
                 _sha(os.path.join(karsi, "a.md"))]) + "\n")
        out = os.path.join(self.dir, "out.json")
        self.assertEqual(_run("--derlem", self.dir, "--karsi", karsi, "--cikti", out), 0)
        with io.open(out, encoding="utf-8") as fh:
            d = json.load(fh)
        prt = cal.part(_sha(os.path.join(self.dir, "c.md")))
        sep = d["kurallar"]["EAI-09"]["ayrisma"]["docs"][prt]
        self.assertTrue(set(sep["native"]) <= {"yes", "no"} and "no" in sep["native"])
        res = cal.measure(cal.read_manifest(self.dir))
        self.assertIn(("EAI-09", "docs native=no"), [(r, g) for r, g, _ in cal.over_limit(res, prt, 0.5)])
        # a tr counter corpus does not go with an en human corpus
        tr = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tr)
        shutil.copy(os.path.join(karsi, "a.md"), os.path.join(tr, "a.md"))
        with io.open(os.path.join(tr, "manifest.tsv"), "w", encoding="utf-8") as fh:
            fh.write("\t".join(cal.COUNTER_COLUMNS) + "\n" + "\t".join(
                ["a.md", "teknik", "tr", "model-x", "2026-11-02", "teknik-01",
                 _sha(os.path.join(tr, "a.md"))]) + "\n")
        self.assertEqual(_run("--derlem", self.dir, "--karsi", tr, "--cikti", out), 2)

    def test_refusals(self):
        first = self.good.split("\n")[1].split("\t")
        for why, native in (("empty native", ""), ("bad native", "maybe")):
            self.write(HEAD + self.row(first[0], first[1], first[6], native))
            with self.assertRaises(ValueError, msg=why):
                cal.read_manifest(self.dir)
        self.write(self.good + _row("x.md", "teknik", "0" * 64))
        with self.assertRaises(ValueError, msg="mixed"):
            cal.read_manifest(self.dir)
        self.write(HEAD + self.row(first[0], "teknik", first[6], "yes"))
        with self.assertRaises(ValueError, msg="tr register in en"):
            cal.read_manifest(self.dir)
        self.write(HEAD + self.row(first[0], first[1], first[6], "yes", lang="de"))
        with self.assertRaises(ValueError, msg="unknown lang"):
            cal.read_manifest(self.dir)
        self.write(self.good)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(cal.main(["--derlem", self.dir, "--tdk-ornek",
                                       os.path.join(self.dir, "t.tsv")]), 2)
        self.assertIn("tr only", err.getvalue())
        self.assertFalse(os.path.exists(os.path.join(self.dir, "t.tsv")))

    def test_sayim_and_blind_package(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cal.main(["--derlem", self.dir, "--sayim"]), 0)
        self.assertIn("native=no", out.getvalue())
        self.assertEqual(_run("--derlem", self.dir, "--kural", "EAI-09", "--adet", "2",
                              "--kor-paket", os.path.join(self.dir, "kor")), 0)
        _, key = _tsv(os.path.join(self.dir, "kor", "anahtar", "anahtar.tsv"))
        self.assertEqual([(r["kural"], r["path"]) for r in key], [("EAI-09", "c.md")])

    def test_prompt_files(self):
        for reg in ("docs", "commit", "blog"):
            with io.open(os.path.join(cal.PROMPTS, "en", reg + ".txt"), encoding="utf-8") as fh:
                rows = [line.rstrip("\n").split("\t") for line in fh]
            self.assertEqual([r[0] for r in rows], ["%s-%02d" % (reg, i) for i in range(1, 51)])
            self.assertTrue(all(len(r) == 2 and len(r[1]) > 40 for r in rows), reg)
            self.assertEqual(len(set(r[1] for r in rows)), 50, reg)
            self.assertEqual(cal.prompt_ids(reg, "en"), set(r[0] for r in rows))
        self.assertEqual(cal.prompt_ids("docs"), set())  # docs is an English register only


class AgYok(unittest.TestCase):
    """The runtime package stays offline; only scripts/ may ever use the network."""

    def test_runtime_imports_no_network(self):
        banned = ("urllib", "http", "socket")
        # yontu mcp --http listens for requests; it opens no outgoing connection
        allowed = {"mcp_http.py": ("http.server", "urllib.parse")}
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
                    if name in allowed.get(os.path.basename(path), ()):
                        continue
                    self.assertNotIn(name.split(".")[0], banned,
                                     "%s imports %s" % (os.path.basename(path), name))


if __name__ == "__main__":
    unittest.main()
