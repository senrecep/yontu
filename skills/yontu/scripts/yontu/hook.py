"""Agent hooks: one implementation, one JSON contract per agent.

    yontu hook --format claude|codex|cursor|gemini|antigravity|copilot|hermes
               --event stop|post-edit|session-end

Reads the agent's hook payload from stdin and prints exactly one JSON object
(`{}` when there is nothing to report). It never fails the agent: any internal
error is logged to stderr and the hook exits 0 with `{}`.

Environment:
    YONTU_DISABLE=1          turn every hook off (also: a `.yontu-ignore` file)
    YONTU_STOP_MODE          advisory (default) | context | block
    YONTU_HOOK_LEVEL         error (default) | warning | info
"""
import bisect
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time

from . import engine
from . import profiller
from . import textutil as tu

FORMATS = ("claude", "codex", "cursor", "gemini", "antigravity", "copilot", "hermes")
EVENTS = ("stop", "post-edit", "session-end")
STOP_MODES = ("advisory", "context", "block")
TEXT_EXT = (".md", ".mdx", ".markdown", ".txt")
IGNORE_FILE = ".yontu-ignore"
MAX_BYTES = 512 * 1024
# per post-edit call, across files: a full lint of MAX_BYTES of Turkish takes about 7 s on a
# fast machine, and every hook times out at 15 s
MAX_TOTAL_BYTES = MAX_BYTES
MAX_TRANSCRIPT = 4 * 1024 * 1024
MAX_CONTEXT = 3000
MAX_ITEMS = 10
MAX_FILES = 5
MIN_WORDS = tu.MIN_WORDS
# Chat artifacts that are wrong in any delivered text. AI-E9 (placeholder) is left out:
# in a chat answer a bracketed slot is often what the user asked for.
HIGH_CONFIDENCE = ("AI-E6", "AI-E7", "AI-E8")

_PATCH_FILE = re.compile(r"^\*\*\* (?:Update|Add) File: (.+?)\s*$", re.M)
# Hooks without a matcher (Copilot) also fire for tools that only read a file.
_READ_TOOL = re.compile(r"^(?:read|view|grep|glob|ls|list|search|fetch)"
                        r"(?:_?(?:file|files|many_files|dir|directory))?$", re.I)
_PATH_KEYS = ("file_path", "filePath", "path", "target_file", "TargetFile", "absolute_path",
              "AbsolutePath", "filename")


def log(msg):
    try:
        sys.stderr.write("yontu hook: %s\n" % msg)
    except Exception:  # pragma: no cover - stderr closed
        pass


# --- language ------------------------------------------------------------------

# Shared with the linter, which skips English text the same way.
prose = tu.prose
turkish_share = tu.turkish_share
is_turkish = tu.is_turkish


def opens(masked, unit):
    """True when a lang_units unit of masked text (tu.prose of the NFC text) shows Turkish
    evidence: a hard sign, or more Turkish-looking words than English ones. A sentence with
    no evidence ("- Fixed bug") is tr by default and does not open. All-caps words do not
    vote: tr_lower reads the I of API, CLI or MIT as Turkish dotless ı."""
    if unit["lang"] not in ("tr", "mixed"):
        return False
    if unit["evidence"]["hard_tr"]:
        return True
    n, tr, en = tu.share(_no_caps(masked[unit["start"]:unit["end"]]))
    return tr >= 1 and tr > en


def _no_caps(masked):
    return " ".join(w for w in tu.words(masked) if not w.isupper())


def _scoped(ctx, keep):
    """(text, lines): ctx.raw with only the lines of the keep paragraphs, frontmatter and
    directive lines, so the profile and yontu-disable read as before; each run of other
    lines becomes one empty line (long blank runs make some rules very slow). lines[i] is
    the raw line number (0-based) of scoped line i."""
    fm = tu.FRONTMATTER.match(ctx.raw)
    fm = fm.end() if fm else 0
    out, lines, pos, k = [], [], 0, 0
    for n, line in enumerate(ctx.raw.split("\n")):
        end = pos + len(line)
        while k < len(keep) and keep[k][1] < pos:
            k += 1
        if k < len(keep) and keep[k][0] <= end or pos < fm or engine._DIRECTIVE.search(line):
            out.append(line)
            lines.append(n)
        elif not lines or lines[-1] is not None:
            out.append("")
            lines.append(None)
        pos = end + 1
    return "\n".join(out), lines


