"""fidelity_en: the English compare gate (plan 03 step 6)."""
import unittest

from ortak_en import check
from yontu_english import fidelity_en


def ids(old, new):
    return [(f["id"], f["level"]) for f in fidelity_en.compare(old, new)["findings"]]


def number_findings(old, new):
    return [f for f in fidelity_en.compare(old, new)["findings"] if f["id"] in ("SD-01", "SD-06")]


class Sadakat(unittest.TestCase):
    def test_removed_negation_is_an_error(self):
        res = fidelity_en.compare("We will not ship the beta.", "We will ship the beta.")
        self.assertIn(("SD-07", "error"), ids("We will not ship the beta.", "We will ship the beta."))
        self.assertEqual(res["errors"], 1)

    def test_number_word_change_is_a_warning_only(self):
        found = ids("We run five services.", "We run six services.")
        self.assertIn(("SD-06", "warning"), found)
        self.assertNotIn("SD-01", [i for i, _ in found])
        self.assertIn("five", fidelity_en.compare("We run five services.", "We run six services.")
                      ["findings"][0]["message"])

    def test_pronoun_one_is_not_a_number(self):
        self.assertEqual(number_findings("No one came.", "Nobody came."), [])
        self.assertEqual(number_findings("One of the tests failed.", "Some of the tests failed."), [])
        self.assertEqual(number_findings("He took the one on the left.", "He took the left one."), [])
        # a counted "one" still warns
        self.assertTrue(number_findings("We run one service.", "We run two services."))

    def test_number_words_and_digits_match(self):
        for old, new in (("We run five services.", "We run 5 services."),
                         ("Twenty-five users joined.", "25 users joined."),
                         ("Two hundred and ten files changed.", "210 files changed."),
                         ("It costs 2 million dollars.", "It costs 2,000,000 dollars."),
                         ("Half the jobs failed.", "0.5 of the jobs failed.")):
            self.assertEqual(number_findings(old, new), [], old)

    def test_digit_change_is_sd01_and_sd06(self):
        found = ids("We run 5 services.", "We run 6 services.")
        self.assertIn(("SD-01", "error"), found)
        self.assertIn(("SD-06", "warning"), found)

    def test_negation_spellings(self):
        self.assertNotIn("SD-07", [i for i, _ in ids("You can not go.", "You cannot go.")])
        self.assertEqual(ids("You can not go.", "You cannot go."), [])
        self.assertEqual(ids("We will not ship.", "We won't ship."), [])
        self.assertEqual(ids("No one came.", "Nobody came."), [])
        self.assertIn(("SD-07", "error"), ids("It never fails.", "It fails."))

    def test_modality_and_evidence(self):
        self.assertIn("SD-08", [i for i, _ in ids("It may rain today.", "It will rain today.")])
        self.assertIn("SD-09", [i for i, _ in ids("This suggests a cause.", "This proves a cause.")])

    def test_names_title_case_and_sentence_start(self):
        text = "# Release Notes For The Desktop App\n\nOn Monday I moved the build to Acme. In May it ran again."
        self.assertEqual(ids(text, text), [])
        rewritten = text.replace("Release Notes For The Desktop App", "What Changed In The Desktop App")
        self.assertNotIn("SD-05", [i for i, _ in ids(text, rewritten)])
        plain = "Release Notes For The Desktop App\n\nOn Monday I moved the build to Acme."
        self.assertNotIn("SD-05", [i for i, _ in ids(plain, plain.replace("Release Notes", "Changes"))])
        # a new name inside a sentence is still caught
        self.assertIn(("SD-05", "error"), ids("We moved the build.", "We moved the build to Acme."))

    def test_new_url_code_date(self):
        found = ids("See the docs.", "See https://example.com and run `make` on May 5, 2026.")
        for fid in ("SD-02", "SD-03", "SD-04"):
            self.assertIn((fid, "error"), found)

    def test_claim_and_first_person(self):
        self.assertIn("SD-16", [i for i, _ in ids("Shipping is free.", "Shipping is cheap.")])
        self.assertIn("SD-10", [i for i, _ in ids("The tool reads files.", "We read files with the tool.")])

    def test_same_text_is_clean(self):
        text = "The parser reads 3 files and does not cache them. See `parse()` at https://example.com."
        self.assertEqual(fidelity_en.compare(text, text), {"findings": [], "errors": 0, "warnings": 0})

    def test_output_matches_the_compare_schema(self):
        schema = check.load("compare.schema.json")
        for old, new in (("We will not ship five apps.", "We will ship six apps to Acme."), ("a", "a")):
            res = fidelity_en.compare(old, new)
            self.assertEqual(check.validate(res, schema), [])
            self.assertEqual(res["errors"] + res["warnings"], len(res["findings"]))

    def test_lists_are_exported(self):
        for name in ("MONTHS", "NUMBER_WORDS", "SCALES", "NUMBER_WORD_SKIP", "NEG", "MODALITY",
                     "EVIDENCE_LADDER", "FIRST_PERSON", "CAUSE", "UP", "DOWN", "CLAIM_WORDS"):
            self.assertTrue(getattr(fidelity_en, name), name)


if __name__ == "__main__":
    unittest.main()
