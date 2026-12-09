"""English registers and genres: profile data, register and genre detection.
A genre belongs to one register and may narrow its band or turn rules off or on."""
import difflib
import io
import json
import os
import re

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_cache = {}  # keyed by the full path, not the file name: yontu's profiller keys by name


def load_json(name):
    path = os.path.join(_DATA, name)
    if path not in _cache:
        with io.open(path, encoding="utf-8") as fh:
            _cache[path] = json.load(fh)
    return _cache[path]


def registers():
    return load_json("profiles_en.json")["registers"]


def genres():
    return load_json("profiles_en.json")["genres"]


ALIASES = {"tutorial": "howto", "guide": "howto", "release-notes": "changelog", "api": "reference",
           "pull-request": "pr", "code-review": "review", "mail": "email", "slack": "chat"}


def profiles():
    """Registers and genres, for the CLI and the MCP server."""
    return {"registers": registers(), "genres": genres()}


def register_data(reg):
    return registers().get(reg) or {}


def genre_data(genre):
    return genres().get(genre) or {} if genre else {}


def canonical_genre(name):
    """Genre id from an id or an alias, case-insensitive. ValueError when unknown."""
    key = (name or "").strip().lower()
    key = ALIASES.get(key, key)
    if key in genres():
        return key
    close = difflib.get_close_matches(key, list(genres()) + list(ALIASES), n=3, cutoff=0.5)
    hint = "did you mean: %s; " % ", ".join(close) if close else ""
    raise ValueError("unknown genre: %s (%sknown: %s)" % (name, hint, ", ".join(sorted(genres()))))


def lookup(name):
    """A register (with its genres) or a genre (with its register data). Registers come first,
    so commit and blog name the register. ValueError when unknown."""
    key = (name or "").strip().lower()
    if key in registers():
        return dict(registers()[key], id=key, kind="register",
                    genres=[g for g, d in genres().items() if d["register"] == key])
    g = canonical_genre(name)
    data = genres()[g]
    return dict(data, id=g, kind="genre", register_data=register_data(data["register"]))


def detect_from_filename(filename):
    if not filename or filename == "-":
        return None
    path = filename.replace("\\", "/")
    base = os.path.basename(path)
    up = base.upper()
    if base == "COMMIT_EDITMSG":
        return "commit", "commit"
    if up.startswith("README"):
        return "docs", "readme"
    if up.startswith("CHANGELOG"):
        return "docs", "changelog"
    if base.endswith(".md") and "docs" in path.split("/")[:-1]:
        return "docs", None
    return None


# copy of the commit pattern in skills/yontu/scripts/yontu/profiller.py (_HINTS["commit"])
_COMMIT = re.compile(r"\A(?:feat|fix|docs|chore|refactor|test|perf|ci|build|style)(?:\([^)]+\))?!?: ")
_HINTS = {
    "docs": [r"^```", r"`[^`\n]+`", r"^#+ (?:Install|Installation|Usage|Setup|Configuration)\b",
             r"(?<![\w-])--[a-z]", r"\b(?:npm|pip|pipx|uv|brew|cargo)\b"],
    "blog": [r"(?<![\w'’])I(?:['’](?:m|ve|d|ll))?(?![\w'’])", r"\b[Mm]y\b",
             r"\b(?:yesterday|last (?:week|month|year))\b", r"^(?:Posted|Published) (?:on|by)\b"],
}
_HINTS_RE = dict((k, [re.compile(p, re.M) for p in v]) for k, v in _HINTS.items())


def detect_from_content(text):
    """(register, confidence). neutral when nothing is clear."""
    if not text.strip():
        return "neutral", 0.0
    if _COMMIT.match(text) and len(text.split("\n", 1)[0]) <= 100:
        return "commit", 1.0
    scores = {}
    for reg, pats in _HINTS_RE.items():
        n = sum(min(len(p.findall(text)), 3) for p in pats)
        if n:
            scores[reg] = n
    if not scores:
        return "neutral", 0.0
    best = max(scores, key=scores.get)
    conf = scores[best] / float(sum(scores.values()))
    if scores[best] < 2 or conf < 0.6:
        return "neutral", conf
    return best, conf


def resolve(register=None, text="", filename=None, genre=None, strict=True):
    """(register, genre, detected_by). The argument wins, then the file name, then the content.
    A given register wins over the genre's: with strict (both are the caller's own arguments)
    a genre of another register is an error, otherwise it falls back to the register default."""
    if register and register not in registers():
        raise ValueError("unknown register: %s (known: %s)" % (register, ", ".join(sorted(registers()))))
    if genre:
        genre = canonical_genre(genre)
        owner = genres()[genre]["register"]
        if not register:
            return owner, genre, "argument"
        if owner != register:
            if strict:
                raise ValueError("genre %s belongs to register %s, not %s" % (genre, owner, register))
            genre = None
    if register:
        return register, genre or registers()[register].get("default_genre"), "argument"
    found = detect_from_filename(filename)
    if found:
        reg, g = found
        return reg, g or registers()[reg].get("default_genre"), "filename"
    reg, conf = detect_from_content(text)
    return reg, registers()[reg].get("default_genre"), "default" if reg == "neutral" else "content %.2f" % conf
