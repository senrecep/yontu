"""yontu-english: English writing linter (AI tells, style, wordy phrasing).

Stdlib only. No network at runtime. Imports from yontu only the names in
contracts/README.md; tests_en/test_paket.py checks that.
"""
__version__ = "0.0.0"  # x-release-please-version
REQUIRED_SEAM = 1  # the yontu SEAM_API this package is written against

try:
    from yontu import SEAM_API as _SEAM
except ModuleNotFoundError:  # no yontu at all: let the plain error through
    raise
except ImportError:  # yontu before 0.4.0 has no SEAM_API
    _SEAM = None

if _SEAM != REQUIRED_SEAM:
    _upgrade = "yontu-english" if _SEAM is not None and _SEAM > REQUIRED_SEAM else "yontu"
    raise ImportError("yontu-english %s needs yontu with SEAM_API %d, but the installed yontu has "
                      "SEAM_API %s. Upgrade %s." % (__version__, REQUIRED_SEAM, _SEAM, _upgrade))
