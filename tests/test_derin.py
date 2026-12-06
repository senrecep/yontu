"""--deep: lexical richness math, the missing-zeyrek path, and the zeyrek figures when it is installed."""
import ast
import glob
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ortak import PKG, SCRIPTS

from yontu import cli, derin, mcp

# available() also refuses zeyrek before 0.2.0, which pip picks on Python 3.9
HAS_ZEYREK = derin.available()
METIN = ("Rapor geçen hafta incelenmiştir. Sonuçlar kurula sunuldu. Toplantıya gelen üyeler "
         "kararı onayladı. Hava bugün güzeldir.\n")


class Hesap(unittest.TestCase):
    """MATTR, MTLD and Yule's K on fixed lemma lists, worked out by hand."""

    TOKENS = "a b a c b a d e".split()

    def test_yules_k(self):
        # frequencies 3, 2, 1, 1, 1: sum i^2 V_i = 9 + 4 + 3 = 16, N = 8
        self.assertEqual(derin.yules_k(self.TOKENS), 10000.0 * (16 - 8) / 64)
        self.assertEqual(derin.yules_k(["a", "b", "c"]), 0.0)
        self.assertEqual(derin.yules_k([]), 0.0)

    def test_mattr(self):
        # windows of 4: 3, 3, 3, 4, 4 types
        self.assertAlmostEqual(derin.mattr(self.TOKENS, window=4), 17 / 20.0)
        self.assertAlmostEqual(derin.mattr(self.TOKENS), 5 / 8.0)  # shorter than 50: plain TTR
        self.assertEqual(derin.mattr([]), 0.0)
        long = ["k%d" % (i % 25) for i in range(100)]
        self.assertAlmostEqual(derin.mattr(long), 0.5)

    def test_mtld(self):
        # forward: TTR drops to 2/3 at the third token, one factor, the rest stays at 1
        self.assertEqual(derin.mtld(self.TOKENS), 8.0)
        self.assertEqual(derin.mtld(["a"] * 4), 2.0)
        # a partial factor: TTR 2/3 left over, (1 - 2/3) / (1 - 0.5) = 2/3, 3 / (2/3) = 4.5
        self.assertAlmostEqual(derin.mtld(["a", "b", "a"], ttr=0.5), 4.5)
        self.assertEqual(derin.mtld(["a", "b", "c"]), 3.0)
        self.assertEqual(derin.mtld([]), 0.0)


class ZeyrekYok(unittest.TestCase):
    """Without zeyrek, --deep stops with exit code 2 and one line naming the extra."""

    def setUp(self):
        self.saved = derin._analyzer
        derin._analyzer = None
        patcher = mock.patch.dict(sys.modules, {"zeyrek": None})  # import zeyrek raises ImportError
        patcher.start()
        self.addCleanup(patcher.stop)
        fd, self.path = tempfile.mkstemp(suffix=".md")
        os.close(fd)
        with io.open(self.path, "w", encoding="utf-8") as fh:
            fh.write(METIN)

    def tearDown(self):
        derin._analyzer = self.saved
        os.remove(self.path)

    def test_available(self):
        self.assertFalse(derin.available())

    def test_old_zeyrek(self):
        class MorphAnalyzer(object):  # 0.1.3 has no analyze_word
            pass
        with mock.patch.dict(sys.modules, {"zeyrek": mock.Mock(MorphAnalyzer=MorphAnalyzer)}):
            self.assertFalse(derin.available())

    def test_cli_exit_2(self):
        err, out = io.StringIO(), io.StringIO()
        with mock.patch("sys.stderr", err), mock.patch("sys.stdout", out):
            code = cli.main(["lint", self.path, "--deep"])
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "")
        lines = err.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn('pip install "yontu[deep]"', lines[0])

    def test_cli_without_deep_still_works(self):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(cli.main(["lint", self.path, "--format", "json"]), 0)
        self.assertNotIn("deep", json.loads(out.getvalue()))

    def test_mcp_tool_error(self):
        with self.assertRaises(mcp.ToolError) as cm:
            mcp.t_lint({"text": METIN, "deep": True})
        self.assertIn("yontu[deep]", str(cm.exception))
        with self.assertRaises(mcp.ToolError):
            mcp.t_lint({"text": METIN, "deep": "evet"})


