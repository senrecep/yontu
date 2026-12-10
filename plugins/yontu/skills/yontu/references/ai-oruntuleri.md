# Yapay zekâ ve çeviri izleri

Ne zaman oku: Linter çalışmadığında metni elle taramak, bir bulguyu açıklamak ya da neyin
gerçekten iz olduğuna karar vermek için. Kalıplar kod içinde, önce örnekleri alıntı
bloğunda verilir.

Her kalıbın yanında linterin onu nasıl yakaladığı yazar. "Tek geçiş": bir kez geçmesi yeter.
"Tekrar" ya da "yoğunluk": kalıp bir kez geçince linter susar, ancak belirtilen sayıda ya da
oranda geçince bilgi notu verir. Böyle bir kalıbı tek cümleyle deneyen bulgu görmez. "Tür": yalnız adı geçen
türlerde çalışır. "Yok": linterde kural yoktur, yalnız elle aranır. Kural adı kimliğin önüne
`AI-` eklenerek bulunur (B12 → AI-B12). `hukuk` ve `edebi` türünde bu kuralların hiçbiri
çalışmaz, yalnız `tdk` katmanı çalışır. Bazıları akademik ve resmî türde de kapalıdır (A5,
A6, C1, C2, C7); `yontu explain KİMLİK` hangi türlerde çalıştığını gösterir.

Bu kalıplar tek başına kanıt değildir. Bir kalıbın bir kez geçmesi doğaldır. Sorun yoğunluk
ve bir arada görülmedir. Kısa metinde (50 sözcüğün altında) tek tek say, 50-150 sözcükte en
az iki eşleşme ara, daha uzun metinde oranlara bak. Akademik ve hukuk metninde eşikler üç kat
yüksektir.

## A. Sözcük ve kalıp

A1 Önem şişirme. `kilit rol`, `kritik öneme sahip`, `hayati önem taşır`,
`vazgeçilmez bir hâle gelmiştir`, `çığır açan`, `devrim niteliğinde`. Önemi gösteren bilgi
varsa onu bırak, şişirmeyi sil. Bilgi yoksa düz "önemli" yeter.
İstisna: `kritik/hayati önem taşır`, `kritik öneme sahip` ve `kritik bir rol oynar` tek
geçişte de bilgi notu alır (A1C, A1B). A1C kalıbı ölçümde insan metninde seyrek, YZ metninde sık çıktı.
Linter: AI-A1 tekrar (2), AI-A1B ve AI-A1C tek geçiş.

A2 Hafif fiil. `gerçekleştirmek`, `sağlamak`, `yapmak`, `bulunmak`, `etmek` ile kurulan
adlaştırma. "Kurulum işlemini gerçekleştirmek" yerine "kurmak". Ayrıntı `yogunlastirma.md`.
Linter: YS-A kuralları (`yogunluk`), tek geçiş.

A3 Boş sıfat. `kapsamlı`, `bütüncül`, `eşsiz`, `benzersiz`, `paha biçilmez`, `yenilikçi`,
`dinamik`, `sorunsuz`, `zengin bir mozaik`. Ölçülebilir bir özellik yoksa sil.
Linter: AI-A3 yoğunluk (3), AI-A3B (`eşsiz bir deneyim`) tek geçiş.

A4 Moda mecaz. `yolculuk`, `goblen`, `manzara`, `ekosistem`, `senfoni`, `sinerji`,
`yol haritası`, `X'in dinamik dünyasında`. Düz adı kullan: "yeni bir yolculuk" yerine "yeni
bir iş", ama yalnız girdi bunu söylüyorsa.
Linter: AI-A4 tekrar (2); `kariyer yolculuğu` türü AI-L3B tek geçiş.

A5 Bürokratik geçiş. `Bu bağlamda`, `Bu çerçevede`, `Bu doğrultuda`, `Öte yandan`,
`Bununla birlikte`, `Bunun yanı sıra`, `Ek olarak`, `X kapsamında`, `X noktasında`.
Bkz. `baglaclar.md`.
Linter: AI-A5 tekrar (2), cümle başında `Bu bağlamda` AI-A5B tek geçiş.

