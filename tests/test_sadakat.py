"""Fidelity gate: fidelity.compare(old, new)."""
import re
import time
import unittest

from ortak import fidelity, sadakat

from yontu import anlam, anlam_tr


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


class TestMeaning(unittest.TestCase):
    """SD-17, SD-18, SD-19 and the extractor: every kind has a pair that reports and a near miss."""

    def check(self, reports, silent):
        for old, new, want in reports:
            res = fidelity.compare(old, new)["findings"]
            self.assertEqual([(f["id"], f["level"]) for f in res], want, (old, new, res))
        for old, new in silent:
            self.assertEqual(fidelity.compare(old, new)["findings"], [], (old, new))

    def test_rewordings(self):
        # each line was a false alarm once: the same value or meaning in another form
        for old, new in (
            ("Dersler 2 ya da 6 Haziran'da.", "Dersler 2 Haziran'da ya da 6 Haziran'da."),
            ("Fuar 2'den 6 Haziran'a kadar açık.", "Fuar 2 Haziran'dan 6 Haziran'a kadar açık."),
            ("Hem 3 hem 5 Mart'ta toplanırız.", "Hem 3 Mart'ta hem 5 Mart'ta toplanırız."),
            ("Tarih 2/6 Haziran.", "Tarih 2 Haziran/6 Haziran."),
            ("Etkinlik 2 Mart'ta başlar, Mart'ın 5'inde biter.", "Etkinlik 2 Mart'ta başlar, 5 Mart'ta biter."),
            ("Maaşlar 10-20 bin lira.", "Maaşlar 10.000-20.000 lira."),
            ("Salonda 5-10 bin kişi var.", "Salonda 5.000 ile 10.000 kişi var."),
            ("Beş ila on bin kişi geldi.", "5.000 ila 10.000 kişi geldi."),
            ("5.000 ila 10.000 kişi geldi.", "Beş ila on bin kişi geldi."),
            ("Toplam 5 km koştu.", "Toplam 5 kilometre koştu."),
            ("- 5 kilo un\n- 3 kilo şeker\n- 2 paket maya", "* 5 kilo un\n* 3 kilo şeker\n* 2 paket maya"),
            ("- bir\n- iki\n- üç", "1. bir\n2. iki\n3. üç"),
            ("Ayda 30 kilovatsaat harcar.", "Ayda 30 kWh harcar."),
            ("Gücü 5 kilovat.", "Gücü 5 kW."),
            ("Pil 5000 miliamper saat.", "Pil 5000 mAh."),
            ("Şişe 50 mililitre.", "Şişe 50 mL."),
            ("Ses 40 desibeli geçiyor.", "Ses 40 dB'yi geçiyor."),
            ("1. Karıştır.\n2. Pişir.\n3. Soğut.", "1. Karıştır.\n3. Soğut."),
            ("Ad: " + "_" * 120, "Ad: " + "_" * 110),
            ("Salonda 10 000 kişi vardı.", "Salonda 10.000 kişi vardı."),
            ("Salonda 10.000 kişi vardı.", "Salonda 10 000 kişi vardı."),
            ("Pakette 0,50 kg un var.", "Pakette 0,5 kg un var."),
            ("Yemek ocakta kaldı.", "Yemeği ocakta unuttu."),
            ("Yemek ocağın üstünde.", "Yemek ocakta."),
            ("12 yaşın altındaki çocuklar giremez.", "12 yaşından küçük çocuklar giremez."),
            ("Bu belge garanti teşkil etmemektedir.", "Bu belge garanti etmez."),
        ):
            self.assertEqual(fidelity.compare(old, new)["findings"], [], (old, new))
        for old, new in (
            ("README dosyasını okuyun.", "README.md dosyasını okuyun."),
            ("30 dakika sürer.", "Yarım saat sürer."),
            ("Bir hafta sürer.", "Yedi gün sürer."),
            ("500 gram un alın.", "Yarım kilo un alın."),
            ("Fiyat iki katına çıkana kadar bekledi.", "Fiyat ikiye katlanana dek bekledi."),
        ):
            self.assertEqual(fidelity.compare(old, new)["errors"], 0, (old, new))

    def test_rewordings_that_change_a_value(self):
        for old, new, level in (
            ("Dersler 2 ve 6 Haziran'da.", "Dersler 2 Haziran'da ve 8 Haziran'da.", "error"),
            ("Fuar 3 Mart, sınav 20 Nisan'da.", "Fuar 20 Mart, sınav 3 Nisan'da.", "error"),
            ("2 Mart'ta 5 kişi geldi.", "5 Mart'ta 2 kişi geldi.", "error"),
            ("Maaşlar 10-20 bin lira.", "Maaşlar 10.000-30.000 lira.", "error"),
            ("Maaşlar 10-20 bin lira.", "Maaşlar 10-20 lira.", "warning"),
            ("Isı -5 derece.", "Isı 5 derece.", "warning"),
            ("Toplam 5 km koştu.", "Toplam 5 kilo koştu.", "warning"),
            ("Sınav martta.", "Sınav nisanda.", "error"),
            ("Sürüm 0.20 çıktı.", "Sürüm 0.2 çıktı.", "error"),
            ("Oku.", "config.yaml dosyasını oku.", "error"),
            ("5 gün sürer.", "On gün sürer.", "warning"),
            ("Belge garanti verir.", "Belge verir.", "warning"),
            ("Salonda 10 000 kişi vardı.", "Salonda 100.000 kişi vardı.", "error"),
            ("Yüzde beş arttı.", "Yüzde on arttı.", "error"),
            ("Pil 5 kWh.", "Pil 5 kW.", "warning"),
            ("Sistem hata vermemektedir.", "Sistem hata vermektedir.", "warning"),
        ):
            self.assertIn(level, [f["level"] for f in fidelity.compare(old, new)["findings"]], (old, new))

    def test_long_number_runs(self):
        for run in ("1-", "1."):  # took over 30 s for 50,000 characters
            old, start = run * 25000, time.time()
            fidelity.compare(old, old[:-200] + " x 9")
            self.assertLess(time.time() - start, 15)

    def test_long_texts(self):
        files = ["".join("f%d.%s ve " % (i, x) for i in range(8000)) for x in ("md", "txt")]
        for old, new in [("5 " * 50000, "5 Mart 2024'te 10 000 TL"), ("10 000 " * 14000, "10 000 " * 13990), files]:
            start = time.time()
            fidelity.compare(old, new)
            self.assertLess(time.time() - start, 20)

    def test_numbers_that_only_look_shared(self):
        for old, new in [
            ("Günde 2 500 mg tablet alın.", "Günde 2500 mg tablet alın."),
            ("Oda 101 102 boş.", "Oda 101102 boş."),
            ("Ayar config.yaml dosyasında, config anahtarında.", "Ayar config.json dosyasında, config anahtarında."),
        ]:
            self.assertIn("error", [f["level"] for f in fidelity.compare(old, new)["findings"]], old)
        self.check([], [
            ("IKI ILE ON BIN TL", "IKI ILE ON BIN TL"),
            ("Sürüm 3 ile 10 bin kullanıcı aldı.", "Sürüm 3 ile 10.000 kullanıcı aldı."),
            ("Plan 2 - 10 bin istek", "Plan 2: 10.000 istek"),
            ("Kira 12 500 TL.", "Kira 12.500 TL."),
        ])

    def test_scales_and_days_said_once(self):
        for old, new in (
                ("Sürüm 2 ile 2 milyon kişiye ulaştık.", "Sürüm 2 ile 2.000.000 kişiye ulaştık."),
                ("Madde 2 ile 5 bin lira ceza ve 2.000 lira harç.", "Madde 2 ile 5.000 lira ceza ve 2.000 lira harç."),
                ("10-20 bin kişi, 10 gün", "10.000-20.000 kişi, 10 gün"),
                ("Kayıt 3 Mart'ta açılır, 15'inde kapanır.", "Kayıt 3 Mart'ta açılır, 15 Mart'ta kapanır."),
                ("Fuar 5 Haziran Cuma başlar, 7 Pazar biter.", "Fuar 5 Haziran Cuma başlar, 7 Haziran Pazar biter."),
                ("Tarihler: 3 Mart, 10, 17", "Tarihler: 3 Mart, 10 Mart, 17 Mart")):
            for a, b in ((old, new), (new, old)):
                with self.subTest(old=a, new=b):
                    self.assertEqual(0, fidelity.compare(a, b)["errors"])
        self.assertTrue(fidelity.compare("3 Mart'ta açılır, 20 Nisan'da biter.", "20 Mart'ta açılır, 3 Nisan'da biter.")["errors"])

    def test_every_fence_and_quotation_is_kept(self):
        for old in ("```\na = 1\n  ```\nx = 10 000\n```", "````\n```\nx = 10 000\n```\n````", "> ```\n> x = 10 000\n> ```",
                    "`` a ` 10 000 `` kodu", "«10 000 kişi geldi» dedi.", "www.a.com/x?a=2,50 kg"):
            with self.subTest(old=old):
                self.assertTrue(fidelity.compare(old, old.replace("10 000", "10.000").replace("2,50", "2,5"))["findings"])

    def test_currency_of_a_respelled_amount(self):
        for old, new in (
                ("Kira 12.500,00 TL olarak belirlendi.", "Kira 12.500 dolar olarak belirlendi."),
                ("| Kira | 12.500,00 TL |", "| Kira | 12.500 EUR |"),
                ("Bütçe 10-20 bin TL.", "Bütçe 10.000-20.000 USD."),
                ("Bütçe 2-3 milyon euro.", "Bütçe 2.000.000-3.000.000 TL."),
                ("Ücret 10 bin-20 bin TL.", "Ücret 10 bin-20 bin USD.")):
            with self.subTest(old=old):
                self.assertIn("SD-17", [f["id"] for f in fidelity.compare(old, new)["findings"]])
        self.assertEqual([], fidelity.compare("Kira 12.500,00 TL.", "Kira 12.500 TL.")["findings"])

    def test_quotation_becomes_indirect_speech(self):
        for old, new in (
                ("Bakan \"10-20 bin konut yapacağız\" dedi.", "Bakan 10.000 ila 20.000 konut yapacaklarını söyledi."),
                ("Müdür \"fiyat 10 000 lira\" dedi.", "Müdür fiyatın 10.000 lira olduğunu söyledi."),
                ("Raporda \"5 ile 10 bin arasında kayıp\" yazıyor.", "Rapora göre kayıp 5.000 ile 10.000 arasında.")):
            for a, b in ((old, new), (new, old)):
                with self.subTest(old=a):
                    self.assertEqual(0, fidelity.compare(a, b)["errors"])

    def test_a_name_with_a_number_is_no_range(self):
        self.assertTrue(fidelity.compare("Sürüm 3 ile 5 milyon kullanıcıya ulaştık.",
                                         "3 milyon ile 5 milyon arasında kullanıcıya ulaştık.")["errors"])

    def test_code_and_quotations_stay_as_typed(self):
        for form in ("~~~\n%s\n~~~\n", "```\n%s\n", "- a\n\n  ```\n  %s\n  ```\n", "Dedi ki \"%s\"."):
            self.assertTrue(found(form % "x = 10 000 kg", form % "x = 10000 kg"), form)

    def test_thousands_are_not_decimals(self):
        self.check([("Bina 10.000 metrekare.", "Bina 10 metrekare.", [("SD-01", "error"), ("SD-06", "warning")])],
                   [("Bina 10.000 metrekare.", "Bina 10 bin metrekare."), ("Bina 1.500 metrekare.", "Bina 1500 metrekare.")])
        self.assertIsInstance(found("bir " * 6000, "Bitti."), list)  # too long for int()

    def test_number_tags(self):
        w = [("SD-17", "warning")]
        self.check([
            ("Kablo 5 metre uzunluğunda.", "Kablo 5 santimetre uzunluğunda.", w),
            ("Faiz 2 puan arttı.", "Faiz yüzde 2 arttı.", w),
            ("Gece hava eksi 8 derece olacak.", "Gece hava 8 derece olacak.", w),
            ("Salona en az 40 kişi alınır.", "Salona en fazla 40 kişi alınır.", w),
            ("Kira 900 lira arttı.", "Kira 900 liraya yükseldi.", w),
            ("Başvuru 9 Mayıs'a kadar sürer.", "Başvuru 9 Mayıs'tan itibaren sürer.", w),
        ], [
            ("Kablo 5 metre uzunluğunda.", "Kablo 5 m uzunluğunda."),
            ("Salona en az 40 kişi alınır.", "Salona 40 ve üzeri kişi alınır."),
            ("Kira 900 lira arttı.", "Kira 900 lira yükseldi."),
            ("Yatırım 5 milyon dolar tuttu.", "Yatırım 5 milyon $ tuttu."),
            ("Çalışma 2030 yılına kadar sürecek.", "Çalışma 2030'a kadar sürecek."),
        ])

    def test_traded_values(self):
        w = [("SD-18", "warning")]
        self.check([
            ("Çay 20 lira, kahve 60 lira.", "Çay 60 lira, kahve 20 lira.", w),
            ("Dün Kerem, Leyla'yı aradı.", "Dün Leyla, Kerem'i aradı.", w),
            ("| Ürün | Fiyat |\n|---|---|\n| Çay | ucuz |\n| Kahve | pahalı |",
             "| Ürün | Fiyat |\n|---|---|\n| Çay | pahalı |\n| Kahve | ucuz |", w),
        ], [
            ("Çay 20 lira, kahve 60 lira.", "Kahve 60 lira, çay 20 lira."),
            ("Şubeler Bursa, Konya ve Adana'da.", "Şubeler Konya, Bursa ve Adana'da."),
            ("Dün Kerem, Leyla'yı aradı.", "Dün Leyla'yı Kerem aradı."),
        ])

    def test_values_traded_among_several(self):
        w = [("SD-18", "warning")]
        self.check([
            ("Çay 20 lira, kahve 60 lira, su 10 lira.", "Çay 60 lira, kahve 10 lira, su 20 lira.", w),
            ("Çay 20 lira, kahve 60 lira, su 10 lira, süt 30 lira.",
             "Çay 60 lira, kahve 20 lira, su 30 lira, süt 10 lira.", w),
            ("Ali Ankara'ya, Ayşe İzmir'e, Can Bursa'ya gitti.", "Ali İzmir'e, Ayşe Bursa'ya, Can Ankara'ya gitti.", w),
            ("Ali Ankara'ya, Ayşe İzmir'e, Can Bursa'ya gitti.", "Ayşe Bursa'ya, Can Ankara'ya, Ali İzmir'e gitti.", w),
            ("Ali Kaya, Can Demir'i aradı.", "Can Demir, Ali Kaya'yı aradı.", w),
            ("Ali Kaya'nın 5, Can Demir'in 7 elması var.", "Can Demir'in 5, Ali Kaya'nın 7 elması var.", w),
            ("Ali Kaya 1950'de, Can Kaya 1960'ta, Ece Kaya 1970'te doğdu.",
             "Ali Kaya 1960'ta, Can Kaya 1970'te, Ece Kaya 1950'de doğdu.", w),
            ("Selin, Mert'i ve Okan'ı aradı.", "Mert, Selin'i ve Okan'ı aradı.", w),
            ("Ankara'dan gelen Kemal, Bursa'dan gelen Derya'yı yendi.",
             "Bursa'dan gelen Derya, Ankara'dan gelen Kemal'i yendi.", w),
        ], [
            ("Çay 20 lira, kahve 60 lira, su 10 lira.", "Su 10 lira, çay 20 lira, kahve 60 lira."),
            ("Ali Ankara'ya, Ayşe İzmir'e, Can Bursa'ya gitti.", "Can Bursa'ya, Ali Ankara'ya, Ayşe İzmir'e gitti."),
            ("Toplantıya Ali Kaya ve Can Kaya katıldı.", "Toplantıya Can Kaya ve Ali Kaya katıldı."),
            ("Toplantıya Ali Kaya, Can Demir ve Ece Şen'i çağırdık.", "Toplantıya Ece Şen, Ali Kaya ve Can Demir'i çağırdık."),
            ("Şubeler Bursa, Konya, Adana, İzmir ve Sivas'ta.", "Şubeler Sivas, Bursa, Adana, Konya ve İzmir'de."),
            ("2023'te 14, 2024'te 18, 2025'te 11 kaza oldu.", "2025'te 11, 2023'te 14, 2024'te 18 kaza oldu."),
            ("2023'te 14 kaza, 2024'te 18 kaza oldu.", "2024'te 18 kaza, 2023'te 14 kaza oldu."),
            ("Kaza sayısı 14 (2023), 18 (2024) ve 11 (2025) oldu.", "Kaza sayısı 11 (2025), 14 (2023) ve 18 (2024) oldu."),
            ("Kemal (Ankara), Derya (İzmir) ve Can (Bursa) finale kaldı.", "Can (Bursa), Kemal (Ankara) ve Derya (İzmir) finale kaldı."),
            ("3 Mart'ta Kemal, 5 Nisan'da Derya, 9 Mayıs'ta Can konuştu.", "9 Mayıs'ta Can, 3 Mart'ta Kemal, 5 Nisan'da Derya konuştu."),
            ("Bölümler 3, 5, 7 ve 9 zorunlu.", "Bölümler 9, 7, 3 ve 5 zorunlu."),
            ("Ali, Ayşe ve Can Ankara'ya, Ece İzmir'e gitti.", "Can, Ali ve Ayşe Ankara'ya, Ece İzmir'e gitti."),
        ])

    def test_flipped_words(self):
        w = [("SD-19", "warning")]
        self.check([
            ("Kask takmak yasaktır.", "Kask takmak serbesttir.", w),
            ("Formu imzadan önce okuyun.", "Formu imzadan sonra okuyun.", w),
            ("Sokaktaki tüm evler boş.", "Sokaktaki bazı evler boş.", w),
            ("Kimlik veya pasaport getirin.", "Kimlik ve pasaport getirin.", w),
            ("Elma yerine armut verildi.", "Elmanın yanı sıra armut verildi.", w),
            ("Yağmur nedeniyle yola çıktık.", "Yağmura rağmen yola çıktık.", w),
            ("Köprü geçici olarak kapandı.", "Köprü kalıcı olarak kapandı.", w),
            ("Tuzlu su kullanın.", "Tuzsuz su kullanın.", w),
        ], [
            ("Satışlar bu dönemde arttı.", "Satışlar bu dönemde yükseldi."),
            ("Kask takmak zorunludur.", "Kask takmak şarttır."),
            ("Sokaktaki tüm evler boş.", "Sokaktaki bütün evler boş."),
            ("Kimlik veya pasaport getirin.", "Kimlik ya da pasaport getirin."),
            ("Yağmur nedeniyle yola çıktık.", "Yağmur yüzünden yola çıktık."),
            ("Masa dolaptan ucuzdur.", "Dolap masadan pahalıdır."),
            ("Bu çok güzel bir ev.", "Bu güzel bir ev."),
        ])

    def test_dropped_words(self):
        w = [("SD-19", "warning")]
        self.check([
            ("Asansörü yalnızca personel kullanır.", "Asansörü personel kullanır.", w),
            ("Hava açarsa pikniğe gideriz.", "Pikniğe gideriz.", w),
            ("Fiyat kargo hariç hesaplandı.", "Fiyat hesaplandı.", w),
            # one phrase, one finding
            ("Müze pazartesi hariç her gün açık.", "Müze her gün açık.", [("SD-06", "warning")]),
            ("Uzmanlara göre deniz ısınıyor.", "Deniz ısınıyor.", w),
            ("Dernek yeni bir okul açmayı planlıyor.", "Dernek yeni bir okul açtı.", w),
        ], [
            ("Asansörü yalnızca personel kullanır.", "Asansörü sadece personel kullanır."),
            ("Hava açarsa pikniğe gideriz.", "Hava açtığında pikniğe gideriz."),
            ("Müze pazartesi hariç her gün açık.", "Müze pazartesi dışında her gün açık."),
            ("Çalışma deniz suyunu incelemeyi amaçlıyor.", "Çalışmanın amacı deniz suyunu incelemek."),
            # the whole sentence went: a cut, not a changed one
            ("Kapı açık. Asansörü yalnızca personel kullanır.", "Kapı açık."),
        ])

    def test_same_thing_in_other_words(self):
        self.check([], [
            ("Bahçede 20 bitki var.", "Bahçede 20 fidan var."),
            ("Projeyi 2 ayda bitirdik.", "Projeyi 2 ayda tamamladık."),
            ("Yarışı 3 saatten kısa sürede bitirdi.", "Yarışı bitirmesi 3 saatten az sürdü."),
            ("Sınıfa 5 kişiye kadar alınır.", "Sınıfa en fazla 5 kişi alınır."),
            ("Kemal, Elif'e göre daha sabırlıdır.", "Kemal, Elif'ten daha sabırlıdır."),
            ("Tişörtü terse çevirip yıkayın.", "Tişörtün içini dışına çevirip yıkayın."),
            ("Genç yönetici hırsa kapılıp hata yaptı.", "Genç yönetici hırslanıp hata yaptı."),
            ("Kargo 5 kg'dan ağırsa ek ücret alınır.", "5 kilogramdan ağır kargolar için ek ücret alınır."),
            ("Hava yağmurluysa maç kapalı salonda oynanır.", "Yağmurlu havada maç kapalı salonda oynanır."),
            ("Eğer yağmur yağarsa maç iptal edilir.", "Yağmur yağarsa maç iptal edilir."),
            ("Telefonlar artık ucuz.", "Telefonların fiyatı düştü."),
            ("Kapının dışında bekleyen adam içeri girdi.", "Kapıda bekleyen adam içeri girdi."),
            ("Bu tabloda ne kadar harcadığınızı ve ne zaman harcadığınızı görürsünüz.",
             "Bu tablo harcamalarınızı tutarı ve tarihiyle sıralar."),
            ("Mavi kablo yerine kırmızıyı takın.", "Mavi kabloyu çıkarın ve kırmızıyı takın."),
        ])

    def test_two_ways_to_say_one_thing(self):
        w17, w19 = [("SD-17", "warning")], [("SD-19", "warning")]
        self.check([
            ("Şifre en az 12, en fazla 24 karakter olur.", "Şifre en fazla 12, en az 24 karakter olur.", w17 * 2),
            ("Üst sınır 32 karakterdir.", "Alt sınır 32 karakterdir.", w17),
            ("Dosya 20 MB'ı geçemez.", "Dosya 20 MB'tan küçük olamaz.", w17),
            ("Android 9 ve üzeri sürümlerde çalışır.", "Android 9 ve altı sürümlerde çalışır.", w17),
            ("Salona yaklaşık 40 kişi geldi.", "Salona en az 40 kişi geldi.", w17),
            ("Ücret 250 EUR tuttu.", "Ücret 250 dolar tuttu.", w17),
            ("İptali 24 saat içinde yapın.", "İptali 24 saat sonra yapın.", w17),
            ("Yeni tarife 1 Ocak'tan itibaren geçerlidir.", "Yeni tarife 1 Ocak'a kadar geçerlidir.", w17),
            ("Kütüphane yalnızca üyelere açıktır.", "Kütüphane üyelere açıktır.", w19),
            ("Müze pazartesi dahil her gün açık.", "Müze pazartesi günlerinin dışında her gün açık.", w19),
            ("Fiyat kargoyu kapsar.", "Fiyat kargo hariçtir.", w19),
            ("Yeni motor eskisinden daha hızlı.", "Yeni motor eskisinden daha yavaş.", [("SD-15", "warning")]),
        ], [
            ("Şifre en az 12, en fazla 24 karakter olur.", "Şifre asgari 12, azami 24 karakter olur."),
            ("Üst sınır 32 karakterdir.", "En fazla 32 karakterdir."),
            ("Dosya 20 MB'ı geçemez.", "Dosya 20 MB'tan büyük olamaz."),
            ("Android 9 ve üzeri sürümlerde çalışır.", "Android 9 veya daha yeni bir sürümde çalışır."),
            ("Salona yaklaşık 40 kişi geldi.", "Salona 40 kadar kişi geldi."),
            ("Ücret 250 avro tuttu.", "Ücret 250 EUR tuttu."),
            ("Ücret 250 lira tuttu.", "Ücret 250 TL tuttu."),
            ("İptali 24 saat içinde yapın.", "İptali en geç 24 saat içinde yapın."),
            ("Yeni tarife 1 Ocak'tan itibaren geçerlidir.", "Yeni tarife 1 Ocak'tan sonra geçerlidir."),
            ("Kütüphane yalnızca üyelere açıktır.", "Kütüphane üyelere özeldir."),
            ("Bu saatler dışında kapalıyız.", "Bu saatlerin dışında kapalıyız."),
            ("Fiyat kargoyu kapsar.", "Fiyata kargo dahildir."),
            ("Üyelerin çoğu evet dedi.", "Üyelerin büyük bölümü evet dedi."),
        ])

    def test_condition_that_became_a_claim(self):
        w = [("SD-19", "warning")]
        self.check([("Kar yağarsa okullar tatil edilir.", "Okullar tatil edilir.", w),
                    ("Su kaynarsa ocağı kapatın.", "Ocağı kapatın hemen.", w),
                    ("Müdür izin verirse çıkarız.", "Zaten çıkarız.", w)], [])

    def test_one_edit_one_finding(self):
        self.check([("En az 3 kitap okudu.", "Yalnızca 3 kitap okudu.", [("SD-17", "warning")]),
                    ("Bursa ve çevresinde kar yağıyor.", "Güney Marmara'da ve çevresinde kar yağıyor.",
                     [("SD-05", "error"), ("SD-06", "warning")]),
                    ("Kargo ücretsizdir.", "Kargo ücretlidir.", [("SD-16", "warning")]),
                    ("Kargo ücretlidir.", "Kargo ücretsizdir.", [("SD-16", "warning")]),
                    ("Kemal'e göre köprü güvenlidir.", "Köprü güvenlidir.", [("SD-06", "warning")])], [])

    def test_moved_list_items(self):
        self.check([("Konya'da 12 okul, Sivas'ta 7 okul açıldı.", "Konya'da 7 okul, Sivas'ta 12 okul açıldı.", [("SD-18", "warning")])],
                   [("Konya'da 12 okul, Sivas'ta 7 okul açıldı.", "Sivas'ta 7 okul, Konya'da 12 okul açıldı."),
                    ("Toplantıya Fransa'dan 3, Almanya'dan 5 kişi katıldı.", "Toplantıya Almanya'dan 5, Fransa'dan 3 kişi katıldı.")])

    def test_units_of_time_and_speed(self):
        w = [("SD-17", "warning")]
        self.check([("Araç saatte 80 km gidiyor.", "Araç dakikada 80 km gidiyor.", w),
                    ("Teslimat 10 iş günü sürer.", "Teslimat 10 gün sürer.", w),
                    ("Rüzgâr hızı 20 km/sn ölçüldü.", "Rüzgâr hızı 20 km/sa ölçüldü.", w),
                    ("Fiyatlar yüzde 5 arttı.", "Fiyatlar yüzde 5'e varan oranda arttı.", w)], [])

    def test_examples_in_the_word_list(self):
        # the example edit above each axis of anlam_tr.py is caught by that axis
        with open(anlam_tr.__file__, encoding="utf-8") as fh:
            examples = re.findall(r'^    # "(.+)" → "(.+)"\n    "([^"]+)": \{"mode"', fh.read(), re.M)
        self.assertEqual([axis for _, _, axis in examples], list(anlam_tr.TAGS) + list(anlam_tr.GROUPS))
        for old, new, axis in examples:
            checks = [r["check"] for r in anlam.meaning_changes(old, new, fidelity._ANLAM_SPEC)]
            self.assertIn(axis, checks, old)
            self.assertTrue(found(old, new), old)

    def test_measured_false_alarms(self):
        # found on real texts: "-mek" and "-meli" are not the negative "-me", "-amazsa" is not a ban
        self.check([("İade yoktur, fiyat kargoyu kapsar.", "İade vardır, fiyat kargoyu kapsamaz.", [("SD-19", "warning")])],
                   [("Rapor sonuçları içermektedir.", "Rapor sonuçları kapsar."),
                    ("Rapor ekleri de içermelidir.", "Rapor eklerle birlikte verilmelidir."),
                    ("Rapor sonuçları kapsar.", "Raporun sonuçları içermesi yeterlidir."),
                    ("Kurul 6 aydan fazla toplanamadığı durumda dağılır.", "Kurul 6 aydan fazla toplanamazsa dağılır.")])

    def test_message_shows_the_place(self):
        shown = lambda a, b: fidelity.compare(a, b)["findings"][0]["message"]
        self.assertIn("5 mg → 5 g", shown("Günde 5 mg alın.", "Günde 5 g alın."))
        self.assertIn('Cümle: "Asansörü yalnızca personel', shown("Asansörü yalnızca personel kullanır.", "Asansörü personel kullanır."))

    def test_padding_and_repeats_stay_fast(self):
        # each took its square before: a run of spaces after a number, one word without end
        start = time.time()
        for old in ("Sayfa 5" + " " * 50000, "yalnızca " * 5000, "5  " * 15000):
            fidelity.compare(old + "son", old + "uç")
        self.assertLess(time.time() - start, 20)

    def test_comparison_direction(self):
        self.check([("Bu yıl geçen yıldan daha sıcak ve yağış daha fazla.", "Bu yıl geçen yıldan daha sıcak ve yağış daha az.",
                      [("SD-15", "warning")]),
                    ("Satışlar bu dönemde arttı.", "Satışlar bu dönemde azaldı.", [("SD-15", "warning")]),
                    ("Ayşe, Fatma'dan uzundur.", "Ayşe, Fatma'dan kısadır.", [("SD-15", "warning")])],
                   [("Tren uçaktan ucuzdur.", "Tren, uçaktan daha ucuz."),
                    ("Ali, Veli'ye göre daha uzun.", "Veli, Ali'ye göre daha kısa.")])

    def test_date_parts(self):
        both = [("SD-02", "error"), ("SD-06", "warning")]
        self.check([
            ("Kurs 4 Mayıs'ta açılır, 10 kişi alınır.", "Kurs 10 Mayıs'ta açılır, 4 kişi alınır.", both),
            ("Gezi mayıs ayında yapılacak.", "Gezi haziran ayında yapılacak.", both),
        ], [
            ("Kurs 4 Mayıs'ta ve 6 Mayıs'ta var.", "Kurs 4 ve 6 Mayıs'ta var."),
            ("Gezi mayıs ayında yapılacak.", "Gezi Mayıs'ta yapılacak."),
        ])

    def test_claim_added(self):
        self.check([("Kurulum kolaydır.", "Ücretsiz kurulum kolaydır.", [("SD-16", "warning")]),
                    # the negation count reports it already, and the offer is not new
                    ("Kargo için ücret alınmaz.", "Kargo ücretsizdir.", [("SD-07", "warning")])],
                   [("Kargo bedava.", "Kargo ücretsiz."),
                    ("Aboneliği sonlandırabilirsiniz.", "Aboneliği iptal edebilirsiniz."),
                    ("Satın aldığınız ürünü geri verebilirsiniz.", "Satın aldığınız ürünü iade edebilirsiniz.")])

    def test_glued_numbers_and_line_start(self):
        both = [("SD-01", "error"), ("SD-06", "warning")]
        self.check([("Sunucuda v3.1 kurulu.", "Sunucuda v3.2 kurulu.", both),
                    ("2. sırada bitirdi.", "5. sırada bitirdi.", both)],
                   [("Sunucuda v3.1 kurulu.", "v3.1 sunucuda kurulu."),
                    ("1. Aç\n2. Kapat", "- Aç\n- Kapat"),
                    ("Nöbet 08.00 ile 16.00 arasında.", "Nöbet 08.00 ile 16.00 arası.")])

    def test_similar_names_and_acronyms(self):
        w = [("SD-05", "warning")]
        self.check([("Bugün Antalya'ya gittik.", "Bugün Antakya'ya gittik.", w),
                    ("Heyet Nijer'e gitti.", "Heyet Nijerya'ya gitti.", w),
                    ("Ödeme altyapısı (Stripe) hazır.", "Ödeme altyapısı (Iyzico) hazır.", w)],
                   [("Bugün Ahmet'in evi boş.", "Bugün Ahmed'in evi boş."),
                    ("Kararı Bakanlık verdi.", "Karar Bakanlığın."), ("Yeni Iphone çıktı.", "Yeni iPhone çıktı.")])

    def test_web_code_front_matter(self):
        url = [("SD-03", "error"), ("SD-06", "warning")]
        self.check([
            ("Ayar config.yaml içinde.", "Ayar config.json içinde.", url),
            ("Kayıt ornek.com adresinde.", "Kayıt ornek.net adresinde.", url),
            # the link went, no new name came
            ("https://ornek.com adresine bakın.", "ornek.com adresine bakın.", [("SD-06", "warning")]),
            ("www.ornek.com adresine bakın.", "ornek.com adresine bakın.", [("SD-06", "warning")]),
            ("Komut: `git Push`", "Komut: `git push`", [("SD-04", "warning")]),
            ("---\ntaslak: true\n---\nMetin.", "---\ntaslak: false\n---\nMetin.", [("SD-04", "warning")]),
            ("Özet " + "a1" * 60, "Özet " + "a1" * 59 + "b2", [("SD-04", "error")]),
            ("- [x] Yedek alındı", "- [ ] Yedek alındı", [("SD-19", "warning")]),
        ], [
            ("Kayıt ornek.com adresinde.", "Adres ornek.com, kayıt orada."),
            # the same name in code, in a link, or plain
            ("Projede `package.json` değişti.", "Projede **package.json** değişti."),
            ("Ayar config.yaml içinde.", "Ayar `config.yaml` içinde."),
            ("---\nbaslik: Uzun bir yazı başlığı işte\n---\nMetin.", "---\nbaslik: Kısa bir yazı başlığı işte\n---\nMetin."),
        ])

    def test_long_text(self):
        # the last sentence of a long text is still compared, and 1,000 edited pairs stay aligned
        old = "".join("Depo%d içinde %d koli duruyor. " % (i, i + 10) for i in range(1000))
        new = old.replace(" içinde", "'de")
        self.assertNotIn("SD-18", found(old, new))
        self.assertEqual(found(old + "Asansörü yalnızca personel kullanır.",
                               old + "Asansörü personel kullanır."), ["SD-19"])


