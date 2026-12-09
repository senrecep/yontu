"""Shipped integration files: valid JSON, consistent versions, install.sh dry run."""
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from ortak import ROOT, yontu

INSTALL = os.path.join(ROOT, "scripts", "install.sh")
EN = os.path.join(ROOT, "english", "yontu-english")
if os.path.join(EN, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(EN, "scripts"))

try:
    import yontu_english  # noqa: E402
except ImportError:  # English package absent or SEAM mismatch; tests_en reports the mismatch
    yontu_english = None
HAS_EN = yontu_english is not None


def load(path):
    with io.open(path, encoding="utf-8") as fh:
        return json.load(fh)


def description(path):
    """The folded `description: >-` value of a SKILL.md front matter, joined into one line."""
    with io.open(path, encoding="utf-8") as fh:
        rows = fh.read().split("\n---\n", 1)[0].split("\n")
    start = rows.index("description: >-") + 1
    end = next(i for i in range(start, len(rows)) if not rows[i].startswith("  "))
    return " ".join(r.strip() for r in rows[start:end])


def shipped_json():
    files = glob.glob(os.path.join(ROOT, "integrations", "*", "*.json"))
    files += [os.path.join(ROOT, p) for p in (
        "gemini-extension.json", "server.json",
        os.path.join(".claude-plugin", "marketplace.json"),
        os.path.join(".well-known", "agent-skills", "index.json"))]
    files += glob.glob(os.path.join(ROOT, "plugins", "*", ".claude-plugin", "plugin.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", ".mcp.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", "plugin.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", "mcp.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", "hooks", "hooks.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", "com.openai", "hooks", "hooks.json"))
    files += glob.glob(os.path.join(ROOT, "plugins", "*", "com.github.copilot", "hooks", "hooks.json"))
    if os.path.isdir(EN):
        files.append(os.path.join(EN, "server.json"))
    return sorted(files)


