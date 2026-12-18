#!/usr/bin/env python3
"""Regenerate D365BATCH.ctmai.template.json and D365BATCH.ctmai."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    subprocess.check_call([sys.executable, str(HERE / "build_d365batch_template_from_ifa.py")])
    subprocess.check_call(["bash", str(HERE / "build-ctmai-batch.sh")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())