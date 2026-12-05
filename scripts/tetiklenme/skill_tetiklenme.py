#!/usr/bin/env python3
"""Measure which skill Claude Code loads for a prompt when yontu and yontu-english are both installed.

Each prompt in istemler.json runs N times through `claude -p ... --output-format stream-json
--verbose`, once per run, with every --plugin-dir passed through. A skill counts as loaded only
when the stream holds a Skill tool_use and its paired tool_result "Launching skill: X". The
summary per group counts runs as only-right, both, only-wrong or none; in the negative group any
load is a false positive.

Isolation from the user's own setup:
  --setting-sources ""            user, project and local settings are not read, so installed
                                  plugins (enabledPlugins), user skills and user hooks stay off;
                                  only the --plugin-dir plugins and Claude Code's builtins load.
                                  OAuth login still works.
  ENABLE_CLAUDEAI_MCP_SERVERS=false  no claude.ai connectors in the session.
  YONTU_DISABLE=1                 the yontu and yontu-english hooks stay quiet, so a Stop hook
                                  report cannot push the model toward a skill.
  --disallowedTools Bash Edit Write NotebookEdit, and a cwd outside the repo: the model cannot
                                  change files. The prompts also ask for a chat-only answer.
Every run checks three things in the init event, and a failed check stops the run: the
non-builtin plugins are exactly the --plugin-dir paths, every skill name with "yontu" in it comes
from one of those plugins, and no MCP server has source "claudeai". Nothing else is checked:
other skills, and MCP servers from plugins or stdio, pass. The --plugin-dir plugins bring their
own MCP servers (lint_text, get_style_guide, compare_texts); the model can call those without a
Skill load, and they are not counted here.

yontu-english has no .claude-plugin/plugin.json of its own (its plugin entry lives in the
marketplace). --make-english-plugin OUT --repo REPO writes a loadable copy to OUT.

Usage:
  python3 scripts/tetiklenme/skill_tetiklenme.py --make-english-plugin DIR --repo .
  python3 scripts/tetiklenme/skill_tetiklenme.py --agent claude --prompts scripts/tetiklenme/istemler.json \\
      --runs 3 --model claude-opus-5-5 --plugin-dir . --plugin-dir DIR --cwd /tmp/x --out /tmp/out
  python3 scripts/tetiklenme/skill_tetiklenme.py --self-check

stdlib only, Python 3.9+. Not part of the package; no unittest reads it.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile

TARGETS = ("yontu", "yontu-english")
EVENT_TYPES = ("system", "assistant", "user", "result", "rate_limit_event", "stream_event")
LAUNCH = "Launching skill: "


class StreamError(Exception):
    """The stream has a shape this script does not know. Counting it would be a guess."""


def _content(msg, where):
    c = msg.get("content")
    if isinstance(c, str):
        return []
    if not isinstance(c, list):
        raise StreamError("%s: message content is %s, not list or str" % (where, type(c).__name__))
    return c


def _result_text(c):
    v = c.get("content")
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "".join(x.get("text", "") for x in v if isinstance(x, dict))
    return ""


def parse_stream(lines):
    """Return init, result, loaded skill names (in order) and unknown system subtypes."""
    init = result = None
    calls = {}  # tool_use_id -> requested skill name
    loaded, other_system, models = [], [], set()
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            raise StreamError("line %d is not JSON: %r" % (n, line[:120]))
        t = e.get("type")
        if t not in EVENT_TYPES:
            raise StreamError("line %d: unknown event type %r" % (n, t))
        if t == "system":
            if e.get("subtype") == "init":
                if init is not None:
                    raise StreamError("line %d: second init event" % n)
                init = e
            else:
                other_system.append(e.get("subtype"))
        elif t == "result":
            result = e
        elif t in ("assistant", "user"):
            msg = e.get("message")
            if not isinstance(msg, dict):
                raise StreamError("line %d: %s event without a message object" % (n, t))
            if t == "assistant" and msg.get("model"):
                models.add(msg["model"])
            for c in _content(msg, "line %d" % n):
                if not isinstance(c, dict):
                    raise StreamError("line %d: content block is not an object" % n)
                if t == "assistant" and c.get("type") == "tool_use" and c.get("name") == "Skill":
                    skill = (c.get("input") or {}).get("skill")
                    if not isinstance(skill, str) or not c.get("id"):
                        raise StreamError("line %d: Skill call without id or skill name" % n)
                    calls[c["id"]] = skill
                elif t == "user" and c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    skill = calls.pop(c["tool_use_id"])
                    text = _result_text(c)
                    if c.get("is_error"):
                        continue  # a refused or unknown skill did not load
                    if not text.startswith(LAUNCH):
                        raise StreamError("line %d: Skill result for %s reads %r" % (n, skill, text[:120]))
                    name = text[len(LAUNCH):].strip()
                    if name != skill:
                        raise StreamError("line %d: asked for %s, launched %s" % (n, skill, name))
                    loaded.append(skill)
    if init is None:
        raise StreamError("no init event")
    if result is None:
        raise StreamError("no result event")
    if calls:
        raise StreamError("Skill calls without a result: %s" % sorted(calls.values()))
    return {"init": init, "result": result, "loaded": loaded, "other_system": other_system,
            "models": sorted(models)}


def plugin_of(skill):
    """'yontu:yontu' -> 'yontu'; 'yontu-english:yontu-english' -> 'yontu-english'; else None."""
    head = skill.split(":", 1)[0]
    return head if head in TARGETS else None


def classify(loaded, expected):
    hit = set(p for p in (plugin_of(s) for s in loaded) if p)
    if not hit:
        return "none"
    if hit == set(TARGETS):
        return "both"
    return "only-right" if hit <= set(expected) else "only-wrong"


def check_isolation(init, plugin_dirs):
    want = sorted(os.path.realpath(p) for p in plugin_dirs)
    extra = [p for p in init.get("plugins", []) if p.get("path") != "builtin"]
    if any(not isinstance(p.get("path"), str) for p in extra):
        raise StreamError("isolation: plugin entry without a path: %s" % extra)
    got = sorted(os.path.realpath(p["path"]) for p in extra)
    if got != want:
        raise StreamError("isolation: plugins %s, expected %s" % (got, want))
    names = set(p.get("name") for p in init.get("plugins", []) if p.get("path") != "builtin")
    for s in init.get("skills", []):
        if "yontu" in s and s.split(":", 1)[0] not in names:
            raise StreamError("isolation: skill %s does not come from a --plugin-dir plugin" % s)
    for m in init.get("mcp_servers", []):
        if m.get("source") == "claudeai":
            raise StreamError("isolation: claude.ai MCP server %s is present" % m.get("name"))


def repo_root(path):
    """The git toplevel that holds path, or None when path is not in a git checkout."""
    try:
        p = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:  # shortcut: no git means no guard; the cwd check is a convenience, not isolation
        return None
    return os.path.realpath(p.stdout.strip()) if p.returncode == 0 and p.stdout.strip() else None


def claude_version(claude):
    return subprocess.run([claude, "--version"], capture_output=True, text=True, check=True).stdout.strip()


def run_once(args, prompt, raw_path):
    cmd = [args.claude, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "", "--disallowedTools", "Bash", "Edit", "Write", "NotebookEdit",
           "--max-turns", str(args.max_turns)]
    if args.model:
        cmd += ["--model", args.model]
    for d in args.plugin_dir:
        cmd += ["--plugin-dir", d]
    env = dict(os.environ, ENABLE_CLAUDEAI_MCP_SERVERS="false", YONTU_DISABLE="1")
    p = subprocess.run(cmd, cwd=args.cwd, env=env, capture_output=True, text=True,
                       timeout=args.timeout, stdin=subprocess.DEVNULL)
    with open(raw_path, "w", encoding="utf-8") as fh:
        fh.write(p.stdout)
    if p.returncode != 0:
        raise StreamError("claude exited %d: %s" % (p.returncode, p.stderr.strip()[:400]))
    parsed = parse_stream(p.stdout.splitlines())
    check_isolation(parsed["init"], args.plugin_dir)
    return parsed


def summarize(records, groups):
    out = {}
    for g in groups:
        rs = [r for r in records if r["group"] == g["id"]]
        counts = {"only-right": 0, "both": 0, "only-wrong": 0, "none": 0}
        combos = {}
        for r in rs:
            counts[r["category"]] += 1
            key = "+".join(sorted(set(p for p in (plugin_of(s) for s in r["loaded"]) if p))) or "none"
            combos[key] = combos.get(key, 0) + 1
        s = {"expected": g["expected"], "runs": len(rs), "counts": counts, "plugins_loaded": combos}
        if not g["expected"]:
            s["false_positives"] = len(rs) - counts["none"]
        out[g["id"]] = s
    return out


def make_english_plugin(repo, out):
    """Copy english/yontu-english (links resolved) and write its plugin.json from the marketplace."""
    with open(os.path.join(repo, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
        entry = [p for p in json.load(fh)["plugins"] if p["name"] == "yontu-english"][0]
    entry.pop("source", None)
    if os.path.exists(out):
        raise SystemExit("%s exists; pick a new directory" % out)
    shutil.copytree(os.path.join(repo, "english", "yontu-english"), out, symlinks=False)
    os.makedirs(os.path.join(out, ".claude-plugin"))
    with open(os.path.join(out, ".claude-plugin", "plugin.json"), "w", encoding="utf-8") as fh:
        json.dump(entry, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def self_check():
    def ev(**kw):
        return json.dumps(kw)
    init = ev(type="system", subtype="init", model="m", skills=["yontu:yontu"],
              plugins=[{"name": "yontu", "path": "/p"}, {"name": "b", "path": "builtin"}], mcp_servers=[])
    use = lambda i, s: ev(type="assistant", message={"model": "m", "content": [
        {"type": "tool_use", "id": i, "name": "Skill", "input": {"skill": s}}]})
    res = lambda i, text, err=False: ev(type="user", message={"content": [
        {"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}]})
    done = ev(type="result", subtype="success")
    p = parse_stream([init, use("a", "yontu:yontu"), res("a", "Launching skill: yontu:yontu"),
                      use("b", "yontu-english:yontu-english"), res("b", "Unknown skill", True),
                      ev(type="system", subtype="retry"), done])
    assert p["loaded"] == ["yontu:yontu"] and p["other_system"] == ["retry"], p
    assert classify(p["loaded"], ["yontu"]) == "only-right"
    assert classify(["yontu-english:yontu-english"], ["yontu"]) == "only-wrong"
    assert classify(["yontu:yontu", "yontu-english:yontu-english"], ["yontu"]) == "both"
    assert classify(["simplify"], []) == "none"
    assert classify(["yontu:turkcelestir"], ["yontu"]) == "only-right"
    check_isolation(json.loads(init), ["/p"])
    for bad in ([init, ev(type="mystery"), done], [init, use("a", "yontu:yontu"), done], [done],
                [init, ev(type="user", message={"content": 3}), done]):
        try:
            parse_stream(bad)
        except StreamError:
            continue
        raise AssertionError("accepted %r" % bad)
    try:
        check_isolation(json.loads(init), ["/q"])
        raise AssertionError("isolation check passed a wrong plugin dir")
    except StreamError:
        pass
    try:
        check_isolation({"plugins": [{"name": "x"}]}, ["/p"])
        raise AssertionError("isolation check passed a plugin without a path")
    except StreamError:
        pass
    outside = tempfile.mkdtemp(prefix="tetiklenme-check-")
    try:
        assert repo_root(outside) is None, "temp dir %s is inside a git checkout" % outside
    finally:
        os.rmdir(outside)
    print("self-check ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--agent", choices=["claude"], default="claude")
    ap.add_argument("--prompts", help="istemler.json")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--plugin-dir", action="append", default=[], help="repeatable, passed to claude")
    ap.add_argument("--model", help="pin the model so two measurements compare (recorded either way)")
    ap.add_argument("--only", action="append", default=[], help="prompt id to run (repeatable); default all")
    ap.add_argument("--cwd", help="working dir for claude, outside the repo; default a new temp dir")
    ap.add_argument("--out", help="output dir: summary.json and raw/*.jsonl")
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--max-turns", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=600, help="seconds per run")
    ap.add_argument("--make-english-plugin", metavar="OUT")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--self-check", action="store_true")
    a = ap.parse_args(argv)
    if a.self_check:
        return self_check()
    if a.make_english_plugin:
        make_english_plugin(a.repo, a.make_english_plugin)
        print(a.make_english_plugin)
        return
    if not (a.prompts and a.out and a.plugin_dir):
        ap.error("--prompts, --out and at least one --plugin-dir are required")
    a.plugin_dir = [os.path.abspath(d) for d in a.plugin_dir]
    a.cwd = os.path.abspath(a.cwd or tempfile.mkdtemp(prefix="tetiklenme-"))
    # The repo is the checkout holding this script; a copy outside any checkout has no repo to avoid.
    here, cwd = repo_root(os.path.dirname(os.path.realpath(__file__))), os.path.realpath(a.cwd)
    if here and (cwd == here or cwd.startswith(here + os.sep)):
        ap.error("--cwd must be outside the repo")
    os.makedirs(a.cwd, exist_ok=True)
    with open(a.prompts, encoding="utf-8") as fh:
        groups = json.load(fh)["groups"]
    jobs = [(g, p) for g in groups for p in g["prompts"] if not a.only or p["id"] in a.only]
    if a.only and len(jobs) != len(a.only):
        ap.error("unknown prompt id in --only")
    os.makedirs(os.path.join(a.out, "raw"), exist_ok=True)
    meta = {"agent": a.agent, "claude_version": claude_version(a.claude), "model_flag": a.model,
            "plugin_dirs": a.plugin_dir, "runs_per_prompt": a.runs, "cwd": a.cwd,
            "started": datetime.datetime.now().isoformat(timespec="seconds"),
            "isolation": "--setting-sources '' ; ENABLE_CLAUDEAI_MCP_SERVERS=false ; YONTU_DISABLE=1"}
    records, models = [], set()
    summary_path = os.path.join(a.out, "summary.json")
    for g, p in jobs:
        for i in range(1, a.runs + 1):
            raw = os.path.join(a.out, "raw", "%s-%d.jsonl" % (p["id"], i))
            r = run_once(a, p["text"], raw)
            models.update(r["models"])
            models.add(r["init"].get("model"))
            rec = {"group": g["id"], "prompt": p["id"], "run": i, "loaded": r["loaded"],
                   "category": classify(r["loaded"], g["expected"]),
                   "init_model": r["init"].get("model"), "models": r["models"],
                   "result_subtype": r["result"].get("subtype"),
                   "cost_usd": r["result"].get("total_cost_usd"),
                   "other_system": sorted(set(x for x in r["other_system"] if x)), "raw": raw}
            records.append(rec)
            print("%s %s #%d -> %s %s" % (g["id"], p["id"], i, rec["category"], r["loaded"]), file=sys.stderr)
            done = len(records) == len(jobs) * a.runs
            data = dict(meta, models=sorted(m for m in models if m), complete=done,
                        summary=summarize(records, [x for x in groups if any(x is j[0] for j in jobs)]),
                        records=records)
            tmp = summary_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
            os.replace(tmp, summary_path)
    print(summary_path)


if __name__ == "__main__":
    sys.exit(main())
