"""Turkish word lists for anlam.meaning_changes, and what each axis is called in a finding.

fidelity.compare adds the sentence splitter and the number reader. An axis is only as wide as the
faithful rewrites allow: a word whose loss is usually style (çok, tam, bazı) is left out.
"""
import re

_W = r"[^\W\d_]"          # a letter
_NO = r"(?![^\W\d_])"     # the word ends here
_S = r"(?<!\w)"           # the word starts here
_MONTH = r"(?:ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)"
_DAY = r"(?:pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar)"
_CASE = r"(?:['’]?" + _W + r"{1,6})?" + _NO
# what may stand between a number and the word that limits it: a suffix and up to two words
_GAP = r"(?:\s?[%₺$€£])?['’]?" + _W + r"*(?:\s+" + _W + r"+(?:['’]" + _W + r"*)?){0,2}?"
_LEAD = r"(?:\s+" + _W + r"+){0,3}\s*[%₺$€£]?"
_RANGE = r"(?:\d[\d.,]*(?:['’]" + _W + r"+)?\s*(?:[-–]|" + _S + r"(?:ila|ile|ve|veya)" + _NO + r")\s*)?"


def _unit(*names):
    """Unit names after a number: a long one may take a suffix without an apostrophe."""
    return r"[ -]?(?:" + "|".join(
        n + (r"(?:['’]?" + _W + r"{0,6})" if len(n) > 2 else r"(?:['’]" + _W + r"{1,6})?") for n in names) + r")(?!\w)"


_UNITS = {
    "yüzde puan": (None, r"(?:yüzde\s+)?puan" + _CASE),
    "%": (r"(?:%|" + _S + r"yüzde)\s?" + _RANGE, r"(?:\s?[-–]\s?\d[\d.,]*)?\s?%"),
    "lira": (r"₺|" + _S + r"(?:try|tl)", r"₺|" + _unit("tl", "lira", "try")),
    "dolar": (r"\$|" + _S + r"usd", r"\$|" + _unit(r"(?:abd\s+)?dolar", "usd")),
    "euro": (r"€|" + _S + r"eur", r"€|" + _unit("euro", "avro", "eur")),
    "sterlin": (r"£|" + _S + r"gbp", r"£|" + _unit("sterlin", "gbp")),
    "gram": (None, _unit("g", "gr", "gram")),
    "kilogram": (None, _unit("kg", "kilo(?![mv])", "kilogram")),
    "miligram": (None, _unit("mg", "miligram")),
    "ton": (None, _unit("ton")),
    "yemek kaşığı": (None, _unit(r"yemek\s+kaşığı")), "tatlı kaşığı": (None, _unit(r"tatlı\s+kaşığı")),
    "çay kaşığı": (None, _unit(r"çay\s+kaşığı")),
    "mililitre": (None, _unit("ml", "mililitre")),
    "litre": (None, _unit("l", "lt", "litre")),
    "km/sa": (None, r"\s?km/(?:sa|saat|h)" + _NO), "km/sn": (None, r"\s?km/sn?" + _NO),
    "kilometre": (None, _unit("km", "kilometre")),
    "metre": (None, _unit("m", "mt", "metre")),
    "santimetre": (None, _unit("cm", "santimetre", "santim")),
    "milimetre": (None, _unit("mm", "milimetre")),
    "kilovat": (None, _unit("kw", "kilovat(?!s)")), "kilovatsaat": (None, _unit("kwh", "kilovatsaat")),
    "mil": (None, r"\s?mil(?:['’]?(?:lik|e|i|den|de))?(?!\w)"),
    "KB": (None, _unit("kb")), "MB": (None, _unit("mb")),
    "GB": (None, _unit("gb")), "TB": (None, _unit("tb")),
    "milisaniye": (None, _unit("ms", "milisaniye")),
    "saniye": (None, _unit("sn", "saniye")),
    "dakika": (None, _unit("dk", "dakika")),
    "saat": (None, _unit("saat")),
    "iş günü": (None, r"\s?iş\s+gün" + _W + r"*"),
    "gün": (None, _unit("gün")),
    "hafta": (None, _unit("hafta")),
    "ay": (None, r"\s?ay(?:['’]?(?:lık|da|dan|a|ı|ın|dır|lığına))?(?!\w)"),
    "yıl": (None, _unit("yıl", "sene")),
    "kişi": (None, _unit("kişi")),
    "adet": (None, _unit("adet")),
    "kat": (None, r"\s?kat(?:ı|ına|ından|a)?(?!\w)"),
}
# a word that names a point in time; "15 Mart'a kadar" sets no upper bound
_TIME = r"(?:['’]?" + _W + r"*\s+)?(?:" + _MONTH + r"|" + _DAY + r"|gün|hafta|ay|yıl|tarih)"

_MOVE = (r"(?:art(?!ık|ist)[ıiatm]|azal|düş|yüksel|gerile|büyü(?!k)|küçül|çık|çek|in(?:di|er|iyor|ecek|miş|me)|indir(?!im)"
         r"|ulaş|zam)")