A6 Kalıp açılış. `Günümüzde`, `Dijital çağda`, `Hepimizin bildiği gibi`,
`Bu yazıda X'i ele alacağız`, `Gelin birlikte inceleyelim`. İlk cümle doğrudan konuya girer.
Linter: AI-A6 ve AI-A6B tek geçiş.

A7 Kalıp kapanış. `Sonuç olarak`, `Özetle`, `Tüm bunlar göz önüne alındığında`,
`Unutmayın`. Metin zaten özetliyorsa kapanış paragrafını sil. Yeni bilgi taşıyorsa bağlacı
sil, cümleyi bırak.
Linter: AI-A7 ve AI-A7B tek geçiş.

A8 Dolgu. `Önemle belirtmek gerekir ki`, `Unutulmamalıdır ki`, `tam da`, `gerçekten de`,
`esasen`, `nihayetinde`. Sil. Tek bir "aslında" sorun değildir.
Linter: AI-A8 tek geçiş.

> Önce: Günümüzde giderek önem kazanan veri güvenliği, şirketler için kritik bir rol oynamaktadır.

Sonra: Veri güvenliğinin şirketler için önemi giderek artıyor.

## B. Çeviri kalıpları

| Kimlik | Kalıp | Ne yap | Linter |
|---|---|---|---|
| B1 | `günün sonunda` | "sonuçta" ya da sil | tek geçiş |
| B2 | `masaya getirmek` | "önermek", "sunmak" | tek geçiş |
| B4 | `-e sahip olmak` | "-lI", "var": "üç odası var" | yok |
| B5 | gereksiz `tarafından` | etken çatı, özne biliniyorsa | yoğunluk (3) |
| B6 | `bir X olarak` | "X olarak" ya da "-ken", çoğu zaman sil | yok |
| B8 | `bir güncelleme yaptık` | "güncelledik" | YS-A06 gibi `yogunluk` kuralları, tek geçiş |
| B9 | her cümlede `-Abilir` | kesin bilgi kesin söylenir, ama girdideki çekinceyi koru | yok |
| B10 | `ve` zinciri | ekle bağla, cümleyi böl | yok |
| B11 | üçten uzun tamlama zinciri | fiil cümlesine çevir | yok |
| B12 | `bu, … anlamına gelir` | "demek ki", "yani" | tekrar (2): tek `Bu, … anlamına gelir` bulgu vermez |
| B13 | `Sadece X değil, aynı zamanda Y` | "X olduğu kadar Y", "hem X hem Y" | tek geçiş |
| B14 | `sizi iyi bulur` | sil | tek geçiş |
| B15 | `çekinmeyin`, `çekinmeden` | "yazabilirsiniz", "sorabilirsiniz" | tek geçiş |
| B16 | `dört gözle bekliyorum`, `sabırsızlanıyoruz` | "bekliyorum" ya da sil | tek geçiş; ikisi de yalnız birinci kişide (`dört gözle bekledi` anlatıdır), `sabırsızlan-` yalnız şimdiki zamanda, `heyecanlıyız` ve `merakla bekliyoruz` yok |
| B17 | `X'in bir kanıtıdır` | "X'i gösterir", kanıt basamağını koru | tek geçiş, yalnız sıfatla (`canlı bir kanıtı`); sıfatsız `X'in bir kanıtıdır` yok |
| B18 | `emin olun` | "kontrol edin", "denetleyin" | tekrar (2) |
| B19 | `önemini vurgular` | ne vurguladığını yaz ya da sil | tek geçiş |
| B28 | gereksiz zamir (`ben`, `biz`, `siz`) | kişi eki yeter | yok |
| B29 | gereksiz `bir` | `önemli bir şekilde` → "önemli ölçüde" | YS-B kuralları (`hızlı bir şekilde`), tek geçiş |
| B30 | pleonazm | bkz. `yogunlastirma.md` D ailesi | YS-D kuralları, tek geçiş |

> Önce: Bu uygulama, kullanıcıların verilerine erişim sağlayabilmesi için birçok özelliğe sahiptir.

Sonra: Uygulamanın, kullanıcıların verilerine erişebilmesi için birçok özelliği var.

## C. Söz dizimi ve biçim

