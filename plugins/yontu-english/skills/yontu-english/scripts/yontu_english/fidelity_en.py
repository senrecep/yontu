"""English fidelity gate: compare an input text with its rewrite.

The ids SD-01..16 mean what they mean in yontu's fidelity.py, with two differences
(references/ai-patterns.md): a removed number word ("five" -> "six") is an SD-06
warning, where yontu does not report number words at all; and a change in the
number of negations (SD-07) is an error, where yontu makes it a warning.

From yontu only number_keys and nfc are imported (contracts/README.md). Small copies
of skills/yontu/scripts/yontu/fidelity.py at 7323c96: _FENCE, _INLINE, _FRONT, _URL,
_QUOTE, _NUM, _blank, the scaled-number and number-word readers, _overcorrection.
The lists below are exported for plan 07, which builds the union of both languages.
"""
import re
from bisect import bisect_left
from fractions import Fraction

from yontu.fidelity import number_keys
from yontu.textutil import nfc

from . import lang_en

L = lang_en.LETTERS

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december",
          "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec")
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
    "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12,
}
# words that stand alone: never part of a run such as "twenty five"
FRACTION_WORDS = {"dozen": "12", "half": "0.5", "quarter": "0.25"}
SCALES = {"hundred": 100, "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12}
# contexts where "one" or "second" is a pronoun or a time word, not a count
NUMBER_WORD_SKIP = ("no one", "one of", "the one", "a second", "one another")
NEG = ("not", "n't", "cannot", "never", "no", "none", "neither", "nor", "nobody", "nothing", "without")
# words that negate by a prefix or by degree: "unable" -> "able" and "rarely" -> "often" reverse
# a claim, "unable" -> "cannot" and "rarely" -> "not often" keep the count. A closed list: a
# prefix rule would read "unit", "under" and "important" as negations
NEG_WORDS = ("unable", "unlikely", "impossible", "improbable", "incapable", "unwilling", "unnecessary",
             "rarely", "seldom", "hardly", "scarcely")
MODALITY = {
    "obligation": ("must", "have to", "has to", "had to", "required", "shall"),
    "possibility": ("can", "cannot", "could", "able to", "unable to"),
    "probability": ("may", "might", "likely", "probably", "perhaps"),
    "advice": ("should", "ought to"),
    "certainty": ("certainly", "definitely", "clearly", "undoubtedly"),
}
EVIDENCE_LADDER = ("suggests", "indicates", "shows", "demonstrates", "proves")
FIRST_PERSON = ("i", "we", "me", "us", "my", "our")
CAUSE = ("because", "therefore", "thus", "so that", "leads to", "due to", "as a result")
UP = ("increase", "rise", "grow", "double")
DOWN = ("decrease", "fall", "drop", "decline", "halve")
CLAIM_WORDS = ("guarantee", "free", "refund", "discount", "unlimited", "lifetime", "warranty")


def _words_re(items, stem=False):
    """One pattern for a list of words or phrases, on lowercase text. stem: allow
    inflections (shows, showed, showing)."""
    tail = "[a-z]*" if stem else ""
    alts = "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(items, key=len, reverse=True))
    return re.compile(r"(?<![" + L + r"])(?:" + alts + r")" + tail + r"(?![" + L + r"])")


_FENCE = re.compile(r"^(```|~~~)[^\n]*\n(.*?)(?:^\1[^\n]*$|\Z)", re.S | re.M)
_INLINE = re.compile(r"`([^`\n]+)`")
_FRONT = re.compile(r"\A---\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
_URL = re.compile(r"(?:https?|ftp)://[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]|www\.[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]"
                  r"|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]*\w")  # e-mail starts at its run: linear
_PLACEHOLDER = re.compile(r"\[[^\[\]\n]{1,40}\](?![(\[])")
_QUOTE = re.compile(r"\"([^\"\n]{2,400})\"|“([^”\n]{2,400})”")
_MONTH = "|".join(m.capitalize() for m in MONTHS[:12]) + "|" + "|".join(m.capitalize() + r"\.?" for m in MONTHS[12:])
_DATE = re.compile(r"(?<!\d)(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})(?!\d)"
                   r"|(?<![" + L + r"])(?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:" + _MONTH + r")"
                   r"(?:\s+\d{1,2}(?:st|nd|rd|th)?(?!\d))?(?:,?\s+\d{4})?(?![" + L + r"])"
                   r"|(?<![" + L + r"])(?:" + "|".join(d.capitalize() for d in DAYS) + r")(?![" + L + r"])")
_NUM = re.compile(r"(?<![\w.,])(?:[-−](?=\d))?%?\s?\d+(?:[.,:]\d+)*\s?%?")
_SCALED = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?)\s+(thousand|million|billion|trillion)(?![" + L + r"])")
_WORD = re.compile(r"[" + L + r"0-9]+(?:['’][" + L + r"]+)?")
_NEG = re.compile(r"(?<![" + L + r"])(?:can\s+not|cannot|not|never|no(?!\.\s*\d)|none|neither|nor|nobody|nothing|without|"
                  + "|".join(NEG_WORDS) + r")(?![" + L + r"])|n['’]t(?![" + L + r"])")
# "not just X but Y" asserts X; rewriting it as "X and Y" (the EAI-08 fix) reverses nothing.
# The same holds for the restart after a comma or dash that EAI-18 reads ("isn't just a
# repair, it's a rebuild"; "didn't simply repair it, we rebuilt it")
_COPULA = r"(?:it|this|that|they)(?:['’](?:s|re)|\s+(?:is|are|was|were))"
_RHET_NEG = re.compile(r"(?:(?<![" + L + r"])not|n['’]t)\s+(?:just|only|merely|simply)(?![" + L + r"])"
                       r"(?=[^.!?\n]{1,80}?(?<![" + L + r"])but(?![" + L + r"])"
                       r"|[^.!?\n]{1,60}?(?:[,;]|[ \t]*[\u2014\u2013]|[ \t]+-)\s*"
                       r"(?:it|this|that|they|we|i|he|she|you)(?:['’](?:s|re|m)|\s+(?:is|are|am|was|were))?\s+[" + L + r"]"
                       # after a full stop only a copula restart on the same line ("It isn't just a tool. It's a partner.")
                       r"|[^.!?\n]{1,60}?\.[ \t]+" + _COPULA + r"\s+[" + L + r"])"
                       # "not about X" denies X unless the restart repeats about ("isn't about bread. It's about people.")
                       r"|(?:(?<![" + L + r"])not|n['’]t)\s+about(?![" + L + r"])(?=[^.!?\n]{1,60}?"
                       r"(?:[,;.]|[ \t]*[\u2014\u2013]|[ \t]+-)[ \t]*" + _COPULA + r"\s+about(?![" + L + r"]))")
_MODALITY = dict((k, _words_re(v)) for k, v in MODALITY.items())
_MODALITY["advice"] = re.compile(_MODALITY["advice"].pattern + r"|(?<![" + L + r"])should(?=n['’]t)")  # shouldn't
_LADDER = [(w, _words_re([w[:-1] if w.endswith("s") else w], stem=True)) for w in EVIDENCE_LADDER]
_FIRST_PERSON = re.compile(r"(?<![" + L + r"])(?:i(?![.'’]?[a-z]\.)|we|me|us|my|our)(?![" + L + r"])")
_CAUSE = _words_re(CAUSE)
_UP = _words_re(UP, stem=True)
_DOWN = _words_re(DOWN, stem=True)
# irregular past forms as exact words: a stem would match "fellow" and "roses"
_UP_PAST = _words_re(("rose", "grew"))
_DOWN_PAST = _words_re(("fell",))
_CLAIM = dict((w, _words_re([w], stem=True)) for w in CLAIM_WORDS)
# "feel free to ask" offers nothing: cutting it removes no claim
_CLAIM["free"] = re.compile(r"(?<!feel\s)(?<!feels\s)(?<!felt\s)" + _CLAIM["free"].pattern)


def _blank(text, spans):
    chars = list(text)
    for s, e in spans:
        for i in range(s, e):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def _scaled_key(num, scale):
    """5 million -> 5000000, 2.5 billion -> 2500000000. English: comma groups thousands."""
    try:
        v = Fraction(num.replace("−", "-").replace(",", "")) * SCALES[scale]
    except (ValueError, ZeroDivisionError):
        return None
    return str(v.numerator) if v.denominator == 1 else str(float(v))


def number_word_runs(low):
    """(shown, value) for every number word or run of them ("twenty five", "two hundred
    and ten"), outside the NUMBER_WORD_SKIP contexts. value is a digit string."""
    for phrase in NUMBER_WORD_SKIP:
        low = re.sub(r"(?<![a-z])" + phrase.replace(" ", r"\s+") + r"(?![a-z])",
                     lambda m: " " * len(m.group()), low)
    out = []
    run = []  # (start, end, value)

    def close():
        if run:
            total = cur = 0
            for _, _, v in run:
                if v == 100:
                    cur = (cur or 1) * 100
                elif v >= 1000:
                    total += (cur or 1) * v
                    cur = 0
                else:
                    cur += v
            out.append((low[run[0][0]:run[-1][1]], str(total + cur)))
            del run[:]

    prev_end = 0
    for m in re.finditer(r"[a-z]+", low):
        w = m.group()
        gap = low[prev_end:m.start()]
        joined = run and re.fullmatch(r"[ \t-]+|\s+and\s+", gap) is not None
        if w == "and" and run and run[-1][2] >= 100:
            continue  # "one hundred and five": the gap check above handles it
        if not joined:
            close()
        if w in NUMBER_WORDS:
            run.append((m.start(), m.end(), NUMBER_WORDS[w]))
        else:
            close()
            if w in FRACTION_WORDS:
                out.append((w, FRACTION_WORDS[w]))
        prev_end = m.end()
    close()
    return out


def extract(text):
    """Pull comparable items out of a text. Returns {kind: {key: shown}}."""
    text = nfc(text).replace("\r\n", "\n")
    items = {"code": {}, "url": {}, "date": {}, "number": {}, "name": {}, "quote": {}}
    spans = []
    m = _FRONT.match(text)
    if m:
        spans.append(m.span())
    for m in _FENCE.finditer(text):
        body = m.group(2).strip()
        if body:
            items["code"][body] = body.splitlines()[0][:60]
        spans.append(m.span())
    work = _blank(text, spans)
    spans = []
    for m in _INLINE.finditer(work):
        items["code"][m.group(1)] = m.group(1)
        spans.append(m.span())
    work = _blank(work, spans)
    spans = []
    for m in _URL.finditer(work):
        items["url"][m.group(0).rstrip("/")] = m.group(0)
        spans.append(m.span())
    work = _blank(work, spans)
    for m in _QUOTE.finditer(work):
        q = next(g for g in m.groups() if g)
        items["quote"][lang_en.en_lower(q.strip())] = q.strip()
    spans = []
    for m in _DATE.finditer(work):
        raw = m.group(0)
        if not re.search(r"\d", raw) and raw in ("May", "March"):
            continue  # these two bare month names are often a modal or a verb, not a date
        key = re.sub(r"(?<=\d)(?:st|nd|rd|th)|[,.]", "", lang_en.en_lower(raw))
        items["date"][re.sub(r"\s+", " ", key).strip()] = raw
        spans.append(m.span())
    work = _blank(work, spans)
    spans = []
    for m in _SCALED.finditer(work):
        key = _scaled_key(m.group(1), m.group(2))
        if key:
            items["number"][key] = m.group(0)
            spans.append(m.span())
    work = _blank(work, spans)
    # list markers ("1. ", "2) ") are not numbers of the text
    work = re.sub(r"(?m)^([^\S\n]*)\d+([.)]\s)", lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1)) - 1) + m.group(2)[-1:], work)
    for m in _NUM.finditer(work):
        raw = m.group(0).strip()
        if re.search(r"\d", raw):
            items["number"][raw.strip("%").strip()] = raw
    # a [Placeholder] that SKILL.md asks for is not a name; link text "[Stripe](url)" is
    for key, shown in _names(_PLACEHOLDER.sub(lambda m: " " * len(m.group(0)), work)):
        items["name"].setdefault(key, shown)
    return items, work


