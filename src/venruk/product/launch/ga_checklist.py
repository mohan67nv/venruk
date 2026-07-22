"""P-10 Wave 1 — GA checklist manifest and automated evidence verification."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GAChecklistItem:
    item_id: str
    section: str
    title: str
    evidence_path: str | None = None
    manual_signoff: bool = False


GA_CHECKLIST_ITEMS: tuple[GAChecklistItem, ...] = (
    # Product
    GAChecklistItem("GA-PROD-01", "Product", "Dashboard complete", "src/venruk/dashboard/frontend/index.html"),
    GAChecklistItem("GA-PROD-02", "Product", "CLI complete", "src/venruk/cli/app.py"),
    GAChecklistItem("GA-PROD-03", "Product", "Backend complete", "src/venruk/platform/http_middleware.py"),
    GAChecklistItem("GA-PROD-04", "Product", "Cloud ready", "deploy/helm/venruk/Chart.yaml"),
    GAChecklistItem("GA-PROD-05", "Product", "Enterprise ready", "docs/PRODUCTION_READINESS/P-08/SPRINT_EXIT.md"),
    GAChecklistItem("GA-PROD-06", "Product", "Production tested", ".github/workflows/production-release.yml"),
    # Security
    GAChecklistItem("GA-SEC-01", "Security", "Authentication", "src/venruk/saas/oidc_production.py"),
    GAChecklistItem("GA-SEC-02", "Security", "Authorization", "src/venruk/platform/entitlements.py"),
    GAChecklistItem("GA-SEC-03", "Security", "Secrets management", "deploy/helm/venruk/values-production.yaml"),
    GAChecklistItem("GA-SEC-04", "Security", "Dependency audit", ".github/workflows/security-gate.yml"),
    GAChecklistItem("GA-SEC-05", "Security", "Rate limiting", "src/venruk/platform/rate_limit.py"),
    GAChecklistItem("GA-SEC-06", "Security", "HTTPS termination", manual_signoff=True),
    GAChecklistItem("GA-SEC-07", "Security", "Content security policy", "scripts/ci/check-face-s10-gates.mjs"),
    # Infrastructure
    GAChecklistItem("GA-INF-01", "Infrastructure", "CI/CD", ".github/workflows/venruk-check.yml"),
    GAChecklistItem("GA-INF-02", "Infrastructure", "Monitoring", "deploy/observability/README.md"),
    GAChecklistItem("GA-INF-03", "Infrastructure", "Metrics and alerts", "deploy/observability/prometheus/alerts/venruk.yaml"),
    GAChecklistItem("GA-INF-04", "Infrastructure", "Backup", "scripts/backup/run_restore_drill.sh"),
    GAChecklistItem("GA-INF-05", "Infrastructure", "Restore drill", "scripts/backup/run_restore_drill.sh"),
    # Documentation
    GAChecklistItem("GA-DOC-01", "Documentation", "Installation", "install.sh"),
    GAChecklistItem("GA-DOC-02", "Documentation", "User guide", "docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md"),
    GAChecklistItem("GA-DOC-03", "Documentation", "API docs", "docs/api/openapi_v1.json"),
    GAChecklistItem("GA-DOC-04", "Documentation", "GA checklist", "docs/PRODUCTION_READINESS/06_GA_CHECKLIST.md"),
    GAChecklistItem("GA-DOC-05", "Documentation", "Release playbook", "docs/PRODUCTION_READINESS/09_RELEASE_PLAYBOOK.md"),
    # Packaging (P-10)
    GAChecklistItem("GA-PKG-01", "Packaging", "GA packaging policy", "docs/PRODUCTION_READINESS/P-00/GA_PACKAGING_POLICY.md"),
    GAChecklistItem("GA-PKG-02", "Packaging", "Project manifest", "pyproject.toml"),
    GAChecklistItem("GA-PKG-03", "Packaging", "Air-gap bundle pipeline", ".github/workflows/production-release.yml"),
    # Launch (carried from P-09)
    GAChecklistItem("GA-LCH-01", "Launch", "Day-One journey", "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md"),
    GAChecklistItem("GA-LCH-02", "Launch", "Launch exit gates", "src/venruk/product/launch/exit_gates.py"),
    # Manual sign-off (post-GA operations)
    GAChecklistItem("GA-WEB-01", "Website", "Landing page live", manual_signoff=True),
    GAChecklistItem("GA-BIZ-01", "Business", "Billing live", manual_signoff=True),
    GAChecklistItem("GA-SUP-01", "Support", "Support channels active", manual_signoff=True),
    GAChecklistItem("GA-MKT-01", "Marketing", "Launch announcement", manual_signoff=True),
)


def ga_checklist_manifest() -> dict[str, Any]:
    sections: dict[str, list[dict[str, Any]]] = {}
    for item in GA_CHECKLIST_ITEMS:
        sections.setdefault(item.section, []).append(asdict(item))
    return {
        "schema": "ga-checklist/1.0",
        "source_doc": "docs/PRODUCTION_READINESS/06_GA_CHECKLIST.md",
        "sections": sections,
        "total_items": len(GA_CHECKLIST_ITEMS),
    }


def verify_ga_checklist(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows: list[dict[str, Any]] = []
    for item in GA_CHECKLIST_ITEMS:
        if item.manual_signoff:
            rows.append(
                {
                    **asdict(item),
                    "automated": False,
                    "present": None,
                    "status": "manual_signoff_required",
                }
            )
            continue
        assert item.evidence_path is not None
        present = (root / item.evidence_path).exists()
        rows.append(
            {
                **asdict(item),
                "automated": True,
                "present": present,
                "status": "verified" if present else "missing_evidence",
            }
        )

    automated = [row for row in rows if row["automated"]]
    manual = [row for row in rows if not row["automated"]]
    automated_passed = sum(1 for row in automated if row["present"])
    return {
        "items": rows,
        "automated_total": len(automated),
        "automated_passed": automated_passed,
        "automated_all_pass": automated_passed == len(automated),
        "manual_signoff_total": len(manual),
        "ga_automation_ready": automated_passed == len(automated),
        "ga_declared": False,
    }


def assess_ga_readiness(project_root: Path | str) -> dict[str, Any]:
    verification = verify_ga_checklist(project_root)
    return {
        "schema": "ga-readiness/1.0",
        "manifest": ga_checklist_manifest(),
        "verification": verification,
        "automation_complete": verification["automated_all_pass"],
        "manual_signoff_remaining": verification["manual_signoff_total"],
        "ready_for_ga_declaration": False,
    }
