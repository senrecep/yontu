"""Rule runner: masking, rule execution, level resolution, dedup, disables."""
import bisect
import math
import re

from . import textutil as tu
from . import profiller
from . import ozel as bi

LEVELS = {"info": 1, "warning": 2, "error": 3}
LEVEL_NAMES = {1: "info", 2: "warning", 3: "error"}
EVIDENCE_CAP = {"hipotez": 1, "hakem": 2, "veri": 2, "kaynak": 3}
LAYERS = ("tdk", "ai-iz", "stil", "yogunluk")

_rules_cache = None
_whitelist_cache = None


_names_alt = None


def _pattern(p):
    """tu.expand plus %N, the proper names of data/ozel_adlar.json (places, people, nations)."""
    global _names_alt
    if "%N" in p:
        if _names_alt is None:
            data = profiller.load_json("ozel_adlar.json")
            names = sorted(set(data["yer"]) | set(data["kisi"]) | set(data["millet"]), key=lambda x: (-len(x), x))
            _names_alt = "(?:" + "|".join(re.escape(n) for n in names) + ")"
        p = p.replace("%N", _names_alt)
    return tu.expand(p)


_ONE_WORD = re.compile("[" + tu.LOWER + "]+$")
_WORD_RUN = re.compile("[" + tu.LETTERS + "0-9]+")
_LOWER_RUN = re.compile("[" + tu.LOWER + "]*$")


class _Hit(object):
    """A map match found by lookup, shaped like a regex match: group 1 the key, 2 the suffix."""
    def __init__(self, src, start, key_end, end):
        self.string, self._spans = src, ((start, end), (start, key_end), (key_end, end))
        self.re = _HIT_RE

    def span(self, g=0):
        return self._spans[g]

    def start(self, g=0):
        return self._spans[g][0]

    def end(self, g=0):
        return self._spans[g][1]

    def group(self, g=0):
        a, b = self._spans[g]
        return self.string[a:b]


_HIT_RE = re.compile("()()")


def _lookup_hits(rule, src):
    """Same matches as %B(key)([%L]*)%E with the longest key first, or %B(key)()%E."""
    keys, longest, suffix = rule.lookup
    for m in _WORD_RUN.finditer(src):
        s, e = m.span()
        word = m.group()
        for n in range(min(len(word), longest), 0, -1):
            if word[:n] in keys and (n == len(word) or (suffix and _LOWER_RUN.match(word, n))):
                yield _Hit(src, s, s + n, e)
                break


def _trie(words):
    """One regex for many words, shared prefixes factored out (thousands of dictionary pairs
    stay fast). Longer words win, as with an alternation sorted by length."""
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node[""] = {}

    def build(node):
        alts = [re.escape(ch) + build(sub) for ch, sub in sorted(node.items()) if ch]
        if not alts:
            return ""
        body = alts[0] if len(alts) == 1 else "(?:" + "|".join(alts) + ")"
        return "(?:" + body + ")?" if "" in node else body
    return build(root)


class Rule(object):
    def __init__(self, d):
        self.d = d
        self.id = d["id"]
        self.layer = d["layer"]
        self.kind = d.get("kind", "regex")
        self.level = d.get("level", "info")
        self.evidence = d.get("evidence", "hakem")
        self.prec = d.get("prec", 0 if self.layer == "tdk" else 1)
        self.case = d.get("case", "lower")
        self.default_on = d.get("default", "on") == "on"
        self.scope = d.get("scope", "span" if self.kind in ("regex", "map") else "doc")
        self.regex = None
        self.lookup = None
        if self.kind == "map" and self.case == "lower" and all(_ONE_WORD.match(w) for w in d["map"]):
            # one-word keys: look each word up instead of compiling a regex (fast to load)
            self.lookup = (frozenset(d["map"]), max(len(w) for w in d["map"]), bool(d.get("suffix")))
            self.regex = _WORD_RUN
        elif self.kind == "map":
            alt = _trie(d["map"])
            tail = "([%L]*)" if d.get("suffix") else "()"
            self.regex = re.compile(tu.expand("%B(" + alt + ")" + tail + "%E"), re.M)
        elif "pattern" in d:
            self.regex = re.compile(_pattern(d["pattern"]), re.M)
        self.excl = re.compile(_pattern(d["exclude"]), re.M) if d.get("exclude") else None
        self.reg_excl = dict((k, re.compile(_pattern(v), re.M))
                             for k, v in (d.get("register_exclude") or {}).items())
        self.sent_pattern = None
        if d.get("sentence_pattern"):
            self.sent_pattern = re.compile(tu.expand(d["sentence_pattern"]))

    def get(self, key, default=None):
        return self.d.get(key, default)


