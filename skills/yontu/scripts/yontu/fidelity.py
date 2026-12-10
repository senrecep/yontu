"""Fidelity gate: compare an input text with its rewrite.

New numbers, dates, URLs, code spans and names are errors. Removed items and
changes in negation, modality, evidence strength, person, cause and quotes are
warnings. A few over-correction signals are warnings too. The marker counts run on
corrected spelling, so a fix such as çünki -> çünkü or diğil -> değil adds no
connective or negation.
"""
import collections
import re

from . import ozel
from . import profiller
from . import textutil as tu

L = tu.LETTERS
LOW = tu.LOWER

MONTHS = ("ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos",
          "eylül", "ekim", "kasım", "aralık")
NUMBER_WORDS = {
    "sıfır": "0", "bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5", "altı": "6",
    "yedi": "7", "sekiz": "8", "dokuz": "9", "on": "10", "yirmi": "20", "otuz": "30",
    "kırk": "40", "elli": "50", "altmış": "60", "yetmiş": "70", "seksen": "80",
    "doksan": "90", "yüz": "100", "bin": "1000", "milyon": "1000000", "milyar": "1000000000",
    "trilyon": "1000000000000", "yarım": "0.5", "çeyrek": "0.25",
}
# number words that are also other words (bir, yüz "face", altı "under", bin "ride", yedi "ate",
# English "on"); a run of them counts only next to a plain one (iki yüz) or after "yüzde"
AMBIGUOUS_NUMBERS = frozenset(("bir", "yüz", "altı", "bin", "on", "yedi", "yarım", "çeyrek"))
# a day with a case or plural suffix, with or without the apostrophe (pazartesiye, Salı'dan)
_DAY = re.compile(r"(?<![" + L + r"])(pazartesi|salı|çarşamba|perşembe|cumartesi|cuma"
                  r"|pazar(?=\s+(?:günü|sabahı|akşamı|gecesi|öğleden)))"
                  r"(?:['’]?(?:y[ae]|y[ıi]|n[ıi]n|[dt][ae]n?|ki|l[ae]r[ıi]?))?(?![" + L + r"])")
SCALES = {"bin": 1000, "milyon": 10 ** 6, "milyar": 10 ** 9, "trilyon": 10 ** 12}

_FENCE = re.compile(r"^(```|~~~)[^\n]*\n(.*?)(?:^\1[^\n]*$|\Z)", re.S | re.M)
_INLINE = re.compile(r"`([^`\n]+)`")
_FRONT = re.compile(r"\A---\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
_URL = re.compile(r"(?:https?|ftp)://[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]|www\.[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]"
                  r"|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]*\w")  # e-mail starts at its run: linear
_DATE = re.compile(r"(?<!\d)(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})(?!\d)"
                   r"|(?<![\w])(?:\d{1,2}\s+)?(?:" + "|".join(m.capitalize() for m in MONTHS) + r")"
                   r"(?:\s+\d{4})?(?:['’][" + LOW + r"]+)?(?![" + L + r"])")
_NUM = re.compile(r"(?<![\w.,])(?:[-−](?=\d))?%?\s?\d+(?:[.,:]\d+)*\s?%?")
_SCALED = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?)\s+(bin|milyon|milyar|trilyon)(?![" + L + r"])"
                     r"(?:['’][" + LOW + r"]+|[" + LOW + r"]*)")
_UP = re.compile(r"(?<![" + L + r"])(?:art(?:tı|ar|mış|acak|ıyor|ma|ış)|yüksel|çoğal|büyü(?:dü|r|müş|yecek|yor|me))[" + LOW + r"]*")
_DOWN = re.compile(r"(?<![" + L + r"])(?:azal|düş(?:tü|er|müş|ecek|üyor|üş)|gerile|küçül)[" + LOW + r"]*")
# a placeholder the writer left for a missing fact (AI-E9 shape: [Tarih], [Kişi Adı]) is no name
_PLACEHOLDER = re.compile(tu.expand(r"\[[%U][%L]+(?:[ \t][%W]+){0,4}\](?![(\[:])"))
_QUOTE = re.compile(r"\"([^\"\n]{2,400})\"|“([^”\n]{2,400})”|«([^»\n]{2,400})»")
_WORD = re.compile(r"[" + L + r"0-9]+(?:['’][" + L + r"]+)?")
_ACRONYM = re.compile(r"^[" + tu.UPPER + r"0-9]{2,}$")

