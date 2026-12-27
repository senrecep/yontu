# yontu English

[English](ENGLISH.md)

![yontu English tanıtım kartı](../site/public/og-english.png)

Bu sayfa, bu depodaki ikinci ürün olan yontu English için alınan kararları özetler. Ana ürün Türkçe humanizer ve TDK denetleyicisi yontu olarak kalır. Ürünün web sayfası: <https://senrecep.github.io/yontu/english/>.

## Ne yapar

yontu English, ajanların yazdığı İngilizce metin için çevrim dışı çalışan bir denetleyicidir. Yapay zekâ kalıplarını ve üslup sorunlarını işaretler, her bulgunun kanıt etiketi vardır. Yeniden yazılan metni bir sadakat kapısından geçirir. Yapay zekâ dedektörü değildir: bir bulgu metinde bir kalıp olduğunu söyler, metni kimin yazdığını söylemez.

Paket [english/yontu-english/](../english/yontu-english/README.md) klasöründedir. Üç katmanda (`ai`, `style`, `density`) 31 kuralı, üç register'ı (`docs`, `commit`, `blog`), algılanamayan metin için `neutral` register'ı ve bu register'ların altında on türü (`--genre`) vardır. `yontu-english compare ESKİ YENİ` komutu, yeni metin bir sayı, tarih, ad, URL ya da kod eklediğinde veya olumsuzluk sayısı değiştiğinde hata verir. Komut satırı aracı, MCP sunucusu, düzenleme sonrası kancası, Stop kancası ve iki komutlu bir eklenti olarak gelir. MCP sunucusu stdio ya da Streamable HTTP (`yontu-english mcp --http`) üzerinden çalışır ve `humanize`, `tighten` istemlerini sunar. stdio üzerinden `lint_text`, `compare_texts` ve `get_style_guide` araçlarını listeler. `YONTU_ENGLISH_MCP_TOOLS=full` verilirse 9 aracın hepsini listeler. HTTP üzerinden her zaman 9 aracı listeler. Barındırılan kopyası oturum açmadan `https://yontu.senrecep.com/en/mcp` adresinde çalışır. Eklenti Claude Code'a (önce `/plugin marketplace add senrecep/yontu`, sonra `/plugin install yontu-english@yontu`), Codex'e (önce `codex plugin marketplace add senrecep/yontu`, sonra `codex plugin add yontu-english@yontu`) ve Copilot CLI'a (önce `copilot plugin marketplace add senrecep/yontu`, sonra `copilot plugin install yontu-english@yontu`) kurulur. PyPI'da da var: `pipx install yontu-english`.

## Ad

Görünen ad "yontu English", marka küçük harfle yazılır. Bütün kimlikler `yontu-english` adını taşır: PyPI dağıtımı, komut, skill, Claude Code eklentisi ve MCP sunucusunun adı. MCP Registry kaydı `io.github.senrecep/yontu-english` adındadır. Python içe aktarma paketinin adı `yontu_english`.

Ayar dosyası (`.yontu-english.json`) ve kural kapatma yorumları (`<!-- yontu-english-disable -->` ve benzerleri) ayrı adlar taşır. Türkçe ile İngilizcenin karıştığı bir dosyada bir denetleyici için yazılan yorum öbürünü susturmamalı.

Düşünülüp bırakılan adlar: İngilizce araç için ayrı bir marka adı ve `yontu-en`. İkincisi bir ürün adı gibi değil, yontu'nun bir profili gibi okunuyor.

## Tek depo, iki paket

yontu English ayrı bir depoda değil, aynı depoda ikinci paket olarak durur. Kendi sürüm numarası vardır. Ayrı değişiklik günlüğü [english/yontu-english/CHANGELOG.md](../english/yontu-english/CHANGELOG.md) dosyasındadır. Sürüm etiketleri 0.1.0 sürümünden beri `yontu-english-vX.Y.Z` biçimindedir ve release-please ile oluşur. `yontu` paketinden yalnızca [contracts/README.md](../contracts/README.md) dosyasında listelenen adları içe aktarır. Böylece kural yürütücüsü, MCP katmanı ve kanca yardımcıları tek kopya kalır. yontu English'i kuran kişi Türkçe veriyi de kurar, bunun maliyeti küçüktür. İki paketin katkıcıları ya da sürüm temposu ayrışırsa depo ikiye bölünür.

## Önce Türkçe

İngilizce işi, Türkçe taraf her cümlenin dilini ayırt edebildikten sonra başladı. Bu dil raporu [lang-report.md](lang-report.md) dosyasında anlatılıyor. İki denetleyici aynı raporu okur: yontu Türkçe cümleleri, yontu English İngilizce cümleleri denetler. Bu yüzden ikisi aynı dosyada birlikte çalışabilir.

