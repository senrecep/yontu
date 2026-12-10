# Yapay zekâ ve çeviri izleri

Ne zaman oku: Linter çalışmadığında metni elle taramak, bir bulguyu açıklamak ya da neyin
gerçekten iz olduğuna karar vermek için. Kalıplar kod içinde, önce örnekleri alıntı
bloğunda verilir.

Her kalıbın yanında linterin onu nasıl yakaladığı yazar. "Tek geçiş": bir kez geçmesi yeter.
"Tekrar" ya da "yoğunluk": kalıp bir kez geçince linter susar, ancak belirtilen sayıda ya da
oranda geçince bilgi notu verir. Böyle bir kalıbı tek cümleyle deneyen bulgu görmez.
"Yoğunluk (3)" en az 3 demektir; eşik metin uzadıkça 300 sözcük başına bir orana göre
yükselir (B5'te 4,5, A3'te 2). 330 sözcüklük metinde B5 için eşik 5'tir. Bulgu iletisi o
metindeki eşiği yazar. "Tür": yalnız adı geçen
türlerde çalışır. "Yok": linterde kural yoktur, yalnız elle aranır. Kural adı kimliğin önüne
`AI-` eklenerek bulunur (B12 → AI-B12). Derlemden sonradan çıkarılan kuralların bir kısmı
(A9 ile A13, B25 ile B27, C18 ile C25, D13 ile D20, L ailesi) burada satır almaz; onları
`yontu explain KİMLİK` açıklar. Tırnak içindeki söz ve blok alıntı başkasının sözüdür: kalıp
kuralları orada çalışmaz, sayım ve yoğunluk kuralları bütün metni okur. `hukuk` ve `edebi` türünde bu kuralların hiçbiri
çalışmaz, yalnız `tdk` katmanı çalışır. Bazıları akademik ve resmî türde de kapalıdır (A5,
A6, C1, C2, C7); cümle başındaki `Bu bağlamda,` (A5B) kurumsal türde, basın bülteninde de
kapalıdır. `yontu explain KİMLİK` hangi türlerde çalıştığını gösterir.

Bu kalıplar tek başına kanıt değildir. Bir kalıbın bir kez geçmesi doğaldır. Sorun yoğunluk
ve bir arada görülmedir. Kısa metinde (50 sözcüğün altında) tek tek say, 50-150 sözcükte en
az iki eşleşme ara, daha uzun metinde oranlara bak. Akademik ve hukuk metninde eşikler üç kat
yüksektir.

## A. Sözcük ve kalıp

A1 Önem şişirme. `kilit rol`, `kritik öneme sahip`, `hayati önem taşır`,
`vazgeçilmez bir hâle gelmiştir`. Önemi gösteren bilgi
varsa onu bırak, şişirmeyi sil. Bilgi yoksa düz "önemli" yeter.
İstisna: `kritik/hayati önem taşır`, `kritik öneme sahip` ve `kritik`, `hayati` ya da
`belirleyici bir rol oynar` tek geçişte de bilgi notu alır (A1C, A1B). A1C kalıbı ölçümde insan
metninde seyrek, YZ metninde sık çıktı. `kilit rol` tek başına bulgu vermez: spor haberinde
olağan sözdür.
Linter: AI-A1 tekrar (2), AI-A1B ve AI-A1C tek geçiş. AI-A1 `kilit rol oynar`, `kilit rol
üstlenir` ve `vazgeçilmez bir hâle gelmiştir` biçimlerini de sayar. AI-A1 çıktığında aynı metindeki A1B ve
A1C ayrıca bildirilmez.

A2 Hafif fiil. `gerçekleştirmek`, `sağlamak`, `yapmak`, `bulunmak`, `etmek` ile kurulan
adlaştırma. "Kurulum işlemini gerçekleştirmek" yerine "kurmak". Ayrıntı `yogunlastirma.md`.
Linter: YS-A kuralları (`yogunluk`), tek geçiş.

A3 Boş sıfat. `kapsamlı`, `bütüncül`, `eşsiz`, `benzersiz`, `paha biçilmez`, `yenilikçi`,
`dinamik`, `sorunsuz`, `zengin bir mozaik`, `çığır açan`, `devrim niteliğinde`. Ölçülebilir
bir özellik yoksa sil.
Linter: AI-A3 yoğunluk (3), AI-A3B (`eşsiz bir deneyim`) tek geçiş. `zengin bir mozaik` A4
mecazı olarak sayılır. `dinamik` sayılmaz: insan metninde çoğu zaman teknik anlamdadır
(dinamik bellek, dinamik içerik; derlemde 7/8.776 insan metni, YZ 2/2.800).

