"""The yontu-english command line and stats_en (plan 03 steps 7 and 8)."""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from ortak_en import EN, FIX, ROOT, check
from yontu_english import cli, engine, stats_en

AI_TEXT = ("It's important to note that the new parser serves as a bridge between teams. "
           "I hope this helps! The parser is able to read files in order to save time.\n")
STATS_KEYS = {"register", "genre", "detected_by", "words", "sentences", "paragraphs", "sentence_mean",
              "sentence_stdev", "sentence_max", "per300", "band", "long_sentences"}


def run(*argv, stdin=None):
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdin
    try:
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(list(argv))
            except SystemExit as exc:
                code = exc.code
    finally:
        sys.stdin = old
    return code, out.getvalue(), err.getvalue()


class Stats(unittest.TestCase):
    def test_keys(self):
        res = stats_en.stats(AI_TEXT)
        self.assertEqual(set(res), STATS_KEYS)
        self.assertEqual(set(res["band"]), {"sentence_words", "sentence_max"})
        self.assertIsNone(res["genre"])
        self.assertEqual(stats_en.stats(AI_TEXT, "docs")["genre"], "reference")

    def test_detected_by_is_english(self):
        self.assertEqual(stats_en.stats("x", "docs")["detected_by"], "argument")
        self.assertEqual(stats_en.stats("Some text.", filename="README.md")["detected_by"], "filename")
        self.assertEqual(stats_en.stats("")["detected_by"], "default")

    def test_figures(self):
        res = stats_en.stats("One two three four. Five six.\n\nSeven eight nine.", "docs")
        self.assertEqual((res["words"], res["sentences"], res["paragraphs"], res["sentence_max"]), (9, 3, 2, 4))
        self.assertEqual(res["band"]["sentence_max"], 40)
        self.assertGreater(stats_en.stats(AI_TEXT)["per300"]["EDN-01"], 0)


