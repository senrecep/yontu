"""English fidelity gate: compare an input text with its rewrite.

The ids SD-01..19 mean what they mean in yontu's fidelity.py, with two differences
(references/ai-patterns.md): a new number word ("five" -> "six") is never an SD-01
error here, only the lost one is an SD-06 warning; and a change in the number of
negations (SD-07) is an error, where yontu makes it a warning.

From yontu only number_keys, nfc and meaning_changes are imported (contracts/README.md);
the English word lists of the last one are in anlam_en.py. Small copies of
skills/yontu/scripts/yontu/fidelity.py: _FENCE, _INLINE, _FRONT, _URL, _HANDLE, _QUOTE,
_NUM, _blank, _more, _front_changes, the scaled-number and number-word readers, the shape
of _meaning, _overcorrection.
The lists below are exported for plan 07, which builds the union of both languages.
"""
import collections
import re
from bisect import bisect_left
from fractions import Fraction

from yontu.anlam import meaning_changes
from yontu.fidelity import number_keys
from yontu.textutil import nfc

from . import anlam_en, lang_en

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
_URL = re.compile(r"(?:https?|ftp)://(?:[^\s<>()\"'`]|\([^\s<>()\"'`]*\))+(?<![.,;:!?])|www\.[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]"
                  r"|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]*\w")  # e-mail starts at its run: linear
# example.com, config.yaml, @account, #tag; a run-in sentence (done.Then) has no known ending
_HANDLE = re.compile(r"(?<![\w./@#-])(?:(?:[\w-]+\.)+(?:com|net|org|io|dev|app|edu|gov|info|ya?ml|json|toml|ini|md|txt|csv|pdf|docx?"
                     r"|xlsx?|py|tsx?|sh|sql|html|css|xml|log|png|jpe?g|svg|zip)(?![\w-])|[@#][^\W\d]\w+)")
_PLACEHOLDER = re.compile(r"\[[^\[\]\n]{1,40}\](?![(\[])")
_QUOTE = re.compile(r"\"([^\"\n]{2,400})\"|“([^”\n]{2,400})”")
_MONTH = "|".join(m.capitalize() for m in MONTHS[:12]) + "|" + "|".join(m.capitalize() + r"\.?" for m in MONTHS[12:])
_DATE = re.compile(r"(?<!\d)(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})(?!\d)"
                   r"|(?<![" + L + r"])(?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:" + _MONTH + r")"
                   r"(?:\s+\d{1,2}(?:st|nd|rd|th)?(?!\d))?(?:,?\s+\d{4})?(?![" + L + r"])"
                   r"|(?<![" + L + r"])(?:" + "|".join(d.capitalize() for d in DAYS) + r")(?![" + L + r"])")
_NUM = re.compile(r"(?<![\w.,])(?:[-−](?=\d))?%?\s?\d+(?:[.,:]\d+)*\s?%?")
# v2.1, No.5, p.12, USD500, .05: a number glued to a short mark
_GLUED = re.compile(r"(?<![\w.,])(?:[vV]|[Nn]o\.|pp?\.|USD|EUR|GBP)(\d+(?:[.,]\d+)*)|(?<![\w.,])(\.\d+)")
_SCALED = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?)\s+(thousand|million|billion|trillion)(?![" + L + r"])")
# 30k is 30,000 and $5M is $5,000,000; without a currency sign "5 m" may be metres
_LETTER = re.compile(r"(?<![\w.,])(?!401[kK])(?:[-−](?=\d))?(?:(?<=[$€£])(\d+(?:[.,]\d+)*)\s?([kK]|[mM]{1,2}n?|[bB]n?)|(\d+(?:[.,]\d+)*)([kK]))(?!\w)")
_LETTERS = {"k": "thousand", "m": "million", "b": "billion"}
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
_IN_MONTH = re.compile(r"(?<!\w)(?:in|by|since|until|till|from|during|of|before|after|last|next|this|early|late|mid)[ -]$", re.I)
_CLAIM = dict((w, _words_re([w], stem=True)) for w in CLAIM_WORDS)
# "feel free to ask" offers nothing: cutting it removes no claim
_CLAIM["free"] = re.compile(r"(?<!feel\s)(?<!feels\s)(?<!felt\s)(?<![\w-])free(?![\w-])(?!\s+(?:to|from|time|of(?!\s+charge))(?!\w))"
                            r"|(?<!\w)(?:at\s+no\s+(?:\w+\s+)?(?:cost|charge)|complimentary)(?!\w)")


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


def _letter_key(m):
    return _scaled_key(m.group(1) or m.group(3), _LETTERS[(m.group(2) or m.group(4))[0].lower()])


