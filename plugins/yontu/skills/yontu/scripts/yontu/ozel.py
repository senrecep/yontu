"""Rules that need code rather than a single regex (rule kind "builtin").

Each function takes (rule, ctx) and yields dicts with start, end and optional
message, suggestion and fix keys.
"""
import math
import re

from . import textutil as tu

# Words whose final l/t/k takes front-vowel suffixes (saate, Kemal'e).
FRONT_EXCEPTIONS = {
    "saat", "hal", "kalp", "rol", "gol", "alkol", "petrol", "sembol", "kontrol",
    "protokol", "meşgul", "mahsul", "usul", "hayal", "ihtimal", "kabul", "dikkat",
    "hakikat", "idrak", "emlak", "helak", "istiklal", "ilmühaber", "seyahat",
    "kemal", "celal", "bilal", "hilal", "meral", "cemal", "nihal", "resul", "rasul",
    "iclal", "ikbal", "sual", "kavil", "infilak", "istikbal", "harf",
    "normal", "ideal", "final", "global", "total", "lokal", "moral", "sosyal",
    "orijinal", "terminal", "festival", "metal",
    "dijital", "kristal", "meçhul", "makul", "mesul", "ihmal", "ithal", "işgal", "intikal",
    "meal", "istimlak", "kanaat", "cemaat", "ziraat", "itaat", "misal", "liberal", "general",
    "radikal", "vokal",
}

# Common English loanwords read by pronunciation, not spelling (server da, online mı).
FOREIGN_WORDS = {
    "server", "online", "offline", "feature", "update", "release", "deploy", "cache", "file",
    "page", "store", "design", "software", "hardware", "frontend", "backend", "framework",
    "pipeline", "update", "merge", "rebase", "commit", "push", "build", "debug", "docker",
    "browser", "router", "cluster", "container", "service", "base", "game", "mode", "site",
    "user", "manager", "provider", "worker", "folder", "token", "prompt", "query",
}

LETTER_READING = {
    "A": "a", "B": "be", "C": "ce", "Ç": "çe", "D": "de", "E": "e", "F": "fe",
    "G": "ge", "Ğ": "ge", "H": "he", "I": "ı", "İ": "i", "J": "je", "K": "ke",
    "L": "le", "M": "me", "N": "ne", "O": "o", "Ö": "ö", "P": "pe", "R": "re",
    "S": "se", "Ş": "şe", "T": "te", "U": "u", "Ü": "ü", "V": "ve", "Y": "ye", "Z": "ze",
}

ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def _int_tail(digits):
    """int() of a digit run, keeping only its last 12 digits (all the reading below looks at):
    int() of thousands of digits raises ValueError on Python 3.11+."""
    digits = digits.lstrip("0") or "0"
    return int("1" + digits[-12:]) if len(digits) > 12 else int(digits)


