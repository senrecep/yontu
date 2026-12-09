#!/usr/bin/env python3
"""Build the self-contained plugin folders under plugins/ from the sources.

Each plugin folder must work on its own: the plugin directory, claude.ai sync, git-subdir
sources and zip uploads ship only that folder, and refuse symlinks that leave it. So the
skills and the yontu engine are copied in. The copies are generated, never edited by hand:
change skills/yontu or english/yontu-english, then run this script.

    python3 scripts/build-plugins.py           # rewrite the generated paths
    python3 scripts/build-plugins.py --check   # exit 1 if any generated path is stale

Hand-written files in plugins/yontu and plugins/yontu-lite (.claude-plugin/plugin.json, the
Agent Plugins plugin.json and mcp.json, hooks, .mcp.json, commands, README.md) are left alone. plugins/yontu-english is generated whole: its own files
come from english/yontu-english/plugin/.
"""
import filecmp
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN = "english/yontu-english"
ENGINE = "skills/yontu/scripts/yontu"
EN_SKILL = "plugins/yontu-english/skills/yontu-english"

# (source, destination), both relative to the repository root.
COPIES = [
    ("skills/yontu", "plugins/yontu/skills/yontu"),
    ("skills/yontu", "plugins/yontu-lite/skills/yontu"),
    (EN + "/SKILL.md", EN_SKILL + "/SKILL.md"),
    (EN + "/references", EN_SKILL + "/references"),
    (EN + "/scripts/yontu_english", EN_SKILL + "/scripts/yontu_english"),
    (ENGINE, EN_SKILL + "/scripts/yontu"),
]
# The English plugin's own files live in the English package, so a change to them is an
# English change for release-please; plugins/yontu-english is wholly generated.
for _rel in (".claude-plugin/plugin.json", "plugin.json", ".mcp.json", "mcp.json", "hooks", "com.openai",
             "com.github.copilot", "commands", "README.md"):
    COPIES.append((EN + "/plugin/" + _rel, "plugins/yontu-english/" + _rel))
for _name in ("yontu", "yontu-lite", "yontu-english"):
    COPIES.append(("LICENSE", "plugins/%s/LICENSE" % _name))
    COPIES.append(("site/public/icon.png", "plugins/%s/.claude-plugin/icon.png" % _name))

SKIP = ("__pycache__", ".DS_Store")


def _skip(name):
    return name in SKIP or name.endswith((".pyc", ".egg-info"))


def _ignore(_dir, names):
    return [n for n in names if _skip(n)]


def _files(top):
    """Relative paths of the files under top (or top itself), skipping caches."""
    if os.path.isfile(top):
        return {""}
    out = set()
    for cur, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if not _skip(d)]
        for f in files:
            if not _skip(f):
                out.add(os.path.relpath(os.path.join(cur, f), top))
    return out


def stale():
    """Generated destinations that differ from their source, as (dest, reason)."""
    out = []
    for src, dst in COPIES:
        s, d = os.path.join(ROOT, src), os.path.join(ROOT, dst)
        if not os.path.exists(d):
            out.append((dst, "missing"))
            continue
        if os.path.islink(d):
            out.append((dst, "is a symlink"))
            continue
        a, b = _files(s), _files(d)
        if a != b:
            extra = sorted(b - a)[:3]
            gone = sorted(a - b)[:3]
            out.append((dst, "files differ (extra %s, missing %s)" % (extra, gone)))
            continue
        for rel in sorted(a):
            sf, df = (os.path.join(s, rel), os.path.join(d, rel)) if rel else (s, d)
            if not filecmp.cmp(sf, df, shallow=False):
                out.append((dst, "content differs: %s" % (rel or os.path.basename(dst))))
                break
    return out


def build():
    for src, dst in COPIES:
        s, d = os.path.join(ROOT, src), os.path.join(ROOT, dst)
        if os.path.isdir(d) and not os.path.islink(d):
            shutil.rmtree(d)
        elif os.path.lexists(d):
            os.remove(d)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if os.path.isdir(s):
            # symlinks=False copies a link's target, so the folder holds real files only.
            shutil.copytree(s, d, symlinks=False, ignore=_ignore)
        else:
            shutil.copyfile(s, d)


def main(argv):
    if "--check" in argv:
        bad = stale()
        for dst, why in bad:
            print("stale: %s: %s" % (dst, why))
        if bad:
            print("run: python3 scripts/build-plugins.py")
            return 1
        return 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