class Cli(unittest.TestCase):
    def test_help_lists_six_commands(self):
        code, out, _ = run("--help")
        self.assertEqual(code, 0)
        for name in ("lint", "compare", "stats", "rules", "explain", "profiles"):
            self.assertIn(name, out)

    def test_no_command_is_a_usage_error(self):
        self.assertEqual(run()[0], 2)

    def test_lint_text_and_json(self):
        code, out, _ = run("lint", "-", "--register", "docs", stdin=AI_TEXT)
        self.assertEqual(code, 0)  # no English rule is an error
        self.assertIn("warning EAI-09 [ai]", out)
        self.assertRegex(out.splitlines()[-1], r"^<stdin>: 0 errors, 1 warnings, \d+ info · ")
        code, out, _ = run("lint", "-", "--format", "json", "--register", "docs", stdin=AI_TEXT)
        res = json.loads(out)
        self.assertEqual(res["file"], "<stdin>")
        self.assertEqual(res["counts"]["warning"], 1)

    def test_lint_says_when_nothing_was_linted(self):
        # no English span (a Turkish text): not linted, which must not look clean
        code, out, _ = run("lint", "-", stdin="Bu bir deneme.\n")
        self.assertEqual(code, 0)
        self.assertIn("<stdin>: " + engine.NOT_LINTED, out)
        self.assertRegex(out.splitlines()[-1], r"^<stdin>: 0 errors, 0 warnings, 0 info · ")
        res = json.loads(run("lint", "-", "--format", "json", stdin="Bu bir deneme.\n")[1])
        self.assertEqual((res["words"], res["note"]), (0, engine.NOT_LINTED))
        self.assertNotIn("note", json.loads(run("lint", "-", "--format", "json", stdin=AI_TEXT)[1]))
        self.assertNotIn(engine.NOT_LINTED, run("lint", "-", stdin="")[1])

    def test_lint_findings_match_the_detail_schema(self):
        schema = check.load("finding.schema.json")
        detail = schema["$defs"]["detail"]
        res = json.loads(run("lint", "-", "--format", "json", stdin=AI_TEXT)[1])
        self.assertTrue(res["findings"])
        found = res["findings"] + engine.lint(AI_TEXT)["findings"]
        # every rule's own examples (builtins and count rules add their own keys) and the AI samples
        for r in engine.all_rules():
            reg = r.get("test_register") or (r.get("registers") or ["neutral"])[0]
            for text in r.get("examples", {}).get("pos", []):
                found += engine.lint(text, reg, {"enable": [r.id]})["findings"]
        for name in sorted(os.listdir(os.path.join(FIX, "ai"))):
            with io.open(os.path.join(FIX, "ai", name), encoding="utf-8") as fh:
                found += engine.lint(fh.read(), name.split("-")[0])["findings"]
        self.assertGreaterEqual(len(set(f["id"] for f in found)), 23)
        for f in found:
            self.assertEqual(check.validate(f, detail, root=schema), [], f["id"])

    def test_lint_filters(self):
        res = json.loads(run("lint", "-", "--format", "json", "--register", "blog", "--min-level", "warning", stdin=AI_TEXT)[1])
        self.assertEqual([f["id"] for f in res["findings"]], ["EAI-09"])
        res = json.loads(run("lint", "-", "--format", "json", "--layer", "density", stdin=AI_TEXT)[1])
        self.assertTrue(res["findings"])
        self.assertEqual(set(f["layer"] for f in res["findings"]), {"density"})
        res = json.loads(run("lint", "-", "--format", "json", "--register", "neutral", stdin=AI_TEXT)[1])
        self.assertEqual(res["counts"]["warning"], 0)  # neutral: ai drops to info

    def test_lint_usage_errors(self):
        self.assertEqual(run("lint", "-", "--layer", "tdk", stdin="x")[0], 2)
        self.assertEqual(run("lint", "-", "--enable", "EAI-99", stdin="x")[0], 2)
        self.assertEqual(run("lint", "-", "--register", "news", stdin="x")[0], 2)
        self.assertEqual(run("lint", os.path.join(ROOT, "no-such-file.md"))[0], 2)
        self.assertEqual(run("lint", "-", "--lang-report", stdin="x")[0], 2)
        for argv, msg in ((("--write",), "--write works only with --fix"),
                          (("--fix", "--lang-report", "--format", "json"), "--lang-report cannot be used with --fix"),
                          (("--fix", "--write"), "--write cannot be used with standard input")):
            code, _, err = run("lint", "-", *argv, stdin="x")
            self.assertEqual(code, 2, argv)
            self.assertIn(msg, err)

    def test_lint_fix(self):
        text = "The build runs every night on the main branch. In order to keep it fast, we cache the wheels.\r\n"
        out = run("lint", "-", stdin=text)[1]
        self.assertIn('"In order to" -> To', out)
        code, out, _ = run("lint", "-", "--fix", stdin=text)
        self.assertEqual((code, out), (0, text.replace("In order to", "To")))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.md")
            with io.open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
            code, out, err = run("lint", path, "--fix", "--write")
            self.assertEqual((code, out), (0, ""))
            self.assertIn("a.md: fixed 1, 0 density findings left", err)
            with io.open(path, encoding="utf-8", newline="") as fh:
                self.assertEqual(fh.read(), text.replace("In order to", "To"))
            mtime = os.stat(path).st_mtime_ns
            code, _, err = run("lint", path, "--fix", "--write")
            self.assertIn("fixed 0, 0 density findings left", err)
            self.assertEqual(os.stat(path).st_mtime_ns, mtime)  # nothing to fix: not rewritten

    def test_lint_lang_report(self):
        res = json.loads(run("lint", "-", "--format", "json", "--lang-report", stdin=AI_TEXT)[1])
        self.assertTrue(res["lang_report"]["spans"])
        res = json.loads(run("lint", "-", "--format", "json", stdin=AI_TEXT)[1])
        self.assertNotIn("lang_report", res)

    def test_lint_config(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, engine.CONFIG_NAME)
            with io.open(path, "w", encoding="utf-8") as fh:
                json.dump({"rules": {"EAI-09": "off"}}, fh)
            res = json.loads(run("lint", "-", "--format", "json", "--config", path, stdin=AI_TEXT)[1])
            self.assertNotIn("EAI-09", [f["id"] for f in res["findings"]])

    def test_lint_strict_and_many_files(self):
        with tempfile.TemporaryDirectory() as d:
            ai, ok = os.path.join(d, "ai.md"), os.path.join(d, "ok.md")
            for path, text in ((ai, AI_TEXT), (ok, "The meeting starts at nine.\n")):
                with io.open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            self.assertEqual(run("lint", ai, ok, "--register", "docs")[0], 0)
            code, out, _ = run("lint", ai, ok, "--register", "docs", "--strict")
            self.assertEqual(code, 1)
            self.assertIn("ok.md: 0 errors, 0 warnings", out)
            self.assertEqual(run("lint", ai, ok, "--register", "docs", "--strict", "--min-level", "error")[0], 0)
            self.assertEqual(run("lint", ai, ok, "--format", "json")[0], 2)

    def test_compare(self):
        with tempfile.TemporaryDirectory() as d:
            old, new = os.path.join(d, "old.txt"), os.path.join(d, "new.txt")
            for path, text in ((old, "We will not ship five apps.\n"), (new, "We will ship six apps.\n")):
                with io.open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            code, out, _ = run("compare", old, new)
            self.assertEqual(code, 1)
            self.assertIn("error SD-07", out)
            self.assertIn("warning SD-06 Removed number: five", out)
            self.assertEqual(out.splitlines()[-1], "fidelity: 1 errors, 1 warnings")
            code, out, _ = run("compare", old, old, "--format", "json")
            self.assertEqual((code, json.loads(out)["errors"]), (0, 0))
            self.assertEqual(run("compare", old, old, "--strict")[0], 0)
            with io.open(new, "w", encoding="utf-8") as fh:
                fh.write("We will not ship six apps.\n")
            self.assertEqual(run("compare", old, new)[0], 0)
            self.assertEqual(run("compare", old, new, "--strict")[0], 1)
        with tempfile.TemporaryDirectory() as d:
            old, new, err = (os.path.join(d, n) for n in ("old.txt", "new.txt", "err.txt"))
            for path, text in ((old, "The fee is 300 dollars.\n"), (new, "The fee is 300 euros.\n"),
                               (err, "The fee is 400 dollars.\n")):
                with io.open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            self.assertEqual(run("compare", old, new)[0], 0)
            self.assertEqual(run("compare", old, new, "--fail-on", "SD-18, sd-17")[0], 1)
            self.assertEqual(run("compare", old, new, "--fail-on", "SD-18", "--fail-on", "SD-17")[0], 1)
            self.assertEqual(run("compare", old, new, "--fail-on", "SD-18")[0], 0)
            self.assertEqual(run("compare", old, new, "--fail-on", "SD-18", "--strict")[0], 1)
            for bad in ("SD-99", "SD-17,", ""):
                self.assertEqual(run("compare", old, new, "--fail-on", bad)[0], 2, bad)
            # an error still fails when its id is not listed
            self.assertEqual(run("compare", old, err, "--fail-on", "SD-18")[0], 1)
        with io.open(cli.fidelity_en.__file__, encoding="utf-8") as fh:
            self.assertEqual(set(re.findall(r'"(SD-\d\d)"', fh.read())), set(cli.COMPARE_IDS))

    def test_stats(self):
        code, out, _ = run("stats", "-", "--register", "docs", stdin=AI_TEXT)
        self.assertEqual(code, 0)
        self.assertIn("register        docs/reference (argument)", out)
        out = run("stats", "-", "--genre", "chat", stdin=AI_TEXT)[1]
        self.assertIn("register        neutral/chat (argument)", out)
        self.assertIn("band            sentence 3-16, at most -", out)
        self.assertEqual(set(json.loads(run("stats", "-", "--format", "json", stdin=AI_TEXT)[1])), STATS_KEYS)

    def test_stats_drops_git_comments_in_commits(self):
        msg = "Fix the parser crash\n\n# Please enter the commit message for your changes. Lines starting\n" \
              "# with '#' will be ignored.\n#\n# On branch main\n# Changes to be committed:\n#\tmodified: a.py\n"
        res = stats_en.stats(msg, "commit")
        lint = engine.lint(msg, register="commit")
        self.assertEqual((res["words"], res["sentences"]), (4, 1))
        self.assertEqual((res["words"], res["sentences"]), (lint["words"], lint["sentences"]))

    def test_rules(self):
        code, out, _ = run("rules", "--format", "json")
        self.assertEqual(len(set(r["id"] for r in json.loads(out))), 31)
        code, out, _ = run("rules", "--layer", "density")
        self.assertEqual(out.splitlines()[-1], "5 rules")
        self.assertEqual(run("rules", "--layer", "ai,style")[1].splitlines()[-1], "26 rules")

    def test_explain(self):
        code, out, _ = run("explain", "eai-07")
        self.assertEqual(code, 0)
        self.assertIn("id             EAI-07", out)
        self.assertIn("catches", out)
        self.assertEqual(json.loads(run("explain", "EDN-02", "--format", "json")[1])["id"], "EDN-02")
        self.assertEqual(run("explain", "AI-A1")[0], 2)

    def test_profiles(self):
        code, out, _ = run("profiles")
        self.assertEqual(out.splitlines()[-1], "4 registers, 10 genres")
        self.assertIn("howto      How-to guide (docs)", out)
        self.assertEqual(json.loads(run("profiles", "neutral", "--format", "json")[1])["ai_info"], True)
        commit = json.loads(run("profiles", "commit", "--format", "json")[1])
        self.assertEqual((commit["kind"], commit["genres"]), ("register", ["commit", "pr", "review"]))
        self.assertEqual(json.loads(run("profiles", "slack", "--format", "json")[1])["id"], "chat")
        self.assertEqual(sorted(json.loads(run("profiles", "--format", "json")[1])), ["genres", "registers"])
        self.assertEqual(run("profiles", "news")[0], 2)

    def test_genre(self):
        code, out, _ = run("lint", "-", "--genre", "tutorial", stdin=AI_TEXT)
        self.assertRegex(out.splitlines()[-1], r" · docs/howto \(argument\)$")
        self.assertRegex(run("lint", "-", stdin="Plain words here.\n")[1].splitlines()[-1], r" · neutral \(default\)$")
        self.assertEqual(json.loads(run("lint", "-", "--genre", "pr", "--format", "json", stdin=AI_TEXT)[1])["genre"], "pr")
        code, _, err = run("lint", "-", "--genre", "howtoo", stdin=AI_TEXT)
        self.assertEqual(code, 2)
        self.assertIn("unknown genre: howtoo (did you mean: howto;", err)
        code, _, err = run("lint", "-", "--register", "docs", "--genre", "chat", stdin=AI_TEXT)
        self.assertEqual(code, 2)
        self.assertIn("genre chat belongs to register neutral, not docs", err)

    def test_from_the_checkout(self):
        # the file path form, with -I so yontu comes from the scripts/yontu link
        script = os.path.join(EN, "scripts", "yontu_english")
        for argv in (["lint", "README.md"], ["rules", "--format", "json"]):
            r = subprocess.run([sys.executable, "-I", "-B", script] + argv, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, universal_newlines=True, cwd=ROOT)
            self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(json.loads(r.stdout)), 31)
        # the -m form (-E -s: like -I but keeps cwd on the path): cwd holds the scripts/yontu link
        r = subprocess.run([sys.executable, "-E", "-s", "-B", "-m", "yontu_english", "rules"], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, cwd=os.path.join(EN, "scripts"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[-1], "31 rules")


if __name__ == "__main__":
    unittest.main()
