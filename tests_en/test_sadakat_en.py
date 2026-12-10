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

    def test_negation_by_prefix_or_degree(self):
        for old, new in (("Carriers who are unable to call can write.", "Carriers who are able to call can write."),
                         ("A fix is unlikely this week.", "A fix is likely this week."),
                         ("It is impossible to undo.", "It is possible to undo."),
                         ("The job rarely restarts.", "The job often restarts.")):
            self.assertIn(("SD-07", "error"), ids(old, new), old)
        for old, new in (("They are unable to call.", "They cannot call."),
                         ("The job rarely restarts.", "The job does not often restart."),
                         ("They are not able to call.", "They are unable to call.")):
            self.assertNotIn("SD-07", [i for i, _ in ids(old, new)], old)
        self.assertEqual(ids("The van is unable to climb the hill.", "The van cannot climb the hill."), [])

    def test_progressive_restart_is_rhetorical(self):
        for old, new in (("We aren't simply fixing a wall, we're rebuilding trust.", "We are rebuilding trust."),
                         ("I'm not just fixing it, I'm rebuilding it.", "I'm rebuilding it.")):
            self.assertNotIn("SD-07", [i for i, _ in ids(old, new)], old)

    def test_negations_that_cancel_across_sentences(self):
        # the total stays, but one sentence lost its negation and a matching one gained one
        for old, new in (("The gate does not open on Sunday. The ramp is closed.",
                          "The gate opens on Sunday. The ramp is not open."),
                         ("The old lift is not able to take trucks. Vans often stall on it.",
                          "The old lift can take trucks. Vans rarely stall on it.")):
            self.assertEqual([i for i in ids(old, new) if i[0] == "SD-07"], [("SD-07", "warning")] * 2, old)
        # reordered, merged or restated sentences keep their negations
        for old, new in (("The gate does not open on Sunday. The ramp is closed.",
                          "The ramp is closed. The gate does not open on Sunday."),
                         ("We did not ship. The test failed.", "The test failed, so we did not ship."),
                         ("It is not cheap. It is not fast.", "It is neither cheap nor fast.")):
            self.assertNotIn("SD-07", [i for i, _ in ids(old, new)], old)
        # within one sentence two opposite changes still cancel (references/ai-patterns.md)
        self.assertNotIn("SD-07", [i for i, _ in ids("The lift is not able to take trucks, and vans often stall.",
                                                     "The lift can take trucks, and vans rarely stall.")])

    def test_bracket_placeholder_is_no_name(self):
        self.assertNotIn("SD-05", [i for i, _ in ids("Sales will rise. Costs fall.",
                                                     "Sales will rise. [Source] predicts that costs fall.")])
        self.assertIn(("SD-05", "error"), ids("See the docs.", "See the [Stripe](https://x.io) docs."))

    def test_rhetorical_restart_after_a_full_stop(self):
        # the restart must agree with the frame: a copula, and about again after "not about"
        for old, new in (("This isn't about bread. It's about the people who bake it.", "This is about the people who bake it."),
                         ("It isn't just a tool. It's a partner.", "It is a tool and a partner.")):
            self.assertNotIn("SD-07", [i for i, _ in ids(old, new)], old)
        for old, new in (("The outage was not about the cache. We checked the logs.",
                          "The outage was about the cache. We checked the logs."),
                         ("The tool is not only for admins. We use it daily.", "The tool is only for admins. We use it daily.")):
            self.assertIn(("SD-07", "error"), ids(old, new), old)

    def test_should_is_advice(self):
        self.assertIn(("SD-08", "warning"), ids("The job should finish by noon.", "The job finishes by noon."))
        found = [f["message"] for f in fidelity_en.compare("It should pass.", "It must pass.")["findings"]]
        self.assertTrue(any("advice" in m for m in found) and any("obligation" in m for m in found), found)
        self.assertEqual(ids("It shouldn't fail.", "It should not fail."), [])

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

    def test_changed_day_inside_a_year(self):
        # "4" occurs, but only inside "2024": a new day is still a new date
        self.assertIn(("SD-02", "error"), ids("It ships on March 3, 2024.", "It ships on March 4, 2024."))
        self.assertNotIn(("SD-02", "error"), ids("It ships on March 3, 2024.", "It ships on March 3rd, 2024."))

    def test_claim_and_first_person(self):
        self.assertIn("SD-16", [i for i, _ in ids("Shipping is free.", "Shipping is cheap.")])
        self.assertIn("SD-10", [i for i, _ in ids("The tool reads files.", "We read files with the tool.")])

    def test_feel_free_is_no_claim(self):
        # cutting the sign-off "feel free to ask" removes no offer
        self.assertNotIn("SD-16", [i for i, _ in ids("The flag is unused. Feel free to ask.", "The flag is unused.")])
        self.assertIn("SD-16", [i for i, _ in ids("Shipping is free. Ask us.", "Ask us.")])

    def test_same_text_is_clean(self):
        text = "The parser reads 3 files and does not cache them. See `parse()` at https://example.com."
        self.assertEqual(fidelity_en.compare(text, text), {"findings": [], "errors": 0, "warnings": 0})

    def test_output_matches_the_compare_schema(self):
        schema = check.load("compare.schema.json")
        for old, new in (("We will not ship five apps.", "We will ship six apps to Acme."), ("a", "a")):
            res = fidelity_en.compare(old, new)
            self.assertEqual(check.validate(res, schema), [])
            self.assertEqual(res["errors"] + res["warnings"], len(res["findings"]))

    def test_rhetorical_not_just_is_not_a_negation(self):
        # the EAI-08 fix drops the "not" of "not just X but Y": no SD-07
        self.assertEqual(ids("The app is not just fast but also friendly.", "The app is fast and friendly."), [])
        self.assertEqual(ids("That isn't only a bug, but a design flaw.", "That is a bug and a design flaw."), [])
        # without "but" it is a real negation
        self.assertIn(("SD-07", "error"), ids("Do not just restart the server.", "Just restart the server."))
        self.assertIn(("SD-07", "error"), ids("It is not ready.", "It is ready."))
        # the EAI-18 restart after a comma asserts X too; a bare "not X, it's Y" denies X
        self.assertEqual(ids("The move isn't just a repair, it's a rebuild.", "The move was a repair and a rebuild."), [])
        self.assertEqual(ids("We didn't simply patch the desk, we rebuilt it.", "We patched and rebuilt the desk."), [])
        self.assertIn(("SD-07", "error"), ids("It's not a shed, it's a workshop.", "It's a workshop."))
        # the restart does not cover a negation deleted in place: the head ("just delete") survives
        for old, new in (("You can't just delete the file, it breaks the build.", "You can just delete the file, it breaks the build."),
                         ("You shouldn't only test locally, it misses CI bugs.", "You should only test locally, it misses CI bugs."),
                         ("The service is not about speed, it is about cost.", "The service is about speed, it is about cost."),
                         ("You can just delete the file, it breaks the build.", "You can't just delete the file, it breaks the build.")):
            self.assertIn(("SD-07", "error"), ids(old, new), old)

    def test_deleting_chatbot_residue_keeps_negations(self):
        # lint says to delete these (EAI-09, EAI-19); their "don't" and "cannot" are no claim
        for tail in (" Should you need any further assistance, don't hesitate to contact us.",
                     " I cannot fulfill this request."):
            self.assertEqual(ids("The desk works." + tail, "The desk works."), [])
        self.assertIn(("SD-07", "error"), ids("The desk does not work. Don't hesitate to contact us.",
                                              "The desk works. Don't hesitate to contact us."))

    def test_bare_month_and_weekday_changes(self):
        for old, new in (("Ship it in June.", "Ship it in July."),
                         ("The meeting is on Monday.", "The meeting is on Tuesday.")):
            found = ids(old, new)
            self.assertIn(("SD-02", "error"), found)
            self.assertIn(("SD-06", "warning"), found)

    def test_sentence_start_after_paren_and_bold_label(self):
        for old, new in (("Note: back up your data first.", "**Tip:** Save your data first."),
                         ("Read the guide (see the docs.) Then run it.", "Read the guide (see the docs.) Next run it."),
                         ("Done. Then go.", "Done. **Next** go.")):
            self.assertNotIn("SD-05", [i for i, _ in ids(old, new)], new)
        self.assertIn(("SD-05", "error"), ids("Use the tool.", "Use the **Kafka** tool."))
        self.assertIn(("SD-05", "error"), ids("It is fast.", "It is (fast) with Kafka."))

    def test_irregular_past_direction(self):
        self.assertIn("SD-15", [i for i, _ in ids("Latency fell.", "Latency rose.")])
        self.assertIn("SD-15", [i for i, _ in ids("Sales grew.", "Sales fell.")])
        self.assertNotIn("SD-15", [i for i, _ in ids("A fellow grew roses.", "A fellow grew roses.")])

    def test_lists_are_exported(self):
        for name in ("MONTHS", "NUMBER_WORDS", "SCALES", "NUMBER_WORD_SKIP", "NEG", "MODALITY",
                     "EVIDENCE_LADDER", "FIRST_PERSON", "CAUSE", "UP", "DOWN", "CLAIM_WORDS"):
            self.assertTrue(getattr(fidelity_en, name), name)


if __name__ == "__main__":
    unittest.main()
