"""Mixed Turkish and English text: the linter, the hook gate and ozel's sentence measures
read one sentence decision, engine.lang_units (plan 07 steps 1 and 2)."""
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from ortak import FIX, engine, read
from yontu import hook, ozel, profiller
from yontu import textutil as tu

DIR = os.path.join(FIX, "karisik")
NAMES = sorted(n for n in os.listdir(DIR) if n.endswith(".md"))


def text(name):
    return read("karisik", name)


def ctx_of(t):
    reg, tur, _ = profiller.resolve(None, None, t, None)
    ctx = engine.Context(t, reg, tur, {})
    engine.lang_units(ctx)
    return ctx


def covered(units, langs, pos):
    return any(u["lang"] in langs and u["start"] <= pos < u["end"] for u in units)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())  # no .yontu.json from the repo
        self.addCleanup(shutil.rmtree, self.tmp, True)
        quiet = mock.patch.object(hook, "log")
        quiet.start()
        self.addCleanup(quiet.stop)

    def copy(self, name):
        path = os.path.join(self.tmp, name)
        shutil.copy(os.path.join(DIR, name), path)
        return path


class HookMatchesLint(Base):
    def test_turkish_sentence_next_to_english_is_linted(self):
        # the file-level share used to call this file English: lint_file returned None
        res = engine.lint(text("tr-en-tdk.md"))
        self.assertEqual([(f["id"], f["level"]) for f in res["findings"]], [("BK-01", "error")])
        found = hook.lint_file(self.copy("tr-en-tdk.md"), "error")
        self.assertEqual([(f["id"], f["start"]) for f in found],
                         [(f["id"], f["start"]) for f in res["findings"]])


    def test_finding_between_sentences_is_kept(self):
        # AI-C13 starts on the newline before the first list marker, outside every unit
        t = ("Sürüm notunu hazırladık, ekip değişiklikleri inceledi.\n\n"
             "- **Hız:** iyi\n- **Güven:** iyi\n- **Fiyat:** uygun\n")
        res = engine.lint(t, lang_report=True)
        gap = [f for f in res["findings"] if f["id"] == "AI-C13"]
        self.assertEqual(len(gap), 1)
        self.assertFalse(covered(res["lang_report"]["spans"], ("tr", "mixed", "en", "unknown"),
                                 gap[0]["start"]))
        path = os.path.join(self.tmp, "liste.md")
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(t)
        self.assertEqual([(f["id"], f["start"]) for f in hook.lint_file(path, "info")],
                         [(f["id"], f["start"]) for f in res["findings"]])

    def test_reply_with_a_turkish_sentence_next_to_english_is_linted(self):
        # the Stop hook path: is_turkish used to skip this reply as English
        found = hook.lint_reply(text("tr-en-tdk.md"), self.tmp, "error")
        self.assertEqual([f["id"] for f in found], ["BK-01"])


