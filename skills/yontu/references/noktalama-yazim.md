# Noktalama ve yazım

Ne zaman oku: Bir yazım, kesme işareti, sayı, büyük harf ya da noktalama sorusu olduğunda ve
linter çalışmadığında `tdk` katmanını elle uygulamak için. Kurallar TDK Yazım Kılavuzuna
dayanır. Yanlış biçimler bu dosyada kod içinde gösterilir.

## Çizgiler

- Uzun çizgi (`—`) yalnızca konuşmayı gösterir: satır başında ya da oyun metninde konuşanın
  adından sonra (`Sıtkı Bey— Gel bakalım.`). Cümle içinde ara söz, vurgu
  ya da açıklama için kullanılmaz. Bu kullanım İngilizceden gelir ve en güçlü AI izlerinden
  biridir.
- Ara söz için üç seçenek var: virgül, bitişik kısa çizgi ya da ayraç.
  - Virgül: "Bu karar, bence yanlış, ertelendi."
  - Bitişik kısa çizgi: "Küçük bir sürü -dört inekle birkaç koyun- köye giren geniş yolun ağzında durmuştu."
  - Ayraç: "Bu karar (bence yanlış) ertelendi."
- İki çizgi arasındaki açıklama küçük harfle başlar.
- Kısa çizgi "arasında, -den -e" anlamı verir: Ankara-İstanbul yolu, 1914-1918, 09.30-10.30,
  nisan-haziran, 1 Nisan-30 Haziran.
- Sayı yinelemesinde çizgi konmaz: "üç beş kişi", "on on beş yıl" (`üç-beş` değil).
- Aralıklı kısa çizgiyle ara söz (`karar - bence - ertelendi`) uzun çizginin kılık
  değiştirmiş hâlidir. Virgüle ya da ayraca çevir.
- Eğik çizgi `ve/veya` İngilizce "and/or" kalkıdır. "veya" ya da "ya da" yeterlidir. Linter
  bunu yalnız tür verilince bilgi notu olarak verir (ST-42); hukuk, resmî ve akademik türde
  kapalıdır, orada insanlar sık yazar.

## Virgül

