"""Regression tests for residual false positives."""
import unittest

from ortak import engine


def hits(text, rid, **kw):
    return [f for f in engine.lint(text, **kw)["findings"] if f["id"] == rid]


class TestYanlisAlarm(unittest.TestCase):
    def test_a5b_akademik_mid_paragraph(self):
        text = ("Önceki çalışmalar bu sorunu farklı açılardan ele almıştır. Bu bağlamda, "
                "örneklem büyüklüğünün etkisi ayrıca incelenmiştir.")
        for tur in ("akademik-giris", "tez"):
            self.assertEqual(hits(text, "AI-A5B", tur=tur), [], tur)
        # a paragraph opened with it is still the tell, in akademik and elsewhere
        opener = "Bu bağlamda, konunun incelenmesi büyük önem taşımaktadır."
        self.assertTrue(hits(opener, "AI-A5B", tur="akademik-giris"))
        self.assertTrue(hits(text, "AI-A5B", tur="blog"))

    def test_a7b_blank_lines_with_spaces_stay_fast(self):
        # a line of spaces once read both as a continuation line and as a paragraph break:
        # 1.4 KB took 25 s
        import time
        text = "Sonuç olarak iyi." + "\n \n Not: a" * 140 + "\nx\n\nzz yy xx ww vv"
        t = time.time()
        engine.lint(text)
        self.assertLess(time.time() - t, 5)

    def test_a9_news_past_tense(self):
        text = "Bakanlığın verileri, ihracatın düştüğünü açıkça ortaya koydu."
        self.assertEqual(hits(text, "AI-A9"), [])
        self.assertTrue(hits("Bulgular bu etkiyi açıkça ortaya koymaktadır.", "AI-A9"))
        self.assertTrue(hits("Sonuçlar bunu kesin olarak ortaya koymuştur.", "AI-A9"))

    def test_l3b_literal_travel(self):
        for text in ("Bu yolculukta öğrendiğim en önemli şey, tren saatlerine güvenmemekti.",
                     "Ertesi gün Kars'a doğru yeni bir yolculuğa çıktık.",
                     "Bu keşif yolculuğu üç hafta sürdü."):
            for tur in (None, "blog"):
                self.assertEqual(hits(text, "AI-L3B", tur=tur), [], (text, tur))
        post = "Bugün yeni bir yolculuğa başlıyorum. Bu yolculukta öğrendiğim çok şey oldu."
        self.assertEqual(len(hits(post, "AI-L3B")), 2)
        # trend, kampanya are not travel cues
        for text in ("Bu yolculukta öğrendiğim en önemli şey trendleri takip etmekti.",
                     "Bu yolculukta öğrendiğim çok şey var, kampanya ekibimize teşekkürler."):
            self.assertTrue(hits(text, "AI-L3B"), text)

    def test_d15_legislative_pair(self):
        text = "Kamu kaynaklarının etkili, verimli ve güvenli bir şekilde kullanılması esastır."
        for reg in (None, "resmi", "hukuk"):
            self.assertEqual(hits(text, "AI-D15", register=reg), [], reg)
        self.assertTrue(hits("Uygulama modern, hızlı ve kullanıcı dostu.", "AI-D15"))
        # the pair inside a selling list still counts
        self.assertTrue(hits("Hızlı, etkili ve verimli bir çözüm sunuyoruz.", "AI-D15", tur="readme"))

    def test_c13e_event_and_menu_posts(self):
        event = ("Cumartesi akşamı sizi bekliyoruz!\n📍 Kadıköy Moda Sahnesi\n🕗 Saat 20.00\n"
                 "🎟️ Biletler kapıda\n🍷 İkram bizden\n")
        menu = "Bu haftanın menüsü\n🍕 Margarita 180 TL\n🍝 Penne 210 TL\n🥗 Sezar 150 TL\n"
        for text in (event, menu):
            for kw in ({}, {"tur": "instagram"}, {"register": "notr"}):
                self.assertEqual(hits(text, "AI-C13E", **kw), [], (text[:20], kw))
                self.assertEqual(hits(text, "ST-13", **kw), [], (text[:20], kw))
        # a selling-point list with a price inside a long line still counts
        sell = ("Neden biz?\n✅ Taze kavrum: çekirdekler siparişe özel kavrulur.\n"
                "✅ Esnek abonelik: istediğiniz zaman durdurun.\n"
                "✅ Ücretsiz kargo: 250 TL ve üzeri siparişlerde kargo bizden.\n")
        self.assertTrue(hits(sell, "AI-C13E", register="notr"))

    def test_c13e_st13_single_report(self):
        text = ("Merhaba ekip.\n🎉 Yeni sürüm çıktı.\nDetaylar aşağıda.\n✅ Hızlı kurulum\n"
                "✅ Yeni tema\n✅ Daha az bellek\n")
        ids = [f["id"] for f in engine.lint(text)["findings"]]
        self.assertIn("AI-C13E", ids)
        self.assertNotIn("ST-13", ids)
        # disabling AI-C13E brings ST-13 back
        ids = [f["id"] for f in engine.lint("<!-- yontu-disable AI-C13E -->\n" + text)["findings"]]
        self.assertIn("ST-13", ids)

    def test_st31_instructional_superlative(self):
        for text in ("En iyi sonuç için hamuru bir gece dinlendirin.",
                     "En iyi sonucu almak için fırını önceden ısıtın."):
            self.assertEqual(hits(text, "ST-31", register="pazarlama"), [], text)
        self.assertTrue(hits("Şehrin en iyi kahvesi burada.", "ST-31", register="pazarlama"))
        self.assertTrue(hits("En iyi fiyat bizde.", "ST-31", register="pazarlama"))

    def test_ky01_info_under_notr(self):
        # PR'ı (pi-ar) and CI'ın (si-ay) follow the English letter names: not flagged at all
        self.assertEqual(hits("PR'ı merge etmeden önce CI'ın geçtiğini kontrol et.", "KY-01"), [])
        text = "Paketi PTT'ya vermeden önce adresi bir kez daha kontrol et."
        res = engine.lint(text)
        self.assertEqual(res["register"], "notr")
        levels = {f["level"] for f in res["findings"] if f["id"] == "KY-01"}
        self.assertEqual(levels, {"info"})
        # a register that was detected or given keeps the warning
        self.assertEqual({f["level"] for f in hits("PTT'ya gittik.", "KY-01", register="blog")},
                         {"warning"})

    def test_ks07_french_silent_endings(self):
        text = "Renault'da çalışan arkadaşım Peugeot'dan teklif aldı. Bordeaux'dan şarap geldi."
        found = [f["id"] for f in engine.lint(text)["findings"] if f["id"].startswith("KS-07")]
        self.assertEqual(found, [])

    def test_ks03b_multiword_tech_terms(self):
        text = "Pull Request'ler incelendi ve GitHub Action'lar yeniden çalıştırıldı."
        found = hits(text, "KS-03B")
        self.assertEqual(len(found), 2)
        for f in found:
            self.assertEqual(f["level"], "warning")
            self.assertIsNone(f["fix"])
            self.assertIsNone(f["suggestion"])
        self.assertEqual(engine.fix(text), text)
        for f in hits("Bunu hangi Request'ler bozdu?", "KS-03B"):
            self.assertEqual(f["level"], "warning")
        # a lone Turkish proper name after a sentence-initial word stays an error
        found = hits("Toplantıya Akçaabat'lı iki müşteri katılacak.", "KS-03B")
        self.assertEqual([f["level"] for f in found], ["error"])

    def test_ks11_lowercase_brand_not_autofixed(self):
        text = "Siparişi yemeksepeti'nden verdim, yarım saatte geldi."
        self.assertEqual(engine.fix(text), text)
        found = [f for f in engine.lint(text)["findings"] if f["id"].startswith("KS-11")]
        self.assertTrue(found)
        for f in found:
            self.assertEqual(f["level"], "warning")
            self.assertIsNone(f["fix"])

    def test_yz02b_english_standard_not_flagged(self):
        self.assertEqual(hits("Standard library only, Python 3.9+.", "YZ-02B"), [])
        self.assertEqual(hits("Use the standard input for it.", "YZ-02B"), [])
        self.assertTrue(hits("Bu standard eski.", "YZ-02B"))


    # G1 calibration false alarms (docs/calibration.md): sentences written for the project

    def test_snake_case_identifier_masked(self):
        text = "Önce rapor_dosyasi'na bak, sonra temizle_metod çağrısını sil."
        self.assertEqual(hits(text, "KS-11"), [])
        self.assertEqual(hits(text, "YZ-02B"), [])
        self.assertEqual(hits("Önce _bu_ metod çağrılır.", "YZ-02B")[0]["match"], "metod")
        self.assertTrue(hits("Raporun tablosu'na bak.", "KS-11"))

    def test_dd07_ascii_typed_i(self):
        for text in ("ayar dosyasi da guncellendi", "konunun yarisi da yazildi"):
            self.assertEqual(hits(text, "DD-07"), [], text)
        for text in ("Kitap de aldım.", "Bu kalemi da aldım.", "Bu kedi da geldi.",
                     "Veli da geldi, çok sevindik.", "Bu tarih da önemli, çünkü savaş çıktı."):
            self.assertTrue(hits(text, "DD-07"), text)

    def test_dd07_english_and_spelled_words(self):
        for text in ("Yeni customer da listeye eklendi.", "Eski server da kapatıldı.",
                     "Sinyaller xyzc de bozuluyor.", "Ölçüm sonucu abd de kaydedildi."):
            self.assertEqual(hits(text, "DD-07"), [], text)
        for text in ("Bu defter da kayboldu.", "Bu kitap de kayboldu.", "Bu bilet da yandı."):
            self.assertTrue(hits(text, "DD-07"), text)

    # second calibration round (akademik, haber, blog, hukuk, ui)

    def test_ks07v_foreign_spelling(self):
        for text in ("Raporu Azure'da sakladık.", "Yeni sürüm Flutter'da yazıldı.", "Kral George'un tacı.",
                     "Ekran Monitor'ü gösterdi.", "Kod Culture'daki değeri okur.", "Konuşma Keynote'un sonundaydı.", "Yazarın adı Tellier'nin kitabında geçer.",
                     "Uygulama Blue'nun önizlemesiyle geldi.", "Dosya Mac'lerde açılır."):
            self.assertEqual(hits(text, "KS-07V"), [], text)
        for text in ("Mehmet'a sordum.", "Emine'ya sordum.", "Berker'a sordum.", "Muzaffer'a sordum.",
                     "Hakan'e sordum.", "Hande'ya sordum.", "Lale'dan aldım.", "Sude'nun evi.",
                     "Trabzonspor'e gol attı."):
            self.assertTrue(hits(text, "KS-07V"), text)

    def test_ky01_english_letters_and_units(self):
        for text in ("Sunucu IBM'in donanımıyla çalışır.", "Bağlantı SSL'in üstünden kurulur.",
                     "Kart 8 GB RAM'e sahip.", "Dosya 300 MB'a ulaştı.", "Dava FBI'ın elinde."):
            self.assertEqual(hits(text, "KY-01"), [], text)
        for text in ("ABD'ya göre.", "CHP'ya göre."):
            self.assertTrue(hits(text, "KY-01"), text)

    def test_tester_round_one(self):
        # one hit of a min-1 count rule carries no "(1 kez, eşik 1)" and no "tekrarlanıyor"
        f = hits("Sadece hızlı değil, aynı zamanda ucuz.", "AI-B13")[0]
        self.assertNotIn("eşik", f["message"])
        self.assertNotIn("tekrarlan", f["message"])
        # the opener's span starts at the word, not at the heading above it
        f = hits("# Evden çalışma\n\nGünümüzde herkes evden çalışıyor.", "AI-A6")[0]
        self.assertEqual(f["match"], "Günümüzde")
        # with no genre, "Bu türde birinci tekil kişi beklenmez" has no genre to speak of
        self.assertEqual(hits("Sırtım ağrıyor, masayı topladım.", "ST-18", config={"enable": ["all"]}), [])
        self.assertTrue(hits("Verileri ben topladım.", "ST-18", tur="akademik-ozet"))
        # Mehmet'de may be the conjunction: the suggestion offers both readings
        f = hits("Sendika temsilcisi Mehmet'de açıklamaya katıldı.", "KS-07")[0]
        self.assertIn("Mehmet de", f["suggestion"])
        # one decimal, one finding: NK-04 carries 3.5 milyon, SY-05 stays out
        self.assertEqual(sorted(x["id"] for x in engine.lint("Nüfus 3.5 milyon oldu.")["findings"]), ["NK-04"])
        # the specific light-verb rule wins in every register
        self.assertTrue(hits("Kurulum işlemini gerçekleştirdikten sonra devam edin.", "YS-A22", tur="sohbet"))
        # ve/veya is prose, not a path; legal and academic text writes it
        self.assertTrue(hits("Kurmak ve/veya güncellemek bozabilir.", "ST-42", register="blog"))
        self.assertEqual(hits("Kurmak ve/veya güncellemek bozabilir.", "ST-42", register="hukuk"), [])

    def test_small_round_two_fixes(self):
        self.assertEqual(hits("Ailelerin büyük bir çoğunluğu geldi.", "BK-02"), [])
        self.assertEqual(hits("Herhangi bir çoklu seçim yapılmadı.", "BK-02"), [])
        self.assertTrue(hits("Bir çok kişi geldi.", "BK-02"))
        self.assertEqual(hits("Toplantı 14.30 saatleri arasında sürdü.", "SY-05", register="haber"), [])
        self.assertTrue(hits("Fiyat 2.5 ton arttı.", "SY-05", register="haber"))
        # NK-04 carries its own units (kat, milyon): one finding, the warning
        self.assertEqual(hits("Fiyat 2.5 kat arttı.", "SY-05", register="haber"), [])
        self.assertTrue(hits("Fiyat 2.5 kat arttı.", "NK-04", register="haber"))
        self.assertTrue(hits("Yolculuk 2.25 saat sürdü.", "SY-05", register="haber"))
        self.assertEqual(hits("Bu sonuç, elbette ki başka çalışmalara da konu oldu.", "KI-03"), [])
        self.assertTrue(hits("Evde ki kitabı getir.", "KI-03"))
        self.assertEqual(hits("Yöntem başarıyı artırır ve, bu yüzden, öğretmenlere önerilir.", "VR-02"), [])
        self.assertTrue(hits("Elma aldım ve, armut da aldım.", "VR-02"))

    def test_ks07v_english_readings(self):
        for text in ("Database'e tablo eklendi.", "Engine'in hatası giderildi.", "Solver'a kısıt eklendi.",
                     "Feinstein'ın makalesi.", "Lastprivate'da da böyle."):
            self.assertEqual(hits(text, "KS-07V"), [], text)
        for text in ("Mehmet'a sordum.", "Berker'a sordum.", "Muzaffer'a sordum.", "Erkmen'a sordum."):
            self.assertTrue(hits(text, "KS-07V"), text)

    def test_cz03_mention_commit_title(self):
        for text in ("Dosya adında * değil - işaretini kullanın.",
                     "Adlarda - ve _ işaretleri geçer."):
            self.assertEqual(hits(text, "CZ-03"), [], text)
        for text in ("menü düzeltildi - butonlara gölge eklendi",
                     "Hızlı Başlangıç - kurulum adımlarının anlatımı"):
            self.assertEqual(hits(text, "CZ-03", register="commit"), [], text)
        # outside commit, and an inserted clause between two dashes, it still fires
        for text, reg in (("Ders bitti - herkes evine gitti", None),
                          ("Selim - eski komşumuz - bugün uğradı", "commit"),
                          ("Bu - bana göre - doğru", "commit")):
            self.assertTrue(hits(text, "CZ-03", register=reg), text)
        for text in ("Giriş için kullanıcı adı - parola gerekir.", "En az - en fazla üç kişi gelir.",
                     "n - katmanlı yapı eklendi.", "Sunucu yeniden başladı - kuyruk boşaltıldı.",
                     "Kullanıcı adı - parola alanları eklendi"):
            self.assertTrue(hits(text, "CZ-03"), text)

    def test_punctuation_as_symbol_or_code(self):
        self.assertEqual(hits("Tek harfin yerine geçen ? karakteri de kullanılabilir.", "SP-01"), [])
        self.assertEqual(hits("ayarda cache : false değeri kaldı", "SP-01"), [])
        self.assertTrue(hits("Geldi , gitti.", "SP-01"))
        self.assertTrue(hits("Not : yarın yok.", "SP-01"))
        self.assertEqual(hits("Sınav kötü geçti : ( (#12)", "SP-04"), [])
        self.assertTrue(hits("Bu ( örnek ) yanlış.", "SP-04"))
        self.assertEqual(hits("Alanlar: Kayit-->No,Ad eklenecek.", "SP-02"), [])
        self.assertTrue(hits("elma,armut", "SP-02"))

    def test_slug_acronym_and_clause(self):
        self.assertEqual(hits("görseller 10lu-kolon-yapisi klasörüne taşındı", "KS-09"), [])
        self.assertTrue(hits("2023te başladı.", "KS-09"))
        self.assertEqual(hits("ödeme api'nda hata giderildi", "KS-11B"), [])
        self.assertTrue(hits("Projenin wiki'ni güncelledim.", "KS-11B"))
        self.assertEqual(hits("Parolalar SCRYPT'ten geçirilir.", "KY-01"), [])
        self.assertTrue(hits("ABD'ya göre durum değişti.", "KY-01"))
        self.assertTrue(hits("ÖSYM'ya başvurdum.", "KY-01"))
        self.assertTrue(hits("TSYD'ya üye oldum.", "KY-01"))
        self.assertEqual(hits("Süre kısa ve, ne yazık ki, bütçe de az.", "VR-02"), [])
        self.assertTrue(hits("Geldi ve, oturdu.", "VR-02"))
        self.assertEqual(hits("Az çalıştı ve, ne kadar uğraşırsa uğraşsın, yetişemedi.", "VR-02"), [])
        self.assertTrue(hits("Ona sordum ve, ne istediğini söyledi.", "VR-02"))

    def test_long_number_before_apostrophe(self):
        # int() of thousands of digits raises ValueError on Python 3.11+
        engine.lint("1" * 5000 + "'e kadar say.")
        big = "1" + "0" * 30  # read as "... milyar": 'a
        self.assertEqual(hits("Sayı " + big + "'a ulaştı.", "KS-07N"), [])
        self.assertEqual([f["suggestion"] for f in hits("Sayı " + big + "'e ulaştı.", "KS-07N")], [big + "'a"])

if __name__ == "__main__":
    unittest.main()
