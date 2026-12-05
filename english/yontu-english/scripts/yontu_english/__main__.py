"""Entry point for `python3 -m yontu_english` and `python3 <skill>/scripts/yontu_english`."""
import os
import sys

if not __package__:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Source checkout: english/yontu-english/scripts/yontu_english -> skills/yontu/scripts.
# Prefer it over an installed yontu, as tests_en/ortak_en.py does. realpath, because
# install.sh links the skill folder. A copied or installed package has no sibling.
_sib = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                     "..", "..", "..", "..", "skills", "yontu", "scripts"))
if os.path.isdir(os.path.join(_sib, "yontu")):
    sys.path.insert(0, _sib)

from yontu_english.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
