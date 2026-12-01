#!/usr/bin/env python3
import pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
subprocess.run([sys.executable, str(HERE / "build_mule_template_from_ifa.py")], check=True)
subprocess.run(["bash", str(HERE / "build-ctmai.sh")], check=True, cwd=HERE)
print("OK:", HERE / "MULE.ctmai")