Konur:
- eş görevli sözcükler ve sıralı cümleler arasına
- yüklemden uzak düşen öznenin ardına
- "evet, hayır, peki, tamam, elbette" ve hitaplardan sonra
- özne olan "bu, şu, o" sözcüğünden sonra, anlam karışabiliyorsa ("Bu, benim gibi yazarlar
  için zor.").

Konmaz:
- "ve, veya, yahut, ya da" bağlaçlarının önüne ve arkasına. İngilizcedeki son virgül
  (`elma, armut, ve kiraz`) Türkçede yanlıştır.
- tekrarlı bağlaçlarda: "hem gider hem ağlar", "ne o ne bu", "ister gel ister gelme".
  Linter (VR-03) iki öğeli tek sözcüklü biçimi bilgi notu olarak verir (`hem hızlı, hem
  ucuz`); üç öğeli dizide virgül eş görevli öğeleri de ayırır, orada susar.
- bağlaç olan "da/de" sözcüğünden sonra: "Ben de gittim."
- şart ekinden sonra: "Gelirse gideriz."
- zarf-fiil ekli tek sözcükten sonra: "Buluştukça konuşuyorlardı."
- "-ınca" anlamındaki mı'lı yapıdan sonra: "Akşam oldu mu sürüler döner."

"ama" ve "ki" çevresindeki virgül için TDK kural koymaz. Okunurluğa bak.

Cümle başında bağlaçtan sonra virgül (`Ancak,`, `Ayrıca,`, `Sonuç olarak,`) hata değildir,
ama paragraf paragraf yinelenirse AI izidir. Tek tek değil, yoğunluk olarak değerlendir.

## Noktalı virgül

TDK üç durumda kullanır: virgüllerle ayrılmış takımları ayırmak, ögelerinde virgül olan sıralı
cümleleri ayırmak ve ikiden fazla eş değer ögede virgül varsa özneden sonra.

Kurala uygundur, ama Türkçede seyrektir. Kocagül (2026) tartışmacı metinlerde noktalı
virgülü AI metinlerinin %76,8'inde, insan metinlerinin %15,2'sinde buldu. Akademik ve hukuk
metninde dokunma. Blog, e-posta, sosyal medya, sohbet ve arayüz metninde yeniden yazarken
noktalı virgül üretme. Noktalı virgülden sonra küçük harfle devam edilir.

## İki nokta

- Ardından tam cümle geliyorsa büyük harfle başlar: "Sebep basit: Herkes yorgundu."
- Ardından fiilsiz sıralama geliyorsa küçük harfle başlar: "şunları aldık: elma, armut,
  kiraz".
- Önüne boşluk konmaz (`Not :` değil, "Not:").
- `**Kalın etiket:**` ile başlayan madde dizisi ve "X: Y" biçimindeki başlıklar kurala
  aykırı değildir, ama sıklaşınca AI izidir.

## Üç nokta, soru ve ünlem

- Üç nokta ya tek glif (…) ya üç noktadır. İki ya da dört nokta yanlıştır.
- Soru ve ünlemden sonra üç nokta yerine iki nokta yeterlidir: "Nasıl da akşam oldu?.."
  Kılavuz bunu yanlış saymaz, yalnız yeter der; linter `?...` ve `!…` için bilgi notu verir,
  düzeltmez (UN-03).
- Soru eki varsa cümle soru işaretiyle biter (`Geldin mi.` değil).
- Bağlı soru cümlelerinde soru işareti en sona konur: "Yakından mı geliyor bu ses, uzaktan
  mı?"
- Haber, akademik, resmî ve teknik metinde ünlem kullanılmaz. Reklamda dozlu kullanılır.
  Paragraf başına birden çok ünlem pazarlama tonudur.

## Tırnak

- Alıntının sonundaki işaret tırnağın içinde kalır.
- Tırnaktan sonra gelen ek kesmeyle ayrılmaz: “Bit Palas”ını (`“Bit Palas”'ını` değil).
- Kıvrık tırnak (“ ” ‘ ’) TDK'nin kendi kullandığı biçimdir, AI izi değildir. Düzeltme.
  Aynı metinde düz ve kıvrık tırnağı karıştırmak tutarlılık sorunudur.
- Her terimi vurgu tırnağına almak AI alışkanlığıdır.

## Kesme işareti

Konur:
- Özel adlara gelen çekim eklerine: Ankara'da, Atatürk'ün, Resmî Gazete'de, Avrupa Birliği'ne.
- Büyük harfle yazılan belirli bir kanun ya da yönetmeliğe: Bu Kanun'un 17'nci maddesi.
- Saygı sözlerine ve makam adlarına: Ayşe Hanım'dan, Türk Dil Kurumu Başkanı'na.
- Kısaltmalara ve sayılara: TDK'nin, 2023'te, 8'inci.
- Belirli tarih bildiren ay ve gün adlarına: 17 Aralık'a kadar.

Konmaz:
- Kurum, kuruluş, kurul ve iş yeri adlarına: Türk Dil Kurumundan, İstanbul Üniversitesinde,
  Bakanlar Kurulunun (`Türk Dil Kurumu'nun` değil).
- Dil adlarına ve yapım eklerine: Türkçede, İngilizceye, Ankaralı, Türkler
  (`Türkçe'de`, `Türk'ler` değil). Linter (KS-03) sık geçen özel adları `data/ozel_adlar.json`
  listesinden okur, millet adları da bu listededir; bunları cümle başında da düzeltir
  (`Türk'ler`, `Ankara'lı`). Listede olmayan büyük harfli sözcük KS-03B'de düzeltme önerisiz
  hata alır.
- Bağlaç olan "de" sözcüğüne: "Ayşe de geldi" (`Ayşe'de geldi` değil). Bulunma ekiyle aynı
  biçimde olduğu için linter (DA-02) yalnız kişi adında ve fiil hemen geldiğinde ya da araya
  tek bir yönelme ya da birliktelik sözü girip ardından gitme fiili (katıl-, gel-, git-, dön-)
  geldiğinde uyarır: `Ali'de katıldı` ve `Ayşe'de törene katıldı` evet, `Kitap Ali'de kaldı`
  hayır. Kişi adı `data/ozel_adlar.json`
  listesinden gelir; cins ad da olan adlar (Deniz, Onur, Umut) listede yoktur.
- Türkçe cins isme gelen ek fiile: arayüzdür, sunucudur (`arayüz'dür` değil). Yabancı cins
  isimde ek fiil de aşağıdaki gibi okunuşa göre kesmeyle ayrılabilir (`framework'tür`).
  Linterde ek fiilden önceki kesme için kural yoktur: `arayüz'dür` de `framework'tür` de
  işaretlenmez, çünkü yerli sözcüğü yabancı sözcükten ayıracak bir sözlük taşımaz.
- Zamire ve cins ada, cümle başında büyük harfle yazılsa da: herkese, bugünün, yarına
  (`Herkes'e`, `bugün'ün` değil). KS-12 sık yanlış yazılan kapalı bir listeyi uyarır; büyük
  harfli zamiri (`Herkes'e`) cümle içinde de, `Bugün`, `Yarın`, `Dün` sözlerini yalnız cümle
  başında (cümle içinde bir gazete adı olabilir). "şirket"
  bu listede yoktur: sözleşmede tanımlı terim olarak "Şirket'in" diye yazılır.
- Noktalı kısaltmalara: vb.leri, Dr.a.

Yabancı cins isim: okunuşu yazılışından farklıysa teknik metinde ek kesmeyle ayrılabilir
(skill'i, commit'i, register'ı, linter'dır). Kılavuzda bu konuda açık bir kural yoktur. yontu bunları
işaretlemez, ama Türkçe karşılığı yerleşmişse onu yeğle (sürüm, dal, kayıt).

## Ek okunuşa göre gelir

Kesmeden sonraki ek, yazılışa değil okunuşa uyar.

Sayılar (son okunan sözcüğe göre): 2023'te (üç), 2024'te (dört), 2025'te (beş), 2026'da
(altı), 2020'de (yirmi), 2000'de (bin), 1990'da (doksan), 3'üncü, 2'nci, 6'ncı, 9'uncu.
Sık hata: `2024'de`, `2023'de`. Linter bunu hata verir ve düzeltir (KS-07N): sayının okunuşu
kesindir.

Harf harf okunan kısaltmalar son harfin adına göre ek alır. Ünsüz harflerin adı "e" ile
biter, bu yüzden: TDK'ye, TDK'nin, TDK'den, ABD'de, CHP'ye, TBMM'nin, TL'nin
(`ABD'ya`, `CHP'nın` değil). Linter bunu uyarı verir (KY-01), örneğin haber ya da blog
türünde. Teknik ve commit türünde ve tür verilmeyen metinde bu uyarı bilgi notuna iner:
orada kısaltmaların bir kısmı sözcük gibi okunur, okunuşu metinden kesin bilinmez. K ya da H
ile biten kısaltma (TDK, THK, MHP) her türde yalnız bilgi notu alır (KY-01K): ek okunuşa göre
seçilir (ke, he), bu yüzden `TDK'nın` da uyarı değil not alır.

Sözcük gibi okunan kısaltmalar okunuşa göre ek alır: NATO'dan, UNESCO'ya, ASELSAN'da,
TÜBİTAK'ın, RTÜK'e, YÖK'e.

Özel adlarda da ek ses uyumuna uyar: Ahmet'te (`Ahmet'de` değil), Paris'e. Linter bunu uyarı
verir, düzeltmez (KS-07): yabancı adın okunuşu yazılışından ayrılabilir (`Renault'da`). İnce l ile biten
adlar ince ünlülü ek alır: Kemal'e, Hilal'in.

## Büyük harf

- Cümle başı büyük harfle başlar. Rakamla cümle başlatma, sayıyı yazıyla yaz ya da cümleyi
  çevir.
- Özel adların içindeki "ve, ile, ya, veya, yahut, ki, da, de, mi" küçük yazılır. Tamamı büyük
  harfle yazılan adlarda bu kural aranmaz.
- Başlıklarda İngilizce Title Case (`Ve`, `İle` büyük) yanlıştır. yontu başlıklarda cümle
  düzenini önerir: ilk sözcük ve özel adlar büyük.
- İ/I ayrımı korunur: İstanbul, İNGİLİZCE (`Istanbul` değil). Linter (BH-17) kapalı bir yer
  adı listesinde uyarır (İstanbul, İzmir, İzmit, İskenderun, İnegöl, İnebolu); büyük harfli
  bir sözcüğün yanında (`Istanbul Azure Meetup`) İngilizce adın parçası olabilir, susar.

## Sayılar, tarih ve saat

- Yüzde işareti sayıdan önce gelir ve bitişik yazılır: %25 (`25%` değil).
- Binlik ayırıcı nokta, ondalık ayırıcı virgüldür: 4.567, 15,2 (`1,500`, `3.5` değil).
- Saat noktayla yazılır: 09.15'te (`09:15'te` değil). Linter iki nokta üst üsteyi bilgi notu
  olarak verir (NK-03), çünkü insan metninde çok yaygındır (46/8.776 metin); `3.5 milyon`
  ondalık hatası uyarıdır (NK-04).
- Sıra sayısı: 2'nci ya da 2. (ikisi birden değil: `2.'nci` NK-01, `2'nci. kez` NK-01B).
- Üleştirme: ikişer, üçer.
- Tarih: 5 Kasım 2026. Resmî yazı başında 05.11.2026.
- İngilizce düzen yanlıştır: `Ekim 29, 2024`, `1st`, `x2`. Linter tarihi ve sayma ya da sıra
  bildiren birkaç addan (`kat`, `sıra`, `gün`, `sınıf`, `madde` gibi) önceki `1st`, `2nd` ekini
  yakalar (NK-07); başka bir addan önceki ek ve `x2` için kural yok.

## Birleşik ve ayrı yazım

| Ayrı | Bitişik |
|---|---|
| her şey, pek çok, eş zamanlı, çevrim içi, iş birliği, ya da, yine de, demek ki, kaldı ki, yeter ki, bir şey | herkes, birçok, hiçbir, herhâlde, hâlihazırda, birkaç, birtakım, belki, sanki |

Sık yanlışlar ve doğruları:
- `herşey` → her şey
- `birşey` → bir şey
- `yada` → ya da
- `işbirliği` → iş birliği
- `itibariyle` → itibarıyla
- `yinede` → yine de
- `oysa ki` → oysaki
- `yapay zeka` → yapay zekâ
- `yanlız` → yalnız
- `süpriz` → sürpriz
- `şarz` → şarj

Düzeltme işareti anlam ayırır ya da TDK sözlüğünde öyle geçer: yapay zekâ, hâl, hâlâ,
kâr, şikâyet, Resmî Gazete. Sözlükte iki biçim de geçerliyse yontu dokunmaz. Linter (DZ-09)
yalnız şapkasız biçimi başka bir sözcük olmayan sözlük maddelerini uyarır ve büyük harfle
başlayan sözcüğü atlar: `resmi` aynı zamanda "resmi" (onun resmi) olduğu için `Resmi Gazete`
uyarı almaz, onu sen düzelt.

Geçerli olduğu hâlde sık "düzeltilen" sözcükler: illaki, tekrardan, arttırmak (ayrı madde).
Bunlara dokunma.

## Yazım için doğrulama

Bir sözcükten emin değilsen TDK Güncel Türkçe Sözlüğe (sozluk.gov.tr) bak. Ağ yoksa
uydurma, kuşkulu biçimi değiştirmeden bırak ve yazara not düş.
