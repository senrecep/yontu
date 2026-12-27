"""Meaning changes between a text and its rewrite, for any language.

This module holds only the mechanism. It has no word of any language and no message: each
language package passes a spec with its own word lists and turns the results into findings.

meaning_changes(old, new, spec) aligns the sentences once and runs three checks on each
aligned pair (a pair can hold several sentences when the rewrite split or merged them):

A  number tags: a number both sides have, whose unit, sign, bound ... changed
B  slots: two values, names, dates, URLs or code spans that traded places in the same frame,
   and table or "label: value" cells that traded values
C  groups: a word of one pole replaced by a word of another pole (swap), or lost (drop)

Sentences that were deleted or added have no partner and give nothing.

Spec: every key is optional, unknown keys are ignored. Regexes are strings, matched against
the lowercased text unless noted.

  split    text -> [(start, end)], the sentences. Default: lines and . ! ? ends.
  lower    str -> str of the same length. Default: str.lower.
  numbers  lowercased text -> [(start, end, key)]; equal keys mean equal numbers, so digits and
           number words must give the same key. Default: digits.
  tags     {axis: {"mode": MODE, "poles": {label: (before, after)}}}. before must end where the
           number starts and after must start where it ends (spaces between are allowed); either
           may be None. The first label that matches is the number's tag. "also": regex is
           optional: when one side has no label but more of these words, it says the same in a
           way the poles do not read ("at least 5" -> "the lower limit for adults is 5").
  groups   {axis: {"mode": MODE, "poles": {label: regex}, "also": regex, "clause": SIDE}}.
           "also" is optional: a gain of it excuses a loss, and a loss of it excuses a gain
           (another way to say the same). "clause" is optional too, "before" or "after": the words
           on that side of the match, up to a comma, belong to it; when some of them still stand there in another order, a loss is excused.
  anchors  regex, matched against the text with its case kept: names and dates that can trade
           places. Numbers, URLs, e-mails, code spans and quotes are anchors already.
  suffix   {label: regex} of case endings after an anchor; an anchor that moved together with its
           ending was only reordered.
  joiner   regex of the words that join list items: "A and B" -> "B and A" is no swap.

MODE is "swap" (one label replaced by another), "drop" (swap, or a label lost), "change" (swap,
lost or gained) or "stem" (swap, and both labels caught the same text). A regex with a group
takes the text the group caught as part of its label, so "per (\\w+)" tells "per user" from "per
team", and in "stem" mode "un(\\w+)" and "(\\w+)" tell "unsafe" from "safe".

Each result is a dict: check (the axis name, or "number", "slot", "cell"), old and new (the
evidence with its case kept, "" when nothing stands there), old_text and new_text (the aligned
sentences). For a tag the evidence holds the number, item is the number's key and label the two
labels. "number" means that a number of the pair was replaced by another;
callers usually report that already for numbers new to the text.
"""
import bisect
import collections
import difflib
import functools
import re

_OPAQUE = r"`[^`\n]+`|(?:https?|ftp)://[^\s<>()\"'`]+[^\s<>()\"'`.,;:!?]|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]*\w"
_QUOTED = r"\"[^\"\n]{1,200}\"|“[^”\n]{1,200}”|«[^»\n]{1,200}»"
_NEAR = 8      # postings read on each side of the expected place, so alignment stays linear
_FRAME = 5     # words read on each side of a traded anchor
_REACH = 80    # characters read on each side of a number, so a long run of spaces stays linear
_STOP = ",;:.\n"
_rx = functools.lru_cache(maxsize=None)(lambda p: re.compile(p, re.M))


def _split(text):
    return [m.span() for m in re.finditer(r"[^\s.!?][^\n]*?(?:[.!?]+(?=\s|$)|$)", text, re.M)]


def _digits(low):
    return [(m.start(), m.end(), m.group()) for m in re.finditer(r"(?<![\w.,])\d+(?:[.,:]\d+)*", low)]


def _stems(low):
    return {w[:5] for w in re.findall(r"\w+", low) if len(w) > 2 or w.isdigit()}