A4 Moda mecaz. `yolculuk`, `goblen`, `manzara`, `ekosistem`, `senfoni`, `sinerji`,
`yol haritası`, `X'in dinamik dünyasında`. Düz adı kullan: "yeni bir yolculuk" yerine "yeni
bir iş", ama yalnız girdi bunu söylüyorsa.
Linter: AI-A4 tekrar, en az iki ayrı mecaz (`yolculuk` ile `sinerji`; aynı mecazın tekrarı
sayılmaz, gezi yazısında yolculuk düz anlamdadır). `manzara` yok: insan metninde çoğu düz
anlamda geçti (96/8.776 metin, YZ 12/2.800). `kariyer yolculuğu` türü AI-L3B tek geçiş.

A5 Bürokratik geçiş. `Bu bağlamda`, `Bu çerçevede`, `Bu doğrultuda`, `Öte yandan`,
`Bununla birlikte`, `Bunun yanı sıra`, `Ek olarak`, `X kapsamında`, `X noktasında`.
Bkz. `baglaclar.md`.
Linter: AI-A5 tekrar (2), cümle başında `Bu bağlamda` AI-A5B tek geçiş.

A6 Kalıp açılış. `Günümüzde`, `Dijital çağda`, `Hepimizin bildiği gibi`,
`Bu yazıda X'i ele alacağız`, `Gelin birlikte inceleyelim`. İlk cümle doğrudan konuya girer.
Linter: AI-A6 ve AI-A6B tek geçiş; AI-A6 yalnız metnin ilk sözünde (başlığın altında da).
`Finansın sürekli değişen dünyasında`, `Pazarlamanın dinamik dünyasında` da ilk sözse AI-A6
sayılır; metnin içindeki aynı tamlama A4'te ikinci bir mecazla birlikte sayılır.
`Bu yazıda X'i ele alacağız` AI-E11 ile yakalanır (E bölümü).
`Gelin birlikte inceleyelim` AI-D20 tek geçiş: `Gelin` virgüllü de yazılsa, `hep birlikte`
gelse de, ardından cümleyi bitiren her `-AlIm` eylemiyle sayılır (`Gelin, konunun içine
birlikte girelim`). `beraber` sayılmaz: derlemde `Gelin ... beraber inceleyelim` yalnız insan
blog yazılarında geçti.

A7 Kalıp kapanış. `Sonuç olarak`, `Özetle`, `Tüm bunlar göz önüne alındığında`,
`Unutmayın`. Metin zaten özetliyorsa kapanış paragrafını sil. Yeni bilgi taşıyorsa bağlacı
sil, cümleyi bırak.
Duyuru kalıbı `paylaşmaktan büyük mutluluk duyuyoruz`, `sizi görmekten mutluyuz` da böyledir:
ne olduğunu doğrudan söyle.
Linter: AI-A7 ve AI-A7B tek geçiş; duyuru kalıbı AI-L6 tek geçiş, yalnız birinci çoğul kişide.
AI-A7B yalnız metnin son paragrafını açan `Sonuç olarak` için çalışır; ortadaki bir paragrafta
insan metninde de sık geçer. Ardından imza, `Not:` ya da Kaynakça gelirse sayılmaz: bu biçimi insan
blogları da yazıyor.
`Unutmayın` AI-D6 ile yakalanır. Cümle başındaki `Özetle,` yok: insan blog metninde YZ
metninden sık (19/8.776 ve 2/2.800 metin).

A8 Dolgu. `Önemle belirtmek gerekir ki`, `Unutulmamalıdır ki`, `tam da`, `gerçekten de`,
`esasen`, `nihayetinde`. Sil. Tek bir "aslında" sorun değildir.
Linter: AI-A8 tek geçiş, `Unutulmamalıdır ki` ve `(Önemle) belirtmek gerekir ki` türü
kalıplarda. `tam da`, `gerçekten de`, `esasen`, `nihayetinde` yok: insanlar da sık yazar,
elle bakılır.

> Önce: Günümüzde giderek önem kazanan veri güvenliği, şirketler için kritik bir rol oynamaktadır.

Sonra: Veri güvenliğinin şirketler için önemi giderek artıyor.

## B. Çeviri kalıpları

