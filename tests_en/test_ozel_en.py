"""ozel_en: each English builtin and its Turkish original fire on the same shape of text.

The Turkish engine is imported here, in a test, not in the package; tests_en/test_paket.py
checks only the package. Each English rule takes its parameters from the Turkish rule."""
import unittest

import ortak_en  # noqa: F401  (sets sys.path)
from yontu import engine as tr_engine
from yontu_english import engine

TR_POOL = ("bu araç her gün yeni dosyaları okur ve sonuçları kısa bir rapor olarak ekibe "
           "gönderir ama eski kayıtları da saklar").split()
EN_POOL = ("the tool reads new files every day and sends the results to the team as a "
           "short report but keeps old records too").split()
PARAMS = ("builtin", "kind", "threshold", "min_mean", "min_sentences", "max_words", "min", "tolerance")

# English builtin, Turkish rule, Turkish register with a band, English register with a band
PAIRS = (
    ("sentence_band", "ST-01", "teknik", "docs"),
    ("sentence_max", "ST-02", "teknik", "docs"),
    ("burstiness", "AI-C4", "teknik", "docs"),
    ("short_sentence_share", "AI-C18", "teknik", "docs"),
    ("mixed_quotes", "ST-11", "teknik", "docs"),
)


def sentence(pool, n, start=0):
    ws = [pool[(start + i) % len(pool)] for i in range(n)]
    return " ".join(ws)[0].upper() + " ".join(ws)[1:] + "."


def text(pool, lengths):
    return " ".join(sentence(pool, n, i * 3) for i, n in enumerate(lengths)) + "\n"


def quotes(lang):
    if lang == "tr":
        return ('Ekip raporu her sabah okur ve "hazır" yazan satırları ayırır. Sonra “bekliyor” '
                'yazan satırları ayrı bir listeye taşır ve akşam yeniden bakar.\n')
    return ('The team reads the report every morning and marks the lines that say "ready". Then it '
            'moves the lines that say “waiting” to a separate list and checks them again at night.\n')


def plain_quotes(lang):
    return quotes(lang).replace("“", '"').replace("”", '"')


# (builtin, positive lengths or text maker, negative lengths or text maker)
CASES = {
    "sentence_band": ([5] * 11, [12, 14, 11, 13, 12]),
    "sentence_max": ([45, 12, 46, 10], [20, 12, 22, 10]),
    "burstiness": ([20] * 10, [6, 34, 9, 30, 12, 40, 7, 28, 10, 36]),
    "short_sentence_share": ([3, 12, 2, 14, 3, 11, 2, 13], [9, 12, 8, 14, 10, 11, 9, 13]),
    "mixed_quotes": (quotes, plain_quotes),
}


def make(case, lang):
    pool = TR_POOL if lang == "tr" else EN_POOL
    return case(lang) if callable(case) else text(pool, case)


def en_fires(builtin, tr_id, reg, body):
    d = dict((k, v) for k, v in tr_engine.rule_by_id(tr_id).d.items() if k in PARAMS)
    d.update({"id": "EBI-" + builtin, "layer": "style", "level": "info", "evidence": "hipotez",
              "message": "test"})
    saved = engine._rules_cache
    engine._rules_cache = [engine.Rule(d)]
    try:
        return d["id"] in [f["id"] for f in engine.lint(body, register=reg)["findings"]]
    finally:
        engine._rules_cache = saved


def tr_fires(tr_id, reg, body):
    cfg = {"enable": [tr_id], "rules": {tr_id: "on"}}
    return tr_id in [f["id"] for f in tr_engine.lint(body, register=reg, config=cfg)["findings"]]


def _parity(builtin, tr_id, tr_reg, en_reg):
    def test(self):
        pos, neg = CASES[builtin]
        for kind, case, want in (("pos", pos, True), ("neg", neg, False)):
            self.assertEqual(tr_fires(tr_id, tr_reg, make(case, "tr")), want, (tr_id, kind))
            self.assertEqual(en_fires(builtin, tr_id, en_reg, make(case, "en")), want, (builtin, kind))
    return test


class Eslik(unittest.TestCase):
    """One parity test per copied builtin."""

    def test_band_builtins_are_silent_without_a_band(self):
        for builtin, tr_id in (("sentence_band", "ST-01"), ("sentence_max", "ST-02")):
            self.assertFalse(en_fires(builtin, tr_id, "blog", make(CASES[builtin][0], "en")), builtin)

    def test_messages_are_english(self):
        saved = engine._rules_cache
        engine._rules_cache = [engine.Rule({"id": "E", "layer": "style", "kind": "builtin",
                                            "builtin": "sentence_band", "evidence": "hipotez"})]
        try:
            f = engine.lint(make(CASES["sentence_band"][0], "en"), register="docs")["findings"][0]
        finally:
            engine._rules_cache = saved
        self.assertRegex(f["message"], r"^Average sentence is \d+\.\d words; the target for this register is 8-24\.$")


for _b, _t, _tr, _en in PAIRS:
    setattr(Eslik, "test_parity_" + _b, _parity(_b, _t, _tr, _en))


if __name__ == "__main__":
    unittest.main()