_NEG = re.compile(
    r"(?<![" + L + r"])(?:değil|yok|hayır|hiçbir|asla)[" + LOW + r"]*"
    r"|[" + L + r"]{2,}(?:m[ae]z(?![" + LOW + r"]*lı)|m[ae]d[ıiuü](?!r)|m[ıiuü]yor|m[ae]y[ae]c[ae][kğ]|m[ae]y[ae]n"
    r"|m[ae]m[ıiuü]ş|m[ae]m[ae]l[ıi]|m[ae]m[ae](?:s[ıi]|y[ıi]|k(?![" + LOW + r"]))|m[ae]y[ıiuü]n|m[ae]d[ae]n|m[ae]y[ıiuü]p|m[ae]s[ıi]n(?![" + LOW + r"]))"
    r"[" + LOW + r"]*", re.M)

# "çekinmeyin", "çekinmeden sorun" invite: the rewrite may say "sorabilirsiniz" (you may) or
# plainly "sorun"; each one dropped allows one -Abil- more or none (_modal_same)
_FEEL_FREE = r"(?<![" + L + r"])çekinme(?:y[ıi]n(?:[ıi]z)?|den)?(?![" + LOW + r"])"


MODALITY = {
    "zorunluluk": r"[" + L + r"]{2,}m[ae]l[ıi](?:[ydt][ıi]r|y[ıi]z|s[ıi]n|y[ıi]m|d[ıi]|ydı)?(?![" + LOW + r"])"
                  r"|(?<![" + L + r"])gerek(?:ir|mektedir|iyor|li|lidir|meli)?(?![" + LOW + r"])"
                  r"|(?<![" + L + r"])zorunlu[" + LOW + r"]*|(?<![" + L + r"])şart(?:tır)?(?![" + LOW + r"])",
    "olanak": r"[" + L + r"]{2,}[ae]bil[" + LOW + r"]*|[" + L + r"]{2,}[ae]m[ae](?:z|d[ıi]|y[ae]c[ae]k|m[ıi]ş)[" + LOW + r"]*"
              r"|(?<![" + L + r"])(?:mümkün|imk[aâ]n|olanak)[" + LOW + r"]*",
    "olasılık": r"(?<![" + L + r"])(?:muhtemelen|belki|galiba|sanırım|herhalde|olasılıkla|büyük\s+ihtimalle|olası)(?![" + LOW + r"])"
                r"|[" + L + r"]{2,}m[ıiuü]ş\s+ol[ae]bilir",
    "kesinlik": r"(?<![" + L + r"])(?:kesinlikle|mutlaka|elbette|şüphesiz|kuşkusuz|tartışmasız|açıkça)(?![" + LOW + r"])",
}
EVIDENCE_LADDER = [
    ("düşündürmek", r"(?<![" + L + r"])düşündür[" + LOW + r"]*"),
    ("işaret etmek", r"(?<![" + L + r"])işaret\s+e[dt][" + LOW + r"]*"),
    ("göstermek", r"(?<![" + L + r"])göster(?:iyor|ir|di|miş|mekte|ecek)[" + LOW + r"]*"),  # finite: not göstermek için
    ("kanıtlamak", r"(?<![" + L + r"])(?:kanıtl|ispatl|ispat\s+e[dt])[" + LOW + r"]*"),
]
_FIRST_PERSON = re.compile(
    r"(?<![" + L + r"])(?:ben|biz|bana|bize|beni|bizi|benim|bizim|bende|bizde|benden|bizden|bence|bizce)(?![" + LOW + r"])"
    r"|(?<![" + L + r"])(?!artık)[" + L + r"]{2,}(?:[ıiuü]yor(?:um|uz)|[dt][ıiuü][mk]|[ae]c[ae]ğ[ıi][mz]|[ae]c[ae]ğ[ıi]z)(?![" + LOW + r"])")
_CAUSE = re.compile(
    r"(?<![" + L + r"])(?:çünkü|zira|bu\s+yüzden|bu\s+nedenle|bu\s+sebeple|dolayısıyla|bundan\s+dolayı)(?![" + LOW + r"])"
    r"|[" + L + r"]{2,}[dt][ıiuü]ğ[ıiuü](?:\s+için|nd[ae]n)(?![" + LOW + r"])"
    r"|(?<![" + L + r"])(?:sayesinde|yüzünden|nedeniyle|sebebiyle)(?![" + LOW + r"])")


# Claim words a rewrite tends to drop with the clause around them ("— tazelik garantisiyle!").
CLAIM_WORDS = ("garanti", "ücretsiz", "bedava", "indirim", "iade", "iptal", "hediye", "taksit",
               "kampanya", "tazelik", "sınırsız", "ömür boyu")
_CLAIM = {w: re.compile(r"(?<![" + L + r"])" + re.escape(w).replace(r"\ ", r"\s+"))
          for w in CLAIM_WORDS}