def _word_runs(low):
    """[(start, end, value)] of every number word or run of them ("twenty five", "two hundred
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
            if total + cur < 10 ** 30:  # "hundred hundred ..." is no count, and str() of a huge int raises
                out.append((run[0][0], run[-1][1], str(total + cur)))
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
                out.append((m.start(), m.end(), FRACTION_WORDS[w]))
        prev_end = m.end()
    close()
    return out


def number_word_runs(low):
    """(shown, value) of every run of _word_runs."""
    return [(low[s:e], v) for s, e, v in _word_runs(low)]


_DIGITS = re.compile(r"(?<![\w.,])(?:(?<![^\W\d][-/])|(?<=thousand-)|(?<=illion-)|(?<=\d[kmb]-))(\.?\d+(?:[.,:]\d+)*)(?:\s+(thousand|million|billion|trillion)(?![" + L + r"]))?")


def _numbers(low):
    """[(start, end, key)] of all numbers of a sentence for meaning_changes: a list marker is no
    number, and a lone "one" is mostly a pronoun."""
    out = []
    marker = re.match(r"\s*(?:#+\s+)?\d+[.)]\s", low)
    start = marker.end() if marker else 0
    letters = {m.start(1) if m.group(1) else m.start(3): m for m in _LETTER.finditer(low, start)}
    for m in _DIGITS.finditer(low, start):
        if m.start() in letters:
            m = letters[m.start()]
            out.append((m.start(1) if m.group(1) else m.start(3), m.end(), _letter_key(m)))
            continue
        key = re.sub(r",(?=\d{3}(?!\d))", "", m.group(1))
        if re.fullmatch(r"\d*\.\d+", key):
            key = ("0" + key if key[0] == "." else key).rstrip("0").rstrip(".")
        out.append((m.start(), m.end(), m.group(2) and _scaled_key(m.group(1), m.group(2)) or key))
    return sorted(out + [r for r in _word_runs(low) if low[r[0]:r[1]] != "one"])


def _keys(raw):
    """number_keys without the reading that turns 10,000 into 10."""
    keys = number_keys(raw)
    m = re.fullmatch(r"\D*(\d{1,3}),0{3}\D*", raw)
    return keys - {m.group(1)} if m else keys


def _unmark(work):
    """work with its list markers blanked ("1. ", "2) "). A line that starts with a number and
    has no neighbour in the text ("2019. That was the start.") starts with a number; in a text with a
    "1. " a small one is a marker too: its neighbour may have been cut."""
    marks = list(re.finditer(r"(?m)^[^\S\n]*(\d+)[.)]\s", work))
    values = {int(m.group(1)[:9]) for m in marks}
    return _blank(work, [m.span() for m in marks for n in [int(m.group(1)[:9])]
                         if n < 2 or n < 100 and 1 in values or values & {n - 1, n + 1}])


def extract(text):
    """Pull comparable items out of a text. Returns {kind: {key: shown}}."""
    text = nfc(text).replace("\r\n", "\n")
    items = {"code": {}, "url": {}, "handle": {}, "date": {}, "number": {}, "name": {}, "quote": {}, "soft": {}}
    digits, dates = [], collections.Counter()  # every mention: a dict loses repeats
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
    for kind, rx in (("url", _URL), ("handle", _HANDLE)):
        spans = []
        for m in rx.finditer(work):
            items[kind][m.group(0).rstrip("/")] = m.group(0)
            spans.append(m.span())
        work = _blank(work, spans)
    for m in _QUOTE.finditer(work):
        q = next(g for g in m.groups() if g)
        items["quote"][lang_en.en_lower(q.strip())] = q.strip()
    spans = []
    for m in _DATE.finditer(work):
        raw = m.group(0)
        if raw in ("May", "March") and not _IN_MONTH.search(work, max(0, m.start() - 12), m.start()):
            continue  # these two bare month names are often a modal or a verb, not a date
        key = re.sub(r"(?<=\d)(?:st|nd|rd|th)|[,.]", "", lang_en.en_lower(raw))
        key = re.sub(r"\s+", " ", key).strip()
        items["date"][key] = raw
        dates[key] += 1
        spans.append(m.span())
    work = _blank(work, spans)
    spans = []
    for m in sorted([*_SCALED.finditer(work), *_LETTER.finditer(work)], key=lambda m: m.start()):
        key = _letter_key(m) if m.re is _LETTER else _scaled_key(m.group(1), m.group(2))
        if key:
            items["number"][key] = m.group(0)
            digits.append(key)
            spans.append(m.span())
    work = _unmark(_blank(work, spans))
    for m in _NUM.finditer(work):
        raw = m.group(0).strip()
        if re.search(r"\d", raw):
            items["number"][raw.strip("%").strip()] = raw
            digits.append(raw.strip("%").strip())
    for m in _GLUED.finditer(work):
        key = m.group(1) or "0" + m.group(2)
        items["number"].setdefault(key, m.group(0))
        digits.append(key)
    # a [Placeholder] that SKILL.md asks for is not a name; link text "[Stripe](url)" is
    prose = _PLACEHOLDER.sub(lambda m: " " * len(m.group(0)), work)
    for key, shown in _names(prose):
        items["name"].setdefault(key, shown)
    for key, shown in _soft_names(prose):
        if key not in items["name"]:
            items["soft"].setdefault(key, shown)
    return items, work, digits, dates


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


# units after a number: SD-17 reads them
_UNITS = set("kb mb gb tb kg mg ml mm cm km hz khz mhz ghz w kw mw gw kwh mwh rpm psi mph usd eur gbp jpy".split())
# all-caps words that are emphasis or a label, not a name
_CAPS_WORDS = set("ok faq tl dr am pm note warning todo tip important caution danger and or not no must never only all".split())
_TITLE_CASE = r"[A-Z][\w'’]*(?:[ \t]+[A-Z][\w'’]*)*"
_SOFT = re.compile(
    r"(?<![\w'’])(?!(?:USD|EUR|GBP|JPY)\s?\d|US(?:\$|\s+dollar))([A-Z][A-Z0-9]{1,5})(?![\w'’]|-\w)"  # FBI, B12, Q1
    r"|(?<![\w'’-])([a-z]{1,2}[A-Z]\w+|[A-Z]['’][A-Z]\w+)"  # iPhone, O'Brien
    r"|\((" + _TITLE_CASE + r")\)"  # a provider (Stripe)
    r"|^\s*[-*+]\s+[^:\n]{1,60}:\s+([A-Z][\w'’]*(?:[ \t]+[A-Z][\w'’]*){1,2})[ \t]*$", re.M)  # - Lead: Maria Lopez


def _soft_names(work):
    """(key, shown) of names in places _names skips because a capital is weak evidence there:
    acronyms, inner capitals, a name alone in parentheses, a label's value, a sentence-case heading."""
    out = []
    for line in work.split("\n"):
        line = re.sub(r"(?:(?<!\S)[A-Z]+[,;.!?]*(?:\s+|$)){4,}", "", line)  # shouted words
        for m in _SOFT.finditer(line):
            for w in m.group(m.lastindex).split() if m.lastindex > 2 else [m.group(m.lastindex)]:
                key = lang_en.en_lower(w) if m.lastindex == 2 else _name_key(w)
                if len(key) > 1 and key not in _CAPS_WORDS and key not in _NOT_NAMES and not w.isdigit() \
                        and not (key in _UNITS and re.search(r"\d\s$", line[max(0, m.start() - 2):m.start()])):
                    out.append((key, w))
        head = re.match(r"\s*#{1,6}\s+(.*)", line)
        if head and not _title_line(head.group(1)):
            out += _names(head.group(1))
    return out


