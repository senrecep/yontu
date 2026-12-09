<p align="center">
  <a href="https://senrecep.github.io/yontu/tr/"><img src="https://raw.githubusercontent.com/senrecep/yontu/main/site/public/mark.svg" alt="yontu" width="120" height="120"></a>
</p>

# yontu

Türkçe humanizer, TDK denetleyicisi ve tür üslubu rehberi. Türkçe metni yontar: biçim verir, inceltir.

yontu, Türkçe metindeki yapay zekâ ve çeviri kalıplarını işaretler ve sadeleştirir. Yazımı ve noktalamayı Türk Dil Kurumunun kurallarına göre denetler. Sözcük seçimini ve cümle yapısını metnin türüne uydurur. Ajan skill'i, çevrim dışı komut satırı aracı ve MCP sunucusu olarak gelir. Claude Code, Codex, Cursor, Gemini CLI ve MCP destekleyen her istemciyle çalışır. İngilizce humanizer araçları Türkçede pek işe yaramaz, bu yüzden buradaki her kural Türkçe için yazıldı.

[English README](README.md) · [Web sitesi](https://senrecep.github.io/yontu/tr/) · [yontu English web sitesi](https://senrecep.github.io/yontu/english/)

## Neden

Humanizer araçlarının çoğu İngilizce için yazıldı. Kuralları Vikipedi'deki "Signs of AI writing" gibi listelerden gelir ve "delve", "tapestry" gibi İngilizce sözcüklere dayanır. Bu kurallar Türkçe metinde neredeyse hiçbir şey bulmaz. Uzun çizgi gibi birkaç kalıp Türkçede de görülür. Onu yakalamak için de Türkçe bir kural gerekir: TDK uzun çizgiyi yalnız konuşma çizgisi olarak kullanır. Türkçe yapay zekâ metninin asıl sorunları başka yerdedir:

- her cümlenin `-mAktAdIr` ile bitmesi, uzun `-ArAk` zincirleri
- `önemli bir rol oynamaktadır`, `bu bağlamda` gibi çeviri kalıpları
- hâl ekinin yerine geçen sarmalayıcılar: "konusunda", "hususunda", "bir şekilde"
- sohbet artıkları: `Umarım bu e-posta sizi iyi bulur`, `Umarım yardımcı olur`
- dikkatli bir yazarın yapmayacağı yazım ve noktalama yanlışları: `herşey`, "ve" önünde virgül, `Türkçe'de`

Türkçede doğru dil bağlama göre de değişir. Makale özeti, reklam, blog yazısı, README, commit mesajı ve dilekçe ayrı cümle uzunluğu, resmiyet, hitap ve bağlaç ister. Birinde doğru olan öbüründe kusur olur: `-mAktAdIr` akademik özette olağandır, blog yazısında göze batar. Sözcük seçimi de aynı ölçüde önemlidir. `Hızlı bir şekilde` çoğu zaman yalnızca "hızla" demektir.

yontu bunları kaynaklı kurallara, tür profillerine ve bir sözcük listesine döker. Ajana da anlamı koruyan bir çalışma düzeni verir.

## Bileşenler

| Parça | Ne işe yarar |
|---|---|
| Skill | `skills/yontu/`: `SKILL.md`, dokuz başvuru dosyası ve `references/turler/` altında her tür için bir rehber. Python olmadan da çalışır |
| Denetleyici | Python 3.9 ve üstü, yalnız standart kitaplık, ağ bağlantısı yok. Katmanlar: `tdk`, `ai-iz`, `stil`, `yogunluk` |
| Profiller | 17 register altında 28 tür. Her biri cümle uzunluğu, yoğunluk, resmiyet, hitap, kip ve zaman, bağlaç, söz varlığı, noktalama ve yapı tanımlar |
| Sadakat kapısı | `yontu compare ESKI YENI` yeni sayı, tarih, ad, URL ya da kod eklenirse hata verir. Bir öğe düşerse, olumsuzluk ya da kip değişirse uyarır |
| MCP sunucusu | `yontu mcp`, stdio, SDK'siz JSON-RPC |
| Kancalar | Ajana göre düzenleme sonrası ya da yanıt sonu kancası: Claude Code, Codex, Cursor, Gemini CLI, Copilot, Antigravity. Ayrıntılar `integrations/` klasöründe. İngilizce paketin bir düzenleme sonrası, bir de yanıt sonu kancası vardır. İkisi de yedi kanca biçimini okur; Claude Code eklentisi ikisini de kurar |

## Önce ve sonra

`skills/yontu/references/ornekler.md` dosyasından, README türü:

> yontu: Türkçe Metinler İçin Modern Ve Güçlü Bir Linter
>
> yontu, Türkçe metinlerinizi analiz ederek yazım hatalarını, noktalama sorunlarını ve yapay zekâ izlerini tespit eden, modern, güçlü ve kullanıcı dostu bir araçtır. Projenin temel amacı, yazım kalitenizi bir üst seviyeye taşımaktır!
>
> Kullanım: Analiz işlemini gerçekleştirmek için aşağıdaki komutu kolayca çalıştırabilirsiniz: `yontu lint metin.md`

```text
yontu: Türkçe metinler için linter

yontu, Türkçe metindeki yazım hatalarını, noktalama sorunlarını ve yapay zekâ izlerini bulan
bir linterdir.

Kullanım: `yontu lint metin.md`
```

Korunan: aracın adı, bulduğu üç sorun, komut. Atılan: sıfat üçlüsü, ünlem, "kolayca". Başlık cümle düzenine geçti. Metne yeni bilgi eklenmedi.

## Kurulum

Bütün kurulum yolları, sağlayıcıya ve yüzeye göre, adım adım: [senrecep.github.io/yontu/tr/install/](https://senrecep.github.io/yontu/tr/install/). Özeti aşağıdaki [tabloda](#sağlayıcıya-ve-yüzeye-göre).

Claude Code için skill, MCP sunucusu ve kancalar birlikte gelir:

```
/plugin marketplace add senrecep/yontu
/plugin install yontu@yontu
```

Skill, kancalar ve MCP sunucusu tek adımda gelir. Komutlar: `/yontu:turkcelestir`, `/yontu:yontu-lint`.

Skill klasörü okuyan başka ajanlar için:

```
npx skills add senrecep/yontu
```

Bu komut yalnız skill'i kopyalar. MCP sunucusu ve kancalar gelmez.

Komut satırı aracı:

```
pipx install yontu          # yontu komutunu PATH'e koyar
uvx yontu lint metin.md     # kurulumsuz
pipx install "yontu[deep]"  # isteğe bağlı: lint --deep, Python 3.10 ya da üstü
```

Depo kopyasından kurulum yapmadan: `python3 skills/yontu/scripts/yontu lint metin.md`.

MCP sunucusu:

```bash
claude mcp add yontu -- uvx yontu mcp
```

Diğer istemciler için `{"command": "uvx", "args": ["yontu", "mcp"]}`.

claude.ai'da Customize > Plugins altından `senrecep/yontu` marketplace'i eklenir ya da skill zip olarak yüklenir; denetleyicinin çalışması için kod çalıştırma açık olmalıdır. Organizasyon yöneticisi bunun yerine tek dosyalık özel bir depoyu eşitler. Barındırılan MCP sunucusu `https://yontu.senrecep.com/mcp` adresinde çalışıyor ve oturum açmadan özel bağlayıcı (custom connector) olarak eklenebiliyor: [tek tıkla claude.ai'a ekle](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp). Mobil uygulamalarda denenmedi. Adımlar: [integrations/claude-ai](integrations/claude-ai/README.md).

### Sağlayıcıya ve yüzeye göre

Her yolun verdikleri. Adımlar, tarihler ve neyin denendiği: [senrecep.github.io/yontu/tr/install/](https://senrecep.github.io/yontu/tr/install/).

| Nerede | Skill | Kancalar | MCP | Yol |
|---|---|---|---|---|
| Claude Code (terminal, masaüstü uygulaması, IDE) | var | var | var | `/plugin install yontu@yontu` |
| claude.ai, Claude Desktop ve mobil sohbet | var | yok | uzak bağlayıcı | Customize > Plugins > Add marketplace `senrecep/yontu` |
| Cowork | var | var | yerel oturumda | aynı eklenti sayfası |
| Claude Team ve Enterprise | var | var | var | Owner'ın eşitlediği özel marketplace |
| ChatGPT çalışma alanı | var | yok | henüz yok | yönetici `senrecep/yontu` deposunu GitHub'dan aktarır |
| Codex CLI, ChatGPT masaüstü | var | var, `/hooks` içinde onayladıktan sonra | var | `codex plugin marketplace add senrecep/yontu` |
| Gemini CLI | var | elle | var | `gemini extensions install https://github.com/senrecep/yontu` |
| Antigravity | var | belirsiz | var | `agy plugin import claude` |
| Cursor | var | denenmedi | denenmedi | `npx plugins add senrecep/yontu -t cursor` |
| VS Code, Copilot CLI | var | düzenleme sonrası kancası, denenmedi | denenmedi | `chat.plugins.marketplaces`, `copilot plugin marketplace add` |
| Birden çok ajan | var | ajana göre | ajana göre | `npx plugins add senrecep/yontu` |
| Skill klasörü okuyan öbür ajanlar | var | yok | elle | `npx skills add senrecep/yontu` |

"Henüz yok", yüzeyin o parçayı desteklediğini ama yontu eklenti dosyalarının orada bugün çalışmadığını anlatır. yontu-english için aynı yollarda `yontu` eklentisinin yanına `yontu-english` eklentisi kurulur. Elle ayarlanan ajanlar `yontu-english mcp` komutunu ve [integrations/](integrations/README.md) altındaki `*.english.*` dosyalarını kullanır. Ayar dosyaları, tam yollar ve hangi sürümde neyin denendiği de orada.

### Kurulum profilleri

| Profil | Ne yüklenir | Claude Code | Diğer ajanlar |
|---|---|---|---|
| `lite` | yalnız skill, denetleyiciyi kabuktan çalıştırır | `/plugin install yontu-lite@yontu` | `scripts/install.sh --<ajan> --profile lite --apply` |
| `standard` | `lite` ve kancalar | `full` kullanılır | `--profile standard` kanca ayarını da yazdırır |
| `full` | `standard` ve MCP sunucusu | `/plugin install yontu@yontu` | `--profile full` kanca ve MCP ayarlarını yazdırır |

`install.sh`, `--apply` verilmezse yalnız ne yapacağını gösterir. Diske yalnız skill klasörünü yazar, ayarları elle eklemeniz gerekir. Claude Code'da `yontu` ve `yontu-lite` eklentilerinden yalnız birini kurun. `yontu-english` eklentisi ikisinin yanına da kurulabilir.

Bağlam maliyeti: tam eklenti MCP araçları hariç sürekli yaklaşık 210, lite yaklaşık 185 token tutar. Bir blog yazısını baştan sona yeniden yazmak toplam yaklaşık 4.000 token harcar. Sayılar, yöntem ve neyin ne zaman yüklendiği: [docs/CONTEXT.md](docs/CONTEXT.md).

## yontu English

[yontu-english](english/yontu-english/README.md) bu depodaki İngilizce kardeş pakettir. İngilizce metindeki sohbet artıklarını, kalıplaşmış yapay zekâ ifadelerini, üslup kaymalarını ve gereksiz uzun ifadeleri işaretler. Her bulgunun kanıt etiketi vardır. Yeniden yazılan metnin sayıları, tarihleri, adları, olumsuzluğu ve kipliği koruyup korumadığını da denetler. Yapay zekâ dedektörü değildir, dil bilgisi ve yazım denetimi yapmaz. Yalnız İngilizce cümleleri denetler, Türkçe cümleleri yontu'ya bırakır. Bu yüzden ikisi aynı dosyada birlikte çalışabilir.

Dört register'ı (`docs`, `commit`, `blog`, `neutral`) ve bunların altında on türü (`--genre`) vardır. Dört uzun ifadeyi güvenle kısaltır (`--fix`). `--lang-report` seçeneği, `humanize` ve `tighten` MCP istemleri, `/yontu-english:humanize` ve `/yontu-english:lint` komutları da vardır. MCP sunucusunda yontu'daki gibi 9 araç bulunur. yontu'dan daha az iş yapar: `--deep` seçeneği, TDK denetimi, Gemini CLI eklentisi ve oturum sonu kancası yoktur. Yazım ve dil bilgisi denetimi Harper ya da LanguageTool gibi araçlara kalır.

```
/plugin install yontu-english@yontu      # Claude Code: skill, MCP sunucusu, kancalar, komutlar
pipx install yontu-english               # CLI ve MCP sunucusu
scripts/install.sh --skill yontu-english --claude --apply   # yalnız skill klasörü
```

Claude Code'da eklentiyi ya da skill klasörünü kurun, ikisini birden kurmayın. İkisi birden kurulursa skill iki kez listelenir.

## Araçlar

| MCP aracı | Ne yapar |
|---|---|
| `lint_text` | Bulguları katman, kural kimliği, düzey, konum ve öneriyle verir (`detail: true` bütün alanları döndürür) |
| `compare_texts` | İki sürüm arasındaki sadakat kapısı |
| `get_style_guide` | Tür kimliğine göre bir türün rehberini ya da bir başvuru dosyasını verir: önce bölüm listesi, sonra tek bölüm |
| `fix_text` | Yalnız güvenli `tdk` düzeltmelerini uygular |
| `text_stats` | Cümle uzunluğu, okunabilirlik, yoğunluk |
| `explain_rule` | Bir kural kimliğinin iletisi, kaynağı ve örnekleri |
| `list_profiles` | Bütün register'lar ve türler |
| `get_profile` | Bir tür ya da register'ın eşikleri |
| `lang_report` | Her cümlenin dili (`tr`, `en`, `mixed`, `unknown`) ve maskelenen bölgeler; kural çalıştırmaz |

Sunucu varsayılan olarak ilk üç aracı listeler. Dokuzunun da listelenmesi için sunucunun ortamına `YONTU_MCP_TOOLS=full` eklenir. Diğer altı araç her durumda yanıt verir, ama çoğu istemci modele yalnız listelenen araçları gösterir.

MCP istemleri: `turkcelestir` (metni Türkçeye çevirir ya da uyarlar), `yogunlastir` (metni sıkılaştırır).

## Kullanım

```
yontu lint DOSYA [--register SLUG] [--tur KIMLIK] [--layer tdk,ai-iz] [--min-level warning] [--format json]
yontu lint DOSYA --fix [--write]    # yalnız güvenli tdk düzeltmeleri
yontu lint DOSYA --format json --lang-report  # her cümlenin dili
yontu lint DOSYA --deep             # biçimbilim ölçüleri (yontu[deep] gerekir)
yontu compare ESKI YENI             # sadakat kapısı
yontu stats DOSYA                   # cümle uzunluğu, Ateşman okunabilirliği, yoğunluk
yontu rules [--layer tdk]           # kural listesi
yontu explain AI-E6                 # bir kuralın kaynağı ve örnekleri
yontu profiles [KIMLIK]             # türler ve register'lar
```

`--min-level` verilen düzeyin altındaki bulguları gizler (`info`, `warning`, `error`). `--lang-report` JSON çıktısına `lang_report` anahtarını ekler: her cümlenin dili (`tr`, `en`, `mixed`, `unknown`) ve maskelenen bölgeler. Biçimi [docs/lang-report.md](docs/lang-report.md) anlatır. `--deep` çıktıya `deep` anahtarını ekler (metin çıktısında bir özet satırı): edilgen fiilli cümlelerin payı, `-(y)An` ortacı taşıyan kelimelerin payı, son kelimesinin çekimli bir fiil okunuşu (zaman ya da kip) olan cümlelerin payı ve sözlük biçimi (lemma) üzerinden MATTR (50 kelimelik pencere), MTLD ve Yule K. Bunun için isteğe bağlı [zeyrek](https://pypi.org/project/zeyrek/) çözümleyicisi (MIT) kullanılır, `yontu[deep]` ile kurulur. zeyrek yoksa `--deep` 2 ile çıkar. Bu ölçüler bulgu üretmez, çünkü insan metnindeki yanlış alarm oranları henüz ölçülmedi. MCP aracı `lint_text` aynı ölçüleri `deep: true` ile verir. `DOSYA` yerine `-` yazılırsa metin standart girdiden okunur. `lint` ve `compare` hata bulursa 1, kullanım yanlışında 2 ile çıkar.

`--register` ve `--tur` verilmezse yontu register'ı içerikten tahmin eder. Emin olamazsa `notr` kullanır. Bu durumda bütün üslup kuralları `info` düzeyinde kalır.

Proje ayarları `.yontu.json` dosyasına yazılır (`register`, `tur`, `enable`, `rules`, `terimler`). `terimler` projenin terim sözlüğüdür: `[{"terim": "dağıtım", "esdeger": ["deployment", "deploy"]}]` yazılırsa aynı kavram bir metinde birden çok terimle geçtiğinde ST-39 öteki terimleri gösterir ve `dağıtım` terimini önerir. Tek satırda bir kuralı kapatmak için `<!-- yontu-disable-next-line KS-01 -->`, bir bölüm için `<!-- yontu-disable KS-01 -->` ve `<!-- yontu-enable KS-01 -->` kullanılır.

## Türler

| Register | Türler (`--tur`) |
|---|---|
| `akademik` | `akademik-ozet`, `akademik-giris`, `akademik-tartisma`, `tez` |
| `resmi` | `dilekce`, `resmi-yazi` |
| `hukuk` | `hukuk` (sözleşme, karar, yönetmelik, aydınlatma metni) |
| `haber` | `haber` |
| `deneme` | `kose` |
| `blog` | `blog`, `linkedin` |
| `teknik` | `teknik-dok`, `readme`, `changelog` |
| `commit` | `commit` |
| `ui` | `ui-buton`, `ui-hata`, `ui-bos` |
| `pazarlama` | `reklam`, `e-ticaret` |
| `sosyal` | `x`, `instagram` |
| `kurumsal` | `resmi-eposta`, `basin-bulteni` |
| `is-eposta` | `is-eposta` |
| `sozlu` | `sunum` |
| `edebi` | `edebi` |
| `sohbet` | `sohbet` |
| `notr` | tür yok, üslup kuralları `info` |

`hukuk` ve `edebi` metinlerde yalnız `tdk` katmanı ve sadakat kapısı çalışır. Skill bu metinleri istenmedikçe yeniden yazmaz.

## Kural katmanları

| Katman | Neye bakar | Düzey |
|---|---|---|
| `tdk` | TDK Yazım Kılavuzu ve Güncel Türkçe Sözlük'e göre yazım ve noktalama | `error`, `warning`, `info`. Otomatik düzeltme yalnız bu katmanda |
| `ai-iz` | Yapay zekâ ve çeviri kalıpları | `warning` ya da `info`, düzeltilmez |
| `stil` | Tür profiline uygunluk | çoğunlukla `info` |
| `yogunluk` | Gereksiz uzunluk, destek fiiller, sarmalayıcılar | her zaman `info` |

Her `tdk` kuralı dayandığı Yazım Kılavuzu bölümünü ya da Güncel Türkçe Sözlük maddesini gösterir. Bağlantılar `skills/yontu/references/kaynaklar.md` dosyasındadır. Otomatik düzeltme yalnız yanlış alarm vermeyen kesin kurallarda çalışır: `herşey` yerine "her şey", `Türkçe'de` yerine "Türkçede". Sözlükteki yönlendirmeler hiçbir zaman otomatik düzeltilmez.

Her `ai-iz` kuralının bir kanıt etiketi vardır: `veri` (derlemde ölçüldü), `hakem` (inceleyenler onayladı), `hipotez` (gözlendi, ölçülmedi). `hipotez` kuralları `info` düzeyini, `hakem` kuralları `warning` düzeyini geçmez. Henüz `veri` etiketli kural yok. Ayrıntı için [ROADMAP.md](ROADMAP.md).

## Sınırlar

- yontu bir yapay zekâ dedektörü değildir. Kalıp bildirir. Bir bulgu metnin makineyle yazıldığını göstermez, temiz rapor da tersini kanıtlamaz. Dedektör atlatmak bu projenin amacı değildir.
- `ai-iz`, `stil` ve `yogunluk` kuralları yüzey biçimine bakan düzenli ifadeler ve sayımlardır. Biçimbilim çözümlemesi yoktur (`--deep` yalnız ölçü ekler). Yanlış alarm olur, çoğu `info` düzeyindedir.
- Cümle bantları ve yoğunluk eşikleri alan yazınından ve incelemeden gelir. İki kalibrasyon turu bütün kuralları `teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk` ve `ui` register'larında insan metinleriyle ölçtü ([birinci tur](docs/calibration.md#first-round-2026-12-06), [ikinci tur](docs/calibration.md#second-round-2026-12-06)). Öbür register'lar ölçülmedi, kuralları `info` ya da `warning` düzeyinde kalır.
- Sözlük paketi yok. Denetleyici bilinen yanlışları yakalar, her yazım yanlışını değil.

## Katkı

[CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın. Yeni kural için kaynak, kanıt etiketi ve örnek dosya gerekir. En değerli katkı, herhangi bir türde özenle yazılmış insan metnidir. Kalibrasyon bu metinlerle yapılacak.

## Teşekkür

- Türk Dil Kurumu: Yazım Kuralları ve Güncel Türkçe Sözlük.
- Oguzhan Durmaz'ın [turkish-humanify](https://github.com/durmazoguzhan/turkish-humanify) ve bushrabeg'in [turkce-humanizer](https://github.com/bushrabeg/turkce-humanizer) projeleri (ikisi de MIT). Bu projelerden alınan fikirler yeniden yazıldı ve TDK kurallarıyla denetlendi.
- Vikipedi'deki "Signs of AI writing" sayfası, kalıp kataloğunun iskeleti için.
- Bütün kaynaklar: `skills/yontu/references/kaynaklar.md`.

## Lisans

MIT. [LICENSE](LICENSE) dosyasına bakın.