def all_rules():
    global _rules_cache
    if _rules_cache is None:
        rules = []
        for name in ("rules_tdk.json", "rules_ai.json", "lexicon.json"):
            for d in profiller.load_json(name)["rules"]:
                rules.append(Rule(d))
        _rules_cache = rules
    return _rules_cache


def whitelist():
    """Compiled whitelist patterns by register ("*" applies everywhere)."""
    global _whitelist_cache
    if _whitelist_cache is None:
        raw = profiller.load_json("lexicon.json").get("whitelist", {})
        _whitelist_cache = {k: [re.compile(tu.expand(p), re.M) for p in v] for k, v in raw.items()}
    return _whitelist_cache


def rule_by_id(rid):
    for r in all_rules():
        if r.id == rid:
            return r
    return None


def rule_data(rid):
    """Rule definition by id, case-insensitive. None when unknown. A long map (the
    dictionary rules) is cut to its size and its first pairs, so explain stays small."""
    key = (rid or "").strip().lower()
    for r in all_rules():
        if r.id.lower() == key:
            m = r.d.get("map")
            if m and len(m) > 50:
                d = dict(r.d, map=dict(list(m.items())[:10]))
                d["map_size"] = len(m)
                return d
            return r.d
    return None


def check_config(cfg):
    """Raise ValueError for unknown rule ids, tags, families, layers or levels in a config."""
    rules = all_rules()
    ids = set(r.id for r in rules)
    tags = set(t for r in rules for t in (r.get("tags") or []))
    keys = ids | set("family:" + str(r.get("family")) for r in rules) | set("layer:" + l for l in LAYERS)
    enable = cfg.get("enable") or []
    if not isinstance(enable, list) or not all(isinstance(x, str) for x in enable):
        raise ValueError("ayar dosyasında \"enable\" bir metin listesi olmalı")
    bad = [x for x in enable if x not in ids and x not in tags and x != "all"]
    table = cfg.get("rules") or {}
    if not isinstance(table, dict):
        raise ValueError("ayar dosyasında \"rules\" bir nesne olmalı")
    bad += [k for k in table if k not in keys]
    values = ("off", "on", "info", "warning", "error")
    bad += ["%s=%s" % (k, v) for k, v in table.items() if k in keys and v not in values]
    if bad:
        raise ValueError("bilinmeyen kural, etiket ya da düzey: %s" % ", ".join(bad))
    _check_terms(cfg)


def _check_terms(cfg):
    """Raise ValueError for a malformed glossary ("terimler"); lint() runs it too."""
    terms = cfg.get("terimler", [])
    if not isinstance(terms, list):
        raise ValueError("ayar dosyasında \"terimler\" bir liste olmalı")
    for i, t in enumerate(terms):
        if not (isinstance(t, dict) and isinstance(t.get("terim"), str) and t["terim"].strip()
                and isinstance(t.get("esdeger"), list) and t["esdeger"]
                and all(isinstance(x, str) and x.strip() for x in t["esdeger"])):
            raise ValueError("ayar dosyasında \"terimler\" %d. öge geçersiz: \"terim\" bir metin, "
                             "\"esdeger\" boş olmayan bir metin listesi olmalı" % (i + 1))


# --- level resolution --------------------------------------------------------

def _cap(rule):
    cap = EVIDENCE_CAP.get(rule.evidence, 2)
    if rule.layer != "tdk":
        cap = min(cap, 2)
    if rule.layer == "yogunluk":
        cap = 1
    return cap


def _override(value, rule, current, allow_off):
    """Apply one override value. Returns new level int, 0 for off, None to keep."""
    if value is None:
        return current
    if value == "off":
        return 0 if allow_off else current
    if value == "on":
        return current if current else LEVELS.get(rule.level, 1)
    return LEVELS.get(value, current)


def _lookup(table, rule):
    if not table:
        return None
    for key in (rule.id, "family:" + str(rule.get("family")), "layer:" + rule.layer):
        if key in table:
            return table[key]
    return None


def _enabled(rule, config):
    keys = set((config or {}).get("enable") or [])
    if not keys:
        return False
    tags = set(rule.get("tags") or [])
    return "all" in keys or rule.id in keys or bool(tags & keys)