def _shift(findings, scoped, lines, raw):
    """Move finding offsets and line numbers from the scoped text back to raw."""
    src, dst = tu.LineIndex(scoped).starts, tu.LineIndex(raw).starts
    for f in findings:
        for key in ("start", "end"):
            i = bisect.bisect_right(src, f[key]) - 1
            n = lines[i] if lines[i] is not None else (lines[i - 1] + 1 if i else 0)  # emptied run
            f[key] = dst[n] + f[key] - src[i]
        f["line"] = bisect.bisect_right(dst, f["start"])


def _turkish_findings(text, **kw):
    """engine.lint findings outside the English and UNKNOWN sentences of text
    (engine.lang_units), or None when no Turkish or MIXED sentence shows Turkish evidence
    (opens) and the text as a whole is not Turkish (is_turkish). The gate reads the
    linter's own sentence decision, so a Turkish sentence next to English ones is not
    skipped. In a text that is not Turkish as a whole only the sentences that open are
    reported: an English bullet with no evidence either way is tr by default."""
    ctx = engine.Context(text, None, None, {})
    masked = ctx.text
    # Turkish typed without Turkish letters (kurduk, yaziyoruz) shows no sentence evidence;
    # is_turkish reads its verb endings over the whole text
    plain = _no_caps(masked)
    whole = tu.is_turkish(plain)
    if whole:
        res = engine.lint(text, lang_report=True, **kw)
        units = res["lang_report"]["spans"]
    else:
        # no sentence can open without a Turkish-looking word or a hard sign in the text
        if not tu.share(plain)[1] and not tu.hard_evidence(masked)[0]:
            return None
        # the language pass runs no rule, so an English file is turned away cheaply
        units = engine.lang_units(ctx)["units"]
        at = [u["start"] for u in units if opens(masked, u)]
        keep = [(a, b) for a, b in tu.split_paragraphs(masked)
                if bisect.bisect_left(at, a) < bisect.bisect_left(at, b)]
        if not keep:
            return None
        # lint only the lines of the paragraphs that open: a 500 KB English file with one
        # Turkish sentence must not cost a full lint (every hook has a 15 s timeout)
        scoped, lines = _scoped(ctx, keep)
        res = engine.lint(scoped, **kw)
        _shift(res["findings"], scoped, lines, ctx.raw)
    starts = [u["start"] for u in units]

    def kept(pos):
        i = bisect.bisect_right(starts, pos) - 1
        unit = units[i] if i >= 0 and pos < units[i]["end"] else None
        if unit is None:
            # a finding between sentences (the newline before a list marker) stays, as in
            # engine._turkish_only, unless it lies outside the paragraphs that open
            return whole or any(a <= pos < b for a, b in keep)
        if unit["lang"] in ("en", "unknown"):
            return False
        return whole or opens(masked, unit)
    return [f for f in res["findings"] if kept(f["start"])]


# --- payload -------------------------------------------------------------------

def _as_obj(value):
    """Decode a JSON string (Copilot sends toolArgs as a string), keep dicts, else None."""
    for _ in range(2):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                return None
    return value if isinstance(value, dict) else None


def _first(payload, *keys):
    for k in keys:
        if payload.get(k) not in (None, ""):
            return payload[k]
    return None


def base_dir(payload):
    roots = (payload.get("workspace_roots") or payload.get("workspaceRoots")
             or payload.get("workspacePaths") or [])
    for cand in (_first(payload, "cwd"), roots[0] if roots else None,
                 os.environ.get("CLAUDE_PROJECT_DIR"), os.environ.get("GEMINI_PROJECT_DIR")):
        if isinstance(cand, str) and cand:
            return cand
    return os.getcwd()


def read_only_tool(payload):
    name = _first(payload, "tool_name", "toolName")
    call = _as_obj(payload.get("toolCall") or payload.get("tool_call"))
    if not isinstance(name, str) and call:
        name = call.get("name")
    return isinstance(name, str) and bool(_READ_TOOL.search(name))


