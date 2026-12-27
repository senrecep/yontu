"""Fidelity gate: compare an input text with its rewrite.

New numbers, dates, URLs, code spans and names are errors. Removed items and
changes in negation, modality, evidence strength, person, cause and quotes are
warnings. So are a kept number with another unit, sign or bound (SD-17), values that
traded places (SD-18) and a meaning word that flipped or fell out of its sentence (SD-19):
anlam.py finds them with the word lists of anlam_tr.py. A few over-correction signals are
warnings too. The marker counts run on
corrected spelling, so a fix such as çünki -> çünkü or diğil -> değil adds no
connective or negation.
"""
import collections
import re

from . import anlam
from . import anlam_tr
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
# after one of these an ambiguous number word is a number: on gün, bin kişi, yarım saat
_COUNTED = re.compile(r"\s+(?:saniye|dakika|saat|gün|hafta|ay|yıl|sene|kişi|adet|tane|kez|kere|kat|lira|dolar|euro|avro|puan"
                      r"|metre|kilometre|santim|kilo|gram|litre|ton|sayfa|madde|soru)(?:[" + LOW + r"]{0,5})(?![" + L + r"])")
SCALES = {"bin": 1000, "milyon": 10 ** 6, "milyar": 10 ** 9, "trilyon": 10 ** 12}

# a month in lower case, only where it cannot be another word: "ocakta" is also "on the stove", "ekimde"
# also "while sowing", so these two need more than a case suffix
_MONTH = re.compile(r"(?<![" + L + r"])(" + "|".join(MONTHS) + r")(?=\s+(?:ay[ıi]|son|baş[ıi]|orta)|(?:['’]|(?<!ocak)(?<!ekim))[dt][ae]n?(?![" + L + r"]))")

_FENCE = re.compile(r"^(```|~~~)[^\n]*\n(.*?)(?:^\1[^\n]*$|\Z)", re.S | re.M)
_INLINE = re.compile(r"`([^`\n]+)`")
_FRONT = re.compile(r"\A---\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
_URL = re.compile(r"(?:https?|ftp)://(?:[^\s<>()\"'`]|\([^\s<>()\"'`]*\))+(?<![.,;:!?])|www\.[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]"
                  r"|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]*\w")  # e-mail starts at its run: linear
# ornek.com, config.yaml, @hesap, #etiket; a run-in sentence (bitti.Sonra) has no known ending
_HANDLE = re.compile(r"(?<![\w./@#-])(?:(?:[\w-]+\.)+(?:com|net|org|io|dev|app|edu|gov|info|tr|ya?ml|json|toml|ini|md|txt|csv|pdf|docx?"
                     r"|xlsx?|py|tsx?|sh|sql|html|css|xml|log|png|jpe?g|svg|zip)(?![\w-])|[@#][^\W\d]\w+)")
_DATE = re.compile(r"(?<!\d)(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})(?!\d)"
                   r"|(?<![\w])(?:\d{1,2}\s+)?(?:" + "|".join(m.capitalize() for m in MONTHS) + r")"
                   r"(?:\s+\d{4})?(?:['’][" + LOW + r"]+)?(?![" + L + r"])")
_NUM = re.compile(r"(?<![\w.,])(?:[-−](?=\d))?%?\s?\d+(?:[.,:]\d+)*\s?%?")
# v2.1, s.12, md.5, x86, .05: a number glued to a short mark
_GLUED = re.compile(r"(?<![\w.,])(?:[vVx]|[" + L + r"]{1,3}\.)(\d+(?:[.,]\d+)*)|(?<![\w.,])(\.\d+)")
_SCALED = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)*)\s+(bin|milyon|milyar|trilyon)(?![" + L + r"])"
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
    r"|m[ae]m[ıiuü]ş|m[ae]m[ae]l[ıi]|m[ae]m[ae](?:s[ıi]|y[ıi]|kt[ae]|k(?![" + LOW + r"]))|m[ae]y[ıiuü]n|m[ae]d[ae]n|m[ae]y[ıiuü]p|m[ae]s[ıi]n(?![" + LOW + r"]))"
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
CLAIM_WORDS = ("garanti", "ücretsiz", "indirim", "iade", "iptal", "hediye", "taksit",
               "kampanya", "tazelik", "sınırsız", "ömür boyu")
_CLAIM_SAME = {"ücretsiz": "ücretsiz|bedava|parasız", "sınırsız": "sınırsız|limitsiz",
               "garanti": r"garanti(?!\s+(?:altına|e[dt]|teşkil\s+e[dt]))"}
_CLAIM = {w: re.compile(r"(?<![" + L + r"])(?:" + _CLAIM_SAME.get(w, re.escape(w).replace(r"\ ", r"\s+")) + r")")
          for w in CLAIM_WORDS}
