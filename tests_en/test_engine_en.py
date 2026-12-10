"""engine: the English rule runner, run on tests_en/fixtures/test_rules.json."""
import json
import os
import shutil
import tempfile
import unittest

from ortak_en import FIX, check, read
from yontu import lang_report
from yontu_english import engine

EN_TEXT = "We delve into the details here. The guide explains every step of the setup.\n"
TR_PARA = "Bu bölümde delve into konusunu ayrıntılı biçimde anlatıyoruz ve örnekler veriyoruz.\n"


def ids(res, level=None):
    return [f["id"] for f in res["findings"] if level is None or f["level"] == level]


class _Rules(unittest.TestCase):
    def setUp(self):
        self._saved = engine._rules_cache
        engine._rules_cache = engine.load_rules(os.path.join(FIX, "test_rules.json"))

    def tearDown(self):
        engine._rules_cache = self._saved


class Tavanlar(_Rules):
    def test_caps_match_the_policy(self):
        policy = json.loads(read("contracts", "policy.json"))["en"]
        self.assertEqual(sorted(policy["layers"]), sorted(engine.LAYERS))
        for ev, ev_cap in policy["evidence"].items():
            for layer, layer_cap in policy["layers"].items():
                rule = engine.Rule({"id": "X", "layer": layer, "evidence": ev, "level": "error"})
                want = min(engine.LEVELS[ev_cap], engine.LEVELS[layer_cap])
                self.assertEqual(engine._cap(rule), want, (ev, layer))
                self.assertEqual(engine.resolve_level(rule, None, {}), want, (ev, layer))
                self.assertLess(want, engine.LEVELS["error"])

    def test_registers_gate_a_rule(self):
        rule = engine.Rule({"id": "X", "layer": "ai", "evidence": "hakem", "level": "warning",
                            "registers": ["docs"], "registers_off": ["commit"]})
        self.assertEqual(engine.resolve_level(rule, "docs", {}), 2)
        self.assertEqual(engine.resolve_level(rule, "blog", {}), 0)
        rule.d["registers"] = None
        self.assertEqual(engine.resolve_level(rule, "commit", {}), 0)


class Calistirma(_Rules):
    def test_finding_matches_the_detail_form(self):
        res = engine.lint(EN_TEXT, register="docs")
        self.assertEqual(ids(res, "warning"), ["ETEST-01"])
        finding = check.load("finding.schema.json")
        form = {"$ref": "#/$defs/detail", "$defs": finding["$defs"]}
        for f in res["findings"]:
            self.assertEqual(check.validate(f, form), [], f["id"])
            self.assertIsNone(f["fix"])
        f = res["findings"][0]
        self.assertEqual((f["line"], f["col"], f["match"]), (1, 4, "delve into"))

    def test_density_counts_against_the_threshold(self):
        one = "We do it in order to learn. The guide explains every step of the setup.\n"
        self.assertEqual(ids(engine.lint(one)), [])
        two = one + "We read it in order to see what the code does in practice.\n"
        res = engine.lint(two)
        self.assertEqual(ids(res, "info"), ["ETEST-02"])
        # a density finding names every word that counted, not just the first
        self.assertIn("(2 times, threshold 2: in order to)", res["findings"][0]["message"])

    def test_quoted_phrase_is_ignored(self):
        self.assertEqual(ids(engine.lint('The word "delve into" is on the list of things we check.\n')), [])
        # single quotes too, with an apostrophe inside them
        self.assertEqual(ids(engine.lint("The word 'delve into' isn't on the list we check.\n")), [])
        # an elision ('90s, 'em) does not open a quotation that a later plural possessive closes
        for text in ("Back in the '90s things differed. Nobody knows the players' names.",
                     "Tell 'em the truth. The teams' scores were low."):
            self.assertFalse(any(q.search(text) for q in engine._QUOTES), text)

    def test_crlf_offsets_are_in_the_original(self):
        text = "The guide explains every step.\r\nWe delve into the details here today.\r\n"
        f = engine.lint(text)["findings"][0]
        self.assertEqual(text[f["start"]:f["end"]], "delve into")
        self.assertEqual(f["line"], 2)

    def test_code_is_masked(self):
        self.assertEqual(ids(engine.lint("Run `delve into` with the flag set to on today.\n")), [])

    def test_unknown_kind_is_an_error(self):
        with self.assertRaises(ValueError):
            engine._run_rule(engine.Rule({"id": "X", "layer": "ai", "kind": "map"}), None)


