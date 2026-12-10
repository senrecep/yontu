"""Fidelity gate: compare(old, new)."""
import unittest

from ortak import fidelity, sadakat


def found(old, new):
    return [f["id"] for f in fidelity.compare(old, new)["findings"]]


def items(old, new, fid):
    return [f.get("item") for f in fidelity.compare(old, new)["findings"] if f["id"] == fid]


class TestAdded(unittest.TestCase):
    def test_new_number(self):
        self.assertIn("14.00", items("Toplantı yarın.", "Toplantı yarın 14.00'te.", "SD-01"))

    def test_number_counted_per_occurrence(self):
        # a number word of the old text ("dört gözle") does not cover a new digit 4
        res = fidelity.compare("Ekip dört gözle bekledi. Hata oranı düştü.",
                               "Ekip dört gözle bekledi. Hata oranı yüzde 4'e düştü.")
        self.assertIn(("SD-01", "error"), [(f["id"], f["level"]) for f in res["findings"]])
        # the old text already says 3 in digits: a second 3 is a warning, not an error
        res = fidelity.compare("Ekipte 3 kişi var. Bütçe arttı.", "Ekipte 3 kişi var. Bütçe 3 kat arttı.")
        self.assertEqual([(f["id"], f["level"]) for f in res["findings"]], [("SD-01", "warning")])
        removed = items("Ekip dört gözle bekledi. İki depo açıldı. Oran yüzde 4'ten 2'ye indi. Ara verdik.",
                        "Ekip dört gözle bekledi. İki depo açıldı. Ara verdik.", "SD-06")
        self.assertEqual(sorted(removed), ["2", "4"])
        self.assertEqual(found("Ekipte üç kişi var.", "Ekipte 3 kişi var."), [])
        self.assertEqual(found("1.500 kişi geldi, sonra 1500 kişi.", "1500 kişi geldi, sonra 1.500 kişi."), [])
        # a day of a date is a number in digits too: "ayın 3'ü" restates "3 Mart"
        self.assertEqual(found("Ödeme 3 Mart'ta yapılır.", "Ödeme ayın 3'ünde yapılır."), ["SD-06"])
        # "dört gözle" is an idiom, not a number: AI-B16's own rewrite drops it
        self.assertEqual(found("Dönüşünüzü dört gözle bekliyorum.", "Dönüşünüzü bekliyorum."), [])

    def test_new_date(self):
        res = fidelity.compare("Sürüm çıktı.", "Sürüm 12 Mart 2024'te çıktı.")
        self.assertIn("SD-02", [f["id"] for f in res["findings"]])
        self.assertGreaterEqual(res["errors"], 1)

    def test_changed_day_inside_a_year(self):
        # "4" geçiyor ama "2024" içinde: yeni gün yine yeni tarihtir
        res = fidelity.compare("Sürüm 3 Mart 2024'te çıktı.", "Sürüm 4 Mart 2024'te çıktı.")
        self.assertIn(("SD-02", "error"), [(f["id"], f["level"]) for f in res["findings"]])
        self.assertEqual(fidelity.compare("Sürüm 3 Mart 2024'te çıktı.", "Sürüm 3 Mart 2024'te yayımlandı.")["errors"], 0)

    def test_weekday(self):
        # a day with a suffix and no apostrophe is the same day; a changed day is a new date
        self.assertEqual(found("Toplantı Pazartesi'ye ertelendi.", "Toplantı pazartesiye ertelendi."), [])
        self.assertIn(("SD-02", "error"), [(f["id"], f["level"]) for f in
                                           fidelity.compare("Toplantı pazartesiye kaldı.", "Toplantı salıya kaldı.")["findings"]])

    def test_number_words_with_a_suffix_or_half(self):
        # "ikisi" says 2 already; "iki buçuk" is 2,5
        self.assertEqual(found("İkisi de geldi.", "İki kişi de geldi."), [])
        self.assertNotIn("SD-01", found("2,5 saat sürdü.", "İki buçuk saat sürdü."))
        self.assertIn("SD-01", found("Ekip geldi.", "Üç kişi geldi."))

    def test_many_new_names_stay_fast(self):
        import itertools
        import time
        words = ["bu X" + "".join(p) for p in itertools.product("abcdefghijklmnoprstuvyz", repeat=3)]
        t = time.time()
        fidelity.compare("bu.", " ".join(words)[:49000] + ".")
        self.assertLess(time.time() - t, 10)  # one search per name over the whole text took 40 s

    def test_new_url(self):
        self.assertIn("https://ornek.com",
                      items("Belgeye bakın.", "Belgeye https://ornek.com adresinden bakın.", "SD-03"))

    def test_new_code(self):
        self.assertIn("npm test", items("Testleri çalıştırın.", "Testleri `npm test` ile çalıştırın.", "SD-04"))

    def test_new_name(self):
        got = items("Rapor hazırlandı.", "Rapor Ahmet Yılmaz tarafından hazırlandı.", "SD-05")
        self.assertEqual(got, ["Ahmet Yılmaz"])  # one insertion, one finding

    def test_title_and_name_are_one_finding(self):
        got = items("Toplantıya katıldı.", "Toplantıya Genel Müdür Aylin Hanım katıldı.", "SD-05")
        self.assertEqual(got, ["Genel Müdür Aylin Hanım"])
        got = items("Toplantıya katıldı.", "Toplantıya Aylin ve Mert katıldı.", "SD-05")
        self.assertEqual(sorted(got), ["Aylin", "Mert"])
        got = items("Toplantı yapıldı.", "Toplantı yapıldı. Ahmet Yılmaz katıldı.", "SD-05")
        self.assertEqual(got, ["Ahmet Yılmaz"])  # the sentence-initial first name joins the run
        got = items("Toplantı yapıldı.", "Toplantıya Serkan Bulut katıldı.", "SD-05")
        self.assertEqual(got, ["Serkan Bulut"])  # a sentence opener that is not a name stays out

    def test_name_in_a_title_case_line(self):
        # a signature line or a short sentence in Title Case: listed names and the word after a
        # listed first name still count; a rewritten # heading stays silent
        got = items("İyi çalışmalar,\nOperasyon Direktörlüğü",
                    "İyi çalışmalar,\nOperasyon Direktörü Ahmet Aydın", "SD-05")
        self.assertEqual(got, ["Ahmet Aydın"])
        self.assertEqual(items("Depo Gebze'de.", "Depo Gebze Tuzla'da.", "SD-05"), ["Tuzla"])
        self.assertEqual(found("## Sektörün Lideri Çığır Açan Adım\n\nMetin.",
                               "## Sektörde Yeni Bir Adım\n\nMetin."), [])
        self.assertNotIn("SD-05", found("## Peki Bu Neden Önemli?\n\nMetin.", "## Peki Bu Neden Gerekli?\n\nMetin."))
        # a list item or a plain line is no heading: a company added to it is a new name
        self.assertEqual(items("- Ürün Tanıtımı", "- Ürün Tanıtımı Acme Holding Ortaklığı", "SD-05"),
                         ["Acme Holding Ortaklığı"])

    def test_listed_name_at_sentence_start(self):
        self.assertEqual(items("Rapor hazır.", "Rapor hazır. Gebze deposu onayladı.", "SD-05"), ["Gebze"])
        # a listed name that is also a common word (Metin) is not taken for a name there
        self.assertEqual(found("Rapor kısa.", "Rapor kısa. Metin de sade."), [])

    def test_placeholder_is_no_name(self):
        self.assertEqual(found("Toplantı yapılacak.", "Toplantı [Tarih] günü yapılacak."), [])

    def test_name_is_not_negation(self):
        self.assertNotIn("SD-07", found("Rapor hazırlandı.", "Rapor Ahmet Yılmaz tarafından hazırlandı."))

    def test_added_items_are_errors(self):
        res = fidelity.compare("Rapor hazırlandı.", "Rapor Ahmet tarafından 3 günde hazırlandı.")
        self.assertEqual(res["errors"], 2)


