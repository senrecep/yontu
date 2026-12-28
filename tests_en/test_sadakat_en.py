"""fidelity_en: the English compare gate (plan 03 step 6)."""
import re
import time
import unittest

from ortak_en import check
from yontu_english import anlam_en, engine, fidelity_en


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


class Meaning(unittest.TestCase):
    """SD-17, SD-18, SD-19 and the extractor: every kind has a pair that reports and a near miss."""

    def check(self, reports, silent):
        for old, new, want in reports:
            self.assertEqual(ids(old, new), want, (old, new, fidelity_en.compare(old, new)["findings"]))
        for old, new in silent:
            self.assertEqual(fidelity_en.compare(old, new)["findings"], [], (old, new))

    def test_spec_shape(self):
        spec = anlam_en.SPEC
        self.assertLessEqual(set(spec), {"tags", "groups", "anchors", "suffix", "joiner"})
        for axis, group in list(spec["tags"].items()) + list(spec["groups"].items()):
            self.assertIn(group["mode"], ("swap", "drop", "change", "stem"), axis)
            for rx in group["poles"].values():
                for part in rx if isinstance(rx, tuple) else (rx,):
                    # a pattern that matches nothing would tag every number and every sentence
                    self.assertFalse(part and re.search(part, "", re.M), (axis, part))
        self.assertLessEqual(anlam_en.MODAL | anlam_en.RELATION | anlam_en.PER, set(spec["groups"]))
        self.assertLessEqual(set(fidelity_en._SAME_EDIT) | set(fidelity_en._SAME_EDIT.values()),
                             set(spec["groups"]) | set(spec["tags"]))

    def test_thousands_are_not_decimals(self):
        change = [("SD-01", "error"), ("SD-06", "warning")]
        self.check([("The hall seats 10,000 people.", "The hall seats 10 people.", change),
                    ("The hall seats 1,000 people.", "The hall seats 1 people.", change)],
                   [("The hall seats 10,000 people.", "The hall seats 10000 people."),
                    ("The hall seats 10,000 people.", "The hall seats ten thousand people."),
                    ("The rod weighs 10.000 grams.", "The rod weighs 10 grams.")])

    def test_long_number_word_run_does_not_crash(self):
        for word in ("hundred ", "trillion ", "nine "):
            self.assertIsInstance(ids(word * 6000, "It ended."), list)

    def test_number_tags(self):
        w = [("SD-17", "warning")]
        self.check([
            ("The cable is 5 meters long.", "The cable is 5 feet long.", w),
            ("The rate rose 2 percentage points.", "The rate rose 2%.", w),
            ("The site has 4M users.", "The site has 4B users.", w),
            ("The file is 5 MB.", "The file is 5 GB.", w),
            ("Power is 5 kW.", "Power is 5 MW.", w),
            ("The cable is 10 m long.", "The cable is 10 km long.", w),
            ("The speed is 50 km/h.", "The speed is 50 mph.", w),
            ("The tank holds 30 bar.", "The tank holds 30 psi.", w),
            ("The bag weighs 5 lb.", "The bag costs £5.", w),
            ("Children under 12 enter free.", "Children over 12 enter free.", w),
            ("The lift holds up to 8 people.", "The lift holds 8 people.", w),
            ("It was minus 8 degrees at night.", "It was 8 degrees at night.", w),
            ("The hall takes at least 40 guests.", "The hall takes at most 40 guests.", w),
            ("Rent rose by $900.", "Rent rose to $900.", w),
            ("The ticket costs $30 per person.", "The ticket costs $30 per family.", w),
            ("Doors open at 9 AM.", "Doors open at 9 PM.", w),
            ("The sale runs until 9 May.", "The sale runs from 9 May.", w),
        ], [
            ("The cable is 5 meters long.", "The cable is 5 m long."),
            ("The file is 500 megabytes.", "The file is 500 MB."),
            ("The parcel cost 5 pounds.", "The parcel cost £5."),
            ("Tickets cost $15 per person.", "Tickets are $15 each."),
            ("Members pay $5 per visit.", "Members pay $5 each visit."),
            ("The rate rose 2 percent.", "The rate rose 2%."),
            ("The bill came to $4 million.", "The bill came to 4 million dollars."),
            ("The hall takes at least 40 guests.", "The hall takes 40 guests or more."),
            ("The hall takes at most 40 guests.", "The hall takes up to 40 guests."),
            ("Rent rose by $900.", "Rent grew by $900."),
            ("The ticket costs $30 per person.", "The ticket costs $30 for each person."),
            ("Doors open at 9 AM.", "Doors open at 9 a.m."),
        ])

    def test_letter_after_a_number_is_its_scale(self):
        change = [("SD-01", "error"), ("SD-06", "warning")]
        self.check([("The bill came to $4M.", "The bill came to $4K.", change),
                    ("He earns £30k a year.", "He earns £40,000 a year.", change)],
                   [("He earns £30,000 a year.", "He earns £30k a year."),
                    ("It holds 1K people.", "It holds 1,000 people."),
                    ("The firm raised $5 million.", "The firm raised $5M."),
                    ("The bill came to $3bn.", "The bill came to $3 billion."),
                    ("It cost $5 m to build.", "It cost $5 million to build."),
                    ("She has a 401(k) plan.", "She has a 401k plan.")])

    def test_loose_bound_words(self):
        # over, under and around also mean during, in and along
        self.check([], [
            ("The study followed 500 adults for 10 years.", "Over 10 years, the study followed 500 adults."),
            ("The talks are spread over 3 days.", "The talks are spread across 3 days."),
            ("We walked around 3 lakes.", "We walked round 3 lakes."),
            ("It is covered under 2 headings.", "It is covered in 2 headings."),
            ("The limit was raised from 50 to 60 km/h.", "The limit went up to 60 km/h from 50."),
            ("The phone lasts up to 12 hours on one charge.", "One charge lasts as long as 12 hours."),
        ])

    def test_traded_values(self):
        w = [("SD-18", "warning")]
        self.check([
            ("Tea costs $2 and coffee costs $6.", "Tea costs $6 and coffee costs $2.", w),
            ("Yesterday Karen called Louis.", "Yesterday Louis called Karen.", w),
            ("Copy `a.txt` over `b.txt`.", "Copy `b.txt` over `a.txt`.", w),
            ("| Item | Price |\n|---|---|\n| Tea | low |\n| Coffee | high |",
             "| Item | Price |\n|---|---|\n| Tea | high |\n| Coffee | low |", w),
            ("- Tea: low\n- Coffee: high", "- Tea: high\n- Coffee: low", w),
            ("Mix 2 cups of flour with 1 cup of milk.", "Mix 1 cup of flour with 2 cups of milk.", w),
        ], [
            ("Tea costs $2 and coffee costs $6.", "Coffee costs $6 and tea costs $2."),
            ("We have shops in Bristol, Leeds and York.", "We have shops in Leeds, Bristol and York."),
            ("Yesterday Karen called Louis.", "Louis was called by Karen yesterday."),
        ])

    def test_values_traded_among_several(self):
        w = [("SD-18", "warning")]
        self.check([
            ("Tea costs $20, coffee costs $60, water costs $10.", "Tea costs $60, coffee costs $10, water costs $20.", w),
            ("Tea costs $20, coffee costs $60, water costs $10, milk costs $30.",
             "Tea costs $60, coffee costs $20, water costs $30, milk costs $10.", w),
            ("Ada Lovelace met Alan Turing before Grace Hopper called.",
             "Alan Turing met Grace Hopper before Ada Lovelace called.", w),
            ("Ann called Bob, and Cy called Dee.", "Bob called Ann, and Dee called Cy.", w),
            ("Sales rose from 5 to 7 in Oslo and from 3 to 9 in Rome.",
             "Sales rose from 3 to 9 in Oslo and from 5 to 7 in Rome.", w),
            ("Tea costs 5 to 7 dollars, coffee costs 3 to 9.", "Tea costs 3 to 9 dollars, coffee costs 5 to 7.", w),
            ("Paul from Boston beat Rita from Denver.", "Rita from Denver beat Paul from Boston.", w),
            ("Paul from Boston lost, Rita from Denver won.", "Rita from Denver lost, Paul from Boston won.", w),
            ("Paul beat Rita, Sam beat Tina, and Uma beat Vic.", "Uma beat Rita, Paul beat Vic, and Sam beat Tina.", w),
        ], [
            ("Tea costs $20, coffee costs $60, water costs $10.", "Water costs $10, tea costs $20, coffee costs $60."),
            ("Ann went to Oslo, Bob to Paris, and Cy to Rome.", "Cy went to Rome, Ann to Oslo, and Bob to Paris."),
            ("Yesterday Paul went to Oslo, Rita to Paris, and Sam to Rome.",
             "Yesterday Sam went to Rome, Rita to Paris, and Paul to Oslo."),
            ("There were 14 crashes in 2023, 18 in 2024, and 11 in 2025.",
             "There were 11 crashes in 2025, 14 in 2023, and 18 in 2024."),
            ("The speakers are Paul (Oslo), Rita (Rome), and Sam (Paris).", "The speakers are Sam (Paris), Paul (Oslo), and Rita (Rome)."),
            ("On March 3 Paul spoke, on April 5 Rita spoke, and on July 9 Sam spoke.",
             "On July 9 Sam spoke, on March 3 Paul spoke, and on April 5 Rita spoke."),
            ("Ann Lee went to Oslo, Ann Fox to Rome.", "Ann Fox went to Rome, Ann Lee to Oslo."),
            ("Ages 5 to 7 pay 3 euros, ages 8 to 12 pay 6 euros.", "Ages 8 to 12 pay 6 euros, ages 5 to 7 pay 3 euros."),
            ("We invited Ann Lee and Bob Lee.", "We invited Bob Lee and Ann Lee."),
            ("Offices are in Oslo, Paris, Rome, Berlin, and Madrid.", "Offices are in Madrid, Oslo, Rome, Paris, and Berlin."),
            ("Chapters 3, 5, 7 and 9 are required.", "Chapters 9, 7, 3 and 5 are required."),
        ])

    def test_flipped_words(self):
        w = [("SD-19", "warning")]
        self.check([
            ("Helmets are banned on site.", "Helmets are mandatory on site.", w),
            ("Read the form before the signing.", "Read the form after the signing.", w),
            ("The fee is due every month.", "The fee is due every year.", w),
            ("All houses on the street are empty.", "Some houses on the street are empty.", w),
            ("Bring a card or a passport.", "Bring a card and a passport.", w),
            ("They served pears instead of apples.", "They served pears in addition to apples.", w),
            ("We left because of the rain.", "We left despite the rain.", w),
            ("The bridge is temporarily closed.", "The bridge is permanently closed.", w),
            ("Use a stable branch.", "Use an unstable branch.", w),
            ("Lights stay on unless it is day.", "Lights stay on when it is day.", w),
            # a negation that went elsewhere in the sentence does not hide the flip
            ("The pump is not loud and starts before the fan.", "The pump is quiet and starts after the fan.",
             [("SD-07", "error"), ("SD-19", "warning")]),
            ("The tank is partly empty.", "The tank is completely empty.", w),
            ("- [x] Pay the bill", "- [ ] Pay the bill", w),
        ], [
            ("Helmets are banned on site.", "Helmets are prohibited on site."),
            ("Read the form before the signing.", "Read the form prior to the signing."),
            ("The fee is due every month.", "The fee is due monthly."),
            ("All houses on the street are empty.", "Every house on the street is empty."),
            ("Bring a card and a passport.", "Bring a passport and a card."),
            ("They served pears instead of apples.", "They served pears rather than apples."),
            ("The bridge is temporarily closed.", "The bridge is closed for now."),
            ("This is a very nice house.", "This is a nice house."),
            ("Open the unit under the desk.", "Open the unit below the desk."),
        ])

    def test_dropped_words(self):
        w = [("SD-19", "warning")]
        self.check([
            ("Only staff use the lift.", "Staff use the lift.", w),
            ("If the sun is out, we eat in the park.", "We eat in the park.", w),
            ("The price excludes shipping and taxes.", "The price covers shipping and taxes.", w),
            ("The driver allegedly left the scene.", "The driver left the scene.", w),
            ("The club plans to open a school.", "The club opened a school.", w),
            ("The pump failed to start.", "The pump started.", w),
        ], [
            ("Only staff use the lift.", "The lift is for staff only."),
            ("If the sun is out, we eat in the park.", "We eat in the park when the sun is out."),
            ("If you are a student, you pay half.", "Students pay half."),
            ("Dogs are allowed if they are on a lead.", "Dogs on a lead are allowed."),
            ("If it rains, the match moves indoors.", "In rain, the match moves indoors."),
            ("We tried to reproduce the bug but could not.", "We could not reproduce the bug."),
            ("All rooms except the attic are heated.", "All rooms are heated, apart from the attic."),
            ("The driver allegedly left the scene.", "The driver reportedly left the scene."),
            ("The club plans to open a school.", "The club intends to open a school."),
        ])

    def test_two_ways_to_say_one_thing(self):
        w17, w19 = [("SD-17", "warning")], [("SD-19", "warning")]
        self.check([
            ("Use at least 12 and at most 24 characters.", "Use at most 12 and at least 24 characters.", w17 * 2),
            ("The upper limit is 32 characters.", "The lower limit is 32 characters.", w17),
            ("It needs version 18 or later.", "It needs version 18 or earlier.", w17),
            ("About 40 people came.", "At least 40 people came.", w17),
            ("The seat costs $12.", "The seat costs 12 EUR.", w17),
            ("The rule applies from 5 March.", "The rule applies until 5 March.", w17),
            ("The discount applies only to new members.", "The discount applies to new members.", w19),
            ("The price excludes shipping.", "The price includes shipping.", w19),
            ("Sales doubled this year.", "Sales tripled this year.", w19),
            ("The new pump is faster.", "The new pump is slower.", [("SD-15", "warning")]),
        ], [
            ("Use at least 12 and at most 24 characters.", "Use a minimum of 12 and a maximum of 24 characters."),
            ("The upper limit is 32 characters.", "The limit is at most 32 characters."),
            ("It needs version 18 or later.", "It needs version 18 or a newer version."),
            ("About 40 people came.", "Roughly 40 people came."),
            ("The seat costs $12.", "The seat costs 12 USD."),
            ("The seat costs only $12.", "The seat costs just $12."),
            ("The rule applies from 5 March.", "The rule is effective as of 5 March."),
            ("The discount applies only to new members.", "The discount is limited to new members."),
            ("All rooms except the attic are heated.", "All rooms are heated, with the exception of the attic."),
            ("Sales doubled this year.", "Sales were twice as high this year."),
        ])

    def test_an_older_check_keeps_its_edit(self):
        # one edit, one finding: negation, modality and direction have their ids already
        self.check([
            ("Visitors must not smoke.", "Visitors must smoke.", [("SD-07", "error")]),
            ("Sales increased in spring.", "Sales decreased in spring.", [("SD-15", "warning")]),
            ("Every room except the attic is heated.", "Every room including the attic is heated.", [("SD-19", "warning")]),
            ("Everyone except Tom must sign.", "Everyone must sign.", [("SD-06", "warning")]),
            ("According to Kim, the bridge is safe.", "The bridge is safe.", [("SD-06", "warning")]),
            ("Pay before Monday.", "Pay after Monday.", [("SD-19", "warning")]),
        ], [])

    def test_if_and_whether_ask_the_same(self):
        w = [("SD-19", "warning")]
        self.check([
            ("The door opens if the alarm rings.", "The door opens.", w),
        ], [
            ("The metrics show if a project succeeds.", "The metrics show whether a project succeeds."),
            ("The metrics show whether a project succeeds.", "The metrics show if a project succeeds."),
        ])

    def test_comparison_direction(self):
        w = [("SD-15", "warning")]
        self.check([("The desk is cheaper than the shelf.", "The desk is more expensive than the shelf.", w),
                    ("The new engine is faster.", "The new engine is slower.", w),
                    ("Clara is taller than Ben.", "Clara is shorter than Ben.", w)],
                   [("The desk is cheaper than the shelf.", "The shelf is pricier than the desk."),
                    ("The new engine is faster.", "The new engine is quicker."),
                    ("Clara is taller than Ben.", "Ben is shorter than Clara."),
                    ("The west side gets more rain than the east side.", "The east side gets less rain than the west side."),
                    ("She earns more than her boss.", "Her boss earns less than she does.")])

    def test_message_shows_the_place(self):
        shown = lambda a, b: fidelity_en.compare(a, b)["findings"][0]["message"]
        self.assertIn("5 mg -> 5 g", shown("Take 5 mg a day.", "Take 5 g a day."))
        self.assertIn('Sentence: "Only staff use', shown("Only staff use the lift.", "Staff use the lift."))

    def test_dates(self):
        change = [("SD-02", "error"), ("SD-06", "warning")]
        self.check([
            ("The fair opens in May.", "The fair opens in June.", change),
            ("It runs from June 2 to July 9.", "It runs from June 9 to July 2.",
             [("SD-02", "error")] * 2 + [("SD-06", "warning")] * 2),
        ], [
            ("The fair may open late.", "The fair might open late."),
            ("It runs on June 2 and June 9.", "It runs on June 2 and 9."),
            ("It opened on 2 June 2021.", "It opened on June 2, 2021."),
        ])

    def test_claim_added(self):
        self.check([("The plan is flexible.", "The plan is guaranteed.", [("SD-16", "warning")]),
                    ("Delivery is included.", "Delivery is included free.", [("SD-16", "warning")])],
                   [("Delivery is free.", "Delivery is free of charge."),
                    ("Pick a time that suits you.", "Pick a time when you are free to talk.")])

    def test_glued_numbers_line_start_and_repeats(self):
        change = [("SD-01", "error"), ("SD-06", "warning")]
        self.check([
            ("Install v2.1 today.", "Install v2.4 today.", change),
            ("The ratio is .05 here.", "The ratio is .07 here.", change),
            ("They met long ago.\n2019. That was the start.", "They met long ago.\n2016. That was the start.", change),
            ("Tea is 5 euros and milk is 5 euros.", "Tea is 5 euros and milk is 8 euros.", change),
        ], [
            ("Install v2.1 today.", "Install version 2.1 today."),
            ("The ratio is .05 here.", "The ratio is 0.05 here."),
            ("1. Wash\n2. Dry", "- Wash\n- Dry"),
        ])

    def test_names_in_weak_places(self):
        change = [("SD-05", "warning"), ("SD-06", "warning")]
        self.check([
            ("Ask the FBI about it.", "Ask the CIA about it.", change),
            ("The app runs on iPhone only.", "The app runs on iPad only.", change),
            ("Lovelace wrote the first program.", "Babbage wrote the first program.", [("SD-05", "warning")]),
            ("## How to move from Oracle", "## How to move from Sybase", change),
        ], [
            ("Ask the FBI about it.", "Ask about it at the FBI."),
            ("Ask the European Union.", "Ask the European Union (EU)."),
            ("Restart the server.", "Reboot the server."),
            ("The U.K. left the bloc.", "The UK left the bloc."),
            ("The UK left the bloc.", "The U.K. left the bloc."),
            ("Management was slow this morning.", "Leadership was slow this morning."),
            ("Traffic was heavy this morning.", "Congestion was heavy this morning."),
            ("NEVER SHARE THE ROOT PASSWORD.", "Never share the root password."),
            ("## How to move from Oracle", "## Moving from Oracle"),
        ])

    def test_web_code_front_matter(self):
        self.check([
            ("See https://example.com/a_(b) now.", "See https://example.com/a_(c) now.", [("SD-03", "error"), ("SD-06", "warning")]),
            ("Edit config.yaml first.", "Edit settings.yaml first.", [("SD-03", "error"), ("SD-06", "warning")]),
            ("Set `maxSize` first.", "Set `maxsize` first.", [("SD-04", "warning")]),
            # the link went, no new name came
            ("See https://example.com for more.", "See example.com for more.", [("SD-06", "warning")]),
            ("The key is %s." % ("a1" * 60), "The key is %s." % ("b1" * 60), [("SD-04", "error")]),
            ("---\ndraft: true\n---\nText here.", "---\ndraft: false\n---\nText here.", [("SD-04", "warning")]),
        ], [
            ("The work is done.Then we left.", "The work is done. Then we left."),
            ("Edit `config.yaml` first.", "Edit config.yaml first."),
            ("---\ntitle: A long title for the page\n---\nText here.", "---\ntitle: A short title for it\n---\nText here."),
        ])

    def test_fixes_still_apply(self):
        # fix drops an edit when compare reports anything, a warning too
        for old, new in (("We stayed home due to the fact that it rained.", "We stayed home because it rained."),
                         ("Use the key for the purpose of signing.", "Use the key for signing."),
                         ("In order to win, you need luck.", "To win, you need luck."),
                         ("We have no plan at this point in time.", "We have no plan at this point.")):
            self.assertEqual(engine.fix(old)[0], new)

    def test_long_text(self):
        # the changed value is found in a long text whose sentences are all alike
        text = " ".join("Room %d holds %d chairs and %d desks." % (i, i + 3000, i + 6000) for i in range(1000, 1900))
        new = text.replace("holds 4500 chairs and 7500 desks", "holds 7500 chairs and 4500 desks")
        self.assertEqual(ids(text, new), [("SD-18", "warning")])

    def test_rewordings(self):
        # each line was a false alarm once: the same value or meaning in another form
        for old, new in (
            ("The classes are on June 2, 4, and 6.", "The classes are on June 2, June 4 and June 6."),
            ("The fair starts on May 3 and ends on the 5th.", "The fair starts on May 3 and ends on May 5."),
            ("It runs from March 3 until 5.", "It runs from March 3 until March 5."),
            ("Dates: March 3, then 5.", "Dates: March 3, then March 5."),
            ("Salaries are $30-40k a year.", "Salaries are $30,000 to $40,000 a year."),
            ("It costs $5-10M.", "It costs $5M to $10M."),
            ("It draws 5-10 thousand visitors.", "It draws 5,000 to 10,000 visitors."),
            ("It draws 10 to 20 thousand visitors.", "It draws 10,000 to 20,000 visitors."),
            ("It draws 10,000 to 20,000 visitors.", "It draws 10 to 20 thousand visitors."),
            ("It draws five to ten thousand visitors.", "It draws 5,000 to 10,000 visitors."),
            ("1. Mix.\n2. Bake.\n3. Cool.", "1. Mix.\n3. Cool."),
            ("1. Mix.\n2. Bake.\n3. Cool.", "1. Mix.\n\nBake it.\n\n3. Cool."),
            ("1. Open it.\n2. Wait.\n3. Close it.", "1. Open it and wait.\n3. Close it."),
            ("She ran a 10K race.", "She ran a 10 km race."),
            ("It has 64K of memory.", "It has 64 KB of memory."),
            ("It has 64 KB of memory.", "It has 64K of memory."),
            ("Join the 401K plan.", "Join the 401(k) plan."),
            ("It has 30 k users.", "It has 30k users."),
            ("It has 30K users.", "It has 30,000 users."),
            ("They raised $5MM.", "They raised $5M."),
            ("Name: " + "_" * 120, "Name: " + "_" * 110),
            ("We saw 10 000 people.", "We saw 10,000 people."),
            ("We saw 10,000 people.", "We saw 10 000 people."),
            ("Use 0.50 kg of flour.", "Use .5 kg of flour."),
            ("Use 0.50 kg of flour.", "Use 0.5 kg of flour."),
            ("The limit is 100 km/h.", "The limit is 100 kilometers per hour."),
            ("Drive at 5 mph.", "Drive at 5 miles per hour."),
            ("It uses 30 kWh.", "It uses 30 kilowatt-hours."),
            ("The API enforces a rate limit of 100 requests per minute per key.", "Each key is limited to 100 API requests a minute."),
            ("It grew from 500 to 1 million.", "It grew from 500 to 1,000,000."),
        ):
            self.assertEqual(fidelity_en.compare(old, new)["findings"], [], (old, new))
        for old, new in (
            ("Read the README file.", "Read README.md."),
            ("Use Booking for hotels.", "Use Booking.com for hotels."),
        ):
            self.assertEqual(fidelity_en.compare(old, new)["errors"], 0, (old, new))

    def test_rewordings_that_change_a_value(self):
        for old, new, level in (
            ("The classes are on June 2 and 4.", "The classes are on June 2 and June 6.", "error"),
            ("Fair March 3, exam April 20.", "Fair March 20, exam April 3.", "error"),
            ("It starts on May 3 and ends on June 5th.", "It starts on May 5 and ends on June 3rd.", "error"),
            ("Salaries are $30-40k a year.", "Salaries are $30-$40 a year.", "error"),
            ("It has 30k users.", "It has 30 users.", "error"),
            ("It has 64K of memory.", "It has 64 MB of memory.", "error"),
            ("It costs $5-10M.", "It costs $5,000 to $10,000.", "error"),
            ("Version 0.50 is out.", "Version 0.5 is out.", "error"),
            ("Read it.", "Read config.yaml.", "error"),
            ("Read config.yaml.", "Read config.json.", "error"),
            ("Join the 401K plan.", "Join the 403(b) plan.", "error"),
            ("1. Mix.\n2. Bake.\n3. Cool.", "1. Mix 7 eggs.\n3. Cool.", "error"),
            ("Drive at 100 km/h.", "Drive at 100 mph.", "warning"),
            ("A limit of 100 users.", "At least 100 users.", "warning"),
            ("It uses 30 kWh.", "It uses 30 kW.", "warning"),
        ):
            self.assertIn(level, [f["level"] for f in fidelity_en.compare(old, new)["findings"]], (old, new))

    def test_long_number_runs(self):
        for run in ("1-", "1."):  # took over 30 s for 50,000 characters
            old, start = run * 25000, time.time()
            fidelity_en.compare(old, old[:-200] + " x 9")
            self.assertLess(time.time() - start, 15)

    def test_long_texts(self):
        files = ["".join("f%d.%s and " % (i, x) for i in range(8000)) for x in ("md", "txt")]
        sold = ["".join("We %s %d%s units. " % (v, i, k) for i in range(5000)) for v, k in (("sold", "K"), ("have sold", "k"))]
        dates = ["".join("March %d, %d. " % (i % 28 + 1, 1000 + (i + k) % 2000) for i in range(6000)) for k in (0, 1)]
        for old, new in (files, sold, dates):
            start = time.time()
            fidelity_en.compare(old, new)
            self.assertLess(time.time() - start, 20)

    def test_numbers_that_only_look_shared(self):
        for old, new in [
            ("Take 2 500 mg tablets every morning.", "Take 2,500 mg tablets every morning."),
            ("Order 4 100 g bars.", "Order 4100 g bars."),
            ("Acme sells tools at acme.com and ships.", "Acme sells tools at acme.net and ships."),
        ]:
            self.assertIn("error", [f["level"] for f in fidelity_en.compare(old, new)["findings"]], old)
        for old, new in [
            ("The board has 64K of flash and weighs 64 g.", "The board has 64K of flash and weighs 64 kg."),
            ("Add 2 tablespoons of salt.", "Add 2 teaspoons of salt."),
        ]:
            self.assertEqual(["SD-17"], [f["id"] for f in fidelity_en.compare(old, new)["findings"]], old)
        self.check([], [
            ("The charity raised 10K at the 10 km run.", "The charity raised 10,000 at the 10 km run."),
            ("Version 3 through 10 thousand users.", "Version 3 through 10,000 users."),
            ("Do not take it if you are allergic or if you have had an ulcer.",
             "If you are allergic or have had an ulcer, do not take it."),
        ])

    def test_scales_and_days_said_once(self):
        for old, new in (
                ("It costs $5-10M a year.", "It costs $5-$10M a year."),
                ("Between 5 and 10 thousand people came.", "Between 5,000 and 10,000 people came."),
                ("Some 10 000 people came.", "Some 10K people came."),
                ("The fee rose from $5 to $10K on a $5,000 deposit.", "On a $5,000 deposit, the fee rose from $5 to $10,000."),
                ("The trial starts on May 3. Results come on the 5th.", "The trial starts on May 3. Results come on May 5."),
                ("We met on Jan. 3 and again on the 10th.", "We met on Jan. 3 and again on Jan. 10."),
                ("Closed on December 24 (half day), 25 and 26.", "Closed on December 24 (half day), December 25 and December 26.")):
            for a, b in ((old, new), (new, old)):
                with self.subTest(old=a, new=b):
                    self.assertEqual(0, fidelity_en.compare(a, b)["errors"])
        for old, new in (("Opens March 3, closes April 20.", "Opens March 20, closes April 3."),
                         ("Opens March 3rd, closes April 20th.", "Opens March 20th, closes April 3rd.")):
            with self.subTest(old=old):
                self.assertTrue(fidelity_en.compare(old, new)["errors"])

    def test_month_forms_and_days_before_a_word(self):
        for old, new in (
                ("It starts on September 9. Registration closes Sept. 2.", "It starts on September 9. Registration closes on September 2."),
                ("The band plays May 3 in Leeds, 4 in York and 6 in Hull.", "The band plays May 3 in Leeds, May 4 in York and May 6 in Hull."),
                ("Interviews are on March 3 at 10 a.m. and 5 at noon.", "Interviews are on March 3 at 10 a.m. and March 5 at noon."),
                ("March 3: kickoff\n5: demo\n9: review", "March 3: kickoff\nMarch 5: demo\nMarch 9: review"),
                ("He said \"we need 10-20 thousand homes\".", "He said they need 10,000 to 20,000 homes.")):
            for a, b in ((old, new), (new, old)):
                with self.subTest(old=a):
                    self.assertEqual(0, fidelity_en.compare(a, b)["errors"])

    def test_currency_of_a_joined_range(self):
        for old, new in (("The fee is 10 thousand-20 thousand dollars.", "The fee is 10 thousand-20 thousand euros."),
                         ("Budget: 10-20 thousand dollars.", "Budget: 10,000-20,000 euros.")):
            with self.subTest(old=old):
                self.assertIn("SD-17", [f["id"] for f in fidelity_en.compare(old, new)["findings"]])

    def test_code_and_quotations_stay_as_typed(self):
        for form in ("~~~\n%s\n~~~\n", "```\n%s\n", "- a\n\n  ```\n  %s\n  ```\n", "He said \"%s\"."):
            self.assertTrue(fidelity_en.compare(form % "x = 0.50 kg", form % "x = 0.5 kg")["findings"], form)


if __name__ == "__main__":
    unittest.main()
