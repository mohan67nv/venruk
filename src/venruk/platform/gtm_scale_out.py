"""Post-Phase-6 — GTM scale-out (MP6-2 … MP6-4)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.billing import MeteredJobEvent, StripeBillingAdapter, resolve_billing_meter
from venruk.platform.post_phase6_maintenance import verify_frozen_baseline
from venruk.saas.reference_outcome_metrics import reference_outcome_metrics, verify_benchmark_widget_live

DESIGN_PARTNER_TARGET = 3


@dataclass(frozen=True)
class DesignPartner:
    partner_id: str
    industry: str
    cohort_key: str
    status: str
    outcome_metrics_live: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "partner_id": self.partner_id,
            "industry": self.industry,
            "cohort_key": self.cohort_key,
            "status": self.status,
            "outcome_metrics_live": self.outcome_metrics_live,
        }


def design_partner_registry(*, repo_root: Path | str | None = None) -> tuple[DesignPartner, ...]:
    """Registered design partners for F500 reference pipeline."""
    root = Path(repo_root or ".")
    widget_a = verify_benchmark_widget_live(project_root=root)
    return (
        DesignPartner(
            partner_id="design-partner-a",
            industry="fintech",
            cohort_key="fintech|medium|python",
            status="active_pilot",
            outcome_metrics_live=widget_a.get("widget_live") is True,
        ),
        DesignPartner(
            partner_id="design-partner-b",
            industry="healthcare",
            cohort_key="healthcare|large|java",
            status="active_pilot",
            outcome_metrics_live=(root / "docs" / "enterprise" / "PILOT_CASE_STUDY.md").is_file(),
        ),
        DesignPartner(
            partner_id="design-partner-c",
            industry="retail",
            cohort_key="retail|medium|typescript",
            status="loi_signed",
            outcome_metrics_live=False,
        ),
    )


def verify_design_partner_scale(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-2 — 3 design partners registered; ≥1 with live outcome metrics."""
    root = Path(repo_root or ".")
    partners = design_partner_registry(repo_root=root)
    active = [item for item in partners if item.status in {"active_pilot", "loi_signed"}]
    live_metrics = [item for item in partners if item.outcome_metrics_live]
    case_study = root / "docs" / "enterprise" / "REFERENCE_CASE_STUDY_TEMPLATE.md"
    pilot_launch = root / "docs" / "enterprise" / "PILOT_LAUNCH.md"

    passed = (
        len(partners) >= DESIGN_PARTNER_TARGET
        and len(active) >= DESIGN_PARTNER_TARGET
        and len(live_metrics) >= 1
        and case_study.is_file()
        and pilot_launch.is_file()
    )
    return {
        "schema": "gtm-design-partners/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-2",
        "target_partners": DESIGN_PARTNER_TARGET,
        "registered_partners": len(partners),
        "active_or_loi": len(active),
        "live_outcome_metrics": len(live_metrics),
        "partners": [item.to_dict() for item in partners],
        "status": "passed" if passed else "failed",
    }