| Kimlik | Kalıp | Ne yap | Linter |
|---|---|---|---|
| B1 | `günün sonunda` | "sonuçta" ya da sil | tek geçiş, yalnız cümle başında ve ardından virgül ya da `hepimiz`, `herkes`, `önemli olan`, `her şey` gelince; öteki kullanımlar yok, insan metninde YZ metni kadar sık (25/8.776 ve 8/2.800 metin), çoğu zaman düz anlamda (`Günün sonunda eve döndük`) |
| B2 | `masaya getirmek` | "önermek", "sunmak" | tek geçiş |
| B4 | `-e sahip olmak` | "-lI", "var": "üç odası var" | yok |
| B5 | gereksiz `tarafından` | etken çatı, özne biliniyorsa | yoğunluk (3) |
| B6 | `bir X olarak` | "X olarak" ya da "-ken", çoğu zaman sil | yok |
| B8 | `bir güncelleme yaptık` | "güncelledik" | YS-A06 gibi `yogunluk` kuralları, tek geçiş |
| B9 | her cümlede `-Abilir` | kesin bilgi kesin söylenir, ama girdideki çekinceyi koru | yok |
| B10 | `ve` zinciri | ekle bağla, cümleyi böl | yok |
| B11 | üçten uzun tamlama zinciri | fiil cümlesine çevir | yok |
| B12 | `bu, … anlamına gelir` | "demek ki", "yani" | tekrar (2): tek `Bu, … anlamına gelir` bulgu vermez, çünkü insan metninde YZ metni kadar sık (21/8.776 ve 8/2.800 metin); cümle başındaki `Bu,` biçimi de insan metninde daha sık çıktı |
| B13 | `Sadece X değil, aynı zamanda Y`, `sadece X-mIyor, aynı zamanda Y` | "X olduğu kadar Y", "hem X hem Y" | tek geçiş |
| B14 | `sizi iyi bulur`, `seni iyi bulur`; `hepinizi`, `sizleri` + `iyi`, `sağlıklı`, `huzurlu` + `bulur` | sil | tek geçiş |
| B15 | `çekinmeyin`, `çekinmeden` | "yazabilirsiniz", "sorabilirsiniz" | tek geçiş: her fiille `-mAktAn çekinmeyin` (`aramaktan çekinmeyin`) ve `çekinmeden` + emir ya da `-Abilirsiniz` (`çekinmeden arayın`); `çekinmeden konuştu` anlatıdır, sayılmaz |
| B16 | `dört gözle bekliyorum`, `sabırsızlanıyoruz` | "bekliyorum" ya da sil | tek geçiş; ikisi de yalnız birinci kişide (`dört gözle bekledi` anlatıdır), `sabırsızlan-` yalnız şimdiki zamanda, `heyecanlıyız` ve `merakla bekliyoruz` yok |
| B17 | `X'in bir kanıtıdır` | "X'i gösterir", kanıt basamağını koru | tek geçiş: sıfatla (`canlı bir kanıtı`) ya da `Bu,`, `Bu durum`, `Bu da` ile açılıp `bir kanıtıdır`, `bir göstergesidir` ile biten cümlede; cümle içindeki sıfatsız `bir göstergesidir` yok, insan metninde de geçer |
| B18 | `emin olun` | "kontrol edin", "denetleyin" | tekrar (2) |
| B19 | `önemini vurgular` | ne vurguladığını yaz ya da sil | tek geçiş |
| B28 | gereksiz zamir (`ben`, `biz`, `siz`) | kişi eki yeter | yok |
| B29 | gereksiz `bir` | `önemli bir şekilde` → "önemli ölçüde" | YS-B kuralları (`hızlı bir şekilde`), tek geçiş |
| B30 | pleonazm | bkz. `yogunlastirma.md` D ailesi | YS-D kuralları, tek geçiş |
| B31 | `X'i ortaya koymaktadır` | "gösteriyor", "gösterdi" | tek geçiş, yalnız `-mAktAdIr`; akademik ve resmî türde kapalı, orada terimdir |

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
Linter: AI-C3 oran, AI-C3B tekrar (2). Tek cümledeki `-ArAk` zinciri bulgu vermez: üç
`-ArAk` taşıyan cümle insan metninde YZ metnine yakın sıklıkta (14 ve 19/1.000 metin).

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
Linter: AI-C11 tek geçiş, yalnız blog, haber, e-posta, arayüz gibi türlerde. Noktalı
virgülden önce aynı cümlede virgül varsa sayılmaz (`Fırın pahalı, çamur ucuz; sır ise
arada.`): Kılavuz noktalı virgülü virgüllü öğeleri ayırmak için de kullanır, linter bu
kullanımı ötekilerden ayıramadığı için virgüllü cümlenin hepsini dışarıda bırakır.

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
Linter: AI-C16 (`X'ten Y'ye, Z'den W'ye`) ve AI-C16B (`küçük X'lerden dev Y'lere kadar`) tek
geçiş. Karşıt sıfatsız `X'ten Y'ye kadar` yok: insanlar `X'ten tutun Y'ye kadar` diye ya da
düz anlamda sık yazar (insan 12/8.776, YZ 10/2.800 metin).

