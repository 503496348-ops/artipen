#!/usr/bin/env python3
"""Unified CLI for artipen. Delegates to artipen.cli."""
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from artipen.cli import main as _main  # noqa: E402



def main() -> None:
    """Entry point."""
    _main()


if __name__ == '__main__':
    main()