class OneDecision(Base):
    def test_dropped_findings_are_in_english_units(self):
        seen = []
        orig = engine._turkish_only

        def spy(findings, ctx):
            kept = orig(findings, ctx)
            seen.append(([f for f in findings if f not in kept], engine.lang_units(ctx)["units"]))
            return kept
        # each belirsiz-* line alone is UNKNOWN; joined they read as English, so their
        # YZ-01 and AI-E9 findings drop
        joined = text("belirsiz-tdk.md") + "\n" + text("belirsiz-ai.md")
        with mock.patch.object(engine, "_turkish_only", spy):
            for t in [text(n) for n in NAMES] + [joined]:
                engine.lint(t)
        dropped = 0
        for gone, units in seen:
            for f in gone:
                dropped += 1
                self.assertTrue(covered(units, ("en",), f["start"]), f)
        self.assertGreaterEqual(dropped, 2)

    def test_hook_reports_only_turkish_and_mixed_units(self):
        opened = 0
        for name in NAMES:
            units = engine.lang_report(text(name))["spans"]
            found = hook.lint_file(self.copy(name), "info")
            masked = tu.prose(tu.nfc(text(name)))
            evidence = [u for u in units if hook.opens(masked, u)]
            if evidence:
                self.assertIsNotNone(found, name)
                opened += 1
                for f in found:
                    self.assertFalse(covered(units, ("en", "unknown"), f["start"]), (name, f))
            else:
                self.assertIsNone(found, name)
        self.assertGreaterEqual(opened, 3)

    def test_hook_drops_findings_in_unknown_units(self):
        # the Turkish sentence opens the hook; "Fix the orjinal one." alone in its paragraph
        # is UNKNOWN, so the YZ-01 engine.lint keeps there stays out of the hook
        t = text("tr-en-belirsiz.md")
        res = engine.lint(t, lang_report=True)
        units = res["lang_report"]["spans"]
        self.assertEqual([u["lang"] for u in units], ["tr", "en", "unknown"])
        yz = [f for f in res["findings"] if f["id"] == "YZ-01"]
        self.assertEqual(len(yz), 1)
        self.assertTrue(covered(units, ("unknown",), yz[0]["start"]))
        found = hook.lint_file(self.copy("tr-en-belirsiz.md"), "info")
        self.assertEqual([f["id"] for f in found], ["BK-01"])

    def test_mixed_sentence_is_reported(self):
        # an English sentence holding a Turkish word is MIXED: its findings stay with yontu.
        # The lang check keeps the fixture from drifting to tr or en unnoticed.
        t = text("en-tr-karisik.md")
        res = engine.lint(t, lang_report=True)
        units = res["lang_report"]["spans"]
        self.assertEqual([u["lang"] for u in units], ["en", "mixed"])
        self.assertEqual([f["id"] for f in res["findings"]], ["BK-01"])
        self.assertTrue(covered(units, ("mixed",), res["findings"][0]["start"]))
        found = hook.lint_file(self.copy("en-tr-karisik.md"), "error")
        self.assertEqual([(f["id"], f["start"]) for f in found],
                         [(f["id"], f["start"]) for f in res["findings"]])

    def test_short_line_without_evidence_does_not_open_the_hook(self):
        # documented design: a sentence with no evidence either way is tr in lang_units
        # ("Kodu test ettik."), but the hook needs Turkish evidence to open
        units = engine.lang_report(text("kisa-belirsiz.md"))["spans"]
        self.assertEqual([(u["lang"], u["confidence"]) for u in units], [("tr", 0.0)])
        self.assertIsNone(hook.lint_file(self.copy("kisa-belirsiz.md"), "info"))

    def test_english_turkish_quote_is_reported(self):
        found = hook.lint_file(self.copy("en-tr-alinti.md"), "error")
        self.assertEqual([f["id"] for f in found], ["BK-01"])

    def test_ozel_skips_exactly_the_english_and_unknown_units(self):
        # ozel's stil and yogunluk measures skip English and UNKNOWN sentences
        # (decision 1: UNKNOWN keeps only tdk at full level); every other one is measured
        checked = 0
        for name in NAMES:
            ctx = ctx_of(text(name))
            for u in engine.lang_units(ctx)["units"]:
                ws = ozel._sent_words(ctx, (u["start"], u["end"]))
                if not ws:
                    continue
                checked += 1
                self.assertEqual(ozel._english_unit(ctx, u["start"], ws),
                                 u["lang"] in ("en", "unknown"), (name, u))
        self.assertGreater(checked, 10)

    def test_short_english_sentence_in_turkish_paragraph_is_measured(self):
        # "And the rest." inherits tr from its paragraph; the old word test skipped it
        ctx = ctx_of(text("tr-terimli.md"))
        last = engine.lang_units(ctx)["units"][-1]
        self.assertEqual((ctx.text[last["start"]:last["end"]], last["lang"]), ("And the rest.", "tr"))
        self.assertIn(last["start"], [s for s, _, _ in ozel._prose_sentences(ctx, units=True)])

    def test_unknown_unit_keeps_tdk_and_caps_the_rest(self):
        got, raised = [], 0
        for name in ("belirsiz-tdk.md", "belirsiz-ai.md"):
            t = text(name)
            units = engine.lang_report(t)["spans"]
            self.assertEqual([u["lang"] for u in units], ["unknown"], name)
            capped = engine.lint(t, register="teknik")["findings"]
            with mock.patch.object(engine, "_cap_unknown", lambda findings, ctx: findings):
                raw = engine.lint(t, register="teknik")["findings"]
            self.assertEqual([(f["id"], f["start"]) for f in capped],
                             [(f["id"], f["start"]) for f in raw], name)
            for before, after in zip(raw, capped):
                self.assertTrue(covered(units, ("unknown",), after["start"]), after)
                if before["layer"] == "tdk":
                    self.assertEqual(after["level"], before["level"], after)
                else:
                    self.assertEqual(after["level"], "info", after)
                    raised += before["level"] != "info"
            got.extend((f["id"], f["level"]) for f in capped)
        self.assertIn(("YZ-01", "error"), got)
        self.assertIn(("AI-E9", "info"), got)
        self.assertGreater(raised, 0)  # AI-E9 is a warning in teknik outside UNKNOWN


