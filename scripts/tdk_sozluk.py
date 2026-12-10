#!/usr/bin/env python3
"""Build-time tool: derives pairs from the headword index of the TDK Güncel Türkçe Sözlük and
writes them into two rules of rules_tdk.json: DZ-09, circumflex (zeka -> zekâ), and BK-23,
compounds TDK writes apart (veritabanı -> veri tabanı). With --fiil it writes the verb stems
of the index into data/fiiller.json, which YZ-10 and ST-41 read (gelicem -> gel-).

This is the only script in the project that uses the network, and it is never on the runtime
path. The full index is kept in .cache/tdk/ and is never committed; only the derived pairs and
the snapshot date go into the repository.

  python3 scripts/tdk_sozluk.py --indir            fetch the index into .cache/tdk/gts-YYYYMMDD.json
  python3 scripts/tdk_sozluk.py [--dizin FILE]     report pairs added and removed per rule
  python3 scripts/tdk_sozluk.py --yaz [--dizin F]  write both rules and the snapshot date
  python3 scripts/tdk_sozluk.py --fiil [--dizin F] write data/fiiller.json only

Without --dizin the newest .cache/tdk/gts-*.json is used.
"""
import argparse
import bisect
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
VERBS = os.path.join(ROOT, "skills", "yontu", "scripts", "yontu", "data", "fiiller.json")
CACHE = os.path.join(ROOT, ".cache", "tdk")
URL = "https://sozluk.gov.tr/data/autocomplete.json"
RULE_ID = "DZ-09"
COMPOUND_ID = "BK-23"
STRIP = str.maketrans("âîûÂÎÛ", "aiuAIU")
# Common endings: a stripped form that is a headword plus one of these is a real word of its own
# (askeri: asker + -i), so the pair is dropped. shortcut: no full morphology, see ROADMAP --deep.
SUFFIXES = sorted(set(
    "i ı u ü yi yı yu yü si sı su sü a e ya ye na ne da de ta te dan den tan ten in ın un ün "
    "nin nın nun nün im ım um üm ler lar li lı lu lü lik lık luk lük ci cı cu cü çi çı çu çü "
    "ce ca çe ça siz sız suz süz le la yle yla leri ları ki".split()), key=len, reverse=True)
# Verb endings, for compounds whose joined form is a verb stem plus an ending (boşal-an).
VERB_SUFFIXES = ("r an en ar er ır ir ur ür dı di du dü tı ti tu tü mış miş muş müş ma me mak "
                 "mek acak ecek ınca ince ıp ip up üp arak erek ken ıl il ul ül ın in "
                 "ıcı ici ucu ücü yıcı yici yucu yücü ış iş uş üş yış yiş yuş yüş").split()
# A possessive on a noun, then a case ending: tamtam-ı-na, gözer-im-i.
POSSESSIVE = "ı i u ü sı si su sü ım im um üm ın in un ün".split()
AFTER_POSSESSIVE = ("na ne nı ni nın nin nda nde ndan nden nla nle yla yle "
                    "ı i u ü a e da de dan den la le z").split()
# A locative or past copula on a noun, or a tense on a verb, then a person or copula ending:
# ön-de-yim, özel-di-ler, kabak-ta-dır, işe-r-im.
FIRST_NOUN = "a e ya ye da de ta te dan den tan ten dı di du dü tı ti".split()
PAST = "dı di du dü tı ti".split()  # dil-den-di-ler: a past copula between the two
FIRST_VERB = ("r ar er ır ir ur ür dı di du dü tı ti mış miş muş müş acak ecek").split()
PERSON = ("yım yim yum yüm yız yiz yuz yüz ım im um üm ız iz uz üz sın sin sun sün "
          "dır dir dur dür tır tir tur tür lar ler m n k").split()
VOWELS = "aeıioöuüâîû"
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


def _starts_another(k, sorted_words, allowed=()):
    """Some headword other than k (and not in allowed) starts with k."""
    i = bisect.bisect_left(sorted_words, k)
    while i < len(sorted_words) and sorted_words[i].startswith(k):
        if sorted_words[i] != k and sorted_words[i] not in allowed:
            return True
        i += 1
    return False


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
    ordered = sorted(plain)
    pairs, dropped = {}, {"headword": [], "inflected": [], "prefix": [], "taken": []}
    for w in sorted(circ):
        s = w.translate(STRIP)
        if s in taken:
            why = "taken"
        elif s in plain:
            why = "headword"
        elif _inflected(s, plain):
            why = "inflected"
        elif _starts_another(s, ordered, stripped):
            why = "prefix"
        else:
            pairs[s] = w
            continue
        dropped[why].append(s)
    return pairs, dropped


def attested(pairs, texts):
    """Pairs whose joined form starts a word in texts, or whose two words appear in a row
    (the second may carry an ending). texts are iterables of lower-case words."""
    words, follow = set(), {}
    for toks in texts:
        words.update(toks)
        for a, b in zip(toks, toks[1:]):
            follow.setdefault(a, set()).add(b)
    ordered = sorted(words)
    keep = {}
    for k, v in pairs.items():
        i = bisect.bisect_left(ordered, k)
        a, b = v.split(" ")
        if (i < len(ordered) and ordered[i].startswith(k)) or any(
                x.startswith(b) for x in follow.get(a, ())):
            keep[k] = v
    return keep


