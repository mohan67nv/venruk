"""MRP-14 / AR AS12 — architecture clearance prerequisites."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.phase6_gates import all_gates_pass, verify_phase6_gates


def test_phase6_gates_prerequisite_for_as12_clearance() -> None:
    assert all_gates_pass(verify_phase6_gates(repo_root=Path(".")))


def test_architecture_clearance_doc_exists() -> None:
    path = Path("docs/platform_qualification/PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md")
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "7/7" in text or "7 / 7" in text


def test_deployable_cells_doc_exists() -> None:
    path = Path("docs/architecture/DEPLOYABLE_CELLS.md")
    assert path.exists()
    assert "CLI" in path.read_text(encoding="utf-8")