_CLAIM_VERBS = ("iade", "iptal")  # also the plain words for geri vermek and sonlandırmak: no new promise
_NO_FEE = re.compile(r"(?<![" + L + r"])(?:ücret|para|bedel)[" + LOW + r"]*\s+(?:[" + LOW + r"]+\s+){0,2}?"
                     r"(?:yok|(?:al[ıi]n|öde(?:n)?|iste(?:n)?|ed[ıi]l)m)")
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


def _keys(raw):
    """number_keys less the reading Turkish does not have: 10.000 is ten thousand, never 10.000 = 10."""
    keys = number_keys(raw)
    m = re.match(r"\W*(\d{1,3})\.000\W*$", raw)
    return keys - {m.group(1), "-" + m.group(1)} if m else keys


def _scaled_key(num, scale):
    """5 milyon -> 5000000, 2,5 milyar -> 2500000000, 1.500 milyon -> 1500000000."""
    from fractions import Fraction
    num = num.replace("−", "-")
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", num):
        num = num.replace(".", "")
    num = num.replace(",", ".")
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
    items = {"kod": {}, "url": {}, "dosya": {}, "tarih": {}, "sayı": {}, "ad": {}, "alıntı": {}}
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
    for kind, rx in (("url", _URL), ("dosya", _HANDLE)):
        for m in rx.finditer(work):
            items[kind][m.group(0).rstrip("/")] = m.group(0)
            spans.append(m.span())
        work, spans = _blank(work, spans), []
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
    work = _blank(work, _markers(work))
    spans = []
    for m in _GLUED.finditer(work):
        if text[m.start() - 1:m.start()].isdigit():  # the end of a clock time blanked above
            continue
        key = m.group(1) or "0" + m.group(2)
        items["sayı"][key] = m.group(0)
        digits.append(key)
        spans.append(m.span())
    work = _blank(work, spans)
    for m in _NUM.finditer(work):
        raw = m.group(0).strip()
        if not re.search(r"\d", raw):
            continue
        items["sayı"][raw.strip("%").strip()] = raw
        digits.append(raw.strip("%").strip())
    work = _blank(work, [m.span() for m in _PLACEHOLDER.finditer(work)])
    for key, shown in _names(work):
        items["ad"].setdefault(key, shown)
    items["parantez"] = {_name_stem(w): w for w in _IN_PARENS.findall(work)}
    return items


# "(Stripe)": the capital may only open the parenthesis, so a new one is a warning
_IN_PARENS = re.compile(r"(?<=\()[" + tu.UPPER + r"][" + LOW + r"]{2,}(?=\))")
_MARKER = re.compile(r"[^\S\n]*\d+[.)]\s")


def _markers(text):
    """Spans of the list markers. "3. sırada bitirdi" on a line of its own is an ordinal in a text."""
    out, pos = [], 0
    lines = text.split("\n")
    marked = [_MARKER.match(x) for x in lines]
    for i, line in enumerate(lines):
        m = marked[i]
        if m and (not line[m.end():m.end() + 1].islower() or ")" in m.group()
                  or i and marked[i - 1] or i + 1 < len(lines) and marked[i + 1]):
            out.append((pos, pos + m.end()))
        pos += len(line) + 1
    return out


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
    return _LISTED[:2]


def _listed_low():
    if len(_LISTED) < 3:
        _LISTED.append(frozenset(tu.tr_lower(w) for names in _listed() for w in names))
    return _LISTED[2]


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
            stem = re.split(r"['’]", w)[0]
            if stem in _UNIT_CAPS:
                prev, start_of_sentence = None, False
                continue
            is_cap = tu.is_upper_initial(w) and not w[0].isdigit()
            if is_cap:
                if _INNER_CAP.match(w):  # O'Brien
                    out.append((tu.tr_lower(re.sub(r"['’]", "", w)), w))
                    continue
                listed = stem in places or stem in people
                if stem in _CURRENCY and (re.search(r"\d\s?$|\s{2}$", body[max(0, m.start() - 2):m.start()]) or re.match(r"\s?\d", body[m.end():m.end() + 2])):
                    pass  # "250 EUR" is a unit, as "250 euro" is; two spaces stand for a blanked number
                elif _ACRONYM.match(stem) and not stem.isdigit():
                    out.append((_name_stem(w), stem))
                elif title and not (listed or prev in people or "'" in w or "’" in w):
                    pass
                elif "'" in w or "’" in w or not start_of_sentence or listed:
                    out.append((_name_stem(w), stem))
            elif re.search(r"[" + LOW + r"][" + tu.UPPER + r"]", w):  # iPhone, macOS
                out.append((_name_stem(w), stem))
            prev = stem if is_cap else None
            start_of_sentence = False
    return out


