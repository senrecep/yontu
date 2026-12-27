"""Command line: yontu-english.

Subcommands: lint, compare, stats, rules, explain, profiles, mcp (stdio MCP server),
hook (agent post-edit and Stop hooks: JSON on stdin, one JSON object on stdout).

Exit codes, as in yontu: 0 no error-level finding, 1 at least one error-level finding
(lint never has one today: no English rule is an error) or, with --strict on lint
and compare, at least one warning, or with compare --fail-on, a finding with a listed id,
2 usage, file or config error.
"""
import argparse
import io
import json
import os
import sys

from yontu import lang_report
from yontu.textutil import nfc

from . import __version__
from . import engine, fidelity_en, profiles_en, stats_en

LEVELS = ("info", "warning", "error")
COMPARE_IDS = tuple("SD-%02d" % n for n in range(1, 20))


class UsageError(Exception):
    pass


def _read(path):
    if path == "-":
        data = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
        return data.decode("utf-8") if isinstance(data, bytes) else data
    try:
        with io.open(path, encoding="utf-8", newline="") as fh:
            return fh.read()
    except (IOError, OSError) as exc:
        raise UsageError("cannot read file: %s (%s)" % (path, exc.strerror or exc))
    except UnicodeDecodeError:
        raise UsageError("file is not UTF-8: %s" % path)


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1)


def _config(args, path):
    try:
        start = os.path.dirname(os.path.abspath(path)) if path and path != "-" else None
        cfg = engine.load_config(args.config, start)
    except (IOError, OSError) as exc:
        raise UsageError("cannot read config: %s" % exc)
    except ValueError as exc:
        raise UsageError("config is not valid JSON: %s" % exc)
    if not isinstance(cfg, dict):
        raise UsageError("config must be a JSON object")
    cfg = dict(cfg)
    enable = cfg.get("enable") or []
    if not isinstance(enable, list):
        raise UsageError('"enable" in the config must be a list of strings')
    enable = list(enable)
    for item in args.enable or []:
        enable.extend(x for x in item.split(",") if x)
    cfg["enable"] = enable
    engine.check_config(cfg)  # ValueError: exit 2 in main
    return cfg


def _layers(value):
    if not value:
        return None
    out = []
    for item in value:
        for x in item.split(","):
            x = x.strip()
            if x not in engine.LAYERS:
                raise UsageError("unknown layer: %s (%s)" % (x, ", ".join(engine.LAYERS)))
            out.append(x)
    return out


def _fail_on(value):
    """The ids of --fail-on; an unknown one is an error, or a typo would switch the gate off."""
    ids = [x.strip().upper() for item in value or [] for x in item.split(",")]
    for x in ids:
        if x not in COMPARE_IDS:
            raise UsageError("unknown compare id: %s (SD-01 ... %s)" % (x or "empty", COMPARE_IDS[-1]))
    return ids


def _counts(findings):
    c = dict((k, 0) for k in LEVELS)
    for f in findings:
        c[f["level"]] += 1
    return c


def _finding_line(name, f):
    line = "%s:%d:%d: %s %s [%s] %s" % (name, f["line"], f["col"], f["level"], f["id"], f["layer"], f["message"])
    if f.get("match") and f.get("scope") != "doc" and len(f["match"]) <= 60:
        line += " \"%s\"" % f["match"].replace("\n", " ")
    hint = f.get("fix") if f.get("fix") is not None else f.get("suggestion")
    if hint:
        line += " -> %s" % hint
    return line


def _fixable(res):
    return [f for f in res["findings"] if f["layer"] == "density" and f["fix"] is not None]


def cmd_lint(args):
    files = args.file
    if len(files) > 1 and (args.format == "json" or (args.fix and not args.write)):
        raise UsageError("--format json, and --fix without --write, take one file")
    code = 0
    for args.file in files:
        code = max(code, _lint_file(args))
    return code


def _lint_file(args):
    if args.write and not args.fix:
        raise UsageError("--write works only with --fix")
    if args.lang_report and args.fix:
        raise UsageError("--lang-report cannot be used with --fix")
    if args.lang_report and args.format != "json":
        raise UsageError("--lang-report works only with --format json")
    if args.write and args.file == "-":
        raise UsageError("--write cannot be used with standard input")
    text = _read(args.file)
    cfg = _config(args, args.file)
    layers = _layers(args.layer)
    name = "<stdin>" if args.file == "-" else args.file
    if args.fix:
        fixed, _ = engine.fix(text, args.register, cfg, filename=name, genre=args.genre)
        if not args.write:
            sys.stdout.write(fixed)
            return 0
        if fixed != nfc(text):
            with io.open(args.file, "w", encoding="utf-8", newline="") as fh:
                fh.write(fixed)
        before = engine.lint(text, args.register, cfg, filename=name, genre=args.genre)
        after = engine.lint(fixed, args.register, cfg, filename=name, genre=args.genre)
        left = [f for f in after["findings"] if f["layer"] == "density"]
        sys.stderr.write("%s: fixed %d, %d density findings left\n" % (
            name, len(_fixable(before)) - len(_fixable(after)), len(left)))
        return 0
    res = engine.lint(text, args.register, cfg, filename=name, genre=args.genre)
    if res["words"] == 0 and text.strip():  # as mcp.t_lint
        res["note"] = engine.NOT_LINTED
    floor = engine.LEVELS[args.min_level]
    res["findings"] = [f for f in res["findings"] if engine.LEVELS[f["level"]] >= floor
                       and (layers is None or f["layer"] in layers)]
    counts = _counts(res["findings"])
    if args.format == "json":
        out = dict(res)
        out["file"] = name
        out["counts"] = counts
        if args.lang_report:
            out["lang_report"] = lang_report(nfc(text))
        sys.stdout.write(_dump(out) + "\n")
    else:
        for f in res["findings"]:
            sys.stdout.write(_finding_line(name, f) + "\n")
        if res.get("note"):
            sys.stdout.write("%s: %s\n" % (name, res["note"]))
        sys.stdout.write("%s: %d errors, %d warnings, %d info · %s (%s)\n" % (
            name, counts["error"], counts["warning"], counts["info"], _where(res), res["detected_by"]))
    return 1 if counts["error"] or (args.strict and counts["warning"]) else 0


