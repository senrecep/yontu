#!/usr/bin/env python3
"""Measure how often each rule fires on a local corpus of human Turkish or English text.

Usage:
  scripts/calibrate.py --derlem DIR --sayim
      texts and words per register and part, no linting
  scripts/calibrate.py --derlem DIR --cikti docs/calibration/tr-YYYYMMDD-SHA.json
      run every rule and write the aggregate counts
  scripts/calibrate.py --derlem DIR --karsi DIR2 --cikti OUT.json
      the measurement JSON with the separation of every rule (measure c)
  scripts/calibrate.py --derlem DIR --bolum gelistirme --sinir 0.5
      list non-tdk rule and register pairs whose published level rate is above the limit
  scripts/calibrate.py --derlem DIR --tdk-ornek DIR/tdk-ornek.tsv
      at most 30 tdk findings per rule for a person to label; written under DIR only
  scripts/calibrate.py --derlem DIR --cikti OUT.json --tdk-etiket DIR/tdk-ornek.tsv
      the measurement JSON with the precision of each labelled tdk rule
  scripts/calibrate.py --derlem DIR --karsi DIR2 --kural ID,ID --kor-paket DIR/kor
      a shuffled blind review package and its key; written under DIR only
  scripts/calibrate.py --kor-sonuc DIR/kor/anahtar/anahtar.tsv --etiket A.tsv --etiket B.tsv
      precision per rule and Krippendorff's alpha, as JSON on stdout

DIR holds the texts and a manifest.tsv with the columns
path, register, lang, source, license, date, sha256, native.
lang picks the engine: tr is yontu, en is yontu English. One manifest holds one language;
en rows need native yes or no. --tdk-ornek and --tdk-etiket are tr only.
A counter corpus (--karsi) has the columns path, register, lang, model, date, prompt, sha256.
The measurement JSON holds counts only: no finding text, no match, no file content.
Only --tdk-ornek and --kor-paket write corpus text, and only inside the corpus directory.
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
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "yontu", "scripts"))
import yontu  # noqa: E402
from yontu import engine, profiller  # noqa: E402

COLUMNS = ("path", "register", "lang", "source", "license", "date", "sha256", "native")
COUNTER_COLUMNS = ("path", "register", "lang", "model", "date", "prompt", "sha256")
PROMPTS = os.path.join(ROOT, "docs", "calibration", "prompts")
TDK_SAMPLE = 30  # labelled findings per tdk rule
TDK_LABELS = ("gercek", "yanlis")  # a real mistake, a false alarm
SAMPLE_COLUMNS = ("ornek", "kural", "path", "start", "end", "match", "baglam", "etiket")
CUTOFF = "2022-11-30"  # ChatGPT release: later text may be model-written
PARTS = ("gelistirme", "ayrilmis")
SCHEMA = 1


def part(sha):
    """Held-out part for 3 in 10 texts, fixed by the content hash."""
    return "ayrilmis" if int(sha, 16) % 10 < 3 else "gelistirme"


def _en():
    """yontu_english, imported only for an en manifest, so a tr run never depends on it."""
    path = os.path.join(ROOT, "english", "yontu-english", "scripts")
    if path not in sys.path:
        sys.path.insert(1, path)  # after skills/yontu/scripts, so yontu is the one already loaded
    import yontu_english
    from yontu_english import engine as en_engine, profiles_en
    return yontu_english, en_engine, profiles_en


def prompt_ids(register, lang="tr"):
    """Prompt ids of docs/calibration/prompts/REGISTER.txt (en: prompts/en/REGISTER.txt);
    empty when there is no file."""
    folder = os.path.join(PROMPTS, "en") if lang == "en" else PROMPTS
    try:
        with io.open(os.path.join(folder, register + ".txt"), encoding="utf-8") as fh:
            return set(line.split("\t", 1)[0] for line in fh if line.strip())
    except IOError:
        return set()


def _tsv(path):
    """Rows of a tab-separated file with a header, as dicts."""
    with io.open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        return reader.fieldnames or [], list(reader)


def read_manifest(corpus, karsi=False):
    """Rows of DIR/manifest.tsv, checked. Raises ValueError on the first bad row.

    karsi reads a counter corpus of model answers: model, date and prompt instead of
    source, license and native, a date after the cutoff allowed, the prompt id checked,
    and the same text allowed once per model."""
    cols = COUNTER_COLUMNS if karsi else COLUMNS
    names, rows = _tsv(os.path.join(corpus, "manifest.tsv"))
    missing = [c for c in cols if c not in names]
    if missing:
        raise ValueError("manifest.tsv: missing columns: %s" % ", ".join(missing))
    for n, row in enumerate(rows, 2):
        if not (row.get("lang") or "").strip():
            raise ValueError("manifest.tsv:%d: empty lang" % n)
    langs = set(row["lang"].strip() for row in rows)
    if len(langs) > 1:
        raise ValueError("manifest.tsv: one language per manifest, found %s" % ", ".join(sorted(langs)))
    lang = langs.pop() if langs else "tr"
    if lang not in ("tr", "en"):
        raise ValueError("manifest.tsv: lang %s, calibrate measures tr or en" % lang)
    regs = _en()[2].registers() if lang == "en" else profiller.registers()
    seen, prompts = set(), {}
    for n, row in enumerate(rows, 2):
        where = "manifest.tsv:%d" % n
        for c in cols:
            row[c] = (row[c] or "").strip()
        for c in cols:
            if c != "native" and not row[c]:
                raise ValueError("%s: empty %s" % (where, c))
        if row["register"] not in regs:
            raise ValueError("%s: unknown register %s" % (where, row["register"]))
        if lang == "en" and not karsi and row["native"] not in ("yes", "no"):
            raise ValueError("%s: native %s, en needs yes or no" % (where, row["native"] or "(empty)"))
        try:  # the regex keeps 3.11+ from accepting 20210101 or 2021-W01-1, which 3.9 refuses
            day = re.match(r"\d{4}-\d{2}-\d{2}\Z", row["date"]) and \
                datetime.date.fromisoformat(row["date"]).isoformat()
        except ValueError:
            day = None
        if not day:
            raise ValueError("%s: date %s is not YYYY-MM-DD" % (where, row["date"]))
        if karsi:
            ids = prompts.setdefault(row["register"], prompt_ids(row["register"], lang))
            if row["prompt"] not in ids:
                raise ValueError("%s: no prompt %s for %s" % (where, row["prompt"], row["register"]))
        elif day >= CUTOFF:
            raise ValueError("%s: date %s is not before %s" % (where, day, CUTOFF))
        full = os.path.join(corpus, row["path"])
        with open(full, "rb") as fh:
            data = fh.read()
        sha = hashlib.sha256(data).hexdigest()
        if sha != row["sha256"].lower():
            raise ValueError("%s: sha256 does not match %s" % (where, row["path"]))
        key = (sha, row["model"]) if karsi else sha  # two models may give the same short answer
        if key in seen:
            raise ValueError("%s: same text listed twice (%s)" % (where, row["path"]))
        seen.add(key)
        row["text"] = data.decode("utf-8")
        row["part"] = part(sha)
    return rows


def _context(text, register, lang="tr"):
    """(engine, context, text) for running rules directly, with lint()'s own preprocessing."""
    if lang == "en":
        eng = _en()[1]
        text = eng.nfc(text).replace("\r\n", "\n")  # as en lint(): NFC, LF, git comments blanked
        if register == "commit":
            text = eng._strip_git_comments(text)
        return eng, eng.Context(text, register, {}), text  # Context labels the languages itself
    text, _ = engine._lf(text)
    reg, tur, _ = profiller.resolve(register, None, text, None)
    ctx = engine.Context(text, reg, tur, {})
    engine.lang_units(ctx)
    return engine, ctx, text