class TestChanged(unittest.TestCase):
    def test_removed_items_warn(self):
        res = fidelity.compare("Rapor 5 sayfa, Ahmet hazırladı.", "Rapor hazır.")
        self.assertEqual(sorted(f.get("item") for f in res["findings"] if f["id"] == "SD-06"),
                         ["5", "Ahmet"])
        self.assertEqual(res["errors"], 0)

    def test_negation(self):
        self.assertIn("SD-07", found("Bu yöntem işe yarar.", "Bu yöntem işe yaramaz."))
        self.assertIn("SD-07", found("Gelir.", "Gelmez."))

    def test_modality(self):
        self.assertIn("SD-08", found("Bu yöntem işe yarayabilir.", "Bu yöntem işe yaramalı."))

    def test_feel_free_is_an_invitation(self):
        # yontu's own AI-B15 suggestion: "çekinmeyin" says "you may", like "-abilirsiniz"
        self.assertEqual(found("Bana sormaktan çekinmeyin.", "Bana yazabilirsiniz."), [])
        self.assertEqual(found("Çekinmeden sorun.", "Sorabilirsiniz."), [])
        self.assertIn("SD-07", found("Hiç çekinmedi.", "Rahatça davrandı."))
        # or a plain imperative, as AI-B15 suggests; a real "you may" lost still warns
        self.assertEqual(found("Sorularınızı iletmekten çekinmeyin.", "Sorunuz olursa yazın."), [])
        self.assertIn("SD-08", found("Gelebilirsiniz. Çekinmeyin.", "Gelin. Yazın."))

    def test_deleted_frame_keeps_modality(self):
        # AI-A8 and AI-B13 frames that yontu asks to delete carry no modality or negation of the claim
        self.assertEqual(found("Unutulmamalıdır ki eski barkodlar geçerlidir.", "Eski barkodlar geçerlidir."), [])
        self.assertEqual(found("Sistem sadece hızlı değil, aynı zamanda ucuz.", "Sistem hem hızlı hem ucuz."), [])

    def test_negation_moved_between_sentences(self):
        self.assertIn("SD-07", found("A geldi. Bu iş olmaz. Kargo gelir.", "A geldi. Bu iş olur. Kargo gelmez."))
        # two sentences that only swap places move nothing
        self.assertEqual(found("Kargo yarın gelmeyecek. Fatura e-postayla gidecek.",
                               "Fatura e-postayla gidecek. Kargo yarın gelmeyecek."), [])
        self.assertEqual(found("Bu olabilir. Bu olmaz.", "Bu olmaz. Bu olabilir."), [])

    def test_evidence_ladder(self):
        self.assertIn("SD-09", found("Veriler bunu düşündürüyor.", "Veriler bunu kanıtlıyor."))

    def test_first_person(self):
        self.assertIn("SD-10", found("Rapor hazırlandı.", "Raporu ben hazırladım."))

    def test_new_cause(self):
        self.assertIn("SD-11", found("Satışlar düştü.", "Satışlar düştü, çünkü fiyatlar arttı."))

    def test_spelling_fix_adds_no_marker(self):
        # a misspelling map fix (YZ-03 çünki, YZ-01 diğil, BK-02 hiç bir) is no new cause or negation
        for old, new in (("Gelmedi çünki hastaydı.", "Gelmedi çünkü hastaydı."),
                         ("Çünki öyle.", "Çünkü öyle."),
                         ("Bu doğru diğil.", "Bu doğru değil."),
                         ("Hiç bir şey yok.", "Hiçbir şey yok.")):
            self.assertEqual(fidelity.compare(old, new)["findings"], [], new)
        self.assertIn("SD-11", found("Gelmedi.", "Gelmedi çünkü hastaydı."))

    def test_changes_are_warnings(self):
        for old, new in (("Bu yöntem işe yarar.", "Bu yöntem işe yaramaz."),
                         ("Veriler bunu düşündürüyor.", "Veriler bunu kanıtlıyor."),
                         ("Satışlar düştü.", "Satışlar düştü, çünkü fiyatlar arttı.")):
            self.assertEqual(fidelity.compare(old, new)["errors"], 0, new)


