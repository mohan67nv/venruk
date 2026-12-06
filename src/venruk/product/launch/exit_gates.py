"""P-09 Wave 5 — GA checklist and PR/PV exit gate assessment."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ExitGateCheck:
    gate_id: str
    title: str
    evidence_path: str


G23_PR_VELOCITY_CHECKS: tuple[ExitGateCheck, ...] = (
    ExitGateCheck("PR-01", "GitHub App install path documented", "docs/PRODUCTION_READINESS/P-08/SPRINT_EXIT.md"),
    ExitGateCheck("PR-02", "GitHub App webhook BFF", "src/venruk/dashboard/routes/github_app_routes.py"),
    ExitGateCheck("PR-03", "Tier gate on GitHub handler", "src/venruk/integrations/github_app/handler.py"),
)

PV04_EXECUTIVE_ARTIFACT_CHECKS: tuple[ExitGateCheck, ...] = (
    ExitGateCheck("PV-04-01", "Passport generator", "src/venruk/product/knowledge/passport.py"),
    ExitGateCheck("PV-04-02", "Blueprint engine", "src/venruk/product/knowledge/blueprint_engine.py"),
    ExitGateCheck("PV-04-03", "Executive reports", "src/venruk/product/knowledge/reports.py"),
    ExitGateCheck("PV-04-04", "Grade milestone trigger stub", "src/venruk/product/launch/executive_artifacts.py"),
)

GA_P09_CHECKS: tuple[ExitGateCheck, ...] = (
    ExitGateCheck("GA-DOC", "Day-One journey doc", "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md"),
    ExitGateCheck("GA-CHK", "GA checklist", "docs/PRODUCTION_READINESS/06_GA_CHECKLIST.md"),
    ExitGateCheck("GA-TRUST", "Trust center", "docs/enterprise/TRUST_CENTER.md"),
    ExitGateCheck("GA-RELEASE", "Production release workflow", ".github/workflows/production-release.yml"),
)


def _assess_checks(project_root: Path, checks: tuple[ExitGateCheck, ...]) -> dict[str, Any]:
    root = project_root.resolve()
    rows: list[dict[str, Any]] = []
    for check in checks:
        present = (root / check.evidence_path).exists()
        rows.append({**asdict(check), "present": present})
    passed = sum(1 for row in rows if row["present"])
    return {
        "checks": rows,
        "passed": passed,
        "total": len(rows),
        "all_pass": passed == len(rows),
    }


def assess_exit_gates(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root)
    g23 = _assess_checks(root, G23_PR_VELOCITY_CHECKS)
    pv04 = _assess_checks(root, PV04_EXECUTIVE_ARTIFACT_CHECKS)
    ga = _assess_checks(root, GA_P09_CHECKS)
    return {
        "schema": "launch-exit-gates/1.0",
        "g23_pr_velocity": g23,
        "pv04_executive_artifacts": pv04,
        "ga_p09_checklist": ga,
        "g23_closed": g23["all_pass"],
        "pv04_demo_ready": pv04["all_pass"],
        "ga_p09_ready": ga["all_pass"],
        "p09_signoff_ready": g23["all_pass"] and pv04["all_pass"] and ga["all_pass"],
    }
