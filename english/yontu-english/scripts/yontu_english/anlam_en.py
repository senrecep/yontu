"""The English spec of yontu.anlam.meaning_changes: word lists only, no logic.

TAGS read what stands next to a number (unit, sign, bound ...), GROUPS read words that turn a
sentence round. Every list is closed: a word that writers use as filler ("very", "just" before a
verb) or in many senses ("last", "for") is left out, or read only next to a word that settles it.
Regexes run on lowercased text; a capture group is part of the label.
"""
_NO = r"(?!\w)"
_S = r"(?<!\w)"


def _w(words):
    return _S + r"(?:" + words + r")" + _NO


def _unit(names):
    return r"[ -]?(?:" + names + r")" + _NO


_CUR = r"[$€£¥]?"
_GAP = r"(?:[\s-]+[a-z]+){0,3}?"
_TIME = r"(?:seconds?|minutes?|hours?|days?|nights?|weeks?|months?|quarters?|years?)" + _NO
_MONTHS = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
           r"|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)")
_DAY = (r"(?:" + _MONTHS + r"|(?:mon|tues|wednes|thurs|fri|satur|sun)day|today|tomorrow|yesterday|noon|midnight)" + _NO)
_LEAD = r"(?:\s+(?:the|a|an|ages?|of|is|are|was|be|to|" + _MONTHS + r"))*\s*" + _CUR
_FEWER = r"(?:less|fewer|smaller|lower|younger|shorter|under|below)"
_MORE = r"(?:more|greater|larger|bigger|higher|older|longer|over|above)"
# "can't upload files larger than", but not "no charge for orders over"
_NOT = (r"(?:(?:no|nor|without)(?:\s+[a-z]+\s+(?:can|may|must|should|shall|will)(?:\s+[a-z]+)?)?"
        r"|(?:not|never|cannot|\w+n['’]t)(?:\s+(?!(?:for|on|with|if|when|until|all|every|everyone|and|but|or)" + _NO + r")[a-z]+){0,3}?)\s+")
_MORE_THAN = r"(?:(?:" + _MORE + r"|later)\s+than|exceed\w*|reach|over|above|beyond|past)"
_NOT_FEW = r"(?=[lfsyub])" + "".join(r"(?<!%s )" % (n + v) for n in ("no", "not", "never", "cannot", "n't", "n’t") for v in ("", " be", " have", " contain", " use", " take", " send", " order", " last", " go", " fall", " drop", " any"))
_IS = r"(?:(?:\s+[a-z]+){0,3}|(?:\s+[a-z]+){1,7}?\s+(?:is|are|of|at)|\s*:)"  # the upper limit for adults is
_AGE = r"(?:\s+(?:the\s+)?(?:ages?(?:\s+of)?|an?|version))?\s+"
_OWN = r"(?:[\s-]+(?!(?:and|or|but|to|with|then)" + _NO + r")[a-z]+){0,3}?"  # stops before the next number's words
_NOT_NEXT = r"(?!\s+(?:of\s+|is\s+)?" + _CUR + r"\d)"
_MOVE = (r"(?:increas|decreas|reduc|rais|lower|rise|rose|grow|grew|fall|fell|drop|cut|climb|declin|jump|expand"
         r"|shrink|shr[au]nk|gain|went|go(?:es)?" + _NO + r"|slip|soar|surg|plung|tumbl)\w*(?:\s+\w+){0,4}?\s+")
_NO_MOVE = "".join(r"(?<!%s\s)" % w for w in "go goes going went gone rise rises rose climb climbs climbed".split())  # went up to 60
_PER = r"(?:\s+(?:per|for\s+(?:each|every))\s+(?!cent" + _NO + r"|" + _TIME + r"))"

# "must not exceed 5" binds the number, not the reader: "must have at most 5"
_OVER = r"\s+(?:exceed|surpass|(?:be|have|contain|go|last|take)\s+(?:" + _MORE + r"|" + _FEWER + r"|later|earlier|beyond|past)" + _NO + r")"