_SENT_START = re.compile(r"(?:^|[.!?:;\n]\s*|[\"'(]\s*)$")


def _neg_count(text, low):
    """Count negations; skip capitalized words inside a sentence (likely names such as Yılmaz)
    and the invitation çekinmeyin / çekinmeden, which _modal_same weighs as olanak."""
    n = 0
    for m in _NEG.finditer(low):
        i = m.start()
        if re.match(_FEEL_FREE, low[i:]):
            continue
        if text[i] != low[i] and not _SENT_START.search(text[max(0, i - 3):i]):
            continue
        n += 1
    return n


_SPELL = []


def _spell_maps():
    """Regexes for the misspelling maps of the map rules (çünki -> çünkü), built once."""
    if not _SPELL:
        table = {False: {}, True: {}}
        for name in ("rules_tdk.json", "rules_ai.json"):
            for d in profiller.load_json(name)["rules"]:
                if d.get("kind") == "map":
                    for k, v in d["map"].items():
                        table[bool(d.get("suffix"))].setdefault(tu.tr_lower(k), tu.tr_lower(v))
        for suffix, m in sorted(table.items()):
            alt = "|".join(re.escape(k) for k in sorted(m, key=len, reverse=True))
            tail = "" if suffix else r"(?![" + LOW + r"])"
            _SPELL.append((re.compile(r"(?<![" + L + r"])(" + alt + r")" + tail), m))
    return _SPELL


def _respell(text, low):
    """Apply the misspelling maps to text and its lowercase form together, so the marker
    counts compare corrected forms: a spelling fix (çünki -> çünkü, diğil -> değil) is not a
    new connective or negation. Keeps the case of the first letter."""
    for rx, m in _spell_maps():
        out_t, out_l, i = [], [], 0
        for hit in rx.finditer(low):
            a, b = hit.span()
            v = m[hit.group(1)]
            out_t.append(text[i:a])
            out_l.append(low[i:a])
            out_t.append(v[:1].upper() + v[1:] if text[a] != low[a] else v)
            out_l.append(v)
            i = b
        text, low = "".join(out_t) + text[i:], "".join(out_l) + low[i:]
    return text, low


def _count(pattern, low):
    return len(re.findall(pattern, low, re.M))


_IMPOSSIBLE = re.compile(r"[ae]m[ae](?:z|d[ıi]|y[ae]c[ae]k|m[ıi]ş)")


def _modal(name, pattern, low):
    """Count a modality marker. For "olanak" the -(y)AmA- of impossibility (gel-eme-z) has the
    shape of a plain negative after a stem in -a/-e (başla-ma-z, bekle-me-yecek): when what comes
    before -mA- is a verb stem of data/fiiller.json, the word is a negation (SD-07), not a modal."""
    if name != "olanak":
        return _count(pattern, low)
    verbs = ozel._verb_data()[0]
    n = 0
    for m in re.finditer(pattern, low, re.M):
        w = m.group(0)
        k = None if re.search(r"[ae]bil", w) else _IMPOSSIBLE.search(w, 2)
        if k and w[:k.start() + 1] in verbs:
            continue
        n += 1
    return n


def _modal_count(name, pattern):
    """A sentence counter for _moved: (markers, invitations) for olanak, markers otherwise."""
    if name != "olanak":
        return lambda t, lw: _modal(name, pattern, lw)
    return lambda t, lw: (_modal(name, pattern, lw), _count(_FEEL_FREE, lw))


def _modal_same(x, y):
    """Equal counts; for olanak an invitation dropped may become one -Abil- or a plain imperative."""
    if not isinstance(x, tuple):
        return x == y
    d, free = y[0] - x[0], x[1] - y[1]
    return min(0, free) <= d <= max(0, free)


# frames yontu itself asks to delete or flatten: AI-A8 "Unutulmamalıdır ki", AI-B13 "sadece ...
# değil, aynı zamanda" and "-mAklA kalmaz". Their -mAlI and negation say nothing about the claim.
_FRAME_IDS = ("AI-A8", "AI-B13")
_FRAMES = []


def _unframe(text, low):
    if not _FRAMES:
        for d in profiller.load_json("rules_ai.json")["rules"]:
            if d["id"] in _FRAME_IDS:
                _FRAMES.append(re.compile(tu.expand(d["pattern"]), re.M))
    spans = [m.span() for rx in _FRAMES for m in rx.finditer(low)]
    return _blank(text, spans), _blank(low, spans)