def _align(old, new):
    """[(old indexes, new indexes)] of the sentences that say the same thing in other words.
    Equal sentences are left out: nothing changed there."""
    where = collections.defaultdict(collections.deque)
    for j, s in enumerate(new):
        where[" ".join(s.split())].append(j)
    expect, taken, rest_o = {}, set(), []
    last = 0
    for i, s in enumerate(old):
        q = where.get(" ".join(s.split()))
        if q:
            last = q.popleft()
            taken.add(last)
        else:
            rest_o.append(i)
            expect[i] = last
        last += 1
    so = {i: _stems(old[i]) for i in rest_o}
    sn = {j: _stems(new[j]) for j in range(len(new)) if j not in taken}
    post = collections.defaultdict(list)
    for j in sorted(sn):
        for w in sn[j]:
            post[w].append(j)
    best_o, best_n = {}, {}
    for i in rest_o:
        shared = collections.Counter()
        for w in so[i]:
            p = post.get(w, ())
            k = bisect.bisect_left(p, expect[i]) if len(p) > 2 * _NEAR else 0
            shared.update(p[max(0, k - _NEAR):k + _NEAR] if k else p[:2 * _NEAR])
        for j, n in shared.items():
            a, b = len(so[i]), len(sn[j])
            dice = 2.0 * n / (a + b)
            if dice >= 0.5 or n >= 2 and n >= 0.6 * min(a, b):
                score = (dice, -abs(j - expect[i]))
                if score > best_o.get(i, ((-1, 0), 0))[0]:
                    best_o[i] = (score, j)
                if score > best_n.get(j, ((-1, 0), 0))[0]:
                    best_n[j] = (score, i)
    alone = [i for i in rest_o if i not in best_o], [j for j in sn if j not in best_n]
    if len(alone[0]) == len(alone[1]) == 1 and so[alone[0][0]] & sn[alone[1][0]]:  # no other partner is left
        best_o[alone[0][0]] = (0, alone[1][0])
    root = {}

    def find(x):
        while root.setdefault(x, x) != x:
            root[x] = root[root[x]]
            x = root[x]
        return x
    for i, (_, j) in best_o.items():
        root[find((0, i))] = find((1, j))
    for j, (_, i) in best_n.items():
        root[find((0, i))] = find((1, j))
    out = collections.defaultdict(lambda: ([], []))
    for x in sorted(root):
        out[find(x)][x[0]].append(x[1])
    return sorted(out.values())


def _label(name, m):
    return name, m.group(m.lastindex) if m.lastindex else None


def _differ(old, new, mode):
    """(old label, new label) for the first change the mode asks for; None is "no label"."""
    lost, gained = ([x for x in d if x is not None] for d in (old - new, new - old))
    if mode == "stem":
        return next(((a, b) for a in lost for b in gained if a[0] != b[0] and a[1] == b[1]), None)
    a, b = next(iter(lost), None), next(iter(gained), None)
    if a is not None and b is not None or a is not None and mode != "swap" or b is not None and mode == "change":
        return a, b
    return None


def _tag(low, start, end, poles):
    """(label, span of the number with the words that gave the label) of the number at start:end."""
    at = max(0, start - _REACH)
    before = low[at:start]
    for name, (pre, post) in poles.items():
        m = pre and _rx(r"(?:" + pre + r")\s*$").search(before)
        if m:
            return _label(name, m), (at + m.start(), end)
        m = post and _rx(r"\s*(?:" + post + r")").match(low, end, end + _REACH)
        if m:
            return _label(name, m), (start, m.end())
    return None, (start, end)


def _reworded(lows, tags, hit, also):
    """True when the side without a label has more words of "also" outside the labels."""
    if not also or None not in hit:
        return False
    n = [sum(not any(x and s < m.end() and m.start() < e for x, (s, e) in t) for m in _rx(also).finditer(low))
         for low, t in zip(lows, tags)]
    k = hit.index(None)
    return n[k] > n[1 - k]


def _anchors(text, low, numbers, spec):
    """[(start, end with its case ending, key, ending label, end, is a number)] in order, without
    overlaps."""
    spans = [(m.start(), m.end(), low[m.start():m.end()], False)
             for m in _rx("|".join(filter(None, (_OPAQUE, _QUOTED, spec.get("anchors"))))).finditer(text)]
    out, pos = [], 0
    for s, e, key, num in sorted([x + (True,) for x in numbers] + spans, key=lambda x: (x[0], -x[1])):
        if s < pos:
            continue
        ending = ""
        pos = e
        for name, rx in spec.get("suffix", {}).items():
            m = _rx(rx).match(low, e)
            if m and m.end() > e:
                ending, pos = name, m.end()
                break
        out.append((s, pos, key, ending, e, num))
    return out