_PERCENT = {
    "point": (None, r"-?(?:percentage[\s-]+)?points?" + _NO + r"|pp" + _NO),
    "%": (r"%", r"(?:(?:[-–]|to|and|or)\s?\d[\d.,]*\s?)?(?:%|percent" + _NO + r"|pct" + _NO + r"|per\s+cent" + _NO + r")"),
}
TAGS = {
    "unit": {"mode": "swap", "poles": dict(_PERCENT, **{
        "dollar": (r"\$|usd", r"(?:dollars?|usd)" + _NO),
        "euro": (r"€|eur", r"€|(?:euros?|eur)" + _NO),
        "pound": (r"£|gbp", r"(?:pounds?|gbp|lbs?)" + _NO),  # money or weight: the axis "pound" tells
        "yen": (r"¥|jpy", r"¥|(?:yen|jpy)" + _NO),
        "km/h": (None, _unit(r"km/h|kmh|kph|kilomet(?:er|re)s?\s+(?:per|an)\s+hour")), "mph": (None, _unit(r"mph|miles?\s+(?:per|an)\s+hour")), "m/s": (None, _unit(r"m/s|met(?:er|re)s?\s+(?:per|a)\s+second")),
        "gram": (None, _unit(r"g|grams?")), "kilogram": (None, _unit(r"kg|kilos?|kilograms?")),
        "milligram": (None, _unit(r"mg|milligrams?")), "microgram": (None, _unit(r"mcg|µg|μg|micrograms?")),
        "ton": (None, _unit(r"tons?|tonnes?")), "ounce": (None, _unit(r"oz|ounces?")),
        "millilitre": (None, _unit(r"ml|millilit(?:er|re)s?")), "litre": (None, _unit(r"l|lit(?:er|re)s?")),
        "tablespoon": (None, _unit(r"tbsp|tablespoons?")), "teaspoon": (None, _unit(r"tsp|teaspoons?")),
        "gallon": (None, _unit(r"gal|gallons?")),
        "kilometre": (None, _unit(r"km|kilomet(?:er|re)s?")), "mile": (None, _unit(r"miles?|mi")),
        "millimetre": (None, _unit(r"mm|millimet(?:er|re)s?")), "centimetre": (None, _unit(r"cm|centimet(?:er|re)s?")),
        "metre": (None, _unit(r"m|met(?:er|re)s?")), "foot": (None, _unit(r"ft|foot|feet")),
        "inch": (None, _unit(r"inch|inches")), "yard": (None, _unit(r"yards?|yd")),
        "kilobyte": (None, _unit(r"kb|kilobytes?")), "megabyte": (None, _unit(r"mb|megabytes?")),
        "gigabyte": (None, _unit(r"gb|gigabytes?")), "terabyte": (None, _unit(r"tb|terabytes?")),
        "celsius": (None, r"(?:°\s?c|degrees?\s+c(?:elsius)?)" + _NO),
        "fahrenheit": (None, r"(?:°\s?f|degrees?\s+f(?:ahrenheit)?)" + _NO),
        "millisecond": (None, _unit(r"ms|msecs?|milliseconds?")), "second": (None, _unit(r"s|secs?|seconds?")),
        "minute": (None, _unit(r"mins?|minutes?")), "hour": (None, _unit(r"h|hrs?|hours?")),
        "day": (None, _unit(r"(?:business\s+|working\s+)?days?")), "week": (None, _unit(r"weeks?")),
        "month": (None, _unit(r"months?")), "year": (None, _unit(r"years?")),
        **{u: (None, _unit(u)) for u in ("hz", "khz", "mhz", "ghz", "mwh", "gw", "rpm")},
        "bar": (None, _unit(r"bars?")), "psi": (None, _unit(r"psi")),
        "kilowatt-hour": (None, _unit(r"kwh|kilowatt[\s-]?hours?")),
        "watt": (None, _unit(r"w|watts?")), "kilowatt": (None, _unit(r"kw|kilowatts?")), "megawatt": (None, _unit(r"mw|megawatts?")),
        "times": (None, r"times" + _NO + r"|x" + _NO), "units": (None, _unit(r"units?"))})},
    "pound": {"mode": "swap", "poles": {"money": (r"£|gbp", r"\s?gbp" + _NO), "weight": (None, _unit(r"lbs?"))}},
    "percent": {"mode": "change", "poles": _PERCENT},
    "scale": {"mode": "swap", "poles": {
        "thousand": (None, r"k" + _NO + r"|thousand" + _NO), "million": (None, r"mn?" + _NO + r"|million" + _NO),
        "billion": (None, r"bn?" + _NO + r"|billion" + _NO)}},
    "sign": {"mode": "change", "poles": {
        "minus": (r"(?:^|[\s(|])[-−–](?!\s)" + _CUR + r"|" + _S + r"(?:minus|negative)\s+" + _CUR, None)}},
    "clock half": {"mode": "swap", "poles": {
        "am": (None, r"(?:am|a\.m\.)(?!\w)|(?:o'clock\s+)?in\s+the\s+morning"),
        "pm": (None, r"(?:pm|p\.m\.)(?!\w)|(?:o'clock\s+)?in\s+the\s+(?:afternoon|evening)")}},
    "time limit": {"mode": "swap", "poles": {
        # first: "no later than 30 days after" and "not before May 5"
        "after": (_S + r"(?:from|since|after|starting|beginning|following|as\s+of|effective|no\s+(?:earlier|sooner)\s+than|" + _NOT + r"(?:before|until|(?:earlier|sooner)\s+than))" + _LEAD, _GAP + r"\s+(?:after|(?<!or )later(?!\s+than))" + _NO),
        "before": (_S + r"(?:before|until|till?|through|prior\s+to|ahead\s+of|not?\s+later\s+than)" + _LEAD,
                   _GAP + r"\s+(?:before|earlier|prior\s+to)" + _NO)}},
    "change": {"mode": "swap", "poles": {
        "by": (_S + _MOVE + r"by\s+(?:(?:about|around|nearly|almost|over|up\s+to|only|just|another)\s+)?" + _CUR, None),
        "to": (_S + _MOVE + r"to\s+(?:(?:about|around|nearly|almost|over|only|just)\s+)?" + _CUR, None)}},
    # "at most" first: "no more than 5" also holds "more than 5"
    "bound": {"mode": "change", "poles": {
        "at most": (_S + r"(?:at\s+(?:the\s+(?:very\s+)?)?most|" + _NO_MOVE + r"up\s+to|as\s+(?:many|much|long)\s+as|" + _NOT + _MORE_THAN +
                    r"|" + _NOT_FEW + _FEWER + r"\s+than|(?<!not )(?:under|below)|(?:limited|restricted|confined)\s+to|capped\s+at|(?<!lower )(?<!minimum )limit\s+of|(?:upper\s+limit|maximum|max\.?)" + _IS + r")"
                    + _AGE + _CUR + r"|(?<=[\w)% \t])(?:<=?|≤|=<)\s*" + _CUR,
                    _GAP + r"\s+(?:or|and)\s+(?:(?:less|fewer|under|below|younger|shorter|smaller|lower|earlier)" + _NO + r"|(?:an?|any)\s+(?:older|earlier|lower|smaller|shorter)" + _NO + r")"
                    r"|\s*(?:<=?|≤)(?=\s*[a-z])|" + _OWN + r"\s+(?:at\s+(?:the\s+)?most|(?:(?:at|as\s+a)\s+)?maximum|max|tops)" + _NO + _NOT_NEXT),
        "at least": (_S + r"(?:at\s+(?:the\s+(?:very\s+)?)?least|" + _NOT + _FEWER + r"\s+than|" + _MORE + r"\s+than|(?<!not )(?:over|above)|upwards\s+of|in\s+excess\s+of"
                     r"|exceed\w*|reached(?=\s+the\s+age)|(?:lower\s+limit|minimum|min\.?)" + _IS + r")" + _AGE + _CUR + r"|(?<=[\w)% \t])(?:>=?|≥)\s*" + _CUR,
                     r"\+|(?:\s*%)?" + _GAP + r"\s+(?:or|and)\s+(?:(?:an?|any)\s+)?(?:more|over|above|older|up|upwards?|higher|longer|later|newer|greater|larger|bigger|better)" + _NO +
                     r"|" + _OWN + r"\s+(?:at\s+(?:the\s+)?least|(?:(?:at|as\s+a)\s+)?minimum)" + _NO + _NOT_NEXT),
        "not equal": (r"!=|≠", None), "equal": (r"==", None),
        "about": (_S + r"(?:about|approximately|roughly|around|nearly|almost|close\s+to|some|an\s+estimated|approx\.?|more\s+or\s+less|give\s+or\s+take|in\s+the\s+(?:region|neighbou?rhood)\s+of|on\s+the\s+order\s+of|an\s+average\s+of)\s+" + _CUR + r"|[~≈]\s?" + _CUR,
                  _GAP + r",?\s+(?:or\s+so|or\s+thereabouts|give\s+or\s+take|more\s+or\s+less)" + _NO)},
        "also": _w(r"limits?|limited|capp?(?:ed|s)?|ceiling|floor|threshold|within|exceed\w*|(?:at\s+)?(?:least|most)|latest|(?:stop(?:s|ped)?|tops?\s+out)\s+at|minimum|maximum|max|min|upper|lower|"
                   + _MORE + r"|" + _FEWER + r"|newer|later|earlier|inside|average|region|estimated?")},
    "basis": {"mode": "swap", "poles": {
        "in total": (_S + r"total\s+of\s+" + _CUR, _GAP + r"\s+(?:in\s+total|altogether)" + _NO),
        "each": (None, r"(?:[\s-]+(?!(?:per|for)\b)[a-z]+){0,3}?(?:\s+(?:each(?!\s+" + _TIME + r")|apiece)" + _NO + r"|" + _PER + r")")}},
    "per": {"mode": "swap", "poles": {
        "per": (None, r"(?:[\s-]+(?!(?:per|for|each|every)\b)[a-z]+){0,3}?" + _PER + r"([a-z]+)")}},
    "share": {"mode": "drop", "poles": {
        "each": (_S + r"each\s+(?:of\s+)?(?:the\s+)?",
                 r"(?:[\s-]+(?!(?:per|for)\b)[a-z]+){0,3}?(?:\s+(?:each(?!\s+" + _TIME + r")|apiece)" + _NO + r"|" + _PER + r")")},
        "also": _w(r"each|every|per|apiece|one|single|individual\w*")},
}