class Yonergeler(_Rules):
    def test_english_directive_hides_the_finding(self):
        self.assertEqual(ids(engine.lint("<!-- yontu-english-disable -->\n" + EN_TEXT)), [])
        self.assertEqual(ids(engine.lint("<!-- yontu-english-disable ETEST-01 -->\n" + EN_TEXT)), [])
        self.assertEqual(ids(engine.lint("<!-- yontu-english-disable ETEST-02 -->\n" + EN_TEXT)), ["ETEST-01"])
        self.assertEqual(ids(engine.lint("<!-- yontu-english-disable-next-line -->\n" + EN_TEXT)), [])
        text = "<!-- yontu-english-disable -->\n<!-- yontu-english-enable -->\n" + EN_TEXT
        self.assertEqual(ids(engine.lint(text)), ["ETEST-01"])

    def test_turkish_directive_is_not_read(self):
        self.assertEqual(ids(engine.lint("<!-- yontu-disable -->\n" + EN_TEXT)), ["ETEST-01"])
        self.assertEqual(ids(engine.lint("<!-- yontu-disable-next-line -->\n" + EN_TEXT)), ["ETEST-01"])

    def test_directive_in_code_is_an_example(self):
        text = "`<!-- yontu-english-disable -->` hides findings.\n\n" + EN_TEXT
        self.assertEqual(ids(engine.lint(text)), ["ETEST-01"])


class Ayar(_Rules):
    def test_unknown_rule_id_is_rejected(self):
        with self.assertRaises(ValueError):
            engine.check_config({"rules": {"NOPE-01": "off"}})
        with self.assertRaises(ValueError):
            engine.check_config({"rules": {"ETEST-01": "loud"}})
        with self.assertRaises(ValueError):
            engine.check_config({"enable": ["NOPE-01"]})
        engine.check_config({"rules": {"ETEST-01": "off", "layer:density": "info", "family:filler": "on"}})

    def test_enable_all_turns_on_every_rule(self):
        engine.check_config({"enable": ["all"]})
        rule = engine.Rule({"id": "X", "layer": "ai", "evidence": "hakem", "level": "warning",
                            "default": "off", "registers": ["docs"]})
        self.assertEqual(engine.resolve_level(rule, "docs", {}), 0)
        self.assertEqual(engine.resolve_level(rule, "docs", {"enable": ["all"]}), 2)
        # a register-bound rule stays off outside its register
        self.assertEqual(engine.resolve_level(rule, "blog", {"enable": ["all"]}), 0)

    def test_config_turns_a_rule_off_or_down(self):
        self.assertEqual(ids(engine.lint(EN_TEXT, config={"rules": {"ETEST-01": "off"}})), [])
        self.assertEqual(ids(engine.lint(EN_TEXT, config={"rules": {"layer:ai": "info"}}), "info"),
                         ["ETEST-01"])

    def test_load_config_reads_the_english_file_only(self):
        tmp = tempfile.mkdtemp()
        try:
            sub = os.path.join(tmp, "a", "b")
            os.makedirs(sub)
            with open(os.path.join(tmp, ".yontu.json"), "w") as fh:
                json.dump({"rules": {"KS-01": "off"}}, fh)
            self.assertEqual(engine.load_config(start_dir=sub), {})
            with open(os.path.join(tmp, "a", engine.CONFIG_NAME), "w") as fh:
                json.dump({"enable": "ETEST-01, ETEST-02"}, fh)
            self.assertEqual(engine.load_config(start_dir=sub), {"enable": ["ETEST-01", "ETEST-02"]})
        finally:
            shutil.rmtree(tmp)