def _frame(low, anchors):
    """The words of low with \\0 for each anchor, and the index of each anchor among them."""
    words, at, pos = [], [], 0
    for s, e in [x[:2] for x in anchors] + [(len(low), len(low))]:
        words += [w[:3] for w in re.findall(r"\w+", low[pos:s])]  # 2 cups, 1 cup
        at.append(len(words))
        words.append("\0")
        pos = e
    return words[:-1], at[:-1]


def _same_frame(fo, fn, k):
    """True when the words around anchor k stayed, and none of them only moved."""
    (wo, ao), (wn, an) = fo, fn
    a, b = (w[max(0, x[k] - _FRAME):x[k] + _FRAME + 1] for w, x in ((wo, ao), (wn, an)))
    left_a, left_b, same = [], [], 0
    for op, i, j, x, y in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if op == "equal":
            same += j - i
        else:
            left_a += a[i:j]
            left_b += b[x:y]
    return 2.0 * same / (len(a) + len(b)) >= 0.75 and not set(left_a) & set(left_b) - {"\0"}


def _slot(o, n, spec):
    """(old anchor, the anchor that took its place) when anchors of one kind traded places, else None."""
    (text, lo, ao), (_, ln, an) = o, n
    if len(ao) != len(an) or len(ao) < 2:
        return None
    ko, kn = [x[2] for x in ao], [x[2] for x in an]
    eo, en = [x[3] for x in ao], [x[3] for x in an]
    if ko != kn and eo == en:
        a, b = ko, kn
    elif ko == kn and eo != en:  # the names stayed and their case endings traded places
        a, b = eo, en
    else:
        return None
    d = {i for i in range(len(a)) if a[i] != b[i]}
    if a is ko:
        for start, items in _lists(lo, ao, spec):  # "A, B and C" -> "B, C and A"
            e = start + sum(map(len, items))
            for k in range(min(4, len(items[0]))):  # the first word of the sentence can stand before the list
                s, rest = start + k, [items[0][k:]] + items[1:]
                if sorted(a[s:e]) == sorted(b[s:e]):
                    there = {tuple(b[i:i + m]) for m in set(map(len, rest)) for i in range(s, e - m + 1)}
                    if all(tuple(x) in there for x in rest):
                        d -= set(range(s, e))
                if a[s] != b[s]:
                    break
    d = sorted(d)
    if (not d or sorted(a[i] for i in d) != sorted(b[i] for i in d)
            or len({ao[i][5] for i in d}) > 1):  # a name that took its number along: a reordered list
        return None
    # "Yesterday Ann" is not a full name, "Ann Lee" and "Ann Fox" are: read the first item both ways
    if a is ko and any(_whole_items(lo, ao, ln, an, i, d[-1], spec) for i in {d[0], max(0, d[0] - 1)}):
        return None
    fo, fn = _frame(lo, ao), _frame(ln, an)
    if not all(_same_frame(fo, fn, k) for k in d):
        return None
    i, k = d[0], next(j for j in d if a[j] == b[d[0]])
    m = 1  # a full name is several anchors: Ada Lovelace ... Alan Turing
    while i + m in d and k + m in d and i + m < k and a[k + m] == b[i + m] and not lo[ao[i + m - 1][1]:ao[i + m][0]].strip():
        m += 1
    return text[ao[i][0]:ao[i + m - 1][4]], text[ao[k][0]:ao[k + m - 1][4]]


def _whole_items(lo, ao, ln, an, first, last, spec):
    """True when the anchors first..last are items that moved with all they hold: "Ann went to Oslo,
    Bob to Rome" -> "Bob went to Rome, Ann to Oslo". Each gap is inside an item or between two."""
    def gaps(low, x):
        """[((the anchor, as a full name; the next anchor), the text between them)]"""
        out, name = [], ()
        for (s, e, key, _, _, num), after in zip(x, x[1:]):
            name += (key,)
            gap = low[e:after[0]].strip(" ()")
            out.append(((name, after[2]), gap))
            if gap or num or after[5]:
                name = ()
        return out
    words = lambda t: " ".join(re.findall(r"\w+", t))
    between = _rx(r"(.*?)(,?\s*(?<!\w)(?:%s)(?!\w)|,)(.*)" % (spec.get("joiner") or r"(?!)"))
    new = dict(gaps(ln, an[first:last + 1]))
    before, behind = " " + words(lo[:ao[first][0]][-80:]), words(lo[ao[last][1]:][:80]) + " "
    kept = False
    for i, (pair, g) in enumerate(gaps(lo, ao[first:last + 1]), first):
        h, m = new.get(pair), between.match(g)
        if h is not None and not (m and not m.group(1)) and (g.endswith(h) or h.endswith(g)):
            # two names with only a space between them can be one full name; a bracket, a case ending or a date cannot
            kept = (kept or lo[ao[i][1]:ao[i + 1][0]].strip() or ao[i][3]
                    or re.search(r"\d", ao[i][2] + ao[i + 1][2]))
            continue
        # beside the comma only words that also stand around the whole list: "ages 5 to 7 pay 3 euros, ages 8 ..."
        if (not m or words(m.group(1)) and not behind.startswith(words(m.group(1)) + " ")
                or words(m.group(3)) and not before.endswith(" " + words(m.group(3)))
                or m.group(2) == "," and ao[i][3] != ao[last][3]):
            return False
    return bool(kept)