_CURRENCY = frozenset(("USD", "EUR", "GBP", "JPY", "TRY", "TL"))
# unit symbols with a capital inside: "30 kWh" is a unit, as "30 kilovatsaat" is
_UNIT_CAPS = frozenset("kW kWh mW mWh MWh GWh kV mV mA mAh dB dBm mL dL kHz MHz GHz kPa MPa pH".split())
_INNER_CAP = re.compile(r"[" + tu.UPPER + r"]['’][" + tu.UPPER + r"][" + LOW + r"]+$")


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


# what may follow a name stem: -lI -sIz -CI, plural, possessive, case; a softened k p ç t before it
_TAIL = re.compile(r"[kpçtğbcd]?(?:[lcç][ıiuü]|s[ıiuü]z|l[ıiuü][kğ])?(?:l[ae]r)?(?:[ıiuü]?m(?:[ıiuü]z)?|[ıiuü]n[ıiuü]z|s?[ıiuü])?n?"
                   r"(?:y?[ae]|y?[ıiuü]|n?[ıiuü]n|[dt][ae]n?|y?l[ae]|[cç][ae])?(?:ki[" + LOW + r"]*|[dt][ıiuü]r)?")
_CASE_TAIL = re.compile(r"y?[ae]|[dt][ae]n?|y?l[ae]")


def _same_name(x, y, lows):
    """True when x and y can be one name with other suffixes: Bakanlık, Bakanlığı. Antalya and
    Antakya cannot, nor can Nijer and Nijerya'ya, where a case ending would follow another."""
    n = 0
    while n < min(len(x), len(y)) and x[n] == y[n]:
        n += 1
    long, tail = max(x, y, key=len), max(x[n:], y[n:], key=len)
    if x == y or tu.tr_lower(x).translate(_FOLD) == y.translate(_FOLD):  # Kadikoy -> Kadıköy
        return True
    if n == min(len(x), len(y)) and _CASE_TAIL.fullmatch(tail) and (
            long in _listed_low() or any(long + q in low for q in "'’" for low in lows)):
        return False
    return n > 1 and bool(_TAIL.fullmatch(x[n:]) and _TAIL.fullmatch(y[n:]))


_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def _similar_names(a, b, side_old, side_new):
    """[(old name, new name)] that _present_name takes for one name though the endings differ by
    more than a suffix, and the acronyms it finds inside another word (AB in abone)."""
    lows = side_old.low, side_new.low
    words_old, words_new = ({re.split(r"['’]", w)[0] for w in _WORD.findall(low)} for low in lows)

    def odd(own, other, side, words):
        return [(k, shown) for k, shown in own.items() if k not in other and side.has("ad", k)
                and not any(_same_name(k, w, lows) for w in words if w[:2] == k[:2])]
    gone, out = odd(a["ad"], b["ad"], side_new, words_new), []
    for k, shown in odd(b["ad"], a["ad"], side_old, words_old):
        near = next((g for g in gone if g[0][:3] == k[:3]), None)
        if near:
            gone.remove(near)
            out.append((near[1], shown))
        elif _ACRONYM.match(shown):
            out.append(("", shown))
    return out


def _number_words(low):
    """Single number words and the values of runs such as "on iki" or "iki yüz bin", each
    with how often it occurs."""
    found = collections.Counter()
    total = cur = 0
    run = 0

    def close():
        if run > 1 and 0 < total + cur < 10 ** 30:  # str() refuses an int of thousands of digits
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


def _runs(low):
    """[(start, end, value)] of the numbers written in words (üç, yüzde on, iki yüz bin) that cannot
    be another word."""
    out = []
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
        elif (after_percent or any(w not in AMBIGUOUS_NUMBERS for w in run)
              or run != ["bir"] and _COUNTED.match(low, toks[j].end())):
            vals = _number_words(" ".join(run))
            total = max(vals, key=lambda v: float(v)) if vals else None
            if total is not None:
                if j + 1 < len(toks) and toks[j + 1].group() == "buçuk":  # iki buçuk = 2,5
                    j += 1
                    total = ("%f" % (float(total) + 0.5)).rstrip("0").rstrip(".")
                out.append((toks[i].start(), toks[j].end(), total))
        i = j + 1
    return out


def _number_runs(low):
    """{value: shown} of _runs: the digits are compared elsewhere, these are the facts a rewrite
    may change."""
    return {v: low[a:b] for a, b, v in _runs(low)}


_DIGITS = re.compile(r"(?<![\w.,])(?:(?<![^\W\d][-/])|(?<=\bbin-)|(?<=ily[oa][nr]-))(\d+(?:[.,:/]\d+)*)(?:\s+(bin|milyon|milyar|trilyon)(?![" + L + r"]))?")


