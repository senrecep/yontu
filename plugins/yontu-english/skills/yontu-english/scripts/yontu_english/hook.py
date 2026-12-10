"""Agent hooks for English prose, on yontu's payload and reply helpers.

    yontu-english hook --format claude|codex|cursor|gemini|antigravity|copilot|hermes
                       --event post-edit|stop

Reads the agent's hook payload from stdin and prints one JSON object (`{}` when there is
nothing to report). It never fails the agent: errors go to stderr and the hook exits 0
with `{}` (`{"decision": "allow"}` for an Antigravity stop).

post-edit lints the English sentences of the edited prose files. stop lints the English
sentences of the last reply in the neutral register. Turkish replies are left to yontu's
hook. Phrases the reply quotes ('x', "x", `x`) or names before `->` are not reported. A finding is
strict when it is a HIGH_CONFIDENCE id and its match is not in ADVISORY. In a reply, every
stock EAI-09 phrase is ADVISORY (a sign-off, a refusal or a knowledge-cutoff, browsing or AI-identity caveat
said to the user), so with the stock rules the stop hook only reports: `context` and `block` act
on strict findings only, and only when the agent is not already continuing.

Environment:
    YONTU_DISABLE=1, .yontu-ignore                  turn off yontu and yontu-english hooks
    YONTU_ENGLISH_DISABLE=1, .yontu-english-ignore  turn off only these hooks
    YONTU_ENGLISH_HOOK_LEVEL                        error (default) | warning | info
    YONTU_ENGLISH_STOP_MODE                         advisory (default) | context | block
"""
import contextlib
import io
import json
import os
import re
import sys

from yontu.hook import (base_dir, disabled, edited_paths, post_edit_output, read_only_tool,
                        stop_active, stop_output, stop_text)
from yontu.textutil import nfc

from . import engine, lang_en

FORMATS = ("claude", "codex", "cursor", "gemini", "antigravity", "copilot", "hermes")
EVENTS = ("post-edit", "stop")
STOP_MODES = ("advisory", "context", "block")
TEXT_EXT = (".md", ".mdx", ".markdown", ".txt")
IGNORE_FILE = ".yontu-english-ignore"
MAX_BYTES = 512 * 1024
MAX_TOTAL_BYTES = MAX_BYTES  # per post-edit call, across files, as in yontu: every hook times out at 15 s
MAX_CONTEXT = 3000  # each hook keeps its own budget, also when yontu's hook runs too
MAX_ITEMS = 10
MAX_FILES = 5
# Reported at any level and in any register, because it is wrong in every delivered text:
# chatbot reply text such as "I hope this helps". EAI-09 drops to info in neutral.
HIGH_CONFIDENCE = ("EAI-09",)
# EAI-09's alternatives, all said to the user: a sign-off, an AI-identity caveat, a
# knowledge-cutoff or browsing caveat, a refusal. Wrong in a file, normal in a chat reply: the stop hook reports
# them but never acts on them. test_hook_en checks this list against the rule's pattern.
ADVISORY = ("i hope this helps(?: [%W-]+){0,2}(?=[ \\t]*(?:[.!,;:)]|\\n|\\Z))", "as an ai language model", "as a (?:large )?language model",
            "as of my (?:(?:last|latest|most recent) )?(?:knowledge|training)(?: data)? (?:update|cut-?off)",
            "up to my last training update",
            "as of my last (?:update|training)(?! (?:to|of|on)%E)",
            "my (?:training data|knowledge(?: base)?)(?: only)? (?:goes|extends|runs) (?:up )?to",
            "my (?:knowledge|training)(?: data)? cut-?off (?:is|was|date)",
            "my (?:knowledge|training data) (?:was|is) last updated",
            "i was (?:last )?trained on (?:data|information|text) (?:from|up to|until|through|as of)",
            "i(?: can%At| cannot| can not| am unable to|%Am unable to| am not able to|%Am not able to) browse the (?:internet|web)"
            "(?=[ \\t]*(?:[.!,;:)]|\\n|\\Z))",
            "i (?:don%At|do not) have (?:access to )?(?:real-time|live|current) (?:data|information|updates|events)",
            "(?:i%Am sorry, but |sorry, but )?i(?: can%At| cannot| can not| am unable to|%Am unable to| am not able to"
            "|%Am not able to) (?:help|assist)(?: you)? with (?:that|this|your) request",
            "i(?: can%At| cannot| can not| am unable to|%Am unable to) (?:fulfill|comply with) (?:that|this|your) request")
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


def stop_mode():
    mode = os.environ.get("YONTU_ENGLISH_STOP_MODE", "").strip().lower()
    return mode if mode in STOP_MODES else "advisory"


