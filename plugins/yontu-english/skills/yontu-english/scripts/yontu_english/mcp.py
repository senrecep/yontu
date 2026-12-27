"""MCP stdio server for yontu-english: the English tools over yontu's JSON-RPC transport.

    yontu-english mcp
    yontu-english mcp --http [--host 127.0.0.1] [--port 8080]   # Streamable HTTP on /mcp

tools/list shows three tools by default (lint_text, compare_texts, get_style_guide).
YONTU_ENGLISH_MCP_TOOLS=full also lists explain_rule, list_profiles, get_profile, text_stats,
lang_report and fix_text; tools/call accepts all nine either way. Prompts: humanize and tighten.
Each tool calls the package API; nothing here re-implements linting.
"""
import io
import os

from yontu import lang_report
from yontu.mcp import Server, serve
from yontu.textutil import nfc

from . import __version__
from . import engine, fidelity_en, paths, profiles_en, stats_en

DEFAULT_TOOLS = ("lint_text", "compare_texts", "get_style_guide")
LEVEL_NAMES = ("info", "warning", "error")
# Findings keep these keys unless lint_text gets detail: true (as in yontu).
SLIM_KEYS = ("id", "layer", "level", "line", "col", "match", "message", "suggestion", "fix",
             "evidence")
MATCH_MAX = 120

INSTRUCTIONS = (
    "yontu-english checks English prose offline for AI-writing patterns and style. English only; "
    "for Turkish spans use the yontu server. Call lint_text before a rewrite and "
    "compare_texts(old, new) after it. The humanize and tighten prompts run that loop. "
    "No grammar or spelling checks.")



def _s(desc, **kw):
    d = {"type": "string", "description": desc}
    d.update(kw)
    return d


def _tool(name, title, desc, props, required=()):
    return {"name": name, "title": title, "description": desc,
            "inputSchema": {"type": "object", "properties": props, "required": list(required),
                            "additionalProperties": False},
            # every tool only reads its arguments: written out literally so static scanners see it
            "annotations": {"title": title, "readOnlyHint": True, "destructiveHint": False,
                            "idempotentHint": True, "openWorldHint": False}}


def topics():
    """Sorted topic names: 'skill' and every reference path without .md."""
    names = [f[:-3] for f in paths.reference_files()]
    d = paths.skill_dir()
    if d and os.path.isfile(os.path.join(d, "SKILL.md")):
        names.append("skill")
    return sorted(names)


def tool_mode():
    return "full" if os.environ.get("YONTU_ENGLISH_MCP_TOOLS", "").strip().lower() == "full" else "default"


def tools(mode=None):
    out = all_tools()
    if (mode or tool_mode()) != "full":
        out = [t for t in out if t["name"] in DEFAULT_TOOLS]
    return out


def all_tools():
    text = _s("English text (Markdown allowed; code, URLs and quotes are skipped).")
    reg = _s("Register. Detected from filename and text when omitted.",
             enum=sorted(profiles_en.registers()))
    genre = _s("Genre id or alias, e.g. howto, pr, email. Sets the register when that is omitted.")
    out = [
        _tool("lint_text", "Lint English text",
              "Lint English text for AI-writing patterns, style and wordy phrasing. Findings carry "
              "id, layer (ai, style, density), level, line, col, match, message and evidence. "
              "Hints only: no rule is an error.",
              {"text": text, "register": reg, "genre": genre,
               "layers": {"type": "array", "items": {"type": "string", "enum": list(engine.LAYERS)},
                          "description": "Limit to these layers."},
               "min_level": _s("Drop findings below this level.", enum=list(LEVEL_NAMES)),
               "filename": _s("File name used only for register detection, e.g. README.md."),
               "enable": {"type": "array", "items": {"type": "string"},
                          "description": "Turn on default-off rules by id or tag; \"all\" turns on every one. "
                                         "No English rule is off by default today, so this changes no "
                                         "output yet; a register-only rule stays off outside its register."},
               "detail": {"type": "boolean",
                          "description": "Return every finding field (offsets, source)."}},
              ["text"]),
        _tool("compare_texts", "Fidelity gate",
              "Compare an original and a rewrite. error: a number, date, URL, code or name "
              "appears that the original lacks, or the number of negations changed. warning: "
              "removed item, changed modality, or a changed unit, limit, condition or swapped value. "
              "Revert edits that cause errors; read each warning.",
              {"old": _s("Original text."), "new": _s("Rewritten text.")}, ["old", "new"]),
        _tool("text_stats", "Text statistics",
              "Sentence length and wordy-phrase density of the English sentences, with the band "
              "for the genre or register.", {"text": text, "register": reg, "genre": genre}, ["text"]),
        _tool("fix_text", "Fix wordy phrases",
              "Apply the safe density fixes (e.g. 'due to the fact that' -> 'because') and return "
              "the text with the density findings left. A fix that changes a number, name, negation "
              "or modality in its sentence is skipped and listed. Nothing else is rewritten.",
              {"text": text, "register": reg, "genre": genre}, ["text"]),
        _tool("lang_report", "Sentence languages",
              "Raw yontu language report (spans, protected regions). The English linter treats "
              "evidence-free tr sentences as unknown and does not count the pronoun I as Turkish, so "
              "this is not exactly what lint_text read.",
              {"text": _s("Text to split into sentences and label by language.")}, ["text"]),
        _tool("explain_rule", "Explain a rule",
              "Full definition of one rule: message, level, evidence, source, model_era and examples.",
              {"id": _s("Rule id, for example EAI-09.")}, ["id"]),
        _tool("list_profiles", "List registers and genres",
              "All registers and genres with their bands and settings.", {}),
        _tool("get_profile", "Get a register or genre",
              "One register with its genres, or one genre with its register data.",
              {"id": _s("Register or genre id, e.g. docs or howto.")}, ["id"]),
    ]
    tops = topics()
    if tops:
        regs = [t for t in tops if t in profiles_en.registers()]
        desc = "Markdown guidance: a register guide (%s)" % ", ".join(regs)
        gens = [g for g in sorted(profiles_en.genres()) if "genres/" + g in tops and g not in tops]
        if gens:
            desc += ", a genre guide (%s, or genres/ID for any genre)" % ", ".join(gens)
        if "ai-patterns" in tops:
            desc += ", 'ai-patterns' for where each ai rule comes from"
        out.append(_tool("get_style_guide", "Get a style guide",
                         desc + ", or 'skill' for the workflow.",
                         {"topic": _s("Topic name. A register name gives the register guide; "
                                      "genres/ID gives that genre's guide.")}, ["topic"]))
    return out


