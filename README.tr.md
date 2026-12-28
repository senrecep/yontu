<p align="center">
  <a href="https://senrecep.github.io/yontu/tr/"><img src="https://raw.githubusercontent.com/senrecep/yontu/main/site/public/og-tr.png" alt="yontu: Ajanınızın Türkçesini yontar. Anlamına dokunmaz." width="100%"></a>
</p>

# yontu

**Yapay zekâ ajanları için Türkçe humanizer ve TDK denetleyicisi. Ajanınızın Türkçesini yontar, anlamına dokunmaz.**

[![PyPI](https://img.shields.io/pypi/v/yontu)](https://pypi.org/project/yontu/) [![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-blue)](LICENSE)

Bir ajandan Türkçe metin istediğinizde çoğu zaman çeviri kokan bir metin gelir: kalıp bir açılış, `-mAktAdIr` ile biten cümleler, `Türkçe'de` gibi yanlış bir kesme. yontu ajana Türkçe için yazılmış kurallar verir, yazımı ve noktalamayı Türk Dil Kurumunun kurallarına göre denetler. Yeni metni eskisiyle karşılaştırır, araya giren sayıyı, tarihi ya da adı yakalar. Claude Code, Codex, Cursor, Gemini CLI, claude.ai ve MCP destekleyen öbür istemcilerle çalışır.

[English README](README.md) · [Web sitesi](https://senrecep.github.io/yontu/tr/) · [Kurulum rehberi](https://senrecep.github.io/yontu/tr/install/) · [İngilizce metin için yontu-english](https://senrecep.github.io/yontu/english/)

## Önce ve sonra

Çeviri kalıbıyla açılan bir resmî e-posta:

> Sayın Ayşe Yılmaz,
>
> Umarım bu e-posta sizi iyi bulur. Sizinle, 12 Kasım tarihinde gerçekleştirilmesi planlanan proje değerlendirme toplantısı hakkında iletişime geçmek istedim. Toplantıya ilişkin olarak, sunum dosyasının tarafınızca 10 Kasım tarihine kadar tarafımıza iletilmesi hususunda desteğinizi rica ederim. Herhangi bir sorunuz olması durumunda benimle iletişime geçmekten lütfen çekinmeyin. Zaman ayırdığınız için şimdiden çok teşekkür ederim.

Aynı e-posta, yontu ile yeniden yazıldıktan sonra:

> Sayın Ayşe Yılmaz,
>
> 12 Kasım'da yapılması planlanan proje değerlendirme toplantısı için sunum dosyasını 10 Kasım'a kadar bize iletmenizi rica ederim. Sorunuz olursa bana yazabilirsiniz. Zaman ayırdığınız için teşekkür ederim.

İki tarih, talep ve teşekkür yerinde duruyor. "Umarım bu e-posta sizi iyi bulur", "hususunda" ve "çekinmeyin" gitti. Örnek [ornekler.md](skills/yontu/references/ornekler.md) dosyasından. Orada akademik özetten arayüz hatasına dokuz örnek daha var.

Yeniden yazım toplantıyı 14 Kasım'a kaydırsaydı karşılaştırma hata verir, ajan da o düzenlemeyi geri alırdı:

```
$ yontu compare once.md sonra.md
hata SD-02 Yeni tarih: 14 Kasım'da
uyarı SD-06 Çıkarılan öğe (tarih): 12 Kasım
uyarı SD-10 Birinci şahıs eklendi: 1 → 2.
sadakat: 1 hata, 2 uyarı
```

## Ne yapar

![Üç adım: yontu metni denetler, ajanınız yeniden yazar, yontu iki metni karşılaştırır. Hata çıkarsa düzenleme geri alınır.](https://raw.githubusercontent.com/senrecep/yontu/main/site/public/flow-tr.png)

- Türkçeye özgü yapay zekâ ve çeviri kalıplarını bulur: ek zincirleri, çeviri kalıpları, "bir şekilde" gibi sarmalayıcılar, sohbet kapanışları.
- Yazımı ve noktalamayı denetler. Her `tdk` kuralı dayandığı TDK bölümünü ya da sözlük maddesini gösterir.
- Metni türüne uydurur. Dilekçeden commit mesajına 28 tür tanır, çünkü `-mAktAdIr` akademik özette olağandır, blog yazısında göze batar.
- Bilgiyi korur. Yeniden yazım bir sayı, tarih, ad, URL ya da kod eklerse `yontu compare` hata verir.
- Kendi makinenizde, bağımlılık ve ağ bağlantısı olmadan çalışır. Kurulum istemeyenler için [barındırılan bir MCP sunucusu](#barındırılan-mcp-sunucusu) da var.

yontu bir yapay zekâ dedektörü değildir, dedektör atlatmayı da amaçlamaz. Ayrıntısı [Sınırlar](#sınırlar) bölümünde.

## Kurulum

### Claude Code (skill, MCP sunucusu, kancalar)

```
/plugin marketplace add senrecep/yontu
/plugin install yontu@yontu
```

Sonra metni ya da dosyayı verin:

```
/yontu:turkcelestir metin.md     # çevirir ya da yeniden yazar, denetler, karşılaştırır
/yontu:yontu-lint metin.md       # yalnız bulguları bildirir
```

### claude.ai, kurulumsuz

[yontu bağlayıcısını ekleyin](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp), Add'i seçin, sonra sohbette `+` menüsünden açın. Bu yolla denetlenen metin [barındırılan sunucuya](#barındırılan-mcp-sunucusu) gider. Sunucu metni saklamaz.

### Skill klasörü okuyan başka ajanlar

```
npx skills add senrecep/yontu
```

Bu komut yalnız skill'i kopyalar. MCP sunucusu ve kancalar gelmez.

### Komut satırı

```
pipx install yontu          # yontu komutunu PATH'e koyar
uvx yontu lint metin.md     # kurulumsuz
pipx install "yontu[deep]"  # isteğe bağlı: lint --deep, Python 3.10 ya da üstü
```

Depo kopyasından kurulum yapmadan: `python3 skills/yontu/scripts/yontu lint metin.md`.

Öbür ajanlar, yerel ve barındırılan MCP, ekip kurulumu: [Ayrıntılı kurulum](#ayrıntılı-kurulum).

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
| Sadakat kapısı | `yontu compare ESKI YENI` yeni sayı, tarih, ad, URL ya da kod eklenirse hata verir. Bir öğe düşerse, olumsuzluk, kip, birim ya da sınır değişirse, iki değer yer değiştirirse veya anlamı belirleyen bir sözcük tersine dönerse uyarır |
| MCP sunucusu | `yontu mcp`, stdio ya da Streamable HTTP (`--http`), SDK'siz JSON-RPC. Dokuz araç ve iki istem. Barındırılan kopyası `https://yontu.senrecep.com/mcp` adresinde çalışır ([Barındırılan MCP sunucusu](#barındırılan-mcp-sunucusu)) |
| Kancalar | Ajana göre düzenleme sonrası, yanıt sonu ve oturum sonu kancası: Claude Code, Codex, Cursor, Gemini CLI, Copilot, Antigravity ve Hermes (Hermes'te kanca yalnız günlüğe yazar). Eklenti Claude Code ve Codex içinde üçünü de çalıştırır. Kancaları kapatan ve neyin bildirileceğini seçen ayarlar [integrations/](integrations/README.md#hook-behavior) klasöründe |
| Eklentiler | `plugins/yontu` (skill, kancalar, MCP sunucusu), `plugins/yontu-lite` (yalnız skill) ve `plugins/yontu-english`. Claude Code, Codex, Copilot ve Claude ya da Agent Plugins 1.0 bildirimlerini okuyan öbür ajanlar için |

## yontu English

[yontu-english](english/yontu-english/README.md) bu depodaki İngilizce kardeş pakettir. İngilizce metindeki sohbet artıklarını, kalıplaşmış yapay zekâ ifadelerini, üslup kaymalarını ve gereksiz uzun ifadeleri işaretler. Her bulgunun kanıt etiketi vardır. Yeniden yazılan metnin sayıları, tarihleri, adları, olumsuzluğu ve kipliği koruyup korumadığını da denetler. Yapay zekâ dedektörü değildir, dil bilgisi ve yazım denetimi yapmaz. Yalnız İngilizce cümleleri denetler, Türkçe cümleleri yontu'ya bırakır. Bu yüzden ikisi aynı dosyada birlikte çalışabilir.

Dört register'ı (`docs`, `commit`, `blog`, `neutral`) ve bunların altında on türü (`--genre`) vardır. Dört uzun ifadeyi güvenle kısaltır (`--fix`). `--lang-report` seçeneği, `humanize` ve `tighten` MCP istemleri, `/yontu-english:humanize` ve `/yontu-english:lint` komutları da vardır. MCP sunucusunda yontu'daki adları taşıyan 9 araç bulunur. stdio üzerinden üçünü listeler; dokuzu için `YONTU_ENGLISH_MCP_TOOLS=full` eklenir. HTTP üzerinden ve barındırılan `https://yontu.senrecep.com/en/mcp` adresinde dokuzu da listelenir. yontu'dan daha az iş yapar: `--deep` seçeneği, TDK denetimi, Gemini CLI eklentisi ve oturum sonu kancası yoktur. Yazım ve dil bilgisi denetimi Harper ya da LanguageTool gibi araçlara kalır.

```
/plugin install yontu-english@yontu      # Claude Code: skill, MCP sunucusu, kancalar, komutlar
pipx install yontu-english               # CLI ve MCP sunucusu
claude mcp add yontu-english -- uvx yontu-english mcp   # yalnız MCP sunucusu
scripts/install.sh --skill yontu-english --claude --apply   # yalnız skill klasörü
```

Claude Code'da eklentiyi ya da skill klasörünü kurun, ikisini birden kurmayın. İkisi birden kurulursa skill iki kez listelenir.

## Ayrıntılı kurulum

Bütün yollar adım adım: [senrecep.github.io/yontu/tr/install/](https://senrecep.github.io/yontu/tr/install/). Özeti [Sağlayıcıya ve yüzeye göre](#sağlayıcıya-ve-yüzeye-göre) tablosunda.

### Kendi makinenizde MCP sunucusu

```bash
claude mcp add yontu -- uvx yontu mcp
claude mcp add yontu-english -- uvx yontu-english mcp   # İngilizce metin
```

Diğer istemciler için:

```json
{
  "mcpServers": {
    "yontu": { "command": "uvx", "args": ["yontu", "mcp"] },
    "yontu-english": { "command": "uvx", "args": ["yontu-english", "mcp"] }
  }
}
```

stdio üzerinden her sunucu üç araç listeler. Dokuzunu listeleten ortam değişkeni [Araçlar](#araçlar) bölümünde. HTTP için `yontu mcp --http --port 8080` komutu `http://127.0.0.1:8080/mcp` adresinde Streamable HTTP sunar ve dokuz aracın hepsini listeler (`yontu-english mcp --http` İngilizce için aynısını yapar). [deploy/mcp](deploy/mcp/README.md) klasöründeki konteyner yontu'yu `/mcp`, yontu-english'i `/en/mcp` yolunda sunar.

### Barındırılan MCP sunucusu

İki sunucunun barındırılan kopyası oturum açmadan ve kurulumsuz çalışır. claude.ai, Claude Desktop, Claude mobil uygulamaları, Claude Code ve Streamable HTTP adresi alan her istemci bunu kullanabilir.

| Sunucu | Adres | claude.ai, tek tık | Team ve Enterprise Owner |
|---|---|---|---|
| yontu (Türkçe) | `https://yontu.senrecep.com/mcp` | [yontu'yu ekle](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) | [Organizasyona ekle](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) |
| yontu-english | `https://yontu.senrecep.com/en/mcp` | [yontu-english'i ekle](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) | [Organizasyona ekle](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) |

- claude.ai: bağlantı, özel bağlayıcı (custom connector) penceresini ad ve adres dolu olarak açar. Add seçilir, sonra bağlayıcı sohbette `+` menüsünden açılır. Free plan tek özel bağlayıcıya izin verir. claude.ai'da eklenen bağlayıcı Claude Desktop'ta ve mobil uygulamalarda da çalışır, çünkü bağlantıyı Anthropic'in bulutu kurar. Mobilde denenmedi.
- Claude Code: claude.ai aboneliğiyle oturum açıldıysa hesabın bağlayıcılarını yükler. API anahtarıyla sunucular doğrudan eklenir:

  ```bash
  claude mcp add --transport http yontu https://yontu.senrecep.com/mcp
  claude mcp add --transport http yontu-english https://yontu.senrecep.com/en/mcp
  ```

- Diğer istemciler: Streamable HTTP sunucusu alan her istemciye adres verilir. İki `server.json` dosyası da adresi MCP Registry'de `remotes` altında listeler.

HTTP üzerinden dokuz aracın hepsi listelenir. Barındırılan sunucuya gönderilen metin makinenizden çıkar. Sunucu metni saklamaz, adresinizi kaydetmez ([gizlilik](https://senrecep.github.io/yontu/privacy/), [kullanım koşulları](https://senrecep.github.io/yontu/terms/)). Makinede kalması gereken metin için stdio sunucusunu kullanın.

<details>
<summary>Barındırılan sunucunun sınırları</summary>

Tam liste: [deploy/mcp](deploy/mcp/README.md).

- Her metin argümanı en çok 50.000 karakter tutabilir. Boşluksuz 1.000 karakteri aşan bir dizi kabul edilmez, bu yüzden metindeki uzun bir URL ya da data URI geri çevrilir. İstek gövdesi en çok 256 KiB olabilir.
- `deep: true` kapalıdır.
- 20 saniyeden uzun süren bir araç çağrısı hatayla biter.
- Aynı anda dört istek çalışır. Dördü de doluysa sunucu `503` ve `Retry-After` ile yanıt verir. Kendi makinesinden bağlanan bir istemci (Claude Code, bir düzenleyici, bir betik) 10 saniyede 10 istek gönderebilir, sonra 10 saniye `429` alır. claude.ai bu sınırın dışındadır.
- claude.ai araç sonuçlarını yaklaşık 150.000 karakterde keser. Çok bulgulu uzun bir metni parça parça gönderin.
- MCP protokolünün 2024-11-05 ile 2025-11-25 arasındaki sürümleri çalışır. Yalnız 2026-07-28 sürümünü konuşan bir istemci bağlanamaz.

</details>

### claude.ai'a skill ve eklenti yükleme

<details>
<summary>Marketplace, zip yükleme ve ekip eşitlemesi</summary>

claude.ai'da Customize > Plugins > Add marketplace altına `senrecep/yontu` yazılır, `yontu-lite` ve `yontu-english` kurulur. Kancalar ve yerel MCP sunucuları sohbette çalışmaz. MCP için yukarıdaki barındırılan bağlayıcı eklenir. Marketplace eklemeden [sürümler](https://github.com/senrecep/yontu/releases) zip dosyalarını taşır (eklenti zip'leri v0.15.0 ve yontu-english-v0.6.0 sürümünden beri): yontu sürümlerinde `yontu-plugin.zip`, `yontu-lite-plugin.zip` ve `yontu-skill.zip`, yontu-english sürümlerinde `yontu-english-plugin.zip` ve `yontu-english-skill.zip`. Eklenti zip'i Add > Upload plugin ile, skill zip'i Customize > Skills altından yüklenir. Denetleyicinin çalışması için kod çalıştırma açık olmalıdır. Team ve Enterprise'da Owner bunun yerine tek dosyalık özel bir depoyu eşitler. Skill mobil uygulamalarda denenmedi. Adımlar: [integrations/claude-ai](integrations/claude-ai/README.md).

</details>

### Sağlayıcıya ve yüzeye göre

Her yolun verdikleri. Adımlar, tarihler ve neyin denendiği: [senrecep.github.io/yontu/tr/install/](https://senrecep.github.io/yontu/tr/install/).

| Nerede | Skill | Kancalar | MCP | Yol |
|---|---|---|---|---|
| Claude Code (terminal, masaüstü uygulaması, IDE) | var | var | var | `/plugin install yontu@yontu` |
| claude.ai, Claude Desktop ve mobil sohbet | var | yok | uzak bağlayıcı; Claude Desktop yerel stdio sunucusunu da alır ([integrations/claude-desktop](integrations/claude-desktop/README.md)) | Customize > Plugins > Add marketplace `senrecep/yontu` |
| Cowork | var | var | yerel oturumda | aynı eklenti sayfası |
| Claude Team ve Enterprise | var | var | var | Owner'ın eşitlediği özel marketplace |
| ChatGPT çalışma alanı | var | yok | barındırılan adres özel MCP sunucusu olarak, denenmedi | yönetici `senrecep/yontu` deposunu GitHub'dan aktarır |
| Codex CLI, ChatGPT masaüstü | var | var, `/hooks` içinde onayladıktan sonra | var | `codex plugin marketplace add senrecep/yontu` |
| Gemini CLI | var | elle | var | `gemini extensions install https://github.com/senrecep/yontu` |
| Antigravity | var | belirsiz | var | `agy plugin import claude` |
| Cursor | var | denenmedi | denenmedi | `npx plugins add senrecep/yontu -t cursor` |
| VS Code, Copilot CLI | var | düzenleme sonrası kancası, denenmedi | denenmedi | `chat.plugins.marketplaces`, `copilot plugin marketplace add` |
| Birden çok ajan | var | ajana göre | ajana göre | `npx plugins add senrecep/yontu` |
| Hermes Agent | var | yok (kanca yalnız günlüğe yazar) | elle | `scripts/install.sh --hermes --apply`, MCP için [integrations/hermes](integrations/hermes/README.md) |
| OpenCode, Cline, Windsurf, Zed | elle | yok | elle | `integrations/<ajan>/` altındaki ayar dosyası |
| Skill klasörü okuyan öbür ajanlar | var | yok | elle | `npx skills add senrecep/yontu` |
| Herhangi bir uzak MCP istemcisi | yok | yok | barındırılan adres | `https://yontu.senrecep.com/mcp`, `https://yontu.senrecep.com/en/mcp` |

yontu-english için aynı yollarda `yontu` eklentisinin yanına `yontu-english` eklentisi kurulur. Elle ayarlanan ajanlar `yontu-english mcp` komutunu ve [integrations/](integrations/README.md) altındaki `*.english.*` dosyalarını kullanır. Ayar dosyaları, tam yollar ve hangi sürümde neyin denendiği de orada.

### Kurulum profilleri

| Profil | Ne yüklenir | Claude Code | Diğer ajanlar |
|---|---|---|---|
| `lite` | yalnız skill, denetleyiciyi kabuktan çalıştırır | `/plugin install yontu-lite@yontu` | `scripts/install.sh --<ajan> --profile lite --apply` |
| `standard` | `lite` ve kancalar | `full` kullanılır | `--profile standard` kanca ayarını da yazdırır |
| `full` | `standard` ve MCP sunucusu | `/plugin install yontu@yontu` | `--profile full` kanca ve MCP ayarlarını yazdırır |

`install.sh`, `--apply` verilmezse yalnız ne yapacağını gösterir. Diske yalnız skill klasörünü yazar, ayarları elle eklemeniz gerekir. Claude Code'da `yontu` ve `yontu-lite` eklentilerinden yalnız birini kurun. `yontu-english` eklentisi ikisinin yanına da kurulabilir.

Bağlam maliyeti: tam eklenti MCP araçları hariç sürekli yaklaşık 210, lite yaklaşık 185 token tutar. Bir blog yazısını baştan sona yeniden yazmak toplam yaklaşık 4.000 token harcar. Sayılar, yöntem ve neyin ne zaman yüklendiği: [docs/CONTEXT.md](docs/CONTEXT.md).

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

stdio üzerinden sunucu varsayılan olarak ilk üç aracı listeler. Dokuzunun da listelenmesi için sunucunun ortamına `YONTU_MCP_TOOLS=full` eklenir (yontu-english için `YONTU_ENGLISH_MCP_TOOLS=full`). Diğer altı araç her durumda yanıt verir, ama çoğu istemci modele yalnız listelenen araçları gösterir. HTTP üzerinden ve barındırılan sunucuda iki sunucu da dokuz aracı listeler.

MCP istemleri: `turkcelestir` (metni Türkçeye çevirir ya da uyarlar), `yogunlastir` (metni sıkılaştırır).

## Kullanım

```
yontu lint DOSYA... [--register SLUG] [--tur KIMLIK] [--layer tdk,ai-iz] [--min-level warning] [--format json]
yontu lint DOSYA --fix [--write]    # yalnız güvenli tdk düzeltmeleri; --write dosyaya yazar
yontu lint DOSYA --format json --lang-report  # her cümlenin dili
yontu lint DOSYA --deep             # biçimbilim ölçüleri (yontu[deep] gerekir)
yontu compare ESKI YENI             # sadakat kapısı; --strict ile uyarıda da 1 döner
yontu compare ESKI YENI --fail-on SD-15,SD-17,SD-18,SD-19  # yalnızca bu uyarılarda (ve her hatada) 1 döner
yontu stats DOSYA                   # cümle uzunluğu, Ateşman okunabilirliği, yoğunluk
yontu rules [--layer tdk]           # kural listesi
yontu explain AI-E6                 # bir kuralın kaynağı ve örnekleri
yontu profiles [KIMLIK]             # türler ve register'lar
yontu lint DOSYA --enable KIMLIK    # varsayılanda kapalı bir kuralı açar (kimlik, etiket ya da all)
yontu lint DOSYA --config YOL       # ayarları bu .yontu.json dosyasından okur
yontu mcp [--http --port 8080]      # MCP sunucusu, varsayılan stdio
yontu hook --format AJAN --event post-edit|stop|session-end  # kancaların çalıştırdığı komut; bkz. integrations/
yontu --version
```

CI'da `--strict` yerine `yontu compare ESKI YENI --fail-on SD-15,SD-17,SD-18,SD-19` kullanın. Bir modele anlamı koruması söylenerek yaptırılan 100 yeniden yazımın (60 Türkçe, 40 İngilizce) 51'ini `--strict`, 9'unu bu liste durdururdu ([ölçüm](docs/calibration.md#false-alarms-on-faithful-rewrites-2026-12-28)). Olumsuzluk ve kip değişiklikleri (SD-07, SD-08) Türkçede bu durumda yalnızca uyarı verir. Bu yüzden uyarıları da okuyun.

`compare`, `stats`, `rules`, `explain` ve `profiles` de `--format json` alır.

`--min-level` verilen düzeyin altındaki bulguları gizler (`info`, `warning`, `error`). `--lang-report` JSON çıktısına `lang_report` anahtarını ekler: her cümlenin dili (`tr`, `en`, `mixed`, `unknown`) ve maskelenen bölgeler. Biçimi [docs/lang-report.md](docs/lang-report.md) anlatır. `--deep` çıktıya `deep` anahtarını ekler (metin çıktısında bir özet satırı): edilgen fiilli cümlelerin payı, `-(y)An` ortacı taşıyan kelimelerin payı, son kelimesinin çekimli bir fiil okunuşu (zaman ya da kip) olan cümlelerin payı ve sözlük biçimi (lemma) üzerinden MATTR (50 kelimelik pencere), MTLD ve Yule K. Bunun için isteğe bağlı [zeyrek](https://pypi.org/project/zeyrek/) çözümleyicisi (MIT) kullanılır, `yontu[deep]` ile kurulur. zeyrek yoksa `--deep` 2 ile çıkar. Bu ölçüler bulgu üretmez, çünkü insan metnindeki yanlış alarm oranları henüz ölçülmedi. MCP aracı `lint_text` aynı ölçüleri `deep: true` ile verir. `DOSYA` yerine `-` yazılırsa metin standart girdiden okunur. `lint` ve `compare` hata bulursa (`--strict` ile uyarı bulursa da) 1, kullanım yanlışında 2 ile çıkar. `compare --fail-on ID` yalnızca o kimlikteki uyarıda 1 ile çıkar, öbür uyarıları geçirir. Örneğin SD-17 değişen birim, para birimi ya da sınırdır. SD-18 yer değiştiren iki değerdir. SD-19 tersine dönen bir anlam sözcüğü ya da kaybolan bir koşuldur.

`--register` ve `--tur` verilmezse yontu register'ı içerikten tahmin eder. Emin olamazsa `notr` kullanır. Bu durumda bütün üslup kuralları `info` düzeyinde kalır.

Proje ayarları `.yontu.json` dosyasına yazılır (`register`, `tur`, `enable`, `rules`, `terimler`). `terimler` projenin terim sözlüğüdür: `[{"terim": "dağıtım", "esdeger": ["deployment", "deploy"]}]` yazılırsa aynı kavram bir metinde birden çok terimle geçtiğinde ST-39 öteki terimleri gösterir ve `dağıtım` terimini önerir. Tek satırda bir kuralı kapatmak için `<!-- yontu-disable-next-line KS-01 -->`, bir bölüm için `<!-- yontu-disable KS-01 -->` ve `<!-- yontu-enable KS-01 -->` kullanılır.

### pre-commit ve GitHub Actions

İkisi de `lint` çalıştırır ve yontu 0.21.0 ya da sonrasını ister. `vX.Y.Z` yerine bir [sürüm etiketi](https://github.com/senrecep/yontu/releases) yazın. `yontu`, `error` düzeyinde bulgu varsa durur. İngilizce kuralların hiçbiri `error` değildir, bu yüzden `yontu-english` ancak `--strict` ile durur. pre-commit hook'u bu seçeneği kendisi verir.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/senrecep/yontu
    rev: vX.Y.Z
    hooks:
      - id: yontu
        files: \.tr\.md$
      - id: yontu-english
        exclude: \.tr\.md$
```

```yaml
# .github/workflows/prose.yml
steps:
  - uses: actions/checkout@v7
  - uses: senrecep/yontu@vX.Y.Z
    with:
      files: |
        README.tr.md
        docs/*.tr.md
  - uses: senrecep/yontu@vX.Y.Z
    with:
      language: en
      args: --strict --min-level warning
      files: README.md
```

Action'ın `files` girdisi her satırda bir git pathspec alır ve yalnız git'in izlediği dosyalara bakar. Çalıştığı makinede `python3` bulunmalıdır, başka bir şey kurmaz.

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

Ölçümde kullanılan derlem herkese açık: [yontu-derlem](https://github.com/senrecep/yontu-derlem). Türkçe bölümünde ChatGPT'nin çıktığı 30 Kasım 2022'den önce yazılmış insan metinleri ve 7 model ailesinden 2.450 cevap var. Bir kuralın insan metninde ne sıklıkla tetiklendiğini, insan metnini model metninden ne kadar ayırdığını bu verilerle siz de ölçebilirsiniz. Yöntem [docs/calibration.md](docs/calibration.md) dosyasında. Her insan metni kendi kaynağının lisansını korur.

## Sınırlar

- yontu bir yapay zekâ dedektörü değildir. Kalıp bildirir. Bir bulgu metnin makineyle yazıldığını göstermez, temiz rapor da tersini kanıtlamaz. Dedektör atlatmak bu projenin amacı değildir.
- `ai-iz`, `stil` ve `yogunluk` kuralları yüzey biçimine bakan düzenli ifadeler ve sayımlardır. Biçimbilim çözümlemesi yoktur (`--deep` yalnız ölçü ekler). Yanlış alarm olur, çoğu `info` düzeyindedir.
- Cümle bantları ve yoğunluk eşikleri alan yazınından ve incelemeden gelir. İki kalibrasyon turu bütün kuralları `teknik`, `commit`, `akademik`, `haber`, `blog`, `hukuk` ve `ui` register'larında insan metinleriyle ölçtü ([birinci tur](docs/calibration.md#first-round-2026-12-06), [ikinci tur](docs/calibration.md#second-round-2026-12-06)). Öbür register'lar ölçülmedi, kuralları `info` ya da `warning` düzeyinde kalır.
- Sözlük paketi yok. Denetleyici bilinen yanlışları yakalar, her yazım yanlışını değil.
- `compare` metni anlamaz. Kapalı sözcük listeleriyle yüzey biçimlerini sayıp eşleştirir, bu yüzden temiz sonuç anlamın korunduğunu kanıtlamaz. Zamanı, kişiyi, listelerinde olmayan zıt anlamlıları, "ilk" ile "son" farkını, düz cümleye dönen soruyu ve iki cümle arasında yer değiştiren adları okumaz. Anlamı koruyan bir eş anlamlı da uyarı verebilir. Bilginin önemli olduğu yerde yeni metni kendiniz de okuyun.

## Katkı

[CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın. Yeni kural için kaynak, kanıt etiketi ve örnek dosya gerekir. En değerli katkı, herhangi bir türde özenle yazılmış insan metnidir. Kalibrasyon bu metinlerle yapılacak.

## Teşekkür

- Türk Dil Kurumu: Yazım Kuralları ve Güncel Türkçe Sözlük.
- Oguzhan Durmaz'ın [turkish-humanify](https://github.com/durmazoguzhan/turkish-humanify) ve bushrabeg'in [turkce-humanizer](https://github.com/bushrabeg/turkce-humanizer) projeleri (ikisi de MIT). Bu projelerden alınan fikirler yeniden yazıldı ve TDK kurallarıyla denetlendi.
- Vikipedi'deki "Signs of AI writing" sayfası, kalıp kataloğunun iskeleti için.
- Bütün kaynaklar: `skills/yontu/references/kaynaklar.md`.

## Lisans

MIT. [LICENSE](LICENSE) dosyasına bakın.
