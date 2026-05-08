#!/usr/bin/env python3
"""
Backward-compatible entrypoint for the engineering dashboard.

Implementation lives in ``venruk_dashboard.py``. This shim keeps existing
references working (Makefile, docs, ``uv run python scripts/tech_debt_dashboard.py``).
"""

from __future__ import annotations

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().with_name("venruk_dashboard.py")), run_name="__main__")
