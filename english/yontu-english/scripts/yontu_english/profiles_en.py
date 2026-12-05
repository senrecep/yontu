"""English registers: profile data and register detection. There is no genre (tur) layer."""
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


def profiles():
    """Register id -> data, for the CLI and the MCP server."""
    return registers()


def register_data(reg):
    return registers().get(reg) or {}


def detect_from_filename(filename):
    if not filename or filename == "-":
        return None
    path = filename.replace("\\", "/")
    base = os.path.basename(path)
    up = base.upper()
    if base == "COMMIT_EDITMSG":
        return "commit"
    if up.startswith("README") or up.startswith("CHANGELOG"):
        return "docs"
    if base.endswith(".md") and "docs" in path.split("/")[:-1]:
        return "docs"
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


def resolve(register=None, text="", filename=None):
    """(register, detected_by). The argument wins, then the file name, then the content."""
    if register:
        if register not in registers():
            raise ValueError("unknown register: %s (known: %s)" % (register, ", ".join(sorted(registers()))))
        return register, "argument"
    reg = detect_from_filename(filename)
    if reg:
        return reg, "filename"
    reg, conf = detect_from_content(text)
    if reg == "neutral":
        return reg, "default"
    return reg, "content %.2f" % conf
