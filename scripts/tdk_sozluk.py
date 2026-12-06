#!/usr/bin/env python3
"""Build-time tool: derives circumflex pairs (zeka -> zekâ) from the headword index of the
TDK Güncel Türkçe Sözlük and writes them into rule DZ-09 of rules_tdk.json.

This is the only script in the project that uses the network, and it is never on the runtime
path. The full index is kept in .cache/tdk/ and is never committed; only the derived pairs and
the snapshot date go into the repository.

  python3 scripts/tdk_sozluk.py --indir            fetch the index into .cache/tdk/gts-YYYYMMDD.json
  python3 scripts/tdk_sozluk.py [--dizin FILE]     report pairs added and removed against DZ-09
  python3 scripts/tdk_sozluk.py --yaz [--dizin F]  write the pairs and the snapshot date

Without --dizin the newest .cache/tdk/gts-*.json is used.
"""
import argparse
import datetime
import glob
import io
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = os.path.join(ROOT, "skills", "yontu", "scripts", "yontu", "data", "rules_tdk.json")
CACHE = os.path.join(ROOT, ".cache", "tdk")
URL = "https://sozluk.gov.tr/data/autocomplete.json"
RULE_ID = "DZ-09"
STRIP = str.maketrans("âîûÂÎÛ", "aiuAIU")
# Common endings: a stripped form that is a headword plus one of these is a real word of its own
# (askeri: asker + -i), so the pair is dropped. shortcut: no full morphology, see ROADMAP --deep.
SUFFIXES = sorted(set(
    "i ı u ü yi yı yu yü si sı su sü a e ya ye na ne da de ta te dan den tan ten in ın un ün "
    "nin nın nun nün im ım um üm ler lar li lı lu lü lik lık luk lük ci cı cu cü çi çı çu çü "
    "ce ca çe ça siz sız suz süz le la yle yla leri ları ki".split()), key=len, reverse=True)
SOFT = {"b": "p", "c": "ç", "d": "t", "ğ": "k", "g": "k"}


def fetch(dest_dir=CACHE, today=None):
    """Download the headword index once. Returns the path written."""
    today = today or datetime.date.today().isoformat()
    req = urllib.request.Request(URL, headers={"User-Agent": "yontu-build/0.1"})
    for attempt in range(4):
        try:
            body = urllib.request.urlopen(req, timeout=120).read()
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(15 * (attempt + 1))
    items = json.loads(body.decode("utf-8"))
    assert items and all("madde" in x for x in items), "unexpected index shape"
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, "gts-%s.json" % today.replace("-", ""))
    with open(path, "wb") as fh:
        fh.write(body)
    return path


def headwords(items):
    """Single-word, lower case headwords (proper names, phrases and letters left out)."""
    out = set()
    for x in items:
        w = x["madde"].strip()
        if w and re.fullmatch(r"[a-zçğıöşüâîû]+", w):
            out.add(w)
    return out


def _stems(stem):
    """The stem as written, unsoftened (kitab- kitap) and with a dropped vowel put back
    (nefs- nefis, akd- akit) or a doubled consonant made single (fenn- fen)."""
    out = [stem]
    if len(stem) >= 3 and stem[-1] == stem[-2]:
        out.append(stem[:-1])  # fenn- fen, hakk- hak
    if stem[-1] in SOFT:
        out.append(stem[:-1] + SOFT[stem[-1]])
    if len(stem) >= 3 and not re.search("[aeıioöuüâîû]", stem[-2:]):
        for last in set((stem[-1], SOFT.get(stem[-1], stem[-1]))):
            out.extend(stem[:-1] + v + last for v in "ıiuü")
    return out


def _inflected(s, plain):
    for suf in SUFFIXES:
        stem = s[:-len(suf)]
        if s.endswith(suf) and len(stem) >= 2 and any(x in plain for x in _stems(stem)):
            return True
    return False