C1 `-mAktAdIr` yoğunluğu. Blog ve e-postada %15'in üstü, akademik metinde %45'in üstü
yapay okunur. Geniş ya da şimdiki zamana çevir. Akademik ve hukuk metninde tek tek
dokunma.
Linter: AI-C1 oran; AI-C1B yalnız bazı türlerde (`--tur blog`, `readme`, `sohbet`…) tek geçiş.

C2 `-mIştIr` ve `-DIr` sonu. Tanım cümlesinde `-DIr` doğaldır. Her cümle `-DIr` ile bitiyorsa
(%40 ve üstü) bir kısmını çıkar: "Bu yöntem hızlıdır." → "Bu yöntem hızlı."
Linter: AI-C2 oran.

C3 `-ArAk` zinciri. AI metinlerinde çok sık. Bir cümlede bir kez kullan. Bkz.
`cumle-turleri.md` zarf-fiil paleti.
Linter: AI-C3 oran, AI-C3B tekrar (2).

C4 Tekdüze cümle uzunluğu. Uzunlukları türün bandı içinde değiştir. Yalnız bilgi notudur.
Linter: AI-C4, metnin bütününe bakar.

C5 Adlaştırma. `-mAsI`, `-mA` zinciri. Fiili geri getir.
Linter: AI-C5 yoğunluk (4).

C6 `olarak` yığını. `etkili olarak`, `sonuç olarak`, `bir araç olarak`. Çoğu silinir.
Linter: AI-C6 yoğunluk (3).

C7 Öznesiz edilgen gereklilik. `yapılması gerekmektedir`. Kipi koruyarak "-mAlI" ya da emir:
"yapılmalıdır", teknik metinde "yapın".
Linter: AI-C7 edilgen cümle oranı; `yapılması gerekmektedir` tek başına bulgu almaz.

C8 Üçlemeler. Her listede üç öge, her cümlede üç sıfat. Gerçek öge sayısını koru, süs
sıfatı sil.
Linter: AI-C8 tekrar (aynı paragrafta 2).

C9 `X değil, Y` karşıtlığı. Metinde bir kez geçmesi doğaldır. Her paragrafta geçiyorsa bir
kısmını düz bildirime çevir, ama olumsuzluğun taşıdığı bilgiyi silme.
Linter: AI-C9 yoğunluk (2).

C10 Retorik soru ve hemen ardından yanıt. `Peki neden? Çünkü…`, `Cevap basit:`. Bildirme
cümlesine çevir.
Linter: AI-C10 ve AI-C10Q tekrar (2), `Cevap basit:` AI-C10B tek geçiş.

C11 Noktalı virgül ve virgül yoğunluğu. Kocagül (2026): noktalı virgül AI metinlerinin
%76,8'inde, insan metinlerinin %15,2'sinde. Akademikte dokunma, diğer türlerde yeniden
yazarken üretme.
Linter: AI-C11 tek geçiş, yalnız blog, haber, e-posta, arayüz gibi türlerde.

C12 Cümle içi uzun çizgi ve aralıklı kısa çizgi. Virgül, ayraç ya da bitişik kısa çizgi
kullan.
Linter: CZ-01, CZ-02, CZ-03 (`tdk`, uyarı) tek geçiş.

C13 Biçim kalıpları. `**Kalın etiket:**` ile başlayan maddeler, başlıklarda Title Case
(`Ve`, `İle` büyük), her başlıkta emoji, eğik çizgili seçenek yığını, her terime tırnak.
Düz metne istenmediyse markdown koyma. Tek bir kalın vurgu sorun değildir.
Linter: AI-C13 tekrar (3), AI-C13B ile AI-C13D yoğunluk, AI-C13C ve AI-C13E tekrar (3).

C14 Eş anlamlı döndürme. Aynı kavram için her cümlede başka sözcük. Terimi koru, tekrar
doğaldır.
Linter: AI-C14 tekrar (3).

C15 `-sA dA … aslında … göstergesidir` kalıbı. Düz yargıya çevir.
Linter: yok.

C16 Sahte aralık. `Küçük işletmelerden dev holdinglere kadar` gibi iki uç arası boş kapsam.
Somut kapsam yoksa sil.
Linter: AI-C16 tek geçiş.