_SUBJECT_VERB = re.compile(  # a finite verb right after the word: it is a subject, not an imperative or an opener
    r"\s+(?:\w+ed|is|was|has|had|will|would|can|could|may|might|must|should|does|did|won|lost|made|said|went|came|took|gave|got|beat|bought|sold|built|left|led|grew|rose|fell|wrote|ran|found|met|held|kept|brought|spoke|became|began|paid|saw|knew|sent|taught|told"
    r"|[a-z]+s\s+(?:a|an|the|its|his|her|their|in|on|to|from|with|that))(?!\w)")


def _first_words(work):
    """{the rest of a sentence or heading: its first word}, for first words that stand like a name."""
    out = {}
    low = lang_en.en_lower(work)
    for s, e in lang_en.split_sentences(work):
        m = re.compile(r"[\s#*_>-]*([A-Z][^\W\d_]+)(?=(?:['’]s)?\s)").match(work, s, e)
        if m and _SUBJECT_VERB.match(low, m.end()) and not _COMMON_FIRST.fullmatch(low, m.start(1), m.end(1)):
            out[" ".join(low[m.end(1):e].split())] = m.group(1)
    return out


_COMMON_FIRST = re.compile(r"(?:the|this|that|these|those|it|its|he|she|they|we|you|i|who|what|which|there|here|some|many|most|all|each|every|both|few|one|no|nobody|none|nothing"
                           r"|everyone|everybody|someone|anyone|people|another|other|our|your|my|his|her|their|\w+s)")
# a noun for a noun (Management -> Leadership) is another word, not another name
_ABSTRACT = re.compile(r"\w+(?:ment|ship|tion|sion|ence|ance|ness|ity|ing|ism)|traffic|research|staff|demand|work", re.I)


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
    "handle": ("SD-03", "New file name, domain or account"),
    "date": ("SD-02", "New date"),
    "number": ("SD-01", "New number"),
    "name": ("SD-05", "New proper name"),
}