def resolve_level(rule, reg, tur, config):
    """Return level int (0 = off). Order: default, register, tur, config, cap."""
    on = rule.default_on or _enabled(rule, config)
    level = LEVELS.get(rule.level, 1) if on else 0
    regs = profiller.registers()
    rdata = regs.get(reg, {})
    tdata = profiller.profiles().get(tur, {}) if tur else {}
    allowed = rule.get("registers")
    if allowed and reg not in allowed:
        level = 0
    if reg in rule.get("registers_off", []):
        level = 0
    turs = rule.get("turs")
    if turs and tur not in turs:
        level = 0
    if turs and tur in turs and rule.get("default") == "tur":
        level = LEVELS.get(rule.level, 1)
    tdk = rule.layer == "tdk"
    if not tdk and rule.layer in rdata.get("layers_off", []):
        level = 0
    level = _override(_lookup(rdata.get("rules"), rule), rule, level, not tdk)
    level = _override(_lookup(tdata.get("rules"), rule), rule, level, not tdk)
    level = _override(_lookup((config or {}).get("rules"), rule), rule, level, True)
    if level and rdata.get("ai_info") and rule.layer in ("ai-iz", "stil"):
        level = 1
    if level:
        level = min(level, _cap(rule))
    return level


# --- running -----------------------------------------------------------------

class Context(object):
    def __init__(self, text, register, tur, config):
        self.raw = tu.nfc(text)
        self.mask = tu.build_mask(self.raw)
        self.text = tu.apply_mask(self.raw, self.mask)
        self.low = tu.tr_lower(self.text)
        assert len(self.low) == len(self.text)
        self.noquote = tu.quote_blank(self.text)
        self.noquote_low = tu.tr_lower(self.noquote)
        self.register = register
        self.tur = tur
        self.config = config or {}
        self.sentences = tu.split_sentences(self.text)
        self.paragraphs = tu.split_paragraphs(self.text)
        self.words = tu.words(self.text)
        self.nwords = len(self.words)
        reg = profiller.registers().get(register, {})
        self.reg = reg
        self.prof = profiller.profiles().get(tur, {}) if tur else {}
        self.mult = reg.get("multiplier", 1.0)
        self.absolute_only = reg.get("absolute_only", False)

    def masked_near(self, start, end):
        lo = max(start - 1, 0)
        hi = min(end + 1, len(self.mask))
        return any(self.mask[lo:hi])

    def need(self, rule):
        per300 = rule.get("per300")
        minimum = rule.get("min", 2)
        short = self.reg.get("short_gate", False)
        if per300 is None or self.absolute_only or (short and self.nwords < 50):
            return minimum
        mult = self.mult if rule.get("scaled") else 1.0
        fam = rule.get("family")
        if fam and isinstance(self.reg.get("family_mult"), dict):
            mult = self.reg["family_mult"].get(fam, mult)
        need = max(minimum, int(math.ceil(per300 * mult * max(self.nwords, 1) / 300.0)))
        if short and self.nwords < 150:
            need = max(2, need)
        return need


def _source_text(ctx, rule):
    # a phrase inside a quotation is someone's own words: only spelling (tdk) is checked there;
    # count and density rules still read the whole text
    if rule.get("skip_quotes") or (rule.layer != "tdk" and rule.kind in ("regex", "map")):
        return ctx.noquote if rule.case == "exact" else ctx.noquote_low
    return ctx.text if rule.case == "exact" else ctx.low


def _render(template, m, raw=None):
    """Fill $n from the match. With raw, groups are cut from the original text so a
    rule run on lowered text keeps the writer's capitals (Güzelmi -> Güzel mi)."""
    if template is None:
        return None
    if raw is None:
        try:
            return m.expand(template.replace("$", "\\"))
        except (re.error, IndexError):
            return template

    def group(x):
        g = int(x.group(1))
        if g > (m.re.groups or 0) or m.start(g) < 0:
            return ""
        return raw[m.start(g):m.end(g)]
    return re.sub(r"\$(\d)", group, template)


def _keep_case(orig, repl):
    if repl and orig and tu.is_upper_initial(orig) and not tu.is_upper_initial(repl):
        if orig.isupper() and len(orig) > 1:
            return tu.tr_upper(repl)
        return tu.tr_capitalize(repl)
    return repl


def _make(rule, ctx, start, end, **kw):
    f = {
        "id": rule.id, "layer": rule.layer, "start": start, "end": end,
        "match": ctx.raw[start:end], "message": rule.get("message", ""),
        "suggestion": rule.get("suggestion"), "fix": None,
        "evidence": rule.evidence, "source": rule.get("source"),
        "family": rule.get("family"), "prec": rule.prec, "scope": rule.scope,
    }
    f.update(kw)
    return f


