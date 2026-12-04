#!/usr/bin/env python3
"""Show how findings on the test fixtures and the docs change between two runs.

Usage:
  scripts/lang-diff.py --save PATH      lint the fixtures and store the findings
  scripts/lang-diff.py --against PATH   lint again and print what was added, dropped
                                        or changed level, by rule id

Developer tool only; not part of the package. Exit 0 when there is no difference, 1 when there is, 2 when the baseline cannot be read.
"""
import argparse
import collections
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "yontu", "scripts"))
from yontu import engine  # noqa: E402


def _files():
    fx = os.path.join(ROOT, "tests", "fixtures")
    out = sorted(glob.glob(os.path.join(fx, "insan", "*.md")))
    out += sorted(glob.glob(os.path.join(fx, "ai-metin-*.md")))
    out += sorted(glob.glob(os.path.join(fx, "sadakat", "*")))
    out.append(os.path.join(ROOT, "README.tr.md"))
    # English documents: Turkish rules must stay silent on them
    en = ["README.md", "AGENTS.md", "CONTRIBUTING.md", "ROADMAP.md", "PRODUCT.md"]
    out += [os.path.join(ROOT, f) for f in en if os.path.exists(os.path.join(ROOT, f))]
    out += sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
    return out + sorted(glob.glob(os.path.join(ROOT, "integrations", "**", "*.md"), recursive=True))


def _register(path):
    # insan/blog-2.md is register "blog", the same rule as tests/ortak.py insan()
    if os.sep + "insan" + os.sep in path:
        return re.sub(r"-\d+$", "", os.path.basename(path)[:-3])
    return None


def run():
    """{relative path: [[id, level, start, end], ...]} for every fixture."""
    out = {}
    for path in _files():
        with io.open(path, encoding="utf-8") as fh:
            text = fh.read()
        res = engine.lint(text, register=_register(path))
        out[os.path.relpath(path, ROOT)] = sorted(
            [f["id"], f["level"], f["start"], f["end"]] for f in res["findings"])
    return out


def diff(old, new):
    """Lines of the form '+ file ID level', '- file ID level', '~ file ID a->b'."""
    lines = []
    for name in sorted(set(old) | set(new)):
        a = collections.Counter(tuple(f) for f in old.get(name, []))
        b = collections.Counter(tuple(f) for f in new.get(name, []))
        gone, added = sorted((a - b).elements()), sorted((b - a).elements())
        # the same finding at the same place with another level is a level change
        for f in list(gone):
            same = [g for g in added if (g[0], g[2], g[3]) == (f[0], f[2], f[3])]
            if same:
                gone.remove(f)
                added.remove(same[0])
                lines.append("~ %s %s %s->%s @%d" % (name, f[0], f[1], same[0][1], f[2]))
        lines += ["- %s %s %s @%d" % (name, f[0], f[1], f[2]) for f in gone]
        lines += ["+ %s %s %s @%d" % (name, f[0], f[1], f[2]) for f in added]
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--save", metavar="PATH")
    g.add_argument("--against", metavar="PATH")
    args = ap.parse_args(argv)
    now = run()
    if args.save:
        with io.open(args.save, "w", encoding="utf-8") as fh:
            json.dump(now, fh, ensure_ascii=False, indent=1)
        print("saved %d files to %s" % (len(now), args.save))
        return 0
    try:
        with io.open(args.against, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError) as e:
        print("cannot read baseline: %s" % e, file=sys.stderr)
        return 2
    lines = diff(old, now)
    for line in lines:
        print(line)
    by_rule = collections.Counter((ln[0], ln.split()[2]) for ln in lines)
    if lines:
        print("\n" + ", ".join("%s%s x%d" % (s, r, n) for (s, r), n in sorted(by_rule.items())))
    else:
        print("no difference")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