# a day whose month was said before: opens May 3. It ends on the 5th; Friday 18; December 24, 25 and 26
_LOOSE_DAY = re.compile(r"(?<![\d.,/])(\d{1,2})(?:st|nd|rd|th)(?!\w)|(?<![a-z])(?:%s),?\s+(\d{1,2})(?![\w:]|[.,]\d)" % "|".join(DAYS))
_MONTH_BEFORE = re.compile(r"(?<![a-z])(?:%s)\.?\s+(?:the\s+)?$" % "|".join(MONTHS))
_MONTH_AFTER = re.compile(r"\s+(?:of\s+)?(?:%s)(?![a-z])" % "|".join(MONTHS))
_MORE_DAYS = re.compile(r"\.?(?:\s+\d{1,2}(?!\d))?(?:\s*\([^()\n]{0,40}\))?((?:\s*(?:,\s*and|,|-|–|and|or|to)\s*\d{1,2}(?=\s*(?:[,;)(–-]|\.?(?:\s|$)(?!\s*\w)|\.\s|(?:and|or|to)\s))(?:\s*\([^()\n]{0,40}\))?)*)")
# May 3 in Leeds, 4 in York and 6 in Hull
_DAY_THEN = re.compile(r"(?:,|;|\n|(?<![a-z])and)\s*(?:and\s+)?(\d{1,2})(?=\s+(?:in|at|for|with)\s|:(?!\d))")
_NEAR = 160  # characters read on each side of a month: a list of its days fits
_ANY_MONTH = re.compile("|".join(sorted(MONTHS, key=len, reverse=True)))
_DAY_JOINT = r"\s*(?:(?:[-–,/&]|to|and|or|through|until|till|then)\s*)"
_DAYS_BEFORE = re.compile(r"(?:(?:(?<!\d)\d{1,2}(?:st|nd|rd|th)?(?!\d)" + _DAY_JOINT + r"{1,2})*(?<!\d)\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?)?$")
_DAYS_AFTER = re.compile(r"[a-z]*\.?\s+(\d{1,2}(?:st|nd|rd|th)?(?!\d)(?:" + _DAY_JOINT + r"{1,3}\d{1,2}(?:st|nd|rd|th)?(?!\d))*)")


class _Side(object):
    """One text's items, with lookups that tolerate number formats and possessives."""

    def __init__(self, items, work, digits, dates, low):
        self.items = items
        self.digits_at, self.runs_at = collections.defaultdict(set), collections.defaultdict(set)  # key: mentions
        for i, raw in enumerate(digits):
            for k in _keys(raw):
                self.digits_at[k].add(i)
        self.dates = dates
        self.low = low
        self.digits = set(re.findall(r"\d+", low))
        self.standing = {w.rstrip(".@/-") for w in re.findall(r"(?<![\w.@/-])[\w.@/-]+", low)}  # words and file names
        self.dated = set()  # (month, True for a year)
        self.near = self._near_months()
        self.words = set(_WORD.findall(re.sub(r"['’]s?(?![" + L + r"])", "", low)))
        self.runs = number_word_runs(lang_en.en_lower(work))
        self.numkeys = set()
        for i, (_, v) in enumerate(self.runs):
            self.numkeys |= number_keys(v)
            for k in number_keys(v):
                self.runs_at[k].add(i)
        for raw in items["number"]:
            self.numkeys |= _keys(raw)
        for key in items["date"]:
            for part in re.findall(r"\d+", key):
                self.numkeys |= number_keys(part)

    def has(self, kind, key):
        if key in self.items[kind]:
            return True
        if kind == "name":
            return key in self.words
        if kind == "soft":  # PDF is in "PDFs", O'Brien is one word, and EU may be written out
            long_form = r"[\s-]+(?:(?:of|and|the|for)\s+)?".join(re.escape(c) + r"[a-z]{2,}" for c in key)
            return (key in self.words or key + "s" in self.words or key[-1] == "s" and key[:-1] in self.words
                    or key.isalpha() and re.search(r"(?<!\w)(?:" + long_form + "|" + r"\.".join(key) + r"(?!\w))", self.low) is not None)
        if kind == "handle":  # the same name may stand in code, in a link or without www.
            name = re.sub(r"^www\.", "", lang_en.en_lower(key))
            return name in self.low and re.search(r"(?<![\w.-])(?:www\.)?" + re.escape(name) + r"(?![\w-]|\.\w)", self.low) is not None
        if kind == "number":
            return bool(_keys(key) & self.numkeys)
        if kind == "date":  # a number part must be whole: "4" is not in "2024"
            return not self._other_date(key) and all(
                p in (self.digits if p.isdigit() else self.low) for p in key.split())
        if kind == "code":
            return lang_en.en_lower(key) in self.low
        return False

    def _near_months(self):
        """{month: the days and years that stand by it}; None is for "the 5th", which can be any month."""
        near = collections.defaultdict(set)
        for m in _ANY_MONTH.finditer(self.low):
            before, after = self.low[max(0, m.start() - _NEAR):m.start()], self.low[m.end():m.end() + _NEAR]
            found = re.findall(r"\d+", _DAYS_BEFORE.search(before).group())
            days = _DAYS_AFTER.match(after)
            if days:
                found += re.findall(r"\d+", days.group(1))
            # May 3 ... the 5th, with no other month between
            found += re.findall(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)", re.split(r"[.\n]|(?<![a-z])(?:%s)" % "|".join(MONTHS), after[:66])[0])
            found += re.findall(r"(?<!\d)(\d{4})\D{0,20}$", before) + re.findall(r"(?<!\d)\d{4}", re.split(r"[.\n]", after[:24])[0])
            for month in MONTHS:  # "sept" is in "september", "may" in "may"
                if m.group().startswith(month) or month.startswith(m.group()):
                    near[month].update(found)
            near[None].update(re.findall(r"\d+", _MORE_DAYS.match(after).group(1)))
            near[None].update(_DAY_THEN.findall(_ANY_MONTH.split(after)[0]))
        for m in _LOOSE_DAY.finditer(self.low):  # with no month of its own
            if not _MONTH_BEFORE.search(self.low[max(0, m.start() - 20):m.start()]) and not _MONTH_AFTER.match(self.low, m.end()):
                near[None].add(m.group(1) or m.group(2))
        for d in self.items["date"]:
            for month in set(d.split()) & set(MONTHS):
                self.dated.update((month, len(n) == 4) for n in d.split() if n.isdigit())
        return near

    def _other_date(self, key):
        """True when the text has the month of key with another day or year, never with the one of
        key: March 3, April 20 -> March 20, April 3 has the same parts and other dates."""
        parts = key.split()
        month = next((p for p in parts if p in MONTHS), None)
        return month is not None and any(
            p != month and p not in self.near[month] | self.near[None] and (month, len(p) == 4) in self.dated for p in parts)

    def times(self, key):
        """(numbers in digits, all numbers) that can read as key."""
        keys = _keys(key)
        d, w = (len(set().union(*(at[k] for k in keys if k in at))) for at in (self.digits_at, self.runs_at))
        return d, d + w