def corpus_words(dirs):
    """Lower-case word lists of every text in the given corpus directories (their
    manifest.tsv as in docs/calibration.md). Read locally, never written anywhere."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import calibrate
    low = str.maketrans("Iİ", "ıi")
    for d in dirs:
        karsi = "model" in io.open(os.path.join(d, "manifest.tsv"), encoding="utf-8").readline()
        for row in calibrate.read_manifest(d, karsi=karsi):
            yield re.findall(r"[^\W\d_]+", row["text"].translate(low).lower())


BACK = set("aıouâû")
FRONT = set("eiöüî")
HARD = set("çfhkpsşt")


def _fits(stem, e):
    """Rough harmony for a noun ending: back or front vowel like the stem's last vowel,
    y and n buffers only after a vowel, a bare vowel only after a consonant, t- after a
    voiceless consonant (ilk-e not ilk-a, ada-ya, kitap-ta)."""
    vowels = [c for c in stem if c in BACK or c in FRONT]
    ev = [c for c in e if c in BACK or c in FRONT]
    if vowels and ev and (vowels[-1] in BACK) != (ev[0] in BACK):
        return False
    after_vowel = stem[-1] in VOWELS
    if e[0] in "yn" and e[0] != e[-1] and not after_vowel:
        return False
    if e[0] in VOWELS and after_vowel:
        return False
    if e[0] in "dt" and (e[0] == "t") != (stem[-1] in HARD):
        return False
    return True


def _partial_split(k, nouns, verbs):
    """k is a stem plus the start of an ending (arama-l: aramalar; boşal-an: boşalan), or
    plus one ending and the start of a person ending (ön-de-yi: öndeyim; işe-r-i: işerim)."""
    ends = SUFFIXES + VERB_SUFFIXES
    for i in range(2, len(k)):
        stem, rest = k[:i], k[i:]
        if stem not in nouns and stem not in verbs:
            continue
        if any(e.startswith(rest) for e in ends):
            return True
        if stem in nouns:
            poss = POSSESSIVE + (["m", "n", "mız", "miz", "muz", "müz", "nız", "niz", "nuz", "nüz"]
                                 if stem[-1] in VOWELS else [])  # bira-n-da
            for e in poss:
                if not _fits(stem, e):
                    continue
                tail = rest[len(e):]
                if rest.startswith(e) and tail and any(x.startswith(tail) for x in AFTER_POSSESSIVE):
                    return True
        if stem in verbs:  # el-iş-i: a verbal noun or participle with its own ending
            for e in VERB_SUFFIXES:
                tail = rest[len(e):]
                if (rest.startswith(e) and tail and not (tail[0] == "y" and e[-1] not in VOWELS)
                        and any(x.startswith(tail) for x in POSSESSIVE + ["a", "e", "ya", "ye"])):
                    return True
        firsts = (FIRST_NOUN if stem in nouns else []) + (FIRST_VERB if stem in verbs else [])
        for e in firsts:
            if e in FIRST_NOUN and stem in nouns and stem not in verbs and not _fits(stem, e):
                continue
            tail = rest[len(e):]
            if not (rest.startswith(e) and tail) or (tail[0] == "y" and e[-1] not in VOWELS):
                continue  # ön-de-yim but gül-er-iz: y joins only after a vowel
            if any(x.startswith(tail) for x in PERSON):
                return True
            for c in PAST:
                if tail.startswith(c) and len(tail) > len(c) and any(
                        x.startswith(tail[len(c):]) for x in PERSON):
                    return True
    return False


def derive_compounds(items, taken=(), rewritten=()):
    """Returns (pairs, dropped) for two-word headwords written joined: veritabanı maps to
    "veri tabanı". Reasons as in derive(); inflected also covers a stem plus the start of an
    ending (aramal: arama + -lar, boşalan: boşal- + -an)."""
    words = headwords(items)
    stripped = set(w.translate(STRIP) for w in words)
    verbs = set(w[:-3] for w in words if w.endswith(("mak", "mek")))
    # words TDK writes joined inside a longer headword (vızvız böceği): never split them
    ordered = sorted(words)
    inner = set(t for x in items if " " in x["madde"].strip() for t in x["madde"].split())
    pairs, dropped = {}, {"headword": [], "inflected": [], "prefix": [], "taken": []}
    for x in items:
        w = x["madde"].strip()
        if not re.fullmatch(r"[a-zçğıöşüâîû]+ [a-zçğıöşüâîû]+", w):
            continue
        k = w.replace(" ", "")
        if k in taken or k.translate(STRIP) in taken or any(t in rewritten for t in w.split()):
            why = "taken"  # another rule handles the form or would rewrite a word of it (yada)
        elif k in words or k.translate(STRIP) in stripped or k in inner:
            why = "headword"
        elif _inflected(k, words) or _partial_split(k, words, verbs):
            why = "inflected"
        elif _starts_another(k, ordered):
            why = "prefix"
        else:
            pairs[k] = w
            continue
        dropped[why].append(k)
    for keys in dropped.values():
        keys.sort()
    return pairs, dropped


def map_keys(rules, skip=RULE_ID, rights=True):
    """Forms another map rule handles: its keys, and (rights) its right forms as one word."""
    out = set()
    for r in rules:
        if r.get("kind") == "map" and r["id"] != skip:
            out.update(r["map"])
            if rights:
                out.update(v for v in r["map"].values() if " " not in v)
    return out


def diff(old, new):
    added = sorted(k for k in new if k not in old)
    removed = sorted(k for k in old if k not in new)
    changed = sorted(k for k in new if k in old and old[k] != new[k])
    return added, removed, changed


SECTIONS = {RULE_ID: "Düzeltme İşareti", COMPOUND_ID: "Birleşik Kelimelerin Yazılışı"}


def write(data, rules, date):
    """rules maps a rule id to its new pairs."""
    for rid, pairs in rules.items():
        rule = next(r for r in data["rules"] if r["id"] == rid)
        rule["map"] = dict(sorted(pairs.items()))
        rule["source"] = "gts, %s dizini (%s); TDK Yazım Kılavuzu, %s" % (date, URL, SECTIONS[rid])
    data["snapshot"] = {"source": URL, "date": date}
    with io.open(RULES, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def verb_stems(items):
    """Returns (stems, skip). stems: the single-word -mAk headwords without -mAk (gel, bekle,
    kaldırıl). skip: headwords that ozel.spoken_future would read as a future written as said
    (sağlıcakla); YZ-10 and ST-41 leave them and their inflected forms alone."""
    sys.path.insert(0, os.path.join(ROOT, "skills", "yontu", "scripts"))
    from yontu import ozel
    words = headwords(items)
    stems = sorted(w[:-3] for w in words if len(w) > 3 and w.endswith(("mak", "mek")))
    saved, ozel._verbs = ozel._verbs, (frozenset(stems), ())
    try:
        skip = sorted(w for w in words if ozel.spoken_future(w))
    finally:
        ozel._verbs = saved
    return stems, skip


def write_verbs(stems, skip, date):
    data = {"note": "Generated by scripts/tdk_sozluk.py --fiil; do not edit. Verb stems for "
                    "YZ-10 and ST-41 (ozel.spoken_future).",
            "source": "gts, %s dizini (%s)" % (date, URL),
            "haric": skip, "kokler": " ".join(stems)}
    with io.open(VERBS, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--indir", action="store_true", help="fetch the index into .cache/tdk/")
    ap.add_argument("--dizin", help="index file (default: newest .cache/tdk/gts-*.json)")
    ap.add_argument("--yaz", action="store_true", help="write both rules and the snapshot date")
    ap.add_argument("--derlem", action="append", default=[],
                    help="corpus directory; BK-23 keeps only pairs seen in these texts")
    ap.add_argument("--fiil", action="store_true", help="write data/fiiller.json only")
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
    if args.fiil:
        stems, skip = verb_stems(items)
        write_verbs(stems, skip, date)
        print("wrote %s: %d stems, %d skipped headwords: %s"
              % (os.path.relpath(VERBS, ROOT), len(stems), len(skip), " ".join(skip)))
        return 0
    with io.open(RULES, encoding="utf-8") as fh:
        data = json.load(fh)
    plain = headwords(items)
    print("index %s: %d headwords" % (os.path.basename(path), len(items)))
    new = {}
    for rid in (RULE_ID, COMPOUND_ID):
        old = next(r for r in data["rules"] if r["id"] == rid)["map"]
        taken = map_keys(data["rules"], rid)
        if rid == RULE_ID:
            pairs, dropped = derive(items, taken)
        else:
            pairs, dropped = derive_compounds(items, taken, map_keys(data["rules"], rid, False))
            if args.derlem:
                seen = attested(pairs, corpus_words(args.derlem))
                dropped["unseen"] = sorted(k for k in pairs if k not in seen)
                pairs = seen
            else:  # without corpora keep the committed selection
                dropped["unseen"] = sorted(k for k in pairs if k not in old)
                pairs = dict((k, v) for k, v in pairs.items() if k in old)
        new[rid] = pairs
        review = sorted(k for k in pairs if k.endswith("n") and k[:-1] in plain
                        and re.search("[aeıioöuü]$", k[:-1]))
        added, removed, changed = diff(old, pairs)
        print("%s: %d pairs" % (rid, len(pairs)))
        for why, keys in dropped.items():
            print("  dropped %-9s %5d  %s" % (why, len(keys), " ".join(keys[:12])))
        print("  check   %5d  %s  (headword + -n: does the rule exclude its suffixed forms?)"
              % (len(review), " ".join(review[:40])))
        for name, keys in (("added", added), ("removed", removed), ("changed", changed)):
            print("  %-7s %5d  %s" % (name, len(keys), " ".join(keys[:40])))
    if args.yaz:
        write(data, new, date)
        print("wrote", os.path.relpath(RULES, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
