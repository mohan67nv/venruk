"""MRP-15 master scorecard / GATE-D1 prep."""
from __future__ import annotations

from pathlib import Path

from venruk.platform.master_scorecard import compute_master_scorecard, write_gate_d1_prep_evidence
from venruk.platform.pqp_clearance import GATE_D1_MIN_SCORE


def test_master_scorecard_meets_gate_d1_prep() -> None:
    card = compute_master_scorecard(repo_root=Path("."))
    assert card["weighted_score"] >= GATE_D1_MIN_SCORE
    assert card["gate_d1_ready"] is True
    assert len(card["categories"]) == 13


def test_write_gate_d1_prep_evidence() -> None:
    path = write_gate_d1_prep_evidence(repo_root=Path("."))
    assert path.exists()
    assert path.name == "gate-d1-prep-mrp15.json"