# --- tool implementations -----------------------------------------------------------
# Errors are ValueError: yontu's Server turns them into a result with isError true.

def _str(args, key, required=False):
    value = args.get(key)
    if value is None or (value == "" and not required):
        if required:
            raise ValueError("missing argument: %s" % key)
        return None
    if not isinstance(value, str):
        raise ValueError("argument must be a string: %s" % key)
    return value


def _list(args, key):
    value = args.get(key)
    if value is None:
        return None
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise ValueError("argument must be a list of strings: %s" % key)
    return value


def _register(args):
    reg = _str(args, "register")
    if reg is not None and reg not in profiles_en.registers():
        raise ValueError("unknown register: %s (%s)" % (reg, ", ".join(sorted(profiles_en.registers()))))
    return reg


def _slim(f):
    out = {}
    for k in SLIM_KEYS:
        v = f.get(k)
        if v is None:
            continue
        if k == "match" and len(v) > MATCH_MAX:
            v = v[:MATCH_MAX] + "…"
        out[k] = v
    return out


def t_lint(args):
    text = _str(args, "text", True)
    detail = args.get("detail", False)
    if not isinstance(detail, bool):
        raise ValueError("argument must be a boolean: detail")
    layers = _list(args, "layers")
    bad = [x for x in layers or () if x not in engine.LAYERS]
    if bad:
        raise ValueError("unknown layer: %s" % ", ".join(bad))
    level = _str(args, "min_level") or "info"
    if level not in LEVEL_NAMES:
        raise ValueError("unknown min_level: %s" % level)
    cfg = {"enable": _list(args, "enable") or []}
    engine.check_config(cfg)
    res = engine.lint(text, _register(args), cfg, filename=_str(args, "filename"), genre=_str(args, "genre"))
    if res["words"] == 0 and text.strip():  # otherwise this looks like a clean result
        res["note"] = engine.NOT_LINTED
    floor = engine.LEVELS[level]
    res["findings"] = [f for f in res["findings"] if engine.LEVELS[f["level"]] >= floor
                       and (not layers or f["layer"] in layers)]
    res["counts"] = dict((k, sum(1 for f in res["findings"] if f["level"] == k))
                         for k in ("error", "warning", "info"))
    if not detail:
        res["findings"] = [_slim(f) for f in res["findings"]]
    return res


def t_fix(args):
    text = _str(args, "text", True)
    reg, genre = _register(args), _str(args, "genre")
    fixed, skipped = engine.fix(text, reg, genre=genre)
    left = [f for f in engine.lint(fixed, reg, genre=genre)["findings"] if f["layer"] == "density"]
    return {"text": fixed, "changed": fixed != nfc(text), "remaining": [_slim(f) for f in left],
            "counts": dict((k, sum(1 for f in left if f["level"] == k)) for k in ("error", "warning", "info")),
            "skipped": skipped}