def derive(items, taken=()):
    """Returns (pairs, dropped). pairs maps the form without the circumflex to the headword.
    dropped maps a reason to the sorted keys left out for it:
      headword  the stripped form is a headword itself (kar / kâr)
      inflected the stripped form is a headword plus a common ending (askeri / askerî)
      prefix    a plain headword starts with it, so the suffix match would hit that word
      taken     another rule already handles the form
    The report also lists kept keys that equal a headword ending in a vowel plus -n (halen:
    hale + n, "your halo"), whose suffixed forms need an exclude in the rule.
    """
    words = headwords(items)
    circ = set(w for w in words if re.search("[âîû]", w))
    plain = words - circ
    stripped = set(w.translate(STRIP) for w in circ)
    pairs, dropped = {}, {"headword": [], "inflected": [], "prefix": [], "taken": []}
    for w in sorted(circ):
        s = w.translate(STRIP)
        if s in taken:
            why = "taken"
        elif s in plain:
            why = "headword"
        elif _inflected(s, plain):
            why = "inflected"
        elif any(h != s and h.startswith(s) and h not in stripped for h in plain):
            why = "prefix"
        else:
            pairs[s] = w
            continue
        dropped[why].append(s)
    return pairs, dropped


def map_keys(rules, skip=RULE_ID):
    return set(k for r in rules if r.get("kind") == "map" and r["id"] != skip for k in r["map"])


def diff(old, new):
    added = sorted(k for k in new if k not in old)
    removed = sorted(k for k in old if k not in new)
    changed = sorted(k for k in new if k in old and old[k] != new[k])
    return added, removed, changed


def write(data, pairs, date):
    rule = next(r for r in data["rules"] if r["id"] == RULE_ID)
    rule["map"] = dict(sorted(pairs.items()))
    rule["source"] = "gts, %s dizini (%s); TDK Yazım Kılavuzu, Düzeltme İşareti" % (date, URL)
    data["snapshot"] = {"source": URL, "date": date}
    with io.open(RULES, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--indir", action="store_true", help="fetch the index into .cache/tdk/")
    ap.add_argument("--dizin", help="index file (default: newest .cache/tdk/gts-*.json)")
    ap.add_argument("--yaz", action="store_true", help="write DZ-09 and the snapshot date")
    args = ap.parse_args(argv)
    if args.indir:
        print("wrote", fetch())
        return 0
    path = args.dizin or (sorted(glob.glob(os.path.join(CACHE, "gts-*.json"))) or [None])[-1]
    if not path:
        print("no index: run with --indir first", file=sys.stderr)
        return 2
    m = re.search(r"gts-(\d{4})(\d\d)(\d\d)\.json$", path)
    date = "-".join(m.groups()) if m else datetime.date.today().isoformat()
    with io.open(path, encoding="utf-8") as fh:
        items = json.load(fh)
    with io.open(RULES, encoding="utf-8") as fh:
        data = json.load(fh)
    old = next(r for r in data["rules"] if r["id"] == RULE_ID)["map"]
    pairs, dropped = derive(items, map_keys(data["rules"]))
    plain = headwords(items)
    review = sorted(k for k in pairs if k.endswith("n") and k[:-1] in plain
                    and re.search("[aeıioöuü]$", k[:-1]))
    added, removed, changed = diff(old, pairs)
    print("index %s: %d headwords, %d pairs" % (os.path.basename(path), len(items), len(pairs)))
    for why, keys in dropped.items():
        print("dropped %-9s %4d  %s" % (why, len(keys), " ".join(keys[:12])))
    print("check   %4d  %s  (headword + -n: does the rule exclude its suffixed forms?)"
          % (len(review), " ".join(review)))
    for name, keys in (("added", added), ("removed", removed), ("changed", changed)):
        print("%-7s %4d  %s" % (name, len(keys), " ".join(keys)))
    if args.yaz:
        write(data, pairs, date)
        print("wrote", os.path.relpath(RULES, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
