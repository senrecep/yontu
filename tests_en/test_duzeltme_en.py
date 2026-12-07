"""engine.fix: the fixes tables of the density rules, applied once and guarded by compare."""
import unittest

import ortak_en  # noqa: F401
from yontu_english import engine, fidelity_en

LEAD = "The build runs every night on the main branch of the project. "


def fix(text, **kw):
    return engine.fix(text, **kw)[0]


class Duzeltme(unittest.TestCase):
    def test_each_key_with_a_control(self):
        cases = (
            ("In order to keep it fast, we cache the wheels.", "To keep it fast, we cache the wheels."),
            ("It failed due to the fact that the disk was full.", "It failed because the disk was full."),
            ("We stopped it for the purpose of testing the cache.", "We stopped it for testing the cache."),
            ("It is stable at this point in time, as far as we know.", "It is stable at this point, as far as we know."),
        )
        for old, new in cases:
            self.assertEqual(fix(LEAD + old), LEAD + new, old)
            self.assertEqual(fix(LEAD + new), LEAD + new, new)  # control: nothing left to fix

    def test_case(self):
        self.assertEqual(fix(LEAD + "Due to the fact that the disk was full, the job failed."),
                         LEAD + "Because the disk was full, the job failed.")
        caps = "IN ORDER TO KEEP IT FAST, WE CACHE THE WHEELS."
        self.assertEqual(fix(LEAD + caps), LEAD + "TO KEEP IT FAST, WE CACHE THE WHEELS.")

    def test_in_order_to_only_opens_a_clause(self):
        for text in ("We cache the result in order to save time.",
                     "Put the files in order to compare them.",
                     "We cache the result\nin order to save time.",
                     "Usage: `make` in order to build the docs."):
            self.assertEqual(fix(LEAD + text), LEAD + text, text)
        self.assertEqual(fix(LEAD + "We stopped the job; in order to retry it, we cleared the cache."),
                         LEAD + "We stopped the job; to retry it, we cleared the cache.")
        self.assertEqual(fix(LEAD + "Note: In order to retry, clear the cache first."),
                         LEAD + "Note: To retry, clear the cache first.")

    def test_in_order_to_at_a_line_start(self):
        for lead, mark in (("## Setup\n\n", ""), ("", "- "), ("", "1. ")):
            self.assertEqual(fix(LEAD + "\n\n" + lead + mark + "In order to install it, run make."),
                             LEAD + "\n\n" + lead + mark + "To install it, run make.", (lead, mark))

    def test_two_fixes_in_one_sentence(self):
        old = "Due to the fact that the disk was full, the job stopped for the purpose of a cleanup."
        self.assertEqual(fix(LEAD + old), LEAD + "Because the disk was full, the job stopped for a cleanup.")

    def test_mentions_and_code_are_left_alone(self):
        for text in ('The phrase "due to the fact that" is wordy, so we avoid it in the docs.',
                     "The phrase 'due to the fact that' is wordy, so we avoid it in the docs.",
                     "Replace due to the fact that -> because in the docs before the release.",
                     "Run `grep 'due to the fact that'` over the docs before the release.",
                     "The log says 'we stopped the build due to the fact that it failed twice' and nothing more.",
                     "The log says \u2018we stopped the build due to the fact that it failed twice\u2019 and nothing more."):
            self.assertEqual(fix(LEAD + text), LEAD + text, text)
        code = "```\n# due to the fact that\n```\n"
        self.assertEqual(fix(LEAD + "\n\n" + code), LEAD + "\n\n" + code)

    def test_turkish_and_unknown_sentences_are_left_alone(self):
        tr = "Bu iş, diskin dolu olmasından dolayı başarısız oldu ve sonra yeniden denendi. "
        mixed = tr + "Due to the fact that it failed, we stopped the job for the night."
        self.assertEqual(fix(mixed), tr + "Because it failed, we stopped the job for the night.")
        self.assertEqual(fix(tr), tr)
        caps = "THE BUILD RUNS EVERY NIGHT ON THE MAIN BRANCH. IN ORDER TO KEEP IT FAST, WE CACHE THE WHEELS."
        res = engine.lint(caps)  # all caps alone: lang_report gives tr and unknown, so no fix
        self.assertEqual([(f["id"], f["fix"]) for f in res["findings"]], [("EDN-01", None)])
        self.assertEqual(fix(caps), caps)

    def test_idempotent(self):
        text = LEAD + "Due to the fact that the disk was full, the job stopped for the purpose of a cleanup."
        once = fix(text)
        self.assertNotEqual(once, text)
        self.assertEqual(fix(once), once)

    def test_crlf_and_nfd(self):
        text = LEAD + "It failed due to the fact that\r\nthe disk was full.\r\nIt is fine at this point in time.\r\n"
        self.assertEqual(fix(text), LEAD + "It failed because\r\nthe disk was full.\r\nIt is fine at this point.\r\n")
        nfd = "The café closed due to the fact that the owner left town for the summer."
        self.assertEqual(fix(nfd), "The café closed because the owner left town for the summer.")

    def test_fidelity_skip(self):
        saved = fidelity_en.compare
        fidelity_en.compare = lambda old, new: {"findings": [{"id": "SD-07"}] if "because" in new else []}
        try:
            text = LEAD + "It failed due to the fact that the disk was full, at this point in time."
            fixed, skipped = engine.fix(text)
        finally:
            fidelity_en.compare = saved
        self.assertEqual(fixed, LEAD + "It failed due to the fact that the disk was full, at this point.")
        self.assertEqual(skipped, [{"id": "EDN-02", "match": "due to the fact that", "reason": "fidelity"}])

    def test_fix_is_set_only_from_a_fixes_table(self):
        text = LEAD + "In the event that it fails, we retry it due to the fact that it is flaky."
        res = engine.lint(text)
        got = dict((f["match"], f["fix"]) for f in res["findings"] if f["layer"] == "density")
        self.assertEqual(got, {"In the event that": None, "due to the fact that": "because"})
        self.assertTrue(all(f["fix"] is None for f in res["findings"] if f["layer"] != "density"))


if __name__ == "__main__":
    unittest.main()