def raw_counts(text, register, words=False, lang="tr"):
    """Measure (a): every rule run directly, without level resolution or lint() filters.

    words also returns the word count lint() reports for the text."""
    eng, ctx, _ = _context(text, register, lang)
    raw = collections.Counter({r.id: len(eng._run_rule(r, ctx)) for r in eng.all_rules()})
    return (raw, ctx.nwords) if words else raw


def percentile(values, p):
    """Nearest-rank percentile; 0 for an empty list."""
    if not values:
        return 0.0
    s = sorted(values)
    return s[max(0, int(math.ceil(p / 100.0 * len(s))) - 1)]


def per1k(n, words):
    return round(1000.0 * n / words, 4) if words else 0.0


def auc(model, human):
    """Probability that a model text has a higher rate than a human text, ties counted as half
    (Mann-Whitney U over average ranks). None when either list is empty."""
    m, h = len(model), len(human)
    if not m or not h:
        return None
    values = sorted([(v, 1) for v in model] + [(v, 0) for v in human])
    rank_sum, i = 0.0, 0
    while i < len(values):
        j = i
        while j < len(values) and values[j][0] == values[i][0]:
            j += 1
        rank_sum += (i + 1 + j) / 2.0 * sum(k for _, k in values[i:j])  # ranks i+1..j, averaged
        i = j
    return round((rank_sum - m * (m + 1) / 2.0) / (m * h), 4)


