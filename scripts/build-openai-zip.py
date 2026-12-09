#!/usr/bin/env python3
"""Build the OpenAI "skills only" zip of yontu-lite (docs/PUBLISHING.md, OpenAI plugin directory).

    python3 scripts/build-openai-zip.py [OUT.zip]    (default: dist/yontu-lite-openai.zip)

Reads plugins/yontu-lite and never changes it. The zip keeps .claude-plugin/plugin.json,
the icon, LICENSE and skills/; it leaves out the root plugin.json and README.md. In
SKILL.md the linter path through ${CLAUDE_SKILL_DIR} becomes scripts/yontu, run from the skill folder.
Members are real files (links are followed), sorted, with a fixed timestamp.
"""
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "plugins", "yontu-lite")
SKILL_MD = "skills/yontu/SKILL.md"
KEEP = [".claude-plugin/plugin.json", ".claude-plugin/icon.png", "LICENSE"]
OLD = ('`Y` means `python3 "${CLAUDE_SKILL_DIR}/scripts/yontu"` (or `yontu` on `PATH`). Type it in\n'
       'full each time; never set a shell variable. If none runs, use the manual gate below.')
# A fresh ChatGPT or Codex install has no `yontu` on PATH, so the fallback goes too.
# Python resolves a relative script path from the working directory, not from SKILL.md.
NEW = ('`Y` means `python3 scripts/yontu`, run from the folder that holds this SKILL.md, or\n'
       '`python3` with the full path to that `scripts/yontu`. Type it in full each time; never set a\n'
       'shell variable. If it does not run, use the manual gate below.')
STAMP = (1980, 1, 1, 0, 0, 0)


def members():
    """(archive name, absolute path) pairs, sorted."""
    out = [(rel, os.path.join(SRC, rel)) for rel in KEEP]
    for cur, dirs, names in os.walk(os.path.join(SRC, "skills"), followlinks=True):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.endswith(".egg-info")]
        for n in names:
            if n.endswith(".pyc"):
                continue
            path = os.path.join(cur, n)
            out.append((os.path.relpath(path, SRC).replace(os.sep, "/"), path))
    return sorted(out)


def build(dest):
    with open(os.path.join(SRC, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
        if not json.load(fh).get("description", "").strip():
            sys.exit("plugin.json has no description")
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, path in members():
            with open(path, "rb") as fh:  # open() follows links, so the zip holds real files
                data = fh.read()
            if name == SKILL_MD:
                text = data.decode("utf-8")
                if text.count(OLD) != 1:
                    sys.exit("SKILL.md: the linter line changed; update OLD in " + __file__)
                data = text.replace(OLD, NEW).encode("utf-8")
            if b"${CLAUDE_SKILL_DIR}" in data or b"${CLAUDE_PLUGIN_ROOT}" in data:
                sys.exit(name + ": still uses a Claude path variable")
            info = zipfile.ZipInfo(name, STAMP)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
    return dest


if __name__ == "__main__":
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1].startswith("-")):
        sys.exit(__doc__)
    print(build(sys.argv[1] if len(sys.argv) == 2 else os.path.join(ROOT, "dist", "yontu-lite-openai.zip")))
