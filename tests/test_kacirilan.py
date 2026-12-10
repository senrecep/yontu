"""Regression tests for forms the linter used to miss."""
import unittest

from ortak import engine


def hits(text, rid, **kw):
    return [f for f in engine.lint(text, **kw)["findings"] if f["id"] == rid]


class TestKacirilan(unittest.TestCase):
    def test_b12_comma_and_long_clause(self):
        # the guide's own form "Bu, ... anlamına gelir": the comma and a clause over 30 characters
        with_comma = ("Bu, eğitimin geleceğinin yeniden şekilleneceği anlamına gelir. "
                      "Bu, öğretmenlerin yeni araçlara alışması gerektiği anlamına gelir.")
        self.assertTrue(hits(with_comma, "AI-B12"))
        self.assertTrue(hits(with_comma.replace("Bu,", "Bu"), "AI-B12"))
        # one use stays silent: the rule counts, min 2
        self.assertEqual(hits(with_comma.split(". ")[0] + ".", "AI-B12"), [])

    def test_da01_pronoun_conjunction(self):
        text = "Bende geldim. Sizde geldiniz mi?"
        found = hits(text, "DA-01")
        self.assertEqual([f["match"] for f in found], ["Bende", "Sizde"])
        self.assertEqual([f["suggestion"] for f in found], ["Ben de", "Siz de"])
        # a suggestion, not an autofix: the locative reading cannot be ruled out
        self.assertEqual(engine.fix(text), text)
        # imperatives come from a closed verb list; "sende dursun" stays a locative
        self.assertEqual([f["suggestion"] for f in hits("Sende gel bizimle. Sizde deneyin.", "DA-01")],
                         ["Sen de", "Siz de"])
        for t in ("Kitap sende dursun, gel.", "Sende gül var mı?", "Sende git kurulu mu?", "Sende bak mı var?"):
            self.assertEqual(hits(t, "DA-01"), [], t)

    def test_a1c_single_and_yield(self):
        self.assertTrue(hits("Yedek almak hayati önem taşır.", "AI-A1C"))
        # once AI-A1 counts the repeat, the single-use rule steps back
        text = "Yedek almak hayati önem taşır. Test de kritik bir rol oynar."
        self.assertTrue(hits(text, "AI-A1"))
        self.assertEqual(hits(text, "AI-A1C"), [])

    def test_yz10_spoken_future(self):
        # one rule, one level for the whole family: a/e stems and consonant stems alike
        text = "Seni beklicem. Onu çok sevicek. Yarın gelicem. Sıcak bir gün, çabucak geçti."
        found = hits(text, "YZ-10")
        self.assertEqual([f["suggestion"] for f in found], ["bekleyeceğim", "sevecek", "geleceğim"])
        self.assertEqual(set(f["level"] for f in found), {"warning"})
        self.assertEqual(engine.fix(text), text)
        # the 0.19.0 split: başlıycaz was a warning and paylaşıcaz only a note
        same = hits("Haftaya başlıycaz, sonuçları da paylaşıcaz. Kazanıcaz.", "YZ-10")
        self.assertEqual([(f["suggestion"], f["level"]) for f in same],
                         [("başlayacağız", "warning"), ("paylaşacağız", "warning"), ("Kazanacağız", "warning")])
        self.assertIsNone(engine.rule_by_id("ST-41"))  # retired, not an alias

    def test_future_morphology(self):
        # verbs no word list named: the stem is looked up in data/fiiller.json
        st = "Akşam görüşücez. Dosya yarın silinicek. Bu kitabı okuyucam. Onlar gidicekler mi?"
        self.assertEqual([f["suggestion"] for f in hits(st, "YZ-10")],
                         ["görüşeceğiz", "silinecek", "okuyacağım", "gidecekler"])
        yz = "Raporu temizlicem. Bunu kimseye anlatmıcam. Masayı hazırlıcaz."
        self.assertEqual([f["suggestion"] for f in hits(yz, "YZ-10")],
                         ["temizleyeceğim", "anlatmayacağım", "hazırlayacağız"])
        clean = ("Sıcak çorbayı kucak dolusu ekmekle çabucak içtik. Islak bıçak, kuzucak, alıcı, "
                 "okuyucu, solucan ve patlıcan. Yeni bir düşüncem var. Dün Kuyucak yolundaydık.")
        self.assertEqual(hits(clean, "YZ-10"), [])

    def test_future_y_form(self):
        # a vowel stem keeps its y and drops the -A- of -AcAk
        yz = "Yarın seni kollıycam. Sonucu izliycez. Bunu hiç yapmıycak."
        self.assertEqual([f["suggestion"] for f in hits(yz, "YZ-10")],
                         ["kollayacağım", "izleyeceğiz", "yapmayacak"])
        st = "Kitabı okuycam. Akşam ne yiycez?"
        self.assertEqual([f["suggestion"] for f in hits(st, "YZ-10")], ["okuyacağım", "yiyeceğiz"])

    def test_future_capitals(self):
        # a capital word is a verb only when it is the whole clause; else a name
        for t in ("Kalıcak, M. (2010). Bir kitap.", "Bölüm 2. Gelicek Köyü kazısı.", "Dilicek geldi."):
            self.assertEqual(hits(t, "YZ-10"), [], t)
        self.assertEqual([f["suggestion"] for f in hits("Gelicem. Gidicekler mi?", "YZ-10")],
                         ["Geleceğim", "Gidecekler"])
        self.assertEqual([f["suggestion"] for f in hits("TAMAM. GELİCEZ!", "YZ-10")], ["GELECEĞİZ"])

    def test_da01_more_pronouns(self):
        text = "İkimizde aynı fikirdeydik ama üçümüzde yorulduk. Hepinizde biliyorsunuz. Onlarda sustu."
        self.assertEqual([f["suggestion"] for f in hits(text, "DA-01")],
                         ["İkimiz de", "üçümüz de", "Hepiniz de", "Onlar da"])
        self.assertEqual([f["suggestion"] for f in hits("Belki onlarda bizi anlarlar.", "DA-01")],
                         ["onlar da"])
        # a locative: the verb's subject is someone else, or the verb is one of place
        for t in ("Para onlarda kaldı.", "Yeni yöntemi onlarda denedik.", "Onlarda üç kitap duruyor.",
                  "Bunlarda hata bulundu.", "O da geldi.", "Oda temizlendi.",
                  "Komşular akşam onlarda toplandılar.", "Onlarda konuklar geç yatarlar.",
                  "Onlarda yatıp sabah döndüler.", "Onlarda vardı ama gittiler."):
            self.assertEqual(hits(t, "DA-01"), [], t)

    def test_padding_and_announcement_families(self):
        # forms no rule example names: the family is keyed on the head, not on one sentence
        text = ("Kampanyayı sizlere duyurmaktan büyük memnuniyet duyuyoruz. Geçen çeyrekte satışlarda "
                "belirgin bir toparlanma kaydedilmiştir. Bu tablo, stratejimizin doğruluğunu ortaya "
                "koymaktadır. Bu da ekibin emeğinin bir göstergesidir.")
        found = [(f["id"], f["level"]) for f in engine.lint(text)["findings"]
                 if f["id"] in ("AI-L6", "YS-A98", "AI-B31", "AI-B17")]
        self.assertEqual(found, [("AI-L6", "info"), ("YS-A98", "info"), ("AI-B31", "info"), ("AI-B17", "info")])
        # the head decides: two emotion nouns, the future, a verbal noun other than -mAktAn
        for t in ("Etkinliğe katılmanızdan heyecan ve onur duyacağız.", "Bu başarıyla gurur duyarız."):
            self.assertEqual([f["id"] for f in engine.lint(t)["findings"] if f["id"] == "AI-L6"], ["AI-L6"], t)
        # first person singular, reported speech, negatives and the academic term stay silent
        for t in ("Kitabımı duyurmaktan mutluluk duyarım.", "Ödülü almaktan gurur duyduğunu söyledi.",
                  "Görüşmelerde ilerleme kaydedilemedi.", "Uzlaşma sağlandığı kaydedildi.",
                  "Bu yemin töreni bir süreklilik göstergesidir ve sürer."):
            self.assertEqual([f["id"] for f in engine.lint(t)["findings"]
                              if f["id"] in ("AI-L6", "YS-A98", "AI-B17")], [], t)
        self.assertEqual(hits("Bulgular bu ilişkiyi ortaya koymaktadır.", "AI-B31", register="akademik"), [])
        # önem arz: on where human text never had it, off where it is an author's phrase
        self.assertTrue(hits("Bu karar önem arz etmektedir.", "YS-A89", register="haber"))
        self.assertEqual(hits("Bu karar önem arz etmektedir.", "YS-A89"), [])
        self.assertEqual(hits("Bu karar önem arz etmektedir.", "YS-A89", register="akademik"), [])

    def test_da01_verb_agreement(self):
        # sentences no rule example names: the verb's person, not a word list, decides
        text = ("Bizde geçen ay yeni bir sürüm yayımladık. Sunuma onlarda büyük ilgi gösterdiler. "
                "Sizde bu ayarı kendiniz değiştirmelisiniz. Bende bu konuyu ilk kez duydum.")
        self.assertEqual([(f["suggestion"], f["level"]) for f in hits(text, "DA-01")],
                         [("Biz de", "warning"), ("onlar da", "warning"), ("Siz de", "warning"),
                          ("Ben de", "warning")])
        self.assertEqual(engine.fix(text), text)
        # the locative: another subject, a verb of place, var/yok, a participle, no verb
        for t in ("Tatilde iki gece bizde konakladılar.", "Hafta sonu bizde buluştuk.",
                  "Arkadaşlar onlarda ders çalıştılar.", "Onlarda bu sürüm yok.",
                  "Bizde çalışan mühendisler izne çıktı.", "Sizde bu dosyanın eski hâli mi var?",
                  "Bizde akşam yemeği hep geç yenir.", "Bizde böyle şeyler olmaz.",
                  "Bende kalan notları yarın getiririm."):
            self.assertEqual(hits(t, "DA-01"), [], t)
        # a second person plural conditional agrees with siz; capitals keep the suggestion in capitals
        self.assertEqual([f["suggestion"] for f in hits("Sizde isterseniz katılabilirsiniz. BİZDE GELDİK.", "DA-01")],
                         ["Siz de", "BİZ DE"])
        self.assertEqual(hits("Kitap sizde kalırsa sorun yok.", "DA-01"), [])

    def test_dd08_attached_after_apostrophe(self):
        text = "Toplantı İzmir'dede yapıldı. Ayşe'yide aradık. Mart'tanda beri bekliyoruz."
        found = hits(text, "DD-08")
        self.assertEqual([f["suggestion"] for f in found], ["İzmir'de de", "Ayşe'yi de", "Mart'tan da"])
        self.assertEqual(engine.fix(text), text)
        self.assertEqual([f["suggestion"] for f in hits("Bursa’dada kar yağdı.", "DD-08")], ["Bursa’da da"])
        for t in ("İzmir'de de yapıldı.", "Şirketin LinkedIn'inde paylaştı.", "Dadaizm sergisi açıldı.",
                  "Şiir d'Ade adını taşır."):
            self.assertEqual(hits(t, "DD-08"), [], t)

    def test_a97_padding_forms(self):
        text = ("Gece yarısı bir arıza meydana gelmiştir. Gecikme sık sık söz konusu olmuştur. "
                "Plan süre açısından incelendiğinde uzun.")
        self.assertEqual([f["match"] for f in hits(text, "YS-A97", register="blog")],
                         ["meydana gelmiştir", "söz konusu olmuştur", "açısından incelendiğinde"])
        # the formal registers write these on purpose
        self.assertEqual(hits(text, "YS-A97", register="akademik"), [])
        self.assertEqual(hits("Arıza gece meydana geldi. Süreye bakıldığında uzun.", "YS-A97",
                              register="blog"), [])

    def test_b16_cannot_wait(self):
        self.assertTrue(hits("Yeni projeye başlamak için sabırsızlanıyoruz!", "AI-B16"))
        self.assertEqual(hits("Kuyruktaki herkes sabırsızlanıyordu.", "AI-B16"), [])
        self.assertTrue(hits("Yanıtınızı dört gözle bekleriz.", "AI-B16"))
        self.assertEqual(hits("Annem tatili dört gözle bekledi.", "AI-B16"), [])

    def test_chat_reply_after_praise(self):
        # a pasted reply: the confirmation and the presentation need not open the text
        text = ("Harika bir soru sordunuz! Elbette, sanal ortam kurmak kısa sürer. "
                "İşte adım adım yapmanız gerekenler.")
        self.assertEqual([f["match"] for f in hits(text, "AI-E4")], ["Elbette"])
        self.assertEqual([f["match"] for f in hits(text, "AI-E5")], ["İşte adım adım yapmanız gerekenler."])
        self.assertEqual(hits("Toplantı uzadı. Elbette, herkes yoruldu.", "AI-E4"), [])
        reply = text + "\n\n`pip install` komutunu çalıştırın.\n\nUmarım işinize yarar. Başka sorunuz olursa yazın."
        self.assertEqual(engine.lint(reply)["register"], "sohbet")

    def test_number_forms_round_one(self):
        self.assertEqual([f["suggestion"] for f in hits("Önlem almış mıydı.", "UN-08")], ["mıydı?"])
        self.assertTrue(hits("Kasım 5, 2026 günü yangın çıktı.", "NK-07"))
        self.assertEqual(hits("Kitabın 2nd edition baskısı.", "NK-07"), [])
        self.assertTrue(hits("Yatakhanede 1,200 işçi kalıyordu.", "NK-05B"))
        self.assertEqual(hits("Yük 2,500 ton geldi.", "NK-05B"), [])
        self.assertEqual(engine.fix("Olayda üç-beş işçi etkilendi."), "Olayda üç beş işçi etkilendi.")

    def test_sentence_after_closing_quote(self):
        # a quote that ends its own sentence: the next sentence still opens after it
        for q in ("“Açılışı bekliyorduk.”", '"Açılışı bekliyorduk."'):
            text = "Müdür şunları söyledi: %s Bu durum, bölgeye duyulan güvenin bir göstergesidir." % q
            self.assertTrue(hits(text, "AI-B17"), text)
        self.assertTrue(hits("Ekip “Süre kısa.” dedi. Çok haklısınız.", "AI-D1"))
        self.assertTrue(hits("Ekip “Süre kısa!” dedi. Unutmayın, her adım önemli.", "AI-D6"))
        self.assertEqual(hits("Müdür “Bu durum, güvenin bir göstergesidir” dedi.", "AI-B17"), [])

    def test_word_note_does_not_hide_pattern(self):
        # DZ-02 on zeka sits inside AI-E6: both are reported
        ids = [f["id"] for f in engine.lint("Ben bir yapay zeka modeliyim.")["findings"]]
        self.assertIn("AI-E6", ids)
        self.assertIn("DZ-02", ids)

    def test_question_mark_then_ellipsis(self):
        self.assertEqual([f["suggestion"] for f in hits("Peki ya fırın?...", "UN-03")], ["?.."])
        self.assertEqual(engine.fix("Peki ya fırın?..."), "Peki ya fırın?...")  # the Kılavuz allows it
        self.assertEqual(hits("Gruplar ((?…) ile) adlandırılır.", "UN-03"), [])


if __name__ == "__main__":
    unittest.main()
