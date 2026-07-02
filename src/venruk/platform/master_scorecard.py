"""Master qualification scorecard — GATE-D1 prep (MRP-15)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from venruk.platform.pqp_clearance import (
    GATE_D1_MIN_SCORE,
    verify_mrp15_clearances,
    verify_pqp1_5_clearances,
)


def _load_score(path: Path) -> int:
    if not path.exists():
        return 0
    return int(json.loads(path.read_text(encoding="utf-8")).get("score", 0))


def compute_master_scorecard(*, repo_root: Path | None = None) -> dict[str, Any]:
    """Equal-weight average across PQP 1–10 + PQP-6 four tracks."""
    root = (repo_root or Path(".")) / "docs" / "platform_qualification"
    score_entries: dict[str, int] = {}

    for result in verify_pqp1_5_clearances(repo_root=repo_root):
        score_entries[result.pqp_id] = result.score

    for result in verify_mrp15_clearances(repo_root=repo_root):
        score_entries[result.pqp_id] = result.score

    if not score_entries:
        weighted = 0.0
    else:
        weighted = round(sum(score_entries.values()) / len(score_entries), 2)

    gate_d1_ready = weighted >= GATE_D1_MIN_SCORE and all(
        r.passed for r in verify_pqp1_5_clearances(repo_root=repo_root)
    ) and all(r.passed for r in verify_mrp15_clearances(repo_root=repo_root))

    return {
        "schema": "master-scorecard/1.0",
        "weighted_score": weighted,
        "gate_d1_min": GATE_D1_MIN_SCORE,
        "gate_d1_ready": gate_d1_ready,
        "categories": score_entries,
        "baseline_score": 83,
        "target_score": GATE_D1_MIN_SCORE,
    }


def write_gate_d1_prep_evidence(*, repo_root: Path | None = None) -> Path:
    root = repo_root or Path(".")
    out = root / "docs/platform_qualification/evidence/gate-d1-prep-mrp15.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(compute_master_scorecard(repo_root=root), indent=2), encoding="utf-8")
    return out
