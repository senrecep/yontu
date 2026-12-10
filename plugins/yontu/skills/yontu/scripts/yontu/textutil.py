"""Turkish-safe text helpers: case mapping, masking, sentence splitting."""
import re
import unicodedata

LOWER = "a-zçğıöşüâîû"
UPPER = "A-ZÇĞİÖŞÜÂÎÛ"
LETTERS = LOWER + UPPER
APOS = "['’]"
VOWELS = "aeıioöuüâîû"
BACK_VOWELS = "aıouâû"
ROUND_VOWELS = "oöuüû"
VOICELESS = "çfhkpsştx"

_TOKENS = {
    "%L": LOWER,
    "%U": UPPER,
    "%W": LETTERS,
    "%B": "(?<![" + LETTERS + "0-9])",
    "%E": "(?![" + LETTERS + "0-9])",
    "%A": APOS,
}


def expand(pattern):
    """Expand %L %U %W %B %E %A placeholders in a rule pattern."""
    for key in ("%B", "%E", "%A", "%L", "%U", "%W"):
        pattern = pattern.replace(key, _TOKENS[key])
    return pattern


def nfc(text):
    return unicodedata.normalize("NFC", text)


def tr_lower(text):
    """Lowercase with Turkish dotted/dotless i. Length is preserved."""
    out = text.replace("I", "ı").replace("İ", "i").lower()
    if len(out) == len(text):
        return out
    chars = []
    for ch in text:
        if ch == "I":
            chars.append("ı")
        elif ch == "İ":
            chars.append("i")
        else:
            low = ch.lower()
            chars.append(low if len(low) == 1 else ch)
    return "".join(chars)


def tr_upper(text):
    return text.replace("i", "İ").replace("ı", "I").upper()


def tr_capitalize(text):
    if not text:
        return text
    return tr_upper(text[0]) + text[1:]


def is_upper_initial(word):
    return bool(word) and word[0] in "ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZÂÎÛ"


# --- masking -------------------------------------------------------------

LONG_RUN = 100  # the longest Turkish words have about 70 letters
FRONTMATTER = re.compile(r"\A---\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
_MASK_PATTERNS = [
    FRONTMATTER,                                                      # YAML frontmatter
    re.compile(r"^(?P<f>```|~~~)[^\n]*\n.*?(?:^(?P=f)[^\n]*$|\Z)", re.S | re.M),  # fences
    re.compile(r"<!--.*?-->", re.S),                                  # HTML comments
    re.compile(r"`[^`\n]+`"),                                         # inline code
    re.compile(r"^[ \t]*>[^\n]*", re.M),                              # blockquote lines
    re.compile(r"\]\([^)\s]*\)"),                                     # markdown link target
    re.compile(r"(?:https?|ftp)://[^\s<>()\"'`]+|www\.[^\s<>()\"'`]+"),  # URLs
    re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]+"),             # e-mail; starts at its run: linear
    re.compile(r"</?[A-Za-z][^>\n]{0,400}>"),                          # HTML tags (bounded: linear)
    re.compile(r"(?<![\w/.*-])(?!(?<=[{}])\{)(?![Vv]e/veya(?![\w/]))(?:~|\.{1,2})?/{0,2}(?:(?:[\w.*-]|\{[^}\s]{0,100}\})+/)+(?:[\w.*-]|\{[^}\s]{0,100}\})*"),  # paths a/b/{c,d}; ve/veya is prose (ST-42); starts only at a run start and bounded braces: linear
    re.compile(r"(?<![\w.-])[\w-]+\.(?:py|js|ts|tsx|jsx|json|ya?ml|toml|md|txt|sh|go|rs|rb|java|kt|swift|c|h|cpp|cs|php|html|css|ini|cfg|lock|xml|csv|sql|env|po)(?![\w])"),
    re.compile(r"\{\{[^}\n]{0,400}\}\}|\{[0-9a-zA-Z_]+\}"),             # template placeholders
    re.compile(r"(?<!\w)[" + LETTERS + r"0-9]+(?:_+[" + LETTERS + r"0-9]+)+(?:" + APOS + r"[" + LOWER + r"]+)?"),  # snake_case
]
# after the patterns above: LONG_RUN or more unmasked characters with no space are a blob,
# minified code or junk, not prose; rule regexes cost the square of the longest run
_LONG_RUN = re.compile(r"(?<!\S)\S{%d,}" % LONG_RUN)
# except a run of short words joined by punctuation (elma,armut,muz;...): prose missing its spaces
_PROSE_RUN = re.compile(r"[(\"“‘«]*(?:[%s0-9'’-]{1,40}[,.;:!?…()\"“”‘«»]+)+[%s0-9'’-]{0,40}"
                        % (LETTERS, LETTERS))

