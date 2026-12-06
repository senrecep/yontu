import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import derlem_en  # noqa: E402


class CutTest(unittest.TestCase):
    def test_lines_kept_lf_and_one_final_newline(self):
        self.assertEqual(derlem_en.cut(b"a\r\nb\r\nc\r\n\r\n", "2-3"), b"b\nc\n")
        self.assertEqual(derlem_en.cut(b"\n\nonly\n\n\n"), b"only\n")

    def test_bad_range_is_refused(self):
        for lines in ("0-2", "3-2"):
            with self.assertRaises(ValueError):
                derlem_en.cut(b"a\nb\nc\n", lines)


if __name__ == "__main__":
    unittest.main()