def _blank(text, spans):
    chars = list(text)
    for s, e in spans:
        for i in range(s, e):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def number_keys(raw):
    """All plausible readings of a number: 1.500 and 1,500 can both mean 1500."""
    s = raw.strip().strip("%").strip().replace("−", "-")
    sign = "-" if s.startswith("-") else ""
    s = s.lstrip("-")
    keys = {s, s.replace(":", ".")}
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", s):
        keys.add(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", s):
        keys.add(s.replace(",", ""))
    if re.fullmatch(r"\d+,\d+", s):
        keys.add(s.replace(",", "."))
    out = set()
    for k in keys:
        if re.fullmatch(r"\d+\.0+", k):
            k = k.split(".")[0]
        out.add(sign + (k.lstrip("0") or "0"))
    return out


def _scaled_key(num, scale):
    """5 milyon -> 5000000, 2,5 milyar -> 2500000000."""
    from fractions import Fraction
    num = num.replace("−", "-").replace(",", ".")
    try:
        v = Fraction(num) * SCALES[scale]
    except (ValueError, ZeroDivisionError):
        return None
    return str(v.numerator) if v.denominator == 1 else str(float(v))


def _name_stem(word):
    return tu.tr_lower(re.split(r"['’]", word)[0])


def extract(text):
    """Pull comparable items out of a text. Returns {kind: {key: shown}}."""
    text = tu.nfc(text).replace("\r\n", "\n")
    items = {"kod": {}, "url": {}, "tarih": {}, "sayı": {}, "ad": {}, "alıntı": {}}
    digits = items["rakam"] = []  # every number in digits, repeats kept: one value may be said twice
    spans = []
    m = _FRONT.match(text)
    if m:
        spans.append(m.span())
    for m in _FENCE.finditer(text):
        body = m.group(2).strip()
        if body:
            items["kod"][body] = body.splitlines()[0][:60]
        spans.append(m.span())
    work = _blank(text, spans)
    spans = []
    for m in _INLINE.finditer(work):
        items["kod"][m.group(1)] = m.group(1)
        spans.append(m.span())
    work = _blank(work, spans)
    spans = []
    for m in _URL.finditer(work):
        items["url"][m.group(0).rstrip("/")] = m.group(0)
        spans.append(m.span())
    work = _blank(work, spans)
    for m in _QUOTE.finditer(work):
        q = next(g for g in m.groups() if g)
        items["alıntı"][tu.tr_lower(q.strip())] = q.strip()
    spans = []
    for m in _DATE.finditer(work):
        raw = m.group(0)
        key = re.sub(r"['’][" + LOW + r"]+$", "", tu.tr_lower(raw))
        key = re.sub(r"\s+", " ", key)
        items["tarih"][key] = raw
        digits.extend(re.findall(r"\d+", key))  # 3 Mart and "ayın 3'ü" say the same 3
        spans.append(m.span())
    work = _blank(work, spans)
    spans = []
    for m in _SCALED.finditer(work):
        key = _scaled_key(m.group(1), m.group(2))
        if key:
            items["sayı"][key] = m.group(0)
            digits.append(key)
            spans.append(m.span())
    work = _blank(work, spans)
    work = re.sub(r"(?m)^([^\S\n]*)\d+([.)]\s)", lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1)) - 1) + m.group(2)[-1:], work)
    for m in _NUM.finditer(work):
        raw = m.group(0).strip()
        if not re.search(r"\d", raw):
            continue
        items["sayı"][raw.strip("%").strip()] = raw
        digits.append(raw.strip("%").strip())
    work = _blank(work, [m.span() for m in _PLACEHOLDER.finditer(work)])
    for key, shown in _names(work):
        items["ad"].setdefault(key, shown)
    return items


# listed names that are also common words (Metin "text", Ordu "army"): a sentence opener
# with one of these is not taken for a name
_COMMON_NAMES = frozenset(("Metin", "Gül", "Can", "Uğur", "Aydın", "Yaşar", "Eren", "Ece", "Ordu",
                           "Kartal", "Konak", "Kemer", "Van", "Batman", "Ağrı", "Tokat", "Afyon",
                           "Çeşme", "Kapaklı", "Bayraklı", "Selçuklu", "Meram", "Balkan"))
_LISTED = []


def _listed():
    """Places and first names of data/ozel_adlar.json, less the ones that are common words."""
    if not _LISTED:
        data = profiller.load_json("ozel_adlar.json")
        _LISTED.append(frozenset(data["yer"]) - _COMMON_NAMES)
        _LISTED.append(frozenset(data["kisi"]) - _COMMON_NAMES)
    return _LISTED