def _commit():
    try:
        out = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                      stderr=subprocess.DEVNULL)
        return out.decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _sum(docs, rules):
    """Totals over per-text results [(row, raw, linted, published, words)]."""
    words = 0
    raw, linted, published = (collections.Counter() for _ in range(3))
    rates = collections.defaultdict(list)
    for _, raw_doc, lint_doc, pub_doc, n in docs:
        words += n
        raw.update(raw_doc)
        linted.update(lint_doc)
        published.update(pub_doc)
        for rid in rules:
            rates[rid].append(per1k(raw_doc[rid], n))
    cells = dict((rid, {
        "raw": raw[rid], "raw_1k": per1k(raw[rid], words),
        "p50": percentile(rates[rid], 50), "p95": percentile(rates[rid], 95),
        "p99": percentile(rates[rid], 99),
        "lint": linted[rid], "published": published[rid],
        "published_1k": per1k(published[rid], words)}) for rid in rules)
    return (raw, words, rates), cells


def measure(rows, karsi=None):
    """Aggregate counts for every rule, register and part. Holds no text.

    karsi, the rows of a counter corpus, adds measure (c) for each register both corpora have:
    the whole counter corpus against each part of the human corpus. An en corpus also gets
    each count split by native yes and no; a group with no text is left out, not zero."""
    lang = rows[0]["lang"] if rows else "tr"
    eng = _en()[1] if lang == "en" else engine
    groups = collections.defaultdict(list)
    for row in rows:
        groups[(row["register"], row["part"])].append(row)
    corpus, rules, human_rates = {}, {}, {}
    for r in eng.all_rules():
        rules[r.id] = {"layer": r.layer, "evidence": r.evidence, "level": r.level,
                       "registers": {}}
    for (reg, prt), docs in sorted(groups.items()):
        done = []
        for row in docs:
            res = eng.lint(row["text"], register=reg)
            linted, published = collections.Counter(), collections.Counter()
            for f in res["findings"]:
                linted[f["id"]] += 1
                if f["level"] in ("warning", "error"):
                    published[f["id"]] += 1
            done.append((row, raw_counts(row["text"], reg, lang=lang), linted, published,
                         res["words"]))
        human_rates[(reg, prt)], cells = _sum(done, rules)
        corpus.setdefault(reg, {})[prt] = {"texts": len(docs), "words": human_rates[(reg, prt)][1]}
        for rid, entry in rules.items():
            entry["registers"].setdefault(reg, {})[prt] = cells[rid]
        if lang != "en":
            continue
        corpus[reg][prt]["native"] = {}
        for nat in ("yes", "no"):
            sub = [d for d in done if d[0]["native"] == nat]
            if not sub:
                continue
            human_rates[(reg, prt, nat)], cells = _sum(sub, rules)
            corpus[reg][prt]["native"][nat] = {"texts": len(sub),
                                               "words": human_rates[(reg, prt, nat)][1]}
            for rid, entry in rules.items():
                entry["registers"][reg][prt].setdefault("native", {})[nat] = cells[rid]
    result = {"schema": SCHEMA, "yontu": yontu.__version__, "commit": _commit(),
              "corpus": corpus, "kurallar": rules}
    if lang == "en":
        result["lang"] = "en"
        result["yontu_english"] = _en()[0].__version__
    if karsi is not None:
        result["karsi"] = separation(karsi, corpus, rules, human_rates, lang)
    return result


