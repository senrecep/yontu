#!/usr/bin/env python3
"""Measure how often each rule fires on a local corpus of human Turkish text.

Usage:
  scripts/calibrate.py --derlem DIR --sayim
      texts and words per register and part, no linting
  scripts/calibrate.py --derlem DIR --cikti docs/calibration/tr-YYYYMMDD-SHA.json
      run every rule and write the aggregate counts
  scripts/calibrate.py --derlem DIR --bolum gelistirme --sinir 0.5
      list non-tdk rule and register pairs whose published level rate is above the limit

DIR holds the texts and a manifest.tsv with the columns
path, register, lang, source, license, date, sha256, native.
The output holds counts only: no finding text, no match, no file content.
docs/calibration.md defines every measure. Developer tool only; not part of the package.
"""
import argparse
import collections
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "yontu", "scripts"))
import yontu  # noqa: E402
from yontu import engine, profiller  # noqa: E402

COLUMNS = ("path", "register", "lang", "source", "license", "date", "sha256", "native")
CUTOFF = "2022-11-30"  # ChatGPT release: later text may be model-written
PARTS = ("gelistirme", "ayrilmis")
SCHEMA = 1


def part(sha):
    """Held-out part for 3 in 10 texts, fixed by the content hash."""
    return "ayrilmis" if int(sha, 16) % 10 < 3 else "gelistirme"


def read_manifest(corpus):
    """Rows of DIR/manifest.tsv, checked. Raises ValueError on the first bad row."""
    path = os.path.join(corpus, "manifest.tsv")
    with io.open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("manifest.tsv: missing columns: %s" % ", ".join(missing))
        rows = list(reader)
    regs = profiller.registers()
    seen = set()
    for n, row in enumerate(rows, 2):
        where = "manifest.tsv:%d" % n
        for c in COLUMNS:
            row[c] = (row[c] or "").strip()
        for c in ("path", "register", "lang", "source", "license", "date", "sha256"):
            if not row[c]:
                raise ValueError("%s: empty %s" % (where, c))
        if row["register"] not in regs:
            raise ValueError("%s: unknown register %s" % (where, row["register"]))
        if row["lang"] != "tr":
            raise ValueError("%s: lang %s, this engine measures tr only" % (where, row["lang"]))
        try:  # the regex keeps 3.11+ from accepting 20210101 or 2021-W01-1, which 3.9 refuses
            day = re.match(r"\d{4}-\d{2}-\d{2}\Z", row["date"]) and \
                datetime.date.fromisoformat(row["date"]).isoformat()
        except ValueError:
            day = None
        if not day:
            raise ValueError("%s: date %s is not YYYY-MM-DD" % (where, row["date"]))
        if day >= CUTOFF:
            raise ValueError("%s: date %s is not before %s" % (where, day, CUTOFF))
        full = os.path.join(corpus, row["path"])
        with open(full, "rb") as fh:
            data = fh.read()
        sha = hashlib.sha256(data).hexdigest()
        if sha != row["sha256"].lower():
            raise ValueError("%s: sha256 does not match %s" % (where, row["path"]))
        if sha in seen:
            raise ValueError("%s: same text listed twice (%s)" % (where, row["path"]))
        seen.add(sha)
        row["text"] = data.decode("utf-8")
        row["part"] = part(sha)
    return rows


def raw_counts(text, register):
    """Measure (a): every rule run directly, without level resolution or lint() filters."""
    text, _ = engine._lf(text)
    reg, tur, _ = profiller.resolve(register, None, text, None)
    ctx = engine.Context(text, reg, tur, {})
    engine.lang_units(ctx)
    return collections.Counter(
        {r.id: len(engine._run_rule(r, ctx)) for r in engine.all_rules()})


def percentile(values, p):
    """Nearest-rank percentile; 0 for an empty list."""
    if not values:
        return 0.0
    s = sorted(values)
    return s[max(0, int(math.ceil(p / 100.0 * len(s))) - 1)]


def per1k(n, words):
    return round(1000.0 * n / words, 4) if words else 0.0


def _commit():
    try:
        out = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                      stderr=subprocess.DEVNULL)
        return out.decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def measure(rows):
    """Aggregate counts for every rule, register and part. Holds no text."""
    groups = collections.defaultdict(list)
    for row in rows:
        groups[(row["register"], row["part"])].append(row)
    corpus, rules = {}, {}
    for r in engine.all_rules():
        rules[r.id] = {"layer": r.layer, "evidence": r.evidence, "level": r.level,
                       "registers": {}}
    for (reg, prt), docs in sorted(groups.items()):
        words = 0
        raw, linted, published = (collections.Counter() for _ in range(3))
        rates = collections.defaultdict(list)
        for row in docs:
            res = engine.lint(row["text"], register=reg)
            words += res["words"]
            raw_doc = raw_counts(row["text"], reg)
            raw.update(raw_doc)
            for f in res["findings"]:
                linted[f["id"]] += 1
                if f["level"] in ("warning", "error"):
                    published[f["id"]] += 1
            for rid in rules:
                rates[rid].append(per1k(raw_doc[rid], res["words"]))
        corpus.setdefault(reg, {})[prt] = {"texts": len(docs), "words": words}
        for rid, entry in rules.items():
            entry["registers"].setdefault(reg, {})[prt] = {
                "raw": raw[rid], "raw_1k": per1k(raw[rid], words),
                "p50": percentile(rates[rid], 50), "p95": percentile(rates[rid], 95),
                "p99": percentile(rates[rid], 99),
                "lint": linted[rid], "published": published[rid],
                "published_1k": per1k(published[rid], words)}
    return {"schema": SCHEMA, "yontu": yontu.__version__, "commit": _commit(),
            "corpus": corpus, "kurallar": rules}


def over_limit(result, prt, limit):
    """(rule, register, rate) outside tdk whose published level rate in part prt is above limit."""
    out = []
    for rid, entry in sorted(result["kurallar"].items()):
        if entry.get("layer") == "tdk":  # real mistakes in human text; tdk rules are fixed, not lowered
            continue
        for reg, parts in sorted(entry["registers"].items()):
            cell = parts.get(prt)
            if cell and cell["published_1k"] > limit:
                out.append((rid, reg, cell["published_1k"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--derlem", required=True, metavar="DIR", help="corpus directory")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sayim", action="store_true", help="count texts and words only")
    g.add_argument("--cikti", metavar="PATH", help="write the measurement JSON")
    g.add_argument("--sinir", type=float, metavar="N",
                   help="list non-tdk pairs above N published warnings or errors per 1,000 words")
    ap.add_argument("--bolum", choices=PARTS, default="gelistirme", help="part for --sinir")
    args = ap.parse_args(argv)
    try:
        rows = read_manifest(args.derlem)
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print("calibrate: %s" % e, file=sys.stderr)
        return 2
    if args.sayim:
        counts = collections.defaultdict(lambda: [0, 0])
        for row in rows:
            c = counts[(row["register"], row["part"])]
            c[0] += 1
            c[1] += len(engine.Context(engine._lf(row["text"])[0], None, None, {}).words)
        for (reg, prt), (n, w) in sorted(counts.items()):
            print("%s\t%s\t%d texts\t%d words" % (reg, prt, n, w))
        return 0
    result = measure(rows)
    if args.cikti:
        with io.open(args.cikti, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        print("wrote %d texts to %s" % (len(rows), args.cikti))
        return 0
    lines = over_limit(result, args.bolum, args.sinir)
    for rid, reg, rate in lines:
        print("%s\t%s\t%.3f" % (rid, reg, rate))
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