class Gate(Base):
    def write(self, name, t):
        path = os.path.join(self.tmp, name)
        with io.open(path, "w", encoding="utf-8") as fh:
            fh.write(t)
        return path

    def test_acronym_does_not_open_the_hook(self):
        # tr_lower turns the I of API, CLI or MIT into dotless ı: no Turkish evidence
        for t in ("# Usage\n\nCall the API.\n\n- Added JSON output .\n",
                  "## CLI\n\nInstall via pip.\n\n- New flag , see docs.\n",
                  "# Notes\n\nRepository: example. License: MIT.\n\n- Install profiles: lite, "
                  "standard (plus hooks) , full.\n"):
            self.assertIsNone(hook.lint_reply(t, self.tmp, "info"), t)
            self.assertIsNone(hook.lint_file(self.write("en.md", t), "info"), t)

    def test_turkish_without_turkish_letters_opens(self):
        # no ğ, ı, ş and no _TR_WORDS word: only the verb endings show the language
        for t in ("Projeyi kurduk. Hatalari duzeltiyoruz. Testleri yaziyoruz. "
                  "Raporu hazirliyoruz . Herkes geliyor.\n",
                  "Toplantiya geliyoruz. Sunumu hazirladik. Musteriye gonderdik , "
                  "onay bekliyoruz.\n"):
            self.assertTrue(tu.is_turkish(t), t)
            self.assertEqual([f["id"] for f in hook.lint_reply(t, self.tmp, "error")],
                             ["SP-01"], t)
            self.assertEqual([f["id"] for f in hook.lint_file(self.write("tr.md", t), "error")],
                             ["SP-01"], t)

    def test_acronym_list_is_not_turkish(self):
        t = "- CLI\n- API\n- CI\n- MIT\n- UI\n- IDE\n- SDK\n- JSON\n- HTTP ,\n"
        self.assertIsNone(hook.lint_file(self.write("en.md", t), "info"))

    def test_english_line_without_evidence_stays_out(self):
        # a Turkish sentence opens the hook; the bullet below has no evidence either way, so
        # lang_units calls it tr, but in an English text it is not reported (YZ-02B on standard)
        t = ("# Profiles\n\nOur reviewer wrote: Bu bölümde herşey yolunda.\n\n"
             "- Install profiles: lite (skill only), standard (plus hooks), full (plus MCP server).\n")
        bullet = t.index("- Install")
        self.assertTrue(any(f["start"] >= bullet for f in engine.lint(t)["findings"]))
        found = hook.lint_file(self.write("en.md", t), "info")
        self.assertEqual([f["id"] for f in found], ["BK-01"])

    def test_english_text_lints_only_the_turkish_paragraph(self):
        # a long English file with one Turkish sentence used to cost a full lint plus a second
        # language pass, past the 15 s hook timeout; only the opening paragraphs are linted now
        en = ("The release script stops when the working tree has local changes.\n\n"
              "```sh\nmake release   # tag it\n```\n\n") * 30
        t = ("---\ntitle: Notes\n---\n" + en
             + "<!-- yontu-disable SP-01 -->\n\nBu kısım tamam , ama burası değil .\n\n"
             + "<!-- yontu-enable SP-01 -->\n\n" + en
             + "<!-- yontu-disable-next-line BK-01 -->\nBurada birşey eksik , bakalım.\n\n"
             + "Bu bölümde herşey yolunda , yalnızca tarih eksik.\n\n" + en)
        calls = []
        real = engine.lint

        def spy(arg, **kw):
            calls.append((arg, kw.get("lang_report")))
            return real(arg, **kw)
        with mock.patch.object(engine, "lint", spy):
            found = hook.lint_file(self.write("en.md", t), "error")
        self.assertEqual(len(calls), 1)
        linted, report = calls[0]
        self.assertFalse(report)
        self.assertNotIn("release", linted)
        self.assertLess(len(linted), len(t) // 10)
        full = [(f["id"], f["start"], f["end"], f["line"], f["col"]) for f in real(t)["findings"]
                if f["level"] == "error"]
        self.assertEqual([(f["id"], f["start"], f["end"], f["line"], f["col"]) for f in found], full)
        # the disable block hides the first paragraph, the next-line directive BK-01 only
        self.assertEqual([f["id"] for f in found], ["SP-01", "BK-01", "SP-01"])

    def test_turkish_sentence_still_opens(self):
        t = "## CLI\n\nKurulum için pip yeterli , başka adım yok.\n"
        self.assertEqual([f["id"] for f in hook.lint_file(self.write("tr.md", t), "error")],
                         ["SP-01"])


class FixtureFiles(unittest.TestCase):
    def test_listed_and_lf(self):
        listing = read("README.md")
        self.assertIn("`karisik/`", listing)
        for name in NAMES:
            with io.open(os.path.join(DIR, name), "rb") as fh:
                self.assertNotIn(b"\r", fh.read(), name)


if __name__ == "__main__":
    unittest.main()