class TestMeaningChanges(unittest.TestCase):
    """yontu.anlam alone, with a spec of a made-up language."""
    SPEC = {
        "tags": {"unit": {"mode": "swap", "poles": {"zug": (None, r"zug"), "mip": (r"mip", None)}}},
        "groups": {"way": {"mode": "swap", "poles": {"up": r"\bupo\b", "down": r"\bdono\b"}},
                   "limit": {"mode": "drop", "poles": {"only": r"\bsolo\b"}, "also": r"\bnur\b"}},
        "anchors": r"\b[A-Z][a-z]+",
        "joiner": r"et",
        "unknown key": 1,
    }

    def checks(self, old, new, spec=SPEC):
        return [(r["check"], r["old"], r["new"]) for r in anlam.meaning_changes(old, new, spec)]

    def test_mechanisms(self):
        self.assertEqual(self.checks("lara 5 zug tomi.", "lara mip 5 tomi."), [("unit", "5 zug", "mip 5")])
        self.assertEqual(self.checks("lara tomi upo.", "lara tomi dono."), [("way", "upo", "dono")])
        self.assertEqual(self.checks("lara tomi upo.", "lara tomi."), [])  # swap only
        self.assertEqual(self.checks("solo lara tomi.", "lara tomi."), [("limit", "solo", "")])
        self.assertEqual(self.checks("solo lara tomi.", "nur lara tomi."), [])
        self.assertEqual(self.checks("lara 5 tomi, kena 7 sura.", "lara 7 tomi, kena 5 sura."), [("slot", "5", "7")])
        self.assertEqual(self.checks("tomi Abo et Cedi lara.", "tomi Cedi et Abo lara."), [])
        # a name that took its number along: only the order changed
        self.assertEqual(self.checks("tomi Abo 3, Cedi 5 lara.", "tomi Cedi 5, Abo 3 lara."), [])
        self.assertEqual(self.checks("tomi Abo 3, Cedi 5 lara.", "tomi Abo 5, Cedi 3 lara."), [("slot", "3", "5")])

    def test_tag_label(self):
        r, = anlam.meaning_changes("Lara 5 ZUG tomi.", "Lara mip 5 tomi.", self.SPEC)
        self.assertEqual((r["old"], r["item"], r["label"]), ("5 ZUG", "5", (("zug", None), ("mip", None))))

    def test_repeated_number_keeps_its_tags(self):
        # the same number three times: only the changed mention counts, also next to equal surroundings
        self.assertEqual(self.checks("5 zug\n5 zug\nlara tomi 5 zug sura.", "5 zug\n5 zug\nlara tomi mip 5 sura."),
                         [("unit", "5 zug", "mip 5")])
        self.assertEqual(self.checks("5 zug lara 5 zug tomi.", "5 zug lara sura 5 zug tomi."), [])

    def test_clause_excuses_a_loss(self):
        spec = {"groups": {"when": {"mode": "drop", "poles": {"if": r"\bsi\b"}, "clause": "after"}}}
        old = "si tomigo laramin, kenaro suravel."
        self.assertEqual(self.checks(old, "kenaro suravel.", spec), [("when", "si", "")])
        self.assertEqual(self.checks(old, "laramin kenaro suravel.", spec), [])  # the clause is still told
        self.assertEqual(self.checks(old, "tomigo laramin, kenaro suravel.", spec), [("when", "si", "")])  # now a claim

    def test_also_excuses_both_ways(self):
        # "nur" says the same as the label without being one: neither losing nor gaining the label is a change
        self.assertEqual(self.checks("lara tomi.", "solo lara tomi.", {"groups": {"limit": dict(self.SPEC["groups"]["limit"], mode="change")}}),
                         [("limit", "", "solo")])
        self.assertEqual(self.checks("nur lara tomi.", "solo lara tomi.", {"groups": {"limit": dict(self.SPEC["groups"]["limit"], mode="change")}}), [])
        spec = {"tags": {"bound": {"mode": "change", "poles": {"max": (r"mip ", None), "min": (r"zug ", None)}, "also": r"\bnur\b"}}}
        self.assertEqual(self.checks("lara mip 5 tomi.", "lara 5 tomi.", spec), [("bound", "mip 5", "5")])
        self.assertEqual(self.checks("lara mip 5 tomi.", "lara 5 nur tomi.", spec), [])
        self.assertEqual(self.checks("lara nur 5 tomi.", "lara zug 5 tomi.", spec), [])
        self.assertEqual(self.checks("lara mip 5 tomi.", "lara zug 5 nur tomi.", spec), [("bound", "mip 5", "zug 5")])

    def test_empty_spec(self):
        self.assertEqual(self.checks("lara tomi upo.", "lara tomi dono.", {}), [])
        self.assertEqual(self.checks("a: 5 b, c: 7 d.", "a: 7 b, c: 5 d.", {}), [("slot", "5", "7")])


class TestFixtures(unittest.TestCase):
    def test_pairs_have_no_errors(self):
        pairs = sadakat()
        self.assertGreaterEqual(len(pairs), 40)
        for name, _reg, once, sonra in pairs:
            res = fidelity.compare(once, sonra)
            self.assertEqual(res["errors"], 0, (name, [f for f in res["findings"] if f["level"] == "error"]))


if __name__ == "__main__":
    unittest.main()
