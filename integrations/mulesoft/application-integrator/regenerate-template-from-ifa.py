#!/usr/bin/env python3
"""Regenerate MULE.ctmai from IFA references."""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]

subprocess.run([sys.executable, str(HERE / "build_mule_transplant_aaf.py")], check=True)
subprocess.run(["bash", str(HERE / "build-ctmai.sh")], check=True, cwd=HERE)
print("OK:", HERE / "MULE.ctmai")