def _run_regex(rule, ctx):
    out = []
    src = _source_text(ctx, rule)
    grp = rule.get("group", 0)
    # last_paragraph: no blank line after the match but trailing ones; a lookahead to the end
    # of the text cost the square of a paragraph full of matches
    last = src.rfind("\n\n", 0, len(src.rstrip())) if rule.get("last_paragraph") else -1
    for m in (_lookup_hits(rule, src) if rule.lookup else rule.regex.finditer(src)):
        start, end = m.span(grp)
        if start == end or ctx.masked_near(start, end) or end <= last:
            continue
        ws = max(0, start - 80)
        if any(any(a < end and start < b for a, b in
                   (x.span() for x in ex.finditer(src, ws, min(len(src), end + 160))))
               for ex in (rule.excl, rule.reg_excl.get(ctx.register)) if ex is not None):
            continue  # register_exclude: an exclude that holds only in that register
        if (ctx.register in (rule.get("para_start_registers") or ())
                and start > 0 and src[start - 1] != "\n"):
            continue  # this register uses it mid-paragraph; only a line-opening one counts
        if rule.get("skip_sentence_initial") and bi._sentence_initial(ctx.text, start):
            continue  # capitalized at sentence start: may be a common noun (Banner'lar)
        if rule.get("skip_identifiers") and (
                (start and ctx.raw[start - 1] in "@#.-_/=")
                or re.match(r"[-.=_]\w", ctx.raw[end:end + 2])):
            continue  # @yaren, #tag, nikah.com, imkan-cli, imkan=1: a name, not a word
        if (rule.get("skip_capitalized") and ctx.raw[start:start + 1].isupper()
                and not bi._sentence_initial(ctx.text, start)):
            continue  # capitalized mid-sentence: a name (Kamil Başaran), not the dictionary word
        orig = ctx.raw[start:end]
        raw = ctx.raw if rule.case != "exact" else None
        sugg = _render(rule.get("suggestion"), m, raw) if rule.get("suggestion") else None
        fix = None
        tdk = rule.layer == "tdk"
        if tdk and rule.get("fix") is not None and rule.get("fixable", True):
            fix = _keep_case(orig, _render(rule.get("fix"), m, raw))
        if rule.get("transform") == "capitalize":
            sugg = tu.tr_capitalize(orig)
            if tdk and rule.get("fixable", True):
                fix = sugg
        if rule.kind == "map":
            key = m.group(1)
            right = rule.get("map")[key]
            suffix = m.group(2)
            repl = _keep_case(orig, right + suffix)
            sugg = repl
            if suffix and rule.get("fix_bare_only"):
                stem = _keep_case(orig, right)
                sugg = "%s (ekin uyumunu yeniden kurun)" % stem
            elif tdk and rule.get("fixable", True) and not (
                    rule.get("skip_capitalized") and orig[:1].isupper()):
                fix = repl  # a capital that survives the skip may still be a name: no fix
        f = _make(rule, ctx, start, end, suggestion=sugg, fix=fix)
        if rule.get("multiword_cap") and bi.multiword_term(ctx.text, start, end):
            # Pull Request'ler, GitHub Action'lar: a capitalized term, not a lone proper name
            f.update(level_cap=rule.get("multiword_cap"), suggestion=None, fix=None)
        out.append(f)
    return out


def _groups(ctx, per):
    if per == "paragraph":
        return ctx.paragraphs
    if per == "sentence":
        return ctx.sentences
    return [(0, len(ctx.text))]


def _excluded(rule, src, start, end, cache):
    """True when the rule's exclude pattern overlaps the match on its line: the exclude marks
    a construction that looks like the hit but is not one. cache keeps each line's exclude
    spans, so a long line with many matches is scanned once."""
    ls = src.rfind("\n", 0, start) + 1
    le = src.find("\n", end)
    le = len(src) if le < 0 else le
    if (ls, le) not in cache:
        spans = [x.span() for x in rule.excl.finditer(src, max(0, ls - 1), le)]
        cache[(ls, le)] = ([a for a, _ in spans], [b for _, b in spans])
    starts, ends = cache[(ls, le)]
    i = bisect.bisect_right(ends, start)  # the first span ending after start; spans do not overlap
    return i < len(starts) and starts[i] < end


_GENRES = ("mektup öykü roman şiir makale dilekçe readme e-posta eposta tutanak rapor "
           "haber deneme blog sohbet sözlü commit tez").split()

def _names_list(match):
    """True when most items of a listed series are text kinds (blog, sohbet ve e-posta):
    the text is talking about genres, not piling up qualities."""
    items = re.split(r"\s*,\s*|\s+ve\s+", tu.tr_lower(match))
    named = sum(1 for it in items if any(it == n or (len(n) >= 4 and it.startswith(n)
                                                     and len(it) - len(n) <= 4)
                                         for n in _GENRES))
    return named >= 2


