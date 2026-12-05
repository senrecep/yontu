"""English text helpers: case mapping, pattern placeholders, words and sentences.

The Turkish versions in yontu.textutil are not on the allowlist (contracts/README.md):
they use Turkish letters, the dotted and dotless i and Turkish abbreviations.
"""
import re

from yontu.textutil import split_paragraphs

# shortcut: Latin Extended-A (Ā-ž) alternates upper and lower case, so it is in %W, %B and %E
# but not in %L or %U; split it per letter if a rule ever needs a cased Ā-ž class.
LOWER = "a-zß-öø-ÿ"
UPPER = "A-ZÀ-ÖØ-Þ"
LETTERS = "a-zA-ZÀ-ÖØ-öø-ÿĀ-ž"
APOS = "['’]"

TOKENS = {
    "%L": LOWER,
    "%U": UPPER,
    "%W": LETTERS,
    "%B": "(?<![" + LETTERS + "0-9])",
    "%E": "(?![" + LETTERS + "0-9])",
    "%A": APOS,
}


def expand(pattern):
    """Expand %L %U %W %B %E %A placeholders in a rule pattern. There is no %N."""
    for key in ("%B", "%E", "%A", "%L", "%U", "%W"):
        pattern = pattern.replace(key, TOKENS[key])
    return pattern


def en_lower(text):
    """Lowercase with the length preserved: a character whose lowercase is longer
    (İ) stays as it is, so offsets in the lowered text match the original."""
    out = text.lower()
    if len(out) == len(text):
        return out
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in text)


WORD_RE = re.compile(r"[" + LETTERS + r"0-9]+(?:" + APOS + r"[" + LETTERS + r"]+)*(?:[.,:][0-9]+)*")


def words(text):
    return [m.group() for m in WORD_RE.finditer(text)]


# --- sentences ---------------------------------------------------------------
# split_sentences and its helpers are a deliberate copy of skills/yontu/scripts/yontu/textutil.py
# at 7323c96, with English abbreviations and case; yontu.textutil.split_sentences is not
# on the allowlist.

ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr", "vs", "etc", "e.g", "i.e", "cf", "al",
    "fig", "no", "vol", "approx", "dept", "inc", "ltd", "co", "corp",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}
# real words too: an abbreviation only when capitalized or followed by a digit or lowercase
_AMBIGUOUS = {"no", "al", "fig", "vol", "co", "inc", "mar", "jan", "jun", "dec", "st"}
_ROMAN = re.compile(r"^[IVXLC]+$")
_SENT_END = re.compile(r"[.!?…]+[\"'”’»)]*(?=\s+|$)")
_BLOCK_LINE = re.compile(r"^\s*(?:#{1,6}\s|[-*+•]\s|\d+[.)]\s|\|)")


def _is_abbrev(text, dot_pos):
    j = dot_pos
    while j > 0 and (text[j - 1].isalnum() or text[j - 1] == "."):
        j -= 1
    token = text[j:dot_pos]
    low = token.lower()
    rest = text[dot_pos + 1:dot_pos + 4].lstrip()
    soft = bool(rest) and (rest[0].isdigit() or rest[0].islower())
    if low in _AMBIGUOUS:
        return token[:1].isupper() or soft  # "No. 5" and "Fig. 2" but "I said no. Then"
    if low in ABBREVIATIONS or low.rstrip(".") in ABBREVIATIONS:
        return True
    if _ROMAN.match(token):
        return True
    if len(token) == 1 and token.isalpha():
        return token.isupper() or soft  # initials: J. Smith
    return False


def split_sentences(text):
    """Return a list of (start, end) spans. Headings and list items are own units."""
    spans = []
    for pstart, pend in split_paragraphs(text):
        # split paragraph into blocks: list items / headings start a new block
        blocks = []
        cur = pstart
        pos = pstart
        for line in text[pstart:pend].split("\n"):
            if pos != pstart and _BLOCK_LINE.match(line):
                blocks.append((cur, pos - 1))
                cur = pos
            if _BLOCK_LINE.match(line) and line.lstrip().startswith("#"):
                blocks.append((cur, pos + len(line)))
                cur = pos + len(line) + 1
            pos += len(line) + 1
        if cur < pend:
            blocks.append((cur, pend))
        for bstart, bend in blocks:
            if bstart >= bend:
                continue
            start = bstart
            for m in _SENT_END.finditer(text, bstart, bend):
                end = m.end()
                nxt = text[end:end + 40].lstrip()
                if m.group()[0] == "." and len(m.group().rstrip("\"'”’»)")) == 1:
                    if _is_abbrev(text, m.start()):
                        continue
                    if nxt and (nxt[0].islower() or nxt[0] in ",;:"):
                        continue
                    before = text[max(bstart, m.start() - 4):m.start()]
                    if re.search(r"\d$", before) and nxt[:1].isdigit():
                        continue
                if nxt and nxt[0].islower() and m.group()[0] in "?!":
                    continue
                if text[start:end].strip():
                    spans.append(_trim(text, start, end))
                start = end
            if text[start:bend].strip():
                spans.append(_trim(text, start, bend))
    return spans


def _trim(text, start, end):
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return (start, end)
