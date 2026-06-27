#!/usr/bin/env python3
"""Prepare PQP-6 Implementation category only. See run_pqp6.py for full workflow."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    version = sys.argv[1] if len(sys.argv) > 1 else "v2"
    script = Path(__file__).resolve().parent / "run_pqp6.py"
    raise SystemExit(subprocess.call([sys.executable, str(script), "prepare", "--category", "implementation", "--version", version]))