class TestEquivalent(unittest.TestCase):
    def test_identical(self):
        text = "Bu iş önemli. Çok önemli. Ahmet 3 gün sonra, 12 Mart'ta gelecek."
        self.assertEqual(fidelity.compare(text, text)["findings"], [])

    def test_number_formats(self):
        self.assertEqual(found("Ödeme 1.500 TL.", "Ödeme 1500 TL."), [])

    def test_list_markers(self):
        self.assertEqual(found("1. Adım\n2. Adım", "Adım\nAdım"), [])

    def test_apostrophe_variants(self):
        self.assertEqual(found("Şirketi'ndeki çalışanlar", "Şirketindeki çalışanlar"), [])

    def test_reported_speech(self):
        self.assertEqual(found("Dedi ki geleceğim.", "\"Geleceğim\" dedi."), [])

    def test_empty(self):
        self.assertEqual(fidelity.compare("", "")["findings"], [])


class TestFixtures(unittest.TestCase):
    def test_pairs_have_no_errors(self):
        pairs = sadakat()
        self.assertGreaterEqual(len(pairs), 40)
        for name, _reg, once, sonra in pairs:
            res = fidelity.compare(once, sonra)
            self.assertEqual(res["errors"], 0, (name, [f for f in res["findings"] if f["level"] == "error"]))


if __name__ == "__main__":
    unittest.main()