def separation(karsi, corpus, rules, human_rates, lang="tr"):
    """Measure (c) into rules[id]["ayrisma"][register]; returns the counter corpus counts.

    ratio is the counter raw rate over the human raw rate, None when the rule never fired
    on that human part; the raw counts stay next to it. models gives the raw rate per model,
    so a separation carried by one model family shows."""
    groups = collections.defaultdict(list)
    for row in karsi:
        groups[row["register"]].append(row)
    out = {}
    for reg, docs in sorted(groups.items()):
        words, raw, rates = 0, collections.Counter(), collections.defaultdict(list)
        by_model = collections.defaultdict(lambda: [collections.Counter(), 0])
        for row in docs:
            raw_doc, n = raw_counts(row["text"], reg, words=True, lang=lang)
            words += n
            raw.update(raw_doc)
            by_model[row["model"]][0].update(raw_doc)
            by_model[row["model"]][1] += n
            for rid in rules:
                rates[rid].append(per1k(raw_doc[rid], n))
        out[reg] = {"texts": len(docs), "words": words,
                    "models": sorted(set(row["model"] for row in docs))}
        if reg not in corpus:  # no human text to compare with
            continue
        for rid, entry in rules.items():
            cell = {"raw": raw[rid], "raw_1k": per1k(raw[rid], words),
                    "models": dict((m, per1k(c[rid], n)) for m, (c, n) in sorted(by_model.items()))}
            for prt in corpus[reg]:
                h_raw, h_words, h_rates = human_rates[(reg, prt)]
                h_1k = per1k(h_raw[rid], h_words)
                cell[prt] = {"ratio": round(cell["raw_1k"] / h_1k, 4) if h_1k else None,
                             "auc": auc(rates[rid], h_rates[rid])}
                for nat in ("yes", "no"):
                    if (reg, prt, nat) not in human_rates:
                        continue
                    n_raw, n_words, n_rates = human_rates[(reg, prt, nat)]
                    n_1k = per1k(n_raw[rid], n_words)
                    cell[prt].setdefault("native", {})[nat] = {
                        "ratio": round(cell["raw_1k"] / n_1k, 4) if n_1k else None,
                        "auc": auc(rates[rid], n_rates[rid])}
            entry.setdefault("ayrisma", {})[reg] = cell
    return out


def over_limit(result, prt, limit):
    """(rule, register, rate) outside tdk whose published level rate in part prt is above limit.

    For en each native group is checked too, as (rule, "REGISTER native=yes", rate)."""
    out = []
    for rid, entry in sorted(result["kurallar"].items()):
        if entry.get("layer") == "tdk":  # real mistakes in human text; tdk rules are fixed, not lowered
            continue
        for reg, parts in sorted(entry["registers"].items()):
            cell = parts.get(prt)
            if cell and cell["published_1k"] > limit:
                out.append((rid, reg, cell["published_1k"]))
            for nat, sub in sorted(((cell or {}).get("native") or {}).items()):
                if sub["published_1k"] > limit:
                    out.append((rid, "%s native=%s" % (reg, nat), sub["published_1k"]))
    return out


def _inside(path, folder):
    return os.path.commonpath([path, folder]) == folder


def guard(target, corpus):
    """Corpus text may be written only inside the corpus directory, never into the repository,
    and never over an existing file: the manifest, a corpus text or labels already given."""
    t, c = os.path.realpath(target), os.path.realpath(corpus)
    if _inside(t, os.path.realpath(ROOT)):
        raise ValueError("refusing to write corpus text inside the repository: %s" % target)
    if t == c or not _inside(t, c):
        raise ValueError("corpus text goes only under the corpus directory %s, not %s"
                         % (corpus, target))
    if os.path.lexists(target):
        raise ValueError("refusing to overwrite %s; move it away or pick a new name" % target)
    return t


def write_tsv(path, columns, rows):
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(columns)
        for row in rows:
            w.writerow([row.get(c, "") for c in columns])


def _flat(s):
    return " ".join(s.split())


def context(raw, start, end, width=80):
    """The span marked with [[ ]] and up to width characters on each side, on one line."""
    return _flat(raw[max(0, start - width):start]) + " [[" + _flat(raw[start:end]) + "]] " + \
        _flat(raw[end:end + width])


