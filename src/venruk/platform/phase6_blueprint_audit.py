"""P6-17 — reject-first audit vs PHASE6_ARCH_BLUEPRINT.md."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.phase6_gates import all_gates_pass, verify_phase6_gates
from venruk.platform.rfp_scorecard import RFP_TARGET_PCT, compute_rfp_scorecard


@dataclass(frozen=True)
class BlueprintOmission:
    omission_id: str
    section: str
    requirement: str
    evidence: str
    sprint: str
    present: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "omission_id": self.omission_id,
            "section": self.section,
            "requirement": self.requirement,
            "evidence": self.evidence,
            "sprint": self.sprint,
            "present": self.present,
        }


def _json_status(path: Path, *, key: str = "status", expected: str = "passed") -> bool:
    if not path.is_file():
        return False
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get(key) == expected:
        return True
    return payload.get("gate_pass") is True


def _exists(path: Path) -> bool:
    return path.is_file()


def audit_phase6_blueprint(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Audit repository artifacts against frozen Phase 6 blueprint contracts."""
    root = Path(repo_root or ".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    phase6 = docs / "architecture" / "03-integration" / "phase6"
    evidence = phase6 / "evidence"

    rfp = compute_rfp_scorecard(repo_root=root)
    gates_ok = all_gates_pass(verify_phase6_gates(repo_root=root))

    checks: list[BlueprintOmission] = [
        BlueprintOmission(
            "BP-001",
            "Seams",
            "WorkspaceService entry seam (ADR-012)",
            str(src / "app" / "workspace_service.py"),
            "MRP-12",
            _exists(src / "app" / "workspace_service.py"),
        ),
        BlueprintOmission(
            "BP-002",
            "Seams",
            "Job orchestration contracts (ADR-013)",
            str(src / "app" / "job_orchestrator.py"),
            "MRP-13",
            _exists(src / "app" / "job_orchestrator.py")
            and _exists(src / "app" / "job_contracts.py")
            and _exists(docs / "adr" / "ADR-013-job-orchestration-seam.md"),
        ),
        BlueprintOmission(
            "BP-003",
            "Seams",
            "Tenant routing (ADR-010)",
            str(src / "store" / "tenant_router.py"),
            "MRP-11",
            _exists(src / "store" / "tenant_router.py")
            and _exists(docs / "adr" / "ADR-010-store-indexes.md"),
        ),
        BlueprintOmission(
            "BP-004",
            "Deployable cells",
            "DEPLOYABLE_CELLS architecture doc",
            str(docs / "architecture" / "DEPLOYABLE_CELLS.md"),
            "P6-4",
            _exists(docs / "architecture" / "DEPLOYABLE_CELLS.md"),
        ),
        BlueprintOmission(
            "BP-005",
            "Gates",
            "7/7 Phase 6 architecture gates PASS",
            str(src / "platform" / "phase6_gates.py"),
            "MRP-13",
            gates_ok,
        ),
        BlueprintOmission(
            "BP-006",
            "Scale",
            "2000-repo fleet proof",
            str(evidence / "p6-5-fleet-2000-proof.json"),
            "P6-5",
            _json_status(evidence / "p6-5-fleet-2000-proof.json"),
        ),
        BlueprintOmission(
            "BP-007",
            "Scale",
            "Monorepo sub-5min benchmark gate",
            str(evidence / "p6-2-monorepo-benchmark.json"),
            "P6-2",
            _json_status(evidence / "p6-2-monorepo-benchmark.json"),
        ),
        BlueprintOmission(
            "BP-008",
            "SaaS workers",
            "Worker queue separable from API",
            str(evidence / "p6-4-worker-queue-report.json"),
            "P6-4",
            _json_status(evidence / "p6-4-worker-queue-report.json"),
        ),
        BlueprintOmission(
            "BP-009",
            "Residency",
            "GDPR erasure at scale benchmark",
            str(evidence / "p6-6-gdpr-erasure-benchmark.json"),
            "P6-6",
            _json_status(evidence / "p6-6-gdpr-erasure-benchmark.json"),
        ),
        BlueprintOmission(
            "BP-010",
            "Marketplace",
            "Signed manifests + connector certification",
            str(evidence / "p6-7-marketplace-certification.json"),
            "P6-7",
            _json_status(evidence / "p6-7-marketplace-certification.json"),
        ),
        BlueprintOmission(
            "BP-011",
            "Marketplace",
            "Revocation + rotation pipeline",
            str(evidence / "p6-13-marketplace-revocation.json"),
            "P6-13",
            _json_status(evidence / "p6-13-marketplace-revocation.json"),
        ),
        BlueprintOmission(
            "BP-012",
            "Procurement",
            f"RFP scorecard ≥{RFP_TARGET_PCT:.0f}%",
            str(src / "platform" / "rfp_scorecard.py"),
            "P6-14",
            rfp["passed"] is True,
        ),
        BlueprintOmission(
            "BP-013",
            "Deployable cells",
            "Helm chart v1 with independent worker replicas",
            str(root / "deploy" / "helm" / "venruk" / "Chart.yaml"),
            "P6-16",
            _exists(root / "deploy" / "helm" / "venruk" / "Chart.yaml")
            and _exists(root / "deploy" / "helm" / "venruk" / "templates" / "worker-deployment.yaml"),
        ),
        BlueprintOmission(
            "BP-014",
            "2031 hardening",
            "pgvector memory factory for production Postgres",
            str(src / "intelligence" / "pgvector_memory.py"),
            "P6-12",
            _exists(src / "intelligence" / "pgvector_memory.py")
            and _exists(src / "intelligence" / "memory_factory.py"),
        ),
        BlueprintOmission(
            "BP-015",
            "2031 hardening",
            "Threat intel 60s publication SLO soak",
            str(evidence / "p6-11-threat-intel-soak.json"),
            "P6-11",
            _json_status(evidence / "p6-11-threat-intel-soak.json"),
        ),
        BlueprintOmission(
            "BP-016",
            "2031 hardening",
            "venruk watch soak without page reload",
            str(evidence / "p6-11-watch-soak.json"),
            "P6-11",
            _json_status(evidence / "p6-11-watch-soak.json"),
        ),
        BlueprintOmission(
            "BP-017",
            "2031 hardening",
            "VDS badge rollout across 2031 modes",
            str(src / "platform" / "vds_rollout_audit.py"),
            "P6-16",
            _exists(src / "platform" / "vds_rollout_audit.py"),
        ),
        BlueprintOmission(
            "BP-018",
            "Governance",
            "Officer governance packs + 2031 privacy sign-off",
            str(docs / "compliance" / "2031_PRIVACY_MEMORY_SIGNOFF.md"),
            "P6-14",
            _exists(docs / "compliance" / "2031_PRIVACY_MEMORY_SIGNOFF.md")
            and _json_status(evidence / "p6-14-governance-packs.json"),
        ),
        BlueprintOmission(
            "BP-019",
            "GTM trust",
            "SOC2 observation gap remediation tracker",
            str(src / "platform" / "soc2_gap_remediation.py"),
            "P6-15",
            _exists(src / "platform" / "soc2_gap_remediation.py")
            and _json_status(evidence / "p6-15-soc2-gap-remediation.json"),
        ),
        BlueprintOmission(
            "BP-020",
            "Ecosystem",
            "Marketplace v1.1 partner connectors GA",
            str(src / "ecosystem" / "marketplace_v11.py"),
            "P6-16",
            _exists(src / "ecosystem" / "marketplace_v11.py")
            and _json_status(evidence / "p6-16-marketplace-v11.json"),
        ),
    ]

    omissions = [item for item in checks if not item.present]
    return {
        "schema": "phase6-blueprint-audit/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-17",
        "blueprint": str(phase6 / "PHASE6_ARCH_BLUEPRINT.md"),
        "requirements_checked": len(checks),
        "omission_count": len(omissions),
        "omissions": [item.to_dict() for item in omissions],
        "checks": [item.to_dict() for item in checks],
        "status": "passed" if not omissions else "failed",
    }
