#!/usr/bin/env python3
"""Regenerate CTMEVENT.ctmai from CTMEVENT.plugin.json (microfocus-style)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    subprocess.check_call([sys.executable, str(HERE / "build_ctmevent.py")])
    subprocess.check_call(["bash", str(HERE.parent / "scripts" / "build-dist.sh")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())