_SMALL = {"a", "an", "the", "and", "or", "but", "for", "nor", "of", "on", "in", "at", "to",
          "by", "with", "from", "as", "is", "vs", "via"}
_NOT_NAMES = set(DAYS) | set(MONTHS[:12]) | {"i"}


def _title_line(body):
    """A heading written without '#': no end punctuation and every long word capitalized."""
    ws = _WORD.findall(body)
    if not ws or re.search(r"[.!?:;,]\s*$", body.strip()):
        return False
    return all(w[0].isupper() or w.lower() in _SMALL or w[0].isdigit() for w in ws)


def _name_key(word):
    return lang_en.en_lower(re.split(r"['’]", word)[0])


def _names(work):
    """Capitalized words inside a sentence. Not names: the first word of a sentence, I,
    days and months, all-caps abbreviations, and every word of a heading line."""
    out = []
    for line in work.split("\n"):
        if re.match(r"^\s*#{1,6}\s", line):
            continue
        body = re.sub(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+|>\s*|\|)", "", line)
        if _title_line(body):
            continue
        start_of_sentence = True
        for m in _WORD.finditer(body):
            w = m.group(0)
            before = body[:m.start()].rstrip(" \t)]*_")  # look past ".)" and "**Tip:**"
            if before and before[-1] in ".!?:…|(\"“'‘-–·/•;":
                start_of_sentence = True
            stem = re.split(r"['’]", w)[0]
            if (w[0].isupper() and not start_of_sentence and not stem.isupper()
                    and stem.lower() not in _NOT_NAMES):
                out.append((_name_key(w), stem))
            start_of_sentence = False
    return out


