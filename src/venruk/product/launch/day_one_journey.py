"""P-09 Wave 1 — Day-One customer journey manifest and verification."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DayOneStep:
    minute: int
    title: str
    customer_action: str
    evidence_path: str | None = None


DAY_ONE_STEPS: tuple[DayOneStep, ...] = (
    DayOneStep(0, "Discover Venruk", "Customer discovers product", "README.md"),
    DayOneStep(5, "Install CLI", "Install from PyPI or install.sh", "install.sh"),
    DayOneStep(8, "Create account", "Sign up / OIDC login", "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md"),
    DayOneStep(10, "Connect repository", "GitHub App or CLI scan", "src/venruk/dashboard/routes/github_app_routes.py"),
    DayOneStep(15, "Repository analyzed", "First scan completes", "src/venruk/dashboard/routes/workspace_scans_routes.py"),
    DayOneStep(25, "Blueprint generated", "Knowledge blueprint available", "src/venruk/product/knowledge/blueprint_engine.py"),
    DayOneStep(30, "Repository passport", "Passport artifact generated", "src/venruk/product/knowledge/passport.py"),
    DayOneStep(35, "Engineering dashboard", "Workspace opens", "src/venruk/dashboard/routes/workspace_routes.py"),
    DayOneStep(45, "First fix suggested", "Execution queue shows remediation", "src/venruk/dashboard/routes/execution_routes.py"),
    DayOneStep(60, "First value", "Customer confirms usefulness", "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md"),
)

DAY_ONE_SUCCESS_CRITERIA: dict[str, int] = {
    "time_to_first_value_minutes": 15,
    "time_to_first_blueprint_minutes": 20,
    "time_to_first_report_minutes": 25,
    "time_to_first_delight_minutes": 30,
}


def day_one_manifest() -> dict[str, Any]:
    return {
        "schema": "day-one-journey/1.0",
        "mission": "First hour customer experience — stranger to first value",
        "success_criteria": DAY_ONE_SUCCESS_CRITERIA,
        "steps": [asdict(step) for step in DAY_ONE_STEPS],
    }


def verify_day_one_evidence(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    missing: list[str] = []
    present: list[str] = []
    for step in DAY_ONE_STEPS:
        if step.evidence_path is None:
            continue
        path = root / step.evidence_path
        if path.exists():
            present.append(step.evidence_path)
        else:
            missing.append(step.evidence_path)
    total = sum(1 for step in DAY_ONE_STEPS if step.evidence_path)
    verified = len(present)
    return {
        "schema": "day-one-verification/1.0",
        "steps_total": len(DAY_ONE_STEPS),
        "evidence_total": total,
        "evidence_present": verified,
        "evidence_missing": missing,
        "all_evidence_present": len(missing) == 0,
        "coverage_ratio": round(verified / total, 4) if total else 1.0,
    }
