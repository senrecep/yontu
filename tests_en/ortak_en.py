"""Shared paths and loaders for the English suite. Named ortak_en, not ortak, so it never
clashes with tests/ortak.py in sys.modules when both suites run in one process."""
import importlib.util
import io
import os
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)
EN = os.path.join(ROOT, "english", "yontu-english")
SCRIPTS = os.path.join(EN, "scripts")
PKG = os.path.join(SCRIPTS, "yontu_english")
TR_SCRIPTS = os.path.join(ROOT, "skills", "yontu", "scripts")
CONTRACTS = os.path.join(ROOT, "contracts")
FIX = os.path.join(TESTS, "fixtures")

for _p in (TR_SCRIPTS, SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

_spec = importlib.util.spec_from_file_location("contracts_check", os.path.join(CONTRACTS, "check.py"))
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

import yontu  # noqa: E402,F401
import yontu_english  # noqa: E402,F401


def read(*parts):
    with io.open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def contract_table(heading):
    """Rows of the first table under '## heading' in contracts/README.md, code ticks removed."""
    body = read("contracts", "README.md").split("\n## " + heading + "\n", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in body.split("\n") if l.startswith("|")][2:]
    return [[c.strip().strip("`") for c in r.strip("|").split("|")] for r in rows]


def version(v):
    return tuple(int(x) for x in v.split("."))