def _numbers(low):
    """[(start, end, key)] of all numbers of a sentence for anlam; a list marker is no number."""
    out = []
    marker = re.match(r"\s*(?:#+\s+)?\d+[.)]\s", low)
    for m in _DIGITS.finditer(low, marker.end() if marker else 0):
        raw = m.group(1)
        key = raw.replace(":", ".")
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", raw):
            key = re.sub(r"\.?0+$", "", raw.replace(".", "").replace(",", ".")) if "," in raw else raw.replace(".", "")
        elif re.fullmatch(r"\d+,\d+", raw):
            key = raw.replace(",", ".").rstrip("0").rstrip(".")
        if m.group(2):
            key = _scaled_key(raw, m.group(2)) or key
        out.append((m.start(), m.end(), key))
    return sorted(out + _runs(_without_idioms(low)))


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


# a word both checks read: "2 saat önce", "5 günden uzun", "başarısız oldu"
_SAME_EDIT = {"sıra": "süre sınırı", "yön": "sınır", "hız": "sınır", "kapsam yönü": "kapsam", "sınırlama": "sınır", "örtük olumsuzluk": "sIz eki"}
# axes a negation gained or lost elsewhere in the sentence cannot make up for
_NO_NEG = frozenset(("miktar", "dönem", "zaman", "gün sınırı", "gün bölümü", "hafta bölümü", "süreklilik"))
_ANLAM_SPEC = dict(anlam_tr.SPEC, split=tu.split_sentences, lower=tu.tr_lower, numbers=_numbers)


def _meaning(old, new, low_old, low_new, findings, add):
    """SD-17, SD-18 and SD-19 (and SD-01, SD-15 for a number or a direction the counts missed):
    turn the results of anlam into warnings, at most one for an edit."""
    seen = collections.defaultdict(set)
    for f in findings:
        seen[f["id"]].add(f.get("item"))
    moved_keys = set()  # numbers that already have a finding as added or removed
    named = {tu.tr_lower(item or "") for fid in ("SD-01", "SD-02", "SD-06") for item in seen[fid]}
    for fid in ("SD-01", "SD-02", "SD-06"):
        for item in seen[fid]:
            moved_keys |= {k for _, _, k in _numbers(tu.tr_lower(item or ""))}
    dates = {tu.tr_lower(x or "") for x in seen["SD-02"]}
    results = anlam.meaning_changes(_FRONT.sub("", old), _FRONT.sub("", new), _ANLAM_SPEC)
    cells = " ".join(tu.tr_lower(r["old"]) for r in results if r["check"] == "cell")
    done = set()  # (sentence, family) pairs that have their finding
    turned = {r["old_text"] for r in results if r["check"] in anlam_tr.RELATION}
    for r in results:
        check, pair = r["check"], r["old_text"]
        shown = "%s → %s" % (r["old"] or "yok", r["new"] or "yok")
        was, now = tu.tr_lower(r["old"]), tu.tr_lower(r["new"])
        # where it is: the number says that for SD-17, the words around it for the others
        place = " Cümle: \"%s\"" % " ".join(pair.split())[:80]
        if check in ("slot", "cell"):
            if check == "slot" and (was in cells or any(was in x or now in x for x in dates) or pair in turned and not re.search(r"\d", was)):
                done.add((pair, "ilişki"))
                continue
            done.add((pair, "ilişki"))
            add("SD-18", "warning", "Değerler yer değiştirdi: %s." % shown, r["old"])
        elif check == "number":
            if not moved_keys & set(r["item"]) and not number_keys(was) & number_keys(now) \
                    and was not in cells and not named & {was, now}:
                add("SD-01", "warning", "Sayı metindeki başka bir sayıyla değişti: %s.%s" % (shown, place), r["new"])
        elif check in anlam_tr.TAGS:
            if (pair, r["item"]) not in done and r["item"] not in moved_keys:
                if (pair, check, r["label"]) in done:  # 5 ± 2: two numbers, one edit
                    continue
                done.update(((pair, r["item"]), (pair, check, r["label"]), (pair, check)))
                add("SD-17", "warning", "Sayının anlamı değişti (%s): %s." % (check, shown), r["old"] or r["new"])
        else:
            family = "kip" if check in anlam_tr.MODAL else "ilişki" if check in anlam_tr.RELATION else check
            if (pair, family) in done or (pair, _SAME_EDIT.get(check)) in done or _reported(r, family, seen):
                continue
            if check == "kapsam" and any(x and re.search(re.escape(x) + r"\S*\s+" + re.escape(was), tu.tr_lower(pair))
                                         for x in named):  # "pazartesi hariç" went as one phrase
                continue
            if check == "kaynak" and any(x and was.startswith(x) for x in named):  # so did "Kemal'e göre"
                continue
            done.add((pair, family))
            if check in ("yön", "hız"):
                add("SD-15", "warning", "Yön değişti: %s.%s" % (shown, place))
            elif check in anlam_tr.PER and _numbers(tu.tr_lower(pair)):
                add("SD-17", "warning", "Sayının anlamı değişti (%s): %s.%s" % (check, shown, place), r["old"] or r["new"])
            else:
                add("SD-19", "warning", "Anlam sözcüğü değişti (%s): %s.%s" % (check, shown, place), r["old"] or r["new"])


