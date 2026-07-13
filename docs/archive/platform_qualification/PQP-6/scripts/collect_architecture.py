"""Automated evidence collection for PQP-6 Architecture review."""
from __future__ import annotations

import json
from pathlib import Path

from common import ROOT, category_dir, run_cmd, write_environment_md

CATEGORY = "architecture"


def collect(version: str) -> dict:
    out = category_dir(version, CATEGORY) / "bundle" / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    write_environment_md(out / "environment.md")

    checks = {
        "platform_boundary_tests": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/unit/platform/core/", "-q", "--tb=short"]
        ),
        "pipeline_integration": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/integration/test_intelligence_pipeline.py", "-q", "--tb=short"]
        ),
    }

    refs = []
    for rel in (
        "docs/architecture/00-platform/PLATFORM_STATUS.md",
        "docs/architecture/00-platform/PHASE_STATUS.md",
        "docs/architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md",
    ):
        p = ROOT / rel
        refs.append({"path": rel, "exists": p.exists(), "lines": len(p.read_text().splitlines()) if p.exists() else 0})

    summary = {"category": CATEGORY, "checks": checks, "frozen_doc_refs": refs}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    for name, result in checks.items():
        (out / f"{name}.stdout.txt").write_text(result.get("stdout", ""), encoding="utf-8")
        (out / f"{name}.stderr.txt").write_text(result.get("stderr", ""), encoding="utf-8")
    return summary
