"""English rule data: schema, ceilings and each rule's own examples."""
import datetime
import io
import json
import os
import re
import unittest

from ortak_en import EN, PKG
from yontu_english import engine, profiles_en

LAYERS = {"ai", "style", "density"}
EVIDENCE = {"hipotez", "hakem"}  # veri only with measured_in (plan 05)
PREFIX = {"ai": "EAI", "style": "EST", "density": "EDN"}
NEVER = ("fix", "fixable", "map", "skip_names")
ERA = re.compile(r"^\d{4}(-\d{4}|\+)$")
REQUIRED = ("id", "layer", "kind", "level", "evidence", "message", "source",
            "model_era", "first_seen", "last_verified", "fp_risk", "examples")
# rules whose registers list leaves out neutral on purpose
NO_NEUTRAL = {"EST-05", "EAI-12", "EAI-13", "EAI-14", "EAI-15", "EAI-16", "EAI-17", "EAI-18"}


def _files():
    paths = [os.path.join(PKG, "data", name) for name in engine.RULE_FILES]
    for path in paths:
        if not os.path.isfile(path):
            raise AssertionError("rule data file is missing: %s" % path)
    return paths


def load_raw():
    out = []
    for path in _files():
        with io.open(path, encoding="utf-8") as fh:
            out += json.load(fh)["rules"]
    return out


def ids(res):
    return [f["id"] for f in res["findings"]]


def example_register(d):
    return d.get("test_register") or (d.get("registers") or ["neutral"])[0]


class Sema(unittest.TestCase):
    def setUp(self):
        self.raw = load_raw()

    def test_count(self):
        self.assertEqual(len(engine.all_rules()), 31)
        by = {}
        for d in self.raw:
            by[d["layer"]] = by.get(d["layer"], 0) + 1
        self.assertEqual(by, {"ai": 19, "style": 7, "density": 5})

    def test_required_fields(self):
        for d in self.raw:
            for key in REQUIRED:
                self.assertIn(key, d, (d.get("id"), key))

    def test_ids(self):
        seen = [d["id"] for d in self.raw]
        self.assertEqual(len(seen), len(set(seen)))
        for d in self.raw:
            self.assertIn(d["layer"], LAYERS, d["id"])
            self.assertRegex(d["id"], r"^%s-\d\d$" % PREFIX[d["layer"]])

    def test_evidence_and_level(self):
        for d in self.raw:
            ev = d["evidence"]
            if ev == "veri":
                self.assertTrue(d.get("measured_in"), d["id"])
            else:
                self.assertIn(ev, EVIDENCE, d["id"])
            self.assertIn(d["level"], ("info", "warning"), d["id"])

    def test_no_fix_and_no_turkish_keys(self):
        for d in self.raw:
            for key in NEVER:
                self.assertNotIn(key, d, d["id"])
            for key in ("pattern", "exclude"):
                self.assertNotIn("%N", d.get(key) or "", d["id"])

    def test_fixes(self):
        """Only density rules carry fixes; each key is a match of the rule and each pair
        passes the fidelity gate."""
        from yontu_english import fidelity_en
        n = 0
        for d in self.raw:
            fixes = d.get("fixes") or {}
            self.assertTrue(set(d.get("fix_clause_start") or ()) <= set(fixes), d["id"])
            if not fixes:
                continue
            self.assertEqual(d["layer"], "density", d["id"])
            rule = engine.rule_by_id(d["id"])
            for key, repl in fixes.items():
                n += 1
                self.assertEqual(key, key.lower(), d["id"])
                self.assertEqual(rule.regex.search(key).group(), key, (d["id"], key))
                old = "The team stopped the job %s the disk was full." % key
                new = "The team stopped the job %s the disk was full." % repl
                self.assertEqual(fidelity_en.compare(old, new)["findings"], [], key)
        self.assertEqual(n, 4)

    def test_source(self):
        for d in self.raw:
            src = d["source"]
            self.assertTrue(src.strip(), d["id"])
            if "wikipedia" in src.lower():
                urls = re.findall(r"https?://\S*wikipedia\.org\S*", src)
                self.assertTrue(urls, d["id"])
                for url in urls:
                    self.assertIn("oldid=", url, d["id"])

    def test_one_wikipedia_revision(self):
        # decision 3(c): every rule cites the same pinned revision
        revs = set()
        for d in self.raw:
            revs.update(re.findall(r"Signs_of_AI_writing&oldid=(\d+)", d["source"]))
        self.assertEqual(len(revs), 1, revs)

    def test_model_era(self):
        for d in self.raw:
            era = d["model_era"]
            if era is None:
                self.assertIn(d["layer"], ("style", "density"), d["id"])
            else:
                self.assertRegex(era, ERA, d["id"])
                if "-" in era:
                    a, b = map(int, era.split("-"))
                    self.assertLessEqual(a, b, d["id"])

    def test_dates(self):
        for d in self.raw:
            seen = datetime.date(*map(int, d["first_seen"].split("-")))
            checked = datetime.date(*map(int, d["last_verified"].split("-")))
            self.assertRegex(d["first_seen"], r"^\d{4}-\d\d-\d\d$", d["id"])
            self.assertRegex(d["last_verified"], r"^\d{4}-\d\d-\d\d$", d["id"])
            self.assertGreaterEqual(checked, seen, d["id"])

    def test_fp_risk(self):
        for d in self.raw:
            self.assertIn(d["fp_risk"], ("low", "medium", "high"), d["id"])

    def test_registers(self):
        known = set(profiles_en.registers())
        for d in self.raw:
            regs = d.get("registers")
            for reg in (regs or []) + d.get("registers_off", []):
                self.assertIn(reg, known, d["id"])
            if d["id"] not in NO_NEUTRAL:
                self.assertTrue(not regs or "neutral" in regs, d["id"])
                self.assertNotIn("neutral", d.get("registers_off", []), d["id"])
        for rid in NO_NEUTRAL:
            self.assertNotIn("neutral", engine.explain(rid)["registers"], rid)

    def test_builtins_exist(self):
        from yontu_english import ozel_en
        for d in self.raw:
            if d["kind"] == "builtin":
                self.assertTrue(callable(getattr(ozel_en, d["builtin"], None)), d["id"])
            else:
                self.assertIn(d["kind"], ("regex", "count", "density"), d["id"])

    def test_caps(self):
        regs = list(profiles_en.registers()) + [None]
        for r in engine.all_rules():
            for reg in regs:
                lvl = engine.resolve_level(r, reg, {"enable": [r.id]})
                self.assertLessEqual(lvl, 2, (r.id, reg))
                if r.evidence == "hipotez" or r.layer == "density":
                    self.assertLessEqual(lvl, 1, (r.id, reg))

    def test_missing_file_names_its_path(self):
        saved = engine.RULE_FILES
        engine.RULE_FILES = ("nope_en.json",)
        try:
            with self.assertRaises(AssertionError) as cm:
                _files()
            self.assertIn("nope_en.json", str(cm.exception))
        finally:
            engine.RULE_FILES = saved