def _front_changes(old, new):
    """[(key, old value, new value)] of the front matter; a longer value (a title) is prose."""
    a, b = (dict(re.findall(r"(?m)^([\w-]+):[ \t]*(\S.*?)[ \t]*$", m.group() if m else ""))
            for m in (_FRONT.match(old), _FRONT.match(new)))
    return [(k, a[k], b[k]) for k in a if k in b and a[k] != b[k] and len(a[k].split()) <= 3]


_THAN = re.compile(r"(\w+?)['’]?(?:[dt][ae]n|y?[ae] göre)\s+(?:daha\s+)?$")


def _reported(r, family, seen):
    """True when an older check already reports the edit behind this group result."""
    old, new = r["old_text"], r["new_text"]
    lo, ln = tu.tr_lower(old), tu.tr_lower(new)
    if r["check"] not in _NO_NEG and _neg_count(old, lo) != _neg_count(new, ln):  # reported as SD-07, or the negation compensates
        return True
    if r["check"] == "sIz eki" and any(w in lo or w in ln for w in seen["SD-16"]):
        return True
    if family in ("yön", "ilişki") and "SD-15" in seen:
        return True
    if r["check"] in ("yön", "hız"):  # "A, B'den ucuz" -> "B, A'dan pahalı": the two sides traded places with the word
        a, b = (_THAN.search(x[:x.find(w)]) for x, w in ((lo, tu.tr_lower(r["old"])), (ln, tu.tr_lower(r["new"]))))
        return bool(a and b and a.group(1)[:3] != b.group(1)[:3])
    if family == "kip" and "SD-08" in seen:
        return any(not _modal_same(_modal_count(n, p)(old, lo), _modal_count(n, p)(new, ln)) for n, p in MODALITY.items())
    return family == "neden" and "SD-11" in seen


MESSAGES = {
    "kod": ("SD-04", "Yeni kod parçası"),
    "url": ("SD-03", "Yeni URL veya e-posta"),
    "dosya": ("SD-03", "Yeni dosya adı, alan adı veya hesap"),
    "tarih": ("SD-02", "Yeni tarih"),
    "sayı": ("SD-01", "Yeni sayı"),
    "ad": ("SD-05", "Yeni özel ad"),
}


_WEEKDAY = r"(?:pazartesi|salı|çarşamba|perşembe|cumartesi|cuma|pazar)"
# a day whose month was said before: 3 Mart'ta açılır, 15'inde kapanır; 7 Pazar; 3 Mart, 10, 17
_LOOSE_DAY = re.compile(r"(?<![\d.,%%/])(?<!yüzde )(?<!%s )(\d{1,2})['’]|(?<![\d.,%%/])(\d{1,2})\s+%s" % (" )(?<!".join(MONTHS), _WEEKDAY))
_MORE_DAYS = re.compile(r"(?:['’][%s]+)?(?:\s*\([^()\n]{0,40}\))?(?:\s*(?:,|-|–|ve|veya|ile)\s*\d{1,2}(?=\s*(?:[,;)(–-]|\.?(?:\s|$)(?!\s*\w)|\.\s|(?:ve|veya|ile)\s|(?:tarih|gün)))(?:\s*\([^()\n]{0,40}\))?)*" % L)
_NEAR = 160  # characters read on each side of a month: a list of its days fits
_MONTH_OR_AY = re.compile(r"(%s)|(?<!\w)ay" % "|".join(MONTHS))
_DAYS_BEFORE = re.compile(r"(?:(?<!\d)\d{1,2}(?!\d)(?:['’]\w+)?\s*(?:(?:[-–,/]|ve|veya|ya\s+da|ile|ila|hem|ya)\s*){0,2})*$")
_DAYS_AFTER = re.compile(r"[^\W\d]*(?:['’]n?[ıiuü]n)?(?:\s+ay\w*)?\s+(\d{1,2}(?!\d)(?:\s*(?:[-–,]|ve|ile|ila)\s*\d{1,2}(?!\d))*)")


