"""Automated evidence collection for PQP-6 Implementation review."""
from __future__ import annotations

import json

from common import ROOT, category_dir, run_cmd, write_environment_md

CATEGORY = "implementation"


def collect(version: str) -> dict:
    out = category_dir(version, CATEGORY) / "bundle" / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    write_environment_md(out / "environment.md")

    checks = {
        "plugin_tests": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/unit/test_plugins.py", "-q", "--tb=short"]
        ),
        "pipeline_stages": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/unit/pipeline/", "-q", "--tb=short"]
        ),
        "enterprise_modules": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/unit/enterprise/test_waved_modules.py", "-q", "--tb=short"]
        ),
    }

    src_count = len(list((ROOT / "src/venruk").rglob("*.py")))
    test_count = len(list((ROOT / "tests").rglob("test_*.py")))

    summary = {
        "category": CATEGORY,
        "checks": checks,
        "src_python_files": src_count,
        "test_files": test_count,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary
