"""Agent post-edit hook for English prose, on yontu's payload and reply helpers.

    yontu-english hook --format claude|codex|cursor|gemini|antigravity|copilot|hermes
                       --event post-edit

Reads the agent's hook payload from stdin and prints one JSON object (`{}` when there is
nothing to report). It never fails the agent: errors go to stderr and the hook exits 0
with `{}`. There is no Stop hook: `--event stop` prints `{}` and a note on stderr.

Environment:
    YONTU_DISABLE=1, .yontu-ignore                  turn off yontu and yontu-english hooks
    YONTU_ENGLISH_DISABLE=1, .yontu-english-ignore  turn off only this hook
    YONTU_ENGLISH_HOOK_LEVEL                        error (default) | warning | info
"""
import io
import json
import os
import sys

from yontu import lang_report
from yontu.hook import base_dir, disabled, edited_paths, post_edit_output, read_only_tool
from yontu.textutil import nfc

from . import engine

FORMATS = ("claude", "codex", "cursor", "gemini", "antigravity", "copilot", "hermes")
EVENTS = ("post-edit", "stop")
TEXT_EXT = (".md", ".mdx", ".markdown", ".txt")
IGNORE_FILE = ".yontu-english-ignore"
MAX_BYTES = 512 * 1024
MAX_CONTEXT = 3000  # each hook keeps its own budget, also when yontu's hook runs too
MAX_ITEMS = 10
MAX_FILES = 5
# Reported at any level and in any register, because it is wrong in every delivered text:
# chatbot reply text such as "I hope this helps". EAI-09 drops to info in neutral.
HIGH_CONFIDENCE = ("EAI-09",)
_ON = ("1", "true", "yes", "on")


def log(msg):
    try:
        sys.stderr.write("yontu-english hook: %s\n" % msg)
    except Exception:  # pragma: no cover - stderr closed
        pass


def english_disabled(dirs):
    """YONTU_ENGLISH_DISABLE, or a .yontu-english-ignore file in a dir or one of its parents."""
    if os.environ.get("YONTU_ENGLISH_DISABLE", "").strip().lower() in _ON:
        return True
    for d in dirs:
        d = os.path.abspath(d) if d else None
        while d:
            if os.path.isfile(os.path.join(d, IGNORE_FILE)):
                return True
            d = None if os.path.dirname(d) == d else os.path.dirname(d)
    return False


def hook_level():
    level = os.environ.get("YONTU_ENGLISH_HOOK_LEVEL", "error").strip().lower()
    return level if level in ("error", "warning", "info") else "error"


def select(findings, level):
    """error: only HIGH_CONFIDENCE ids. warning and info add ai findings at that level or above.
    Stock ai rules other than EAI-09 are info, so warning widens the set only when a config
    raises a rule."""
    floor = engine.LEVELS[level] if level != "error" else None
    return [f for f in findings if f["id"] in HIGH_CONFIDENCE
            or (floor and f["layer"] == "ai" and engine.LEVELS[f["level"]] >= floor)]


def _config(start_dir):
    try:
        cfg = engine.load_config(None, start_dir)
        if not isinstance(cfg, dict):
            raise ValueError("not a JSON object")
        engine.check_config(cfg)
        return cfg
    except Exception as exc:  # a broken .yontu-english.json must not break the agent
        log("config ignored (%s)" % exc)
        return {}


def lint_file(path, level):
    """Findings in the English sentences of one prose file, or None when it is skipped."""
    if not path.lower().endswith(TEXT_EXT) or not os.path.isfile(path):
        return None
    if os.path.getsize(path) > MAX_BYTES:
        log("too large, skipped: %s" % path)
        return None
    try:
        with io.open(path, encoding="utf-8") as fh:
            text = nfc(fh.read()).replace("\r\n", "\n")  # so lint and lang_report offsets agree
    except (IOError, OSError, UnicodeDecodeError) as exc:
        log("cannot read: %s (%s)" % (path, exc))
        return None
    en = [(u["start"], u["end"]) for u in lang_report(text)["spans"] if u["lang"] == "en"]
    if not en:
        return None
    res = engine.lint(text, config=_config(os.path.dirname(path)), filename=path)
    found = [f for f in res["findings"] if any(s <= f["start"] < e for s, e in en)]
    return select(found, level)


def _item(f):
    match = (f.get("match") or "").replace("\n", " ")
    if len(match) > 40:
        match = match[:40] + "..."
    line = '- line %d: "%s" %s (%s)' % (f["line"], match, f["message"], f["id"])
    if f.get("suggestion"):
        line += " Suggestion: %s" % f["suggestion"]
    return line


def report(title, findings):
    """Plain English summary, at most MAX_ITEMS lines and MAX_CONTEXT characters."""
    n = len(findings)
    lines = ["yontu-english, %s: %d finding%s." % (title, n, "" if n == 1 else "s")]
    for f in findings[:MAX_ITEMS]:
        item = _item(f)
        if sum(len(x) + 1 for x in lines) + len(item) > MAX_CONTEXT - 80:
            break
        lines.append(item)
    left = len(findings) - (len(lines) - 1)
    if left > 0:
        lines.append("%d more findings not shown." % left)
    return "\n".join(lines)[:MAX_CONTEXT]


def _display(path, base):
    try:
        rel = os.path.relpath(path, base)
    except ValueError:  # another drive on Windows
        return path
    return path if rel.startswith("..") else rel


def handle(fmt, event, payload):
    """Pure function: payload dict in, output dict out."""
    if not isinstance(payload, dict):
        return {}
    if event != "post-edit":
        log("no %s hook in this version; nothing to do" % event)
        return {}
    if read_only_tool(payload):
        return {}
    base = base_dir(payload)
    paths = []
    for p in edited_paths(payload):
        full = os.path.normpath(p if os.path.isabs(p) else os.path.join(base, p))
        if full.lower().endswith(TEXT_EXT):
            paths.append(full)
    paths = paths[:MAX_FILES]
    dirs = [base, os.environ.get("CLAUDE_PROJECT_DIR")] + [os.path.dirname(p) for p in paths]
    if not paths or disabled(dirs) or english_disabled(dirs):
        return {}
    level = hook_level()
    parts = []
    for p in paths:
        found = lint_file(p, level)
        if found:
            parts.append(report(_display(p, base), found))
    return post_edit_output(fmt, payload, "\n".join(parts)[:MAX_CONTEXT] if parts else None)


def run(fmt, event, data):
    """Bytes or str from stdin in, one JSON line out. Never raises."""
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8", "replace")
        out = handle(fmt, event, json.loads(data) if data.strip() else {})
    except Exception as exc:  # fail open
        log("internal error, skipped: %r" % (exc,))
        out = {}
    return json.dumps(out, ensure_ascii=False)
