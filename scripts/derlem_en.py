#!/usr/bin/env python3
"""Fetch the English calibration corpus from fixed git commits into a local folder.

Usage:
  scripts/derlem_en.py --cikti DIR [--liste docs/calibration/en-kaynaklar.tsv]
      clone each repository once (blobless, under DIR/.git-cache), cut each text,
      check its sha256 and write DIR/<register>/<id>.txt and DIR/manifest.tsv
  scripts/derlem_en.py --satir REPO COMMIT [PATH [LINES]]
      print the cut text's word count and sha256, to fill a new row of the list

The list holds no text: one row per text with the columns
id, register, repo, commit, path, lines, sha256, source, license, date, native.
An empty path means the commit message of that commit; lines is empty or "a-b" (1-based,
inclusive). The text is the file at that commit (or the message), lines cut, CRLF made LF,
with one final newline. sha256 is of those bytes. No third-party text enters the repository:
the list is committed, the corpus stays in DIR. Developer tool only; uses the network
(git clone), never part of the package.
"""
import argparse
import csv
import hashlib
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, "docs", "calibration", "en-kaynaklar.tsv")
COLUMNS = ("id", "register", "repo", "commit", "path", "lines", "sha256", "source", "license",
           "date", "native")
MANIFEST = ("path", "register", "lang", "source", "license", "date", "sha256", "native")


def _git(*args, **kw):
    return subprocess.check_output(("git",) + args, stderr=subprocess.DEVNULL, **kw)


def mirror(repo, cache):
    """A blobless bare clone of repo under cache, made once."""
    name = repo.rstrip("/").split("://", 1)[-1].replace("/", "__")
    dest = os.path.join(cache, name)
    if not os.path.isdir(dest):
        os.makedirs(cache, exist_ok=True)
        _git("clone", "-q", "--bare", "--filter=blob:none", repo, dest)
    return dest


def cut(raw, lines=""):
    """The text of a file or message: lines a-b kept, LF only, one final newline."""
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if lines:
        a, b = (int(x) for x in lines.split("-"))
        if a < 1 or a > b:
            raise ValueError("bad line range: %s" % lines)
        text = "\n".join(text.split("\n")[a - 1:b])
    return (text.strip("\n") + "\n").encode("utf-8")


def text_of(git_dir, commit, path="", lines=""):
    if not path:
        raw = _git("-C", git_dir, "log", "-1", "--format=%B", commit)
    else:
        raw = _git("-C", git_dir, "show", "%s:%s" % (commit, path))
    return cut(raw, lines)


def read_list(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if rows and set(COLUMNS) - set(rows[0]):
        raise ValueError("%s: missing columns: %s" % (path, ", ".join(sorted(set(COLUMNS) - set(rows[0])))))
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("%s: an id is listed twice" % path)
    return rows


def fetch(rows, out):
    cache, bad, manifest = os.path.join(out, ".git-cache"), [], []
    for row in rows:
        try:
            data = text_of(mirror(row["repo"], cache), row["commit"], row["path"], row["lines"])
        except (subprocess.CalledProcessError, UnicodeDecodeError, ValueError) as e:
            bad.append("%s: %s" % (row["id"], type(e).__name__))
            continue
        sha = hashlib.sha256(data).hexdigest()
        if sha != row["sha256"]:
            bad.append("%s: sha256 differs" % row["id"])
            continue
        rel = "%s/%s.txt" % (row["register"], row["id"])
        os.makedirs(os.path.join(out, row["register"]), exist_ok=True)
        with open(os.path.join(out, rel), "wb") as fh:
            fh.write(data)
        manifest.append([rel, row["register"], "en", row["source"], row["license"], row["date"],
                         sha, row["native"]])
    with io.open(os.path.join(out, "manifest.tsv"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\t".join(MANIFEST) + "\n")
        fh.writelines("\t".join(r) + "\n" for r in manifest)
    return len(manifest), bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--cikti", metavar="DIR", help="corpus folder, outside the repository")
    g.add_argument("--satir", nargs="+", metavar="ARG", help="REPO COMMIT [PATH [LINES]]")
    ap.add_argument("--liste", default=LIST, metavar="PATH", help="the source list")
    a = ap.parse_args(argv)
    if a.satir:
        if not 2 <= len(a.satir) <= 4:
            ap.error("--satir takes REPO COMMIT [PATH [LINES]]")
        repo, commit = a.satir[:2]
        path, lines = (a.satir[2:] + ["", ""])[:2]
        cache = os.path.join(os.path.expanduser("~"), ".cache", "yontu-derlem-en")
        data = text_of(mirror(repo, cache), commit, path, lines)
        print(len(data.decode("utf-8").split()), hashlib.sha256(data).hexdigest())
        return 0
    out = os.path.abspath(a.cikti)
    if out == ROOT or out.startswith(ROOT + os.sep):
        print("derlem_en: the corpus must stay outside the repository", file=sys.stderr)
        return 2
    n, bad = fetch(read_list(a.liste), out)
    print("%d texts written to %s" % (n, out))
    for b in bad:
        print("skipped", b, file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
