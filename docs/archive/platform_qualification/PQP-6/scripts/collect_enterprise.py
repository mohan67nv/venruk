"""Automated evidence collection for PQP-6 Enterprise / CTO review."""
from __future__ import annotations

import json
from pathlib import Path

from common import PQP6_ROOT, ROOT, category_dir, run_cmd, write_environment_md

CATEGORY = "enterprise"


def collect(version: str) -> dict:
    out = category_dir(version, CATEGORY) / "bundle" / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    write_environment_md(out / "environment.md")

    checks = {
        "workflow_e2e": run_cmd(
            [str(ROOT / ".venv/bin/python"), "-m", "pytest", "tests/integration/phase5/test_p55_e2e_workflow.py", "-q", "--tb=short"]
        ),
        "capability_inventory": run_cmd(
            [
                str(ROOT / ".venv/bin/python"),
                "-c",
                "from venruk.platform.capability_inventory import build_capability_inventory; "
                "import json; print(json.dumps([e.__dict__ for e in build_capability_inventory()], indent=2, default=str))",
            ]
        ),
    }

    competitive = PQP6_ROOT.parent / "PQP_COMPETITIVE_MATRIX.md"
    repo_matrix = PQP6_ROOT.parent / "PQP_REPOSITORY_MATRIX.md"

    summary = {
        "category": CATEGORY,
        "checks": checks,
        "refs": {
            "competitive_matrix": competitive.exists(),
            "repository_matrix": repo_matrix.exists(),
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    if checks["capability_inventory"]["stdout"]:
        (out / "capabilities.json").write_text(checks["capability_inventory"]["stdout"], encoding="utf-8")
    return summary