def _lists(low, anchors, spec):
    """[(index of the first anchor, [the keys of each item])] of the lists: "A, B and C". Each is
    read twice, since "Can Kaya'yı" is one item and "Ali ve Can Ankara'ya" ends its list at Can."""
    joiner = _rx(spec["joiner"]) if spec.get("joiner") else None
    out = []
    for whole in (True, False):
        items, case = [[anchors[-1][2]]], anchors[-1][3]
        for i in range(len(anchors) - 2, -1, -1):
            (_, end, key, ending, _, num), (start, _, _, ending2, _, num2) = anchors[i], anchors[i + 1]
            gap = low[end:start].strip()
            if not gap and not (num or num2 or ending) and (whole or not ending2):  # the parts of a full name
                items[0].insert(0, key)
                continue
            if joiner and joiner.fullmatch(gap) or gap == "," and case == ending:
                items.insert(0, [key])
            else:
                out.append((i + 1, items))
                items = [[key]]
            case = ending
        out.append((0, items))
    return [x for x in out if len(x[1]) > 1]


def _cells(text):
    """{(row, column) or (label,) or (step number,): value} of tables and lists."""
    cells, twice, head = {}, set(), None

    def put(key, value):
        if key in cells:
            twice.add(key)
        cells[key] = value.strip().rstrip(".;,")
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("|"):
            row = [c.strip() for c in s.strip("|").split("|")]
            if head is None:
                head = row
            elif not re.match(r"^[\s|:-]+$", s):
                for i in range(1, min(len(row), len(head))):
                    put((row[0], head[i]), row[i])
            continue
        head = None
        m = re.match(r"^(?:[-*+•]|(\d+)[.)])\s+(?:\W{0,3}([^:\n]{2,40}?)\W{0,3}:\W{0,3}\s)?(.+)$", s)
        if m and m.group(2):
            put((m.group(2),), m.group(3))
        elif m and m.group(1):
            put((int(m.group(1)),), m.group(3))
    return {k: v for k, v in cells.items() if k not in twice}


def _cell_swap(old, new):
    a, b = _cells(old), _cells(new)
    keys = [k for k in a if k in b and a[k] != b[k]]
    if len(keys) > 1 and sorted(a[k] for k in keys) == sorted(b[k] for k in keys):
        show = lambda c: "; ".join("%s: %s" % (" / ".join(map(str, k)), c[k]) for k in keys[:2])
        return [{"check": "cell", "old": show(a), "new": show(b), "old_text": show(a), "new_text": show(b)}]
    return []


def _hits(low, group):
    """({label: spans}, count of the "also" regex outside those)"""
    spans, taken = {}, bytearray(len(low))
    for name, rx in group["poles"].items():
        for m in _rx(rx).finditer(low):
            spans.setdefault(_label(name, m), []).append(m.span())
            taken[m.start():m.end()] = b"\1" * (m.end() - m.start())
    also = _rx(group["also"]).finditer(low) if group.get("also") else ()
    return spans, sum(not any(taken[m.start():m.end()]) for m in also)


def _clause_kept(low, new, spans, side):
    """True when the clause of every match is still told in new."""
    words = lambda t: [w[:4] for w in re.findall(r"\w{4,}", t)]
    every, left = collections.Counter(words(low)), words(new)
    for s, e in spans:
        if side == "before":
            at = max(low.rfind(c, max(0, s - 200), s) for c in _STOP)
            clause = words(low[max(at + 1, s - 200):e])
        else:
            at = min([low.find(c, e, e + 200) % (e + 201) for c in _STOP])
            clause = words(low[e:at])
        if len(clause) == sum(every.values()):  # no comma: nothing tells the clause from the rest
            return False
        own = clause[1:] or clause  # the first of several words is mostly the subject, which stays anyway
        if len(clause) > 1 and " %s " % " ".join(clause) in " %s " % " ".join(left):
            return False  # word for word without its condition: now it is a claim
        if not any(w in left and every[w] == clause.count(w) for w in own):
            return False
    return True


