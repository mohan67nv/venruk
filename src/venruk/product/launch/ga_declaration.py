"""P-10 Wave 6 — aggregate GA declaration gate across all launch assessments."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.product.launch.exit_gates import assess_exit_gates
from venruk.product.launch.ga_checklist import assess_ga_readiness
from venruk.product.launch.gap_closure import assess_gap_debt_gate
from venruk.product.launch.pypi_packaging import assess_pypi_packaging_gate
from venruk.product.launch.release_playbook import assess_release_playbook_gate
from venruk.product.launch.visual_regression import assess_visual_regression_gate


def ga_declaration_manifest() -> dict[str, Any]:
    return {
        "schema": "ga-declaration/1.0",
        "sprint": "P-10",
        "automation_gates": [
            "ga_checklist_automation",
            "visual_regression_baseline",
            "pypi_packaging_proof",
            "release_playbook_pv05",
            "gap_closure_zero_p0",
            "p09_exit_gates",
        ],
        "manual_blockers": [
            "pypi_production_classifier_cut",
            "release_announcement",
            "hypercare_rotation",
            "pilot_graduation",
            "pixel_diff_engine",
        ],
    }


def assess_ga_declaration_gate(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    ga = assess_ga_readiness(root)
    visual = assess_visual_regression_gate(root)
    pypi = assess_pypi_packaging_gate(root)
    release = assess_release_playbook_gate(root)
    gap = assess_gap_debt_gate(root)
    exit_gates = assess_exit_gates(root)

    gates = {
        "ga_checklist_automation": ga["automation_complete"],
        "visual_regression_baseline": visual["baseline_gate_pass"],
        "pypi_packaging_proof": pypi["packaging_proof_gate_pass"],
        "release_playbook_pv05": release["release_playbook_gate_pass"],
        "gap_closure_zero_p0": gap["gap_debt_gate_pass"],
        "p09_exit_gates": exit_gates["p09_signoff_ready"],
    }
    passed = sum(1 for value in gates.values() if value)
    all_automation = passed == len(gates)
    return {
        "schema": "ga-declaration-gate/1.0",
        "manifest": ga_declaration_manifest(),
        "gates": gates,
        "gates_passed": passed,
        "gates_total": len(gates),
        "all_automation_gates_pass": all_automation,
        "p10_sprint_complete": all_automation,
        "zero_p0_open": gap["zero_p0_at_ga"],
        "pypi_ga_ready": pypi["pypi_ga_ready"],
        "ga_publicly_declared": False,
        "ga_automation_ready": all_automation and gap["zero_p0_at_ga"],
        "remaining_blockers": ga_declaration_manifest()["manual_blockers"],
        "detail": {
            "ga_checklist": ga,
            "visual_regression": visual,
            "pypi_packaging": pypi,
            "release_playbook": release,
            "gap_closure": gap,
            "exit_gates": exit_gates,
        },
    }
