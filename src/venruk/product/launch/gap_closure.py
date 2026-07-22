"""P-10 Wave 5 — gap matrix closure and P0 debt register verification."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any

GAP_MATRIX_DOC = "docs/PRODUCTION_READINESS/BUILD_STATUS_GAP_MATRIX.md"
DEBT_DASHBOARD = "docs/engineering/TECH_DEBT_DASHBOARD.json"
EXCLUDED_TESTS = "docs/engineering/EXCLUDED_TESTS.md"


class DebtStatus(str, Enum):
    RESOLVED = "resolved"
    OPEN = "open"
    DEFERRED_POST_GA = "deferred_post_ga"


@dataclass(frozen=True)
class GapClosureCheck:
    check_id: str
    title: str
    evidence_path: str


@dataclass(frozen=True)
class DebtRegisterItem:
    debt_id: str
    title: str
    severity: str
    status: DebtStatus
    evidence_path: str | None = None
    source: str | None = None


GAP_CLOSURE_CHECKS: tuple[GapClosureCheck, ...] = (
    GapClosureCheck("GAP-01", "Gap matrix living doc", GAP_MATRIX_DOC),
    GapClosureCheck("GAP-02", "Live execution tracker", "docs/PRODUCTION_READINESS/01_LIVE_EXECUTION_STATUS.md"),
    GapClosureCheck("GAP-03", "P-00 sprint exit", "docs/PRODUCTION_READINESS/P-00/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-04", "P-01 sprint exit", "docs/PRODUCTION_READINESS/P-01/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-05", "P-02 sprint exit", "docs/PRODUCTION_READINESS/P-02/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-06", "P-03 sprint exit", "docs/PRODUCTION_READINESS/P-03/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-07", "P-04 sprint exit", "docs/PRODUCTION_READINESS/P-04/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-08", "P-05 sprint exit", "docs/PRODUCTION_READINESS/P-05/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-09", "P-06 wave 5 exit", "docs/PRODUCTION_READINESS/P-06/WAVE5_EXIT.md"),
    GapClosureCheck("GAP-10", "P-07 sprint exit", "docs/PRODUCTION_READINESS/P-07/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-11", "P-08 sprint exit", "docs/PRODUCTION_READINESS/P-08/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-12", "P-09 sprint exit", "docs/PRODUCTION_READINESS/P-09/SPRINT_EXIT.md"),
    GapClosureCheck("GAP-13", "Postgres index layer", "tests/unit/store/test_postgres_indexes.py"),
    GapClosureCheck("GAP-14", "Blocking security gate", ".github/workflows/security-gate.yml"),
    GapClosureCheck("GAP-15", "Backup restore drill", "scripts/backup/run_restore_drill.sh"),
    GapClosureCheck("GAP-16", "Excluded tests register", EXCLUDED_TESTS),
    GapClosureCheck("GAP-17", "Tech debt dashboard", DEBT_DASHBOARD),
    GapClosureCheck("GAP-18", "P-10 GA checklist module", "src/venruk/product/launch/ga_checklist.py"),
    GapClosureCheck("GAP-19", "P-10 visual regression module", "src/venruk/product/launch/visual_regression.py"),
    GapClosureCheck("GAP-20", "P-10 PyPI packaging module", "src/venruk/product/launch/pypi_packaging.py"),
    GapClosureCheck("GAP-21", "P-10 release playbook module", "src/venruk/product/launch/release_playbook.py"),
)

P0_DEBT_REGISTER: tuple[DebtRegisterItem, ...] = (
    DebtRegisterItem(
        "DEBT-P0-001",
        "Procurement gate tests (B-01)",
        "P0",
        DebtStatus.RESOLVED,
        "docs/PRODUCTION_READINESS/P-00/SPRINT_EXIT.md",
        "01_LIVE_EXECUTION_STATUS.md",
    ),
    DebtRegisterItem(
        "DEBT-P0-002",
        "RFP scorecard below target (B-02)",
        "P0",
        DebtStatus.RESOLVED,
        "docs/PRODUCTION_READINESS/P-00/SPRINT_EXIT.md",
        "01_LIVE_EXECUTION_STATUS.md",
    ),
    DebtRegisterItem(
        "DEBT-P0-003",
        "Full pytest suite not green (B-03)",
        "P0",
        DebtStatus.RESOLVED,
        "docs/PRODUCTION_READINESS/P-00/SPRINT_EXIT.md",
        "01_LIVE_EXECUTION_STATUS.md",
    ),
    DebtRegisterItem(
        "DEBT-P0-004",
        "Postgres index layer NotImplemented",
        "P0",
        DebtStatus.RESOLVED,
        "tests/unit/store/test_postgres_indexes.py",
        "BUILD_STATUS_GAP_MATRIX.md §6",
    ),
    DebtRegisterItem(
        "DEBT-P0-005",
        "Production OIDC / JWKS profile",
        "P0",
        DebtStatus.RESOLVED,
        "src/venruk/saas/oidc_production.py",
        "P-08/SPRINT_EXIT.md",
    ),
    DebtRegisterItem(
        "DEBT-P0-006",
        "Blocking CI security gate (Critical/High)",
        "P0",
        DebtStatus.RESOLVED,
        ".github/workflows/security-gate.yml",
        "P-07/SPRINT_EXIT.md",
    ),
    DebtRegisterItem(
        "DEBT-P1-001",
        "Full-repo Ruff lint burn-down (B-04)",
        "P1",
        DebtStatus.DEFERRED_POST_GA,
        "docs/engineering/TECH_DEBT_DASHBOARD.json",
        "01_LIVE_EXECUTION_STATUS.md",
    ),
    DebtRegisterItem(
        "DEBT-P1-002",
        "PyPI Alpha classifier (B-05)",
        "P1",
        DebtStatus.DEFERRED_POST_GA,
        "src/venruk/product/launch/pypi_packaging.py",
        "GA cut at 1.0.0",
    ),
    DebtRegisterItem(
        "DEBT-P1-003",
        "SAML SSO",
        "P1",
        DebtStatus.DEFERRED_POST_GA,
        "docs/PRODUCTION_READINESS/99_MASTER_PRODUCTION_SPRINT_PLAN.md",
        "G-14 post-GA",
    ),
    DebtRegisterItem(
        "DEBT-P1-004",
        "Live Stripe billing",
        "P1",
        DebtStatus.DEFERRED_POST_GA,
        "docs/enterprise/BILLING_PRODUCTION_READINESS.md",
        "BUILD_STATUS_GAP_MATRIX.md §4",
    ),
    DebtRegisterItem(
        "DEBT-P1-005",
        "SOC 2 Type II certificate",
        "P1",
        DebtStatus.DEFERRED_POST_GA,
        "docs/enterprise/TRUST_CENTER.md",
        "GRC calendar 2027-Q1",
    ),
)


def gap_closure_manifest() -> dict[str, Any]:
    return {
        "schema": "gap-closure/1.0",
        "source_doc": GAP_MATRIX_DOC,
        "sprint_exits": "P-00 … P-09 + P-06 WAVE5",
        "check_count": len(GAP_CLOSURE_CHECKS),
    }


def p0_debt_register_manifest() -> dict[str, Any]:
    rows = [asdict(item) for item in P0_DEBT_REGISTER]
    for row in rows:
        row["status"] = row["status"].value if isinstance(row["status"], DebtStatus) else row["status"]
    return {
        "schema": "p0-debt-register/1.0",
        "items": rows,
        "total_items": len(rows),
    }


def _assess_path_checks(project_root: Path, checks: tuple[GapClosureCheck, ...]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for check in checks:
        present = (project_root / check.evidence_path).exists()
        rows.append({**asdict(check), "present": present})
    passed = sum(1 for row in rows if row["present"])
    total = len(rows)
    return {
        "checks": rows,
        "passed": passed,
        "total": total,
        "all_pass": passed == total,
    }


def verify_gap_matrix_closure(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    return _assess_path_checks(root, GAP_CLOSURE_CHECKS)


def verify_p0_debt_register(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows: list[dict[str, Any]] = []
    for item in P0_DEBT_REGISTER:
        row = asdict(item)
        row["status"] = item.status.value
        if item.evidence_path and item.status is DebtStatus.RESOLVED:
            row["evidence_present"] = (root / item.evidence_path).exists()
        else:
            row["evidence_present"] = None
        rows.append(row)

    p0_open = [row for row in rows if row["severity"] == "P0" and row["status"] == DebtStatus.OPEN.value]
    p0_resolved = [row for row in rows if row["severity"] == "P0" and row["status"] == DebtStatus.RESOLVED.value]
    p1_deferred = [
        row for row in rows if row["severity"] == "P1" and row["status"] == DebtStatus.DEFERRED_POST_GA.value
    ]
    resolved_evidence_ok = all(row.get("evidence_present") for row in rows if row.get("evidence_present") is not None)
    return {
        "items": rows,
        "p0_open_count": len(p0_open),
        "p0_resolved_count": len(p0_resolved),
        "p1_deferred_count": len(p1_deferred),
        "zero_p0_open": len(p0_open) == 0,
        "resolved_evidence_ok": resolved_evidence_ok,
    }


def assess_gap_debt_gate(project_root: Path | str) -> dict[str, Any]:
    gap = verify_gap_matrix_closure(project_root)
    debt = verify_p0_debt_register(project_root)
    gap_debt_gate_pass = gap["all_pass"] and debt["zero_p0_open"] and debt["resolved_evidence_ok"]
    return {
        "schema": "gap-debt-gate/1.0",
        "gap_closure_manifest": gap_closure_manifest(),
        "p0_debt_register": debt,
        "gap_matrix_closure": gap,
        "zero_p0_at_ga": debt["zero_p0_open"],
        "gap_debt_gate_pass": gap_debt_gate_pass,
        "ga_declaration_ready": False,
        "note": "P1 items triaged to post-GA backlog; GA cut still requires manual sign-offs from Wave 4",
    }