def _key(*parts):
    return hashlib.sha256(":".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def first_by_hash(items, n):
    """A fixed sample of n items: the ones whose id sorts first. No random state."""
    return sorted(items, key=lambda x: x[0])[:n]


def tdk_samples(rows):
    """Step 7: at most TDK_SAMPLE lint() findings of each tdk rule, for a person to label."""
    found = collections.defaultdict(list)
    for row in rows:
        raw = unicodedata.normalize("NFC", row["text"])  # lint() offsets: NFC, CRLF kept
        for f in engine.lint(row["text"], register=row["register"])["findings"]:
            if f["layer"] != "tdk":
                continue
            item = {"ornek": _key(row["sha256"], f["id"], f["start"], f["end"])[:12],
                    "kural": f["id"], "path": row["path"], "start": f["start"], "end": f["end"],
                    "match": _flat(f["match"]), "baglam": context(raw, f["start"], f["end"]),
                    "etiket": ""}
            found[f["id"]].append((item["ornek"], item))
    out = []
    for rid in sorted(found):
        out += [item for _, item in first_by_hash(found[rid], TDK_SAMPLE)]
    return out


def tdk_precision(path):
    """Per rule {labelled, real, precision} from a labelled --tdk-ornek file; empty labels skipped."""
    names, rows = _tsv(path)
    if not {"ornek", "kural", "etiket"} <= set(names):
        raise ValueError("%s: needs the ornek, kural and etiket columns" % path)
    known = set(r.id for r in engine.all_rules())
    counts, seen = collections.defaultdict(lambda: [0, 0]), set()
    for n, row in enumerate(rows, 2):
        rid, label = (row["kural"] or "").strip(), (row["etiket"] or "").strip()
        oid = (row["ornek"] or "").strip()
        if oid in seen:  # a merged or appended file would count a span twice
            raise ValueError("%s:%d: sample %s is listed twice" % (path, n, oid))
        seen.add(oid)
        if not label:
            continue
        if label not in TDK_LABELS:
            raise ValueError("%s:%d: label %s is not %s" % (path, n, label, " or ".join(TDK_LABELS)))
        if rid not in known:
            raise ValueError("%s:%d: unknown rule %s" % (path, n, rid))
        counts[rid][0] += 1
        counts[rid][1] += label == "gercek"
    return dict((rid, {"labelled": n, "real": k, "precision": round(float(k) / n, 4)})
                for rid, (n, k) in counts.items())


def blind_package(sources, rule_ids, per_rule):
    """Step 10: up to per_rule raw spans of each rule from each source, shuffled.

    sources is a list of (name, rows). Returns (package rows, key rows). The package shows
    only an opaque id and the marked text; the key says which rule and source each id is.
    A text that two models both gave is reviewed once."""
    package, key = [], []
    for name, rows in sources:
        found = collections.defaultdict(list)
        seen = set()
        for row in rows:
            if row["sha256"] in seen:
                continue
            seen.add(row["sha256"])
            eng, ctx, text = _context(row["text"], row["register"], row.get("lang", "tr"))
            for rid in rule_ids:
                for f in eng._run_rule(eng.rule_by_id(rid), ctx):
                    oid = _key(name, row["sha256"], rid, f["start"], f["end"])[:12]
                    found[rid].append((oid, {
                        "ornek": oid, "kural": rid, "kaynak": name, "path": row["path"],
                        "start": f["start"], "end": f["end"],
                        "metin": context(text, f["start"], f["end"])}))
        for rid in rule_ids:
            for _, item in first_by_hash(found[rid], per_rule):
                package.append({"ornek": item["ornek"], "metin": item["metin"], "etiket": ""})
                key.append(item)
    package.sort(key=lambda r: r["ornek"])  # the ids are hashes, so this order is a shuffle
    key.sort(key=lambda r: r["ornek"])
    return package, key


def alpha_nominal(units):
    """Krippendorff's alpha for nominal data. units: one list of values per item, None for
    a reviewer who gave none. Items with fewer than two values do not count. None when the
    expected disagreement is zero (every value the same), where alpha is undefined."""
    o = collections.Counter()
    for vals in units:
        vals = [v for v in vals if v is not None]
        m = len(vals)
        for i, a in enumerate(vals):
            for j, b in enumerate(vals):
                if i != j:
                    o[(a, b)] += 1.0 / (m - 1)
    n_c = collections.Counter()
    for (a, _), w in o.items():
        n_c[a] += w
    n = sum(n_c.values())
    d_o = sum(w for (a, b), w in o.items() if a != b)
    d_e = sum(n_c[a] * n_c[b] for a in n_c for b in n_c if a != b)
    if not d_e:
        return None
    return 1 - (n - 1) * d_o / d_e


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n trials; None for n == 0."""
    if not n:
        return None
    p = float(k) / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((mid - half) / (1 + z * z / n), 4), round((mid + half) / (1 + z * z / n), 4)]


def blind_result(key_path, label_paths):
    """Precision per rule (majority of reviewers, ties left open) and alpha over all items."""
    _, key = _tsv(key_path)
    rule_of = dict((r["ornek"], r["kural"]) for r in key)
    votes = collections.defaultdict(lambda: [None] * len(label_paths))
    for i, path in enumerate(label_paths):
        _, rows = _tsv(path)
        seen = set()
        for n, row in enumerate(rows, 2):
            oid, label = (row.get("ornek") or "").strip(), (row.get("etiket") or "").strip()
            if oid not in rule_of:
                raise ValueError("%s:%d: item %s is not in the key" % (path, n, oid))
            if oid in seen:  # a second row would silently replace this reviewer's vote
                raise ValueError("%s:%d: item %s is listed twice" % (path, n, oid))
            seen.add(oid)
            if label not in ("", "0", "1"):
                raise ValueError("%s:%d: label %s is not 1, 0 or empty" % (path, n, label))
            if label:
                votes[oid][i] = int(label)
    rules = {}
    for oid, rid in sorted(rule_of.items()):
        c = rules.setdefault(rid, {"spans": 0, "confirmed": 0, "rejected": 0, "open": 0})
        c["spans"] += 1
        given = [v for v in votes[oid] if v is not None]
        yes, no = given.count(1), given.count(0)
        if len(given) < 2 or yes == no:  # one reviewer never decides alone
            c["open"] += 1
        else:
            c["confirmed" if yes > no else "rejected"] += 1
    for c in rules.values():
        decided = c["confirmed"] + c["rejected"]
        c["precision"] = round(float(c["confirmed"]) / decided, 4) if decided else None
        c["ci95"] = wilson(c["confirmed"], decided)
    alpha = alpha_nominal([votes[oid] for oid in sorted(rule_of)])
    return {"reviewers": len(label_paths),
            "alpha": None if alpha is None else round(alpha, 4), "kurallar": rules}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--derlem", metavar="DIR", help="corpus directory")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sayim", action="store_true", help="count texts and words only")
    g.add_argument("--cikti", metavar="PATH", help="write the measurement JSON")
    g.add_argument("--sinir", type=float, metavar="N",
                   help="list non-tdk pairs above N published warnings or errors per 1,000 words")
    g.add_argument("--tdk-ornek", metavar="PATH",
                   help="write tdk findings to label, inside the corpus directory only")
    g.add_argument("--kor-paket", metavar="DIR",
                   help="write a blind review package, inside the corpus directory only")
    g.add_argument("--kor-sonuc", metavar="KEY", help="score a blind review from its key")
    ap.add_argument("--bolum", choices=PARTS, default="gelistirme", help="part for --sinir")
    ap.add_argument("--tdk-etiket", metavar="PATH", help="labelled --tdk-ornek file, for --cikti")
    ap.add_argument("--karsi", metavar="DIR",
                    help="counter corpus of model answers, for --cikti or --kor-paket")
    ap.add_argument("--kural", metavar="IDS", help="comma-separated candidate rules, for --kor-paket")
    ap.add_argument("--adet", type=int, default=96, help="spans per rule and source, for --kor-paket")
    ap.add_argument("--etiket", action="append", default=[], metavar="PATH",
                    help="a reviewer's labelled package, for --kor-sonuc; give at least two")
    args = ap.parse_args(argv)
    try:
        if args.kor_sonuc:
            if len(args.etiket) < 2:
                raise ValueError("--kor-sonuc needs at least two --etiket files")
            json.dump(blind_result(args.kor_sonuc, args.etiket), sys.stdout, indent=1, sort_keys=True)
            print()
            return 0
        if not args.derlem:
            raise ValueError("--derlem is required")
        if args.karsi and not (args.kor_paket or args.cikti):
            raise ValueError("--karsi goes with --cikti or --kor-paket")
        if args.kural and not args.kor_paket:
            raise ValueError("--kural goes with --kor-paket")
        if args.tdk_etiket and not args.cikti:
            raise ValueError("--tdk-etiket goes with --cikti")
        if args.tdk_ornek:
            target = guard(args.tdk_ornek, args.derlem)
        if args.kor_paket:  # each file is checked, since a link at either name could lead out
            targets = [guard(os.path.join(args.kor_paket, n, n + ".tsv"), args.derlem)
                       for n in ("paket", "anahtar")]  # apart, so paket/ can be handed out whole
            rule_ids = [r for r in (args.kural or "").split(",") if r]
            if not rule_ids:
                raise ValueError("--kor-paket needs --kural")
        rows = read_manifest(args.derlem)
        lang = rows[0]["lang"] if rows else "tr"
        if lang == "en" and (args.tdk_ornek or args.tdk_etiket):
            raise ValueError("--tdk-ornek and --tdk-etiket are tr only; the English engine has no tdk layer")
        karsi = read_manifest(args.karsi, karsi=True) if args.karsi else None
        if karsi and karsi[0]["lang"] != lang:
            raise ValueError("the counter corpus is %s, the human corpus %s" % (karsi[0]["lang"], lang))
        if args.kor_paket:  # checked once the language, and so the engine, is known
            for rid in rule_ids:
                if (_en()[1] if lang == "en" else engine).rule_by_id(rid) is None:
                    raise ValueError("unknown rule %s" % rid)
        if args.kor_paket:
            sources = [("insan", rows)]
            if karsi:
                sources.append(("model", karsi))
        precision = tdk_precision(args.tdk_etiket) if args.tdk_etiket else {}
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print("calibrate: %s" % e, file=sys.stderr)
        return 2
    if args.sayim:
        counts = collections.defaultdict(lambda: [0, 0])
        for row in rows:
            if lang == "en":  # split by native too, since the limit holds for both groups
                n = _context(row["text"], row["register"], "en")[1].nwords
                keys = [(row["register"], row["part"]), (row["register"], row["part"] + "\tnative=" + row["native"])]
            else:
                n = len(engine.Context(engine._lf(row["text"])[0], None, None, {}).words)
                keys = [(row["register"], row["part"])]
            for k in keys:
                counts[k][0] += 1
                counts[k][1] += n
        for (reg, prt), (n, w) in sorted(counts.items()):
            print("%s\t%s\t%d texts\t%d words" % (reg, prt, n, w))
        return 0
    if args.tdk_ornek:
        samples = tdk_samples(rows)
        if not os.path.isdir(os.path.dirname(target)):
            os.makedirs(os.path.dirname(target))
        write_tsv(target, SAMPLE_COLUMNS, samples)
        print("wrote %d tdk findings to %s" % (len(samples), target))
        return 0
    if args.kor_paket:
        package, key = blind_package(sources, rule_ids, args.adet)
        for t in targets:
            if not os.path.isdir(os.path.dirname(t)):
                os.makedirs(os.path.dirname(t))
        write_tsv(targets[0], ("ornek", "metin", "etiket"), package)
        write_tsv(targets[1], ("ornek", "kural", "kaynak", "path", "start", "end"), key)
        print("wrote %d spans to %s" % (len(package), args.kor_paket))
        return 0
    result = measure(rows, karsi if args.cikti else None)
    for rid, p in precision.items():
        result["kurallar"][rid]["precision"] = p
    if args.cikti:
        with io.open(args.cikti, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        print("wrote %d texts to %s" % (len(rows), args.cikti))
        return 0
    if lang == "en":
        for reg, parts in sorted(result["corpus"].items()):
            missing = [n for n in ("yes", "no") if n not in parts.get(args.bolum, {}).get("native", {})]
            if args.bolum in parts and missing:
                print("calibrate: %s %s has no native=%s text; the limit is unverified there"
                      % (reg, args.bolum, " or ".join(missing)), file=sys.stderr)
    lines = over_limit(result, args.bolum, args.sinir)
    for rid, reg, rate in lines:
        print("%s\t%s\t%.3f" % (rid, reg, rate))
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
