"""PQP 1–5 re-qualification clearance verification — MRP-14."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PQPClearanceTarget:
    pqp_id: str
    min_score: int
    clearance_doc: str
    requal_evidence: str


PQP1_5_TARGETS: tuple[PQPClearanceTarget, ...] = (
    PQPClearanceTarget("PQP-1", 95, "PQP-1/PQP1_CLEARANCE.md", "PQP-1/evidence/requal-mrp14.json"),
    PQPClearanceTarget("PQP-2", 85, "PQP-2/PQP2_CLEARANCE.md", "PQP-2/evidence/requal-mrp14.json"),
    PQPClearanceTarget("PQP-3", 90, "PQP-3/PQP3_CLEARANCE.md", "PQP-3/evidence/requal-mrp14.json"),
    PQPClearanceTarget("PQP-4", 92, "PQP-4/PQP4_CLEARANCE.md", "PQP-4/evidence/requal-mrp14.json"),
    PQPClearanceTarget("PQP-5", 92, "PQP-5/PQP5_CLEARANCE.md", "PQP-5/evidence/requal-mrp14.json"),
)

PQP6_TRACK_TARGETS: tuple[PQPClearanceTarget, ...] = (
    PQPClearanceTarget(
        "PQP-6-IR",
        90,
        "PQP6_IMPLEMENTATION_CLEARANCE.md",
        "PQP-6/evidence/requal-implementation-mrp15.json",
    ),
    PQPClearanceTarget(
        "PQP-6-AR",
        92,
        "PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md",
        "PQP-6/evidence/requal-architecture-mrp15.json",
    ),
    PQPClearanceTarget(
        "PQP-6-IF",
        85,
        "PQP6_INFRASTRUCTURE_CLEARANCE.md",
        "PQP-6/evidence/requal-infrastructure-mrp15.json",
    ),
    PQPClearanceTarget(
        "PQP-6-ENT",
        85,
        "PQP6_ENTERPRISE_CLEARANCE.md",
        "PQP-6/evidence/requal-enterprise-mrp15.json",
    ),
)

PQP7_10_TARGETS: tuple[PQPClearanceTarget, ...] = (
    PQPClearanceTarget("PQP-7", 92, "PQP-7/PQP7_CLEARANCE.md", "PQP-7/evidence/requal-mrp15.json"),
    PQPClearanceTarget("PQP-8", 85, "PQP-8/PQP8_CLEARANCE.md", "PQP-8/evidence/requal-mrp15.json"),
    PQPClearanceTarget("PQP-9", 95, "PQP-9/PQP9_CLEARANCE.md", "PQP-9/evidence/requal-mrp15.json"),
    PQPClearanceTarget("PQP-10", 90, "PQP-10/PQP10_CLEARANCE.md", "PQP-10/evidence/requal-mrp15.json"),
)

MRP15_CLEARANCE_TARGETS: tuple[PQPClearanceTarget, ...] = PQP6_TRACK_TARGETS + PQP7_10_TARGETS

GATE_D1_MIN_SCORE = 85


@dataclass(frozen=True)
class ClearanceResult:
    pqp_id: str
    passed: bool
    score: int
    min_score: int
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "pqp_id": self.pqp_id,
            "passed": self.passed,
            "score": self.score,
            "min_score": self.min_score,
            "detail": self.detail,
        }


def _pqp_root(repo_root: Path) -> Path:
    return repo_root / "docs" / "platform_qualification"


def verify_pqp_clearance(target: PQPClearanceTarget, *, repo_root: Path | None = None) -> ClearanceResult:
    root = _pqp_root(repo_root or Path("."))
    doc_path = root / target.clearance_doc
    evidence_path = root / target.requal_evidence

    if not doc_path.exists():
        return ClearanceResult(target.pqp_id, False, 0, target.min_score, f"Missing {target.clearance_doc}")
    if not evidence_path.exists():
        return ClearanceResult(target.pqp_id, False, 0, target.min_score, f"Missing {target.requal_evidence}")

    data = json.loads(evidence_path.read_text(encoding="utf-8"))
    score = int(data.get("score", 0))
    status = str(data.get("status", ""))
    passed = score >= target.min_score and status == "pass"
    detail = "clearance issued" if passed else f"score {score} < {target.min_score} or status != pass"
    return ClearanceResult(target.pqp_id, passed, score, target.min_score, detail)


def verify_pqp1_5_clearances(*, repo_root: Path | None = None) -> list[ClearanceResult]:
    return [verify_pqp_clearance(t, repo_root=repo_root) for t in PQP1_5_TARGETS]


def all_pqp1_5_clearances_pass(results: list[ClearanceResult] | None = None) -> bool:
    items = results if results is not None else verify_pqp1_5_clearances()
    return all(r.passed for r in items)


def clearance_bundle(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_pqp1_5_clearances(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    return {
        "schema": "pqp1-5-clearance/1.0",
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "clearances": [r.to_dict() for r in results],
    }


def verify_mrp15_clearances(*, repo_root: Path | None = None) -> list[ClearanceResult]:
    return [verify_pqp_clearance(t, repo_root=repo_root) for t in MRP15_CLEARANCE_TARGETS]


def all_mrp15_clearances_pass(results: list[ClearanceResult] | None = None) -> bool:
    items = results if results is not None else verify_mrp15_clearances()
    return all(r.passed for r in items)


def mrp15_clearance_bundle(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_mrp15_clearances(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    return {
        "schema": "pqp6-10-clearance/1.0",
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "clearances": [r.to_dict() for r in results],
    }