class Ornekler(unittest.TestCase):
    """Every rule hits its pos examples and leaves its neg examples alone."""

    def test_examples(self):
        bad, n = [], 0
        for d in load_raw():
            ex = d["examples"]
            self.assertTrue(ex.get("pos"), d["id"])
            self.assertTrue(ex.get("neg"), d["id"])
            cfg = {"enable": [d["id"]]}  # no forced level: the rule runs under its own gating
            for kind in ("pos", "neg"):
                for t in ex[kind]:
                    n += 1
                    hit = d["id"] in ids(engine.lint(t, register=example_register(d), config=cfg))
                    if hit != (kind == "pos"):
                        bad.append((d["id"], kind, t[:60]))
        self.assertGreaterEqual(n, 46)
        self.assertEqual(bad, [])


class SourceRecord(unittest.TestCase):
    """references/ai-patterns.md: one row per ai rule, plain prose, silent under its own lint."""

    def test_one_row_per_ai_rule(self):
        with io.open(os.path.join(EN, "references", "ai-patterns.md"), encoding="utf-8") as fh:
            text = fh.read()
        rows = re.findall(r"^\| (EAI-\d\d) \|", text, re.M)
        self.assertEqual(rows, sorted(r.id for r in engine.all_rules() if r.layer == "ai"))
        for r in (r for r in engine.all_rules() if r.layer == "ai"):
            row = re.search(r"^\| %s \|.*$" % r.id, text, re.M).group(0)
            self.assertIn("| %s |" % r.get("evidence"), row)
            self.assertIn("`%s`" % r.get("model_era"), row)
            oldid = re.search(r"oldid=(\d+)", r.get("source") or "")
            if oldid:
                self.assertIn("oldid=%s" % oldid.group(1), text, r.id)
        self.assertNotIn("\u2014", text)
        self.assertEqual([f for f in engine.lint(text, filename="ai-patterns.md")["findings"]
                          if f["level"] != "info"], [])

    def test_guide_backtick_examples_fire_their_rule(self):
        # "(EAI-09): `a`, `b`" in a register guide promises the rule catches a and b in that register;
        # quoted examples are fragments ("serves as", ", causing ...") and are not checked here
        n = 0
        for register in ("docs", "commit", "blog"):
            with io.open(os.path.join(EN, "references", register + ".md"), encoding="utf-8") as fh:
                text = fh.read()
            for rid, spans in re.findall(r"\((E[A-Z]{2}-\d\d)\): ((?:`[^`]+`(?:, )?)+)", text):
                for phrase in re.findall(r"`([^`]+)`", spans):
                    n += 1
                    self.assertIn(rid, ids(engine.lint(phrase, register=register)), (register, phrase))
        self.assertGreaterEqual(n, 2)


