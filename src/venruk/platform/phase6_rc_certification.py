"""P6-17 — Phase 6 RC architecture certification aggregator."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.platform.phase6_2031_production_verifier import verify_2031_production_criteria
from venruk.platform.phase6_blueprint_audit import audit_phase6_blueprint
from venruk.platform.phase6_gap_matrix import GAP_MATRIX_TARGET_PCT, compute_phase6_gap_matrix
from venruk.platform.phase6_gates import gates_report_dict


def verify_scale_signoff(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Principal Architect scale sign-off — attach 2000-repo proof."""
    root = Path(repo_root or ".")
    proof_path = (
        root
        / "docs"
        / "architecture"
        / "03-integration"
        / "phase6"
        / "evidence"
        / "p6-5-fleet-2000-proof.json"
    )
    scale_doc = root / "docs" / "architecture" / "03-integration" / "phase6" / "P6-5_SCALE_PROOF.md"
    monorepo_path = proof_path.parent / "p6-2-monorepo-benchmark.json"

    proof = json.loads(proof_path.read_text(encoding="utf-8")) if proof_path.is_file() else {}
    monorepo = json.loads(monorepo_path.read_text(encoding="utf-8")) if monorepo_path.is_file() else {}

    repo_count = int(proof.get("repo_count", 0))
    fleet_passed = proof.get("status") == "passed" and repo_count >= 2000
    monorepo_passed = monorepo.get("status") == "passed" or monorepo.get("gate_pass") is True
    passed = fleet_passed and monorepo_passed and scale_doc.is_file()

    return {
        "schema": "phase6-scale-signoff/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-17",
        "principal_architect": "simulated_panel",
        "repo_count": repo_count,
        "fleet_proof": str(proof_path),
        "monorepo_proof": str(monorepo_path),
        "scale_doc": str(scale_doc),
        "fleet_passed": fleet_passed,
        "monorepo_passed": monorepo_passed,
        "status": "passed" if passed else "failed",
    }


def _score(*, blueprint_ok: bool, production_ok: bool, gap_ok: bool, scale_ok: bool, gates_ok: bool) -> int:
    weights = {
        "blueprint": 25,
        "production": 25,
        "gap_matrix": 20,
        "scale": 15,
        "gates": 15,
    }
    earned = 0
    if blueprint_ok:
        earned += weights["blueprint"]
    if production_ok:
        earned += weights["production"]
    if gap_ok:
        earned += weights["gap_matrix"]
    if scale_ok:
        earned += weights["scale"]
    if gates_ok:
        earned += weights["gates"]
    return earned


def build_phase6_rc_certification(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """Aggregate P6-17 audits into RC architecture certification report."""
    root = Path(repo_root or ".")
    blueprint = audit_phase6_blueprint(repo_root=root)
    production = verify_2031_production_criteria(repo_root=root)
    gap_matrix = compute_phase6_gap_matrix(repo_root=root)
    scale = verify_scale_signoff(repo_root=root)
    gates = gates_report_dict(repo_root=root)

    blueprint_ok = blueprint["status"] == "passed" and blueprint["omission_count"] == 0
    production_ok = production["status"] == "passed"
    gap_ok = gap_matrix["meets_target"]
    scale_ok = scale["status"] == "passed"
    gates_ok = gates["all_pass"]

    overall_score = _score(
        blueprint_ok=blueprint_ok,
        production_ok=production_ok,
        gap_ok=gap_ok,
        scale_ok=scale_ok,
        gates_ok=gates_ok,
    )
    all_pass = blueprint_ok and production_ok and gap_ok and scale_ok and gates_ok

    return {
        "schema": "phase6-rc-architecture/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-17",
        "blueprint_audit": {
            "omission_count": blueprint["omission_count"],
            "status": blueprint["status"],
        },
        "production_2031": {
            "criteria_verified": production["criteria_verified"],
            "criteria_total": production["criteria_total"],
            "status": production["status"],
        },
        "gap_matrix": {
            "completion_pct": gap_matrix["completion_pct"],
            "target_pct": GAP_MATRIX_TARGET_PCT,
            "status": gap_matrix["status"],
        },
        "scale_signoff": {
            "repo_count": scale["repo_count"],
            "status": scale["status"],
        },
        "phase6_gates": {
            "passed": gates["passed"],
            "total": gates["total"],
            "all_pass": gates_ok,
        },
        "overall_score": overall_score,
        "certification": "PASS" if all_pass else "FAIL",
        "status": "passed" if all_pass else "failed",
    }
