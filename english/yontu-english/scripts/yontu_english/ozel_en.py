"""English builtin rules. Each one is a deliberate copy of a function in
skills/yontu/scripts/yontu/ozel.py at f93bb31, with English letters, words and messages;
yontu.ozel is not on the allowlist. tests_en/test_ozel_en.py keeps each copy in step
with its Turkish original. Copied: sentence_band, sentence_max, burstiness,
mixed_quotes, short_sentence_share and their helpers _prose_sentences, _not_prose, _band
(the genre stands in for yontu's tür profile).
The English unit filter runs in engine.Context, so there is no English-sentence test here."""
import math
import re

from . import lang_en


def _sent_words(ctx, span):
    return lang_en.words(ctx.text[span[0]:span[1]])


def _prose_sentences(ctx, units=False):
    """(start, end, words) of running-text sentences. units=True keeps headings and labels,
    for rules that only need them in the denominator."""
    out, bare = [], []
    for s, e in ctx.sentences:
        line_start = ctx.text.rfind("\n", 0, s) + 1
        prefix = ctx.text[line_start:s + 4]
        if re.match(r"^\s*(?:#|[-*+•]\s|\d+[.)]\s|\|)", prefix):
            continue
        ws = _sent_words(ctx, (s, e))
        if not ws:
            continue
        kind = None if units else _not_prose(ctx.text[s:e], ws)
        if not kind:
            out.append((s, e, len(ws)))
        elif kind == "bare":
            bare.append((s, e, len(ws)))
    # a text made only of short lines without end punctuation (a commit subject) is its own prose
    return out or bare


_LABEL = re.compile(r"^\s*[" + lang_en.UPPER + r"][" + lang_en.LETTERS + r"]*(?:\s+[" + lang_en.LETTERS + r"]+)?\s*:")


def _not_prose(body, ws):
    """A heading without end punctuation, a short label line (Status: done.) and a list of
    ids joined with a middle dot are not sentences of running text."""
    body = body.strip()
    if _LABEL.match(body) and len(ws) <= 5:
        return "label"
    if body.count("·") >= 2:
        return "ids"
    if not re.search("[.!?…][\"”’)»]*$", body) and len(ws) <= 12 and "\n" not in body:
        return "bare"
    return None


def _band(ctx, key):
    if ctx.genre_data.get(key) is not None:
        return ctx.genre_data.get(key)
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
               "message": "Average sentence is %.1f words; the target for this register is %d-%d." % (avg, lo, hi)}


def sentence_max(rule, ctx):
    limit = _band(ctx, "sentence_max")
    if not limit:
        return
    long_ = [(s, e, n) for s, e, n in _prose_sentences(ctx) if n > limit]
    if len(long_) >= rule.get("min", 2):
        s, e, n = long_[0]
        yield {"start": s, "end": min(e, s + 60),
               "message": "%d sentences are longer than %d words (longest %d)." % (
                   len(long_), limit, max(x[2] for x in long_))}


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
               "message": "Sentence lengths are very even (coefficient of variation %.2f)." % cv}


def mixed_quotes(rule, ctx):
    t = ctx.text
    # a pair with no letter inside (“ ”) names the glyphs, it does not quote anything
    # the first class excludes \w and the opening mark, so the search stays linear in t
    straight = re.search(r"\"[^\"\w\n]*\w[^\"\n]*\"", t)
    curly = re.search(r"“[^“”\w\n]*\w[^“”\n]*”", t)
    apo_s = re.search(r"[" + lang_en.LETTERS + r"0-9]'[" + lang_en.LOWER + r"]", t)
    apo_c = re.search(r"[" + lang_en.LETTERS + r"0-9]’[" + lang_en.LOWER + r"]", t)
    hit = None
    if straight and curly:
        hit = curly
    elif apo_s and apo_c:
        hit = apo_c
    if hit:
        yield {"start": hit.start(), "end": hit.end()}


# a code label (A1 Overstated importance.) or a quoted form ("You".) is not a clipped sentence
_SHORT_NOT_STYLE = re.compile(r"^\s*(?:[A-Z]\d+[A-Z]?\s|[\"“'‘«][^\"”'’»]*[\"”'’»][.!?…]?\s*$)")


def short_sentence_share(rule, ctx):
    sents = _prose_sentences(ctx, units=True)
    if len(sents) < rule.get("min_sentences", 5):
        return
    short = [x for x in sents if x[2] <= rule.get("max_words", 3)
             and not _SHORT_NOT_STYLE.match(ctx.text[x[0]:x[1]])
             and not _not_prose(ctx.text[x[0]:x[1]], _sent_words(ctx, x[:2]))]
    share = len(short) / float(len(sents))
    if share > rule.get("threshold", 0.2):
        s, e, _ = short[0]
        yield {"start": s, "end": e,
               "message": "%s (%d%%)" % (rule.get("message", ""), round(share * 100))}