def _names(work):
    """Capitalized words that are not sentence-initial, words with an apostrophe
    suffix after a capital, acronyms, and a listed place or first name at sentence start."""
    out = []
    places, people = _listed()
    for line in work.split("\n"):
        body = re.sub(r"^\s*(?:#{1,6}\s+|[-*+•]\s+|\d+[.)]\s+|>\s*|\|)", "", line)
        start_of_sentence = True
        ws = [w for w in _WORD.findall(body) if not w[0].isdigit()]
        # a Title Case # heading (Sektörün Lideri Çığır Açan Adım): its capitals are not names,
        # but a listed name, the word after a listed first name (Serkan Aydın) and an apostrophe
        # suffix count there too. A plain line or a list item is no heading: a name added to a
        # bullet (- Ürün Tanıtımı Acme Holding) counts.
        # shortcut: an unlisted name added to a # heading still passes; a word list would catch it
        heading = re.match(r"^\s*#{1,6}\s", line)
        title = len(ws) >= 3 and heading and all(
            tu.is_upper_initial(w) for w in ws
            if w not in ("ve", "ile", "ya", "veya", "da", "de", "ki", "mi", "mı"))
        prev = None
        for m in _WORD.finditer(body):
            w = m.group(0)
            before = body[:m.start()].rstrip()
            if before and before[-1] in ".!?:…|(\"“«'‘-–·/•;":
                start_of_sentence = True
            is_cap = tu.is_upper_initial(w) and not w[0].isdigit()
            if is_cap:
                stem = re.split(r"['’]", w)[0]
                listed = stem in places or stem in people
                if _ACRONYM.match(stem) and not stem.isdigit():
                    out.append((_name_stem(w), stem))
                elif title and not (listed or prev in people or "'" in w or "’" in w):
                    pass
                elif "'" in w or "’" in w or not start_of_sentence or listed:
                    out.append((_name_stem(w), stem))
            prev = re.split(r"['’]", w)[0] if is_cap else None
            start_of_sentence = False
    return out


def _word_set(low):
    return set(_WORD.findall(re.sub(r"['’]", "", low)))


def _present_name(key, words):
    """True when some word of the other text is the same name with other suffixes."""
    key = re.sub(r"['’]", "", key)
    for w in words:
        if w.startswith(key) or key.startswith(w) and len(w) >= 4:
            return True
        n = 0
        for a, b in zip(w, key):
            if a != b:
                break
            n += 1
        if n >= max(4, min(len(w), len(key)) - 3):
            return True
    return False


def _number_words(low):
    """Single number words and the values of runs such as "on iki" or "iki yüz bin", each
    with how often it occurs."""
    found = collections.Counter()
    total = cur = 0
    run = 0

    def close():
        if run > 1 and total + cur:
            found[str(total + cur)] += 1

    for m in re.finditer(r"[" + LOW + r"]+|[^" + LOW + r"]+", low):
        w = m.group(0)
        if not w.strip():
            continue
        v = NUMBER_WORDS.get(w)
        if v is None or "." in v:
            close()
            total = cur = run = 0
            if v is not None:
                found[v] += 1
            continue
        found[v] += 1
        v = int(v)
        if v == 100:
            cur = (cur or 1) * 100
        elif v >= 1000:
            total += (cur or 1) * v
            cur = 0
        else:
            cur += v
        run += 1
    close()
    return found


# a number word inside an idiom is not a number: "dört gözle bekliyorum" (AI-B16's own rewrite drops it)
_IDIOM_NUMBERS = re.compile(r"(?<![" + L + r"])dört(?=\s+gözle(?![" + LOW + r"]))")


def _without_idioms(low):
    return _IDIOM_NUMBERS.sub(lambda m: " " * len(m.group(0)), low)


def _number_runs(low):
    """{value: shown} for numbers written in words (üç, yüzde on, iki yüz bin) that cannot be
    another word: the digits are compared elsewhere, these are the facts a rewrite may change."""
    out = {}
    toks = list(re.finditer(r"[" + LOW + r"]+", low))
    i = 0
    while i < len(toks):
        if toks[i].group() not in NUMBER_WORDS:
            i += 1
            continue
        j = i
        while (j + 1 < len(toks) and toks[j + 1].group() in NUMBER_WORDS
               and not low[toks[j].end():toks[j + 1].start()].strip()):
            j += 1
        run = [t.group() for t in toks[i:j + 1]]
        after_percent = i > 0 and toks[i - 1].group() == "yüzde"
        if re.search(r"\d\s*$", low[max(0, toks[i].start() - 3):toks[i].start()]):
            pass  # 5 milyon: a scaled number, compared with the digits
        elif after_percent or any(w not in AMBIGUOUS_NUMBERS for w in run):
            vals = _number_words(" ".join(run))
            total = max(vals, key=lambda v: float(v)) if vals else None
            if total is not None:
                if j + 1 < len(toks) and toks[j + 1].group() == "buçuk":  # iki buçuk = 2,5
                    j += 1
                    total = ("%f" % (float(total) + 0.5)).rstrip("0").rstrip(".")
                out[total] = low[toks[i].start():toks[j].end()]
        i = j + 1
    return out


