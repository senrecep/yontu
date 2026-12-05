"""The yontu-english package skeleton and its seam with yontu (contracts/README.md)."""
import ast
import importlib
import os
import re
import subprocess
import sys
import unittest

from ortak_en import EN, PKG, ROOT, contract_table, read, version
import yontu
import yontu_english

# Not in the allowlist table: the seam's own version, covered by its SEAM_API section.
_SEAM_NAMES = ("yontu.SEAM_API",)


def _pin():
    """(lower, upper) of the yontu requirement in english/yontu-english/pyproject.toml."""
    m = re.search(r'"yontu>=([0-9.]+),<([0-9.]+)"', read("english", "yontu-english", "pyproject.toml"))
    return m.group(1), m.group(2)


def _seam_first_release():
    return dict((int(r[0]), r[1]) for r in contract_table("SEAM_API"))[yontu_english.REQUIRED_SEAM]


def _sources():
    for cur, dirs, files in os.walk(PKG):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in sorted(files):
            if name.endswith(".py"):
                path = os.path.join(cur, name)
                with open(path, encoding="utf-8") as fh:
                    yield os.path.relpath(path, ROOT), ast.parse(fh.read(), path)


def yontu_imports(tree):
    """Every yontu name a module imports, as dotted names. `import yontu...` is reported as
    the module itself, so it never passes: a module object would let any name through."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names if a.name.split(".")[0] == "yontu"]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module \
                and node.module.split(".")[0] == "yontu":
            out += [node.module + "." + a.name for a in node.names]
    return out


class Paket(unittest.TestCase):
    def test_version(self):
        self.assertRegex(yontu_english.__version__, r"^\d+\.\d+\.\d+$")
        m = re.search(r'^version\s*=\s*"([^"]+)"', read("english", "yontu-english", "pyproject.toml"), re.M)
        self.assertEqual(m.group(1), yontu_english.__version__)

    def test_cli_version_from_the_checkout(self):
        # -I: no PYTHONPATH and no user site, so yontu comes from the scripts/yontu link
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(EN, "scripts", "yontu_english"),
                            "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "yontu-english " + yontu_english.__version__)

    @unittest.skipIf(os.name == "nt", "git symlink")
    def test_scripts_yontu_links_to_the_one_copy(self):
        # the plugin cache, the skill zip and install.sh --copy resolve this link into files
        link = os.path.join(EN, "scripts", "yontu")
        self.assertTrue(os.path.islink(link))
        self.assertEqual(os.readlink(link), "../../../skills/yontu/scripts/yontu")
        self.assertEqual(os.path.realpath(link), os.path.realpath(os.path.dirname(yontu.__file__)))
        # explicit packages keep the link's yontu out of the yontu-english wheel
        self.assertIn('packages = ["yontu_english", "yontu_english.skill"]',
                      read("english", "yontu-english", "pyproject.toml"))

    def test_clone_without_symlinks_falls_back_to_the_sibling(self):
        # core.symlinks=false turns scripts/yontu into a text file; a checkout still runs
        import shutil
        import tempfile
        tmp = tempfile.mkdtemp()
        try:
            scripts = os.path.join(tmp, "english", "yontu-english", "scripts")
            shutil.copytree(os.path.join(EN, "scripts", "yontu_english"), os.path.join(scripts, "yontu_english"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            with open(os.path.join(scripts, "yontu"), "w") as f:
                f.write("../../../skills/yontu/scripts/yontu")
            os.makedirs(os.path.join(tmp, "skills", "yontu"))
            os.symlink(os.path.join(ROOT, "skills", "yontu", "scripts"), os.path.join(tmp, "skills", "yontu", "scripts"))
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(scripts, "yontu_english"), "--version"],
                               cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.decode("utf-8").strip(), "yontu-english " + yontu_english.__version__)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_license_is_a_copy_of_the_root_license(self):
        # setuptools>=77 rejects license-files outside the project, so the package keeps a copy
        self.assertEqual(read("english", "yontu-english", "LICENSE"), read("LICENSE"))
        self.assertIn('license-files = ["LICENSE"]', read("english", "yontu-english", "pyproject.toml"))

    def test_seam_matches(self):
        self.assertEqual(yontu_english.REQUIRED_SEAM, yontu.SEAM_API)

    def test_seam_mismatch_names_the_package_to_upgrade(self):
        old = yontu.SEAM_API
        try:
            for seam, name in ((old + 1, "Upgrade yontu-english."), (old - 1, "Upgrade yontu.")):
                yontu.SEAM_API = seam
                with self.assertRaises(ImportError) as cm:
                    importlib.reload(yontu_english)
                self.assertIn(name, str(cm.exception))
        finally:
            yontu.SEAM_API = old
            importlib.reload(yontu_english)

    def test_pin_lower_bound_is_the_newest_release_it_needs(self):
        # the SEAM_API release or the largest "Since" of an imported name, whichever is newer
        since = dict((r[0], r[2]) for r in contract_table("Allowlist"))
        used = set(n for _, tree in _sources() for n in yontu_imports(tree))
        need = max([version(_seam_first_release())] + [version(since[n]) for n in used if n in since])
        lower, upper = _pin()
        self.assertEqual(version(lower), need)
        self.assertEqual(upper, "1")

    def test_imports_from_yontu_are_allowlisted(self):
        allowed = set(r[0] for r in contract_table("Allowlist")) | set(_SEAM_NAMES)
        found = set()
        for rel, tree in _sources():
            names = yontu_imports(tree)
            self.assertEqual([n for n in names if n not in allowed], [], rel)
            found.update(names)
        self.assertIn("yontu.SEAM_API", found)  # the scan sees the package's own imports

    def test_scan_rejects_private_and_module_imports(self):
        bad = "import yontu\nimport yontu.textutil\nfrom yontu import engine\nfrom yontu.textutil import tr_lower\n"
        allowed = set(r[0] for r in contract_table("Allowlist"))
        names = yontu_imports(ast.parse(bad))
        self.assertEqual(len(names), 4)
        self.assertFalse(allowed.intersection(names))

    def test_pin_covers_every_imported_since(self):
        since = dict((r[0], r[2]) for r in contract_table("Allowlist"))
        since.update((n, _seam_first_release()) for n in _SEAM_NAMES)
        used = set(n for _, tree in _sources() for n in yontu_imports(tree))
        lower = version(_pin()[0])
        for name in used:
            self.assertGreaterEqual(lower, version(since[name]), name)

    def test_no_own_language_split(self):
        # the language of a sentence comes from yontu.lang_report only (contracts/README.md)
        for rel, tree in _sources():
            defs = [n.name for n in ast.walk(tree)
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            for name in ("share", "english", "_english_spans"):
                self.assertNotIn(name, defs, rel)


if __name__ == "__main__":
    unittest.main()