def edited_paths(payload):
    """Every file path the payload names, in order, without duplicates."""
    found = []

    def add(value):
        if isinstance(value, str) and value.strip():
            found.append(value.strip())

    def scan(obj):
        if not isinstance(obj, dict):
            return
        for key in _PATH_KEYS:
            add(obj.get(key))
        for key in ("paths", "files", "file_paths"):
            for item in obj.get(key) or []:
                add(item if isinstance(item, str) else (item or {}).get("path"))
        for key in ("input", "patch", "command", "content_patch"):
            if isinstance(obj.get(key), str) and "*** " in obj[key]:
                for m in _PATCH_FILE.finditer(obj[key]):
                    add(m.group(1))

    scan(payload)
    for key in ("tool_input", "toolInput", "toolArgs", "tool_args", "args", "arguments"):
        raw = payload.get(key)
        if isinstance(raw, str) and "*** " in raw and _as_obj(raw) is None:
            for m in _PATCH_FILE.finditer(raw):
                add(m.group(1))
        scan(_as_obj(raw))
    call = _as_obj(payload.get("toolCall") or payload.get("tool_call"))
    if call:
        scan(call)
        scan(_as_obj(call.get("args") or call.get("arguments")))
    scan(_as_obj(payload.get("tool_response") or payload.get("toolResponse")))
    out = []
    for p in found:
        if p not in out:
            out.append(p)
    return out


def _message_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") in (None, "text", "output_text"):
                if isinstance(item.get("text"), str):
                    parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return ""


def transcript_last_assistant(path):
    """Last assistant text in a JSONL transcript (Claude shape and plain role/content shape)."""
    try:
        size = os.path.getsize(path)
        with io.open(path, "rb") as fh:
            if size > MAX_TRANSCRIPT:
                fh.seek(size - MAX_TRANSCRIPT)
            data = fh.read().decode("utf-8", "replace")
    except (IOError, OSError):
        return ""
    for line in reversed(data.splitlines()):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        msg = rec.get("message") if isinstance(rec.get("message"), dict) else rec
        role = msg.get("role") or rec.get("type")
        if role == "assistant":
            text = _message_text(msg.get("content"))
            if text.strip():
                return text
    return ""


def stop_text(payload):
    text = _first(payload, "last_assistant_message", "lastAssistantMessage", "prompt_response",
                  "response", "assistant_message")
    if isinstance(text, str) and text.strip():
        return text
    path = _first(payload, "transcript_path", "transcriptPath")
    if isinstance(path, str):
        return transcript_last_assistant(path)
    return ""


def stop_active(payload):
    """True when the agent is already continuing, or stopped for a reason other than a normal end."""
    if payload.get("stop_hook_active") or payload.get("stopHookActive"):
        return True
    if payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL"):  # Antigravity
        return True
    try:
        return int(payload.get("loop_count") or payload.get("loopCount") or 0) > 0
    except (TypeError, ValueError):
        return False


# --- kill switch ----------------------------------------------------------------

def disabled(dirs):
    if os.environ.get("YONTU_DISABLE", "").strip().lower() in ("1", "true", "yes", "on"):
        return True
    seen = set()
    for d in dirs:
        if not d:
            continue
        d = os.path.abspath(d)
        while d not in seen:
            seen.add(d)
            if os.path.isfile(os.path.join(d, IGNORE_FILE)):
                return True
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    return False


# --- linting ----------------------------------------------------------------------

def _config(start_dir):
    try:
        cfg = profiller.load_config(None, start_dir)
        if not isinstance(cfg, dict):
            raise ValueError("JSON nesnesi değil")
        engine.check_config(cfg)
        return cfg
    except Exception as exc:  # broken .yontu.json must not break the agent
        log("ayar dosyası yok sayıldı (%s)" % exc)
        return {}


def strict(f):
    return (f["layer"] == "tdk" and f["level"] == "error") or f["id"] in HIGH_CONFIDENCE


def select(findings, level):
    if level == "info":
        return [f for f in findings if f["layer"] in ("tdk", "ai-iz") or strict(f)]
    if level == "warning":
        return [f for f in findings
                if strict(f) or (f["layer"] in ("tdk", "ai-iz") and f["level"] in ("warning", "error"))]
    return [f for f in findings if strict(f)]


def hook_level():
    level = os.environ.get("YONTU_HOOK_LEVEL", "error").strip().lower()
    return level if level in ("error", "warning", "info") else "error"


def _item(f):
    match = (f.get("match") or "").replace("\n", " ")
    if len(match) > 40:
        match = match[:40] + "..."
    hint = f.get("fix") if f.get("fix") is not None else f.get("suggestion")
    line = "- satır %d: “%s” %s (%s)" % (f["line"], match, f["message"], f["id"])
    if hint:
        line += " Öneri: %s" % hint
    return line


