"""yontu-english: English writing linter (AI tells, style, wordy phrasing).

Stdlib only. No network at runtime. Imports from yontu only the names in
contracts/README.md; tests_en/test_paket.py checks that.
"""
__version__ = "0.10.0"  # x-release-please-version
REQUIRED_SEAM = 1  # the yontu SEAM_API this package is written against

try:
    from yontu import SEAM_API as _SEAM
except ModuleNotFoundError:
    # scripts/yontu is a plain text file on a clone without symlinks (core.symlinks=false):
    # use the sibling skills/yontu/scripts of a source checkout, else let the plain error through.
    import os as _os
    import sys as _sys
    _sib = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.realpath(__file__)),
                                           "..", "..", "..", "..", "skills", "yontu", "scripts"))
    if not _os.path.isdir(_os.path.join(_sib, "yontu")):
        raise
    _sys.path.insert(0, _sib)
    from yontu import SEAM_API as _SEAM
except ImportError:  # yontu before 0.4.0 has no SEAM_API
    _SEAM = None

if _SEAM != REQUIRED_SEAM:
    _upgrade = "yontu-english" if _SEAM is not None and _SEAM > REQUIRED_SEAM else "yontu"
    raise ImportError("yontu-english %s needs yontu with SEAM_API %d, but the installed yontu has "
                      "SEAM_API %s. Upgrade %s." % (__version__, REQUIRED_SEAM, _SEAM, _upgrade))
