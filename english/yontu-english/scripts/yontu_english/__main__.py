"""Entry point for `python3 -m yontu_english` and `python3 <skill>/scripts/yontu_english`."""
import importlib.util
import os
import sys

if not __package__:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if importlib.util.find_spec("yontu") is None:
    # Source checkout: english/yontu-english/scripts/yontu_english -> skills/yontu/scripts.
    # realpath, because install.sh links the skill folder. A copied skill has no sibling.
    _here = os.path.dirname(os.path.realpath(__file__))
    sys.path.append(os.path.join(_here, "..", "..", "..", "..", "skills", "yontu", "scripts"))

from yontu_english.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