def report(title, findings):
    """Factual Turkish summary, at most MAX_ITEMS lines and MAX_CONTEXT characters."""
    errors = sum(1 for f in findings if f["level"] == "error")
    head = "yontu, %s: %d bulgu, %d hata." % (title, len(findings), errors)
    lines = [head]
    for f in findings[:MAX_ITEMS]:
        item = _item(f)
        if sum(len(x) + 1 for x in lines) + len(item) > MAX_CONTEXT - 80:
            break
        lines.append(item)
    left = len(findings) - (len(lines) - 1)
    if left > 0:
        lines.append("Gösterilmeyen %d bulgu var." % left)
    return "\n".join(lines)[:MAX_CONTEXT]


def lint_file(path, level):
    """Findings for one prose file, or None when the file is skipped."""
    if not path.lower().endswith(TEXT_EXT) or not os.path.isfile(path):
        return None
    if os.path.getsize(path) > MAX_BYTES:
        log("çok büyük, atlandı: %s" % path)
        return None
    try:
        with io.open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (IOError, OSError, UnicodeDecodeError) as exc:
        log("okunamadı: %s (%s)" % (path, exc))
        return None
    found = _turkish_findings(text, config=_config(os.path.dirname(path)), filename=path)
    return None if found is None else select(found, level)


_QUOTED = re.compile(r'"([^"\n]{1,80})"|“([^”\n]{1,80})”')
_ARROW_LEFT = re.compile(r"[^\n:;,()\"“”]{1,60}?(?=[ \t]*(?:->|→))")
_TR_ONLY = re.compile("[çğıöşüÇĞİÖŞÜ]")


def _mentions(text):
    """Spans a reply uses to name a form rather than to write it: the left side of
    `X -> Y`, a quoted single word ("Ankara'lı") and a quoted non-Turkish string. A reply
    that names a wrong form to correct it should not be flagged for it. Longer quoted
    Turkish phrases stay checked."""
    spans = [m.span() for m in _ARROW_LEFT.finditer(text)]
    for m in _QUOTED.finditer(text):
        inner = (m.group(1) or m.group(2) or "").strip()
        if not _TR_ONLY.search(inner) or (inner and not any(c.isspace() for c in inner)):
            spans.append(m.span())
    return spans


def _quoted_match(text, f):
    """True when the finding's match is exactly the content of a quoted span around it."""
    for m in _QUOTED.finditer(text):
        g = 1 if m.group(1) is not None else 2
        if m.start(g) <= f["start"] and f["end"] <= m.end(g) and \
                m.group(g).strip() == text[f["start"]:f["end"]].strip():
            return True
    return False


def lint_reply(text, start_dir, level):
    text = text.replace("\r\n", "\n")  # one offset space for the gate, the lint and the spans
    if len(text.encode("utf-8")) > MAX_BYTES:
        return None
    found = _turkish_findings(text, register="sohbet", config=_config(start_dir))
    if found is None:
        return None
    spans = _mentions(text)
    found = [f for f in found
             if not any(f["start"] <= e and s <= f["end"] for s, e in spans)
             and not _quoted_match(text, f)]
    return select(found, level)


# --- session template (AI-E15) ------------------------------------------------------

SESSION_RULE = "AI-E15"
# Shapes only, never reply text; one file per session, deleted at session end or after a day.
SESSION_DIR = os.path.join(tempfile.gettempdir(), "yontu-oturum-%s" % (
    os.getuid() if hasattr(os, "getuid") else "u"))
SESSION_KEEP = 10
SESSION_WINDOW = 5
SESSION_MIN = 3
SESSION_MAX_AGE = 24 * 3600
_LEAD = re.compile(r"^([^,:;]{1,40})[,:;]")


def session_id(payload):
    sid = _first(payload, "session_id", "sessionId", "conversation_id", "conversationId")
    return sid if isinstance(sid, str) else None


def _record_path(sid):
    # the id comes from the payload: hash it so it can never name a path
    return os.path.join(SESSION_DIR, hashlib.sha1(sid.encode("utf-8")).hexdigest() + ".json")