_BIG = r"(?:fazla|çok|uzun|büyük|yüksek|yukarı|ileri)"
_SMALL = r"(?:az|kısa|küçük|düşük|aşağı|genç|eski)"
_OR = r"(?:ve|veya|ya\s+da)\s+"
_LIMIT = r"(?:yaş\s+)?(?:sınır|limit)" + _W + r"*"
_NO_NOM = "".join(r"(?<!\b%s)" % w[:-1] for w in ("dakika", "hafta", "saniye", "sene", "lira", "derece", "tane", "sayfa", "metrekare"))
_NOM = r"(?:" + "|".join(r"(?<=\b%s)" % w for w in ("dakika", "hafta", "saniye", "sene", "lira", "derece", "tane", "sayfa", "metrekare")) + r")"
# a ban on one side of the number is a bound on the other side: "8'den az olamaz" = "en az 8"
_BARRED = (r"(?=(?:,?\s+(?:" + _OR + r")?\d\S*(?:\s+" + _W + r"+)?\s+" + _BIG + r")?(?:\s+(?!\w*(?:[ae]n|l[ıiuü]|l[ae]r(?:d?[ae]))\s)" + _W + r"+){0,2}?\s+"
           r"(?:" + _W + r"*(?:[ae]m[ae]z(?!s[ae])|m[ae]m[ae]l[ıi]|m[ae]m[ae]s[ıi]|m[ae]y[ıi]n|m[ae]s[ıi]n)|olm(?:[ae]z|[ae]d[ae]n|[ae]m[ae]k|[ae]y[ae])"
           r"|(?:kabul|izin|müsaade)\s+" + _W + r"+m(?:[ae]z|[ıi]yor)|değil|yasak)" + _W + r"*)")
_NOT_PAST = r"(?:aş|geç)(?:[ıi]l)?[ae]?m(?:[ae]z|[ae]m|[ae]y|[ae]d[ae]n|[ae]s[ıi]n" + _NO + r"|[ıi]ş|[ıi]yor)"
_DENIED = r"(?=(?:\s+" + _W + r"+){0,4}?\s+(?:" + _W + r"*m(?:[ae]z|[ae]y[ıi]n|[ae]m[ae]l|[ıi]yor)|yok|değil|yasak)" + _W + r"*)"
_PERIOD = r"(?:saniye|dakika|saat|iş\s+gün|gün|hafta|ay|yıl)"
_WITHIN = r"\s+" + _PERIOD + r"\s+(?:içinde|içerisinde|zarfında)" + _NO
_SPAN = _S + _PERIOD + r"(?:d[ae]|l[ıiuü]k|[üı]n[üı]z)" + _W + r"*|" + _S + r"süre" + _W + r"*"

