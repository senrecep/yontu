"""--deep: figures that need morphological analysis, from the optional zeyrek package.

zeyrek (pip install "yontu[deep]", Python 3.10+) is imported here only, and only when
--deep runs, so the default path stays standard library only. Only analyze_word is used:
zeyrek's analyze and lemmatize tokenize with NLTK and need its punkt_tab data.
"""
from collections import Counter

from . import textutil as tu

MISSING = '--deep için zeyrek gerekli: pip install "yontu[deep]" (Python 3.10 ya da üstü)'
MATTR_WINDOW = 50
MTLD_TTR = 0.72

_analyzer = None


def _get():
    """The zeyrek analyzer, built once (about a second). Raises ImportError without zeyrek."""
    global _analyzer
    if _analyzer is None:
        import zeyrek
        if not hasattr(zeyrek.MorphAnalyzer, "analyze_word"):  # before 0.2.0 (pip picks 0.1.3 on 3.9)
            raise ImportError("zeyrek>=0.2.0 required")
        _analyzer = zeyrek.MorphAnalyzer()
    return _analyzer


def available():
    try:
        _get()
    except ImportError:
        return False
    return True


# Tense, mood and the -DIr copula: a reading with one of these is a finite form.
_FINITE = frozenset(("Past", "Narr", "Aor", "Prog1", "Prog2", "Fut", "Imp", "Opt", "Cond",
                     "Neces", "Desr", "Cop"))


def _weak(m):
    """2sg imperative (barış) or 3sg optative (kaya): a bare stem or stem+a, easily a noun."""
    return ("Imp" in m and "A2sg" in m) or ("Opt" in m and "A3sg" in m)


def _features(an, word):
    """(lemma, passive, participle, verb) for one word.

    shortcut: zeyrek does not disambiguate or rank its readings. Readings with the -lA(n)
    "Acquire" derivation, which zeyrek offers for almost any noun (gelen as ge+lAn), are
    dropped, and so are proper-noun readings of a lowercase word. Then:
    - passive counts when a reading has Pass outside an imperative (alın, yolun are nouns);
      participle when a reading has PresPart.
    - verb holds when a reading is finite (a tense, a mood or the -DIr copula), so bitti,
      gelir, olur and açın are verbs and güller (zero copula, present) is not. A 2sg
      imperative or 3sg optative counts only when no reading is nominal, so barış and
      kaya stay nouns. Copular nominal forms (güzeldi, güzeldir) count as verbs.
    - lemma: readings are compared with lowercase lemmas, once per lemma and morpheme
      list; noun-plus-copula readings (bit+Zero+Past for bitti, al for aldı) are dropped
      when another reading exists. A finite verb reading wins (bitti gives bitmek, açın
      açmak); then the lemma most readings share; then a verb-root reading (gelince gives
      gelmek), a lemma that is not only a proper noun (Kitabı gives kitap, not Kitab),
      the reading with fewest morphemes (erkenden), the shortest lemma, alphabetical
      order. So a noun that is also a finite verb form goes to the verb: sonuçlar gives
      sonuçlamak, kaydı kaymak.
    Upgrade to a disambiguator if the false positive measurement in ROADMAP.md shows
    the readings still mislead.
    """
    ps = [p for p in an.analyze_word(word) if p.pos != "Unk" and "Acquire" not in p.morphemes]
    if word[:1].islower():  # a lowercase word is not a proper noun
        ps = [p for p in ps if not p.lemma[:1].isupper()] or ps
    nominal = any(p.morphemes[0] != "Verb" and not _FINITE.intersection(p.morphemes) for p in ps)

    def finite(m):
        return bool(_FINITE.intersection(m)) and not (nominal and _weak(m))

    low = set(tu.tr_lower(p.lemma) for p in ps if not p.lemma[:1].isupper())
    reads = sorted(set((tu.tr_lower(p.lemma), tuple(p.morphemes)) for p in ps))
    direct = [r for r in reads if r[1][0] == "Verb" or "Zero" not in r[1] or not finite(r[1])]
    by = {}
    for lemma, m in direct or reads:
        verbal = m[0] == "Verb" and not (nominal and _weak(m))
        n, fin, vroot, short = by.get(lemma, (0, False, False, 99))
        by[lemma] = (n + 1, fin or (verbal and finite(m)), vroot or verbal, min(short, len(m)))
    if by:
        lemma = min(by, key=lambda k: (not by[k][1], -by[k][0], not by[k][2], k not in low,
                                       by[k][3], len(k), k))
    else:
        lemma = tu.tr_lower(word)
    passive = any("Pass" in p.morphemes and "Imp" not in p.morphemes for p in ps)
    participle = any("PresPart" in p.morphemes for p in ps)
    verb = any(finite(p.morphemes) for p in ps)
    return lemma, passive, participle, verb