class Birimler(_Rules):
    """The unit filter reads the language of each sentence from yontu.lang_report."""

    def test_turkish_paragraph_in_english_document(self):
        res = engine.lint(EN_TEXT + "\n" + TR_PARA)
        self.assertEqual(ids(res), ["ETEST-01"])
        self.assertEqual(res["findings"][0]["line"], 1)

    def test_all_turkish_text_has_no_findings(self):
        text = TR_PARA + "\nBunu in order to ve in order to gibi kalıplarla anlatmıyoruz, açıkça yazıyoruz.\n"
        self.assertEqual(ids(engine.lint(text)), [])

    def test_mixed_sentence_gets_no_english_findings(self):
        # a MIXED sentence belongs to yontu, which keeps its Turkish findings (plan 07 step 3)
        mixed = "We delve into the logs and it is fine; herşey yolunda.\n"
        self.assertEqual([u["lang"] for u in lang_report(mixed)["spans"]], ["mixed"])
        self.assertEqual(ids(engine.lint(EN_TEXT + "\n" + mixed)), ["ETEST-01"])

    def test_line_without_evidence_is_unknown_not_turkish(self):
        # yontu.lang_report labels "- Delve into: good" tr with confidence 0 and no Turkish evidence
        res = engine.lint("- Delve into: good\n- Trust: fair\n", register="docs")
        self.assertEqual(ids(res, "info"), ["ETEST-01"])

    def test_short_unclear_line_is_info(self):
        self.assertEqual(ids(engine.lint(EN_TEXT, register="docs"), "warning"), ["ETEST-01"])
        self.assertEqual(ids(engine.lint("Delve into it.\n", register="docs"), "info"), ["ETEST-01"])



class GercekKurallar(unittest.TestCase):
    """The shipped rules on Turkish, mixed and commit text."""

    def test_short_turkish_sentences_have_no_findings(self):
        # short sentences with no language evidence stay Turkish in a Turkish text
        text = ("Eve geldim. Oturdum. Tamam. Peki. Evet. Gel. Kalemi yonttum. Doyurmuyor. Bkz. Evet…\n"
                "Diyebilir miyim onu? Sonra kapıyı açtım ve uzun süre bahçeye baktım, çünkü yağmur yağıyordu.\n")
        self.assertEqual(ids(engine.lint(text)), [])
        checklist = "Kurulum adımları aşağıda sıralanmıştır ve hepsi tamamlandı.\n\n- ✅ Kurulum\n- ✅ Yapılandırma\n- ✅ Test\n"
        self.assertEqual(ids(engine.lint(checklist, register="docs")), [])

    def test_pronoun_i_alone_does_not_make_a_sentence_turkish(self):
        # yontu counts "I" as Turkish; a sentence with no other evidence must still be read
        self.assertIn("EAI-19", ids(engine.lint("I hope these tips help.\n")))
        self.assertIn("EAI-19", ids(engine.lint("The install is done. I hope these tips help. Run the tests.\n")))
        self.assertEqual(ids(engine.lint("Ben de geldim. Kapıyı açtım ve bahçeye baktım.\n")), [])
        # two "I"s and English evidence: an English sentence, so its finding keeps its level
        res = engine.lint("I checked and I found the stale lock. I hope this helps!\n", register="docs")
        self.assertEqual([(f["id"], f["level"]) for f in res["findings"]], [("EAI-09", "warning")])
        self.assertIn("EAI-17", ids(engine.lint("Every time I fixed the gate I found another loose hinge. "
                                                "Nothing prepared me for the rust.\n", register="blog")))
        # the -I of a compiler flag is no pronoun
        self.assertEqual(engine._PRONOUN_I.findall('export CPPFLAGS="-I$(brew --prefix)/include -I/usr/include"'), [])

    def test_turkish_line_is_not_a_paragraph_break(self):
        en, tr = "The tests pass and the build is green on every platform.\n", "Bu satır Türkçe ve paragrafın ortasında duruyor, açıkçası.\n"
        tail = "Overall, the change is safe to merge.\n"
        self.assertNotIn("EAI-11", ids(engine.lint(en + tr + tail, register="docs")))
        self.assertIn("EAI-11", ids(engine.lint(en + "\n" + tr + "\n" + tail, register="docs")))

    def test_commit_lints_only_what_git_keeps(self):
        msg = ("Fix the parser\n\n# Please enter the commit message for your changes.\n"
               "# ------------------------ >8 ------------------------\n"
               "diff --git a/README.md b/README.md\n"
               "+It is important to note that the tool is a testament to care.\n"
               "+As of my last knowledge update, I hope this helps.\n")
        res = engine.lint(msg, filename="/repo/.git/COMMIT_EDITMSG")
        self.assertEqual(res["register"], "commit")
        self.assertEqual(ids(res), [])
        self.assertIn("EAI-09", ids(engine.lint(msg.replace("# -", "-"), register="commit")))


if __name__ == "__main__":
    unittest.main()