def number_last_word(numtext):
    """Last word of the Turkish reading of a number written with digits."""
    s = numtext.strip()
    if re.match(r"^\d{1,3}(?:\.\d{3})+$", s):
        n = _int_tail(s.replace(".", ""))
    else:
        parts = re.split(r"[.,:]", s)
        part = parts[-1]
        if len(parts) == 2 and re.match(r"^\d{1,2}[.:]00$", s) and int(parts[0]) <= 24:
            part = parts[-2]  # 09.00, 13:00 are read as the hour
        elif len(parts) > 1 and part.isdigit() and not part.strip("0"):
            return "sıfır"  # 1.0, 2,0: "bir nokta sıfır"
        if not part.isdigit():
            return None
        n = _int_tail(part)
    if n == 0:
        return "sıfır"
    for scale, word in ((10 ** 9, "milyar"), (10 ** 6, "milyon"), (10 ** 3, "bin")):
        if n % scale == 0:
            return word
    r = n % 1000
    if r % 100 == 0:
        return "yüz"
    if r % 10 == 0:
        return TENS[(r % 100) // 10]
    return ONES[r % 10]


def base_info(word, front_override=False):
    low = tu.tr_lower(word)
    lv = tu.last_vowel(low)
    if not lv:
        return None
    back = lv in tu.BACK_VOWELS

    if front_override or low in FRONT_EXCEPTIONS:
        back = False
    return {
        "back": back,
        "round": lv in tu.ROUND_VOWELS,
        "vowel_end": low[-1] in tu.VOWELS,
        "voiceless": low[-1] in tu.VOICELESS,
    }


def _v2(info):
    return "a" if info["back"] else "e"


def _v4(info):
    if info["back"]:
        return "u" if info["round"] else "ı"
    return "ü" if info["round"] else "i"


def expected_suffix(info, suffix):
    """Return the correct form of the first suffix morpheme, or None if unknown."""
    s = suffix
    m = re.match(r"^([dt])([ae])(n?)(.*)$", s)
    if m:
        c = "t" if info["voiceless"] else "d"
        return c + _v2(info) + m.group(3) + m.group(4), m.group(1) != c
    m = re.match(r"^([dt])([ıiuü])r(lar|ler)?$", s)
    if m:
        c = "t" if info["voiceless"] else "d"
        return c + _v4(info) + "r" + (m.group(3) or ""), m.group(1) != c
    m = re.match(r"^(y?)([ae])$", s)
    if m:
        y = "y" if info["vowel_end"] else ""
        return y + _v2(info), m.group(1) != y
    m = re.match(r"^(y?)([ıiuü])$", s)
    if m:
        y = "y" if info["vowel_end"] else ""
        return y + _v4(info), m.group(1) != y
    m = re.match(r"^(n?)([ıiuü])n$", s)
    if m:
        n = "n" if info["vowel_end"] else ""
        return n + _v4(info) + "n", m.group(1) != n
    m = re.match(r"^(n?)([ıiuü]?)nc([ıiuü])$", s)
    if m:
        if info["vowel_end"]:
            return "nc" + _v4(info), m.group(2) != ""
        return _v4(info) + "nc" + _v4(info), m.group(2) == ""
    m = re.match(r"^l([ae])r(.*)$", s)
    if m:
        return "l" + _v2(info) + "r" + m.group(2), False
    m = re.match(r"^(y?)l([ae])$", s)  # (y)lA
    if m:
        y = "y" if info["vowel_end"] else ""
        return y + "l" + _v2(info), m.group(1) != y
    m = re.match(r"^l([ıiuü])(k?)$", s)
    if m:
        return "l" + _v4(info) + m.group(2), False
    return None


_NUM_SUFFIX = re.compile(r"(?<![\w.,$€£₺¥~])(\d+(?:[.,:]\d+)*)(['’])([" + tu.LOWER + r"]+)")
_ACRO_SUFFIX = re.compile(r"(?<![\w])([" + tu.UPPER + r"]{2,6})(['’])([" + tu.LOWER + r"]+)")
_NAME_SUFFIX = re.compile(r"(?<![\w'’])([" + tu.UPPER + r"][" + tu.LOWER + r"]+)(['’])([" + tu.LOWER + r"]+)")


# Spellings Turkish does not use, so the name is likely read the foreign way. Final
# clusters such as sk, mp, nd and double consonants do not end Turkish words (Musk'ın).
_FOREIGN = re.compile(r"[wqx]|th|[cs]h|gh|ph|ck|oo|ee|ou|ea|au|eu|y$|([bcdfgkpt])\1le$|[gkpbt]le$"
                      r"|(?:sk|sp|mp|mb|nk|ng|nd|ld|lk|rd|rn)$|([bcdfgklmnprstvz])\2$")
_HARD = set(tu.VOICELESS)
# French names whose spelled final consonant is silent (Renault "reno", Bordeaux "bordo"):
# the suffix follows the spoken vowel, so KS-07 cannot judge it from the spelling.
_SILENT_END = re.compile(r"(?:ault|eaux?|aux|oux|oix|ois|ais|ot)$")
_SILENT_NAMES = {"dumas", "degas", "camus", "debussy"}


# English letter names: LLM'in (el-el-em), JS'te (cey-es), AI'ın (ey-ay).
ENGLISH_LETTER = {
    "A": "ey", "B": "bi", "C": "si", "D": "di", "E": "i", "F": "ef", "G": "ci", "H": "eyç",
    "I": "ay", "J": "cey", "K": "key", "L": "el", "M": "em", "N": "en", "O": "o", "P": "pi",
    "Q": "kyu", "R": "ar", "S": "es", "T": "ti", "U": "yu", "V": "vi", "W": "dabılyu",
    "X": "eks", "Y": "vay", "Z": "zi",
}
_SAYABLE = re.compile(r"^(?:[^AEIİOÖUÜ]?[AEIİOÖUÜ])+[^AEIİOÖUÜ]?$")
# acronyms said with English letter names in Turkish tech prose
ENGLISH_READ = set("""
AI API AWS CI CD CLI CLR CPU CSS DNS FBI GCP GPU HTML HTTP HTTPS IBM ID IDE IP JS JSON LLM ML NPM OS PDF
PHP PR QA SDK SQL SSH SSL TFS TS UI URL UX VM VPN XML XNA YAML
""".split())
# acronyms with vowels that are still spelled with Turkish letter names (AB "a-be")
TURKISH_SPELLED = {"AB", "AK", "AA", "AŞ", "ABB", "AVM", "AKM", "AYM", "AÖF", "İBB", "AİHM", "AİHS"}


def _other_reading(base, suf):
    """True when the suffix fits another common reading of the acronym: the English
    letter name for acronyms said the English way (LLM'in, JS'te) or the acronym read
    as a word (MEB'e, API'nin, KAY'a)."""
    readings = []
    if base in ENGLISH_READ and base[-1] in ENGLISH_LETTER:
        readings.append(ENGLISH_LETTER[base[-1]])
    if len(base) >= 2 and base not in TURKISH_SPELLED and _SAYABLE.match(base):
        low = tu.tr_lower(base)
        readings.append(low)
        if "ı" in low:
            readings.append(low.replace("ı", "i"))  # API read as "api"
    for reading in readings:
        info = base_info(reading)
        exp = expected_suffix(info, suf) if info else None
        if exp and exp[0] == suf:
            return True
    return False


_BACK_TO_FRONT = {"a": "e", "ı": "i", "o": "ö", "u": "ü"}
# spellings Turkish does not use, in a name without Turkish letters: its spoken vowels are unknown
_FOREIGN_SPELLING = re.compile(
    r"^[a-z]*(?:[wxq]|th|[sp]h|ck|oo|ee|ea|eo|ou|ie|ue|ui|tion|(?:ure|ote|age|obe|ome|one|ose|ype|ule)$"
    r"|(?:tt|gg|nn|pp|bb|dd)ers?$|..[aeiou][a-z]*(?<!sp)ors?$)[a-z]*$|^mac$")
# Azure, Flutter, Monitor; not Emine, Hande, Lale, Berker, Muzaffer, Trabzonspor


# English words often written with a Turkish suffix in tech prose
ENGLISH_WORDS = set("""
adapter browser builder case code commit compiler container controller customer database docker
engine formatter handler helper humanizer linter node parser player provider release
router server solver template type unicode update wrapper
""".split())


# English words whose spelling misleads the suffix: pay-playn, rod-mep, steyk-hol-dır
ENGLISH_SAID = {"pipeline": "payplayn", "roadmap": "rodmep", "stakeholder": "steykholdır",
                "scope": "skop", "issue": "işu", "bug": "bag"}


def _english_evidence(base, raw):
    """Positive sign that a name is an English word: a known one, CamelCase, a spelling
    Turkish does not use (ei, four consonants in a row: Bernstein, Firstprivate), or the
    same word shown as code elsewhere in the text."""
    low = tu.tr_lower(base)
    if low in ENGLISH_WORDS or low in ENGLISH_SAID or re.search("[a-z][A-Z]", base):
        return True
    if re.search("ei|[bcdfghjklmnpqrstvwxyz]{4}", low):
        return True
    return bool(re.search(r"`[^`\n]*\b" + re.escape(base) + r"\b[^`\n]*`", raw, re.I))


def _english_name_reading(low, suf):
    """True when the suffix fits how an English word is said: -er/-or as "ır"
    (Linter'a, Humanizer'ın), a silent final e (Unicode'u, Case'e), ei as "ay"
    (Bernstein'ın) or a listed pronunciation (Pipeline'da, Roadmap'te). The caller checks
    first that the word is English. A d/t difference alone is KS-07's job."""
    if low in ENGLISH_SAID:
        exp = expected_suffix(base_info(ENGLISH_SAID[low]), suf)
        return bool(exp and exp[0] == suf)
    if len(low) < 6 and not low.endswith("e") or re.search("[çğıöşü]", low):
        return False
    readings = []
    if len(low) >= 6 and re.search(r"[^aeıioöuü](?:er|or)$", low):
        readings.append(low[:-2] + "ır")
    if len(low) >= 4 and re.search(r"[aeıioöuü][cdkmnprstvz]e$", low):
        stem = low[:-1]
        readings.append(stem)
        vs = [i for i, c in enumerate(stem) if c in _BACK_TO_FRONT]
        if vs:
            readings.append(stem[:vs[-1]] + _BACK_TO_FRONT[stem[vs[-1]]] + stem[vs[-1] + 1:])
    if "ei" in low:
        readings.append(low.replace("ei", "ay"))
    for reading in readings:
        info = base_info(reading)
        exp = expected_suffix(info, suf) if info else None
        if exp and (exp[0] == suf or exp[0][1:] == suf[1:] and exp[0][0] + suf[0] in ("dt", "td")):
            return True
    return False


def apostrophe_suffix(rule, ctx):
    """Check the suffix after an apostrophe against its base (number, acronym, name)."""
    target = rule.get("target")
    params_word = {k.upper(): v for k, v in (rule.get("word_acronyms") or {}).items()}
    skip = set(rule.get("skip_acronyms") or [])
    pat = {"number": _NUM_SUFFIX, "acronym": _ACRO_SUFFIX, "name": _NAME_SUFFIX}[target]
    for m in pat.finditer(ctx.text):
        base, apo, suf = m.group(1), m.group(2), m.group(3)
        if ctx.masked_near(m.start(), m.end()):
            continue
        if target == "number":
            if base.count(".") >= 2 or re.search(r"[$€£₺¥]\s?$", ctx.text[max(0, m.start() - 2):m.start()]):
                continue  # version 4.17.0, currency $4
            reading = number_last_word(base)
            info = base_info(reading) if reading else None
        elif target == "acronym":
            if base in skip:
                continue
            reading = params_word.get(base)
            if reading is None:
                if rule.get("mode") == "word":
                    continue
                if len(base) >= 4 and (re.search("[AEIİOÖUÜ]", base[1:-1]) or re.search(
                        "(?:[BCDFGKPT][RL]|[CPST]H)Y[^AEIOUY]", base) and not re.search("[ÇĞİÖŞÜ]", base)):
                    continue  # probably read as a word (TÜSİAD, ASELSAN; BCRYPT: Latin y as a vowel)
                last = base[-1]
                if last in "KH" and rule.get("mode") != "kh":
                    continue
                if last not in "KH" and rule.get("mode") == "kh":
                    continue
                reading = LETTER_READING.get(last)
            elif rule.get("mode") != "word":
                continue
            info = base_info(reading) if reading else None
        else:
            low = tu.tr_lower(base)
            if rule.get("check") == "consonant":
                # voicing follows the spelled final consonant (Facebook'ta, Linux'ta);
                # c is read differently across languages, so it is skipped (Mac).
                if suf[0] not in "dt" or low[-1] == "c" or low.endswith("es"):
                    continue
                if _SILENT_END.search(low) or low in _SILENT_NAMES:
                    continue
                want = "t" if (low[-1] in _HARD or low.endswith("ck")) else "d"
                if low[-1] in tu.VOWELS:
                    continue  # silent final e (Claude) hides the spoken consonant
                if suf[0] != want:
                    sugg = base + apo + want + suf[1:]
                    if tu.tr_lower(suf) in ("de", "da"):
                        # Mehmet'da: Mehmet'te, or the conjunction Mehmet de; the vowel follows the name
                        # a foreign spelling (Jack, Facebook) is not read by its letters: keep the written vowel
                        conj = tu.tr_lower(suf) if _FOREIGN.search(low) else (
                            "de" if tu.last_vowel(base) in "eiöü" else "da")
                        conj = conj.upper() if suf.isupper() else conj
                        sugg = "%s%s%s%s ya da bağlaçsa ayrı: %s %s" % (base, apo, want, conj[1:], base, conj)
                    yield {"start": m.start(), "end": m.end(), "suggestion": sugg, "fix": None}
                continue
            if _FOREIGN.search(low):
                continue
            info = base_info(base)
        if not info:
            continue
        exp = expected_suffix(info, suf)
        if not exp:
            continue
        good, consonant_diff = exp
        if good == suf:
            continue
        if target == "acronym" and rule.get("mode") == "letter" and _other_reading(base, suf):
            continue
        if target == "name" and _english_evidence(base, ctx.raw) and _english_name_reading(
                tu.tr_lower(base), suf):
            continue
        if target == "name" and rule.get("check") == "vowel" and _FOREIGN_SPELLING.search(tu.tr_lower(base)):
            continue  # Azure, Flutter, George, Tellier: the vowel follows a reading the spelling hides
        if target == "name" and suf[0] in "dt" and good[0] in "dt" and good[0] != suf[0]:
            continue  # voicing is KS-07's job
        yield {"start": m.start(), "end": m.end(),
               "suggestion": base + apo + good,
               "fix": (base + apo + good) if rule.get("fixable") else None}


def title_case_small(rule, ctx):
    small = set(rule.get("small_words"))
    pos = 0
    for line in ctx.text.split("\n"):
        ws = list(re.finditer(r"[" + tu.LETTERS + r"]+", line))
        letters = "".join(w.group() for w in ws)
        stripped = line.strip()
        heading = stripped.startswith("#") or (
            stripped and stripped[-1] not in ".,;:!?…" and len(ws) <= 12)
        if heading and len(ws) >= 3 and letters != tu.tr_upper(letters):
            rest = ws[1:]
            caps = [w for w in rest if tu.is_upper_initial(w.group())]
            if len(caps) >= 0.6 * len(rest):
                for w in rest:
                    if w.group() in small:
                        st = pos + w.start()
                        yield {"start": st, "end": st + len(w.group()),
                               "suggestion": tu.tr_lower(w.group()),
                               "fix": tu.tr_lower(w.group())}
        pos += len(line) + 1


_PARTICLE = re.compile(r"(?<![" + tu.LETTERS + r"0-9'’-])([" + tu.LETTERS + r"]+) (de|da|mı|mi|mu|mü)(?![" + tu.LETTERS + r"0-9'’])")


_PRONOUNS = {"o", "bu", "şu", "ben", "sen", "biz", "siz", "onlar", "bunlar", "şunlar"}


def _sentence_initial(text, pos):
    j = pos - 1
    while j >= 0 and text[j] in " \t\"'“(*_-#|>":
        j -= 1
    return j < 0 or text[j] in ".!?…:\n"


def _ascii_i(word, low):
    """True for a word whose final i run follows a back vowel (dosyasi, yarisi) in a text
    typed without Turkish letters: there ı may have been typed as i."""
    if re.search("[çğıöşüâîû]", low):
        return False
    vs = "".join(c for c in word if c in tu.VOWELS)
    head = vs.rstrip("i")
    return head != vs and head[-1:] in ("a", "o", "u")


def particle_harmony(rule, ctx):
    kind = rule.get("particle")
    skip = set(rule.get("skip_words") or [])
    for m in _PARTICLE.finditer(ctx.low):
        word, part = m.group(1), m.group(2)
        if (kind == "de") != (part in ("de", "da")):
            continue
        said = ENGLISH_SAID.get(word)
        if word in skip or len(word) < 2 or not said and (word in FOREIGN_WORDS or _FOREIGN.search(word)):
            continue
        orig = ctx.text[m.start(1):m.end(1)]
        if orig.isupper() or (tu.is_upper_initial(orig) and word not in _PRONOUNS
                              and not _sentence_initial(ctx.text, m.start(1))):
            continue
        if ctx.masked_near(m.start(), m.end()):
            continue
        info = base_info(said or word)
        if not info:
            continue
        good = ("d" + _v2(info)) if kind == "de" else ("m" + _v4(info))
        if good != part and not said and _ascii_i(word, ctx.low):
            continue  # dosyasi da: typed without Turkish letters, the final i may be ı
        if good != part and kind == "de" and not said and _english_evidence(orig, ctx.text) \
                and _english_name_reading(word, part):
            continue  # customer da: the English -er is said "ır"
        if good != part and kind == "de" and re.search(r"[bcçdgkpt]{2}$", word) \
                and word[-2:] not in ("kt", "pt") \
                and part == "d" + _v2(base_info(LETTER_READING[word[-1].upper()])):
            continue  # iabc de: no Turkish word ends in two stops, so it is spelled out ("ce")
        if good != part:
            yield {"start": m.start(2), "end": m.end(2), "suggestion": good}


def _sent_words(ctx, span):
    return tu.words(ctx.text[span[0]:span[1]])


def _prose_sentences(ctx, units=False):
    """(start, end, words) of running-text sentences. units=True keeps headings, labels and
    salutations, for rules that only need them in the denominator."""
    out, bare = [], []
    for s, e in ctx.sentences:
        line_start = ctx.text.rfind("\n", 0, s) + 1
        prefix = ctx.text[line_start:s + 4]
        if re.match(r"^\s*(?:#|[-*+•]\s|\d+[.)]\s|\|)", prefix):
            continue
        ws = _sent_words(ctx, (s, e))
        if not ws or _english_unit(ctx, s, ws):
            continue
        kind = None if units else _not_prose(ctx.text[s:e], ws)
        if not kind:
            out.append((s, e, len(ws)))
        elif kind == "bare":
            bare.append((s, e, len(ws)))
    # a text made only of short lines without end punctuation (a one-line note, a commit
    # subject) is its own prose, not a set of headings
    return out or bare


_LABEL = re.compile(r"^\s*[" + tu.UPPER + r"][" + tu.LETTERS + r"]*(?:\s+[" + tu.LETTERS + r"]+)?\s*:")


def _not_prose(body, ws):
    """Units that are not sentences of running text: a heading or salutation without
    end punctuation (Giriş, Sayın Müdürlüğe,), a short label line (Kimlik: `blog`.,
    Konu : Staj) and a list of ids joined with a middle dot."""
    body = body.strip()
    if _LABEL.match(body) and len(ws) <= 5:
        return "label"
    if body.count("·") >= 2:
        return "ids"
    if not re.search("[.!?…][\"”’)»]*$", body) and len(ws) <= 12 and "\n" not in body:
        return "bare"
    return None


def _english_unit(ctx, start, ws):
    """English for the stil and yogunluk measures. Uses the linter's sentence language
    (engine.lang_units) when lint() computed it: English and UNKNOWN sentences are
    skipped, Turkish and MIXED ones are kept. The word test only runs without it."""
    lang = getattr(ctx, "_lang", None)
    got = lang["by_start"].get(start) if lang else None
    if got is not None:
        return got in ("en", "unknown")
    return _english_sentence(ws)


def _english_sentence(ws):
    # an English sentence in a Turkish text (a quoted error message, a README line)
    n, tr, en = tu.share(" ".join(ws))
    return en >= 2 and en > 2 * tr


def _band(ctx, key):
    if ctx.prof.get(key) is not None:
        return ctx.prof.get(key)
    return ctx.reg.get(key)


def sentence_band(rule, ctx):
    band = _band(ctx, "sentence_words")
    sents = _prose_sentences(ctx)
    if not band or len(sents) < rule.get("min_sentences", 5) or ctx.nwords < 50:
        return
    avg = sum(n for _, _, n in sents) / float(len(sents))
    lo, hi = band
    if avg > hi * rule.get("tolerance", 1.15) or avg < lo / rule.get("tolerance", 1.15):
        yield {"start": sents[0][0], "end": min(sents[0][1], sents[0][0] + 60),
               "message": "Ortalama cümle %s kelime; bu tür için hedef %d-%d." % (("%.1f" % avg).replace(".", ","), lo, hi)}


def sentence_max(rule, ctx):
    limit = _band(ctx, "sentence_max")
    if not limit:
        return
    sents = _prose_sentences(ctx)
    long_ = [(s, e, n) for s, e, n in sents if n > limit]
    if len(long_) >= rule.get("min", 2):
        s, e, n = long_[0]
        yield {"start": s, "end": min(e, s + 60),
               "message": "%d cümle %d kelimeyi aşıyor (en uzunu %d)." % (
                   len(long_), limit, max(x[2] for x in long_))}


def readability(rule, ctx):
    band = _band(ctx, "atesman")
    if not band or ctx.nwords < rule.get("min_words", 100):
        return
    sents = _prose_sentences(ctx)
    if len(sents) < 3:
        return
    text = " ".join(ctx.text[s:e] for s, e, _ in sents)
    score = tu.atesman(text, [(0, 1)] * len(sents))
    if score is None:
        return
    lo, hi = band
    if score < lo - rule.get("margin", 10) or score > hi + rule.get("margin", 10):
        yield {"start": sents[0][0], "end": min(sents[0][1], sents[0][0] + 60),
               "message": "Ateşman okunabilirlik puanı %.0f; bu tür için bant %d-%d." % (score, lo, hi)}


def commit_title(rule, ctx):
    first = ctx.raw.split("\n", 1)[0]
    if not first.strip() or first.startswith("#"):
        return
    check = rule.get("check")
    n = len(first)
    if check == "length":
        lo, hi = rule.get("limits", [60, 72])
        if (rule.get("level") == "warning" and n > hi) or (rule.get("level") == "info" and lo < n <= hi):
            yield {"start": 0, "end": n, "message": "Commit başlığı %d karakter (sınır %d)." % (
                n, hi if n > hi else lo)}
    elif check == "format":
        if not re.match(r"^(?:feat|fix|docs|chore|refactor|test|perf|ci|build|style|revert)(?:\([^)]+\))?!?: \S", first) \
                and not first.startswith("Merge "):
            yield {"start": 0, "end": n}
    elif check == "period":
        if first.rstrip().endswith("."):
            yield {"start": n - 1, "end": n, "fix": None}


def word_count(rule, ctx):
    words = ctx.prof.get("words") or [None, None]
    lo = rule.get("min_words", words[0])
    hi = rule.get("max_words", words[1])
    n = ctx.nwords
    if (lo and 0 < n < lo) or (hi and n > hi):
        yield {"start": 0, "end": min(len(ctx.text), 40),
               "message": "%s (%d kelime)" % (rule.get("message", ""), n)}


def max_sentences(rule, ctx):
    limit = rule.get("max") or ctx.prof.get("max_sentences")
    if not limit:
        return
    if ctx.register == "ui":
        # each block of a UI file is its own string (a message, a toast)
        for ps, pe in ctx.paragraphs:
            inside = [x for x in ctx.sentences if ps <= x[0] < pe]
            if len(inside) > limit:
                s, e = inside[limit]
                yield {"start": s, "end": e,
                       "message": "%s (%d cümle)" % (rule.get("message", ""), len(inside))}
                return
        return
    if len(ctx.sentences) > limit:
        s, e = ctx.sentences[limit]
        yield {"start": s, "end": e, "message": "%s (%d cümle)" % (rule.get("message", ""), len(ctx.sentences))}


def line_words(rule, ctx):
    """Short-line registers (buttons, slide bullets): a line longer than max words."""
    limit = rule.get("max") or ctx.prof.get("line_words")
    if not limit:
        return
    pos = 0
    for line in ctx.text.split("\n"):
        body = re.sub(r"^\s*(?:[-*+•]|\d+[.)])\s+", "", line)
        n = len(tu.words(body))
        # running text: several sentences on one line
        prose = re.search("[.!?…]\\s+\\S", body.strip())
        if n > limit and not prose and (not rule.get("bullets_only") or body != line):
            yield {"start": pos, "end": pos + len(line),
                   "message": "%s (%d kelime)" % (rule.get("message", ""), n)}
        pos += len(line) + 1


def burstiness(rule, ctx):
    sents = _prose_sentences(ctx)
    if len(sents) < rule.get("min_sentences", 10):
        return
    lens = [n for _, _, n in sents]
    mean = sum(lens) / float(len(lens))
    var = sum((x - mean) ** 2 for x in lens) / len(lens)
    cv = math.sqrt(var) / mean if mean else 0
    if mean < rule.get("min_mean", 0):
        return
    if cv < rule.get("threshold", 0.25):
        yield {"start": sents[0][0], "end": min(sents[0][1], sents[0][0] + 60),
               "message": "Cümle uzunlukları çok tekdüze (değişkenlik katsayısı %s)." % ("%.2f" % cv).replace(".", ",")}


def mixed_quotes(rule, ctx):
    t = ctx.text
    # a pair with no letter inside (“ ”) names the glyphs, it does not quote anything
    # the first class excludes \w and the opening mark, so the search stays linear in t
    straight = re.search(r"\"[^\"\w\n]*\w[^\"\n]*\"", t)
    curly = re.search(r"“[^“”\w\n]*\w[^“”\n]*”", t)
    apo_s = re.search(r"[" + tu.LETTERS + r"0-9]'[" + tu.LOWER + r"]", t)
    apo_c = re.search(r"[" + tu.LETTERS + r"0-9]’[" + tu.LOWER + r"]", t)
    hit = None
    if straight and curly:
        hit = curly
    elif apo_s and apo_c:
        hit = apo_c
    if hit:
        yield {"start": hit.start(), "end": hit.end()}


def paragraph_initial(rule, ctx):
    words = rule.get("words")
    pat = re.compile(r"^\s*(?:" + "|".join(words) + r")\b")
    paras = [p for p in ctx.paragraphs if not re.match(r"\s*(?:#|[-*+•]\s|\d+[.)]\s|```)", ctx.text[p[0]:p[1]])]
    if len(paras) < rule.get("min_paragraphs", 3):
        return
    hits = [p for p in paras if pat.match(ctx.low[p[0]:p[1]])]
    if len(hits) / float(len(paras)) > rule.get("threshold", 0.5):
        s = hits[0][0]
        yield {"start": s, "end": min(hits[0][1], s + 30),
               "message": "%s (%d/%d paragraf)" % (rule.get("message", ""), len(hits), len(paras))}


_SING = re.compile(r"(?<![" + tu.LETTERS + r"])(?:sen|seni|sana|senin|sende|senden|seninle)(?![" + tu.LETTERS + r"])"
                   r"|[" + tu.LOWER + r"]+(?:r|yor|cak|cek|malı|meli|mış|miş|muş|müş)(?:sın|sin|sun|sün)(?=[.!?])")
_PLUR = re.compile(r"(?<![" + tu.LETTERS + r"])(?:siz|sizi|size|sizin|sizde|sizden|sizinle)(?![" + tu.LETTERS + r"])"
                   r"|[" + tu.LOWER + r"]{2,}(?:sınız|siniz|sunuz|sünüz|nız|niz|nuz|nüz)(?=[.!?])")


_SEN_SIZ_SKIP = re.compile(
    r"(?<![" + tu.LETTERS + r"])(?:sen|siz)\s*(?:ve|ya da|veya|/|,)\s*(?:sen|siz)(?![" + tu.LETTERS + r"])"
    r"|^[^\S\n]*\|.*$"
    r"|(?:^|\n)[ \t]*(?:[-*]\s*)?\**(?:önce|sonra|doğrusu|yanlış|doğru|örnek)\**\s*:\**[^\n]*(?:\n(?![ \t]*\n)[^\n]*)*",
    re.M)


def sen_siz(rule, ctx):
    # "sen ve siz", a table of forms and a before/after example name both forms on purpose
    src = _SEN_SIZ_SKIP.sub(lambda m: " " * len(m.group()), ctx.noquote_low)
    a = list(_SING.finditer(src))
    b = list(_PLUR.finditer(src))
    if a and b:
        minority = a if len(a) <= len(b) else b
        m = minority[0]
        yield {"start": m.start(), "end": m.end()}


def _outside_fences(ctx):
    """ctx.raw with fenced code blanked (inline code stays visible)."""
    return tu.apply_mask(ctx.raw, tu.code_mask(ctx.raw, inline=False))


def code_apostrophe(rule, ctx):
    for m in re.finditer(r"`[^`\n]+`['’][" + tu.LOWER + r"]+", _outside_fences(ctx)):
        yield {"start": m.start(), "end": m.end()}


_EMOJI = re.compile("(?:[\U0001F300-\U0001FAFF☀-➿⭐✅❌]|\\d\uFE0F?\u20E3)")


# Emoji used as a field label (📍 place, 🕗 time, 🎟️ ticket, 📞 phone) or a priced menu line:
# the post's form, not a decorative bullet.
_LABEL_EMOJI = re.compile("^\\s*(?:[-*+]\\s*)?(?:[\U0001F4CD\U0001F4CC\U0001F4C5\U0001F4C6\U0001F5D3"
                          "\U0001F550-\U0001F567⏰⌚\U0001F39F\U0001F3AB\U0001F4DE☎"
                          "\U0001F4E7✉\U0001F310\U0001F517\U0001F4B0\U0001F4B3\U0001F3F7])")
_PRICE_TIME = re.compile(r"\d+(?:[.,]\d+)?\s*(?:TL|₺)|(?<!\d)\d{1,2}[.:]\d{2}(?!\d)")


def _label_line(line):
    # a priced or timed line counts only when short (🍕 Margarita 180 TL), not a selling point
    return bool(_LABEL_EMOJI.match(line)
                or (_PRICE_TIME.search(line) and len(line.split()) <= 6))


def multiword_term(text, start, end):
    """Capitalized word after an apostrophe-bearing match that belongs to a multiword or
    foreign term (Pull Request'ler, GitHub Action'lar), not a lone Turkish proper name."""
    stem = re.match(r"[\w]+", text[start:end]).group(0)
    if _FOREIGN.search(tu.tr_lower(stem)):
        return True  # English spelling: Request'ler, Workflow'lar
    m = re.search(r"([" + tu.UPPER + r"][\w]*)[ \t]+$", text[:start])
    if not m:
        return False
    if re.search(r"[" + tu.UPPER + r"]", m.group(1)[1:]):
        return True  # inner capital: GitHub Action'lar
    return not _sentence_initial(text, m.start(1))  # Pull Request'ler mid-sentence


def emoji_lines(rule, ctx):
    mode = rule.get("mode", "line_start")
    raw = _outside_fences(ctx)
    lines = [l for l in raw.split("\n") if l.strip()]
    if rule.get("skip_labels"):
        lines = ["\u00b7" if _label_line(l) else l for l in lines]  # counts as a plain line
    if not lines:
        return
    if mode == "heading":
        hits = [l for l in lines if l.lstrip().startswith("#") and _EMOJI.search(l)]
        hits += [l for l in lines if re.match(r"^\s*[-*+]\s*" + _EMOJI.pattern, l)]
        need = rule.get("min", 3)
        ok = len(hits) >= need
    elif mode == "list":
        # Longest run of consecutive lines that use an emoji as the bullet ("✅ ...", "- 1️⃣ ...").
        run, best = [], []
        for l in lines:
            if re.match(r"^\s*(?:[-*+]\s*)?" + _EMOJI.pattern, l):
                run.append(l)
                if len(run) > len(best):
                    best = list(run)
            else:
                run = []
        hits = best
        ok = len(hits) >= rule.get("min", 3)
    else:
        hits = [l for l in lines if _EMOJI.match(l.lstrip())]
        ok = len(lines) >= 3 and len(hits) / float(len(lines)) > rule.get("threshold", 0.3)
    if ok:
        off = raw.find(hits[0])
        yield {"start": off, "end": off + len(hits[0]),
               "message": "%s (%d satır)" % (rule.get("message", ""), len(hits))}


# a code label (A1 Önem şişirme.) or a quoted form ("Siz".) is not a clipped sentence
_SHORT_NOT_STYLE = re.compile(r"^\s*(?:[A-ZÇĞİÖŞÜ]\d+[A-Z]?\s|[\"“'‘«][^\"”'’»]*[\"”'’»][.!?…]?\s*$)")
# a short line that speaks to someone (a question, an address line "Selam Burak,", a verb in
# the first or second person: "Paketi bıraktım", "Cumartesi buluşuyoruz") is a message, not a
# clipped claim such as "Hız önemli."
_SHORT_SPOKEN = re.compile(
    r"[?,]\W*$|(?<![" + tu.LETTERS + r"])m[ıiuü](?:[sy][ıiuü]n(?:[ıiuü]z)?|y[ıiuü][mz])?\W*$"
    r"|[" + tu.LETTERS + r"]{2,}(?:[dt][ıiuü](?:[mkn]|n[ıiuü]z)|[ıiuü]yor(?:[ıiuü]?[mz]|sun(?:uz)?)"
    r"|[ae]c[ae](?:ğ[ıi][mz]|ks[ıi]n(?:[ıi]z)?)|[ıiuüae]r(?:[ıiuü][mz]|s[ıiuü]n(?:[ıiuü]z)?)"
    r"|m[ıiuü]ş(?:[ıiuü][mz]|s[ıiuü]n))(?![" + tu.LETTERS + r"])")


def short_sentence_share(rule, ctx):
    sents = _prose_sentences(ctx, units=True)
    if len(sents) < rule.get("min_sentences", 5):
        return
    short = [x for x in sents if x[2] <= rule.get("max_words", 3)
             and not _SHORT_NOT_STYLE.match(ctx.text[x[0]:x[1]])
             and not _SHORT_SPOKEN.search(tu.tr_lower(ctx.text[x[0]:x[1]]))
             and not _not_prose(ctx.text[x[0]:x[1]], _sent_words(ctx, x[:2]))]
    share = len(short) / float(len(sents))
    if share > rule.get("threshold", 0.2):
        s, e, _ = short[0]
        yield {"start": s, "end": e,
               "message": "%s (%%%d)" % (rule.get("message", ""), round(share * 100))}


def qa_pairs(rule, ctx):
    hits = []
    sents = ctx.sentences
    for i in range(len(sents) - 1):
        s, e = sents[i]
        if ctx.noquote[s:e].rstrip().endswith("?"):
            ns, ne = sents[i + 1]
            same_para = "\n\n" not in ctx.text[e:ns]
            if ctx.noquote[ns:ne].rstrip().endswith("?"):
                continue
            if same_para and len(tu.words(ctx.text[ns:ne])) <= rule.get("answer_words", 8):
                hits.append((s, ne))
    need = max(rule.get("min", 2), int(math.ceil(rule.get("per300", 2) * ctx.nwords / 300.0)))
    if len(hits) >= need:
        yield {"start": hits[0][0], "end": hits[0][1],
               "message": "%s (%d çift)" % (rule.get("message", ""), len(hits))}


def synonym_rotation(rule, ctx):
    # a table row or the right side of "→" lists alternatives, it does not rotate them
    low = re.sub(r"(?m)^[^\S\n]*\|.*$|→.*$", lambda m: " " * len(m.group()), ctx.low)
    for cluster in rule.get("clusters"):
        found = []
        for w in cluster:
            m = re.search(r"(?<![" + tu.LETTERS + r"])" + w + r"[" + tu.LOWER + r"]*", low)
            if m:
                found.append(m)
        if len(found) >= rule.get("min", 3):
            m = sorted(found, key=lambda x: x.start())[0]
            yield {"start": m.start(), "end": m.end(),
                   "message": "%s (%s)" % (rule.get("message", ""), ", ".join(x.group() for x in found))}


def _without_english(ctx, text):
    """text with the English spans blanked, so a variant's first use is a Turkish one
    (lint drops findings in English spans afterwards)."""
    spans = (getattr(ctx, "_lang", None) or {}).get("en_spans") or []
    if not spans:
        return text
    chars = list(text)  # one copy, not one per span
    for s, e in spans:
        chars[s:e] = " " * (e - s)
    return "".join(chars)


def _glossary_text(ctx):
    # a table row, the right side of "→" and a gloss in parentheses, dağıtım (deployment),
    # name the other terms on purpose
    return re.sub(r"(?m)^[^\S\n]*\|.*$|→.*$|\([^()\n]{0,80}\)", lambda m: " " * len(m.group()),
                  _without_english(ctx, ctx.noquote_low))


def _follows(prev, s):
    """Each vowel of s follows the one before it, starting from prev: front or back, and
    rounding for a high vowel."""
    for c in s:
        if c not in tu.VOWELS:
            continue
        if (c in tu.BACK_VOWELS) != (prev in tu.BACK_VOWELS):
            return False
        if c in "ıiuü" and (c in tu.ROUND_VOWELS) != (prev in tu.ROUND_VOWELS):
            return False
        prev = c
    return True


def _harmonic(stem, tail):
    """The tail follows the stem's last spelled vowel (logu, not login; FRONT_EXCEPTIONS
    such as saate, rolü count as front). Words read against their spelling (serverı) fail
    and are simply not counted."""
    v = tu.last_vowel(stem)
    if stem.split()[-1] in FRONT_EXCEPTIONS:
        v = _BACK_TO_FRONT.get(v, v)
    return bool(v) and _follows(v, tail)


# A noun's suffix chain in the order of the lists in scripts/tdk_sozluk.py: plural, possessive,
# case, then -ki (fixed vowel, may take plural and case again), then copula or person ending.
_I, _A = "[ıiuü]", "[ae]"
_PL = "(?:l%sr)?" % _A
_POSS = "(?:%s?m%sz|%s?n%sz|l%sr%s|%s?m|%s?n|s?%s)?" % (_I, _I, _I, _I, _A, _I, _I, _I, _I)
_CASE = "(?:n?[dt]%sn?|[ny]?%s|[ny]?%sn?|y?l%s|y?%snc%s)?" % (_A, _A, _I, _A, _I, _A)
_COP = "(?:[dt]%sr(?:l%sr)?|y?[dt]%s(?:[mkn]|n%sz|l%sr)?|y?%sm|y?%sz|s%sn(?:%sz)?)?" % (
    _I, _A, _I, _I, _A, _I, _I, _I, _I)
_CHAIN = re.compile("(%s%s%s)(?:(ki)(%s%s))?(%s)$" % (_PL, _POSS, _CASE, _PL, _CASE, _COP))


def _inflection(stem, tail):
    """True when tail parses as Turkish noun endings in vowel harmony with the stem
    (sunucudaki, sunucularımızı), so English words that start with a term (Login, Logo,
    Deployer) do not count."""
    m = _CHAIN.match(tail)
    if not m:
        return False
    if m.group(2) is None:
        return _harmonic(stem, m.group(1) + m.group(4))
    return _harmonic(stem, m.group(1)) and _follows("i", m.group(3) + m.group(4))


def glossary(rule, ctx):
    """One concept under several terms of the project glossary (.yontu.json "terimler").
    A term counts bare, with an apostrophe and a suffix, or with joined noun endings in
    vowel harmony (_inflection), so log never matches Login, Logo or logaritma."""
    low = _glossary_text(ctx)
    for entry in ctx.config.get("terimler") or []:
        terms = [" ".join(tu.tr_lower(tu.nfc(t)).split())
                 for t in [entry["terim"]] + list(entry["esdeger"])]
        alt = "|".join(r"\s+".join(re.escape(w) for w in t.split())
                       for t in sorted(set(terms), key=len, reverse=True))
        first = {}
        for m in re.finditer("(?<![" + tu.LETTERS + "0-9])(" + alt + ")(" + tu.APOS + "[" + tu.LOWER
                             + "]+|[" + tu.LOWER + "]*)(?![" + tu.LETTERS + "0-9])", low):
            term, tail = " ".join(m.group(1).split()), m.group(2)
            if tail and tail[0] not in "'’" and not _inflection(term, tail):
                continue
            first.setdefault(term, m)
        if len(first) < 2:
            continue
        for term, m in sorted(first.items(), key=lambda x: x[1].start()):
            if term != terms[0]:
                yield {"start": m.start(), "end": m.end(),
                       "message": "%s Sözlükteki terim: \"%s\"." % (rule.get("message", ""),
                                                                   entry["terim"])}


_MIXED_APOS = re.compile(r"(?<![" + tu.LETTERS + r"0-9])([a-z]{3,})['’]([" + tu.LOWER + r"]+)(?!["
                         + tu.LETTERS + r"0-9])")
_LOWER_WORD = re.compile(r"(?<![" + tu.LETTERS + r"0-9'’])[" + tu.LOWER + r"]+(?![" + tu.LETTERS
                         + r"0-9'’])")
_TAIL_MAX = max(len(t) for t in tu._TR_TAILS)


def mixed_inflection(rule, ctx):
    """The same lowercase Latin stem inflected once after an apostrophe (deploy'u) and once
    joined with the very same ending (deployu). The ending the writer put after the
    apostrophe is the evidence that the joined word is inflection, and the ending must
    follow the stem's spelled vowels: Apple next to app'le stays silent (a, then e). An
    English word that is stem plus a harmonic ending (checkin next to check'in) still
    matches. One pass over the words."""
    apos, tails = {}, {}
    for m in _MIXED_APOS.finditer(_without_english(ctx, ctx.noquote)):
        if m.group(2) in tu._TR_TAILS:
            apos.setdefault(m.group(1), []).append(m)
            tails.setdefault(m.group(1), set()).add(m.group(2))
    if not apos:
        return
    joined = {}
    for m in _LOWER_WORD.finditer(_without_english(ctx, ctx.noquote_low)):
        w = m.group()
        for n in range(1, min(_TAIL_MAX, len(w) - 3) + 1):
            if w[-n:] in tails.get(w[:-n], ()) and _harmonic(w[:-n], w[-n:]):
                joined.setdefault(w[:-n], []).append(m)
                break
    for stem in sorted(joined, key=lambda s: apos[s][0].start()):
        js = joined[stem]
        m = js[0] if len(js) <= len(apos[stem]) else apos[stem][0]
        yield {"start": m.start(), "end": m.end()}


def first_sentence(rule, ctx):
    """Pattern that matters only in the first prose sentence of the text."""
    sents = _prose_sentences(ctx)
    if not sents:
        return
    s, e, _ = sents[0]
    pat = re.compile(tu.expand(rule.get("first_pattern")))
    m = pat.search(ctx.low, s, e)
    if m:
        yield {"start": m.start(), "end": m.end()}


# --- spoken future (YZ-10) ----------------------------------------------

_verbs = None
_FUTURE_WORD = re.compile(r"(?<![" + tu.LETTERS + r"0-9'’_-])[" + tu.LETTERS + r"]{5,40}(?![" + tu.LETTERS + r"0-9'’_-])")


def _verb_data():
    global _verbs
    if _verbs is None:
        from . import profiller
        data = profiller.load_json("fiiller.json")
        _verbs = (frozenset(data["kokler"].split()), tuple(data["haric"]))
    return _verbs


def spoken_future(word):
    """(class, written form) for a lower-case word whose future suffix is written as said, else
    None. The narrowed vowel before -cA (gel-i-cem, bekl-i-cem, görüş-ü-cez) must follow a verb
    stem of the dictionary (data/fiiller.json): class "YZ" when an a/e before y narrowed (bekle,
    the negative gel-me), "ST" for the rest (gel, ed for et, okuy for oku). After a vowel stem
    the y may stay and the -A- drop instead: ar-ı-y-cam (ara), söyl-i-y-cem, oku-y-cam.
    shortcut: unnarrowed forms (yapacam, gelcem) are left out, since -cA nouns take that shape
    (derecem, düşüncem); a verb-aware morphology would be needed to add them."""
    verbs, skip = _verb_data()
    if len(word) > 40 or word.startswith(skip):
        return None
    for i in range(len(word) - 2, 2, -1):
        if word[i] != "c" or word[i + 1] not in "ae" or word[i - 1] not in "ıiuüy":
            continue
        a, rest = word[i + 1], word[i + 2:]
        if rest[:1] in ("k", "ğ"):
            tail = rest
        elif rest in ("m", "z"):
            tail = "ğ" + ("ı" if a == "a" else "i") + rest
        else:
            continue
        if word[i - 1] == "y":  # the y-form: the stem ends in a vowel, -A- of -AcAk dropped
            p = word[:i - 1]
            if len(p) < 2 or p[-1] not in tu.VOWELS:
                continue
            wide = p[:-1] + ("a" if p[-1] in "ıu" else "e")
            for cls, stem in (("YZ", wide if p[-1] in "ıi" and wide in verbs else None),
                              ("YZ", wide if p[-2] == "m" and p[:-2] in verbs else None),
                              ("ST", p if p in verbs else None)):
                if stem and (tu.last_vowel(stem) in tu.BACK_VOWELS) == (a == "a"):
                    if stem in ("ye", "de"):  # yiyecek, diyecek keep the narrowed i
                        cls, stem = "ST", p
                    return cls, stem + "y" + a + "c" + a + tail
            continue
        stem = word[:i - 1]
        vs = [c for c in stem if c in tu.VOWELS]
        if len(stem) < 2 or not vs or (vs[-1] in tu.BACK_VOWELS) != (a == "a"):
            continue
        last = stem[-1]
        if last not in tu.VOWELS and (
                stem in verbs or (last == "d" and stem[:-1] + "t" in verbs)
                or (last == "y" and stem[-2] in tu.VOWELS and stem[:-1] in verbs)):
            return "ST", stem + a + "c" + a + tail
        if stem + a in verbs or (last == "m" and stem[:-1] in verbs):  # bekl-i-cem, gelm-i-cem
            return "YZ", stem + a + "y" + a + "c" + a + tail
    return None


_CLAUSE_END = re.compile(r"[ \t]*(?:[.!?…]|$|m[ıiuü](?![" + tu.LETTERS + r"])|m[ıiuü](?:y[ıiuü]m|y[ıiuü]z|s[ıiuü]n)\b)")


def future_as_said(rule, ctx):
    """YZ-10: both classes of spoken_future; a "sinif" on the rule keeps only that class."""
    want = rule.get("sinif")
    for m in _FUTURE_WORD.finditer(ctx.text):
        orig = m.group()
        if tu.is_upper_initial(orig) and not (_sentence_initial(ctx.text, m.start())
                                              and _CLAUSE_END.match(ctx.low, m.end())):
            continue  # Kuyucak, "Arıcak, T. (2005)", "Ulucak Höyük": a name; a verb here is a whole clause
        res = spoken_future(ctx.low[m.start():m.end()])
        if res and want in (None, res[0]) and not ctx.masked_near(m.start(), m.end()):
            good = res[1]
            if orig.isupper():
                good = tu.tr_upper(good)
            elif orig[:1].isupper():
                good = tu.tr_capitalize(good)
            yield {"start": m.start(), "end": m.end(), "suggestion": good}


# --- conjunction de after a pronoun (DA-01) -----------------------------------------------

_W = "[" + tu.LETTERS + "]"
_EDGE = "[" + tu.LETTERS + "0-9'’_-]"
_DE_TOKEN = re.compile("(?<!" + _EDGE + ")(ben|sen|biz|siz|hepimiz|ikimiz|üçümüz|hepiniz|ikiniz|onlar)"
                       "d([ae])(?!" + _EDGE + ")")
_DE_PERSON = {"ben": "1s", "sen": "2s", "biz": "1p", "hepimiz": "1p", "ikimiz": "1p", "üçümüz": "1p",
              "siz": "2p", "hepiniz": "2p", "ikiniz": "2p", "onlar": "3p"}
# Finite endings that agree with the pronoun (# a four-way vowel, % a two-way one). The aorist
# of biz and siz stays out: "Bizde böyle yaparız" is the locative of habit.
_DE_ENDINGS = {
    "1s": "d#m|t#m|#yorum|%c%ğ[ıi]m|%r[ıi]m|#r#m|m#ş#m|m%l[ıi]y[ıi]m|y#m",
    "2s": "d#n|t#n|#yorsun|%c%ks[ıi]n|%rs[ıi]n|#rs#n|m#şs#n|%bilirsin|s#n",
    "1p": "d#k|t#k|#yoruz|%c%ğ[ıi]z|m#ş#z|m%l[ıi]y[ıi]z|y#z|%l[ıi]m|%bilir[ıi]z",
    "2p": "d#n#z|t#n#z|#yorsunuz|%c%ks[ıi]n[ıi]z|m#şs#n#z|m%l[ıi]s[ıi]n[ıi]z|%bilirsiniz|s%n[ıi]z|s#n#z",
    "3p": "(?:d#|t#|#yor|%c%k|m#ş|%r|#r|m%l[ıi]|%bilir|m%z)l%r(?:d[ıi]r|d[ıi])?",
    "3s": "(?:d#|t#|#yor|%c%k|m#ş|%r|#r|m%l[ıi]|%bilir|m%z)(?:d[ıi]r)?",  # Onlarda geldi.
}
_DE_AGREE = dict((k, re.compile("^" + _W + "{2,}(?:" + v.replace("#", "[ıiuü]").replace("%", "[ae]") + ")$"))
                 for k, v in _DE_ENDINGS.items())
# a verb of place or stay keeps the locative: Bizde kalın, Bayramda bizde toplandık
_DE_PLACE = ("kal", "otur", "yaşa", "dur", "tut", "sakla", "bırak", "bulun", "toplan", "buluş",
             "konakla", "yat", "uyu", "misafir", "ağırla")
_DE_PLACE_3P = _DE_PLACE + ("ol", "gör", "rastla", "başla", "yer")
_DE_PRED = frozenset(("var", "yok", "vardı", "yoktu", "varsa", "değil", "değildi", "değildir"))
_DE_AFTER = _DE_PRED | frozenset(("çok", "az", "kalmadı"))  # Bende vaktim yok, Bende param az
_DE_TIME = frozenset(("geçen", "gelecek"))  # geçen yıl, gelecek ay: not a clause of their own
_DE_CONJ = frozenset(("ve", "ama", "fakat", "ancak", "çünkü", "ki", "ise", "veya", "yoksa", "ya",
                      "hem", "ile", "de", "da"))
# a participle, converb or verbal noun the scan may not cross: kaldığımız, gelince, giderken
_DE_SUBORD = re.compile("(?:[dt][ıiuü]ğ|[dt][ıiuü]k(?:l[ae]r)?[ıi]|[ae]c[ae][ğk]|m[ae]s[ıi]|[ıiuü]p$|ken$|[ae]r[ae]k$|[ıiuü]nc[ae]$|yor$)")
_DE_IMP = {"2s": frozenset(("gel", "bak", "gör", "dene", "söyle", "katıl", "sor", "anlat", "izle", "dinle",
                            "otur", "koş", "başla", "bekle", "düşün", "kalk", "gelsene", "baksana")),
           "2p": frozenset(("deneyin", "bakın", "izleyin", "dinleyin", "katılın", "bekleyin", "düşünün",
                            "başlayın", "söyleyin", "anlatın", "oturun"))}
# a clause ends at punctuation, a blank line or a list item; a wrapped line runs on
_DE_CLAUSE = re.compile("[,;:.!?…()\"“”]|\n[ \t]*(?:\n|[-*+>#|]|[0-9]+[.)])")
_DE_WORDS = re.compile(_W + "+")
_DE_OPENERS = frozenset(("umarım", "belki", "sanırım", "galiba", "herhalde"))
_DE_PLURAL = re.compile("l[ae]r$")


def _de_participle(w):
    """kalan, bulunan, çalışan: a verb stem of data/fiiller.json + -(y)An."""
    if w[-2:] not in ("an", "en"):
        return False
    verbs = _verb_data()[0]
    return w[:-2] in verbs or (w[-3:-2] == "y" and w[:-3] in verbs)


def _de_imperative(w, person):
    """An imperative of a verb stem in data/fiiller.json: gel (sen), gelin, deneyin (siz)."""
    verbs = _verb_data()[0]
    if person == "2s":
        return w in verbs
    if person != "2p":
        return False
    for suf in ("ınız", "iniz", "unuz", "ünüz", "ın", "in", "un", "ün"):
        st = w[:-len(suf)]
        if w.endswith(suf) and (st in verbs or st[-1:] == "y" and st[-2:-1] in tu.VOWELS and st[:-1] in verbs):
            return True
    return False


def _de_reads_conj(low, start, end, person):
    """True when the clause after pronoun + de ends in a verb whose person is the pronoun's."""
    rest = low[end:end + 200]  # the scan reads seven words at most: a long unpunctuated text stays linear
    stop = _DE_CLAUSE.search(rest)
    words = _DE_WORDS.findall(rest[:stop.start()] if stop else rest)
    if not words or words[0] in ("de", "da"):
        return False  # bizde de: the locative with a conjunction of its own
    if words[0] in _DE_IMP.get(person, ()):
        return words[1:2] not in (["var"], ["yok"], ["mı"], ["mi"])  # Sende bak var mı?
    before = low[max(0, start - 12):start].split()
    initial = _sentence_initial(low, start) or (before and before[-1] in _DE_OPENERS)
    for i, w in enumerate(words[:6]):
        if w in _DE_PRED or w in _DE_CONJ:
            return False  # Bizde misafir var, Bizde ne var ne yok biliyoruz
        if i == len(words) - 1 and _de_imperative(w, person):
            return not w.startswith(_DE_PLACE)  # Sizde gelin. but Sizde kalın.
        if _DE_AGREE[person].match(w) or (person == "3p" and initial and _DE_AGREE["3s"].match(w)):
            if w.startswith(_DE_PLACE_3P if person[0] == "3" else _DE_PLACE):
                return False
            if words[i + 1:i + 2] and words[i + 1] in _DE_AFTER:
                return False  # Bende vaktim yok
            if person == "2s" and re.search("s[ıiuü]n$", w) and w[:-3] in _verb_data()[0]:
                return False  # Kitap sende olsun: the third person imperative, not haklısın
            if person == "1p" and re.search("m[ae]y[ıi]z$", w):
                return False  # yapmayız: the negative aorist, a habit like yaparız
            if person == "3p" and (words[i + 1:] or any(_DE_PLURAL.search(x) for x in words[:i])):
                return False  # Onlarda çocuklar erken yatarlar: the plural noun is the subject
            return True
        if w not in _DE_TIME and (_DE_SUBORD.search(w) or _de_participle(w)):
            return False  # Bizde kalan kitap, Bizde çalışan herkes
    return False


def conj_de(rule, ctx):
    """DA-01: pronoun + de written as one word where the verb agrees with the pronoun.

    "Bizde bu yıl fuara katılıyoruz" is "biz de": the clause's verb is the first person plural.
    The locative keeps a subject of its own (Misafirler bizde kaldılar), a verb of place (Bizde
    kalın), an existential (Onlarda kitap var) or no verb at all (Bizde bu iş böyle). Onlar also
    needs no plural noun, "ve" or "ile" before it in the clause (Komşular onlarda toplandılar),
    since a third person plural verb agrees with any plural subject."""
    low = ctx.low
    for m in _DE_TOKEN.finditer(low):
        pron, vowel = m.group(1), m.group(2)
        if vowel != ("a" if pron == "onlar" else "e") or ctx.masked_near(m.start(), m.end()):
            continue
        person = _DE_PERSON[pron]
        if person == "3p":
            back = _DE_WORDS.findall(_DE_CLAUSE.split(low[max(0, m.start() - 200):m.start()])[-1])
            for j in range(len(back) - 1, -1, -1):
                if back[j] in _DE_OPENERS:  # umarım opens a clause of its own
                    back = back[j + 1:]
                    break
            if any(w in ("ve", "ile") or _DE_PLURAL.search(w) for w in back):
                continue
        if _de_reads_conj(low, m.start(), m.end(), person):
            head = ctx.raw[m.start():m.start() + len(pron)]
            de = " d" + vowel
            yield {"start": m.start(), "end": m.end(),
                   "suggestion": head + (de.upper() if head.isupper() else de)}


# --- conjunction de after a person's name (DA-02) -------------------------------------------

_NAME_DE = re.compile("(?<!" + _EDGE + ")([" + tu.UPPER + "][" + tu.LOWER + "]{1,20})['’]([dt])([ae])(?!" + _EDGE + ")")
# a role before the name marks a person too: Meclis üyesi Ayşe'de, Genel Müdür Kemal'de
_NAME_ROLE = re.compile("(?:üyesi|başkanı|bakanı|müdürü|müdür|sözcüsü|yöneticisi|milletvekili|"
                        "öğretmeni|arkadaşı|yazarı|hoca|hocası|kardeşi|eşi)$")
# a verb of going after one dative or comitative word: Ayşe'de törene katıldı, Bey'de bizimle geldi
_NAME_DE_GO = re.compile("(?:katıl|gel|git|gid|dön|uğra)")
_people = None


def name_de(rule, ctx):
    """DA-02: the conjunction de written with an apostrophe after a person's name (Ali'de geldi).

    The name must be a person: a first name of data/ozel_adlar.json ("kisi"), the surname after
    one (Burak Dönertaş'da) or a name after a role (Meclis üyesi Ayşe'de). The clause must read
    as DA-01 reads it in the third person (_de_reads_conj), and its first word must be the verb,
    "aynı" or a word in -I (aynı görüşü, konuyu): "Ali'de grip çıktı" has a subject of its own
    and stays silent. One word in -A or -lA before a verb of going counts too (Ayşe'de törene
    katıldı, Mehmet Bey'de bizimle geldi): a place reading needs a verb of staying (Kitap Ali'de
    kaldı). A suffix out of harmony is KS-07's."""
    global _people
    if _people is None:
        from . import profiller
        _people = frozenset(profiller.load_json("ozel_adlar.json")["kisi"])
    text, low = ctx.text, ctx.low
    for m in _NAME_DE.finditer(text):
        name, vowel = m.group(1), m.group(3)
        if ctx.masked_near(m.start(), m.end()):
            continue
        lv = tu.last_vowel(tu.tr_lower(name))
        # a name in -l may take front suffixes (Kemal'de, Celal'e): the palatal l
        if not lv or (lv in tu.BACK_VOWELS) != (vowel == "a") and name[-1] != "l" or (
                name[-1] in "çfhkpsşt" and m.group(2) == "d"):
            continue
        prev = text[max(0, m.start() - 40):m.start()].split()
        prev = prev[-1] if prev and not re.search(r"[.!?:;,]$", prev[-1]) else ""
        if not (name in _people or prev in _people or _NAME_ROLE.search(tu.tr_lower(prev))):
            continue
        rest = low[m.end():m.end() + 200]
        stop = _DE_CLAUSE.search(rest)
        words = _DE_WORDS.findall(rest[:stop.start()] if stop else rest)
        if not words:
            continue
        first = words[0]
        if not (_DE_AGREE["3s"].match(first) or first == "aynı" or first[-1] in "ıiuü"
                or first[-1] in "ae" and len(first) > 2 and words[1:2] and _NAME_DE_GO.match(words[1])
                and _DE_AGREE["3s"].match(words[1])):
            continue  # Ali'de grip çıktı: a subject of its own
        if not _de_reads_conj(low, m.start(), m.end(), "3s"):
            continue
        yield {"start": m.start(), "end": m.end(), "suggestion": name + " d" + vowel}