class _Side(object):
    """One text's items, with lookups that tolerate suffixes and number formats."""

    def __init__(self, items, low):
        self.items = items
        self.low = low
        self.words = _word_set(low)
        self.digits = set(re.findall(r"\d+", low))
        self.standing = {w.rstrip(".@/-") for w in re.findall(r"(?<![\w.@/-])[\w.@/-]+", low)}  # words and file names
        self.dated = set()  # (month, True for a year)
        self.counts = {}  # what times() found
        self.near = self._near_months()
        self.words_n = _number_words(_without_idioms(low))
        self.numkeys = set(self.words_n)
        self.digit_keys = [_keys(raw) for raw in items["rakam"]]
        for raw in items["sayı"]:
            self.numkeys |= _keys(raw)
        for d in items["tarih"]:
            for part in re.findall(r"\d+", d):
                self.numkeys |= _keys(part)
        # an inflected number word (ikisi, üçü) says its number too; only for numbers in words
        self.word_keys = self.numkeys | set(v for w in self.words for k, v in NUMBER_WORDS.items()
                                            if k not in AMBIGUOUS_NUMBERS and w.startswith(k))

    def has(self, kind, key):
        if key in self.items[kind]:
            return True
        if kind == "ad":  # Iphone -> iPhone: its capital I lowers to ı, the other to i
            return _present_name(key, self.words) or "ı" in key + self.low and _present_name(
                key.replace("ı", "i"), {w.replace("ı", "i") for w in self.words})
        if kind == "dosya":  # the same name may stand in code, in a link or without www.
            name = re.sub(r"^www\.", "", tu.tr_lower(key))
            return name in self.low and re.search(r"(?<![\w.-])(?:www\.)?" + re.escape(name) + r"(?![\w-]|\.\w)", self.low) is not None
        if kind == "sayı":
            return bool(_keys(key) & self.numkeys)
        if kind == "tarih":  # sayı parçası tam olmalı: "4", "2024" içinde sayılmaz
            return not self._other_date(key) and all(
                p in (self.digits if p.isdigit() else self.low) for p in key.split())
        if kind == "kod":
            return tu.tr_lower(key) in self.low
        return False

    def _near_months(self):
        """{month: the days and years that stand by it}; None is for "ayın 5'i", which can be any month."""
        near = collections.defaultdict(set)
        for m in _MONTH_OR_AY.finditer(self.low):
            month = m.group(1)
            before, after = self.low[max(0, m.start() - _NEAR):m.start()], self.low[m.end():m.end() + _NEAR]
            if month:
                near[month].update(re.findall(r"\d+", _DAYS_BEFORE.search(before).group()))
                near[month].update(re.findall(r"(?<!\d)(\d{4})\D{0,20}$", before) + re.findall(r"^\D{0,30}(\d{4})(?!\d)", after))
            days = _DAYS_AFTER.match(after)
            if days:
                near[month].update(re.findall(r"\d+", days.group(1)))
            near[None].update(re.findall(r"\d+", _MORE_DAYS.match(after).group()))
        near[None].update(n for pair in _LOOSE_DAY.findall(self.low) for n in pair if n)
        for d in self.items["tarih"]:
            for month in set(d.split()) & set(MONTHS):
                self.dated.update((month, len(n) == 4) for n in re.findall(r"\d+", d))
        return near

    def _other_date(self, key):
        """True when the text has the month of key with another day or year, never with the one of
        key: 3 Mart, 20 Nisan -> 20 Mart, 3 Nisan has the same parts and other dates."""
        parts = key.split()
        month = next((p for p in parts if p in MONTHS), None)
        return month is not None and any(
            p != month and p not in self.near[month] | self.near[None] and (month, len(p) == 4) in self.dated for p in parts)

    def times(self, key):
        """(numbers in digits, all numbers) that can read as key: "dört gözle" and "4" are
        both 4, so a 4 written into a text that already says "dört" is still a new number."""
        keys = _keys(key)
        if key not in self.counts:
            d = sum(1 for k in self.digit_keys if k & keys)
            self.counts[key] = d, d + sum(self.words_n[k] for k in keys)
        return self.counts[key]


def _more(side, other, key):
    """True when side says key in digits more often than other, and says it more often in all."""
    (d1, t1), (d2, t2) = side.times(key), other.times(key)
    return d1 > d2 and t1 > t2


# a scale said once for a range: 10-20 bin, beş ila on bin
_SMALL_NUM = r"(?:\d{1,3}(?:,\d+)?|(?:(?:%s)\s+)?(?:%s))" % (
    "|".join(w for w, v in NUMBER_WORDS.items() if v[1:] == "0"), "|".join(w for w, v in NUMBER_WORDS.items() if len(v) < 4))
