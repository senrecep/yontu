"""yontu: Turkish writing linter (TDK spelling, AI tells, genre style, concision).

Stdlib only. No network at runtime.
"""
from . import engine as _engine
from . import fidelity as _fidelity
from . import metrics as _metrics
from . import profiller as _profiller

__version__ = "0.10.0"  # x-release-please-version
SEAM_API = 1  # names other packages may import: contracts/README.md
__all__ = ["lint", "fix", "compare", "stats", "profiles", "lang_report", "__version__"]


def lint(text, register=None, tur=None, config=None, lang_report=False):
    """Lint text. Returns {"register", "tur", "detected_by", "words", "sentences", "findings"},
    and "lang_report" too when lang_report=True."""
    return _engine.lint(text, register=register, tur=tur, config=config, lang_report=lang_report)


def fix(text, register=None, tur=None, config=None):
    """Apply safe tdk autofixes. Returns the fixed text."""
    return _engine.fix(text, register=register, tur=tur, config=config)


def compare(old, new):
    """Fidelity gate. Returns {"findings", "errors", "warnings"}."""
    return _fidelity.compare(old, new)


def stats(text, register=None, tur=None):
    """Sentence length, readability and density figures."""
    return _metrics.stats(text, register=register, tur=tur)


def profiles():
    """All tür profiles keyed by id."""
    return _profiller.profiles()


def lang_report(text):
    """Language of each sentence and the masked regions, without running any rule.
    Returns {"contract", "backend", "spans", "protected"} (see docs/lang-report.md)."""
    return _engine.lang_report(text)
