#!/usr/bin/env python3
"""Regenerate CTMEVENT.ctmai.template.json and CTMEVENT.ctmai from IFADF.1.0.08 reference."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    subprocess.check_call([sys.executable, str(HERE / "build_ctmevent_template_from_ifa.py")])
    subprocess.check_call([str(HERE / "build-ctmai.sh")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())