_BARE = r"(?<!not )(?<!n't )(?<!n’t )(?<!never )"
_THAN_NUMBER = r"(?!\s+than\s+" + _CUR + r"\d)(?!\s+" + _CUR + r"\d)"
_CONDITION = r"if|once|when|whenever|where|unless|until|while|with|without|otherwise|only|depending|depends?|should|in\s+case|as\s+long\s+as|provided|providing|event|assuming|whose|conditions?|conditional|must|requires?|except"


def _period(noun, adverb):
    return r"(?:(?<!half )(?:an?|per|each|every)\s+" + noun + r"|" + adverb + r")"


GROUPS = {
    "obligation": {"mode": "swap", "poles": {
        "not required": _w(r"(?:do|does|did)(?:\s+not|n['’]t)\s+(?:have|need)\s+to|need\s+not|needn['’]t|(?:not|never)\s+(?:required|obliged|obligated|mandatory|compulsory|necessary)"
                           r"|no\s+(?:need|obligation|requirement)\s+to|optional|voluntary"),
        "banned": _w(r"(?:(?:must|shall|may)\s+not|mustn['’]t|cannot|can['’]t|can\s+not)(?!" + _OVER + r")|not\s+(?:be\s+)?(?:allowed|permitted)|prohibited|forbidden|banned"),
        "allowed": _BARE + _w(r"(?:allowed|permitted|welcome|free|entitled|encouraged)\s+to|recommend(?:s|ed)?|accepts?"),
        "required": _BARE + _w(r"must(?!\s+not)|(?:have|has|had|needs?|needed)\s+to|(?<!not )(?:requires?|required|mandatory|compulsory|obliged|obligated)|(?:supposed|expected)\s+to")}},
    "condition": {"mode": "drop", "poles": {
        "even if": _w(r"even\s+if"), "unless": _w(r"unless|except\s+(?:if|when)"),
        "if": r"(?<!\bor )(?<!even )(?<!except )(?<!as )(?<!what )(?<!appreciated )(?<!grateful )" +
              _w(r"if(?!\s+(?:any|only|and\s+only|not|possible|necessary|needed|you(?:\s+would|['’]d)?\s+(?:want|wish|like|need|prefer|have\s+any))" + _NO + r")|provided\s+(?:that\s+)?(?=\w+\s)(?!by|with|to|in|for)|providing\s+that|(?<!twice )(?<!times )(?<!half )as\s+long\s+as|on\s+(?:the\s+)?condition\s+that"
                 r"|whether(?![^.;]{1,60}\sor\s)")},  # "see whether" is "see if"
        "also": _w(_CONDITION), "clause": "after"},
    "unless": {"mode": "swap", "poles": {"unless": _w(r"unless|except\s+(?:if|when)"), "if": _w(r"(?<!only )(?<!even )(?<!except )(?:if|when|whenever|while)")}},
    "exception": {"mode": "drop", "poles": {
        "except": _w(r"except(?:\s+for)?|exclud(?:ing|e[sd]?)|apart\s+from|other\s+than|aside\s+from|exclusive\s+of|with\s+the\s+exception|(?:every(?:one|body|thing)|anyone|all|nobody|nothing|none)\s+but")},
        "also": _w(r"includ\w*|such\s+as|along\s+with|but|only|besides|without|outside|unless|not|exceptions?|closed|before|plus|extra|net|save|bar|added|minus|the\s+rest|other")},
    "scope": {"mode": "swap", "poles": {
        "except": _w(r"except(?:\s+for)?|exclud(?:ing|e[sd]?)|apart\s+from|other\s+than|aside\s+from|exclusive\s+of|with\s+the\s+exception\s+of"),
        "including": _w(r"including|includes?|included|inclusive\s+of|such\s+as|along\s+with")}},
    "restrictor": {"mode": "change", "poles": {
        "only": r"(?<!not )(?<!n't )(?<!n’t )(?<!the )(?<!if )(?<!read-)" + _w(r"only(?!\s+(?:a\s+(?:few|little|handful)|to\s+(?:be|find|discover|see|learn|realize|realise|have|lose|fail|return|get|hear|watch)|as|about|around)" + _NO + r")") +
                r"|" + _w(r"solely|exclusively|strictly\s+(?:for|to)|no(?:thing|\s*one|body|where)\s+(?:but|except|other\s+than)")},
        "also": _w(r"only|just|merely|mere|alone|limit(?:s|ed)?|restrict(?:s|ed)?|confined|reserved|at\s+(?:most|least)|must|unless|until|never|not?\s+\w+\s+(?:than|except)|other\s+than|sole|except|purely|strictly|exclusive"
                     r"|provided|as\s+long\s+as|on\s+(?:the\s+)?condition|requires?|required|once|need(?:s|ed)?(?=\s+to)|have\s+to|wait|before|(?:rest|others?)\s+(?:is|are)|single")},
    "direction": {"mode": "swap", "poles": {
        "up": r"[↑▲]|" + _w(r"(?:increas|expand|improv|strengthen)\w*|gain(?:s|ed|ing)?|climb(?:s|ed|ing)?|rais(?:e|es|ed|ing)|rise|rises|rising|risen|rose|grow|grows|growing|grown|grew|growth"
                             r"|(?:go|goes|going|went|gone)\s+up|(?:more\s+expensive|more(?!\s+affordable)|higher|larger|bigger|greater|longer|better|stronger|heavier|pricier|dearer|taller|deeper|wider|older|thicker|hotter|warmer)" + _THAN_NUMBER + r"|above" + _THAN_NUMBER),
        "down": r"[↓▼]|" + _w(r"(?:decreas|reduc|declin|worsen|weaken)\w*|(?:lower(?!\s+(?:limit|bound))|cut|drop|lose)(?:s|ed|ing|ped|ping|ting)?|lost|losing|shrink|shrinks|shrank|shrunk|falls?|falling|fallen|fell"
                              r"|(?:go|goes|going|went|gone)\s+down|(?:more\s+affordable|less|fewer|smaller|shorter|worse|weaker|lighter|cheaper|shallower|narrower|younger|thinner|colder|cooler)" + _THAN_NUMBER + r"|below" + _THAN_NUMBER)}},
    "speed": {"mode": "swap", "poles": {"faster": _w(r"faster|quicker"), "slower": _w(r"slower")}},
    "order": {"mode": "swap", "poles": {
        "before": r"(?<!one )(?<!ones )" + _w(r"before(?!\s*(?:[.,;:!?]|$))|prior\s+to|ahead\s+of"), "after": _w(r"after|following|once|as\s+soon\s+as|(?:not|cannot|never|\w+n['’]t)(?:\s+(?!(?:and|but|or)\s)[a-z]+){0,7}?\s+before")}},
    "day limit": {"mode": "swap", "poles": {
        "until": _w(r"(?:until|till|by|before|through|no\s+later\s+than|" + _NOT + r"after)\s+(?:the\s+end\s+of\s+)?(?:next\s+|this\s+)?" + _DAY),
        "from": _w(r"(?:from|since|after|starting|beginning|as\s+of|effective|no\s+(?:earlier|sooner)\s+than|" + _NOT + r"(?:before|until))\s+(?:on\s+)?(?:next\s+|this\s+|last\s+)?" + _DAY)}},
    "relative day": {"mode": "swap", "poles": {
        "past": _w(r"yesterday|(?:last|past|previous)\s+(week|month|year|quarter|night|weekend)"),
        "present": _w(r"today|this\s+(week|month|year|quarter|weekend)"),
        "future": _w(r"tomorrow|next\s+(week|month|year|quarter|weekend)")}},
    "part of day": {"mode": "swap", "poles": {
        "morning": _w(r"mornings?"), "afternoon": _w(r"afternoons?"), "evening": _w(r"evenings?|tonight"), "night": _w(r"nights?")}},
    "part of week": {"mode": "swap", "poles": {"weekday": _w(r"weekdays?|workdays?"), "weekend": _w(r"weekends?")}},
    "period": {"mode": "swap", "poles": {
        "minute": _w(_period(r"minute", r"minutely")), "hour": _w(_period(r"hour", r"hourly")),
        "day": _w(_period(r"day", r"daily")), "week": _w(_period(r"week", r"weekly")),
        "month": _w(_period(r"month", r"monthly")), "quarter": _w(_period(r"quarter", r"quarterly")),
        "year": _w(_period(r"year", r"yearly|annual|annually"))}},
    "frequency": {"mode": "swap", "poles": {
        "always": _w(r"always|constantly|every\s+time"), "usually": _w(r"usually|generally|typically|normally|mostly|most\s+of\s+the\s+time"),
        "often": _w(r"often|frequently|regularly"), "sometimes": _w(r"sometimes|occasionally|at\s+times|now\s+and\s+then")}},
    "quantity": {"mode": "swap", "poles": {
        "all": r"(?<!not )(?<!above )(?<!after )(?<!at )" + _w(r"all(?!\s+(?:right|in\s+all|the\s+(?:more|way|time))" + _NO + r"|-)|each|every(?!\s+(?:other|time|day|week|month|year|hour|minute|\d)" + _NO + r")|everyone|everybody|both"),
        "most": r"(?<!at )" + _w(r"most(?=\s+(?:of(?!\s+all)|[a-z]{2,}s)" + _NO + r")|(?:the|a|vast)\s+majority|the\s+(?:bulk|better\s+part)\s+of|more\s+than\s+half\s+(?:of|the)"),
        "many": _w(r"many(?!\s+(?:more|times))|numerous|lots\s+of|a\s+lot\s+of|plenty\s+of|quite\s+a\s+few|a\s+(?:large|great)\s+number\s+of|a\s+(?:great|good)\s+many"),
        "some": r"(?<!only )(?<!just )(?<!quite )" + _w(r"some(?!\s+\d)|several|a\s+few|a\s+little|certain|various|a\s+(?:couple\s+of|handful\s+of|number\s+of)"),
        "few": r"(?<!a )(?<!an )(?<!the )" + _w(r"few|little") + r"|" + _w(r"minority|hardly\s+any|a\s+small\s+number\s+of|(?:only|just)\s+a\s+(?:few|little|handful)"),
        "one": _w(r"one\s+of")}},
    "degree": {"mode": "swap", "poles": {
        "partly": _w(r"slightly|partly|partially|somewhat|a\s+bit"), "barely": _w(r"barely|hardly|scarcely"),
        "almost": _w(r"(?:almost|nearly|virtually)(?!\s+" + _CUR + r"\d)"),
        "fully": _w(r"fully|completely|entirely|totally|wholly")}},
    "source": {"mode": "drop", "poles": {
        "source": _w(r"allegedly|reportedly|supposedly|apparently|(?<!may )(?<!might )(?<!could )possibly|according\s+to(?!\s+(?:\w+\s+)?(?:experts|studies|research|sources|reports|analysts|critics|observers)" + _NO + r")|(?:appears?|seems?|tends?)\s+to(?!\s+be" + _NO + r")"
                     r"|(?:officials|witnesses|prosecutors|police|company|union|government|ministry|firm|group|agency|vendor|maker|seller|manufacturer)\s+(?:says?|said|claims?|claimed|argues?|argued)(?!\s+(?:no|yes|goodbye|hello|so)" + _NO + r")")},
        "also": _w(r"says?|said|saying|states?|stated|claim\w*|report\w*|believ\w*|argu\w*|told|tells?|alleg\w*|accus\w*|per|may|might|could|can|perhaps|maybe|probably|likely|often|usually|sometimes|apparent|seem\w*|appear\w*|tend\w*|suggest\w*|think\w*|thought|view|critici\w*|call\w*|describ\w*|note[sd]?|found|finds?|consider\w*|announc\w*|confirm\w*|insist\w*|maintain\w*")},
    "probability": {"mode": "swap", "poles": {
        "strong": _w(r"probably|(?<!un)likely|in\s+all\s+likelihood"),
        "weak": _w(r"perhaps|maybe|possibly|might|may(?=\s+(?!\d)[a-z]+)|could")}},
    "plan": {"mode": "drop", "poles": {
        "plan": _w(r"(?:plan(?:s|ned|ning)?|aim(?:s|ed|ing)?|intend(?:s|ed|ing)?|hop(?:e|es|ed|ing)|attempt(?:s|ed)|tr(?:ies|ied)|(?:is|was|were|are)\s+about)\s+to") + r"(?![^.;]{0,80}?\bbut\s+(?:\w+\s+)?(?:could|did|was|were)(?:\s+not|n['’]t)|[^.;]{0,80}?\bbut\s+(?:\w+\s+)?failed)"},
        "also": _w(r"will|won['’]t|shall|going\s+to|plan\w*|aim\w*|goals?|intend\w*|intention|hop\w+|want\w*|would|set\s+to|about\s+to|attempt\w*|try|trying|tried|tries|to|should|expect\w*|could\w*|if|when")},
    "prefix": {"mode": "stem", "poles": {
        "un-": _S + r"(?:un|in|im(?=[bmp])|il(?=l)|ir(?=r)|dis|non-?)"
               r"(?!(?:less|valuable|flammable|habitable|form\w*|press\w*|port\w*|vest\w*|tent\w*|count\w*|charg\w*|cover\w*|side|stall\w*|stance|stead|deed|come|play\w*|place\w*|pos\w+|pact\w*"
               r"|tribut\w*|appoint\w*|creas\w*|format\w*|patient|able|likely|possible|probable|capable|willing|necessary|mission|part\w*|put\w*|take|formal|sight\w*|land|line|door|different|cussed|solve\w*|pens\w+)" + _NO + r")([a-z]{4,})" + _NO,
        "plain": _S + r"(?!un|dis|il|ir)([a-z]{4,})" + _NO}},
    "implicit negation": {"mode": "drop", "poles": {
        "negative": _w(r"(?:fail(?:s|ed)?|refus(?:e|es|ed))\s+to|den(?:y|ies|ied)|prevent(?:s|ed|ing)?|avoid(?:s|ed|ing)?|lack(?:s|ed|ing)?")},
        "also": _w(r"not?|n't|cannot|never|without|nor|none|neither|nothing|stop\w*|block\w*|keep\w*|kept|unable|fail\w*|refus\w*|den(?:y|ies|ied|ial)|avoid\w*|prevent\w*|lack\w*|miss\w*|unsuccessful\w*|reject\w*|protect\w*|instead|stay\s+away|rather|against|free|too|less|save[sd]?|except|fix\w*|eliminat\w*|remov\w*|no\s+longer|false|untrue|disput\w*")
                + r"|n['’]t" + _NO},
    "and/or": {"mode": "stem", "poles": {
        "or": _S + r"or\s+(?:(?:an?|the|by|with|in|for|on|to)\s+)?(?!(?:more|less|fewer|over|so|older|higher|longer|later|under|below|above|else|not|up|younger)" + _NO + r")(\w+)",
        "and": _S + r"and\s+(?:(?:an?|the|by|with|in|for|on|to)\s+)?(?!(?:more|less|fewer|over|so|older|higher|longer|later|under|below|above|not|up|younger)" + _NO + r")(\w+)"}},
    "replacement": {"mode": "swap", "poles": {
        "instead of": _w(r"instead\s+of|rather\s+than|in\s+place\s+of"),
        "in addition to": _w(r"in\s+addition\s+to|as\s+well\s+as|along\s+with|besides|on\s+top\s+of|together\s+with")}},
    "cause": {"mode": "swap", "poles": {
        "cause": _w(r"because|due\s+to|since(?=\s+(?!(?:\d|last|then|" + _DAY + r"))[a-z])|so(?!\s+(?:that|far|much|many|long|on|called|as)" + _NO + r")(?=\s+(?:the|a|an|it|he|she|they|we|you|i|this|that|there|[a-z]+s?\s+(?:is|are|was|were|has|have|stayed|fell|rose))" + _NO + r")|therefore|thanks\s+to|as\s+a\s+result|owing\s+to"),
        "contrast": _w(r"although|though|despite|in\s+spite\s+of|but|however|yet(?!\s*[.,;]|$)|regardless\s+of|even\s+though")}},
    "duration": {"mode": "swap", "poles": {
        "temporary": _w(r"temporar(?:y|ily)|for\s+now|for\s+the\s+time\s+being"),
        "permanent": _w(r"permanent(?:ly)?|for\s+good|indefinitely|forever")}},
    "task box": {"mode": "swap", "poles": {"[x]": r"^\s*[-*+]\s+\[x\]", "[ ]": r"^\s*[-*+]\s+\[ \]"}},
    "mark": {"mode": "swap", "poles": {"✅": r"[✅✔✓☑]", "❌": r"[❌✖✗✘]"}},
    "arrow": {"mode": "swap", "poles": {"→": r"→|(?<!<)-->?|=>", "←": r"←|<--?(?!>)"}},
    "strikethrough": {"mode": "drop", "poles": {"~~": r"~~[^~\n]+~~"}},
    "magnitude": {"mode": "swap", "poles": {
        "dozens": _w(r"dozens"), "hundreds": _w(r"hundreds"), "thousands": _w(r"thousands"),
        "millions": _w(r"millions"), "billions": _w(r"billions")}},
    "count word": {"mode": "swap", "poles": {
        "once": _w(r"once(?=\s+(?:an?|per|every|each|daily|weekly|monthly|yearly)" + _NO + r")"),
        "twice": _w(r"twice|doubl(?:e|es|ed|ing)|twofold|two\s+times"), "three times": _w(r"thrice|tripl(?:e|es|ed|ing)|threefold|three\s+times"),
        "four times": _w(r"quadrupl\w+|fourfold|four\s+times"), "half": _w(r"halv(?:e|es|ed|ing)|(?:cut|in|by)\s+half|half\s+(?:as|the|its)"),
        "fraction": _w(r"(?:a|one|two|three)[\s-]+(third|quarter|fifth|sixth|eighth|tenth)s?") + r"(?=\s+of" + _NO + r")"}},
}