## Kapsam

Dil bilgisi ve yazım denetimi kapsam dışıdır. Tanımlık, edat, uyum ve zaman kullanımı denetlenmez. Bu iş için Harper ya da LanguageTool kullanılabilir. İngilizce dil bilgisi bir gün kapsama girerse önce Türkçe ürünün [calibration.md](calibration.md) dosyasındaki "Türkçe tamam" kapısını geçmesi beklenir.

## Kural düzeyleri

Hiçbir İngilizce kural hata düzeyinde değildir. `ai` katmanındaki kurallar en çok uyarı verir ve metni kendisi düzeltmez. Tek otomatik düzeltme `density` katmanındadır: `yontu-english lint DOSYA --fix` (ya da MCP aracı `fix_text`) dört uzun kalıbı kısaltır. Bunlar "due to the fact that", "for the purpose of", "at this point in time" ve yan cümleyi başlattığı yerde "in order to" kalıbıdır. Her düzeltmeden önce cümleye sadakat denetimini uygular. Bu denetim sayıya, ada, olumsuzluğa ve kipliğe bakar; bunlardan biri değiştiyse düzeltmeyi atlar. Öteki her değişikliği ajan ya da yazar yapar. Her kuralın bir kanıt etiketi vardır. Kalıbı henüz sınanmamış bir kural bilgi düzeyinde kalır. Kalıbını incelenmiş bir kaynağın doğruladığı kural uyarı düzeyine çıkabilir. Bugün bunu yapan tek kural, belgede unutulmuş sohbet yanıtı metnini yakalayan kuraldır. "Kendi ölçümümüzde geçti" anlamına gelen etiket, ancak bu ölçüm kurulduktan ve kural onu geçtikten sonra verilir.

## Kurallar nasıl ölçülüyor

Ölçme yöntemi, herhangi bir sonuç yayımlanmadan önce sabitlendi:

- Depoya üçüncü taraflara ait derlem metni girmez. Bir indirme betiği her derlemi sabit bir adresten ve sağlama toplamıyla indirir, depo dışında tutar. Depoya yalnızca betik ve toplu ölçümler girer.
- Her kural için insan metninde ve model metninde 1.000 sözcükte kaç kez tetiklendiği ve bu iki oranın birbirine oranı raporlanır. Bu orana ayrışma denir, duyarlılık denmez. Duyarlılık yalnızca hedef kalıpların insanlarca elle işaretlendiği alt kümede raporlanır.
- Sınanmamış bir kural bilgi düzeyinden çıkmak, herhangi bir kural da ölçüm etiketini almak için [ROADMAP.md](../ROADMAP.md) dosyasındaki Türkçe ölçümle aynı uyarı sınırının altında kalmalı. Bu sınır hem ana dili İngilizce olan yazarlarda hem de ana dili İngilizce olmayan yazarlarda sağlanmalı.
- Register eşikleri insan metnindeki dağılımdan seçilir, sonra dondurulur ve derlemin ayrılmış bölümünde raporlanır.
- Kör değerlendirmede değerlendiriciler metnin kaynağını ve onu hangi kuralın işaretlediğini bilmez. Dil modeli başvuru etiketi yazmaz, yanlış alarm kararı vermez.
- Her `ai` kuralı her sürümde yeniden ölçülür. Modellerin artık fazla kullanmadığı bir kalıp emekliye ayrılır.

İlk ölçüm [calibration.md](calibration.md#english-round-2026-12-06) dosyasında yayımlandı: 738 insan metni, 7 model ailesinin 1.049 cevabıyla karşılaştırıldı. Hiçbir kural iki yazar grubunun hiçbirinde uyarı sınırının üstünde bulgu yayımlamıyor. Ham oranda yalnız EDN-01 (uzun söz kalıpları) sınırı aşıyor, bu yüzden bilgi düzeyinde kalıyor. Bugünkü `ai` kuralları 2026 modellerinin metninde çok az tetikleniyor. Derlemin geliştirme bölümünden çıkarılan altı kural, EAI-12'den EAI-17'ye, ayrılmış bölümde model metnini insan metninden zayıf da olsa ayırıyor (AUC 0,52 ile 0,61 arası; bkz. [birinci tur](calibration.md#english-rules-mined-2026-12-07) ve [ikinci tur](calibration.md#second-round-2026-12-07)). Kör incelemeden geçene kadar bilgi düzeyinde kalıyorlar. İnsanların yaptığı kör inceleme henüz yapılmadığı için hiçbir kural ölçüm etiketini almadı. Derlem [yontu-derlem](https://github.com/senrecep/yontu-derlem) deposunda yayımlandı.