def _run_count(rule, ctx):
    """count/density: aggregate matches, emit one finding at the first match."""
    out = []
    src = _source_text(ctx, rule)
    per = rule.get("per", "doc")
    if rule.kind == "density" and ctx.nwords < 1:
        return out
    cache = {}  # exclude spans per line, shared by the groups on it
    for gs, ge in _groups(ctx, per):
        hits = [m for m in rule.regex.finditer(src, gs, ge)
                if not ctx.masked_near(m.start(), m.end())]
        if rule.excl is not None:
            hits = [m for m in hits if not _excluded(rule, src, m.start(), m.end(), cache)]
        if rule.get("skip_names"):
            hits = [m for m in hits if not _names_list(m.group())]
        if rule.get("distinct"):
            seen, uniq = set(), []
            for m in hits:
                key = m.group(rule.get("distinct_group", 0))
                if key not in seen:
                    seen.add(key)
                    uniq.append(m)
            hits = uniq
        if rule.get("same"):
            byk = {}
            for m in hits:
                byk.setdefault(m.group(rule.get("same_group", 0)), []).append(m)
            hits = max(byk.values(), key=len) if byk else []
        need = ctx.need(rule) if rule.kind == "density" else rule.get("min", 2)
        if len(hits) >= need:
            m0 = hits[0]
            msg = rule.get("message", "")
            if need > 1:
                msg = "%s (%d kez, eşik %d)" % (msg, len(hits), need)
            elif len(hits) > 1:
                msg = "%s (%d kez)" % (msg, len(hits))  # one is enough: no threshold to show
            out.append(_make(rule, ctx, m0.start(), m0.end(), message=msg,
                             suggestion=rule.get("suggestion"), count=len(hits)))
    return out


def _sentence_text(ctx, span):
    s, e = span
    return ctx.text[s:e]


def _run_ratio(rule, ctx):
    sents = ctx.sentences
    if ctx.absolute_only:
        return []
    if len(sents) < rule.get("min_sentences", 5) or ctx.nwords < 50:
        return []
    pat = rule.sent_pattern
    thr = (rule.get("register_threshold") or {}).get(ctx.register, rule.get("threshold", 0.4))
    hits = []
    for s, e in sents:
        body = tu.tr_lower(ctx.text[s:e]).rstrip(" .!?…\"'”’)")
        if not tu.words(body):
            continue
        ok = bool(pat.search(body))
        if ok != bool(rule.get("invert")):
            hits.append((s, e))
    share = len(hits) / float(len(sents))
    if share >= thr and hits:
        s, e = hits[0]
        msg = "%s (%%%d cümle, eşik %%%d)" % (rule.get("message", ""), round(share * 100),
                                              round(thr * 100))
        return [_make(rule, ctx, s, min(e, s + 80), message=msg)]
    return []


def _run_rule(rule, ctx):
    if rule.kind in ("regex", "map"):
        return _run_regex(rule, ctx)
    if rule.kind in ("count", "density"):
        return _run_count(rule, ctx)
    if rule.kind == "ratio":
        return _run_ratio(rule, ctx)
    if rule.kind == "builtin":
        fn = getattr(bi, rule.get("builtin"))
        res = []
        for item in fn(rule, ctx):
            start, end = item.pop("start"), item.pop("end")
            res.append(_make(rule, ctx, start, end, **item))
        return res
    if rule.kind == "session":
        return []  # needs several replies: the stop hook computes it (hook.session_findings)
    raise ValueError("bilinmeyen kural türü: %s" % rule.kind)


_WIDE = 200  # a kept finding longer than this is checked against every other one


def _dedup(findings):
    span = [f for f in findings if f["scope"] == "span"]
    other = [f for f in findings if f["scope"] != "span"]
    span.sort(key=lambda f: (f["prec"], -(f["end"] - f["start"]), f["start"]))
    kept, starts, near, wide = [], [], [], []  # near: short kept findings sorted by start
    for f in span:
        # only kept findings that can overlap f: short ones starting within _WIDE before it
        lo, hi = bisect.bisect_left(starts, f["start"] - _WIDE), bisect.bisect_left(starts, f["end"])
        # a lower-level finding never hides a higher-level one, and a word-level note of
        # another layer never hides the longer pattern around it (DZ-02 zeka in AI-E6)
        if any(f["start"] < k["end"] and k["start"] < f["end"]
               and LEVELS.get(k.get("level"), 3) >= LEVELS.get(f.get("level"), 3)
               and not (k["layer"] != f["layer"] and f["start"] <= k["start"] and k["end"] <= f["end"]
                        and (f["start"], f["end"]) != (k["start"], k["end"]))
               for k in near[lo:hi] + wide):
            continue
        kept.append(f)
        if f["end"] - f["start"] > _WIDE:
            wide.append(f)
        else:
            i = bisect.bisect_right(starts, f["start"])
            starts.insert(i, f["start"])
            near.insert(i, f)
    return kept + other