_SHARED = re.compile(r"(?<![\w.,/%%-])(?<!yüzde )(%s)(\s*[-–]\s*|\s+(?:ila|ile|veya|ya\s+da)\s+)(%s)\s+(bin|milyon|milyar|trilyon)(?![%s])"
                     % (_SMALL_NUM, _SMALL_NUM, L), re.I)
# "2 500 mg" may be two of 500 mg: a plain space joins only before 000 or money
_SPACED = re.compile(r"(?<![\w.,])\d{1,3}(?:(?:[ \u00a0\u202f]\d{3})*[ \u00a0\u202f]000(?:[ \u00a0\u202f]\d{3})*|(?:[\u00a0\u202f]\d{3})+"
                     r"|(?: \d{3})+(?=\s?(?:tl|lira|₺|\$|€|dolar|euro|avro)(?!['’]?l[ıi]k)))(?![\w.,]*\d)", re.I)
# before a unit a last zero says nothing (2,50 kg); elsewhere it may be a version or a section
_LAST_ZERO = re.compile(r"(?<![\w.,])(\d+,\d)0(?=\s?(?:kg|kilo|gr?|gram|mg|ml|lt?|litre|km|m|metre|cm|mm|ton|tl|lira|dolar|euro|₺|\$|€)(?![%s]))" % L, re.I)
_DAY_OR_DAY = re.compile(r"(?<=\d)/(?=\d{1,2}\s+(?:%s))" % "|".join(MONTHS), re.I)  # 2/6 Haziran is no fraction
# code in any fence or span, links and quotations stay as typed; 5" is an inch mark
_CODE = (r"^(?P<lead>[ \t>]*)(?P<fence>`{3,}(?!`)|~{3,}(?!~))[^\n]*\n.*?(?:^(?P=lead)(?P=fence)[^\n]*$|\Z)"
         r"|(?<!`)(?P<tick>`+)(?!`)[^\n]*?(?<!`)(?P=tick)(?!`)|(?:(?:https?|ftp)://|(?<!\w)www\.)\S+")
_KEPT = re.compile(_CODE + r"|(?<!\d)\"[^\"\n]{2,400}\"|“[^”\n]{2,400}”|«[^»\n]{2,400}»", re.S | re.M)
_KEPT_CODE = re.compile(_CODE, re.S | re.M)
_NUMBER = re.compile(r"(?<![\w.,])\d[\w.,]*")


def _small_value(num):
    if num[0].isdigit():
        return float(num.replace(",", "."))
    return sum(float(v) for w in tu.tr_lower(num).replace("ı", "i").split()
               for k, v in NUMBER_WORDS.items() if k.replace("ı", "i") == w)


def _plain_numbers(text, other, kept=_KEPT):
    """text with its numbers written the way other has them, where other shows that they are the same:
    "10-20 bin" as "10 bin-20 bin" when other has 10.000, and "10 000" as "10.000". "2,50 kg" is
    "2,5 kg" on both sides. Code, links and quotations stay."""
    glued = {re.sub(r"\D", "", n): n for n in (m.group().rstrip(".,") for m in _NUMBER.finditer(other))
             if re.fullmatch(r"\d+(?:[.,]\d{3})*", n)}
    sides = []

    def share(m):
        a, joint, b, scale = m.groups()
        x = _small_value(a)
        if not sides:
            sides.extend(_Side(extract(t), tu.tr_lower(t)) for t in (text, other))
        mine, theirs = sides
        # "Sürüm 3 ile 10 bin kullanıcı" is no range; nor is it when other says the bare 3 as often
        if joint.strip().lower() == "ile" and not re.match(r"[^.;\n]*?\saras", m.string[m.end():m.end() + 60]):
            return m.group()
        if (x >= _small_value(b) or str(round(x * SCALES[tu.tr_lower(scale).replace("ı", "i")])) not in theirs.numkeys
                or theirs.times("%g" % x)[1] >= mine.times("%g" % x)[1]):
            return m.group()
        return "%s %s%s%s %s" % (a, scale, joint, b, scale)

    def join(m):
        return glued.get(re.sub(r"\s", "", m.group()), m.group())

    def plain(part):
        return _DAY_OR_DAY.sub(" / ", _LAST_ZERO.sub(r"\1", _SPACED.sub(join, _SHARED.sub(share, part))))

    out, end = [], 0
    for m in kept.finditer(text):
        out += [plain(text[end:m.start()]), m.group()]
        end = m.end()
    return "".join(out) + plain(text[end:])


_LONG_WORD = re.compile(r"(?<!\w)\w{%d,}" % tu.LONG_RUN)