def analyze(text, sentences):
    """Figures for masked text and its sentence spans.

    passive_ratio and verb_final_ratio are shares of sentences; participle_ratio is the
    share of words with an -(y)An participle reading. MATTR, MTLD and Yule's K run on lemmas.
    """
    an = _get()
    cache = {}
    lemmas = []
    participles = verb_final = passive = counted = 0
    for s, e in sentences:
        feats = []
        for w in tu.words(text[s:e]):
            if w not in cache:
                cache[w] = _features(an, w)
            feats.append(cache[w])
        if not feats:
            continue
        counted += 1
        lemmas.extend(f[0] for f in feats)
        participles += sum(1 for f in feats if f[2])
        verb_final += feats[-1][3]
        passive += any(f[1] for f in feats)
    return {
        "analyzer": "zeyrek",
        "sentences": counted,
        "words": len(lemmas),
        "passive_ratio": round(passive / float(counted), 3) if counted else 0.0,
        "participle_ratio": round(participles / float(len(lemmas)), 3) if lemmas else 0.0,
        "verb_final_ratio": round(verb_final / float(counted), 3) if counted else 0.0,
        "mattr": round(mattr(lemmas), 3),
        "mtld": round(mtld(lemmas), 1),
        "yules_k": round(yules_k(lemmas), 1),
    }


def mattr(tokens, window=MATTR_WINDOW):
    """Moving-average type-token ratio (Covington and McFall 2010). Plain TTR when the
    text is not longer than the window."""
    n = len(tokens)
    if not n:
        return 0.0
    if n <= window:
        return len(set(tokens)) / float(n)
    counts = Counter(tokens[:window])
    total = len(counts)
    for i in range(window, n):
        old = tokens[i - window]
        counts[old] -= 1
        if not counts[old]:
            del counts[old]
        counts[tokens[i]] += 1
        total += len(counts)
    return total / float(window * (n - window + 1))


def _mtld_pass(tokens, ttr):
    factors = 0.0
    types = set()
    count = 0
    for t in tokens:
        count += 1
        types.add(t)
        if len(types) / float(count) <= ttr:
            factors += 1
            types = set()
            count = 0
    if count:
        factors += (1 - len(types) / float(count)) / (1 - ttr)
    return len(tokens) / factors if factors else float(len(tokens))


def mtld(tokens, ttr=MTLD_TTR):
    """Measure of textual lexical diversity (McCarthy and Jarvis 2010): the mean of a
    forward and a backward pass."""
    if not tokens:
        return 0.0
    return (_mtld_pass(tokens, ttr) + _mtld_pass(tokens[::-1], ttr)) / 2.0


def yules_k(tokens):
    """Yule's K: 10^4 * (sum of i^2 * V_i - N) / N^2, V_i the number of types seen i times."""
    n = len(tokens)
    if not n:
        return 0.0
    spectrum = Counter(Counter(tokens).values())
    return 10000.0 * (sum(i * i * v for i, v in spectrum.items()) - n) / (n * n)