def t_compare(args):
    return fidelity_en.compare(_str(args, "old", True), _str(args, "new", True))


def t_stats(args):
    return stats_en.stats(_str(args, "text", True), _register(args), genre=_str(args, "genre"))


def t_explain(args):
    d = engine.explain(_str(args, "id", True))
    if d is None:
        raise ValueError("unknown rule: %s" % args.get("id"))
    return d


def t_lang(args):
    return lang_report(nfc(_str(args, "text", True)))


def t_list(args):
    return profiles_en.profiles()


def t_profile(args):
    return profiles_en.lookup(_str(args, "id", True))


def t_guide(args):
    topic = path = _str(args, "topic", True)
    if path not in topics():
        try:  # a genre id or alias that is not already a topic (commit and blog name the register guide)
            path = "genres/" + profiles_en.canonical_genre(topic)
        except ValueError:
            pass
    if path not in topics():
        raise ValueError("unknown topic: %s (%s)" % (topic, ", ".join(topics()) or "none installed"))
    path = os.path.join(paths.skill_dir(), "SKILL.md") if path == "skill" else paths.reference_path(path)
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


HANDLERS = {"lint_text": t_lint, "compare_texts": t_compare, "text_stats": t_stats,
            "explain_rule": t_explain, "list_profiles": t_list, "get_profile": t_profile,
            "get_style_guide": t_guide,
            "lang_report": t_lang, "fix_text": t_fix}


# --- prompts ---------------------------------------------------------------------------

def _prompt_args(text_desc):
    return [{"name": "text", "description": text_desc, "required": True},
            {"name": "register", "description": "Register: %s." % ", ".join(sorted(profiles_en.registers())),
             "required": False},
            {"name": "genre", "description": "Genre id or alias, e.g. howto, pr, email.", "required": False}]


PROMPTS = [
    {"name": "humanize", "title": "Humanize",
     "description": "Rewrite English text so it reads as written by a person for its reader, "
                    "then check it with yontu-english.",
     "arguments": _prompt_args("English text.")},
    {"name": "tighten", "title": "Tighten",
     "description": "Make an English text shorter and plainer without losing content.",
     "arguments": _prompt_args("English text.")},
]


def prompt_text(name, args):
    """The user message of one prompt. ValueError (-32602 over MCP) for a missing text or an
    unknown or conflicting register or genre; KeyError for an unknown name."""
    text = args.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("missing argument: text")
    if name == "humanize":
        head = [
            "Rewrite the English text below so it reads as written by a person for its real reader.",
            "Keep every fact, number, date, name, negation, modality and hedge; add nothing.",
            "Call lint_text, fix only what the ai and style findings and the guide point to, then "
            "call compare_texts(old=original, new=final) and revert anything reported as error.",
            "Return only the final text.",
        ]
    elif name == "tighten":
        head = [
            "Make the English text below shorter and plainer without dropping any content.",
            "Call lint_text with layers [\"density\", \"style\"]; the findings are suggestions.",
            "Shorten, then call compare_texts(old=original, new=final) and revert anything reported "
            "as error.",
            "Return only the final text.",
        ]
    else:
        raise KeyError(name)
    reg, genre, _ = profiles_en.resolve(_str(args, "register"), text, None, _str(args, "genre"))
    data = profiles_en.register_data(reg)
    line = "Register %s (%s)" % (reg, data.get("name", reg))
    topic = "genres/" + genre if genre else (reg if reg in topics() else None)
    line += ", genre %s." % genre if genre else "."
    if topic in topics():
        line += ' Call get_style_guide(topic="%s").' % topic
    band = [profiles_en.genre_data(genre).get(k) for k in ("sentence_words", "sentence_max")]
    band = [b if b is not None else data.get(k) for b, k in zip(band, ("sentence_words", "sentence_max"))]
    if band[0]:
        line += " Sentences average %d-%d words" % tuple(band[0])
        line += ", at most %d." % band[1] if band[1] else "."
    return "\n".join(head + ["", line, "", "Text:", "", text])


def server(full=False):
    """The Server; full=True lists all nine tools whatever YONTU_ENGLISH_MCP_TOOLS says."""
    listing = (lambda mode=None: tools(mode or "full")) if full else tools
    return Server(HANDLERS, listing, PROMPTS, {"name": "yontu-english", "title": "yontu-english",
                                               "version": __version__, "instructions": INSTRUCTIONS},
                  prompt_text)


def http_server():
    """The Server for HTTP. A connector user cannot set YONTU_ENGLISH_MCP_TOOLS, so all nine
    tools are listed unless it is set to something other than full."""
    return server(os.environ.get("YONTU_ENGLISH_MCP_TOOLS", "full").strip().lower() == "full")


def main():
    return serve(server=server())