# The comment above each axis shows an edit it catches: old text → new text. compare may report
# the edit under an older id: "yön" is SD-15.
TAGS = {
    # "Paket 5 kg geliyor." → "Paket 5 gram geliyor."
    "birim": {"mode": "swap", "poles": _UNITS},
    # "Oran %5 arttı." → "Oran 5 arttı."
    "yüzde": {"mode": "change", "poles": {"%": _UNITS["%"], "puan": _UNITS["yüzde puan"]}},
    # "Dosya 10k satır." → "Dosya 10m satır."
    "ölçek": {"mode": "swap", "poles": {
        "bin": (None, r"\s?(?:k|bin)(?!\w)"), "milyon": (None, r"m(?!\w)|\s?(?:mn|milyon)(?!\w)"),
        "milyar": (None, r"b(?!\w)|\s?(?:mlr|milyar)(?!\w)")}},
    # "Hava -5 derece." → "Hava 5 derece."
    "işaret": {"mode": "change", "poles": {
        "eksi": (r"(?:(?:^|[\s(|])[-−–][%₺$€£]?(?!\s)|" + _S + r"eksi\s)", None)}},
    # "İade 14 gün içinde yapılır." → "İade 14 gün sonra yapılır."
    "süre sınırı": {"mode": "swap", "poles": {
        "kadar": (None, _GAP + r"(?:[ae]\s+(?:kadar|dek|değin)|\s+(?:içinde|içerisinde|zarfında)|[dt][ae]n\s+(?:sonra" + _W + r"*" + _NO + _DENIED + r"|(?:daha\s+)?önce(?!\w)(?!" + _DENIED + r")))" + _NO),
        "itibaren": (None, _GAP + r"(?:[dt][ae]n\s+(?:itibaren|beri|bu\s+yana|başlayarak|önce(?=" + _DENIED + r"))|(?:\s+ve)?\s+sonra" + _W + r"*)" + _NO),
        "boyunca": (None, _GAP + r"\s+(?:boyunca|süresince)" + _NO),
        "önce": (None, _GAP + r"\s+önce(?:sin" + _W + r"*|den)?" + _NO)}},
    # "Başvuru 5 Mart'a kadar açık." → "Başvuru 5 Mart açık."
    "son tarih": {"mode": "drop", "poles": {
        "kadar": (_S + r"(?:en\s+geç|son\s+(?:gün|tarih|başvuru)" + _W + r"*)" + _LEAD + r"(?:\d{1,2}\s+" + _MONTH + r"\s)?",
                  # 17.00'ye, 2027'ye, 5 Mart'a kadar; "5 kişiye kadar" is an upper bound
                  r"(?:(?<=\d[.:]\d\d)|(?<=\b20\d\d)|(?=\s+(?:" + _MONTH + r"|" + _DAY + r")))" + _GAP + r"[ae]\s+(?:kadar|dek|değin)" + _NO +
                  # 5 Mart son gün, 5 Mart'ta bitiyor; after another noun the words are plain ones
                  r"|(?=\s+" + _MONTH + r")" + _GAP + r"\s+(?:son\s+(?:gün|tarih|başvuru)|bit(?:iyor|er|ecek)|dol(?:uyor|ar|acak))" + _W + r"*"
                  r"|" + _WITHIN)},
        "also": _S + r"(?:son(?!ra)|geç(?!en|miş)|önce|aras[ıi]|kapan|bit|dol|kadar|en\s+az|asgari|minimum|sür)" + _W + r"*|\d\s*[-–]\s*\d|" + _SPAN},
    # "En az 3 kişi gerekir." → "En fazla 3 kişi gerekir."
    "sınır": {"mode": "change", "poles": {
        "en az": (_S + r"(?:en\s+az(?:ından)?|en\s+erken|asgari|minimum|alt\s+" + _LIMIT + r"|>|≥|>=)" + _NO + _LEAD,
                  r"\+(?!\s?\d)|" + _GAP + r"(?:[dt][ae]n\s+(?:daha\s+)?(?:" + _BIG + _W + r"*" + _NO + r"(?!" + _BARRED + r")|" + _SMALL + _W + r"*" + _NO + _BARRED + r")"
                  r"|n?[ıiuü]n\s+(?:(?:üzerin|üstün)" + _W + r"*" + _NO + r"(?!" + _BARRED + r")|altın" + _W + r"*" + _NO + _BARRED + r")"
                  r"|[yn]?[ıiuü]\s+(?!" + _NOT_PAST + r")(?:aş|geç(?:en|t|m[ei]|iyor))" + _W + r"*|\s+(?:aşkın|üstü|üzeri)" + _NO +
                  r"|\s+yaşını\s+(?:doldur|bitir|tamamla)" + _W + r"*)"
                  r"|(?!\s+" + _MONTH + r")" + _GAP + r"\s+" + _OR + r"(?:üzeri|üstü|yukarısı|sonra(?:sı|ki)|daha\s+(?:fazla|büyük|uzun|yüksek|yeni|üst))" + _W + r"*"),
        "en çok": (_S + r"(?:en\s+fazla|en\s+çok|azami|maksimum|üst\s+" + _LIMIT + r"|<|≤|<=)" + _NO + _LEAD,
                   r"(?!" + _TIME + r")(?!(?<=\d[.:]\d\d)['’]y?[ae]\s)(?<!(?<!\d)(?:19|20)\d\d)" + _GAP + r"(?<!çıkan)(?<!olan)(?<!ulaşan)(?<!gelen)(?<!dolan)(?<!bulan)(?<!sonun)(?<!başın)(?<!ortasın)" + _NO_NOM + r"[ae]\s+(?:kadar|varan)" + _NO +
                   r"|" + _GAP + r"(?:[dt][ae]n\s+(?:daha\s+)?(?:" + _SMALL + _W + r"*|" + _BIG + _W + r"*" + _NO + _BARRED + r")"
                   r"|n?[ıiuü]n\s+(?:altın" + _W + r"*|(?:üzerin|üstün)" + _W + r"*" + _NO + _BARRED + r")"
                   r"|[yn]?[ıiuü]\s+(?:" + _NOT_PAST + r"|bulm(?:uyor|[ae]z|[ae]d[ıi]))" + _W + r"*|(?:l[ae]|\s+ile)\s+sınırl[ıa]" + _W + r"*)"
                   r"|['’]?" + _W + r"*(?:\s+" + _W + r"+)?\s+(?:" + _OR + r")?alt[ıi]" + _NO + r"(?!\s+(?:farklı|ayrı|kişi|gün|ay|yıl|saat|adet))"
                   r"|(?!\s+" + _MONTH + r")" + _GAP + r"\s+" + _OR + r"(?:önce(?:si|ki)|daha\s+(?:az|küçük|kısa|düşük|eski|alt))" + _W + r"*|" + _WITHIN),
        "yaklaşık": (r"[~≈]|" + _S + r"(?:yaklaşık|aşağı\s+yukarı|ortalama|neredeyse|tahminen|takriben|±)" + _NO + _LEAD,
                     _GAP + r"(?:\s+(?:civarı|dolay|falan|filan|küsur)" + _W + r"*|[ae]\s+yakın" + _NO + r"|[yn]?[ıiuü]\s+bul(?:uyor|ur|du)" + _W + r"*|(?:(?<![aeıiuü])|" + _NOM + r")\s+kadar" + _NO + r")|\s?±")},
        "also": _S + r"(?:(?:sınır|limit)" + _W + r"*|en\s+(?:düşük|yüksek|uzun|kısa|küçük|büyük|geç|az|çok|fazla|erken)|asgari|azami|minimum|maksimum|itibaren|başla" + _W + r"*|(?:üzer|üst|alt)[ıi]" + _W + r"*"
                r"|aş[ıam]" + _W + r"*|geç[em]" + _W + r"*|yet(?:er|iyor)" + _W + r"*|sonra|önce|kadar|son\s+\d)" + r"|" + _SPAN},
    # "Fiyat 50 liraya düştü." → "Fiyat 50 lira düştü."
    "değişim": {"mode": "swap", "poles": {
        "değerine": (None, _GAP + r"(?<![dt])(?<!\blir)(?<!\bderec)(?<!\bmetrekar)(?<!\btan)[ae]\s+(?:kadar\s+)?" + _MOVE),
        "kadar": (None, r"(?:\s?[%₺$€£])?(?:\s+(?:tl|lira|dolar|euro|avro|puan|kişi|adet|kat|kilo|kg|derece|bin|milyon|milyar"
                        r"|kadar|oranında))*\s+(?:daha\s+)?" + _MOVE)}},
}