C17 Tekdüze deyim. Her paragrafta bir deyim. Metin başına bir iki deyim yeter.
Linter: yok.

## D. Ton

| Kimlik | Ad | Örnek kalıp | Linter |
|---|---|---|---|
| D1 | Dalkavukluk | `Harika bir soru!`, `Çok yerinde bir soru!`, `Mükemmel bir gözlem!`, `Çok iyi bir noktaya değindiniz`, `Çok haklısınız` | tek geçiş; `haklısınız` ve övgü sıfatlı `bir soru/gözlem/nokta` yalnız cümle başında ve ünlem ya da noktayla biterken |
| D2 | Terapist dili | `Bu duyguların çok normal`, `Böyle hissetmeniz çok doğal`, `Böyle kaygılanmanız çok anlaşılır`, `Kendine nazik ol`, `Kendinize şefkat gösterin`, `Kendinize biraz zaman tanıyın` | tek geçiş; `hissetmen`, `hissetmeniz` tek başına da (`Yorgun hissetmen çok normal`), başka ikinci kişi eylem adı (`düşünmen`, `kaygılanmanız`) `bu`, `böyle` ya da `bunu` ile; araya `çok`, `gayet`, `tamamen`, `son derece` girebilir; ardından `normal`, `doğal`, `anlaşılır`; `kendine karşı sabırlı ol` |
| D3 | Aşırı çekince | `bir ölçüde`, `belli bir düzeyde`, `olabileceği düşünülebilir` | tekrar (aynı cümlede 3; `belki`, `muhtemelen`, `kısmen`, `gibi görünüyor` de sayılır) |
| D4 | Bilgi sınırı notu | `Bilgilerim 2024 yılına kadar`, `Eğitim verilerim` | AI-E7 tek geçiş (`bilgi kesme tarihim`, `eğitim verilerim` ve hâl ekli biçimleri: `eğitim verilerime göre`, `verilerimde`; `bilgilerim` ya da `bilgim` + tarih + `kadar`: `2025'e kadar`, `2024 sonuna kadar`) |
| D5 | Belirsiz otorite | `Uzmanlar diyor ki`, `Araştırmalar gösteriyor ki`, `İstatistikler gösteriyor ki` (kaynaksız) | tek geçiş; cümlede kaynak varsa (`TÜİK verilerine göre`, `(Yılmaz, 2021)`) sayılmaz; `İstatistikler`, `Veriler`, `Anketler`, `Rakamlar` yalnız cümle başında, sahipsiz ve `gösteriyor ki` gibi `ki` ile (`TÜİK verileri gösteriyor`, `Bu veriler` sayılmaz) |
| D6 | Motivasyon kapanışı | `Unutma, başarı bir yolculuktur!` | tek geçiş, cümle başında `Unutma,` ya da `Unutmayın,`; ardından sayı, saat ya da gün gelen ya da `gerekiyor`, `şart`, `lazım` diyen gerçek hatırlatma (`Unutmayın, toplantı yarın 10.00'da`, `Unutmayın, başvuru için nüfus cüzdanı şart`) sayılmaz. Emirle biten hatırlatma (`Unutma, anahtarı paspasın altına bırak`) sayılır: YZ metni de `Unutmayın, … uyun` diye yazıyor |
| D7 | Aforizma | `Kitaplar bizi biz yapar.` türü genel yargı, girdide yoksa | tek geçiş, yalnız `başarının anahtarı` türü |
| D8 | Sahte samimiyet | `Açık konuşayım`, `Sana bir sır vereyim` | tek geçiş; `açık konuşmak gerekirse` yok, insan blog metninde geçti |
| D9 | Boş doğrular | `Her şeyin bir dengesi vardır` | tek geçiş, yalnız `her şeyin bir dengesi`, `zamanı`, `sırası var` ve `değişim kaçınılmazdır` türü |
| D10 | Uydurma vaka | `Geçen yıl bir müşterimiz…` (girdide yoksa) | yok |
| D11 | Kayıt kayması | resmî metinde argo, sohbette resmî yazı dili | yok |
| D12 | Broşür dili | `hayalinizdeki`, `hayallerinizdeki`, `bir tık uzağınızda`, `bir adım uzağınızda` | AI-D12 tekrar (2); AI-D12P tek geçiş, yalnız pazarlama türünde; düz `bir adım uzakta` sayılmaz |