class Aileler(unittest.TestCase):
    """Families, not single phrases: sentences written for these tests, none from a tester report
    or from the rule examples, with the phrase moved, inflected or put in a different slot."""

    def fires(self, rid, text, register="neutral"):
        return rid in ids(engine.lint(text, register=register))

    def test_reply_opener_anywhere_a_reply_starts(self):
        for t in ("We moved the job to Friday. Of course! The old cron line is gone.",
                  "1. **Certainly!** The port is 8080.",
                  "* _Of course!_ The port is 8080.",
                  "Sure thing! Here are the three steps for the rollback.",
                  "Great! I'd be happy to walk through the rollback.",
                  "Of course, here's the list of open ports.",
                  "What a sharp question; the port is 8080."):
            self.assertTrue(self.fires("EAI-19", t), t)
        for t in ("Did the patch land? Certainly not before Friday.",
                  "Of course the port is 8080, since the proxy expects it.",
                  "Absolutely! Count me in for the hike.",
                  "Got it! See you at noon.",
                  "Absolutely, here is where the old mill stood.",
                  "Of course. Here is the bakery we liked.",
                  "That is a different question."):
            self.assertFalse(self.fires("EAI-19", t), t)

    def test_sign_off_slots(self):
        for t in ("We hope this answers the question about ports.",
                  "Hope this is helpful for the next release.",
                  "Please don't hesitate to get in touch.",
                  "Feel free to ask again if the build fails.",
                  "Anything else I can do for the release notes?",
                  "Glad I could help with the rollback."):
            self.assertTrue(self.fires("EAI-19", t), t)
        for t in ("Feel free to ask Priya about the ports.",
                  "Do not hesitate to stop the deploy if the error rate climbs.",
                  "I hope this weekend is quieter.",
                  "Feel free to reach out with any questions to Omar."):
            self.assertFalse(self.fires("EAI-19", t), t)

    def test_hope_this_helps_without_a_subject_is_eai_19_not_eai_09(self):
        # EAI-09 is a warning and keeps the page's "I hope this helps"; the bare form people
        # also write in mail is info
        found = ids(engine.lint("The script is attached.  Hope this helps!", register="neutral"))
        self.assertIn("EAI-19", found)
        self.assertNotIn("EAI-09", found)
        self.assertEqual(ids(engine.lint("I hope this helps the team.", register="neutral")), ["EAI-09"])
        self.assertFalse(self.fires("EAI-19", "Hope that helps the team a little."))

    def test_vocabulary_counts_every_form(self):
        for t in ("The plan fostered trust and echoes the pivotal goals of last year.",
                  "Furthermore, a seamless setup streamlines the vibrant first week.",
                  "Release notes ship today.  Additionally, the crucial fix is in, and it matters."):
            self.assertTrue(self.fires("EAI-01", t, "blog"), t)
        # a transition inside a sentence or on a wrapped line does not count, and words common
        # in human text (align with, practical, crucial, valuable) count only next to a stronger word
        for t in ("The plan, furthermore, is a pivotal goal.",
                  "The plan was late and\nfurthermore, a pivotal goal.",
                  "Align with the grid. Practical tips matter.",
                  "The crucial and valuable work."):
            self.assertFalse(self.fires("EAI-01", t, "blog"), t)


if __name__ == "__main__":
    unittest.main()