# kind of each _MASK_PATTERNS entry, in order, for the language report
MASK_KINDS = ("frontmatter", "code", "comment", "code", "quote", "url", "url", "email",
              "html", "path", "path", "placeholder", "code")


def mask_regions(text):
    """(start, end, kind) runs of masked text; where patterns overlap the first one wins."""
    kinds = [None] * len(text)
    for pat, kind in zip(_MASK_PATTERNS, MASK_KINDS):
        for m in pat.finditer(text):
            for i in range(m.start(), m.end()):
                if kinds[i] is None:
                    kinds[i] = kind
    for m in _LONG_RUN.finditer(apply_mask(text, [k is not None for k in kinds])):
        if _PROSE_RUN.fullmatch(m.group()):
            continue
        kinds[m.start():m.end()] = ["code"] * (m.end() - m.start())
    out, i = [], 0
    while i < len(text):
        if kinds[i] is None:
            i += 1
            continue
        j = i
        while j < len(text) and kinds[j] == kinds[i]:
            j += 1
        out.append((i, j, kinds[i]))
        i = j
    return out


_QUOTE_PATTERNS = [
    re.compile(r"\"[^\"\n]{1,400}\""),
    re.compile(r"“[^”\n]{1,400}”"),
    re.compile(r"«[^»\n]{1,400}»"),
]


def code_spans(text, inline=True):
    """Spans of fenced code (and inline code when inline=True)."""
    fences = [m.span() for m in _MASK_PATTERNS[1].finditer(text)]
    spans = list(fences)
    if inline:  # check fences only: finditer's inline spans never overlap each other
        spans += [m.span() for m in _MASK_PATTERNS[3].finditer(text)
                  if not any(a <= m.start() < b for a, b in fences)]
    return spans


def code_mask(text, inline=True):
    mask = [False] * len(text)
    for a, b in code_spans(text, inline):
        for i in range(a, b):
            mask[i] = True
    return mask


def build_mask(text):
    """Return a list of booleans, True where text is masked (code, URL, ...)."""
    mask = [False] * len(text)
    for pat in _MASK_PATTERNS:
        for m in pat.finditer(text):
            for i in range(m.start(), m.end()):
                mask[i] = True
    for m in _LONG_RUN.finditer(apply_mask(text, mask)):
        if _PROSE_RUN.fullmatch(m.group()):
            continue
        mask[m.start():m.end()] = [True] * (m.end() - m.start())
    return mask


def apply_mask(text, mask):
    return "".join(" " if (m and ch != "\n") else ch for ch, m in zip(text, mask))


def quote_mask(text):
    mask = [False] * len(text)
    for pat in _QUOTE_PATTERNS:
        for m in pat.finditer(text):
            for i in range(m.start(), m.end()):
                mask[i] = True
    return mask


def quote_blank(text):
    """text with quotations blanked. A quote that ends its own sentence (“Geldik.” Bu ...)
    leaves a period where its closing mark was, so the next sentence still starts after
    a sentence end in the blanked text."""
    out = list(apply_mask(text, quote_mask(text)))
    for pat in _QUOTE_PATTERNS:
        for m in pat.finditer(text):
            if m.group()[:-1].rstrip()[-1:] in (".", "!", "?", "…"):
                out[m.end() - 1] = "."
    return "".join(out)


def mention_spans(text, max_words=3):
    """Spans of short quoted runs ("Herşey", “Türkçe’de”). A quote of a word or two is
    usually a mention of the form, not a use of it, so autofix leaves it alone."""
    out = []
    for pat in _QUOTE_PATTERNS:
        for m in pat.finditer(text):
            if len(m.group()[1:-1].split()) <= max_words:
                out.append((m.start(), m.end()))
    return out