def _sentences(text):
    return [text[s:e] for s, e in lang_en.split_sentences(text)]


def _overcorrection(old, new):
    out = []
    so, sn = _sentences(old), _sentences(new)
    short = lambda ss: sum(1 for s in ss if 0 < len(lang_en.words(s)) <= 3)
    if len(sn) >= 5:
        rn = short(sn) / float(len(sn))
        ro = short(so) / float(len(so)) if so else 0.0
        if rn > 0.2 and rn > ro + 0.05:
            out.append(("SD-12", "Share of short punchy sentences went up: %d%%." % round(rn * 100)))
    qa = lambda ss: sum(1 for i, s in enumerate(ss[:-1]) if s.rstrip().endswith("?")
                        and not ss[i + 1].rstrip().endswith("?"))
    words_new = max(len(lang_en.words(new)), 1)
    qn, qo = qa(sn), qa(so)
    if qn > qo and qn >= max(2, 2 * words_new / 300.0):
        out.append(("SD-13", "Question and answer pairs added: %d." % (qn - qo)))
    return out


MESSAGES = {
    "code": ("SD-04", "New code span"),
    "url": ("SD-03", "New URL or email address"),
    "date": ("SD-02", "New date"),
    "number": ("SD-01", "New number"),
    "name": ("SD-05", "New proper name"),
}


