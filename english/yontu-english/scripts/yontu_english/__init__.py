"""yontu-english: English writing linter (AI tells, style, wordy phrasing).

Stdlib only. No network at runtime. Imports from yontu only the names in
contracts/README.md; tests_en/test_paket.py checks that.
"""
__version__ = "0.0.0"  # x-release-please-version
REQUIRED_SEAM = 1  # the yontu SEAM_API this package is written against

try:
    from yontu import SEAM_API as _SEAM, __version__ as _YONTU_VERSION
except ModuleNotFoundError:
    raise
except ImportError:  # yontu before 0.4.0 has no SEAM_API
    _SEAM, _YONTU_VERSION = None, "older than 0.4.0"

if _SEAM != REQUIRED_SEAM:
    _upgrade = "yontu-english" if _SEAM is not None and _SEAM > REQUIRED_SEAM else "yontu"
    raise ImportError("yontu-english %s needs yontu with SEAM_API %d, but yontu %s has SEAM_API %s. "
                      "Upgrade %s." % (__version__, REQUIRED_SEAM, _YONTU_VERSION, _SEAM, _upgrade))