def _shape(sentence):
    """A sentence's template: the words before a first comma or colon when they are at most
    3, else the first 2 words. Numbers become #, capitalized words after the first become
    "ad". None for a sentence under 2 words."""
    ws = tu.words(sentence)
    if len(ws) < 2:
        return None
    lead = _LEAD.match(sentence.strip())
    n = len(tu.words(lead.group(1))) if lead else 0
    out = []
    for i, w in enumerate(ws[:n if 1 <= n <= 3 else 2]):
        out.append("#" if w[0].isdigit() else "ad" if i and w[0].isupper() else tu.tr_lower(w))
    return " ".join(out)


def reply_shapes(text):
    """[(shape, start, end)] for the opening sentence and, with 2 or more sentences, the
    closing one, as offsets into tu.nfc(text). Code is masked first, so a code block gives no
    shape."""
    ctx = engine.Context(text, None, None, {})
    masked = ctx.text
    sents = [(s, e) for s, e in ctx.sentences if len(tu.words(masked[s:e])) >= 2]
    picks = sents[:1] + (sents[-1:] if len(sents) > 1 else [])
    return [(_shape(masked[s:e]), s, e) for s, e in picks]


def _load_record(path):
    try:
        with io.open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        return [r for r in rec if isinstance(r, dict)] if isinstance(rec, list) else []
    except (IOError, OSError, ValueError):
        return []


def _save_record(path, rec):
    os.makedirs(SESSION_DIR, mode=0o700, exist_ok=True)
    if hasattr(os, "getuid") and os.stat(SESSION_DIR).st_uid != os.getuid():
        raise OSError("başka bir kullanıcının klasörü: %s" % SESSION_DIR)
    now = time.time()
    for name in os.listdir(SESSION_DIR):
        old = os.path.join(SESSION_DIR, name)
        try:
            if name.endswith(".json") and now - os.path.getmtime(old) > SESSION_MAX_AGE:
                os.remove(old)
        except OSError:
            pass
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False)
    os.replace(tmp, path)


def end_session(payload):
    sid = session_id(payload)
    if sid:
        try:
            os.remove(_record_path(sid))
        except OSError:
            pass


def session_findings(payload, text, start_dir, level):
    """AI-E15 for this reply: its opening or closing shape is in at least SESSION_MIN of the
    last SESSION_WINDOW replies of the session. Records only when the finding can show."""
    sid = session_id(payload)
    rule = engine.rule_by_id(SESSION_RULE)
    if not sid or level != "info" or not engine.resolve_level(rule, "sohbet", None,
                                                               _config(start_dir)):
        return []
    text = tu.nfc(text)
    shapes = reply_shapes(text)
    entry = {"h": hashlib.sha1(text.encode("utf-8")).hexdigest()[:12],
             "o": shapes[0][0] if shapes else None,
             "c": shapes[1][0] if len(shapes) > 1 else None}
    path = _record_path(sid)
    rec = _load_record(path)
    if not rec or rec[-1].get("h") != entry["h"]:  # the same reply seen twice counts once
        rec = (rec + [entry])[-SESSION_KEEP:]
        try:
            _save_record(path, rec)
        except OSError as exc:  # a broken record costs only AI-E15, never the other findings
            log("oturum kaydı yazılamadı, AI-E15 atlandı (%s)" % exc)
            return []
    window = rec[-SESSION_WINDOW:]
    for (shape, s, e), key, name in zip(shapes, ("o", "c"), ("Açılış", "Kapanış")):
        n = sum(1 for r in window if r.get(key) == shape)
        if shape and n >= SESSION_MIN:
            return [{"id": rule.id, "layer": rule.layer, "level": rule.level,
                     "evidence": rule.evidence, "family": rule.get("family"), "scope": "doc",
                     "start": s, "end": e, "line": text.count("\n", 0, s) + 1,
                     "match": text[s:e].strip(), "fix": None,
                     "suggestion": rule.get("suggestion"), "source": rule.get("source"),
                     "message": "%s kalıbı son %d yanıtta %d kez geçti." % (name, len(window), n)}]
    return []


# --- output contracts ---------------------------------------------------------------

