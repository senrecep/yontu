"""Command line: `yontu-english --version`. The lint, compare and stats commands come later."""
import argparse

from . import __version__


def main(argv=None):
    p = argparse.ArgumentParser(prog="yontu-english",
                                description="English writing linter (AI tells, style, wordy phrasing).")
    p.add_argument("--version", action="version", version="yontu-english " + __version__)
    p.parse_args(argv)
    p.print_help()
    return 0