_CAP_DAY = r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day"
_CAP_MONTH = (r"(?:January|February|March|April|May|June|July|August|September|October|November|December"
              r"|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)")
SPEC = {
    "tags": TAGS,
    "groups": GROUPS,
    "anchors": r"\d{4}-\d{2}-\d{2}|" + _S + _CAP_MONTH + r"\.?\s+\d{1,2}(?!\d)(?:,\s+\d{4})?|" + _S + r"\d{1,2}\s+" + _CAP_MONTH + r"(?:\s+\d{4})?" + _NO +
               r"|" + _S + _CAP_MONTH + r"\s+\d{4}|" + _S + _CAP_DAY + _NO + r"|" + _S + r"(?!(?:USD|EUR|GBP|JPY|US)" + _NO + r")[A-Z][^\W\d_]+",
    "suffix": {"'s": r"['’]s?" + _NO},
    "joiner": r"(?:,\s*)?(?:and|or|nor|plus|[&/+])(?:\s+the)?",
}
# axes that say how a sentence binds the reader: the modality counts of SD-08 may report the same edit
MODAL = frozenset(("obligation", "probability", "source", "plan"))
# axes that turn round together with the two things they relate: "A is cheaper than B" = "B is dearer than A"
RELATION = frozenset(("direction", "speed", "order"))
# axes that belong to a number when the sentence has one
PER = frozenset(("period", "magnitude", "count word"))