_COND = _S + r"(?!yoksa|kısa|nedense|yasa|ise|yükse|ekse|akse|aksa|takse|kursa|(?:ders|ters|kurs|burs|hırs|fars|faks|boks|seks|indeks|refleks|kompleks|lüks)[ae]\b)" + _W + r"+(?:[kçştğ]s[ae]|[ıiuü]rs[ae]|[aeılnr]rs[ae]|[ae]zs[ae]|[ıiuüae]ys[ae]|[dt][ıiuü]ys[ae]|yors[ae]|m[ıiuü]şs[ae]|c[ae]ks[ae])(?:n[ıi]z|m|n|k|l[ae]r)?" + _NO
_EVEN = r"\s+(?:bile|d[ae])" + _NO


_ASK = r"(?!\s+(?:kadar|zaman|gibi|için|var|yok|de)" + _NO + r")"  # ne kadar, ne zaman ask; they do not deny


def _w(words):
    return _S + r"(?:" + words + r")" + _NO


_NO_BOUND = r"(?!\s+(?:üzeri|üstü|yukarı|altı|sonra(?:sı|ki)|önce(?:si|ki)|daha|sınırl))"  # "18 veya üzeri" = "18 ve üzeri"

GROUPS = {
    # "Kişi başına 200 TL ödenir." → "Toplam 200 TL ödenir."
    "ücret esası": {"mode": "swap", "poles": {
        "başına": r"(?<!\w)(\w{2,5})\w*\s+(?:başına|başı)(?!\w)|(?<!\w)her\s+(?:bir\s+)?(?!zaman|gün|hafta|ay|yıl|sene|şey)(\w{2,5})\w*\s+için(?!\w)",
        "toplam": _w(r"toplam(?:da)?")}},
    # "Aylık ücret 200 TL." → "Yıllık ücret 200 TL."
    "dönem": {"mode": "swap", "poles": {
        "saniye": _w(r"her\s+saniye|(?<!\d )saniyede"), "dakika": _w(r"her\s+dakika|(?<!\d )dakikada"), "saat": _w(r"her\s+saat|saatlik|(?<!\d )saatte"),
        "gün": _w(r"her\s+gün|günlük|(?<!\d )günde"), "hafta": _w(r"her\s+hafta|haftalık|(?<!\d )haftada"),
        "ay": _w(r"her\s+ay|aylık|(?<!\d )ayda"), "yıl": _w(r"her\s+(?:yıl|sene)|yıllık|senelik|(?<!\d )(?:yılda|senede)")}},
    # "Satışlar arttı." → "Satışlar azaldı."
    "yön": {"mode": "swap", "poles": {
        "artış": _S + r"(?:art(?!ık|ist)(?:[ıiae]|t[ıi]|ış|mış)|yüksel|çoğal|büyü(?!k|l|t)|iyileş|değer\s+kazan|zamlan)" + _W + r"*|↑|▲"
                 r"|" + _S + r"[ıiuü]?(?:iki|üç|dört|beş|on)y?[ea]\s+katlan" + _W + r"*"
                 r"|" + _S + r"daha\s+(?:çok|fazla|yüksek|pahalı|uzun|büyük)" + _NO + r"|(?<=[dt][ae]n\s)(?:yüksek|pahalı|büyük|uzun)(?:d[ıiuü]r|t[ıiuü]r)?" + _NO,
        "azalış": _S + r"(?:azal|düş(?:tü|er|müş|ecek|üyor|üş|ür|me|sün)|in(?:di|er|iyor|ecek|miş|sin)(?!r)|indir(?!im|g|in|il)|gerile|küçül|kötüleş|değer\s+kaybe[td])" + _W + r"*|↓|▼"
                  r"|" + _S + r"daha\s+(?:az|düşük|ucuz|kısa|küçük)" + _NO + r"|(?<=[dt][ae]n\s)(?:düşük|ucuz|küçük|kısa)(?:d[ıiuü]r|t[ıiuü]r)?" + _NO}},
    # "Yeni sürüm daha hızlı." → "Yeni sürüm daha yavaş."
    "hız": {"mode": "swap", "poles": {  # not a direction: "daha hızlı" = "daha kısa sürüyor"
        "hızlı": r"(?:(?<!\w)daha\s+|(?<=[dt][ae]n\s))hızlı" + _CASE, "yavaş": r"(?:(?<!\w)daha\s+|(?<=[dt][ae]n\s))yavaş" + _CASE}},
    # "Kask zorunludur." → "Kask isteğe bağlıdır."
    "yükümlülük": {"mode": "swap", "poles": {
        "zorunlu değil": _S + r"(?:(?:zorunda|zorunlu|mecbur|mecburi|şart|gerekli)\s+değil" + _W + r"*|gerekme(?:z|di|mekte|yecek|yen)" + _W + r"*|gerekm[ıi]yor|gerek\s+yok"
                         r"|(?:zorunluluk|zorunluluğu|mecburiyet)\s+(?:değil|yok|(?:teşkil\s+)?etme(?:z|mekte))" + _W + r"*)",
        "yasak": r"m[ae]m[ae]l[ıi]" + _W + r"*|" + _S + r"yasak" + _W + r"*|" + _S + r"izin\s+verilmez",
        "serbest": _S + r"(?:isteğe\s+bağlı|serbest(?!\s+(?:meslek|bölge|piyasa|zaman|bırak))|izinli|izin\s+veril[ıi][yr]|hakkı\s+var|hakkına\s+sahip|tavsiye\s+e[dt]|öneril)" + _W + r"*",
        "zorunlu": _S + r"(?:zorunda|zorunlu|mecbur|mecburi|yükümlü|şart|gerekli)(?!\s+(?:değil|olmay|hassas|özen))" + _NO +
                   r"|" + _S + r"(?:zorunda|zorunlu|mecbur|yükümlü|şart|gerekli)(?:d[ıiuü]r|t[ıi]r|y[ıi]z|s[ıi]n|y[ıi]m|l[ae]r|yd[ıi]|dıy)" + _W + r"*"
                   r"|" + _S + r"mecburi(?:d[ıi]r)" + _NO +
                   r"|" + _S + r"gerek(?:ir|iyor|ecek|ti|mektedir)" + _W + r"*"
                   r"|" + _S + r"(?!(?:kre|dol|el|sar|kıy|hur|da)m[ae]l[ıi])" + _W + r"{2,}(?<!m[ae])m[ae]l[ıi](?:s[ıi]n(?:[ıi]z)?|y[ıi]z|y[ıi]m|l[ae]r|d[ıi]r(?:l[ae]r)?|yd[ıi])?" + _NO}},
    # "Formu imzalamalısınız." → "Formu imzalarsınız."
    "zorunluluk": {"mode": "drop", "poles": {}},
    # "İptal mümkündür." → "İptal imkânsızdır."
    "olanak": {"mode": "swap", "poles": {
        "mümkün": _w(r"mümkün(?:dür)?(?!\s+değil)"),
        "imkânsız": _S + r"(?:imk[aâ]ns[ıi]z|olanaksız|mümkün\s+değil)" + _W + r"*"}},
    # "Yağmur yağarsa maç ertelenir." → "Maç ertelenir."
    "koşul": {"mode": "drop", "clause": "before", "poles": {
        "bile": _COND + _EVEN,
        "ancak": r"(?:(?<=\w )ancak|" + _S + r"(?:yalnız(?:ca)?|sadece))\s[^,.;:]{0,80}?" + _COND,
        "koşul": r"(?<!ancak )" + _COND + r"(?!" + _EVEN + r")|" + _w(r"takdirde|koşuluyla|şartıyla|kaydıyla|sürece|müddetçe") + r"|" + _w(r"eğer") + r"(?![^.;:]{0,80}?" + _COND + r")"},
        "also": _W + r"+(?:[ıiuü]nc[ae]|[dt][ıiuü]ğ[ıiuü]nd[ae]|[dt][ıiuü]kç[ae]|[ıiuüae]rken)" + _NO +
                r"|" + _S + r"(?:yoksa|varsa|halinde|hâlinde|durumunda|durumda|hâlde|halde|koşul|şart)" + _W + r"*"},
    # "Kargo hariç 200 TL." → "Kargo 200 TL."
    "kapsam": {"mode": "drop", "poles": {
        "hariç": _S + r"(?:hariç|haricinde|(?<!yurt )(?<!şehir )(?<!ülke )(?<!mesai )(?<!yasa )(?:(?<![ıiuü]n )|(?<=l[ae]r[ıi]n )|(?<=l[ae]r[ıi]n[ıi]n ))dışında(?!n)|d[aâ]h[iî]l\s+değil)" + _W + r"*",
        "dahil": _S + r"d[aâ]h[iî]l(?!iye|i\b|de\b)(?!\w*\s+değil)" + _W + r"*"},
        "also": _S + r"(?:içer|kapsa|kat[ıi]l|ekle|başka|diğer|yalnız|sadece|saymaz|birlikte|ile\b|ise\b|ancak|kapalı|istisna|artı\b|dış[ıa]|kalan)" + _W + r"*|\+"},
    # the looser ways to say the two, which count only against each other
    # "Kargo fiyata eklenir." → "Kargo fiyata dahildir."
    "kapsam yönü": {"mode": "swap", "poles": {
        "hariç": _S + r"(?:hariç|haricinde|dışında|istisna|kapalı|artı|eklen|(?:içer|kapsa)m[ae](?!k|l|s[ıi](?!n\b)|\b))" + _W + r"*|\+|d[aâ]h[iî]l\s+değil|[dt][ae]n\s+başka" + _NO,
        "dahil": _S + r"(?:d[aâ]h[iî]l(?!iye|i\b|de\b)(?!\w*\s+değil)|(?:içer|kapsa)(?=[ıiuüy]?[ry])|birlikte)" + _W + r"*"}},
    # "Yalnızca üyeler girebilir." → "Üyeler girebilir."
    "sınırlama": {"mode": "change", "poles": {
        "yalnızca": _S + r"(?:sadece|yalnızca|yalnız(?=\s)|salt|münhasıran|bir\s+tek|topu\s+topu)" + _NO + r"(?![^.;]{0,80}\sdeğil)"
                    r"|(?<=\w )ancak(?=\s[^,.;:]{0,80}[ae]b[ıi]l[ıi]r)"},
        "also": _S + r"(?:sınırl|özgü|özel|ancak|tek(?!r|n|l)|başka|dışında|hariç|haricinde|istisna|gerek|şart|koşul|zorun|mecbur|ait|ibaret|bekle|kadar|yalnız|sadece|en\s+(?:az|fazla|çok))" + _W + r"*"
                r"|m[ae]l[ıi]" + _W + r"*|m[ae]d(?:[ae]n|[ıi]kç[ae])" + _NO + r"|cık(?:t[ıi]r)?" + _NO},
    # "Yemekten önce alın." → "Yemekten sonra alın."
    "sıra": {"mode": "swap", "poles": {
        "önce": _w(r"önce(?:sinde|si|den|sine)?|(?:bir\s+)önceki"),
        "sonra": r"(?<!bundan )(?<!ondan )(?<!daha )" + _w(r"sonra(?:sında|sı|dan|sına)?|(?:bir\s+)sonraki|ardından|akabinde")}},
    # "Cumaya kadar açık." → "Cumadan itibaren açık."
    "gün sınırı": {"mode": "swap", "poles": {
        "kadar": _S + _DAY + r"(?:['’]?y?[ae])\s+(?:kadar|dek|değin)" + _NO,
        "itibaren": _S + _DAY + r"(?:['’]?[dt][ae]n)\s+(?:itibaren|beri|sonra|bu\s+yana)" + _NO}},
    # "Toplantı bugün yapılacak." → "Toplantı yarın yapılacak."
    "zaman": {"mode": "swap", "poles": {
        "geçmiş": _S + r"(?:dün|geçen\s+(hafta|ay|yıl|sene|dönem|çeyrek))" + _NO,
        "şimdi": _S + r"(?:bugün|bu\s+(hafta|ay|yıl|sene|dönem|çeyrek))" + _NO,
        "gelecek": _S + r"(?:yarın|(?:gelecek|önümüzdeki)\s+(hafta|ay|yıl|sene|dönem|çeyrek))" + _NO}},
    # "İlacı sabah alın." → "İlacı akşam alın."
    "gün bölümü": {"mode": "swap", "poles": {
        "sabah": _w(r"sabah(?:ı|ları|leyin|a|tan)?"), "öğle": _w(r"öğle(?:n|den\s+sonra|yin|leri)?"),
        "akşam": _w(r"akşam(?:ı|ları|a|leyin|üstü)?"), "gece": _w(r"gece(?:si|leri|leyin|ye)?")}},
    # "Müze hafta içi açık." → "Müze hafta sonu açık."
    "hafta bölümü": {"mode": "swap", "poles": {
        "hafta içi": _S + r"hafta\s+içi" + _W + r"*", "hafta sonu": _S + r"hafta\s+sonu" + _W + r"*"}},
    # "Sistem her zaman yanıt verir." → "Sistem bazen yanıt verir."
    "sıklık": {"mode": "swap", "poles": {
        "her zaman": _w(r"her\s+zaman|daima|sürekli|hep"),
        "genellikle": _w(r"genellikle|çoğunlukla|genelde|çoğu\s+zaman"),
        "sık sık": _w(r"sık\s+sık|sıkça|sıklıkla"),
        "bazen": _w(r"bazen|ara\s+sıra|zaman\s+zaman|arada\s+bir"),
        "nadiren": _w(r"nadiren|seyrek|ender(?:en)?")}},
    # "Tüm kullanıcılar etkilendi." → "Bazı kullanıcılar etkilendi."
    "miktar": {"mode": "swap", "poles": {
        "tümü": _S + r"(?:tüm|bütün|hepsi|tamamı|herkes|ikisi\s+de|(?:iki|üç)\s+\w+\s+d[ae])" + _NO +
                r"|" + _S + r"(?:hepsi|tamamı|tümü)n\w*"
                r"|" + _S + r"her\s+(?!zaman|gün|hafta|ay|yıl|sene|saat|an|şey|ne|h[aâ]l|biri|iki|türlü|yönüyle|şeye|bir)\w+",
        "çoğu": _S + r"(?:çoğu(?!\s+zaman)|(?:büyük|önemli)\s+(?:bir\s+)?(?:bölümü|kısmı|çoğunluğu)|çoğunluğu)n?" + _W + r"*",
        "birçok": _S + r"(?:birçok|pek\s+çok|çok\s+sayıda)" + _W + r"*",
        "bazı": _S + r"(?:bazı|(?<!büyük )(?<!önemli )bir\s+(?:kısmı|bölümü)|kimi)" + _W + r"*",
        "birkaç": _S + r"(?:birkaç|az\s+sayıda)" + _W + r"*",
        "biri": r"(?<=[dt][ae]n )(?:yalnızca\s+|sadece\s+)?biri" + _NO}},
    # "Sorun kısmen çözüldü." → "Sorun tamamen çözüldü."
    "derece": {"mode": "swap", "poles": {
        "az": _w(r"biraz|kısmen|kısmi|hafif(?:çe)?"), "neredeyse": _w(r"neredeyse|hemen\s+hemen"),
        "tamamen": _w(r"tamamen|tümüyle|bütünüyle|ağır")}},
    # "Uzmanlara göre risk düşük." → "Risk düşük."
    "kaynak": {"mode": "drop", "poles": {
        "aktarım": _S + r"(?:iddia\s+e[dt]|iddiaya\s+göre|söylen(?:iyor|di|mekte)|öne\s+sür|ileri\s+sür|tahmin\s+e[dt]|görünüşe\s+göre|bildiğim\s+kadarıyla)" + _W + r"*"
                   r"|" + _W + r"+['’]y?[ae]\s+göre(?!\s+(?:çok\s+)?daha(?!\w))" + _NO + r"|" + _S + r"(?:uzman|yetkili|kaynak|tanık|araştırmacı|analist|eleştirmen|insan)(?:lara|lere|larına|lerine)\s+göre" + _NO + r"|[ae]c[ae]k\s+gibi" + _NO},
        "also": _S + r"(?:iddia|sav|göre|söyle|belirt|açıkla|düşün|muhtemelen|sanıl|anlaşıl|bekle|tahmin|olas|görüş|ifade|bulu|savun)" + _W + r"*|m[ıiuü]ş" + _NO},
    # "Muhtemelen yağmur yağacak." → "Belki yağmur yağacak."
    "olasılık": {"mode": "swap", "poles": {
        "güçlü": _w(r"büyük\s+(?:ihtimalle|olasılıkla|olasılık|ihtimal)|muhtemelen|yüksek\s+(?:ihtimalle|olasılıkla)"),
        "zayıf": _w(r"belki|olabilir|küçük\s+(?:bir\s+)?ihtimalle|düşük\s+(?:bir\s+)?olasılıkla")}},
    # "Şirket fabrika açmayı planlıyor." → "Şirket fabrika açıyor."
    "tasarı": {"mode": "drop", "poles": {
        "tasarı": _S + r"(?:planl|hedefl|amaçl)(?:[ıi]yor|[ae]n[ıi]yor|[ae]n?m[ae]kt|[ae]n?d[ıi]|[ae]n[ıi]r|[ae]r)" + _W + r"*|" + _S + _W + r"+m[ae]y[ae]\s+(?:çalış(?:tı|ıyor|acak|ır|mış)|niyet)" + _W + r"*"
                  r"|" + _S + _W + r"+m[ae]k\s+üzere(?:d[ıi]r|yd[ıi])?(?=\s*[.!;,]|\s*$)|m[ae]y[ıi]\s+dene(?:d|r|y|mi)" + _W + r"*|" + _S + r"(?:az\s+kalsın|niyetinde)" + _W + r"*"},
        "also": r"[ae]c[ae][kğ]" + _W + r"*|" + _S + r"(?:ama[cç]|hedef|plan|niyet|için|iste|isti|düşün|üzere|çalış|uğraş|dene)" + _W + r"*"},
    # "Şekerli içecek alın." → "Şekersiz içecek alın."
    "sIz eki": {"mode": "stem", "poles": {
        "-lI": _S + r"(" + _W + r"{3,}?)(?:l[ıiuü]|(?:s[ıiuü])?y?l[ae])(?:d[ıiuü]r)?" + _NO,
        "-sIz": _S + r"(" + _W + r"{3,}?)(?:s[ıiuü]z(?:c[ae]|d[ıiuü]r|l[ıiuü]k)?|\s+olmaksızın)" + _NO}},
    # "Ne süt ne şeker var." → "Süt ve şeker var."
    "ne ... ne": {"mode": "drop", "poles": {"ne ... ne": _w(r"ne") + _ASK + r"\s[^.;:?!]{1,60}?\s" + _w(r"ne") + _ASK + r"(?=\s)"}},
    # "Kurul başvuruyu reddetti." → "Kurul başvuruyu inceledi."
    "örtük olumsuzluk": {"mode": "drop", "poles": {
        "olumsuz": _S + r"(?:başarısız\s+ol|redde[td]|kaçın(?!ılmaz)|engelle|önle(?!m))" + _W + r"*"},
        "also": _S + r"(?:önüne\s+geç|durdur|geri\s+çevir|önün[üe]\s|koru|uzak\s+dur|vazgeç|yasak)" + _W + r"*"},
    # "Kimlik ve pasaport getirin." → "Kimlik veya pasaport getirin."
    "bağlaç": {"mode": "swap", "poles": {
        "veya": _w(r"(?:veya|yahut|veyahut|ya\s+da)" + _NO_BOUND) + r"|" + _S + r"ya\s[^.;:?!]{1,40}?\sya" + _NO + r"(?!\s+da)",
        "ve": _w(r"(?:ve|ile|hem)" + _NO_BOUND)}},
    # "Çay yerine kahve verildi." → "Çayın yanında kahve verildi."
    "yerine": {"mode": "swap", "poles": {
        "yerine": _w(r"yerine(?!\s+getir)"), "yanında": _w(r"yanı\s+sıra|birlikte|ek\s+olarak|yanına|(?<=n )yanında")}},
    # "Şeker yerine bal koyun." → "Şeker ve bal koyun."
    "yerine mi ve mi": {"mode": "stem", "poles": {
        "yerine": r"(\w{3,})\s+yerine(?!\s+getir)" + _NO, "ve": r"(\w{3,})\s+ve" + _NO}},
    # "Yağmur nedeniyle maç oynandı." → "Yağmura rağmen maç oynandı."
    "neden": {"mode": "swap", "poles": {
        "neden": _w(r"nedeniyle|yüzünden|sayesinde|dolayı|çünkü|böylece|bu\s+yüzden|bu\s+nedenle|sebebiyle"),
        "karşıtlık": _w(r"rağmen|karşın|yine\s+de")}},
    # "Çözüm geçicidir." → "Çözüm kalıcıdır."
    "süreklilik": {"mode": "swap", "poles": {
        "geçici": _S + r"(?:geçici|şimdilik|bir\s+süreliğine)" + _W + r"*", "kalıcı": _S + r"(?:kalıcı|temelli|tamamen)" + _W + r"*"}},
    # "- [x] Testleri çalıştır" → "- [ ] Testleri çalıştır"
    "işaret kutusu": {"mode": "swap", "poles": {"[x]": r"^\s*[-*+]\s+\[x\]", "[ ]": r"^\s*[-*+]\s+\[ \]"}},
    # "✅ Yedekleme" → "❌ Yedekleme"
    "simge": {"mode": "swap", "poles": {"✅": r"[✅✔✓☑]", "❌": r"[❌✖✗✘]"}},
    # "İstemci → sunucu" → "İstemci ← sunucu"
    "ok": {"mode": "swap", "poles": {"→": r"→|(?<!<)-->?|=>", "←": r"←|<--?(?!>)"}},
    # "~~Eski kural~~ geçerli." → "Eski kural geçerli."
    "üstü çizili": {"mode": "drop", "poles": {"~~": r"~~[^~\n]+~~"}},
    # "Yüzlerce kişi geldi." → "Binlerce kişi geldi."
    "büyüklük": {"mode": "swap", "poles": {
        "onlarca": _w(r"onlarca"), "yüzlerce": _w(r"yüzlerce"), "binlerce": _w(r"binlerce"), "milyonlarca": _w(r"milyonlarca")}},
    # "Üyelerin ikisi geldi." → "Üyelerin üçü geldi."
    "sayı sözcüğü": {"mode": "swap", "poles": {
        "katlan": _S + r"(iki|üç|dört|beş|on)y?[ea]\s+katla" + _W + r"*",
        "iyelik": _S + r"(iki|üç|dört|beş|altı|yedi|sekiz|dokuz)(?:s[ıi]|[ıiuü])(?:n[ıiuüae]n?)?" + _NO +
                  r"|" + _S + r"(yarı|çeyre)(?:s[ıi]|ğ[ıi])(?:n\w*)?" + _NO}},
}
GROUPS["zorunluluk"]["poles"]["zorunlu"] = GROUPS["yükümlülük"]["poles"]["zorunlu"]
GROUPS["zorunluluk"]["also"] = (r"(?<!s)(?:y[ıiuü]n|[ıiuü]n)(?:[ıiuü]z)?" + _NO + r"|" + _S + r"(?:gerek|zorun|şart|mecbur|yükümlü|lazım|mutlaka)" + _W + r"*"
                               r"|m[ae]l[ıi]" + _W + r"*")

