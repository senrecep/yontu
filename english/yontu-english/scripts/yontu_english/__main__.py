"""Entry point for `python3 -m yontu_english` and `python3 <skill>/scripts/yontu_english`."""
import os
import sys

if not __package__:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# scripts/yontu links to skills/yontu/scripts/yontu, so the scripts folder already holds yontu.
from yontu_english.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
