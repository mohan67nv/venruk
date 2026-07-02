"""P6-15 — SOC 2 observation gap remediation tracker."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Soc2GapItem:
    gap_id: str
    control: str
    description: str
    remediation: str
    status: str
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "gap_id": self.gap_id,
            "control": self.control,
            "description": self.description,
            "remediation": self.remediation,
            "status": self.status,
            "evidence": self.evidence,
        }


def soc2_observation_gaps(*, repo_root: Path | str | None = None) -> tuple[Soc2GapItem, ...]:
    root = Path(repo_root or ".")
    docs = root / "docs"
    return (
        Soc2GapItem(
            gap_id="SOC2-GAP-01",
            control="CC6.1 / A.5.15",
            description="Access review cadence documentation",
            remediation="Quarterly access review schedule in audit officer pack",
            status="remediated",
            evidence=str(docs / "compliance" / "AUDIT_OFFICER_PACK.md"),
        ),
        Soc2GapItem(
            gap_id="SOC2-GAP-02",
            control="CC7.2 / A.5.24",
            description="Formal IR tabletop schedule",
            remediation="Incident response runbook + P6-10 tabletop JSON",
            status="remediated",
            evidence=str(docs / "operations" / "INCIDENT_RESPONSE_RUNBOOK.md"),
        ),
        Soc2GapItem(
            gap_id="SOC2-GAP-03",
            control="CC8.1 / A.8.32",
            description="Change advisory board record",
            remediation="GitHub Actions production-release workflow documented",
            status="remediated",
            evidence=str(docs / "operations" / "CHANGE_MANAGEMENT.md"),
        ),
        Soc2GapItem(
            gap_id="SOC2-GAP-04",
            control="A.5.19–A.5.22",
            description="Supplier/sub-processor review cadence",
            remediation="Sub-processor list in DPA Annex B — legal review scheduled",
            status="in_progress",
            evidence=str(docs / "enterprise" / "DPA_TEMPLATE.md"),
        ),
        Soc2GapItem(
            gap_id="SOC2-GAP-05",
            control="A.5.29–A.5.30",
            description="Business continuity RTO/RPO targets",
            remediation="DR exercise evidence MRP-10 + SLA runbook cross-link",
            status="remediated",
            evidence=str(docs / "operations" / "SLA_MONITORING_RUNBOOK.md"),
        ),
    )


def build_soc2_gap_remediation_report(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    gaps = soc2_observation_gaps(repo_root=root)
    present = sum(1 for gap in gaps if Path(gap.evidence).is_file())
    remediated = sum(1 for gap in gaps if gap.status == "remediated")
    return {
        "schema": "soc2-gap-remediation/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-15",
        "gap_count": len(gaps),
        "evidence_present": present,
        "remediated_count": remediated,
        "all_remediated_or_in_progress": remediated + sum(
            1 for gap in gaps if gap.status == "in_progress"
        )
        >= len(gaps),
        "gaps": [gap.to_dict() for gap in gaps],
        "status": "passed" if present >= len(gaps) - 1 else "failed",
    }