def _more(side, other, key):
    """True when side says key in digits more often than other, and says it more often in all.
    A key that other has only in a date is no repeat: "June 2 and June 9" -> "June 2 and 9"."""
    (d1, t1), (d2, t2) = side.times(key), other.times(key)
    return d1 > d2 and t1 > t2 > 0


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


# a word both checks read: "2 hours before", "longer than 5 days"
_SAME_EDIT = {"order": "time limit", "direction": "bound", "day limit": "time limit", "share": "basis", "unless": "condition"}
# axes a negation gained or lost elsewhere in the sentence cannot make up for
_NO_NEG = frozenset(("order", "day limit", "relative day", "part of day", "part of week", "period", "quantity", "duration"))
# before a number these also mean "during", "along" or "covered by": only a swap says something
_LOOSE = re.compile(r"(?:over|above|under|below|around)(?!\w)")
_ANLAM_SPEC = dict(anlam_en.SPEC, split=lang_en.split_sentences, lower=lang_en.en_lower, numbers=_numbers)


def _meaning(old, new, findings, add):
    """SD-17, SD-18 and SD-19 (and SD-01, SD-15 for a number or a direction the counts missed):
    turn the results of meaning_changes into warnings, at most one for an edit."""
    seen = collections.defaultdict(set)
    for f in findings:
        seen[f["id"]].add(f.get("item"))
    named = {lang_en.en_lower(item or "") for fid in ("SD-01", "SD-02", "SD-06") for item in seen[fid]}
    moved_keys = {k for x in named for _, _, k in _numbers(x)}  # numbers that already have a finding
    dates = {lang_en.en_lower(x or "") for x in seen["SD-02"]}
    results = meaning_changes(_FRONT.sub("", old), _FRONT.sub("", new), _ANLAM_SPEC)
    lower = lang_en.en_lower
    cells = " ".join(lower(r["old"]) for r in results if r["check"] == "cell")
    turned = {r["old_text"] for r in results if r["check"] in anlam_en.RELATION}
    done = set()  # (sentence, family) pairs that have their finding
    for r in results:
        check, pair = r["check"], r["old_text"]
        shown = "%s -> %s" % (r["old"] or "none", r["new"] or "none")
        was, now = lower(r["old"]), lower(r["new"])
        # where it is: the number says that for SD-17, the words around it for the others
        place = " Sentence: \"%s\"" % " ".join(pair.split())[:80]
        if check in ("slot", "cell"):
            done.add((pair, "relation"))
            if check == "cell" or not (was in cells or any(was in x or now in x for x in dates)
                                       or pair in turned and not re.search(r"\d", was)):
                add("SD-18", "warning", "Values traded places: %s." % shown, r["old"])
        elif check == "number":
            if not moved_keys & set(r["item"]) and not number_keys(was) & number_keys(now) \
                    and was not in cells and not named & {was, now}:
                add("SD-01", "warning", "Number replaced by another number of the text: %s.%s" % (shown, place), r["new"])
        elif check in anlam_en.TAGS:
            if None in r["label"] and _LOOSE.match(was if r["label"][0] else now):
                continue
            if not {(pair, r["item"]), (pair, check, r["label"])} & done and r["item"] not in moved_keys:
                done.update(((pair, r["item"]), (pair, check, r["label"]), (pair, check)))
                add("SD-17", "warning", "Meaning of a number changed (%s): %s." % (check, shown), r["old"] or r["new"])
        else:
            family = "modal" if check in anlam_en.MODAL else "relation" if check in anlam_en.RELATION else check
            if (pair, family) in done or (pair, _SAME_EDIT.get(check)) in done or _reported(r, family, seen):
                continue
            if check == "day limit" and (pair, "relation") in done:
                continue
            if check in ("exception", "source") and any(x and re.search(re.escape(was) + r"\s+(?:\w+\s+){0,2}?" + re.escape(x), lower(pair))
                                            for x in named):  # "except Monday", "according to Kim" went as one phrase
                continue
            done.add((pair, family))
            if check in ("direction", "speed"):
                add("SD-15", "warning", "Direction changed: %s.%s" % (shown, place))
            elif check in anlam_en.PER and _numbers(lower(pair)):
                add("SD-17", "warning", "Meaning of a number changed (%s): %s.%s" % (check, shown, place), r["old"] or r["new"])
            else:
                add("SD-19", "warning", "Meaning word changed (%s): %s.%s" % (check, shown, place), r["old"] or r["new"])