class _Side(object):
    """One text's items, with lookups that tolerate number formats and possessives."""

    def __init__(self, items, work, low):
        self.items = items
        self.low = low
        self.words = set(_WORD.findall(re.sub(r"['’]s?(?![" + L + r"])", "", low)))
        self.runs = number_word_runs(lang_en.en_lower(work))
        self.numkeys = set()
        for _, v in self.runs:
            self.numkeys |= number_keys(v)
        for raw in items["number"]:
            self.numkeys |= number_keys(raw)
        for key in items["date"]:
            for part in re.findall(r"\d+", key):
                self.numkeys |= number_keys(part)

    def has(self, kind, key):
        if key in self.items[kind]:
            return True
        if kind == "name":
            return key in self.words
        if kind == "number":
            return bool(number_keys(key) & self.numkeys)
        if kind == "date":  # a number part must be whole: "4" is not in "2024"
            return all(re.search(r"(?<!\d)%s(?:st|nd|rd|th)?(?!\d)" % re.escape(p), self.low) if p.isdigit()
                       else p in self.low for p in key.split())
        if kind == "code":
            return lang_en.en_lower(key) in self.low
        return False


def _cut_residue(low):
    """low with the chatbot residue that lint tells you to delete (EAI-09, EAI-19) blanked, so
    deleting "Don't hesitate to contact us." or "I cannot fulfill this request." is not a
    changed negation."""
    from . import engine  # here, not at the top: engine imports this module
    for rid in ("EAI-09", "EAI-19"):
        rx = engine.rule_by_id(rid).regex
        low = rx.sub(lambda m: " " * len(m.group(0)), low)
    return low


_HEAD = re.compile(r"(?:not|n['’]t)\s+(\w+)(?:\s+(\w+))?(?:\s+(\w+))?")


