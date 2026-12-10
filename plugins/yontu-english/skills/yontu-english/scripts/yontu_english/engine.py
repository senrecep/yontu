"""English rule runner: masking, the language filter, rule execution, level resolution,
disables. It follows the layout of yontu's engine.py but imports from yontu only the
names on the allowlist (contracts/README.md)."""
import bisect
import io
import json
import math
import os
import re

from yontu import lang_report
from yontu.textutil import LineIndex, apply_mask, build_mask, code_spans, nfc, split_paragraphs

from . import lang_en, ozel_en, profiles_en

LEVELS = {"info": 1, "warning": 2, "error": 3}
LEVEL_NAMES = {1: "info", 2: "warning", 3: "error"}
# The "en" rows of contracts/policy.json; tests_en/test_engine_en.py keeps them equal.
# contracts/ is not in the wheel, so the values live here.
EVIDENCE_CAP = {"hipotez": 1, "hakem": 2, "veri": 2, "kaynak": 2}
LAYER_CAP = {"ai": 2, "style": 2, "density": 1}
LAYERS = ("ai", "style", "density")
# set by the CLI and MCP lint when the language gate skipped all of a non-empty text,
# otherwise that result looks clean
NOT_LINTED = "no English span found (lang_report); text was not linted"

DIRECTIVE = "yontu-english"
CONFIG_NAME = ".yontu-english.json"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
RULE_FILES = ("rules_en.json", "lexicon_en.json")

_rules_cache = None


class Rule(object):
    def __init__(self, d):
        self.d = d
        self.id = d["id"]
        self.layer = d["layer"]
        self.kind = d.get("kind", "regex")
        self.level = d.get("level", "info")
        self.evidence = d.get("evidence", "hipotez")
        self.case = d.get("case", "lower")
        self.default_on = d.get("default", "on") == "on"
        self.scope = d.get("scope", "span" if self.kind == "regex" else "doc")
        self.regex = re.compile(lang_en.expand(d["pattern"]), re.M) if "pattern" in d else None
        self.excl = re.compile(lang_en.expand(d["exclude"]), re.M) if d.get("exclude") else None
        self.fixes = d.get("fixes") or {}
        self.fix_clause_start = set(d.get("fix_clause_start") or ())

    def get(self, key, default=None):
        return self.d.get(key, default)


def load_rules(path):
    with io.open(path, encoding="utf-8") as fh:
        return [Rule(d) for d in json.load(fh)["rules"]]


def all_rules():
    global _rules_cache
    if _rules_cache is None:
        rules = []
        for name in RULE_FILES:
            rules += load_rules(os.path.join(DATA, name))
        _rules_cache = rules
    return _rules_cache


def rule_by_id(rid):
    """Rule by id, case-insensitive. None when unknown."""
    key = (rid or "").strip().lower()
    for r in all_rules():
        if r.id.lower() == key:
            return r
    return None


def explain(rid):
    """The rule definition by id, case-insensitive. None when unknown."""
    r = rule_by_id(rid)
    return r.d if r else None


# --- config ------------------------------------------------------------------

def _normalize(cfg):
    """A string "enable" value is a comma-separated list, not a list of characters."""
    if isinstance(cfg, dict) and isinstance(cfg.get("enable"), str):
        cfg = dict(cfg)
        cfg["enable"] = [x.strip() for x in cfg["enable"].split(",") if x.strip()]
    return cfg


def load_config(path=None, start_dir=None):
    """Load .yontu-english.json from path, or from start_dir or a parent. Missing gives {}."""
    if path:
        with io.open(path, encoding="utf-8") as fh:
            return _normalize(json.load(fh))
    d = os.path.abspath(start_dir or os.getcwd())
    while True:
        cand = os.path.join(d, CONFIG_NAME)
        if os.path.isfile(cand):
            with io.open(cand, encoding="utf-8") as fh:
                return _normalize(json.load(fh))
        parent = os.path.dirname(d)
        if parent == d:
            return {}
        d = parent