def _whitelisted(findings, ctx):
    """Drop non-tdk span findings that fall inside a whitelisted phrase."""
    pats = list(whitelist().get("*", [])) + list(whitelist().get(ctx.register, []))
    if not pats:
        return findings
    spans = [m.span() for p in pats for m in p.finditer(ctx.low)]
    if not spans:
        return findings
    out = []
    for f in findings:
        if f["layer"] != "tdk" and f["scope"] == "span" and any(
                a <= f["start"] and f["end"] <= b for a, b in spans):
            continue
        out.append(f)
    return out


_DIRECTIVE = re.compile(r"<!--\s*yontu-(disable-next-line|disable|enable)\b([^>]*?)-->")


def _directives(raw):
    """Return (blocks, nextline) where blocks is a list of (start_line, end_line, ids).

    Directives shown inside fenced or inline code are examples, not directives.
    """
    idx = tu.LineIndex(raw)
    code = tu.code_spans(raw)
    blocks, nextline, open_ = [], {}, {}
    for m in _DIRECTIVE.finditer(raw):
        if any(a <= m.start() < b for a, b in code):
            continue
        kind = m.group(1)
        ids = frozenset(x for x in re.split(r"[\s,]+", m.group(2).strip()) if x) or frozenset(["*"])
        line, _ = idx.pos(m.start())
        if kind == "disable-next-line":
            nextline.setdefault(line + 1, set()).update(ids)
        elif kind == "disable":
            for i in ids:
                open_.setdefault(i, line)
        else:
            for i in ids:
                keys = list(open_) if i == "*" else [i]
                for k in keys:
                    if k in open_:
                        blocks.append((open_.pop(k), line, k))
    for k, start in open_.items():
        blocks.append((start, 10 ** 9, k))
    return blocks, nextline


def _disabled(f, blocks, nextline):
    line = f["line"]
    ids = nextline.get(line, ())
    if "*" in ids or f["id"] in ids:
        return True
    for s, e, k in blocks:
        if s <= line <= e and (k == "*" or k == f["id"]):
            return True
    return False


def _tr_unit(counts):
    n, tr, en = counts
    return tr >= 1 and tr > en


def _en_unit(counts):
    n, tr, en = counts
    return n >= 4 and en >= 2 and en > 2 * tr


def _english_spans(ctx):
    """Spans that are clearly English (a README section, a quoted English sentence).
    The rules are written for Turkish, so findings there are noise. A paragraph counts
    only when none of its sentences reads as Turkish; otherwise single English sentences
    are skipped. The whole text counts when it is English and no sentence is Turkish."""
    return lang_units(ctx)["en_spans"]