def _rhetorical(low, other):
    """Starts of the _RHET_NEG matches in low whose head ("just delete the", "about speed")
    is gone from other. A head that survives means only the negation went ("can't just
    delete the file" -> "can just delete the file"): that reverses the claim, so it counts."""
    heads = [(m.start(), tuple(w for w in _HEAD.match(low, m.start()).groups() if w)) for m in _RHET_NEG.finditer(low)]
    if not heads:
        return []
    # every run of one to three words in other, apart by white space only
    toks, grams = [(m.group(), m.start(), m.end()) for m in re.finditer(r"\w+", other)], set()
    for i in range(len(toks)):
        run = (toks[i][0],)
        grams.add(run)
        for j in range(i + 1, min(i + 3, len(toks))):
            if not other[toks[j - 1][2]:toks[j][1]].isspace():
                break
            run += (toks[j][0],)
            grams.add(run)
    return [p for p, words in heads if words not in grams]


def _count(pat, low):
    return len(pat.findall(low))


_STOP = set("the and but for with from that this these those there they them their its was were been "
            "are has have had will would can could should may might must does did you your our his her "
            "she who which than then into onto".split())


def _content(sentence):
    """Content words of a sentence, negations dropped and a plain suffix cut (opens -> open)."""
    out = set()
    for w in re.findall(r"[a-z]+", re.sub(r"n['’]t(?![" + L + r"])", "", sentence)):
        if len(w) > 2 and w not in _STOP and not _NEG.fullmatch(w):
            out.add(re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 4 else w)
    return out


def _neg_sentences(neg, work, text, rhet):
    """(content words, negations, sentence) per sentence; neg is work lowercased and cut,
    text the original, all three of one length; rhet the sorted starts of _rhetorical."""
    if not len(neg) == len(work) == len(text):
        return []
    marks = [m.start() for m in _NEG.finditer(neg)]
    out = []
    for s, e in lang_en.split_sentences(work):
        n = bisect_left(marks, e) - bisect_left(marks, s) - (bisect_left(rhet, e) - bisect_left(rhet, s))
        out.append((_content(neg[s:e]), n, " ".join(text[s:e].split())))
    return out


def _moved_negations(sa, sb):
    """Sentences that match across the two texts (each the other's closest by content words,
    Dice 0.5 or more) and whose negations changed. Only a pair of opposite changes is
    returned: one sentence lost a negation and another gained one, so the total stayed."""
    def dice(x, y):
        return 2.0 * len(x & y) / (len(x) + len(y)) if x and y else 0.0
    same = set(s[2] for s in sa) & set(s[2] for s in sb)  # an unchanged sentence keeps its count
    sa, sb = [s for s in sa if s[2] not in same], [s for s in sb if s[2] not in same]
    # shortcut: past 250,000 pairs (about 500 changed sentences a side) only the total is read
    if not sa or not sb or len(sa) * len(sb) > 250000:
        return []
    # a tie goes to the sentence nearer in order
    best_b = [max(range(len(sb)), key=lambda j: (dice(a[0], sb[j][0]), -abs(i - j))) for i, a in enumerate(sa)]
    best_a = [max(range(len(sa)), key=lambda i: (dice(sa[i][0], b[0]), -abs(i - j))) for j, b in enumerate(sb)]
    moved = [(sb[j][1] - sa[i][1], sa[i][2]) for i, j in enumerate(best_b)
             if best_a[j] == i and dice(sa[i][0], sb[j][0]) >= 0.5 and sb[j][1] != sa[i][1]]
    if any(d > 0 for d, _ in moved) and any(d < 0 for d, _ in moved):
        return moved
    return []


_LONG_WORD = re.compile(r"(?<!\w)\w{100,}")  # yontu's textutil.LONG_RUN


