"""Label accuracy of lang-report on project-written fixtures, sentence by sentence
(plan 05 step 12, the default of decision 9, not yet confirmed). The gold labels below were written by hand from
reading each sentence, not copied from the classifier. docs/calibration.md reports
the numbers this test pins."""
import glob
import io
import os
import unittest

from ortak import FIX, ROOT, engine

# gold per sentence: tr, en, or mixed (an English sentence that carries Turkish words,
# or the reverse, where the Turkish rules must still run)
GOLD = {
    "karisik/belirsiz-ai.md": {"Fix it, [Ad Soyad].": "en"},
    "karisik/belirsiz-tdk.md": {"Fix the orjinal one.": "en"},
    "karisik/en-tr-alinti.md": {
        "# Release checklist": "en",
        "Before you tag a release, run the full test suite on a clean checkout and read the "
        "changelog once more.": "en",
        "The release script stops when the working tree has local changes, so commit or drop "
        "them first.": "en",
        "Our Turkish reviewer left one note in the pull request: Bu bölümde herşey yolunda, "
        "yalnızca tarih eksik.": "mixed",
        "We added the date and merged the branch after the checks were green.": "en"},
    "karisik/en-tr-karisik.md": {
        "# Deploy notes": "en",
        "The deploy job writes herşey yolunda to the log even when the health check fails, so "
        "read the exit code instead.": "mixed"},
    "karisik/kisa-belirsiz.md": {"Kubernetes pods crashed again.": "en"},
    "karisik/tr-en-belirsiz.md": {
        "Bu PR pipeline'da cache'i temizliyor, herşey yolunda.": "tr",
        "The deploy script will run if the build is green and we have the token.": "en",
        "Fix the orjinal one.": "en"},
    "karisik/tr-en-capraz.md": {
        "Müşteriye giden yanıtın sonuna yine I hope this helps yazmışız, herşey için bunu "
        "kaldıralım.": "tr",
        "The release script stops when the working tree has local changes.": "en",
        "Please fix the orjinal config before you tag the release.": "en",
        "I hope this helps!": "en"},
    "karisik/tr-en-kanca.md": {
        "Toplantı notlarını ekledik, herşey yolunda görünüyor.": "tr",
        "I hope this helps!": "en",
        "Let me know if you need anything else.": "en"},
    "karisik/tr-en-tdk.md": {
        "Bu PR pipeline'da cache'i temizliyor, herşey yolunda.": "tr",
        "The deploy script will run if the build is green and we have the token.": "en"},
    "karisik/tr-terimli.md": {
        "# Sürüm notu": "tr",
        "Bu sprintte deploy pipeline'ını sadeleştirdik.": "tr",
        "Artık her merge request için staging ortamında smoke test çalışıyor, sonuç Slack "
        "kanalına düşüyor.": "tr",
        "Cache katmanında TTL değerini on beş dakikaya indirdik, çünkü eski değer feature flag "
        "değişikliklerini geç gösteriyordu.": "tr",
        "Rollback adımı hâlâ elle yapılıyor.": "tr",
        "Onu da bir sonraki sprintte script'e bağlayacağız.": "tr",
        "And the rest.": "en"},
    "../../tests_en/fixtures/sadakat-karisik/karisik-1.txt": {
        "# karışık sadakat çifti · docs": "tr",
        "=== önce\nToplantıda beş madde konuştuk ve notları paylaştık.": "tr",
        "We will not ship the beta before the security review is done.": "en",
        "=== sonra\nToplantıda altı madde konuştuk ve notları paylaştık.": "tr",
        "We will ship the beta before the security review is done.": "en"},
}

# the numbers docs/calibration.md reports; update both together
UNITS, EN_UNITS, EN_AS_TR, UNKNOWN = 34, 19, 3, 3
INSAN_UNITS = 471


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def labelled(rel):
    text = read(os.path.join(FIX, rel))
    return [(text[s["start"]:s["end"]], s["lang"]) for s in engine.lang_report(text)["spans"]]


class Etiket(unittest.TestCase):
    def test_every_mixed_fixture_has_gold(self):
        names = set("karisik/" + os.path.basename(p)
                    for p in glob.glob(os.path.join(FIX, "karisik", "*.md")))
        self.assertEqual(names, set(k for k in GOLD if k.startswith("karisik/")))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "tests_en", "fixtures",
                                                    "sadakat-karisik", "karisik-1.txt")))

    def test_rates(self):
        units = en_units = en_as_tr = unknown = 0
        for rel, gold in sorted(GOLD.items()):
            got = labelled(rel)
            self.assertEqual(set(s for s, _ in got), set(gold), rel)  # same sentences
            for sentence, lang in got:
                units += 1
                unknown += lang == "unknown"
                if gold[sentence] == "en":
                    en_units += 1
                    en_as_tr += lang in ("tr", "mixed")
                else:  # default of decision 9: a sentence that holds Turkish is never labelled en
                    self.assertNotEqual(lang, "en", (rel, sentence))
        self.assertEqual((units, en_units, en_as_tr, unknown), (UNITS, EN_UNITS, EN_AS_TR, UNKNOWN))

    def test_human_turkish_is_never_english(self):
        units = 0
        for path in sorted(glob.glob(os.path.join(FIX, "insan", "*.md"))):
            for sentence, lang in labelled(os.path.relpath(path, FIX)):
                units += 1
                self.assertNotIn(lang, ("en", "unknown"), (os.path.basename(path), sentence))
        self.assertEqual(units, INSAN_UNITS)


if __name__ == "__main__":
    unittest.main()
