"""English text statistics: sentence length and the density figures of the wordy-phrase
rules. The layout follows yontu's metrics.stats; there is no readability score and no
genre, so tur is always None."""
from yontu.textutil import nfc

from . import engine, lang_en, profiles_en

PER300_RULES = ("EAI-01", "EDN-01", "EDN-02", "EDN-03", "EDN-04", "EDN-05")


def _mean(xs):
    return sum(xs) / float(len(xs)) if xs else 0.0


def _stdev(xs):
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def stats(text, register=None, filename=None):
    """Figures for the English sentences of text, with the band of the resolved register."""
    raw = nfc(text).replace("\r\n", "\n")
    reg, how = profiles_en.resolve(register, raw, filename)
    if reg == "commit":
        raw = engine._strip_git_comments(raw)  # as engine.lint does
    ctx = engine.Context(raw, reg, {})
    lens = [n for n in (len(lang_en.words(ctx.text[s:e])) for s, e in ctx.sentences) if n]
    regd = profiles_en.register_data(reg)
    out = {
        "register": reg,
        "tur": None,
        "detected_by": how,
        "words": ctx.nwords,
        "sentences": len(lens),
        "paragraphs": len(ctx.paragraphs),
        "sentence_mean": round(_mean(lens), 1),
        "sentence_stdev": round(_stdev(lens), 1),
        "sentence_max": max(lens) if lens else 0,
        "per300": {},
        "band": {"sentence_words": regd.get("sentence_words"), "sentence_max": regd.get("sentence_max")},
    }
    limit = out["band"]["sentence_max"]
    out["long_sentences"] = sum(1 for n in lens if limit and n > limit)
    for rid in PER300_RULES:
        n = len(engine.rule_by_id(rid).regex.findall(ctx.low))
        out["per300"][rid] = round(n * 300.0 / ctx.nwords, 2) if ctx.nwords else 0.0
    return out