ENDINGS = {
    "-DAn": r"['’]?[dt][ae]n" + _NO, "-DA": r"['’]?[dt][ae]" + _NO, "-(n)In": r"['’]n?[ıiuü]n" + _NO,
    "-(y)A": r"['’]?y?[ae]" + _NO, "-(s)I": r"['’](?:y|s)?[ıiuü]" + _NO, "-(y)lA": r"['’]?y?l[ae]" + _NO,
}
_CAP_MONTH = "|".join(("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
                       "Ekim", "Kasım", "Aralık"))
SPEC = {
    "tags": TAGS,
    "groups": GROUPS,
    "anchors": r"(?<!\w)(?:\d{1,2}\s+)?(?:" + _CAP_MONTH + r")(?!\w)(?:\s+\d{4}(?!\w))?"
               r"|(?<!\w)(?:pazartesi|salı|çarşamba|perşembe|cumartesi|cuma)(?!lar|lık)"
               r"|(?<!\w)(?!(?:USD|EUR|GBP|JPY|TRY|TL|ABD\s+[Dd]olar)(?!\w))[A-ZÇĞİÖŞÜÂÎÛ][^\W\d_]+",
    "suffix": ENDINGS,
    "joiner": r"(?:,\s*)?(?:ve|ile|veya|ya da|ya|hem|ne|[&/+])",
}
# axes that say how a sentence binds the reader: the modality counts of SD-08 may report the same edit
MODAL = frozenset(("yükümlülük", "zorunluluk", "olanak", "olasılık", "kaynak", "tasarı"))
# axes that turn round together with the two things they relate: "A, B'den ucuz" = "B, A'dan pahalı"
RELATION = frozenset(("yön", "hız", "sıra"))
# axes that belong to a number when the sentence has one
PER = frozenset(("ücret esası", "dönem", "büyüklük", "sayı sözcüğü"))
