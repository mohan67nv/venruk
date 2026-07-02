"""P6-17 — Phase 6 code-item completion for BUILD_STATUS_GAP_MATRIX."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GAP_MATRIX_TARGET_PCT = 95.0


@dataclass(frozen=True)
class Phase6CodeItem:
    item_id: str
    sprint: str
    label: str
    evidence_paths: tuple[str, ...]
    complete: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "sprint": self.sprint,
            "label": self.label,
            "evidence_paths": list(self.evidence_paths),
            "complete": self.complete,
        }


def _all_exist(root: Path, *relative_paths: str) -> bool:
    return all((root / path).exists() for path in relative_paths)


def compute_phase6_gap_matrix(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Score Phase 6 engineering deliverables (excludes must-pause process items)."""
    root = Path(repo_root or ".")
    items: list[Phase6CodeItem] = [
        Phase6CodeItem(
            "P6-C01",
            "P6-2",
            "Incremental scan cache + monorepo gate",
            (
                "src/venruk/store/_hot_findings.py",
                "src/venruk/app/scan_service.py",
                "docs/architecture/03-integration/phase6/evidence/p6-2-monorepo-benchmark.json",
            ),
            _all_exist(
                root,
                "src/venruk/store/_hot_findings.py",
                "src/venruk/app/scan_service.py",
                "docs/architecture/03-integration/phase6/evidence/p6-2-monorepo-benchmark.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C02",
            "P6-3",
            "Parallel fleet analyze + staleness monitor",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-3-fleet-load-report.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-3-fleet-load-report.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C03",
            "P6-4",
            "Worker queue + tenant job isolation",
            (
                "src/venruk/app/job_orchestrator.py",
                "docs/architecture/03-integration/phase6/evidence/p6-4-worker-queue-report.json",
            ),
            _all_exist(
                root,
                "src/venruk/app/job_orchestrator.py",
                "docs/architecture/03-integration/phase6/evidence/p6-4-worker-queue-report.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C04",
            "P6-5",
            "Store sharding + 2000-repo scale proof",
            (
                "docs/architecture/03-integration/phase6/P6-5_SCALE_PROOF.md",
                "docs/architecture/03-integration/phase6/evidence/p6-5-fleet-2000-proof.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/P6-5_SCALE_PROOF.md",
                "docs/architecture/03-integration/phase6/evidence/p6-5-fleet-2000-proof.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C05",
            "P6-6",
            "EU/US residency + GDPR erasure benchmark",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-6-gdpr-erasure-benchmark.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-6-gdpr-erasure-benchmark.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C06",
            "P6-7",
            "Marketplace signing + connector certification",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-7-marketplace-certification.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-7-marketplace-certification.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C07",
            "P6-8",
            "Marketplace GA + custom rule SDK",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-8-rule-pack-publish.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-8-rule-pack-publish.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C08",
            "P6-9",
            "Outcome benchmark dataset",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-9-outcome-benchmark.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-9-outcome-benchmark.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C09",
            "P6-10",
            "GTM trust engineering (SLA, JWKS, compose metrics)",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-10-sla-status.json",
                "docs/architecture/03-integration/phase6/evidence/p6-10-jwks-hardening.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-10-sla-status.json",
                "docs/architecture/03-integration/phase6/evidence/p6-10-jwks-hardening.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C10",
            "P6-11",
            "Security cycle 2 + threat/watch SLO soak",
            (
                "docs/architecture/03-integration/phase6/evidence/p6-11-threat-intel-soak.json",
                "docs/architecture/03-integration/phase6/evidence/p6-11-watch-soak.json",
            ),
            _all_exist(
                root,
                "docs/architecture/03-integration/phase6/evidence/p6-11-threat-intel-soak.json",
                "docs/architecture/03-integration/phase6/evidence/p6-11-watch-soak.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C11",
            "P6-12",
            "FedRAMP path + pgvector memory + fleet privacy",
            (
                "src/venruk/intelligence/pgvector_memory.py",
                "docs/architecture/03-integration/phase6/evidence/p6-12-pgvector-memory.json",
            ),
            _all_exist(
                root,
                "src/venruk/intelligence/pgvector_memory.py",
                "docs/architecture/03-integration/phase6/evidence/p6-12-pgvector-memory.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C12",
            "P6-13",
            "Marketplace revocation + connector soak + procurement demo",
            (
                "src/venruk/ecosystem/revocation.py",
                "docs/architecture/03-integration/phase6/evidence/p6-13-marketplace-revocation.json",
            ),
            _all_exist(
                root,
                "src/venruk/ecosystem/revocation.py",
                "docs/architecture/03-integration/phase6/evidence/p6-13-marketplace-revocation.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C13",
            "P6-14",
            "Governance packs + RFP scorecard",
            (
                "src/venruk/platform/rfp_scorecard.py",
                "docs/architecture/03-integration/phase6/evidence/p6-14-rfp-scorecard.json",
            ),
            _all_exist(
                root,
                "src/venruk/platform/rfp_scorecard.py",
                "docs/architecture/03-integration/phase6/evidence/p6-14-rfp-scorecard.json",
            ),
        ),
        Phase6CodeItem(
            "P6-C14",
            "P6-15",
            "SOC2 gap remediation + worker HPA + ModelRouter caps",
            (
                "src/venruk/platform/soc2_gap_remediation.py",
                "deploy/k8s/worker-hpa.yaml",
                "src/venruk/ai/budget.py",
            ),
            _all_exist(
                root,
                "src/venruk/platform/soc2_gap_remediation.py",
                "deploy/k8s/worker-hpa.yaml",
                "src/venruk/ai/budget.py",
            ),
        ),
        Phase6CodeItem(
            "P6-C15",
            "P6-16",
            "Marketplace v1.1 + outcome metrics + Helm cells + VDS audit",
            (
                "src/venruk/ecosystem/marketplace_v11.py",
                "deploy/helm/venruk/Chart.yaml",
                "src/venruk/platform/vds_rollout_audit.py",
            ),
            _all_exist(
                root,
                "src/venruk/ecosystem/marketplace_v11.py",
                "deploy/helm/venruk/Chart.yaml",
                "src/venruk/platform/vds_rollout_audit.py",
            ),
        ),
    ]

    complete = sum(1 for item in items if item.complete)
    total = len(items)
    completion_pct = round((complete / total) * 100.0, 1) if total else 0.0
    return {
        "schema": "phase6-gap-matrix/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-17",
        "target_pct": GAP_MATRIX_TARGET_PCT,
        "code_items_total": total,
        "code_items_complete": complete,
        "completion_pct": completion_pct,
        "meets_target": completion_pct >= GAP_MATRIX_TARGET_PCT,
        "items": [item.to_dict() for item in items],
        "status": "passed" if completion_pct >= GAP_MATRIX_TARGET_PCT else "failed",
    }