def _sentences(text):
    return [text[s:e] for s, e in tu.split_sentences(text)]


def _moved(old, low_old, new, low_new, count, same=lambda x, y: x == y):
    """(n, old, new) for the first sentence whose count changed when both texts have the
    same number of sentences and the same total; None otherwise. A text-wide count lets a
    marker lost in one sentence and gained in another cancel out (olabilir -> olmayacak,
    çekinmeyiniz -> yazabilirsiniz)."""
    so, sn = tu.split_sentences(old), tu.split_sentences(new)
    if len(so) != len(sn) or len(so) < 2:
        return None
    # a sentence the other text has word for word was only moved (a reordering): skip it
    both = (collections.Counter(low_old[a:b].strip() for a, b in so)
            & collections.Counter(low_new[c:d].strip() for c, d in sn))

    def rest(spans, low):
        left, out = both.copy(), []
        for i, (a, b) in enumerate(spans):
            if left[low[a:b].strip()] > 0:
                left[low[a:b].strip()] -= 1
            else:
                out.append((i, a, b))
        return out
    for (_, a, b), (i, c, d) in zip(rest(so, low_old), rest(sn, low_new)):
        x, y = count(old[a:b], low_old[a:b]), count(new[c:d], low_new[c:d])
        if not same(x, y):
            return (i + 1, sum(x) if isinstance(x, tuple) else x, sum(y) if isinstance(y, tuple) else y)
    return None


_SUFFIX_TAIL = re.compile(r"['’]?[" + LOW + r"]*")


def _name_runs(added, new, other_low=""):
    """Join new names that stand next to each other in the new text (Genel Müdür Aylin
    Hanım) into one item: one insertion, one finding. A run also takes the sentence-initial
    first name just before it (Ahmet Yılmaz katıldı) when that name is not in the other
    text: _names skips sentence-initial words. Only a first name of data/ozel_adlar.json
    joins, so "Toplantıya Serkan Bulut" stays "Serkan Bulut".
    shortcut: an unlisted sentence-initial first name still shows apart; extend the list."""
    # one pass over the new text indexes the word pairs; a search per name was names x text
    pairs, first = collections.defaultdict(set), {}
    for m in re.finditer(r"([" + L + r"0-9]+(?:['’][" + LOW + r"]*)?)[ \t]+(?=([" + L + r"0-9]+))", new):
        pairs[m.group(2)].add(m.group(1))
    for m in re.finditer(r"(?:^|(?<=[.!?…:]\s)|(?<=\n))([" + tu.UPPER + r"][" + LOW + r"]+)[ \t]+(?=(["
                         + L + r"0-9]+))", new):
        first.setdefault(m.group(2), m.group(1))
    out = []
    for shown in added:
        prev = out[-1].split()[-1] if out else None
        if prev and any(w.startswith(prev) and _SUFFIX_TAIL.fullmatch(w[len(prev):])
                        for w in pairs.get(shown, ())):
            out[-1] += " " + shown
        else:
            out.append(shown)
    other = _word_set(other_low)
    people = frozenset(profiller.load_json("ozel_adlar.json")["kisi"])
    for i, run in enumerate(out):
        name = first.get(run.split()[0])
        if name and name in people and tu.tr_lower(name) not in other:
            out[i] = name + " " + run
    return out


def _overcorrection(old, new):
    out = []
    so, sn = _sentences(old), _sentences(new)
    short = lambda ss: sum(1 for s in ss if 0 < len(tu.words(s)) <= 3)
    if len(sn) >= 5:
        rn = short(sn) / float(len(sn))
        ro = short(so) / float(len(so)) if so else 0.0
        if rn > 0.2 and rn > ro + 0.05:
            out.append(("SD-12", "Kısa vurucu cümle oranı arttı: %%%d." % round(rn * 100)))
    qa = lambda ss: sum(1 for i, s in enumerate(ss[:-1]) if s.rstrip().endswith("?")
                        and not ss[i + 1].rstrip().endswith("?"))
    words_new = max(len(tu.words(new)), 1)
    qn, qo = qa(sn), qa(so)
    if qn > qo and qn >= max(2, 2 * words_new / 300.0):
        out.append(("SD-13", "Soru-cevap çifti eklendi: %d." % (qn - qo)))
    return out