# --- language --------------------------------------------------------------

MIN_WORDS = 8
_TR_WORDS = set("""
ve bir bu için ile de da ki mi mı mu mü ne ama çok daha gibi olarak değil var yok şu o en
her olan sonra kadar göre ancak veya ya hem diye ise nasıl neden şimdi şey biz ben sen siz
bunu bunun şunu olur oldu olduğu yani artık önce hiç bile yine zaten sadece sonra şöyle
""".split())
_EN_WORDS = set("""
the and of to is in that it for with as this are be was you not or by an from at have
can will if we which but what all there their has would should could when then than
""".split())


# Turkish verb and case endings without Turkish letters (kurduk, mimarisini, geliyor);
# only the hook gate uses them, the linter's sentence routing does not
_TR_SUFFIX = re.compile(r"\w{3}(?:d[iu]k|s[iu]n[iu]|[iu]yor|[iu]yoruz)$")


def prose(text):
    """Text with code, URLs, paths and markup blanked out (same mask as the linter)."""
    return apply_mask(text, build_mask(text))


def share(masked):
    """(words, Turkish-looking words, English function words) of already masked text."""
    raw = [w for w in words(masked) if not w[0].isdigit()]
    # "It", "In", "If" must not read as Turkish "ıt"; they vote for neither side, since a
    # Turkish sentence may open with "If" too. All-caps words (KAPI, ILIK) stay Turkish.
    ws = [tr_lower(w) for w in raw if w.isupper() or w.lower() == tr_lower(w)
          or w.lower() not in _EN_WORDS]
    # a capital I opening a mixed-case word ("Install", "Index") is English I, not
    # Turkish I: its dotless ı from tr_lower is no Turkish evidence (Irmak loses its vote)
    keep = [w for w in raw if w.isupper() or w.lower() == tr_lower(w) or w.lower() not in _EN_WORDS]
    letters = [w[1:] if w[0] == "I" and not w.isupper() else w for w in keep]
    tr = sum(1 for w, l in zip(ws, letters)
             if w in _TR_WORDS or any(c in "çğıöşü" for c in tr_lower(l)))
    en = sum(1 for w in ws if w in _EN_WORDS)
    return len(raw), tr, en


# Turkish case, possessive and plural suffixes written after an apostrophe (cache'i, PR'da)
_TR_TAILS = set("""
ı i u ü a e yı yi yu yü ya ye da de ta te dan den tan ten ın in un ün nın nin nun nün
la le yla yle lar ler ları leri ların lerin larda lerde dır dir dur dür tır tir tur tür
na ne nı ni nu nü nda nde ndan nden sı si su sü ki
""".split())
_APOS = re.compile(r"(\w+)['’]([a-zçğıöşü]{1,6})\b")
_EN_TAILS = {"s", "t", "re", "ll", "ve", "d", "m"}


def apostrophe_tails(masked):
    """(Turkish suffixes, English contractions) found after apostrophes. A suffix that
    starts with a vowel needs a consonant or a silent English e before the apostrophe
    (Ahmet'in, cache'i): Turkish writes Ayşe'yi, so Hawai'i is not Turkish."""
    tr = en = 0
    for m in _APOS.finditer(masked):
        stem, tail = m.group(1), m.group(2)
        if tail in _EN_TAILS:
            en += 1
        elif tail in _TR_TAILS and not (tail[0] in "aeıioöuü" and stem[-1].lower() in "aıioöuü"):
            tr += 1
    return tr, en


def hard_evidence(masked):
    """(Turkish, English) counts of signs that do not depend on word lists: a lowercase
    word with ğ, ı or ş, or a Turkish suffix after an apostrophe (cache'i, PR'da), for
    Turkish; a contraction (it's, don't) for English. ç, ö and ü also occur in French and
    German loanwords (façade, über), and capitalized words may be names (Recep Şen)."""
    tr, en = apostrophe_tails(masked)
    for w in words(_APOS.sub(" ", masked)):
        if w[0].islower() and any(c in "ğış" for c in w):
            tr += 1
    return tr, en


def turkish_share(text):
    """(words, Turkish-looking words, English function words) in the prose part of text."""
    return share(prose(nfc(text)))