def lang_units(ctx):
    """Language of each sentence, computed once per Context. Returns {"units": [...],
    "en_spans": [...]}; a unit is {"start", "end", "unit", "lang", "confidence",
    "evidence"} with lang "tr", "en", "mixed" or "unknown"."""
    cached = getattr(ctx, "_lang", None)
    if cached is not None:
        return cached
    text, noq = ctx.text, ctx.noquote
    # hard evidence skips quoted words: "herşey" cited in English docs is an example
    sents = [(s, e, tu.share(text[s:e]), tu.hard_evidence(noq[s:e])) for s, e in ctx.sentences]
    starts = [x[0] for x in sents]  # sentences are sorted: a paragraph's ones are a slice

    def turkish(x):  # a sentence that keeps its paragraph out of English
        return _tr_unit(x[2]) or x[3][0] > 0 and not _en_unit(x[2])

    def mixed(x):  # reads as English but holds a Turkish word: its findings stay
        return x[3][0] > 0 and _en_unit(x[2])
    spans = []
    if tu.english(tu.share(text)) and not any(turkish(x) for x in sents):
        spans = [(0, len(text) + 1)]
    else:
        for ps, pe in tu.split_paragraphs(text):
            inside = sents[bisect.bisect_left(starts, ps):bisect.bisect_left(starts, pe)]
            if tu.english(tu.share(text[ps:pe]), min_words=6) and not any(
                    turkish(x) for x in inside):
                spans.append((ps, pe))
            else:
                spans.extend((x[0], x[1]) for x in inside if _en_unit(x[2]) and not mixed(x))
    spans = _carve(spans, [(x[0], x[1]) for x in sents if mixed(x)])
    paras = tu.split_paragraphs(text)
    para_starts = [a for a, _ in paras]
    in_spans = _covers(spans)
    para_lean = {}
    whole = _lean(tu.share(text), tu.hard_evidence(noq))
    units = []
    for s, e, (n, tr, en), (htr, hen) in sents:
        lean, conf = _lean((n, tr, en), (htr, hen))
        if mixed((s, e, (n, tr, en), (htr, hen))):
            lang = "mixed"
        elif in_spans(s):
            lang = "en"
        elif _tr_unit((n, tr, en)) or htr or lean != "en":
            # no English evidence: Turkish, as before ("Kodu test ettik.")
            lang = "tr"
        else:
            # leans English but is not clearly English ("Fix it now."): take the paragraph's
            # or the text's language when that one is clearly Turkish, else UNKNOWN
            k = bisect.bisect_right(para_starts, s) - 1
            pa = paras[k] if k >= 0 and s < paras[k][1] else (0, len(text))
            if pa not in para_lean:
                para_lean[pa] = _lean(tu.share(text[pa[0]:pa[1]]), tu.hard_evidence(noq[pa[0]:pa[1]]))
            lang, conf = next(((g, c) for g, c in (para_lean[pa], whole)
                               if g == "tr" and c >= UNKNOWN_BELOW), ("unknown", conf))
        units.append({"start": s, "end": e, "unit": "sentence", "lang": lang,
                      "confidence": conf,
                      "evidence": {"words": n, "tr": tr, "en": en, "hard_tr": htr,
                                   "hard_en": hen}})
    ctx._lang = {"units": units, "en_spans": spans,
                 "by_start": dict((u["start"], u["lang"]) for u in units)}
    return ctx._lang


# shortcut: guessed starting values, tuned against scripts/lang-diff.py; revisit with plan 05
UNKNOWN_BELOW = 0.2
HARD_WEIGHT = 0.3


def _lean(counts, hard):
    """(language, confidence) from word counts and hard evidence: |tr - en| / words plus
    HARD_WEIGHT per hard sign on the winning side, at most 1.0."""
    n, tr, en = counts
    t, e = tr + hard[0], en + hard[1]
    if t == e:
        return None, 0.0
    side = hard[0] if t > e else hard[1]
    return ("tr" if t > e else "en"), round(min(1.0, abs(t - e) / max(n, 1) + HARD_WEIGHT * side), 2)


def _carve(spans, holes):
    """spans minus holes; both are (start, end) lists, holes sorted and disjoint (sentences)."""
    ends = [he for _, he in holes]
    out = []
    for s, e in spans:
        k = bisect.bisect_right(ends, s)  # the first hole that ends after s
        while k < len(holes) and holes[k][0] < e:
            hs, he = holes[k]
            if s < hs:
                out.append((s, hs))
            s = max(s, he)
            k += 1
        if s < e:
            out.append((s, e))
    return out


def _covers(spans):
    """A function pos -> any(a <= pos < b for a, b in spans), in log time."""
    spans = sorted(spans)
    starts, reach, top = [a for a, _ in spans], [], None
    for _, b in spans:
        top = b if top is None else max(top, b)
        reach.append(top)

    def inside(pos):
        k = bisect.bisect_right(starts, pos) - 1
        return k >= 0 and reach[k] > pos
    return inside


def _cap_unknown(findings, ctx):
    """In a sentence whose language is unknown, ai-iz and stil findings drop to info;
    tdk keeps its level. Runs before the min_level filter and yields_to."""
    unknown = [(u["start"], u["end"]) for u in lang_units(ctx)["units"] if u["lang"] == "unknown"]
    if not unknown:
        return findings
    inside = _covers(unknown)
    for f in findings:
        if f["layer"] in ("ai-iz", "stil") and inside(f["start"]):
            f["level"] = "info"
    return findings


def _turkish_only(findings, ctx):
    spans = _english_spans(ctx)
    if not spans:
        return findings
    inside = _covers(spans)
    return [f for f in findings if not inside(f["start"])]


LANG_REPORT_CONTRACT = 1


def _lang_report(ctx, crs):
    """The language report of a Context (see docs/lang-report.md). Offsets are code points
    of the NFC text, mapped back to the original line endings."""
    def off(pos):
        return _orig_offset(pos, crs) if crs else pos
    spans = [dict(u, start=off(u["start"]), end=off(u["end"])) for u in lang_units(ctx)["units"]]
    protected = [{"start": off(s), "end": off(e), "kind": k} for s, e, k in tu.mask_regions(ctx.raw)]
    return {"contract": LANG_REPORT_CONTRACT, "backend": "heuristic-v1", "spans": spans,
            "protected": protected}