C17 Tekdüze deyim. Her paragrafta bir deyim. Metin başına bir iki deyim yeter.
Linter: yok.

## D. Ton

| Kimlik | Ad | Örnek kalıp | Linter |
|---|---|---|---|
| D1 | Dalkavukluk | `Harika bir soru!`, `Çok haklısınız` | tek geçiş |
| D2 | Terapist dili | `Bu duyguların çok normal`, `Kendine nazik ol` | tek geçiş |
| D3 | Aşırı çekince | `bir ölçüde`, `belli bir düzeyde`, `olabileceği düşünülebilir` | tekrar (aynı cümlede 3) |
| D4 | Bilgi sınırı notu | `Bilgilerim şu tarihe kadar` | AI-E7 tek geçiş (`bilgi kesme tarihim`) |
| D5 | Belirsiz otorite | `Uzmanlar diyor ki`, `Araştırmalar gösteriyor ki` (kaynaksız) | tek geçiş |
| D6 | Motivasyon kapanışı | `Unutma, başarı bir yolculuktur!` | tek geçiş |
| D7 | Aforizma | `Kitaplar bizi biz yapar.` türü genel yargı, girdide yoksa | tek geçiş, yalnız `başarının anahtarı` türü |
| D8 | Sahte samimiyet | `Açık konuşayım`, `Sana bir sır vereyim` | tek geçiş |
| D9 | Boş doğrular | `Her şeyin bir dengesi vardır` | tek geçiş |
| D10 | Uydurma vaka | `Geçen yıl bir müşterimiz…` (girdide yoksa) | yok |
| D11 | Kayıt kayması | resmî metinde argo, sohbette resmî yazı dili | yok |
| D12 | Broşür dili | `hayalinizdeki`, `bir tık uzağınızda` | AI-D12 tekrar (2); AI-D12P tek geçiş, yalnız pazarlama türünde |

D3 için dikkat: Girdideki gerçek çekince korunur. Yalnız üst üste binmiş çekinceleri
(`muhtemelen … olabileceği düşünülebilir`) tek çekinceye indir.

D5 ve D10 için: Kaynağı ya da vakayı sen ekleme. Silmek ya da yazara sormak gerekir.

## E. Sohbet botu kalıntısı

`Umarım yardımcı olur`, `Başka sorunuz olursa`, `Dilerseniz…`, `Elbette!`, `İşte…`,
`Bir yapay zekâ olarak`, `[Adınız]` gibi doldurulmamış yer tutucular, düz metinde markdown,
`Bu yazıda…`, baştaki ve sondaki özet (özet sandviçi), `**Not:**`,
`Aşağıda … bulabilirsiniz`.

Hepsi silinir. Yer tutucuyu silme, yazara bırak.

Linter: AI-E1 ile AI-E14 arasındaki kurallar tek geçiş (`**Not:**` kutusu AI-E13 tekrar,
2). Oturumdaki yanıtların aynı kalıpla açılıp kapanması AI-E15, yalnız sohbet türünde.

> Önce: Elbette! İşte istediğiniz e-posta taslağı. Umarım işinize yarar!

Sonra: (yalnızca taslağın kendisi)

## Kanıt düzeyi

Linter her `ai-iz` kuralına bir etiket koyar:
- `veri`: Türkçe derlem çalışmasıyla ölçülmüş (örneğin noktalı virgül, `-ArAk`).
- `hakem`: stil rehberlerinde ya da uzman değerlendirmesinde geçen.
- `hipotez`: gözleme dayanan, henüz ölçülmemiş. En çok `info` düzeyindedir.

## İz sayılmayanlar

- Kusursuz yazım tek başına AI kanıtı değildir.
- Cümleye "Ama" ya da "Ve" ile başlamak. İnsan yazılarında sık görülür.
- Eksiltili cümle. İnsan metinlerinde AI metinlerinden çok daha sık geçer.
- Akademik `-mAktAdIr`, yöntem bölümünde edilgen, tanımda `-DIr`.
- Resmî kayıtta resmî sözcük.
- Gerçek liste.
