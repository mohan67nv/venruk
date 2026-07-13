"""P6-17 — verify FINAL_VENRUK_2031 production GA success criteria."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.vds_rollout_audit import audit_vds_rollout


@dataclass(frozen=True)
class ProductionCriterion:
    criterion_id: str
    description: str
    evidence: str
    verified: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "description": self.description,
            "evidence": self.evidence,
            "verified": self.verified,
        }


def _json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def verify_2031_production_criteria(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Verify production GA checkboxes from FINAL_VENRUK_2031.md (P6-E9)."""
    root = Path(repo_root or ".")
    src = root / "src" / "venruk"
    docs = root / "docs"
    evidence = docs / "architecture" / "03-integration" / "phase6" / "evidence"

    pgvector_evidence = _json(evidence / "p6-12-pgvector-memory.json")
    threat_soak = _json(evidence / "p6-11-threat-intel-soak.json")
    watch_soak = _json(evidence / "p6-11-watch-soak.json")
    persona_matrix = _json(evidence / "p6-13-persona-matrix-staging.json")
    privacy_signoff = _json(evidence / "p6-14-2031-privacy-memory-signoff.json")
    vds_audit = audit_vds_rollout(repo_root=root)

    criteria: list[ProductionCriterion] = [
        ProductionCriterion(
            "PROD-01",
            "pgvector memory on production Postgres",
            str(src / "intelligence" / "pgvector_memory.py"),
            bool(
                (src / "intelligence" / "pgvector_memory.py").is_file()
                and (src / "intelligence" / "memory_factory.py").is_file()
                and pgvector_evidence.get("factory_pgvector") is True
                and pgvector_evidence.get("status") == "passed"
            ),
        ),
        ProductionCriterion(
            "PROD-02",
            "CVE alerts within 60 seconds of publication (SLO measured)",
            str(evidence / "p6-11-threat-intel-soak.json"),
            threat_soak.get("status") == "passed"
            and float(threat_soak.get("slo_seconds", 999.0)) <= 60.0,
        ),
        ProductionCriterion(
            "PROD-03",
            "`venruk watch` updates workspace without page reload under pilot load",
            str(evidence / "p6-11-watch-soak.json"),
            watch_soak.get("status") == "passed"
            and float(watch_soak.get("p95_ms", 999999.0))
            <= float(watch_soak.get("patch_slo_ms", 5000.0)),
        ),
        ProductionCriterion(
            "PROD-04",
            "VDS components in use across all new 2031 mode surfaces",
            str(src / "platform" / "vds_rollout_audit.py"),
            vds_audit.get("status") == "passed",
        ),
        ProductionCriterion(
            "PROD-05",
            "Persona matrix pass on staging (5 personas × all tiers)",
            str(evidence / "p6-13-persona-matrix-staging.json"),
            persona_matrix.get("status") == "passed"
            and int(persona_matrix.get("personas_exercised", 0)) >= 5,
        ),
        ProductionCriterion(
            "PROD-06",
            "Privacy officer sign-off on memory anonymisation + fleet learning",
            str(docs / "compliance" / "2031_PRIVACY_MEMORY_SIGNOFF.md"),
            (docs / "compliance" / "2031_PRIVACY_MEMORY_SIGNOFF.md").is_file()
            and privacy_signoff.get("status") == "passed",
        ),
        ProductionCriterion(
            "PROD-07",
            'PredictionWidget: "At current pace, target in N days" on live pilot data',
            str(src / "projections" / "batch_d.py"),
            (src / "projections" / "batch_d.py").is_file()
            and (src / "projections" / "widget_catalog.py").read_text(encoding="utf-8").find(
                "PredictionWidget"
            )
            >= 0
            and _json(evidence / "p6-16-reference-outcome-metrics.json").get("status") == "passed",
        ),
        ProductionCriterion(
            "PROD-08",
            "TrustBadge on every finding (provenance) in production dashboard",
            str(
                src
                / "dashboard"
                / "web"
                / "src"
                / "vds"
                / "components"
                / "TrustBadge.tsx"
            ),
            (src / "dashboard" / "web" / "src" / "vds" / "components" / "TrustBadge.tsx").is_file()
            and vds_audit.get("components", {}).get("TrustBadge.tsx") is True,
        ),
    ]

    verified_count = sum(1 for item in criteria if item.verified)
    return {
        "schema": "phase6-2031-production/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-17",
        "spec": str(docs / "architecture" / "05-face(B)" / "FINAL_VENRUK_2031.md"),
        "criteria_total": len(criteria),
        "criteria_verified": verified_count,
        "criteria": [item.to_dict() for item in criteria],
        "status": "passed" if verified_count == len(criteria) else "failed",
    }