MESSAGES = {
    "kod": ("SD-04", "Yeni kod parçası"),
    "url": ("SD-03", "Yeni URL veya e-posta"),
    "tarih": ("SD-02", "Yeni tarih"),
    "sayı": ("SD-01", "Yeni sayı"),
    "ad": ("SD-05", "Yeni özel ad"),
}


class _Side(object):
    """One text's items, with lookups that tolerate suffixes and number formats."""

    def __init__(self, items, low):
        self.items = items
        self.low = low
        self.words = _word_set(low)
        self.words_n = _number_words(_without_idioms(low))
        self.numkeys = set(self.words_n)
        self.digit_keys = [number_keys(raw) for raw in items["rakam"]]
        for raw in items["sayı"]:
            self.numkeys |= number_keys(raw)
        for d in items["tarih"]:
            for part in re.findall(r"\d+", d):
                self.numkeys |= number_keys(part)
        # an inflected number word (ikisi, üçü) says its number too; only for numbers in words
        self.word_keys = self.numkeys | set(v for w in self.words for k, v in NUMBER_WORDS.items()
                                            if k not in AMBIGUOUS_NUMBERS and w.startswith(k))

    def has(self, kind, key):
        if key in self.items[kind]:
            return True
        if kind == "ad":
            return _present_name(key, self.words)
        if kind == "sayı":
            return bool(number_keys(key) & self.numkeys)
        if kind == "tarih":  # sayı parçası tam olmalı: "4", "2024" içinde sayılmaz
            return all(re.search(r"(?<!\d)%s(?!\d)" % re.escape(p), self.low) if p.isdigit()
                       else p in self.low for p in key.split())
        if kind == "kod":
            return tu.tr_lower(key) in self.low
        return False

    def times(self, key):
        """(numbers in digits, all numbers) that can read as key: "dört gözle" and "4" are
        both 4, so a 4 written into a text that already says "dört" is still a new number."""
        keys = number_keys(key)
        d = sum(1 for k in self.digit_keys if k & keys)
        return d, d + sum(self.words_n[k] for k in keys)


def _more(side, other, key):
    """True when side says key in digits more often than other, and says it more often in all."""
    (d1, t1), (d2, t2) = side.times(key), other.times(key)
    return d1 > d2 and t1 > t2


_LONG_WORD = re.compile(r"(?<!\w)\w{%d,}" % tu.LONG_RUN)


