"""Post-Phase-6 — frozen baseline maintenance gate (MP6-1)."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.phase6_blueprint_audit import audit_phase6_blueprint
from venruk.platform.phase6_rc_certification import build_phase6_rc_certification
from venruk.platform.procurement_signoff import build_procurement_signoff_report


def _gate_paths_include_maintenance(*, repo_root: Path) -> bool:
    gate_file = repo_root / "scripts" / "ci" / "test-gate-paths.txt"
    if not gate_file.is_file():
        return False
    content = gate_file.read_text(encoding="utf-8")
    markers = (
        "test_post_phase6_maintenance_mp6_1.py",
        "test_gtm_design_partners_mp6_2.py",
        "test_gtm_production_readiness_mp6_3.py",
        "test_post_phase6_signoff_mp6_4.py",
    )
    return all(marker in content for marker in markers)


def verify_frozen_baseline(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Re-run Phase 6 certification gates to protect frozen procurement baseline."""
    root = Path(repo_root or ".")
    blueprint = audit_phase6_blueprint(repo_root=root)
    rc = build_phase6_rc_certification(repo_root=root)
    procurement = build_procurement_signoff_report(repo_root=root)

    helm_chart = root / "deploy" / "helm" / "venruk" / "Chart.yaml"
    worker_hpa = root / "deploy" / "k8s" / "worker-hpa.yaml"
    worker_deployment = (
        root / "deploy" / "helm" / "venruk" / "templates" / "worker-deployment.yaml"
    )

    checks = {
        "blueprint_zero_omissions": blueprint["omission_count"] == 0,
        "architecture_rc_pass": rc["certification"] == "PASS",
        "procurement_signoff_pass": procurement["certification"] == "PASS",
        "helm_chart_present": helm_chart.is_file(),
        "worker_deployment_present": worker_deployment.is_file(),
        "worker_hpa_present": worker_hpa.is_file(),
        "release_maintenance_script": (
            root / "scripts" / "ci" / "run-post-phase6-maintenance.sh"
        ).is_file(),
        "maintenance_gates_in_ci": _gate_paths_include_maintenance(repo_root=root),
    }
    passed = all(checks.values())
    return {
        "schema": "post-phase6-maintenance/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "MP6-1",
        "checks": checks,
        "blueprint_omission_count": blueprint["omission_count"],
        "procurement_score": procurement["procurement_score"],
        "status": "passed" if passed else "failed",
    }
