"""English fixtures: the v0.1 budget on human text (plan 05 step 13), AI-style samples,
fidelity pairs, masking and false alarms (plan 03 step 9)."""
import collections
import glob
import io
import os
import unittest

from ortak_en import FIX
from yontu_english import engine, fidelity_en

HUMAN = ["%s-%d.md" % (reg, n) for reg in ("docs", "commit", "blog") for n in (1, 2, 3)]
AI_MIN = 3  # ai findings each AI-style sample must get in its own register


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def register_of(path):
    return os.path.basename(path).split("-", 1)[0]


def budget_problems(findings):
    """The v0.1 budget: no warning or error, and at most one info per rule."""
    out = ["%s %s at line %d" % (f["level"], f["id"], f["line"]) for f in findings if f["level"] != "info"]
    per_rule = collections.Counter(f["id"] for f in findings if f["level"] == "info")
    out += ["%s: %d info" % (rid, n) for rid, n in sorted(per_rule.items()) if n > 1]
    return out


def pairs():
    out = []
    for path in sorted(glob.glob(os.path.join(FIX, "fidelity", "*.txt"))):
        head, rest = read(path).split("\n", 1)
        before = rest.split("=== before\n", 1)[1].split("=== after\n", 1)[0].strip()
        after = rest.split("=== after\n", 1)[1].strip()
        out.append((os.path.basename(path), head.rsplit("·", 1)[1].strip(), before, after))
    return out


class Budget(unittest.TestCase):
    def f(self, rid, level, line=1):
        return {"id": rid, "level": level, "line": line}

    def test_budget_rule(self):
        self.assertEqual(budget_problems([]), [])
        self.assertEqual(budget_problems([self.f("EAI-01", "info"), self.f("EDN-01", "info")]), [])
        self.assertEqual(budget_problems([self.f("EAI-09", "warning", 4)]), ["warning EAI-09 at line 4"])
        self.assertEqual(budget_problems([self.f("EDN-01", "info"), self.f("EDN-01", "info", 3)]),
                         ["EDN-01: 2 info"])

    def test_human_texts_stay_in_budget(self):
        present = [n for n in HUMAN if os.path.isfile(os.path.join(FIX, "human", n))]
        for name in present:
            path = os.path.join(FIX, "human", name)
            res = engine.lint(read(path), register_of(path), filename=path)
            self.assertEqual(budget_problems(res["findings"]), [], name)
        missing = sorted(set(HUMAN) - set(present))
        if missing:
            # the maintainer writes these by hand (fixtures/README.md); an agent may not
            self.skipTest("human texts not written yet: " + ", ".join(missing))


class AiSamples(unittest.TestCase):
    def samples(self):
        paths = sorted(glob.glob(os.path.join(FIX, "ai", "*.md")))
        self.assertEqual(len(paths), 6)
        return paths

    def test_samples_get_ai_findings_in_their_register(self):
        for path in self.samples():
            reg = register_of(path)
            found = engine.lint(read(path), reg)["findings"]
            ai = [f for f in found if f["layer"] == "ai"]
            self.assertGreaterEqual(len(ai), AI_MIN, os.path.basename(path))
            self.assertFalse([f for f in found if f["level"] == "error"], path)
            human = os.path.join(FIX, "human", "%s-1.md" % reg)
            if os.path.isfile(human):
                theirs = [f for f in engine.lint(read(human), reg)["findings"] if f["layer"] == "ai"]
                self.assertGreater(len(ai), len(theirs), path)

    def test_samples_cover_every_register(self):
        self.assertEqual(sorted(set(register_of(p) for p in self.samples())), ["blog", "commit", "docs"])


class Fidelity(unittest.TestCase):
    def test_pairs_have_no_error(self):
        found = pairs()
        self.assertGreaterEqual(len(found), 30)
        for name, reg, before, after in found:
            self.assertIn(reg, ("docs", "commit", "blog"), name)
            res = fidelity_en.compare(before, after)
            self.assertEqual(res["errors"], 0, (name, res["findings"]))

    def test_after_text_is_less_ai(self):
        # the rewrite never adds ai findings
        for name, reg, before, after in pairs():
            n = lambda t: len([f for f in engine.lint(t, reg)["findings"] if f["layer"] == "ai"])
            self.assertLessEqual(n(after), n(before), name)


class Masking(unittest.TestCase):
    def test_no_finding_with_every_rule_on(self):
        text = read(os.path.join(FIX, "masking.md"))
        cfg = {"enable": [r.id for r in engine.all_rules()]}
        for reg in ("docs", "commit", "blog", "neutral"):
            self.assertEqual(engine.lint(text, reg, cfg)["findings"], [], reg)


class FalseAlarms(unittest.TestCase):
    def test_cases(self):
        n = 0
        for line in read(os.path.join(FIX, "false-alarms.txt")).splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            rid, neg, pos = [x.strip().replace("\\n", "\n") for x in line.split("|")]
            self.assertIsNotNone(engine.rule_by_id(rid), rid)
            hits = lambda t: [f for f in engine.lint(t, "blog")["findings"] if f["id"] == rid]
            self.assertEqual(hits(neg), [], (rid, neg))
            self.assertTrue(hits(pos), (rid, pos))
            n += 1
        self.assertGreaterEqual(n, 10)


class Readme(unittest.TestCase):
    def test_readme_names_every_entry(self):
        body = read(os.path.join(FIX, "README.md"))
        names = set(os.listdir(FIX)) | {"human"}
        for name in sorted(names - {"README.md"}):
            self.assertIn("`%s%s`" % (name, "/" if os.path.isdir(os.path.join(FIX, name)) or name == "human"
                                      else ""), body)
        for name in HUMAN:
            self.assertIn("`%s`" % name, body)


if __name__ == "__main__":
    unittest.main()
