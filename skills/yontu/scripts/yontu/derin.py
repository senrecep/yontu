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


def _features(an, word):
    """(lemma, passive, participle, verb) for one word.

    shortcut: zeyrek does not disambiguate or rank its readings. Two kinds of reading
    are dropped first: the -lA(n) "Acquire" derivation zeyrek offers for almost any noun
    (gelen as ge+lAn, imperative) and, for passive, imperatives (alın, yolun). Then:
    - passive and participle count when any reading has them;
    - verb holds only when every reading is verbal (a verb, or built on a verb root, as
      gerekir and gidilecek are), so a noun with a verb homograph (güller, barış, kaya)
      is not a verb; this errs low on words like olur and açın;
    - the lemma is the one most readings share, then the shortest, then the first in
      alphabetical order; verb lemmas end in -mAk, so a tie goes to the noun (sonuçlar
      gives sonuç, not sonuçlamak).
    Upgrade to a disambiguator if the false positive measurement in ROADMAP.md shows
    the readings still mislead.
    """
    ps = [p for p in an.analyze_word(word) if p.pos != "Unk" and "Acquire" not in p.morphemes]
    if word[:1].islower():  # a lowercase word is not a proper noun
        ps = [p for p in ps if not p.lemma[:1].isupper()] or ps
    if ps:
        counts = Counter(p.lemma for p in ps)
        lemma = min(counts, key=lambda k: (-counts[k], len(k), k))
    else:
        lemma = word
    passive = any("Pass" in p.morphemes and "Imp" not in p.morphemes for p in ps)
    participle = any("PresPart" in p.morphemes for p in ps)
    verb = bool(ps) and all(p.pos == "Verb" or p.morphemes[:1] == ["Verb"] for p in ps)
    return tu.tr_lower(lemma), passive, participle, verb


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