def _object(low, word):
    """Words that follow word, up to the end of its clause."""
    m = re.search(re.escape(word) + r"\s+((?:[\w'’-]+\s*){1,8})", low)
    return set(m.group(1).split()) - {"a", "an", "the"} if m else set()


def _reported(r, family, seen):
    """True when an older check already reports the edit behind this group result, or when the two
    sides of a relation traded places with it ("A is cheaper than B" -> "B is dearer than A")."""
    lo, ln = lang_en.en_lower(r["old_text"]), lang_en.en_lower(r["new_text"])
    if r["check"] not in _NO_NEG and _count(_NEG, lo) != _count(_NEG, ln):  # reported as SD-07, or the negation compensates
        return True
    if family == "relation":
        a, b = (_object(x, "than" if r["check"] in ("direction", "speed") else lang_en.en_lower(w)) for x, w in ((lo, r["old"]), (ln, r["new"])))
        return "SD-15" in seen or bool(a - b and b - a)
    if family == "modal" and "SD-08" in seen:
        return any(_count(p, lo) != _count(p, ln) for p in _MODALITY.values())
    return family == "cause" and "SD-11" in seen


def _front_changes(old, new):
    """[(key, old value, new value)] of the front matter; a longer value (a title) is prose."""
    a, b = (dict(re.findall(r"(?m)^([\w-]+):[ \t]*(\S.*?)[ \t]*$", m.group() if m else ""))
            for m in (_FRONT.match(old), _FRONT.match(new)))
    return [(k, a[k], b[k]) for k in a if k in b and a[k] != b[k] and len(a[k].split()) <= 3]


# a scale said once for a range: $30-40k, 5 to 10 thousand, five to ten thousand
_SMALL_NUM = r"(?:\d{1,3}(?:\.\d+)?|(?<![a-z-])(?:%s))" % "|".join(w for w, v in NUMBER_WORDS.items() if v < 100)
_SHARED = re.compile(r"(?<![\w.,/-])([$€£]?)(%s)(\s*[-–]\s*|\s+(?:to|or|through|and)\s+)([$€£]?)(%s)(\s+(?:thousand|million|billion|trillion)|k|(?<=\d)\s?(?:mm?|bn?|mn))(?![%s])"
                     % (_SMALL_NUM, _SMALL_NUM, L), re.I)
# "2 500 mg" may be two of 500 mg: a plain space joins only before 000 or after a money sign
_SPACED = re.compile(r"(?<![\w.,])(?:(?<=[$€£])\d{1,3}(?: \d{3})+|\d{1,3}(?:(?:[ \u00a0\u202f]\d{3})*[ \u00a0\u202f]000(?:[ \u00a0\u202f]\d{3})*"
                     r"|(?:[\u00a0\u202f]\d{3})+))(?![\w.,]*\d)")