def _lf(text):
    """(LF text, CR offsets in the LF text): CRLF input is read as LF, reported in the original."""
    text = tu.nfc(text)
    if "\r" not in text:
        return text, None
    crs = [i for i, ch in enumerate(text) if ch == "\r" and text[i + 1:i + 2] == "\n"]
    return text.replace("\r\n", "\n"), [i - k for k, i in enumerate(crs)]


def lang_report(text):
    """Language of each sentence and the masked regions, without running any rule."""
    text, crs = _lf(text)
    return _lang_report(Context(text, None, None, {}), crs)


def lint(text, register=None, tur=None, config=None, filename=None, layers=None,
         min_level="info", lang_report=False, deep=False):
    """Lint text. Returns a dict with register, tur, words and findings; with
    lang_report=True also the language report under "lang_report", with deep=True the
    morphological figures under "deep" (needs zeyrek, see derin.py)."""
    config = config or {}
    _check_terms(config)
    register = register or config.get("register")
    tur = tur or config.get("tur")
    text, crs = _lf(text)  # work on LF text, report offsets in the original
    reg, tur, how = profiller.resolve(register, tur, text, filename)
    ctx = Context(text, reg, tur, config)
    lang_units(ctx)  # before the rules, so ozel's sentence measures share the decision
    findings = []
    for rule in all_rules():
        if layers and rule.layer not in layers:
            continue
        lvl = resolve_level(rule, reg, tur, config)
        if not lvl:
            continue
        for f in _run_rule(rule, ctx):
            cap = LEVELS.get(f.pop("level_cap", None), lvl)
            f["level"] = LEVEL_NAMES[min(lvl, cap)]
            findings.append(f)
    findings = _whitelisted(_dedup(_cap_unknown(_turkish_only(findings, ctx), ctx)), ctx)
    idx = tu.LineIndex(ctx.raw)
    blocks, nextline = _directives(ctx.raw)
    out = []
    floor = LEVELS.get(min_level, 1)
    for f in findings:
        f["line"], f["col"] = idx.pos(f["start"])
        if _disabled(f, blocks, nextline):
            continue
        if LEVELS[f["level"]] < floor:
            continue
        out.append(f)
    # a rule that yields_to another drops when that one is reported too (ST-13 under AI-C13E)
    fired = set(f["id"] for f in out)
    yields = dict((r.id, r.get("yields_to")) for r in all_rules() if r.get("yields_to"))
    out = [f for f in out if not fired.intersection(yields.get(f["id"]) or ())]
    out.sort(key=lambda f: (f["start"], f["id"]))
    for f in out:
        f.pop("prec", None)
        f.pop("scope", None)
        if crs:
            f["start"] = _orig_offset(f["start"], crs)
            f["end"] = _orig_offset(f["end"], crs)
    res = {"register": reg, "tur": tur, "detected_by": how, "words": ctx.nwords,
           "sentences": len(ctx.sentences), "findings": out}
    if lang_report:
        res["lang_report"] = _lang_report(ctx, crs)
    if deep:
        from . import derin
        res["deep"] = derin.analyze(ctx.text, ctx.sentences)
    return res


def _orig_offset(pos, crs):
    """Map an offset in CRLF-normalized text back to the original text. crs holds each
    removed CR's offset in the LF text (sorted)."""
    return pos + bisect.bisect_left(crs, pos)


def fix(text, register=None, tur=None, config=None):
    """Apply safe tdk autofixes until stable. Returns the fixed text."""
    text = tu.nfc(text)
    if "\r\n" in text:
        return fix(text.replace("\r\n", "\n"), register, tur, config).replace("\n", "\r\n")
    for _ in range(5):
        res = lint(text, register, tur, config, layers=("tdk",))
        quoted = tu.mention_spans(text)
        edits = [f for f in res["findings"] if f.get("fix") is not None
                 and not any(a <= f["start"] and f["end"] <= b for a, b in quoted)]
        if not edits:
            break
        edits.sort(key=lambda f: f["start"], reverse=True)
        last = len(text) + 1
        changed = False
        for f in edits:
            if f["end"] > last:
                continue
            if text[f["start"]:f["end"]] != f["fix"]:
                text = text[:f["start"]] + f["fix"] + text[f["end"]:]
                changed = True
            last = f["start"]
        if not changed:
            break
    return text