def check_config(cfg):
    """Raise ValueError for unknown rule ids, tags, families, layers or levels in a config."""
    rules = all_rules()
    ids = set(r.id for r in rules)
    tags = set(t for r in rules for t in (r.get("tags") or []))
    keys = ids | set("family:" + str(r.get("family")) for r in rules) | set("layer:" + l for l in LAYERS)
    enable = cfg.get("enable") or []
    if not isinstance(enable, list) or not all(isinstance(x, str) for x in enable):
        raise ValueError('"enable" in the config must be a list of strings')
    bad = [x for x in enable if x not in ids and x not in tags and x != "all"]
    table = cfg.get("rules") or {}
    if not isinstance(table, dict):
        raise ValueError('"rules" in the config must be an object')
    bad += [k for k in table if k not in keys]
    values = ("off", "on", "info", "warning", "error")
    bad += ["%s=%s" % (k, v) for k, v in table.items() if k in keys and v not in values]
    if bad:
        raise ValueError("unknown rule, tag or level: %s" % ", ".join(bad))
    if cfg.get("genre") is not None:
        if not isinstance(cfg["genre"], str):
            raise ValueError('"genre" in the config must be a string')
        profiles_en.canonical_genre(cfg["genre"])


# --- level resolution --------------------------------------------------------

def _cap(rule):
    return min(EVIDENCE_CAP.get(rule.evidence, 1), LAYER_CAP.get(rule.layer, 1))


def _lookup(table, rule):
    for key in (rule.id, "family:" + str(rule.get("family")), "layer:" + rule.layer):
        if key in (table or {}):
            return table[key]
    return None


def resolve_level(rule, reg, config, genre=None):
    """Return level int (0 = off). Order: default, register, genre, config, cap.
    reg None means no register data: only the rule and the config count."""
    config = config or {}
    enabled = set(config.get("enable") or [])
    on = rule.default_on or "all" in enabled or rule.id in enabled or bool(enabled & set(rule.get("tags") or []))
    level = LEVELS.get(rule.level, 1) if on else 0
    allowed = rule.get("registers")
    if allowed and reg not in allowed:
        level = 0
    if reg in rule.get("registers_off", []):
        level = 0
    rdata = profiles_en.register_data(reg) if reg else {}
    if rule.layer in rdata.get("layers_off", []):
        level = 0
    for table in (rdata.get("rules"), profiles_en.genre_data(genre).get("rules"), config.get("rules")):
        value = _lookup(table, rule)
        if value == "off":
            level = 0
        elif value == "on":
            level = level or LEVELS.get(rule.level, 1)
        elif value is not None:
            level = LEVELS.get(value, level)
    if level and rdata.get("ai_info") and rule.layer in ("ai", "style"):
        level = 1
    return min(level, _cap(rule)) if level else 0


# --- running -----------------------------------------------------------------

_QUOTES = [re.compile(r"\"[^\"\n]{1,400}\""), re.compile(r"“[^”\n]{1,400}”"),  # small copy of tu.quote_mask
           # single quotes too; an apostrophe between letters (can't) does not close them. A
           # sentence end does not fit inside and a digit does not open one, so an elision ('em,
           # '90s) cannot pair with a plural possessive (players') in a later sentence
           re.compile(r"(?<![\w'])'(?!\d)(?:[^'\n.!?]|[.!?](?!\s)|(?<=\w)'(?=\w)){1,400}'(?!\w)"),
           re.compile("\u2018(?!\\d)(?:[^\u2019\n.!?]|[.!?](?!\\s)|(?<=\\w)\u2019(?=\\w)){1,400}\u2019")]
# phrases a text names rather than writes: 'x', ‘x’ and the left side of `x -> y`
# (it stops at a sentence end, so a real finding before it stays)
_MENTION = re.compile("(?<!\\w)'[^'\n]{1,80}'(?!\\w)|\u2018[^\u2019\n]{1,80}\u2019"
                      "|(?:[^\n:;,.!?()\"\u201c\u201d]|[.!?](?!\\s)){1,60}?(?=[ \t]*(?:->|\u2192))")