def compare(old, new):
    """Return {"findings": [...], "errors": n, "warnings": n}."""
    old, new = tu.nfc(old).replace("\r\n", "\n"), tu.nfc(new).replace("\r\n", "\n")
    # a run of LONG_RUN word characters or more is junk, and the extract regexes cost its square: blank it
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
    a, b = extract(old), extract(new)
    low_old, low_new = tu.tr_lower(old), tu.tr_lower(new)
    findings = []

    def add(fid, level, message, item=None):
        f = {"id": fid, "level": level, "message": message}
        if item is not None:
            f["item"] = item
        findings.append(f)

    for w in sorted(long_words):
        add("SD-04", "error", "%s: %s…" % (MESSAGES["kod"][1], w[:40]), w)
    for key, was, now in _front_changes(old, new):
        add("SD-04", "warning", "Üst bilgi (front matter) değeri değişti (%s): %s → %s" % (key, was, now), now)
    side_old = _Side(a, low_old)
    side_new = _Side(b, low_new)
    stems = {tu.tr_lower(shown.rpartition(".")[0]) for key, shown in a["dosya"].items() if not side_new.has("dosya", key)}
    for kind in ("kod", "url", "dosya", "tarih", "sayı", "ad"):
        fid, msg = MESSAGES[kind]
        added = [shown for key, shown in b[kind].items() if not side_old.has(kind, key)
                 or kind == "sayı" and _more(side_new, side_old, key) and not side_old.times(key)[0]]
        if kind == "sayı":
            # the old text has this value in digits too: a repeat may restate it, so only warn
            for key, shown in b[kind].items():
                if side_old.has(kind, key) and side_old.times(key)[0] and _more(side_new, side_old, key):
                    add(fid, "warning", "Sayı eski metinden daha sık geçiyor: %s (%d → %d)."
                        % (shown, side_old.times(key)[0], side_new.times(key)[0]), shown)
        if kind == "kod":
            for key, shown in b[kind].items():
                if key not in old and side_old.has(kind, key):
                    add(fid, "warning", "Kod parçasının büyük/küçük harfi değişti: %s" % shown, shown)
        if kind == "ad":
            added = _name_runs(added, new, low_old)
        for shown in added:
            # "README" -> "README.md": the name was there, only its ending is new (acme.com -> acme.net is another)
            stem = tu.tr_lower(shown.rpartition(".")[0])
            known = kind == "dosya" and stem and stem in side_old.standing and stem not in stems
            add(fid, "warning" if known else "error", "%s: %s" % (msg, shown), shown)
        removed = [shown for key, shown in a[kind].items() if not side_new.has(kind, key)
                   or kind == "sayı" and _more(side_old, side_new, key)]
        if kind == "ad":
            removed = _name_runs(removed, old, low_new)
        for shown in removed:
            add("SD-06", "warning", "Çıkarılan öğe (%s): %s" % (kind, shown), shown)
    for key, shown in b["parantez"].items():
        if key not in b["ad"] and not side_old.has("ad", key):
            add("SD-05", "warning", "%s: %s" % (MESSAGES["ad"][1], shown), shown)
    for was, now in _similar_names(a, b, side_old, side_new):
        add("SD-05", "warning", "Benzer ama başka bir ad: %s → %s" % (was, now) if was else
            "%s: %s" % (MESSAGES["ad"][1], now), now)
    runs_old, runs_new = _number_runs(_without_idioms(low_old)), _number_runs(_without_idioms(low_new))
    for val, shown in runs_new.items():
        if val not in side_old.word_keys:
            # "30 dakika" -> "yarım saat": such a word is weak evidence, so only warn
            weak = AMBIGUOUS_NUMBERS.issuperset(shown.split()) and not re.search(r"yüzde\s+" + shown, low_new)
            add("SD-01", "warning" if weak else "error", "%s: %s" % (MESSAGES["sayı"][1], shown), shown)
    for val, shown in runs_old.items():
        if val not in side_new.numkeys:
            add("SD-06", "warning", "Çıkarılan öğe (sayı): %s" % shown, shown)
    days_old, days_new = set(_DAY.findall(low_old)), set(_DAY.findall(low_new))
    days_old |= {m for m in _MONTH.findall(old) if m not in low_new}
    days_new |= {m for m in _MONTH.findall(new) if m not in low_old}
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
        if cn < co or cn and not co and word not in _CLAIM_VERBS and not (word == "ücretsiz" and _NO_FEE.search(low_old)):
            add("SD-16", "warning", "İddia sözcüğü %s (%s): %d → %d." % (
                "eklendi" if cn > co else "çıkarıldı", word, co, cn), word)
    _meaning(old, new, low_old, low_new, findings, add)
    for fid, msg in _overcorrection(old, new):
        add(fid, "warning", msg)
    errors = sum(1 for f in findings if f["level"] == "error")
    return {"findings": findings, "errors": errors, "warnings": len(findings) - errors}