def stop_trigger(found):
    """True when a reply finding is strict: a HIGH_CONFIDENCE id outside ADVISORY."""
    advisory = re.compile(lang_en.expand("(?:%s)" % "|".join(ADVISORY)))
    return any(f["id"] in HIGH_CONFIDENCE and not advisory.fullmatch(" ".join(f["match"].lower().split()))
               for f in found)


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
    en = _english(text)
    if not en:
        return None
    res = engine.lint(text, config=_config(os.path.dirname(path)), filename=path)
    found = [f for f in res["findings"] if any(s <= f["start"] < e for s, e in en)]
    return select(found, level)


def _english(text):
    """Spans the engine reads as English (en and unknown), or [] for a Turkish text: one with
    Turkish evidence (hard Turkish, or a confident tr sentence) and no en sentence."""
    units = engine.units_of(text)
    if not any(u["lang"] == "en" for u in units) and any(
            (u.get("evidence") or {}).get("hard_tr") or (u["lang"] == "tr" and u.get("confidence"))
            for u in units):
        return []
    return engine.english_spans(units)


def lint_reply(text, start_dir, level):
    """Findings in the English sentences of a reply, without the phrases it only names."""
    en = _english(text)
    if not en:
        return []
    cfg = dict(_config(start_dir))
    cfg.pop("genre", None)  # a reply is no file of the configured genre
    res = engine.lint(text, register="neutral", config=cfg)  # detection reads a reply as blog
    # named, not written: "x" and `x` (engine masks code), 'x', ‘x’ and the left of x -> y
    named = [a or b for a, b in zip(engine._quote_mask(text), engine.mention_mask(text))]
    found = [f for f in res["findings"] if any(s <= f["start"] < e for s, e in en)
             and not any(named[f["start"]:f["end"]])]
    return select(found, level)


def _item(f):
    match = (f.get("match") or "").replace("\n", " ")
    if len(match) > 40:
        match = match[:40] + "..."
    line = '- line %d: "%s" %s (%s)' % (f["line"], match, f["message"], f["id"])
    if f.get("fix") is not None:
        line += " -> %s" % f["fix"]
    elif f.get("suggestion"):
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


def _relog(fn, *args):
    """Call one of yontu's output shapers; a line it logs is logged again as yontu-english."""
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        out = fn(*args)
    if buf.getvalue():
        log(re.sub(r"(?m)^yontu hook: ", "", buf.getvalue()).rstrip("\n"))
    return out


def handle(fmt, event, payload):
    """Pure function: payload dict in, output dict out."""
    out = _handle(fmt, event, payload)
    if fmt == "antigravity" and event == "stop" and "decision" not in out:
        out = {"decision": "allow"}  # Antigravity requires a decision; anything but "continue" stops
    return out


def _handle(fmt, event, payload):
    if not isinstance(payload, dict):
        return {}
    base = base_dir(payload)
    level = hook_level()
    if event == "stop":
        dirs = [base, os.environ.get("CLAUDE_PROJECT_DIR")]
        if disabled(dirs) or english_disabled(dirs):
            return {}
        text = nfc(stop_text(payload)).replace("\r\n", "\n")
        if not text.strip() or len(text.encode("utf-8")) > MAX_BYTES:
            return {}
        found = lint_reply(text, base, level)
        if not found:
            return {}
        return _relog(stop_output, fmt, report("last reply", found), stop_trigger(found),
                      stop_active(payload), stop_mode())
    if event != "post-edit" or read_only_tool(payload):
        return {}
    paths = []
    for p in edited_paths(payload):
        full = os.path.normpath(p if os.path.isabs(p) else os.path.join(base, p))
        if full.lower().endswith(TEXT_EXT):
            paths.append(full)
    paths = paths[:MAX_FILES]
    dirs = [base, os.environ.get("CLAUDE_PROJECT_DIR")] + [os.path.dirname(p) for p in paths]
    if not paths or disabled(dirs) or english_disabled(dirs):
        return {}
    parts, budget = [], MAX_TOTAL_BYTES
    for p in paths:
        size = os.path.getsize(p) if os.path.isfile(p) else 0
        size = size if size <= MAX_BYTES else 0  # lint_file skips it anyway
        if size > budget:
            log("over this call's size budget, skipped: %s" % p)
            continue
        budget -= size
        found = lint_file(p, level)
        if found:
            parts.append(report(_display(p, base), found))
    return _relog(post_edit_output, fmt, payload, "\n".join(parts)[:MAX_CONTEXT] if parts else None)


def run(fmt, event, data):
    """Bytes or str from stdin in, one JSON line out. Never raises."""
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8", "replace")
        out = handle(fmt, event, json.loads(data) if data.strip() else {})
    except Exception as exc:  # fail open
        log("internal error, skipped: %r" % (exc,))
        out = {"decision": "allow"} if (fmt, event) == ("antigravity", "stop") else {}
    return json.dumps(out, ensure_ascii=False)