def is_turkish(text):
    """True when the prose is mostly Turkish: enough words, Turkish share high, little English."""
    masked = prose(nfc(text))
    n, tr, en = share(masked)
    tr += sum(1 for w in words(masked) if _TR_SUFFIX.search(tr_lower(w))
              and not any(c in "çğıöşü" for c in tr_lower(w)) and tr_lower(w) not in _TR_WORDS)
    tr += apostrophe_tails(masked)[0]
    return n >= MIN_WORDS and tr >= 0.3 * n and tr > 2 * en


def english(counts, min_words=MIN_WORDS):
    """True on positive English evidence: enough words and English function words
    clearly ahead of Turkish ones. Short or unclear text counts as Turkish."""
    n, tr, en = counts
    return n >= min_words and en >= 0.12 * n and en > 2 * tr


# --- sentences -------------------------------------------------------------

ABBREVIATIONS = {
    "dr", "prof", "doç", "yrd", "vb", "vs", "no", "s", "sf", "alb", "cad", "sok",
    "mah", "ltd", "şti", "a.ş", "t.c", "alm", "ar", "ing", "bkz", "örn", "yy",
    "av", "müh", "bşk", "gn", "md", "c", "sy", "st", "apt", "tel", "nu", "is",
    "hz", "ord", "uzm", "öğr", "gör", "arş", "op", "fr", "lat", "fars", "yun", "s.a",
}
# real words too: an abbreviation only when capitalized or followed by a digit or lowercase
_AMBIGUOUS = {"gör", "sok", "tel", "no", "is", "ar", "av", "op", "nu", "st", "fr", "lat", "c", "s"}
_ROMAN = re.compile(r"^[IVXLC]+$")
_SENT_END = re.compile(r"[.!?…]+[\"'”’»)]*(?=\s+|$)")
_BLOCK_LINE = re.compile(r"^\s*(?:#{1,6}\s|[-*+•]\s|\d+[.)]\s|\|)")


def _is_abbrev(text, dot_pos):
    j = dot_pos
    while j > 0 and (text[j - 1].isalnum() or text[j - 1] == "."):
        j -= 1
    token = text[j:dot_pos]
    low = tr_lower(token)
    rest = text[dot_pos + 1:dot_pos + 4].lstrip()
    soft = bool(rest) and (rest[0].isdigit() or rest[0].islower())
    if low in _AMBIGUOUS:
        return is_upper_initial(token) or soft  # "Öğr. Gör. Ali" but "gel, gör. Sonra"
    if low in ABBREVIATIONS or low.rstrip(".") in ABBREVIATIONS:
        return True
    if _ROMAN.match(token):
        return True
    if len(token) == 1 and token.isalpha():
        return token.isupper() or soft  # initials: A. Yılmaz
    return False


def split_paragraphs(text):
    """Yield (start, end) of paragraphs separated by blank lines."""
    out = []
    for m in re.finditer(r"(?:[^\n]|\n(?![ \t]*\n))+", text):
        if m.group().strip():
            out.append((m.start(), m.end()))
    return out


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


WORD_RE = re.compile(r"[" + LETTERS + r"0-9]+(?:" + APOS + r"[" + LETTERS + r"]+)?(?:[.,:][0-9]+)*")


def words(text):
    return [m.group() for m in WORD_RE.finditer(text)]


def syllables(word):
    n = sum(1 for ch in tr_lower(word) if ch in VOWELS)
    return max(n, 1)


def last_vowel(word):
    for ch in reversed(tr_lower(word)):
        if ch in VOWELS:
            return ch
    return ""


def atesman(text, sents=None):
    ws = [w for w in words(text) if not w[0].isdigit()]
    if not ws:
        return None
    sents = sents or split_sentences(text)
    nsent = max(len(sents), 1)
    syl = sum(syllables(w) for w in ws)
    return 198.825 - 40.175 * (syl / len(ws)) - 2.610 * (len(ws) / nsent)


class LineIndex:
    def __init__(self, text):
        self.starts = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self.starts.append(i + 1)

    def pos(self, offset):
        lo, hi = 0, len(self.starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1, offset - self.starts[lo] + 1