D3 için dikkat: Girdideki gerçek çekince korunur. Yalnız üst üste binmiş çekinceleri
(`muhtemelen … olabileceği düşünülebilir`) tek çekinceye indir.

D5 ve D10 için: Kaynağı ya da vakayı sen ekleme. Silmek ya da yazara sormak gerekir.

## E. Sohbet botu kalıntısı

`Umarım yardımcı olur`, `Umarım yardımcı olabilmişimdir`, `Başka sorunuz olursa`,
`Başka bir konuda yardımcı olabilir miyim?`, `Dilerseniz…`, `Elbette!`, `İşte…`,
`Bir yapay zekâ olarak`, `Ben bir yapay zekâ modeliyim`, `[Adınız]` gibi doldurulmamış yer
tutucular (linter AI-E9 yalnız büyük harfle başlayanı görür: `[Adınız]`, `[Şirket Adı]`;
küçük harfli `[tarih]` sayılmaz, çünkü insan metninde köşeli ayraç içindeki küçük harfli
etiket çok yaygındır), düz metinde markdown, `Bu yazıda…`, baştaki ve sondaki özet (özet sandviçi),
`**Not:**`, `Aşağıda sizin için … listeledim`.

Hepsi silinir. Yer tutucuyu silme, yazara bırak.

Linter: AI-E1 ile AI-E14 arasındaki kurallar tek geçiş (`**Not:**` kutusu AI-E13 tekrar,
2). `Elbette!`, `Tabii ki!`, `Kesinlikle!`, `Harika!`, `Memnuniyetle!` ve virgüllü biçimleri
(`Tabii, hemen yardımcı olayım.`) AI-E4, `İşte…` AI-E5; ikisi de yalnız metnin başında ya da
bir iki ünlemli övgü cümlesinden sonra. Ardından yazarın kendi düz birinci kişi eylemi gelen
kısa yanıt sayılmaz (`Elbette, yarın gelirim.`, `Harika! Yarın görüşürüz.`); okura yardım
öneren biçim (`size`, `yardım`, `-Abil-`), okuru çağıran `-AlIm` (`Tabii, hemen başlayalım!`)
ve iki noktayla içerik açan cümle sayılır. `Bu yazıda … ele alacağız` türü giriş AI-E11:
`inceleyeceğiz`, `mercek altına alacağız`, `anlatılmaktadır` gibi metni anlatan fiillerle
(`göz atacağız` insan blogunda da sık, sayılmaz). Yalın `Bir yapay zekâ olarak` (AI-E6) cümlede birinci tekil kişi varken
sayılır; `bir` olmadan, cümle başındaki `Yapay zekâ olarak` yalnız `veremem`, `bilmiyorum`
gibi birinci tekil bir olumsuzla. `Ben bir yapay zekâ modeliyim` yüklem biçimi her zaman.
Şapkasız `zeka` da sayılır; DZ-02 yazım notu ayrıca çıkar. Oturumdaki yanıtların aynı
kalıpla açılıp kapanması AI-E15, yalnız sohbet türünde.
`Umarım bu yazı`, `Umarız bu rehber` türü kapanış AI-E1'de her yüklemle sayılır (`size ilham
verir`), cümlede okura dönen bir söz (`size`, `işinize`) varsa. Özne olmadan `Umarım` +
`yardımcı olur`, `işinize yarar`, `işinizi görür`, `işinizi kolaylaştırır` da sayılır. Yanıtın kendi önceki yanıtı için
özrü (`Önceki yanıtımdaki yanlışlık için özür dilerim`) ve özrün ardından gelen düzeltme
(`Karışıklık için özür dilerim, doğru komut şudur:`) AI-E16, tek geçiş. Yalın `Karışıklık için
özür dilerim` sayılmaz: insan e-postasında da geçer.
İş e-postasındaki düz yönlendirme sayılmaz: `Aşağıda fiyat listesini bulabilirsiniz` (AI-E14
yalnız `sıraladık`, `listeledim` gibi sunum fiiliyle ya da `sizin için` ile) ve başka birine
yönlendiren `Başka sorunuz olursa muhasebeyi arayabilirsiniz` (AI-E2 susar). `aşağıda` olmadan
`Sizin için … hazırladım` yalnız iki noktayla bir listeyi açarken sayılır. Düz yönlendirme
insan metninde 25/8.776 metinde geçti, YZ metninde hiç.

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
