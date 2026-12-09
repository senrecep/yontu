#!/usr/bin/env python3
"""Assert that the version strings of each package in the repository agree.

Usage: scripts/check-versions.py [--tag vX.Y.Z | --tag yontu-english-vX.Y.Z]

Two groups: yontu (the Turkish package) and yontu-english (only when
english/yontu-english/pyproject.toml exists). Each group must agree with itself; the
groups need not agree with each other. A tag picks its group by prefix ("v" for
yontu, "yontu-english-v" for yontu-english) and that group must equal it.
Exit 0 when everything agrees, 1 with a table otherwise, 2 for an unknown tag prefix.
Stdlib only; reads the files as text, so it works on Python 3.9+ without tomllib.
"""
import argparse
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _json(rel):
    return json.loads(_read(rel))


def _regex(rel, pattern):
    m = re.search(pattern, _read(rel), re.M)
    if not m:
        raise ValueError("no version found in %s" % rel)
    return m.group(1)


def _init(rel):
    return (rel + " __version__", _regex(rel, r'^__version__\s*=\s*"([^"]+)"'))


def _skill_copy(skill, package):
    """The generated copy of a skill under plugins/: its SKILL.md and its package's __init__.py."""
    return [_init("%s/scripts/%s/__init__.py" % (skill, package)),
            (skill + "/SKILL.md metadata.version", _regex(skill + "/SKILL.md", r'^  version:\s*"([^"]+)"'))]


EN = "english/yontu-english"
PREFIXES = (("yontu-english-v", "yontu-english"), ("v", "yontu"))


def collect():
    """Return {group: [(location, version)]} for every place a version is written."""
    market = _json(".claude-plugin/marketplace.json")
    server = _json("server.json")
    found = [
        ("pyproject.toml [project].version", _regex("pyproject.toml", r'^version\s*=\s*"([^"]+)"')),
        ("skills/yontu/scripts/yontu/__init__.py __version__",
         _regex("skills/yontu/scripts/yontu/__init__.py", r'^__version__\s*=\s*"([^"]+)"')),
    ]
    for name in ("yontu", "yontu-lite"):
        for rel in ("plugins/%s/.claude-plugin/plugin.json" % name, "plugins/%s/plugin.json" % name):
            found.append((rel + " version", _json(rel).get("version")))
        found += _skill_copy("plugins/%s/skills/yontu" % name, "yontu")
    found.append(_init("plugins/yontu-english/skills/yontu-english/scripts/yontu/__init__.py"))
    if "version" in market.get("metadata", {}):
        found.append((".claude-plugin/marketplace.json metadata.version", market["metadata"]["version"]))
    english = []
    for i, p in enumerate(market.get("plugins", [])):
        entry = (".claude-plugin/marketplace.json plugins[%d] (%s)" % (i, p.get("name")), p.get("version"))
        (english if p.get("name") == "yontu-english" else found).append(entry)
    has_en = os.path.exists(os.path.join(ROOT, EN, "pyproject.toml"))
    if not has_en:  # an English entry without the package is checked with yontu, so it shows
        found += english
        english = []
    found.append(("server.json version", server.get("version")))
    for i, p in enumerate(server.get("packages", [])):
        found.append(("server.json packages[%d].version" % i, p.get("version")))
    found.append(("gemini-extension.json version", _json("gemini-extension.json").get("version")))
    found.append(("skills/yontu/SKILL.md metadata.version",
                  _regex("skills/yontu/SKILL.md", r'^  version:\s*"([^"]+)"')))
    for rel in ("site/src/i18n/strings.ts", "site/src/components/Landing.astro"):
        if os.path.exists(os.path.join(ROOT, rel)):  # every marked line must agree
            vs = sorted(set(re.findall(r"(\d+\.\d+\.\d+)\b.*x-release-please-version", _read(rel))))
            found.append((rel + " x-release-please-version", ",".join(vs) or None))
    groups = {"yontu": found}
    if has_en:
        en_server = _json(EN + "/server.json")
        english = [
            (EN + "/pyproject.toml [project].version",
             _regex(EN + "/pyproject.toml", r'^version\s*=\s*"([^"]+)"')),
            (EN + "/scripts/yontu_english/__init__.py __version__",
             _regex(EN + "/scripts/yontu_english/__init__.py", r'^__version__\s*=\s*"([^"]+)"')),
            (EN + "/server.json version", en_server.get("version")),
        ] + [(EN + "/server.json packages[%d].version" % i, p.get("version"))
             for i, p in enumerate(en_server.get("packages", []))] + [
            (EN + "/SKILL.md metadata.version", _regex(EN + "/SKILL.md", r'^  version:\s*"([^"]+)"')),
            (EN + "/plugin/.claude-plugin/plugin.json version",
             _json(EN + "/plugin/.claude-plugin/plugin.json").get("version")),
            ("plugins/yontu-english/.claude-plugin/plugin.json version",
             _json("plugins/yontu-english/.claude-plugin/plugin.json").get("version")),
            (EN + "/plugin/plugin.json version", _json(EN + "/plugin/plugin.json").get("version")),
            ("plugins/yontu-english/plugin.json version",
             _json("plugins/yontu-english/plugin.json").get("version")),
        ] + _skill_copy("plugins/yontu-english/skills/yontu-english", "yontu_english") + english
    if english:
        groups["yontu-english"] = english
    return groups


def _report(found, expected, group):
    """0 when every location equals expected, else 1 with a table on stderr."""
    bad = [(loc, v) for loc, v in found if v != expected]
    if not bad:
        print("all %d versions are %s" % (len(found), expected))
        return 0
    width = max(len(loc) for loc, _ in found)
    print("%s version mismatch (expected %s):" % (group, expected), file=sys.stderr)
    for loc, v in found:
        print("  %-*s  %s%s" % (width, loc, v, "" if v == expected else "   <-- differs"), file=sys.stderr)
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", help="release tag: vX.Y.Z (yontu) or yontu-english-vX.Y.Z")
    args = ap.parse_args(argv)
    groups = collect()
    tagged, want = None, None
    if args.tag:
        for prefix, group in PREFIXES:
            if args.tag.startswith(prefix) and args.tag[len(prefix):][:1].isdigit():
                tagged, want = group, args.tag[len(prefix):]
                break
        else:
            print("unknown tag prefix: %s" % args.tag, file=sys.stderr)
            return 2
        if tagged not in groups:
            print("no %s package in this repository" % tagged, file=sys.stderr)
            return 2
    rc = 0
    for group, found in groups.items():
        expected = want if group == tagged else found[0][1]
        if len(groups) > 1:
            print("%s:" % group, flush=True)
        rc = max(rc, _report(found, expected, group))
    return rc


if __name__ == "__main__":
    sys.exit(main())