def cmd_compare(args):
    fail_on = _fail_on(args.fail_on)
    res = fidelity_en.compare(_read(args.old), _read(args.new))
    if args.format == "json":
        sys.stdout.write(_dump(res) + "\n")
    else:
        for f in res["findings"]:
            sys.stdout.write("%s %s %s\n" % (f["level"], f["id"], f["message"]))
        sys.stdout.write("fidelity: %d errors, %d warnings\n" % (res["errors"], res["warnings"]))
    return 1 if (res["errors"] or (args.strict and res["warnings"])
                 or any(f["id"] in fail_on for f in res["findings"])) else 0


def _where(res):
    return res["register"] + ("/" + res["genre"] if res.get("genre") else "")


def _range(x):
    if x is None:
        return "-"
    if isinstance(x, (list, tuple)):
        return "-".join(str(v) for v in x)
    return str(x)


def cmd_stats(args):
    text = _read(args.file)
    res = stats_en.stats(text, args.register, filename=None if args.file == "-" else args.file,
                         genre=args.genre)
    if args.format == "json":
        sys.stdout.write(_dump(res) + "\n")
        return 0
    band = res["band"]
    rows = [
        ("register", "%s (%s)" % (_where(res), res["detected_by"])),
        ("words", res["words"]),
        ("sentences", res["sentences"]),
        ("paragraphs", res["paragraphs"]),
        ("sentence mean", "%s (stdev %s, longest %s)" % (res["sentence_mean"], res["sentence_stdev"],
                                                        res["sentence_max"])),
        ("band", "sentence %s, at most %s" % (_range(band["sentence_words"]), _range(band["sentence_max"]))),
        ("long sentences", res["long_sentences"]),
    ]
    rows += [("%s/300" % k, v) for k, v in sorted(res["per300"].items())]
    for k, v in rows:
        sys.stdout.write("%-15s %s\n" % (k, v))
    return 0


def cmd_rules(args):
    layers = _layers([args.layer]) if args.layer else None
    rules = [r.d for r in engine.all_rules() if not layers or r.layer in layers]
    if args.format == "json":
        keys = ("id", "layer", "level", "evidence", "message", "default", "model_era", "fp_risk")
        sys.stdout.write(_dump([dict((k, d.get(k)) for k in keys) for d in rules]) + "\n")
        return 0
    for d in rules:
        off = " (off by default)" if d.get("default") == "off" else ""
        sys.stdout.write("%-7s %-8s %-8s %-8s %s%s\n" % (
            d["id"], d["layer"], d.get("level", "info"), d.get("evidence", ""), d.get("message", ""), off))
    sys.stdout.write("%d rules\n" % len(rules))
    return 0


def cmd_explain(args):
    d = engine.explain(args.id)
    if d is None:
        raise UsageError("no such rule: %s" % args.id)
    if args.format == "json":
        sys.stdout.write(_dump(d) + "\n")
        return 0
    keys = ("id", "layer", "kind", "level", "evidence", "message", "suggestion", "source", "model_era",
            "first_seen", "last_verified", "fp_risk", "registers", "registers_off", "default")
    for key in keys:
        v = d.get(key)
        if v not in (None, "", []):
            sys.stdout.write("%-14s %s\n" % (key, ", ".join(v) if isinstance(v, list) else v))
    ex = d.get("examples") or {}
    for t in ex.get("pos", []):
        sys.stdout.write("%-14s %s\n" % ("catches", t))
    for t in ex.get("neg", []):
        sys.stdout.write("%-14s %s\n" % ("leaves alone", t))
    return 0