def meaning_changes(old, new, spec):
    """Compare two texts and return the list of neutral results described in the module docstring."""
    split, lower = spec.get("split", _split), spec.get("lower", str.lower)
    read = spec.get("numbers", _digits)
    texts, lows = [], []
    for t in (old, new):
        spans = split(t)
        low = lower(t)
        texts.append([t[a:b] for a, b in spans])
        lows.append([low[a:b] for a, b in spans])
    out = _cell_swap(old, new)
    traded = {}  # numbers replaced in one pair, to find the pair where the reverse happened
    for pair in _align(*lows):
        if not (pair[0] and pair[1]):
            continue
        sides = []
        for k in (0, 1):
            text, low = ("\n".join(x[k][i] for i in pair[k]) for x in (texts, lows))
            sides.append((text, low, read(low)))

        def add(check, a, b, **more):
            out.append(dict({"check": check, "old": a or "", "new": b or "",
                             "old_text": sides[0][0], "new_text": sides[1][0]}, **more))
        slot = _slot(*[(t, low, _anchors(t, low, nums, spec)) for t, low, nums in sides], spec=spec)
        # words inside code and links are no prose
        plain = [_rx(_OPAQUE).sub(lambda m: " " * len(m.group()), low) for _, low, _ in sides]
        if slot:
            add("slot", *slot)
        else:
            at = [collections.defaultdict(list), collections.defaultdict(list)]
            for k in (0, 1):
                for s, e, key in sides[k][2]:
                    at[k][key].append((s, e))
            for key in at[0]:
                if len(at[0][key]) != len(at[1].get(key, ())):
                    continue
                # a mention with the same surroundings on both sides has the same tag
                near = [{x: plain[k][max(0, x[0] - _REACH):x[1] + _REACH] for x in at[k][key]} for k in (0, 1)]
                a, b = (collections.Counter(d.values()) for d in near)
                differ = set(a - b) | set(b - a)
                changed = [[x for x in at[k][key] if near[k][x] in differ] for k in (0, 1)]
                if not differ:
                    continue
                for axis, group in spec.get("tags", {}).items():
                    tags = [[_tag(plain[k], s, e, group["poles"]) for s, e in changed[k]] for k in (0, 1)]
                    hit = _differ(*[collections.Counter(t for t, _ in x) for x in tags], mode=group["mode"])
                    if hit and not _reworded(plain, tags, hit, group.get("also")):
                        # the side without a label shows the bare number
                        add(axis, *[sides[k][0][slice(*dict(tags[k]).get(hit[k], changed[k][0]))].strip()
                                    for k in (0, 1)], item=key, label=hit)
                        break  # one number, one finding
            count = [collections.Counter({key: len(v) for key, v in x.items()}) for x in at]
            lost, gained = count[0] - count[1], count[1] - count[0]
            if lost and sum(lost.values()) == sum(gained.values()):
                a, b = min(lost), min(gained)
                shown = [sides[k][0][slice(*at[k][x][-1])] for k, x in ((0, a), (1, b))]
                if len(lost) == len(gained) == 1 and (b, a) in traded:
                    add("slot", *shown)
                    out.remove(traded.pop((b, a)))
                else:
                    add("number", *shown, item=(a, b))
                    if len(lost) == len(gained) == 1:
                        traded[a, b] = out[-1]
        for axis, group in spec.get("groups", {}).items():
            (so, xo), (sn, xn) = _hits(plain[0], group), _hits(plain[1], group)
            hit = _differ(*[collections.Counter({x: len(v) for x, v in d.items()}) for d in (so, sn)], mode=group["mode"])
            if hit and not (hit[0] is None and xo > xn or hit[1] is None and (xn > xo or group.get("clause")
                                                and _clause_kept(plain[0], plain[1], so[hit[0]], group["clause"]))):
                add(axis, *[sides[k][0][slice(*d[x][0])].strip() if x in d else "" for k, d, x in ((0, so, hit[0]), (1, sn, hit[1]))])
    return out