def post_edit_output(fmt, payload, msg):
    if msg is None:
        return {}
    if fmt in ("claude", "codex"):
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}
    if fmt == "cursor":
        if (payload.get("hook_event_name") or payload.get("hookEventName")) == "afterFileEdit":
            log(msg)  # afterFileEdit has no feedback field
            return {}
        return {"additional_context": msg}
    if fmt == "copilot":
        return {"additionalContext": msg}
    if fmt == "gemini":
        return {"hookSpecificOutput": {"hookEventName": "AfterTool", "additionalContext": msg}}
    log(msg)  # antigravity PostToolUse and hermes post_tool_call have no feedback channel
    return {}


def stop_output(fmt, msg, trigger, active, mode):
    """trigger: the reply has strict findings. active: the agent is already continuing."""
    if msg is None:
        return {}
    act = trigger and not active
    if fmt == "claude":
        if mode == "block" and act:
            return {"decision": "block", "reason": msg}
        if mode == "context" and act:
            return {"systemMessage": msg.split("\n", 1)[0],
                    "hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": msg}}
        return {"systemMessage": msg}
    if fmt == "codex":
        if mode == "block" and act:
            return {"decision": "block", "reason": msg}
        return {"systemMessage": msg}
    if fmt == "gemini":
        if mode == "block" and act:
            return {"decision": "deny", "reason": msg}
        return {"systemMessage": msg}
    if fmt == "copilot":
        if mode == "block" and act:
            return {"decision": "block", "reason": msg}
        log(msg)
        return {}
    if fmt == "cursor":
        if mode == "block" and act:
            return {"followup_message": msg}
        log(msg)
        return {}
    if fmt == "antigravity":
        if mode == "block" and act:
            return {"decision": "continue", "reason": msg}
        log(msg)
        return {}
    log(msg)
    return {}


def stop_mode():
    mode = os.environ.get("YONTU_STOP_MODE", "advisory").strip().lower()
    return mode if mode in STOP_MODES else "advisory"


def _display(path, base):
    try:
        rel = os.path.relpath(path, base)
    except ValueError:
        return path
    return path if rel.startswith("..") else rel


def handle(fmt, event, payload):
    """Pure function: payload dict in, output dict out."""
    out = _handle(fmt, event, payload)
    if fmt == "antigravity" and event == "stop" and "decision" not in out:
        out = {"decision": "allow"}  # Antigravity requires a decision; anything but "continue" stops
    return out


def _handle(fmt, event, payload):
    if not isinstance(payload, dict):
        return {}
    if event == "session-end":
        end_session(payload)
        return {}
    base = base_dir(payload)
    level = hook_level()
    if event == "post-edit":
        if read_only_tool(payload):
            return {}
        paths = []
        for p in edited_paths(payload):
            full = p if os.path.isabs(p) else os.path.join(base, p)
            if full.lower().endswith(TEXT_EXT):
                paths.append(os.path.normpath(full))
        paths = paths[:MAX_FILES]
        if not paths or disabled([base, os.environ.get("CLAUDE_PROJECT_DIR")] +
                                 [os.path.dirname(p) for p in paths]):
            return {}
        parts, budget = [], MAX_TOTAL_BYTES
        for p in paths:
            size = os.path.getsize(p) if os.path.isfile(p) else 0
            size = size if size <= MAX_BYTES else 0  # lint_file skips it anyway
            if size > budget:
                log("bu çağrının boyut sınırı doldu, atlandı: %s" % p)
                continue
            budget -= size
            found = lint_file(p, level)
            if found:
                parts.append(report(_display(p, base), found))
        msg = "\n".join(parts)[:MAX_CONTEXT] if parts else None
        return post_edit_output(fmt, payload, msg)
    if disabled([base, os.environ.get("CLAUDE_PROJECT_DIR")]):
        return {}
    text = stop_text(payload).replace("\r\n", "\n")
    found = lint_reply(text, base, level)
    if found is not None:  # a Turkish reply
        found += session_findings(payload, text, base, level)
    if not found:
        return {}
    msg = report("son yanıt", found)
    return stop_output(fmt, msg, any(strict(f) for f in found), stop_active(payload), stop_mode())


def run(fmt, event, data):
    """Bytes or str from stdin in, one JSON line out. Never raises."""
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8", "replace")
        payload = json.loads(data) if data.strip() else {}
        out = handle(fmt, event, payload)
    except Exception as exc:  # fail open
        log("iç hata, atlandı: %r" % (exc,))
        out = {"decision": "allow"} if (fmt, event) == ("antigravity", "stop") else {}
    return json.dumps(out, ensure_ascii=False)
