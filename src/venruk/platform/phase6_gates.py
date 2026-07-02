"""Phase 6 architecture gate verification — P10-S4 / MRP-13."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Phase6GateResult:
    gate_id: str
    name: str
    passed: bool
    evidence: str
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "name": self.name,
            "passed": self.passed,
            "evidence": self.evidence,
            "detail": self.detail,
        }


def _exists(path: str) -> bool:
    return Path(path).exists()


def verify_phase6_gates(*, repo_root: Path | None = None) -> list[Phase6GateResult]:
    """Verify 7 Phase 6 architecture gates (AR-P6-G1…G7)."""
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"

    checks: list[tuple[str, str, bool, str, str]] = [
        (
            "G1",
            "Execution Architecture Gate",
            _exists(src / "app" / "job_contracts.py")
            and _exists(src / "app" / "job_orchestrator.py")
            and _exists(docs / "adr" / "ADR-013-job-orchestration-seam.md"),
            "job_contracts.py + job_orchestrator.py + ADR-013",
            "Job/queue tenant contracts defined",
        ),
        (
            "G2",
            "Capability Governance Gate",
            _exists(docs / "architecture" / "CAPABILITY_TAXONOMY_RFC.md")
            and _exists(src / "platform" / "capability_inventory.py"),
            "CAPABILITY_TAXONOMY_RFC.md + capability_inventory.py",
            "Inventory names vs stable taxonomy",
        ),
        (
            "G3",
            "Service Boundary Gate",
            _exists(src / "app" / "workspace_service.py")
            and _exists(docs / "architecture" / "03-integration" / "SERVICE_BOUNDARY.md"),
            "WorkspaceService + SERVICE_BOUNDARY.md",
            "Product-facing service seam documented",
        ),
        (
            "G4",
            "Store Scale Gate",
            _exists(src / "store" / "tenant_router.py")
            and _exists(docs / "adr" / "ADR-010-store-indexes.md"),
            "tenant_router.py + ADR-010",
            "Tenant routing and index contracts",
        ),
        (
            "G5",
            "Marketplace Gate",
            _exists(src / "plugins" / "loader.py")
            and _exists(docs / "adr" / "ADR-006-gen5-boundary.md"),
            "plugin loader trust + ADR-006",
            "Plugin trust / Gen5 quarantine",
        ),
        (
            "G6",
            "Runtime Context Gate",
            _exists(src / "workspace" / "runtime.py")
            and _exists(src / "integrations" / "runtime" / "correlation.py"),
            "workspace/runtime.py + runtime/correlation.py",
            "Provider-neutral runtime correlation",
        ),
        (
            "G7",
            "Status Governance Gate",
            _exists(docs / "platform_qualification" / "PQP_MASTER_REMEDIATION_PLAN.md")
            and _exists(docs / "ROADMAP.md"),
            "PQP_MASTER_REMEDIATION_PLAN.md + ROADMAP.md",
            "Authoritative lifecycle docs reconciled",
        ),
    ]

    return [
        Phase6GateResult(gate_id=g, name=n, passed=p, evidence=e, detail=d)
        for g, n, p, e, d in checks
    ]


def all_gates_pass(results: list[Phase6GateResult] | None = None) -> bool:
    items = results if results is not None else verify_phase6_gates()
    return all(r.passed for r in items)


def gates_report_dict(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_phase6_gates(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    return {
        "schema": "phase6-gates/1.0",
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "gates": [r.to_dict() for r in results],
    }