_LIST_ITEM = re.compile(r"[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
_LIST_ITEM_HEAD = re.compile(r"^\s*(?:[-*+]|\d+[.)])[ \t]+")  # a density word opening a list item, without its marker


_ARROW_GAP = 200  # spaces and tabs before an arrow that _MENTION still reads


def _arrow_blanks(m):
    # a space or tab that no arrow follows becomes \v: same for _MENTION's phrase, but the
    # [ \t]* of its lookahead stops there, so a long run of blanks no longer costs its square
    run, end = m.group(), m.end()
    keep = _ARROW_GAP if m.string.startswith(("->", "→"), end) else 0
    return "\v" * max(len(run) - keep, 0) + run[len(run) - keep:]


def mention_mask(text):
    mask = [False] * len(text)
    # shortcut: a phrase more than _ARROW_GAP blanks before its arrow is no longer a mention
    for m in _MENTION.finditer(re.sub(r"[ \t]+", _arrow_blanks, text)):
        mask[m.start():m.end()] = [True] * (m.end() - m.start())
    return mask


def _quote_mask(text):
    mask = [False] * len(text)
    for pat in _QUOTES:
        for m in pat.finditer(text):
            mask[m.start():m.end()] = [True] * (m.end() - m.start())
    return mask


_PRONOUN_I = re.compile(r"(?<![\w'\u2019/-])I(?!\w)")  # not the -I of a compiler flag


def units_of(text):
    """lang_report's sentence units, with the pronoun "I" taken out of the Turkish evidence
    (yontu counts "I" as Turkish). A sentence whose only Turkish evidence is "I" is English
    when it has English evidence ("I think I broke the build.") and a tie, confidence 0,
    when it has none ("I hope these tips help."); before, it was blanked as Turkish."""
    units = lang_report(text)["spans"]
    for u in units:
        ev = u.get("evidence") or {}
        if u["lang"] != "tr" or ev.get("hard_tr") or not ev.get("tr"):
            continue
        if len(_PRONOUN_I.findall(text, u["start"], u["end"])) >= ev["tr"]:
            if ev.get("en"):
                u["lang"] = "en"
                u["confidence"] = round(min(1.0, ev["en"] / float(max(ev.get("words") or 1, 1))), 2)
            else:
                u["confidence"] = 0
    return units


def _lang(unit, en_doc=True):
    """A unit's language for this runner. yontu labels a sentence with no evidence at all
    (a list item like "- **Speed:** good") tr by default, and a tie ("I hope this helps.",
    where "I" counts as Turkish) tr with confidence 0; here both count as unknown."""
    ev = unit.get("evidence") or {}
    if en_doc and unit["lang"] == "tr" and not unit.get("confidence") and not ev.get("hard_tr"):
        return "unknown"
    return unit["lang"]


def _en_doc(units):
    """An evidence-free sentence is only unknown in a mostly English text; in a Turkish one it stays tr."""
    size = {"en": 0, "tr": 0}
    for u in units:
        if _lang(u) in size:
            size[_lang(u)] += u["end"] - u["start"]
    return size["en"] >= size["tr"]


def english_spans(units):
    """(start, end) of the lang_report units lint reads: en, and unknown in a mostly English text."""
    en_doc = _en_doc(units)
    return [(u["start"], u["end"]) for u in units if _lang(u, en_doc) in ("en", "unknown")]


class Context(object):
    def __init__(self, text, register, config, genre=None):
        self.raw = text
        self.mask = build_mask(text)
        self.units = units_of(text)
        self.en_doc = _en_doc(self.units)
        # rules see English and unknown sentences only: tr and mixed ones are blanked
        other = list(self.mask)
        blanked = [u for u in self.units if _lang(u, self.en_doc) in ("tr", "mixed")]
        for u in blanked:
            other[u["start"]:u["end"]] = [True] * (u["end"] - u["start"])
        chars = list(apply_mask(text, other))
        for u in blanked:
            # a blanked line must not read as a paragraph break: leave a word-free sentence "."
            if u["end"] > u["start"] and not self.mask[u["start"]] and (u["start"] == 0 or text[u["start"] - 1] == "\n"):
                chars[u["start"]] = "."
        self.text = "".join(chars)
        self.low = lang_en.en_lower(self.text)
        self.noquote = apply_mask(self.text, _quote_mask(self.text))
        self.noquote_low = lang_en.en_lower(self.noquote)
        self.mentioned = mention_mask(self.text)
        self.register = register
        self.reg = profiles_en.register_data(register)
        self.genre_data = profiles_en.genre_data(genre)
        self.config = config or {}
        self.sentences = [x for x in lang_en.split_sentences(self.text) if self.text[x[0]:x[1]] != "."]
        self.paragraphs = split_paragraphs(self.text)
        self.nwords = len(lang_en.words(self.text))

    def masked_near(self, start, end):
        return any(self.mask[max(start - 1, 0):min(end + 1, len(self.mask))])

    def need(self, rule):
        """Hits a count or density rule needs: min, or per300 scaled to the word count."""
        minimum = rule.get("min", 2)
        per300 = rule.get("per300")
        if rule.kind != "density" or per300 is None:
            return minimum
        return max(minimum, int(math.ceil(per300 * max(self.nwords, 1) / 300.0)))


def _source_text(ctx, rule):
    if rule.get("skip_quotes"):
        return ctx.noquote if rule.case == "exact" else ctx.noquote_low
    return ctx.text if rule.case == "exact" else ctx.low


def _keep_case(match, repl):
    """Carry the match's case over to the replacement: ALL CAPS, Capitalised or as is."""
    if match.isupper() and sum(c.isalpha() for c in match) > 1:
        return repl.upper()
    if match[:1].isupper():
        return repl[:1].upper() + repl[1:]
    return repl


def _fix_for(rule, ctx, start, end):
    """The fixes-table replacement, or None: the phrase must not be quoted ("x", 'x', or
    the left of x -> y), and a fix_clause_start key must open a clause."""
    key = lang_en.en_lower(ctx.raw[start:end])
    if key not in rule.fixes or ctx.noquote[start:end] != ctx.text[start:end] or any(ctx.mentioned[start:end]):
        return None
    before, after = ctx.raw[:start].rstrip(), ctx.text[end:].lstrip()  # raw: code before it is no clause start
    if before[-1:] in ("'", "\u2018") or ctx.text[end:end + 1] in ("'", "\u2019") or after[:2] == "->" or after[:1] == "\u2192":
        return None
    ls = ctx.raw.rfind("\n", 0, start) + 1  # a paragraph or list item start opens a clause, a wrapped line does not
    line, prev = ctx.raw[ls:start], ctx.raw[:ls].rstrip(" \t")
    opens = _LIST_ITEM.fullmatch(line) or (not line.strip() and (not prev.strip() or prev.endswith("\n\n")))
    if key in rule.fix_clause_start and before and before[-1] not in ".!?;:" and not opens:
        return None
    return _keep_case(ctx.raw[start:end], rule.fixes[key])


def _make(rule, ctx, start, end, **kw):
    f = {
        "id": rule.id, "layer": rule.layer, "start": start, "end": end,
        "match": ctx.raw[start:end], "message": rule.get("message", ""),
        "suggestion": rule.get("suggestion"), "fix": _fix_for(rule, ctx, start, end) if rule.fixes else None,
        "evidence": rule.evidence, "source": rule.get("source"),
        "family": rule.get("family"),
    }
    f.update(kw)
    return f


def _excluded(rule, src, start, end, cache):
    """True when the rule's exclude pattern overlaps the match on its line. cache keeps each
    line's exclude spans, so a long line with many matches is scanned once."""
    ls = src.rfind("\n", 0, start) + 1
    le = src.find("\n", end)
    le = len(src) if le < 0 else le
    if (ls, le) not in cache:
        spans = [x.span() for x in rule.excl.finditer(src, max(0, ls - 1), le)]
        cache[(ls, le)] = ([a for a, _ in spans], [b for _, b in spans])
    starts, ends = cache[(ls, le)]
    i = bisect.bisect_right(ends, start)  # the first span ending after start; spans do not overlap
    return i < len(starts) and starts[i] < end


def _run_regex(rule, ctx):
    src = _source_text(ctx, rule)
    out, cache = [], {}
    for m in rule.regex.finditer(src):
        start, end = m.span(rule.get("group", 0))
        if start == end or ctx.masked_near(start, end):
            continue
        if rule.excl is not None and _excluded(rule, src, start, end, cache):
            continue
        out.append(_make(rule, ctx, start, end))
    return out


def _run_count(rule, ctx):
    """count and density: aggregate the matches of each group, one finding at the first."""
    src = _source_text(ctx, rule)
    per = rule.get("per", "doc")
    groups = {"paragraph": ctx.paragraphs, "sentence": ctx.sentences}.get(per, [(0, len(src))])
    out, cache = [], {}
    for gs, ge in groups:
        hits = [m for m in rule.regex.finditer(src, gs, ge)
                if not ctx.masked_near(m.start(), m.end())
                and not (rule.excl is not None and _excluded(rule, src, m.start(), m.end(), cache))]
        need = ctx.need(rule)
        # words in a (?P<weak>...) group are common in human text: they add to the count only
        # when the same unit (per: doc, paragraph or sentence) also has a match outside the group
        weak = "weak" in rule.regex.groupindex
        if hits and len(hits) >= need and (not weak or any(m.group("weak") is None for m in hits)):
            msg = "%s (%d times, threshold %d" % (rule.get("message", ""), len(hits), need)
            if rule.kind == "density":
                # the finding points at the first match only: name every word that counted
                seen = []
                for m in hits:
                    w = _LIST_ITEM_HEAD.sub("", lang_en.en_lower(ctx.raw[m.start():m.end()])).strip(" \t\n.,")
                    if w not in seen:
                        seen.append(w)
                msg += ": " + ", ".join(seen)
            msg += ")"
            out.append(_make(rule, ctx, hits[0].start(), hits[0].end(), message=msg, count=len(hits)))
    return out


def _run_rule(rule, ctx):
    if rule.kind == "regex":
        return _run_regex(rule, ctx)
    if rule.kind in ("count", "density"):
        return _run_count(rule, ctx)
    if rule.kind == "builtin":
        out = []
        for item in getattr(ozel_en, rule.get("builtin"))(rule, ctx):
            start, end = item.pop("start"), item.pop("end")
            out.append(_make(rule, ctx, start, end, **item))
        return out
    raise ValueError("unknown rule kind: %s" % rule.kind)


_DIRECTIVE = re.compile(r"<!--\s*" + DIRECTIVE + r"-(disable-next-line|disable|enable)\b([^>]*?)-->")


def _directives(raw):
    """Return (blocks, nextline): blocks is a list of (start_line, end_line, id).
    Directives shown inside fenced or inline code are examples, not directives."""
    idx = LineIndex(raw)
    code = code_spans(raw)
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
                for k in (list(open_) if i == "*" else [i]):
                    if k in open_:
                        blocks.append((open_.pop(k), line, k))
    blocks += [(start, 10 ** 9, k) for k, start in open_.items()]
    return blocks, nextline


def _disabled(f, blocks, nextline):
    ids = nextline.get(f["line"], ())
    if "*" in ids or f["id"] in ids:
        return True
    return any(s <= f["line"] <= e and k in ("*", f["id"]) for s, e, k in blocks)


def _orig_offset(pos, crs_lf):
    """Map an offset in CRLF-normalized text back to the original text.
    crs_lf holds each removed CR's offset in the LF text (sorted)."""
    return pos + bisect.bisect_left(crs_lf, pos)


_SCISSORS = re.compile(r"^# -+ >8 -+$", re.M)


def _strip_git_comments(text):
    """Blank what git drops from a commit message, keeping offsets: '#' lines and
    everything from the scissors line on (the diff of git commit -v)."""
    m = _SCISSORS.search(text)
    if m:
        text = text[:m.start()] + re.sub(r"[^\n]", " ", text[m.start():])
    return re.sub(r"(?m)^#.*$", lambda x: " " * len(x.group()), text)


def is_commit_message(genre, filename):
    """git drops '#' lines only from a commit message, not from PR or review text."""
    return genre == "commit" or os.path.basename((filename or "").replace("\\", "/")) == "COMMIT_EDITMSG"


def lint(text, register=None, config=None, filename=None, genre=None):
    """Lint English text. Returns {"register", "genre", "detected_by", "words", "sentences",
    "findings"}. Without a register or genre, they are detected from filename, then from the
    text (profiles_en.resolve). Only a register and a genre both given here must agree; one
    from the config gives way to the other."""
    config = config or {}
    text = nfc(text)
    register, genre, detected_by = profiles_en.resolve(
        register or config.get("register"), text, filename, genre or config.get("genre"),
        strict=bool(register and genre))
    crs = [i for i, ch in enumerate(text) if ch == "\r" and text[i + 1:i + 2] == "\n"]
    text = text.replace("\r\n", "\n")  # work on LF text, report offsets in the original
    if is_commit_message(genre, filename):
        text = _strip_git_comments(text)
    ctx = Context(text, register, config, genre)
    unknown = [(u["start"], u["end"]) for u in ctx.units if _lang(u, ctx.en_doc) == "unknown"]
    blocks, nextline = _directives(text)
    idx = LineIndex(text)
    out = []
    for rule in all_rules():
        lvl = resolve_level(rule, register, config, genre)
        if not lvl:
            continue
        for f in _run_rule(rule, ctx):
            # in a sentence that may not be English, ai and style drop to info
            unsure = f["layer"] in ("ai", "style") and any(s <= f["start"] < e for s, e in unknown)
            if f["fix"] is not None and any(s <= f["start"] < e for s, e in unknown):
                f["fix"] = None  # fix only sentences known to be English
            f["level"] = LEVEL_NAMES[1 if unsure else lvl]
            f["line"], f["col"] = idx.pos(f["start"])
            if not _disabled(f, blocks, nextline):
                out.append(f)
    out.sort(key=lambda f: (f["start"], f["id"]))
    if crs:
        crs = [i - k for k, i in enumerate(crs)]
        for f in out:
            f["start"], f["end"] = _orig_offset(f["start"], crs), _orig_offset(f["end"], crs)
    return {"register": register, "genre": genre, "detected_by": detected_by,
            "words": ctx.nwords, "sentences": len(ctx.sentences), "findings": out}


def fix(text, register=None, config=None, filename=None, genre=None):
    """Apply the density fixes tables once. Returns (fixed, skipped); skipped is a list of
    {"id", "match", "reason"}. A fix whose sentence fails fidelity_en.compare (numbers,
    names, negation, modality) is skipped; so is the whole result if the document fails it."""
    from . import fidelity_en
    text = nfc(text)
    res = lint(text, register, config, filename, genre)
    edits = sorted((f for f in res["findings"] if f["layer"] == "density" and f["fix"] is not None),
                   key=lambda f: f["start"], reverse=True)
    units = [(u["start"], u["end"]) for u in lang_report(text)["spans"]]  # sorted, disjoint
    starts = [a for a, _ in units]
    out, skipped, last = text, [], len(text) + 1
    shift = {}  # sentence start -> length change of the fixes already made in it
    for f in edits:
        if f["end"] > last:
            continue
        k = bisect.bisect_right(starts, f["start"]) - 1
        s, e = units[k] if k >= 0 and f["start"] < units[k][1] else (f["start"], f["end"])
        e += shift.get(s, 0)
        before = out[s:e]
        after = out[s:f["start"]] + f["fix"] + out[f["end"]:e]
        if fidelity_en.compare(before, after)["findings"]:
            skipped.append({"id": f["id"], "match": f["match"], "reason": "fidelity"})
            continue
        out = out[:f["start"]] + f["fix"] + out[f["end"]:]
        shift[s] = shift.get(s, 0) + len(f["fix"]) - (f["end"] - f["start"])
        last = f["start"]
    if out != text and fidelity_en.compare(text, out)["findings"]:
        return text, skipped + [{"id": None, "match": None, "reason": "document fidelity"}]
    return out, skipped