class Files(unittest.TestCase):
    def test_json_valid(self):
        files = shipped_json()
        self.assertGreater(len(files), 15)
        for path in files:
            with self.subTest(path=os.path.relpath(path, ROOT)):
                self.assertIsInstance(load(path), dict)

    def test_versions_match(self):
        v = yontu.__version__
        for name in ("yontu", "yontu-lite"):
            self.assertEqual(load(os.path.join(ROOT, "plugins", name, ".claude-plugin", "plugin.json"))["version"], v)
        self.assertEqual(load(os.path.join(ROOT, "gemini-extension.json"))["version"], v)
        server = load(os.path.join(ROOT, "server.json"))
        self.assertEqual(server["version"], v)
        self.assertEqual(server["packages"][0]["version"], v)

    @unittest.skipUnless(HAS_EN, "English package not present")
    def test_versions_match_english(self):
        v = yontu_english.__version__
        server = load(os.path.join(EN, "server.json"))
        self.assertEqual(server["version"], v)
        self.assertEqual(server["packages"][0]["version"], v)
        with io.open(os.path.join(EN, "SKILL.md"), encoding="utf-8") as fh:
            self.assertRegex(fh.read(), r'(?m)^  version:\s*"%s"' % re.escape(v))
        with io.open(os.path.join(EN, "pyproject.toml"), encoding="utf-8") as fh:
            self.assertRegex(fh.read(), r'(?m)^version = "%s"$' % re.escape(v))

    def test_server_json(self):
        server = load(os.path.join(ROOT, "server.json"))
        self.assertLessEqual(len(server["description"]), 100)
        self.assertRegex(server["name"], r"^io\.github\.[^/]+/yontu$")
        pkg = server["packages"][0]
        self.assertEqual((pkg["registryType"], pkg["identifier"]), ("pypi", "yontu"))
        self.assertEqual(pkg["transport"], {"type": "stdio"})
        self.assertEqual([a["value"] for a in pkg["packageArguments"]], ["mcp"])

    @unittest.skipUnless(HAS_EN, "English package not present")
    def test_server_json_english(self):
        server = load(os.path.join(EN, "server.json"))
        self.assertLessEqual(len(server["description"]), 100)
        self.assertRegex(server["name"], r"^io\.github\.[^/]+/yontu-english$")
        pkg = server["packages"][0]
        self.assertEqual((pkg["registryType"], pkg["identifier"]), ("pypi", "yontu-english"))
        self.assertEqual(pkg["transport"], {"type": "stdio"})
        self.assertEqual([a["value"] for a in pkg["packageArguments"]], ["mcp"])

    @unittest.skipUnless(HAS_EN, "English package not present")
    def test_english_plugin_entry(self):
        plugins = load(os.path.join(ROOT, ".claude-plugin", "marketplace.json"))["plugins"]
        entry = next(p for p in plugins if p["name"] == "yontu-english")
        self.assertEqual(entry["source"], "./plugins/yontu-english")
        self.assertEqual(entry["version"], yontu_english.__version__)
        # plugin.json is the manifest: components in the entry would be ignored or conflict
        for key in ("skills", "mcpServers", "hooks", "strict"):
            self.assertNotIn(key, entry)
        plug = os.path.join(ROOT, "plugins", "yontu-english")
        self.assertEqual(load(os.path.join(plug, ".claude-plugin", "plugin.json"))["version"],
                         yontu_english.__version__)
        script = "${CLAUDE_PLUGIN_ROOT}/skills/yontu-english/scripts/yontu_english"
        self.assertEqual(load(os.path.join(plug, ".mcp.json"))["mcpServers"]["yontu-english"]["args"],
                         [script, "mcp"])
        hooks = load(os.path.join(plug, "hooks", "hooks.json"))["hooks"]
        self.assertEqual(list(hooks), ["PostToolUse", "Stop"])
        # one command string: Codex drops args and fills the placeholder into the string
        hook = hooks["PostToolUse"][0]["hooks"][0]
        self.assertNotIn("args", hook)
        self.assertEqual(hook["command"], 'python3 "%s" hook --format claude --event post-edit' % script)
        stop = hooks["Stop"][0]
        self.assertNotIn("matcher", stop)
        self.assertEqual(stop["hooks"][0]["command"], 'python3 "%s" hook --format claude --event stop' % script)
        # the plugin carries its own copy of yontu, as real files
        engine = os.path.join(plug, "skills", "yontu-english", "scripts", "yontu")
        self.assertFalse(os.path.islink(engine))
        self.assertTrue(os.path.isfile(os.path.join(engine, "__init__.py")))

    def test_every_marketplace_entry_is_a_plugin_folder(self):
        for entry in load(os.path.join(ROOT, ".claude-plugin", "marketplace.json"))["plugins"]:
            with self.subTest(name=entry["name"]):
                self.assertEqual(entry["source"], "./plugins/" + entry["name"])
                manifest = load(os.path.join(ROOT, "plugins", entry["name"], ".claude-plugin", "plugin.json"))
                self.assertEqual(manifest["name"], entry["name"])
                self.assertEqual(manifest["version"], entry["version"])
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "plugins", entry["name"], "README.md")))

    def test_agent_plugins_manifest(self):
        # Agent Plugins 1.0 (agent-plugins.org): a closed plugin.json and an mcp.json whose
        # servers name their transport. Codex, Cursor, VS Code and Kiro read this form
        ap = "https://agent-plugins.org/schemas/1.0.0/"
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        for name in ("yontu", "yontu-lite", "yontu-english"):
            with self.subTest(name=name):
                plug = os.path.join(ROOT, "plugins", name)
                claude = load(os.path.join(plug, ".claude-plugin", "plugin.json"))
                root = load(os.path.join(plug, "plugin.json"))
                self.assertLessEqual(set(root), allowed)
                self.assertEqual(root["$schema"], ap + "plugin.schema.json")
                for key in set(root) - {"$schema", "extensions"}:
                    self.assertEqual(root[key], claude[key], key)
                # Codex reads a root manifest's hooks only through its com.openai extension. Its
                # copy names ${PLUGIN_ROOT}: `npx plugins -t codex` rewrites ${CLAUDE_PLUGIN_ROOT}
                # to ${CODEX_PLUGIN_ROOT}, which Codex does not set
                hooks = os.path.join(plug, "hooks", "hooks.json")
                ours = os.path.join(plug, "com.openai", "hooks", "hooks.json")
                if not os.path.isfile(hooks):
                    self.assertNotIn("extensions", root)
                    self.assertFalse(os.path.exists(ours))
                else:
                    self.assertEqual(root["extensions"],
                                     {"com.openai": {"hooks": "./com.openai/hooks/hooks.json"}})
                    with io.open(hooks, encoding="utf-8") as a, io.open(ours, encoding="utf-8") as b:
                        self.assertEqual(b.read(), a.read().replace("${CLAUDE_PLUGIN_ROOT}", "${PLUGIN_ROOT}"))
                # VS Code and Copilot CLI read a root manifest's hooks and commands only from
                # com.github.copilot/, in Copilot's hook format: the post-edit hook alone, as in
                # integrations/copilot (no stop output reaches the model there)
                copilot = os.path.join(plug, "com.github.copilot")
                if not os.path.isfile(hooks):
                    self.assertFalse(os.path.exists(copilot))
                else:
                    post = load(hooks)["hooks"]["PostToolUse"][0]["hooks"][0]
                    spec = load(os.path.join(copilot, "hooks", "hooks.json"))
                    self.assertEqual(spec, {"version": 1, "hooks": {"postToolUse": [{
                        "type": "command",
                        "command": post["command"].replace("${CLAUDE_PLUGIN_ROOT}", "${PLUGIN_ROOT}")
                                                  .replace("--format claude", "--format copilot"),
                        "env": {"PLUGIN_ROOT": "${PLUGIN_ROOT}"},
                        "timeoutSec": post["timeout"]}]}})
                    cmds, theirs = os.path.join(plug, "commands"), os.path.join(copilot, "commands")
                    self.assertEqual(sorted(os.listdir(theirs)), sorted(os.listdir(cmds)))
                    for n in os.listdir(cmds):
                        with io.open(os.path.join(cmds, n), encoding="utf-8") as a, \
                                io.open(os.path.join(theirs, n), encoding="utf-8") as b:
                            self.assertEqual(b.read(), a.read().replace("${CLAUDE_PLUGIN_ROOT}", "${PLUGIN_ROOT}"))
                legacy = os.path.join(plug, ".mcp.json")
                if not os.path.isfile(legacy):
                    self.assertFalse(os.path.exists(os.path.join(plug, "mcp.json")))
                    continue
                mcp = load(os.path.join(plug, "mcp.json"))
                self.assertEqual(set(mcp), {"$schema", "mcpServers"})
                self.assertEqual(mcp["$schema"], ap + "mcp.schema.json")
                old = load(legacy)["mcpServers"]
                self.assertEqual(set(mcp["mcpServers"]), set(old))
                for server, cfg in mcp["mcpServers"].items():
                    self.assertEqual(cfg["type"], "stdio")
                    self.assertEqual(cfg["command"], old[server]["command"])
                    self.assertEqual(cfg["args"], [a.replace("${CLAUDE_PLUGIN_ROOT}", "${PLUGIN_ROOT}")
                                                   for a in old[server]["args"]])

    def test_plugin_folders_are_current_and_hold_no_links(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build-plugins.py"), "--check"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(out.returncode, 0, out.stdout.decode("utf-8"))
        links = [os.path.join(cur, n) for cur, dirs, files in os.walk(os.path.join(ROOT, "plugins"))
                 for n in dirs + files if os.path.islink(os.path.join(cur, n))]
        self.assertEqual(links, [])

    def test_english_hook_files(self):
        # each agent's English twin runs yontu-english only, so both can be merged side by side
        twins = {"codex/hooks.english.json": ["PostToolUse", "Stop"],
                 "gemini-cli/hooks.settings.english.json": ["AfterTool", "AfterAgent"],
                 "cursor/hooks.english.json": ["postToolUse"],
                 "copilot/hooks.english.json": ["postToolUse"]}
        for name, events in twins.items():
            with self.subTest(name=name):
                data = load(os.path.join(ROOT, "integrations", name))
                self.assertEqual(list(data["hooks"]), events)
                flat = json.dumps(data)
                self.assertIn("yontu-english hook", flat)
                self.assertNotRegex(flat, r"(?<![-\w])yontu hook")
                if "Stop" in events or "AfterAgent" in events:
                    self.assertIn("--event stop", flat)
                else:
                    self.assertNotIn("--event stop", flat)
        gemini = load(os.path.join(ROOT, "integrations", "gemini-cli", "hooks.settings.english.json"))
        for blocks in gemini["hooks"].values():
            for h in blocks[0]["hooks"]:
                self.assertEqual(h["name"], "yontu-english")
        anti = load(os.path.join(ROOT, "integrations", "antigravity", "hooks.english.json"))
        self.assertEqual(list(anti), ["yontu-english"])
        self.assertIs(anti["yontu-english"]["enabled"], False)
        cmd = anti["yontu-english"]["Stop"][0]["command"]
        self.assertEqual(cmd, "YONTU_ENGLISH_STOP_MODE=block yontu-english hook --format antigravity --event stop")

    def test_mcp_configs_start_the_server(self):
        found = {"yontu": 0, "yontu-english": 0}
        for path in shipped_json():
            data = load(path)
            for key in ("mcpServers", "servers", "context_servers", "mcp"):
                for name in found:
                    entry = (data.get(key) or {}).get(name)
                    if entry:
                        found[name] += 1
                        flat = json.dumps(entry)
                        self.assertIn('"mcp"', flat, path)
                        self.assertIn(name, flat, path)
        self.assertGreaterEqual(found["yontu"], 10)
        # only Gemini CLI and OpenCode get an English JSON file (plan 04 step 9); Codex is TOML
        self.assertGreaterEqual(found["yontu-english"], 2)
        with io.open(os.path.join(ROOT, "integrations", "codex", "config.english.toml"), encoding="utf-8") as fh:
            toml = fh.read()
        self.assertIn("[mcp_servers.yontu-english]", toml)
        self.assertIn('command = "yontu-english"', toml)
        self.assertIn('args = ["mcp"]', toml)

    def test_skill_descriptions(self):
        skills = glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md"))
        self.assertTrue(skills)
        for path in skills + [os.path.join(EN, "SKILL.md")]:
            with self.subTest(path=os.path.relpath(path, ROOT)):
                self.assertLess(len(description(path)), 1024)  # the agent skill spec limit
        first = description(os.path.join(ROOT, "skills", "yontu", "SKILL.md")).split(". ", 1)[0]
        self.assertIn("Türkçe", first)
        self.assertIn("English", description(os.path.join(EN, "SKILL.md")).split(". ", 1)[0])
        # second stage (plan 04 step 13): each description names the other skill
        self.assertIn("yontu-english", description(os.path.join(ROOT, "skills", "yontu", "SKILL.md")))
        self.assertRegex(description(os.path.join(EN, "SKILL.md")), r"\byontu skill\b")

    def test_well_known_index(self):
        base = os.path.join(ROOT, ".well-known", "agent-skills")
        entries = load(os.path.join(base, "index.json"))["skills"]
        self.assertEqual([e["name"] for e in entries], ["yontu", "yontu-english"][:1 + HAS_EN])
        for e in entries:
            with self.subTest(skill=e["name"]):
                folder = os.path.join(base, e["name"])
                want = ["SKILL.md"] + sorted(
                    os.path.relpath(p, folder).replace(os.sep, "/") for p in
                    glob.glob(os.path.join(folder, "references", "**", "*.md"), recursive=True))
                self.assertEqual(sorted(e["files"]), sorted(want))
                self.assertLess(len(e["description"]), 1024)
        if HAS_EN:
            self.assertEqual(os.path.realpath(os.path.join(base, "yontu-english")), os.path.realpath(EN))
            self.assertEqual(entries[1]["description"], description(os.path.join(EN, "SKILL.md")))

    def test_no_em_dash(self):
        for path in shipped_json() + glob.glob(os.path.join(ROOT, "integrations", "*", "*.md")):
            with io.open(path, encoding="utf-8") as fh:
                self.assertNotIn("\u2014", fh.read(), path)


@unittest.skipIf(os.name == "nt" or not shutil.which("sh") or not shutil.which("zip"), "POSIX shell, zip")
@unittest.skipUnless(HAS_EN, "English package not present")
class EnglishSkillZip(unittest.TestCase):
    def test_zip_runs_offline_with_this_commits_yontu(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        out = os.path.join(tmp, "ye.zip")
        subprocess.run(["sh", os.path.join(ROOT, "scripts", "package-skill.sh"), "--skill", "yontu-english",
                        out], check=True, stdout=subprocess.PIPE)
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            z.extractall(tmp)
        self.assertIn("yontu-english/SKILL.md", names)
        self.assertIn("yontu-english/scripts/yontu/__init__.py", names)
        for bad in ("pyproject.toml", "CHANGELOG.md", "README.md", "server.json", "egg-info",
                    "__pycache__", ".pyc",
                    "/dist/", "/build/", "/plugin/"):
            self.assertFalse([n for n in names if bad in n], bad)
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        run = lambda *a: subprocess.run([sys.executable, "-I"] + list(a), cwd=tmp, env=env, check=True,
                                        stdout=subprocess.PIPE).stdout.decode("utf-8").strip()
        self.assertEqual(run("yontu-english/scripts/yontu_english", "--version"),
                         "yontu-english " + yontu_english.__version__)
        got = run("-c", "import sys; sys.path.insert(0, 'yontu-english/scripts'); import yontu; "
                        "print(yontu.__version__, yontu.__file__)")
        with io.open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as fh:
            want = re.search(r'(?m)^version = "([^"]+)"$', fh.read()).group(1)
        version, path = got.split(" ", 1)
        self.assertEqual(version, want)
        self.assertTrue(os.path.realpath(path).startswith(os.path.realpath(tmp)), path)

    def test_pypi_readme_carries_the_registry_marker(self):
        # the MCP Registry checks PyPI ownership with this comment
        with io.open(os.path.join(EN, "README.md"), encoding="utf-8") as fh:
            self.assertIn("<!-- mcp-name: io.github.senrecep/yontu-english -->", fh.read())
        with io.open(os.path.join(EN, "pyproject.toml"), encoding="utf-8") as fh:
            self.assertIn('readme = "README.md"', fh.read())


class Sdist(unittest.TestCase):
    def test_tests_stay_out_of_the_sdist(self):
        # setuptools adds tests/test_*.py to the sdist on its own, but they cannot run there:
        # fixtures, scripts/ and contracts/ are not in it
        with io.open(os.path.join(ROOT, "MANIFEST.in"), encoding="utf-8") as fh:
            self.assertIn("prune tests", fh.read().splitlines())


@unittest.skipIf(os.name == "nt" or not shutil.which("sh") or not shutil.which("zip"), "POSIX shell, zip")
class BuildLeftovers(unittest.TestCase):
    def test_egg_info_stays_out_of_zip_and_copy(self):
        # `python -m build` writes yontu.egg-info into skills/yontu/scripts
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        root, home = os.path.join(tmp, "repo"), os.path.join(tmp, "home")
        shutil.copytree(os.path.join(ROOT, "skills", "yontu"), os.path.join(root, "skills", "yontu"),
                        ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
        os.makedirs(os.path.join(root, "scripts"))
        for name in ("package-skill.sh", "install.sh"):
            shutil.copy(os.path.join(ROOT, "scripts", name), os.path.join(root, "scripts", name))
        egg = os.path.join(root, "skills", "yontu", "scripts", "yontu.egg-info")
        os.makedirs(egg)
        with io.open(os.path.join(egg, "PKG-INFO"), "w") as fh:
            fh.write(u"Name: yontu\n")
        out = os.path.join(tmp, "y.zip")
        subprocess.run(["sh", os.path.join(root, "scripts", "package-skill.sh"), out], check=True,
                       stdout=subprocess.PIPE)
        with zipfile.ZipFile(out) as z:
            self.assertFalse([n for n in z.namelist() if "egg-info" in n])
        os.makedirs(home)
        p = subprocess.run(["sh", os.path.join(root, "scripts", "install.sh"), "--claude", "--copy",
                            "--apply"], env=dict(os.environ, HOME=home), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        dest = os.path.join(home, ".claude", "skills", "yontu")
        self.assertTrue(os.path.isfile(os.path.join(dest, "SKILL.md")))
        self.assertFalse(os.path.exists(os.path.join(dest, "scripts", "yontu.egg-info")))


@unittest.skipIf(os.name == "nt" or not shutil.which("sh"), "POSIX shell")
class Install(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = dict(os.environ, HOME=self.home)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def sh(self, *args, **kw):
        p = subprocess.run([kw.get("shell", "sh"), INSTALL] + list(args), env=self.env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8")

    def test_syntax(self):
        for shell in ("sh", "dash"):
            if shutil.which(shell):
                p = subprocess.run([shell, "-n", INSTALL])
                self.assertEqual(p.returncode, 0, shell)

    def test_dry_run_changes_nothing(self):
        shells = ["sh"] + (["dash"] if shutil.which("dash") else [])
        for shell in shells:
            code, out, _ = self.sh("--all", "--copy", "--force", shell=shell)
            self.assertEqual(code, 0, out)
            self.assertIn("Dry run", out)
            for part in (".claude/skills/yontu", ".agents/skills/yontu", ".cursor/skills/yontu",
                         ".gemini/skills/yontu", ".gemini/config/skills/yontu",
                         ".hermes/skills/yontu"):
                self.assertIn(os.path.join(self.home, part), out)
            self.assertEqual(os.listdir(self.home), [])

    def test_existing_target_is_kept(self):
        dest = os.path.join(self.home, ".claude", "skills", "yontu")
        os.makedirs(dest)
        code, out, _ = self.sh("--claude", "--claude")
        self.assertEqual(code, 1)
        self.assertEqual(out.count("claude:"), 1)
        self.assertIn("--force", out)
        self.assertTrue(os.path.isdir(dest))

    def test_usage_errors(self):
        self.assertEqual(self.sh()[0], 2)
        self.assertEqual(self.sh("--apply")[0], 2)
        self.assertEqual(self.sh("--bogus")[0], 2)
        code, out, _ = self.sh("--help")
        self.assertEqual(code, 0)
        self.assertIn("--antigravity", out)
        self.assertIn("--profile", out)
        self.assertEqual(self.sh("--claude", "--profile")[0], 2)
        self.assertEqual(self.sh("--claude", "--profile", "huge")[0], 2)
        self.assertEqual(self.sh("--claude", "--profile=")[0], 2)

    def test_english_skill(self):
        code, out, _ = self.sh("--skill", "yontu-english", "--claude", "--copy", "--profile", "full")
        self.assertEqual(code, 0, out)
        self.assertIn(os.path.join(self.home, ".claude", "skills", "yontu-english"), out)
        self.assertIn("cp -RL " + EN + " ", out)
        self.assertIn("YONTU_ENGLISH_MCP_TOOLS=full", out)
        self.assertIn("all 9", out)
        # --copy: the MCP hint runs the copy, and the plugin is offered instead of the folder
        dest = os.path.join(self.home, ".claude", "skills", "yontu-english")
        self.assertIn('python3 "' + os.path.join(dest, "scripts", "yontu_english") + '" mcp', out)
        self.assertNotIn('python3 "' + EN, out)
        self.assertIn("instead of this skill folder, not with it", out)
        self.assertIn("or the skill is listed twice", out)
        out = self.sh("--claude", "--copy", "--profile", "full")[1]
        self.assertIn('python3 "' + os.path.join(self.home, ".claude", "skills", "yontu", "scripts", "yontu") + '" mcp', out)
        code, out, _ = self.sh("--skill=yontu-english", "--all", "--profile=full")
        self.assertEqual(code, 0, out)
        for name in ("codex/config.english.toml", "gemini-cli/settings.english.json",
                     "codex/hooks.english.json", "cursor/hooks.english.json",
                     "gemini-cli/hooks.settings.english.json", "antigravity/hooks.english.json"):
            self.assertIn(name, out)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "integrations", name)), name)
        self.assertEqual(os.listdir(self.home), [])
        self.assertEqual(self.sh("--skill", "nope", "--claude")[0], 2)
        self.assertEqual(self.sh("--claude", "--skill")[0], 2)
        # the default skill keeps its cp -R
        self.assertIn("cp -R " + os.path.join(ROOT, "skills", "yontu") + " ", self.sh("--claude", "--copy")[1])

    @unittest.skipUnless(HAS_EN, "English package not present")
    def test_english_copy_runs_without_yontu_installed(self):
        code, out, _ = self.sh("--skill", "yontu-english", "--claude", "--copy", "--apply")
        self.assertEqual(code, 0, out)
        dest = os.path.join(self.home, ".claude", "skills", "yontu-english")
        self.assertFalse(os.path.islink(os.path.join(dest, "scripts", "yontu")))
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(dest, "scripts", "yontu_english"), "--version"],
                           cwd=self.home, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.decode("utf-8").strip(), "yontu-english " + yontu_english.__version__)

    def test_profiles(self):
        code, out, _ = self.sh("--codex")
        self.assertEqual(code, 0)
        self.assertIn("Profile: lite", out)
        self.assertNotIn("mcp:", out)
        code, out, _ = self.sh("--codex", "--profile", "standard")
        self.assertEqual(code, 0)
        self.assertIn("hook: codex/hooks.json", out)
        self.assertNotIn("mcp:", out)
        code, out, _ = self.sh("--all", "--profile=full")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("  mcp:  "), 6)
        for name in ("codex/config.toml", "cursor/mcp.json", "gemini-cli/settings.json",
                     "antigravity/mcp_config.json", "hermes/config.yaml",
                     "codex/hooks.json", "cursor/hooks.json", "gemini-cli/hooks.settings.json",
                     "antigravity/hooks.json"):
            self.assertIn(name, out)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "integrations", name)), name)
        self.assertEqual(os.listdir(self.home), [])


if __name__ == "__main__":
    unittest.main()