def compare(old, new):
    """Return {"findings": [...], "errors": n, "warnings": n} (contracts/compare.schema.json)."""
    old, new = nfc(old).replace("\r\n", "\n"), nfc(new).replace("\r\n", "\n")
    # a run of 100 word characters or more is junk, and the extract regexes cost its square: blank it
    old, new = (_LONG_WORD.sub(lambda m: " " * len(m.group()), x) for x in (old, new))
    (a, work_a), (b, work_b) = extract(old), extract(new)
    low_old, low_new = lang_en.en_lower(old), lang_en.en_lower(new)
    findings = []

    def add(fid, level, message, item=None):
        f = {"id": fid, "level": level, "message": message}
        if item is not None:
            f["item"] = item
        findings.append(f)

    side_old, side_new = _Side(a, work_a, low_old), _Side(b, work_b, low_new)
    for kind in ("code", "url", "date", "number", "name"):
        fid, msg = MESSAGES[kind]
        for key, shown in b[kind].items():
            if not side_old.has(kind, key):
                add(fid, "error", "%s: %s" % (msg, shown), shown)
        for key, shown in a[kind].items():
            if not side_new.has(kind, key):
                add("SD-06", "warning", "Removed item (%s): %s" % (kind, shown), shown)
    # a number word changed: a warning only, "one" and "no" are often not counts
    for shown, value in side_old.runs:
        if not number_keys(value) & side_new.numkeys:
            add("SD-06", "warning", "Removed number: %s" % shown, shown)
    for key, shown in b["quote"].items():
        if key not in a["quote"] and key not in low_old:
            add("SD-14", "warning", "New quotation: \"%s\"" % shown[:60], shown)
    for key, shown in a["quote"].items():
        if key not in b["quote"] and key not in low_new:
            add("SD-06", "warning", "Removed quotation: \"%s\"" % shown[:60], shown)

    neg_a, neg_b = _cut_residue(lang_en.en_lower(work_a)), _cut_residue(lang_en.en_lower(work_b))
    rhet_a, rhet_b = _rhetorical(neg_a, neg_b), _rhetorical(neg_b, neg_a)
    no = _count(_NEG, neg_a) - len(rhet_a)
    nn = _count(_NEG, neg_b) - len(rhet_b)
    if no != nn:
        add("SD-07", "error", "Number of negations changed: %d -> %d." % (no, nn))
    else:  # two opposite changes in different sentences cancel in the total; a warning, a lexical rewrite can match
        for d, shown in _moved_negations(_neg_sentences(neg_a, work_a, old, rhet_a), _neg_sentences(neg_b, work_b, new, rhet_b)):
            add("SD-07", "warning", "Negation %s in a sentence: %s" % ("added" if d > 0 else "removed", shown[:80]), shown[:80])
    mod_old, mod_new = _cut_residue(low_old), _cut_residue(low_new)  # the residue's cannot is no claim either
    for name, pat in _MODALITY.items():
        co, cn = _count(pat, mod_old), _count(pat, mod_new)
        if co != cn:
            add("SD-08", "warning", "Modal marker changed (%s): %d -> %d." % (name, co, cn))
    ladder_old = [_count(p, low_old) for _, p in _LADDER]
    ladder_new = [_count(p, low_new) for _, p in _LADDER]
    if ladder_old != ladder_new:
        moved = ", ".join("%s %d -> %d" % (_LADDER[i][0], o, n)
                          for i, (o, n) in enumerate(zip(ladder_old, ladder_new)) if o != n)
        add("SD-09", "warning", "Evidence strength changed: %s." % moved)
    uo = _count(_UP, low_old) + _count(_UP_PAST, low_old)
    do_ = _count(_DOWN, low_old) + _count(_DOWN_PAST, low_old)
    un = _count(_UP, low_new) + _count(_UP_PAST, low_new)
    dn = _count(_DOWN, low_new) + _count(_DOWN_PAST, low_new)
    if (un < uo and dn > do_) or (un > uo and dn < do_):
        add("SD-15", "warning", "Direction changed: up %d -> %d, down %d -> %d." % (uo, un, do_, dn))
    fo, fn = _count(_FIRST_PERSON, low_old), _count(_FIRST_PERSON, low_new)
    if fn > fo:
        add("SD-10", "warning", "First person added: %d -> %d." % (fo, fn))
    co, cn = _count(_CAUSE, low_old), _count(_CAUSE, low_new)
    if cn > co:
        add("SD-11", "warning", "New causal link: %d -> %d." % (co, cn))
    for word, pat in _CLAIM.items():
        co, cn = _count(pat, low_old), _count(pat, low_new)
        if cn < co:
            add("SD-16", "warning", "Claim word removed (%s): %d -> %d." % (word, co, cn), word)
    for fid, msg in _overcorrection(old, new):
        add(fid, "warning", msg)
    errors = sum(1 for f in findings if f["level"] == "error")
    return {"findings": findings, "errors": errors, "warnings": len(findings) - errors}