# before a unit a last zero says nothing (0.50 kg); elsewhere it may be a version or a section
_LAST_ZERO = re.compile(r"(?<![\w.,])(\d*\.\d)0(?=\s?(?:kg|g|grams?|mg|ml|l|lit(?:er|re)s?|km|m|met(?:er|re)s?|cm|mm|tons?|oz|lbs?|miles?|inch(?:es)?|percent|%%)(?![%s]))" % L, re.I)
_THOUSANDS = re.compile(r"(?<![\w.,$€£])(\d+)(?:K|\s?k)(?!\w)")
# code in any fence or span, links and quotations stay as typed; 5" is an inch mark
_CODE = (r"^(?P<lead>[ \t>]*)(?P<fence>`{3,}(?!`)|~{3,}(?!~))[^\n]*\n.*?(?:^(?P=lead)(?P=fence)[^\n]*$|\Z)"
         r"|(?<!`)(?P<tick>`+)(?!`)[^\n]*?(?<!`)(?P=tick)(?!`)|(?:(?:https?|ftp)://|(?<!\w)www\.)\S+")
_KEPT = re.compile(_CODE + r"|(?<!\d)\"[^\"\n]{2,400}\"|“[^”\n]{2,400}”|«[^»\n]{2,400}»", re.S | re.M)
_KEPT_CODE = re.compile(_CODE, re.S | re.M)
_NUMBER = re.compile(r"(?<![\w.,])\d[\w.,]*")
_KILO = re.compile(r"(?<![\w.,])(\d+)\s?(?:km|kb|kg|kilo(?:met(?:er|re)|byte|gram)?s?)(?!\w)", re.I)


def _plain_numbers(text, other, kept=_KEPT):
    """text with its numbers written the way other has them, where other shows that they are the same:
    "$5-10M" as "$5M-$10M" when other has 5 million, "10 000" as "10,000" and "10K" (race, memory) as "10 km".
    "0.50 kg" is "0.5 kg" on both sides. Code, links and quotations stay."""
    glued = {n.replace(",", ""): n for n in (m.group().rstrip(".,") for m in _NUMBER.finditer(other))
             if re.fullmatch(r"\d+(?:,\d{3})*", n)}
    letters = {m.group(1) for m in _THOUSANDS.finditer(other)}
    kilo = {m.group(1): m.group() for m in _KILO.finditer(other)}
    ranges = {(m.group(2), m.group(6).strip().lower()) for m in _SHARED.finditer(other) if m.group(1) or m.group(4)}
    sides = []

    def spread(m):
        sign, a, joint, sign_b, b, scale = m.groups()
        x, y = (float(NUMBER_WORDS.get(lang_en.en_lower(v), 0) or v) for v in (a, b))
        unit = scale.strip().lower()
        if x >= y or not (sign or sign_b) and unit in ("m", "mm", "b", "bn", "mn"):
            return m.group()  # 500 to 1 million; 5-10 m may be metres
        if not sides:
            sides.extend(_Side(*extract(t), lang_en.en_lower(t)) for t in (text, other))
        mine, theirs = sides
        # "version 3 or 10 thousand users" is no range; nor is it when other says the bare 3 as often
        if not ((sign or sign_b) and (a, unit) in ranges) and (
                str(round(x * SCALES[unit if unit in SCALES else _LETTERS[unit[0]]])) not in theirs.numkeys
                or theirs.times("%g" % x)[1] >= mine.times("%g" % x)[1]):
            return m.group()
        return (sign or sign_b) + a + scale + joint + (sign_b or sign) + b + scale

    def join(m):
        n = re.sub(r"\s", "", m.group())
        return n[:-3] + "k" if n not in glued and n[-3:] == "000" and n[:-3] in letters else glued.get(n, m.group())

    def thousands(m):
        n = m.group(1)
        return kilo[n] if n in kilo and n not in letters and n + "000" not in glued else n + "k"

    def plain(part):
        return _LAST_ZERO.sub(r"\1", _SPACED.sub(join, _THOUSANDS.sub(thousands, _SHARED.sub(spread, part))))

    out, end = [], 0
    for m in kept.finditer(text):
        out += [plain(text[end:m.start()]), m.group()]
        end = m.end()
    return "".join(out) + plain(text[end:])


_LONG_WORD = re.compile(r"(?<!\w)\w{100,}")  # yontu's textutil.LONG_RUN