def cmd_profiles(args):
    if args.id:
        data = profiles_en.lookup(args.id)  # ValueError: exit 2 in main
        if args.format == "json":
            sys.stdout.write(_dump(data) + "\n")
            return 0
        for k, v in sorted(data.items()):
            sys.stdout.write("%-14s %s\n" % (k, json.dumps(v) if isinstance(v, (list, dict)) else v))
        return 0
    data = profiles_en.profiles()
    if args.format == "json":
        sys.stdout.write(_dump(data) + "\n")
        return 0
    for k, v in data["registers"].items():
        sys.stdout.write("%-10s %s\n" % (k, v.get("name", "")))
    for k, v in data["genres"].items():
        sys.stdout.write("%-10s %s (%s)\n" % (k, v.get("name", ""), v["register"]))
    sys.stdout.write("%d registers, %d genres\n" % (len(data["registers"]), len(data["genres"])))
    return 0


def cmd_mcp(args):
    from . import mcp  # imports yontu.mcp only when the server runs
    if args.http:
        from yontu.mcp_http import serve_http
        return serve_http({"/mcp": mcp.http_server}, args.host, args.port)
    return mcp.main()


def cmd_hook(args):
    from . import hook
    data = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
    sys.stdout.write(hook.run(args.format, args.event, data) + "\n")
    sys.stdout.flush()
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="yontu-english",
                                description="English writing linter (AI tells, style, wordy phrasing).")
    p.add_argument("--version", action="version", version="yontu-english " + __version__)
    sub = p.add_subparsers(dest="cmd")
    fmt = dict(choices=("text", "json"), default="text")

    lp = sub.add_parser("lint", help="check a text")
    lp.add_argument("file", nargs="+", help="one or more files, or - for standard input")
    lp.add_argument("--strict", action="store_true", help="exit 1 on a warning too")
    lp.add_argument("--format", **fmt)
    lp.add_argument("--register", help="docs, commit, blog or neutral (default: detected)")
    lp.add_argument("--genre", help="genre id or alias, e.g. howto, pr, email (default: from the register)")
    lp.add_argument("--layer", action="append", help="ai, style, density (comma-separated for more)")
    lp.add_argument("--min-level", choices=LEVELS, default="info")
    lp.add_argument("--enable", action="append",
                    help="turn on an off-by-default rule (id or tag; all turns on every one); no English rule "
                         "is off by default today, so this changes no output yet, and a register-only rule "
                         "stays off outside its register")
    lp.add_argument("--config", help="path of " + engine.CONFIG_NAME)
    lp.add_argument("--fix", action="store_true",
                    help="print the text with the safe density fixes applied (see SKILL.md)")
    lp.add_argument("--write", action="store_true", help="with --fix: write the fixed text back to FILE")
    lp.add_argument("--lang-report", action="store_true",
                    help="add yontu's raw sentence language report to the JSON output")
    lp.set_defaults(func=cmd_lint)

    cp = sub.add_parser("compare", help="fidelity gate: OLD against NEW")
    cp.add_argument("old")
    cp.add_argument("new")
    cp.add_argument("--format", **fmt)
    cp.add_argument("--strict", action="store_true", help="exit 1 on a warning too")
    cp.add_argument("--fail-on", action="append", metavar="ID",
                    help="exit 1 on a finding with this id too, e.g. SD-17,SD-18 (comma-separated for more)")
    cp.set_defaults(func=cmd_compare)

    sp = sub.add_parser("stats", help="sentence length and wordy-phrase density")
    sp.add_argument("file")
    sp.add_argument("--format", **fmt)
    sp.add_argument("--register")
    sp.add_argument("--genre", help="genre id or alias, e.g. howto, pr, email (default: from the register)")
    sp.set_defaults(func=cmd_stats)

    rp = sub.add_parser("rules", help="list the rules")
    rp.add_argument("--layer")
    rp.add_argument("--format", **fmt)
    rp.set_defaults(func=cmd_rules)

    ep = sub.add_parser("explain", help="show one rule")
    ep.add_argument("id")
    ep.add_argument("--format", **fmt)
    ep.set_defaults(func=cmd_explain)

    pp = sub.add_parser("profiles", help="list the registers and genres, or show one")
    pp.add_argument("id", nargs="?")
    pp.add_argument("--format", **fmt)
    pp.set_defaults(func=cmd_profiles)

    mp = sub.add_parser("mcp", help="run the MCP server on stdio (or Streamable HTTP with --http)")
    mp.add_argument("--http", action="store_true", help="serve over HTTP on /mcp instead of stdio")
    mp.add_argument("--host", default="127.0.0.1", help="address for --http (default 127.0.0.1)")
    mp.add_argument("--port", type=int, default=8080, help="port for --http (default 8080)")
    mp.set_defaults(func=cmd_mcp)

    hp = sub.add_parser("hook", help="agent hook: reads the payload JSON from stdin")
    hp.add_argument("--format", required=True, choices=("claude", "codex", "cursor", "gemini",
                                                       "antigravity", "copilot", "hermes"))
    hp.add_argument("--event", default="post-edit", choices=("post-edit", "stop"))
    hp.set_defaults(func=cmd_hook)
    return p


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help(sys.stderr)
        return 2
    try:
        return args.func(args)
    except (UsageError, ValueError) as exc:
        sys.stderr.write("yontu-english: %s\n" % exc)
        return 2