def compare(old, new):
    """Return {"findings": [...], "errors": n, "warnings": n}."""
    old, new = tu.nfc(old).replace("\r\n", "\n"), tu.nfc(new).replace("\r\n", "\n")
    # a run of LONG_RUN word characters or more is junk, and the extract regexes cost its square: blank it
    old, new = (_LONG_WORD.sub(lambda m: " " * len(m.group()), x) for x in (old, new))
    a, b = extract(old), extract(new)
    low_old, low_new = tu.tr_lower(old), tu.tr_lower(new)
    findings = []

    def add(fid, level, message, item=None):
        f = {"id": fid, "level": level, "message": message}
        if item is not None:
            f["item"] = item
        findings.append(f)

    side_old = _Side(a, low_old)
    side_new = _Side(b, low_new)
    for kind in ("kod", "url", "tarih", "sayı", "ad"):
        fid, msg = MESSAGES[kind]
        added = [shown for key, shown in b[kind].items() if not side_old.has(kind, key)
                 or kind == "sayı" and _more(side_new, side_old, key) and not side_old.times(key)[0]]
        if kind == "sayı":
            # the old text has this value in digits too: a repeat may restate it, so only warn
            for key, shown in b[kind].items():
                if side_old.has(kind, key) and side_old.times(key)[0] and _more(side_new, side_old, key):
                    add(fid, "warning", "Sayı eski metinden daha sık geçiyor: %s (%d → %d)."
                        % (shown, side_old.times(key)[0], side_new.times(key)[0]), shown)
        if kind == "ad":
            added = _name_runs(added, new, low_old)
        for shown in added:
            add(fid, "error", "%s: %s" % (msg, shown), shown)
        removed = [shown for key, shown in a[kind].items() if not side_new.has(kind, key)
                   or kind == "sayı" and _more(side_old, side_new, key)]
        if kind == "ad":
            removed = _name_runs(removed, old, low_new)
        for shown in removed:
            add("SD-06", "warning", "Çıkarılan öğe (%s): %s" % (kind, shown), shown)
    runs_old, runs_new = _number_runs(_without_idioms(low_old)), _number_runs(_without_idioms(low_new))
    for val, shown in runs_new.items():
        if val not in side_old.word_keys:
            add("SD-01", "error", "%s: %s" % (MESSAGES["sayı"][1], shown), shown)
    for val, shown in runs_old.items():
        if val not in side_new.numkeys:
            add("SD-06", "warning", "Çıkarılan öğe (sayı): %s" % shown, shown)
    days_old, days_new = set(_DAY.findall(low_old)), set(_DAY.findall(low_new))
    for day in sorted(days_new - days_old):
        add("SD-02", "error", "%s: %s" % (MESSAGES["tarih"][1], day), day)
    for day in sorted(days_old - days_new):
        add("SD-06", "warning", "Çıkarılan öğe (tarih): %s" % day, day)
    for key, shown in b["alıntı"].items():
        if key not in a["alıntı"] and key not in low_old:
            add("SD-14", "warning", "Yeni alıntı: \"%s\"" % shown[:60], shown)
    for key, shown in a["alıntı"].items():
        if key not in b["alıntı"] and key not in low_new:
            add("SD-06", "warning", "Çıkarılan alıntı: \"%s\"" % shown[:60], shown)

    old, low_old = _unframe(*_respell(old, low_old))
    new, low_new = _unframe(*_respell(new, low_new))
    no, nn = _neg_count(old, low_old), _neg_count(new, low_new)
    neg_moved = _moved(old, low_old, new, low_new, _neg_count)
    if no != nn or neg_moved:
        # a warning, not an error as in yontu-english: the suffix count misreads yontu's own rewrites
        what = ("Olumsuzluk sayısı değişti: %d → %d." % (no, nn) if no != nn else
                "Olumsuzluk cümleler arasında yer değiştirdi: %d. cümlede %d → %d, toplam aynı." % neg_moved)
        add("SD-07", "warning", what + " Türkçe olumsuzluk ekten sayıldığı ve yontu'nun kendi "
            "düzeltmelerinde yanılabildiği için bu bir uyarıdır, İngilizcedeki gibi hata değil.")
    for name, pat in MODALITY.items():
        count = _modal_count(name, pat)
        co, cn = count(old, low_old), count(new, low_new)
        if not _modal_same(co, cn):
            co, cn = (sum(co), sum(cn)) if name == "olanak" else (co, cn)
            add("SD-08", "warning", "Kip belirteci değişti (%s): %d → %d." % (name, co, cn))
            continue
        moved = _moved(old, low_old, new, low_new, count, _modal_same)
        if moved:
            # the total stayed, but a sentence lost its marker and another gained one
            add("SD-08", "warning", "Kip belirteci cümleler arasında yer değiştirdi (%s): %d. cümlede "
                "%d → %d, toplam aynı." % ((name,) + moved))
    ladder_old = [_count(p, low_old) for _, p in EVIDENCE_LADDER]
    ladder_new = [_count(p, low_new) for _, p in EVIDENCE_LADDER]
    if ladder_old != ladder_new:
        moved = ", ".join("%s %d → %d" % (EVIDENCE_LADDER[i][0], o, n)
                          for i, (o, n) in enumerate(zip(ladder_old, ladder_new)) if o != n)
        add("SD-09", "warning", "Kanıt basamağı değişti: %s." % moved)
    uo, do_ = len(_UP.findall(low_old)), len(_DOWN.findall(low_old))
    un, dn = len(_UP.findall(low_new)), len(_DOWN.findall(low_new))
    if (un < uo and dn > do_) or (un > uo and dn < do_):
        add("SD-15", "warning", "Yön değişti: artış %d → %d, azalış %d → %d." % (uo, un, do_, dn))
    fo, fn = len(_FIRST_PERSON.findall(low_old)), len(_FIRST_PERSON.findall(low_new))
    if fn > fo:
        add("SD-10", "warning", "Birinci şahıs eklendi: %d → %d." % (fo, fn))
    co, cn = len(_CAUSE.findall(low_old)), len(_CAUSE.findall(low_new))
    if cn > co:
        add("SD-11", "warning", "Yeni neden bağı eklendi: %d → %d." % (co, cn))
    for word, pat in _CLAIM.items():
        co, cn = len(pat.findall(low_old)), len(pat.findall(low_new))
        if cn < co:
            add("SD-16", "warning", "İddia sözcüğü çıkarıldı (%s): %d → %d." % (word, co, cn), word)
    for fid, msg in _overcorrection(old, new):
        add(fid, "warning", msg)
    errors = sum(1 for f in findings if f["level"] == "error")
    return {"findings": findings, "errors": errors, "warnings": len(findings) - errors}