def compare(old, new):
    """Return {"findings": [...], "errors": n, "warnings": n} (contracts/compare.schema.json)."""
    old, new = nfc(old).replace("\r\n", "\n"), nfc(new).replace("\r\n", "\n")
    # a run of 100 word characters or more is junk, and the extract regexes cost its square: blank it
    # (compared as a set first: a hash or a key may be one)
    long_old, long_new = (set(w for w in _LONG_WORD.findall(x) if w.strip("_")) for x in (old, new))
    old, new = (_LONG_WORD.sub(lambda m: " " * len(m.group()), x) for x in (old, new))
    tried, result = [], None
    # as typed: the same number written alike may only remove errors; and where a quotation came
    # or went (it may have become indirect speech), with the numbers in quotations written alike
    came = len(_KEPT.findall(old)) != len(_KEPT.findall(new))
    for kept in (_KEPT, None, _KEPT_CODE) if came else (_KEPT, None):
        pair = (_plain_numbers(old, new, kept), _plain_numbers(new, old, kept)) if kept else (old, new)
        if pair not in tried:
            tried.append(pair)
            found = _compare(*pair, long_new - long_old)
            if result is None or found["errors"] < result["errors"]:
                result = found
        if not result["errors"]:
            break
    return result


def _compare(old, new, long_words):
    (a, work_a, *more_a), (b, work_b, *more_b) = extract(old), extract(new)
    low_old, low_new = lang_en.en_lower(old), lang_en.en_lower(new)
    findings = []

    def add(fid, level, message, item=None):
        f = {"id": fid, "level": level, "message": message}
        if item is not None:
            f["item"] = item
        findings.append(f)

    side_old, side_new = _Side(a, work_a, *more_a, low_old), _Side(b, work_b, *more_b, low_new)
    stems = {lang_en.en_lower(shown.rpartition(".")[0]) for key, shown in a["handle"].items() if not side_new.has("handle", key)}
    for w in sorted(long_words):
        add("SD-04", "error", "%s: %s..." % (MESSAGES["code"][1], w[:40]), w)
    for key, was, now in _front_changes(old, new):
        add("SD-04", "warning", "Front matter value changed (%s): %s -> %s" % (key, was, now), now)
    for kind in ("code", "url", "handle", "date", "number", "name"):
        fid, msg = MESSAGES[kind]
        for key, shown in b[kind].items():
            if not side_old.has(kind, key):
                # "README" -> "README.md": the name was there, only its ending is new (acme.com -> acme.net is another)
                stem = lang_en.en_lower(shown.rpartition(".")[0])
                known = kind == "handle" and stem and stem in side_old.standing and stem not in stems
                add(fid, "warning" if known else "error", "%s: %s" % (msg, shown), shown)
            elif kind == "code" and key not in old:
                add(fid, "warning", "Letter case of a code span changed: %s" % shown, shown)
            elif kind == "number" and _more(side_new, side_old, key):  # a repeat may restate it, so only warn
                add(fid, "warning", "Number appears more often than in the old text: %s (%d -> %d)."
                    % (shown, side_old.times(key)[1], side_new.times(key)[1]), shown)
        for key, shown in a[kind].items():
            if not side_new.has(kind, key) or kind == "number" and _more(side_old, side_new, key):
                add("SD-06", "warning", "Removed item (%s): %s" % (kind, shown), shown)
    for key, shown in b["soft"].items():
        if not side_old.has("soft", key):
            add("SD-05", "warning", "%s: %s" % (MESSAGES["name"][1], shown), shown)
    for key, shown in a["soft"].items():
        if not side_new.has("soft", key):
            add("SD-06", "warning", "Removed item (name): %s" % shown, shown)
    first_old = _first_words(work_a)
    for rest, w in _first_words(work_b).items():
        was = first_old.get(rest, w)
        if was != w and not (_ABSTRACT.fullmatch(was) and _ABSTRACT.fullmatch(w)) and lang_en.en_lower(w) not in side_old.words and lang_en.en_lower(was) not in side_new.words:
            add("SD-05", "warning", "Another word or name at the start of a sentence: %s -> %s" % (was, w), w)
    more, less = side_new.dates - side_old.dates, side_old.dates - side_new.dates
    if len(more) == len(less) == 1 and set(more) < set(side_old.dates) and set(less) < set(side_new.dates):
        add("SD-02", "warning", "Date replaced by another date of the text: %s -> %s" % (min(less), min(more)), min(more))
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
        if name == "probability":  # the month is no modal
            co, cn = (n - sum(c for k, c in s.dates.items() if "may" in k.split()) for n, s in ((co, side_old), (cn, side_new)))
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
        if cn < co or cn and not co:
            add("SD-16", "warning", "Claim word %s (%s): %d -> %d." % ("added" if cn > co else "removed", word, co, cn), word)
    _meaning(old, new, findings, add)
    for fid, msg in _overcorrection(old, new):
        add(fid, "warning", msg)
    errors = sum(1 for f in findings if f["level"] == "error")
    return {"findings": findings, "errors": errors, "warnings": len(findings) - errors}