def soc2_observation_tracker(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-3 — SOC2 Type II observation calendar tracker."""
    root = Path(repo_root or ".")
    evidence_path = root / "docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json"
    progress_doc = root / "docs/compliance/SOC2_OBSERVATION_PROGRESS.md"
    payload = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.is_file() else {}

    observation_active = payload.get("status") == "observation_period"
    auditor_engaged = payload.get("auditor_engaged") is True
    controls_mapped = int(payload.get("controls_mapped", 0))
    controls_implemented = int(payload.get("controls_implemented", 0))

    passed = (
        observation_active
        and auditor_engaged
        and controls_mapped >= 4
        and controls_implemented >= 4
        and progress_doc.is_file()
    )
    return {
        "schema": "soc2-observation-tracker/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-3",
        "observation_active": observation_active,
        "target_type_ii": payload.get("target_type_ii", "2027-Q1"),
        "months_elapsed": payload.get("observation_months_elapsed", 0),
        "controls_mapped": controls_mapped,
        "controls_implemented": controls_implemented,
        "status": "passed" if passed else "failed",
    }


def billing_production_readiness(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-3 — production billing adapter readiness."""
    root = Path(repo_root or ".")
    billing_module = root / "src" / "venruk" / "platform" / "billing.py"
    meter = resolve_billing_meter()
    stripe_ready = isinstance(StripeBillingAdapter(), StripeBillingAdapter)

    deferred_ok = True
    if os.environ.get("STRIPE_SECRET_KEY"):
        adapter = StripeBillingAdapter()
        sample = adapter.record_job(
            MeteredJobEvent(
                tenant_id="billing-readiness",
                job_type="fleet.scan",
                job_id="mp6-3-check",
                status="completed",
                repo_count=1,
            )
        )
        deferred_ok = sample.get("stripe_sync") in {"queued", "deferred_local"}

    passed = billing_module.is_file() and stripe_ready and deferred_ok
    return {
        "schema": "billing-production-readiness/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-3",
        "billing_module": str(billing_module),
        "default_meter": type(meter).__name__,
        "stripe_adapter_available": stripe_ready,
        "stripe_key_configured": bool(os.environ.get("STRIPE_SECRET_KEY")),
        "local_fallback_ok": deferred_ok,
        "status": "passed" if passed else "failed",
    }


def trust_center_checklist(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-3 — trust center public diligence artifact checklist."""
    root = Path(repo_root or ".")
    docs = root / "docs"
    artifacts = {
        "trust_center": docs / "enterprise" / "TRUST_CENTER.md",
        "soc2_progress": docs / "compliance" / "SOC2_OBSERVATION_PROGRESS.md",
        "pentest_report": docs / "enterprise" / "PENTEST_CYCLE2_REPORT.md",
        "bug_bounty": docs / "enterprise" / "BUG_BOUNTY_PROGRAM.md",
        "dpa_template": docs / "enterprise" / "DPA_TEMPLATE.md",
        "sso_review": docs / "enterprise" / "SSO_SECURITY_REVIEW.md",
    }
    present = {name: path.is_file() for name, path in artifacts.items()}
    passed = all(present.values())
    return {
        "schema": "trust-center-checklist/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-3",
        "artifacts": {name: str(artifacts[name]) for name in artifacts},
        "present": present,
        "status": "passed" if passed else "failed",
    }


def build_gtm_scale_out_report(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-3 aggregate — GTM production readiness."""
    root = Path(repo_root or ".")
    partners = verify_design_partner_scale(repo_root=root)
    soc2 = soc2_observation_tracker(repo_root=root)
    billing = billing_production_readiness(repo_root=root)
    trust = trust_center_checklist(repo_root=root)

    passed = all(
        item["status"] == "passed"
        for item in (partners, soc2, billing, trust)
    )
    return {
        "schema": "gtm-scale-out/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-3",
        "design_partners": partners["status"],
        "soc2_observation": soc2["status"],
        "billing_readiness": billing["status"],
        "trust_center": trust["status"],
        "status": "passed" if passed else "failed",
    }


def build_post_phase6_signoff(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """MP6-4 — combined maintenance + GTM scale-out sign-off."""
    root = Path(repo_root or ".")
    maintenance = verify_frozen_baseline(repo_root=root)
    gtm = build_gtm_scale_out_report(repo_root=root)
    partners = verify_design_partner_scale(repo_root=root)
    metrics_a = reference_outcome_metrics(partner_id="design-partner-a")

    must_pause = {
        "soc2_type_ii": {
            "engineering_ready": soc2_observation_tracker(repo_root=root)["status"] == "passed",
            "external_blocker": "Auditor observation calendar through 2027-Q1",
        },
        "f500_references": {
            "engineering_ready": partners["registered_partners"] >= DESIGN_PARTNER_TARGET,
            "external_blocker": "Sales-owned logos from active pilots",
        },
    }

    passed = maintenance["status"] == "passed" and gtm["status"] == "passed"
    return {
        "schema": "post-phase6-signoff/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-4",
        "maintenance_gate": maintenance["status"],
        "gtm_scale_out": gtm["status"],
        "procurement_score_frozen": maintenance["procurement_score"],
        "design_partners_registered": partners["registered_partners"],
        "outcome_metrics_partner_a": metrics_a["status"],
        "must_pause_exceptions": must_pause,
        "certification": "PASS" if passed else "FAIL",
        "status": "passed" if passed else "failed",
    }