def _eager_imports(tree):
    """Import nodes outside any function body: what runs when the module is imported."""
    stack, out = list(tree.body), []
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            out.append(node)
        stack.extend(ast.iter_child_nodes(node))
    return out


class TembelYukleme(unittest.TestCase):
    def test_zeyrek_imported_only_inside_a_function(self):
        # holds without zeyrek installed, where a failed eager import leaves no trace in sys.modules
        for path in glob.glob(os.path.join(PKG, "*.py")):
            with io.open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in _eager_imports(tree):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                for name in names:
                    self.assertNotIn(name.split(".")[0], ("zeyrek", "nltk"),
                                     "%s imports %s at module level" % (os.path.basename(path), name))
        with io.open(os.path.join(PKG, "derin.py"), encoding="utf-8") as fh:
            self.assertIn("import zeyrek", fh.read())  # the scan above would miss a rename

    def test_core_does_not_import_zeyrek(self):
        code = ("import sys; import yontu, yontu.cli, yontu.mcp, yontu.engine, yontu.derin; "
                "yontu.lint('Bu bir deneme.'); print('zeyrek' in sys.modules, 'nltk' in sys.modules)")
        env = dict(os.environ, PYTHONPATH=SCRIPTS)
        out = subprocess.run([sys.executable, "-c", code], env=env, stdout=subprocess.PIPE,
                             universal_newlines=True, check=True).stdout
        self.assertEqual(out.strip(), "False False")


@unittest.skipUnless(HAS_ZEYREK, "zeyrek is optional: pip install \"yontu[deep]\"")
class Derin(unittest.TestCase):
    def test_features(self):
        an = derin._get()
        self.assertEqual(derin._features(an, "incelenmiştir"), ("incelemek", True, False, True))
        self.assertFalse(derin._features(an, "alın")[1])  # passive imperative reading dropped
        lemma, passive, participle, verb = derin._features(an, "gelen")
        self.assertTrue(participle)
        self.assertFalse(verb)  # ge+lAn readings dropped
        self.assertTrue(derin._features(an, "güzeldir")[3])
        self.assertEqual(derin._features(an, "kitabı")[0], "kitap")
        self.assertEqual(derin._features(an, "gerekir")[3], True)  # verb and aorist participle

    def test_nominal_sentences_are_not_verb_final(self):
        # güller, kaya and barış also have verb readings
        res = cli.engine.lint("Masada iki kitap. Bahçede güller. Elimde bir kaya. Yolda barış.", deep=True)
        self.assertEqual(res["deep"]["verb_final_ratio"], 0.0)

    def test_lemma_choice(self):
        an = derin._get()
        self.assertEqual(derin._features(an, "sonuçlar")[0], "sonuç")  # not sonuçlamak
        self.assertEqual(derin._features(an, "kaydı")[0], "kayıt")  # not kaymak
        self.assertEqual(derin._features(an, "kaya")[0], "kaya")
        d = cli.engine.lint("Sonuç iyi. Sonuçlar iyi.", deep=True)["deep"]
        self.assertEqual((d["mattr"], d["yules_k"]), (0.5, 2500.0))

    def test_figures(self):
        res = cli.engine.lint(METIN, deep=True)
        d = res["deep"]
        self.assertEqual(d["analyzer"], "zeyrek")
        self.assertEqual(d["sentences"], 4)
        self.assertEqual(d["passive_ratio"], 0.5)  # incelenmiştir, sunuldu
        self.assertEqual(d["verb_final_ratio"], 1.0)
        self.assertEqual(d["participle_ratio"], round(2 / 15.0, 3))  # geçen, gelen
        # 15 different lemmas: richness at its ceiling
        self.assertEqual((d["mattr"], d["mtld"], d["yules_k"]), (1.0, 15.0, 0.0))
        self.assertNotIn("deep", cli.engine.lint(METIN))

    def test_cli_and_mcp(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write(METIN)
        self.addCleanup(os.remove, fh.name)
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(cli.main(["lint", fh.name, "--deep", "--format", "json"]), 0)
        self.assertIn("mtld", json.loads(out.getvalue())["deep"])
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(cli.main(["lint", fh.name, "--deep"]), 0)
        self.assertIn("derin · edilgen cümle 0,5", out.getvalue())
        self.assertIn("deep", mcp.t_lint({"text": METIN, "deep": True}))


if __name__ == "__main__":
    unittest.main()
