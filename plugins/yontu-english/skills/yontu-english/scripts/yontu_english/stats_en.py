"""English text statistics: sentence length and the density figures of the wordy-phrase
rules. The layout follows yontu's metrics.stats, with genre in place of tur; there is no
readability score."""
from yontu.textutil import nfc

from . import engine, lang_en, ozel_en, profiles_en

PER300_RULES = ("EAI-01", "EDN-01", "EDN-02", "EDN-03", "EDN-04", "EDN-05")


def _mean(xs):
    return sum(xs) / float(len(xs)) if xs else 0.0


def _stdev(xs):
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def stats(text, register=None, filename=None, genre=None):
    """Figures for the English sentences of text, with the band of the resolved genre,
    or of its register where the genre sets none."""
    raw = nfc(text).replace("\r\n", "\n")
    reg, genre, how = profiles_en.resolve(register, raw, filename, genre)
    if engine.is_commit_message(genre, filename):
        raw = engine._strip_git_comments(raw)  # as engine.lint does
    ctx = engine.Context(raw, reg, {}, genre)
    lens = [n for n in (len(lang_en.words(ctx.text[s:e])) for s, e in ctx.sentences) if n]
    band = dict((k, ozel_en._band(ctx, k)) for k in ("sentence_words", "sentence_max"))
    out = {
        "register": reg,
        "genre": genre,
        "detected_by": how,
        "words": ctx.nwords,
        "sentences": len(lens),
        "paragraphs": len(ctx.paragraphs),
        "sentence_mean": round(_mean(lens), 1),
        "sentence_stdev": round(_stdev(lens), 1),
        "sentence_max": max(lens) if lens else 0,
        "per300": {},
        "band": band,
    }
    limit = out["band"]["sentence_max"]
    out["long_sentences"] = sum(1 for n in lens if limit and n > limit)
    for rid in PER300_RULES:
        n = len(engine.rule_by_id(rid).regex.findall(ctx.low))
        out["per300"][rid] = round(n * 300.0 / ctx.nwords, 2) if ctx.nwords else 0.0
    return out
