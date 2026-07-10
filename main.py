#!/usr/bin/env python3
"""
Root-level launcher for Kardo++.

This lets you run:

    python main.py examples/hello.kpp

from the project root. It simply delegates to `kardopp.main.main`,
after making sure this directory is on `sys.path` so the `kardopp`
package can be imported regardless of the current working directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kardopp.main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv))
