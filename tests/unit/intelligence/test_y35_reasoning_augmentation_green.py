"""Y35 — PredictionEngine, DecisionIntelligenceEngineV2, ExplainabilityEngine, IntelligenceAugmentation."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from venruk.reasoning.prediction_engine import PredictionEngine, ScoredPrediction
from venruk.reasoning.decision_intelligence import DecisionIntelligenceEngineV2, ScoredDecision
from venruk.reasoning.explainability import (
    ExplainabilityEngine,
    AIConclusion,
    Explanation,
    EvidenceTrail,
)
from venruk.intelligence.augmentation import (
    IntelligenceAugmentation,
    AugmentedBrief,
    AugmentedDecisionQueue,
    AutoFixCandidate,
    AugmentedIntelligence,
)
from venruk.workspace import create_workspace


# ── PredictionEngine ─────────────────────────────────────────────────────────

def test_prediction_engine_returns_list() -> None:
    engine = PredictionEngine()
    result = asyncio.run(engine.forecast(None))
    assert isinstance(result, list)


def test_prediction_engine_workspace_with_findings(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    engine = PredictionEngine()
    predictions = asyncio.run(engine.forecast(ws))
    for p in predictions:
        assert p.has_evidence(), f"{p.metric} has no evidence_refs"
        assert len(p.evidence_refs) >= 1
        assert p.methodology == "linear-regression-v1"


def test_prediction_scored_prediction_serializes() -> None:
    pred = ScoredPrediction(
        metric="critical_findings",
        current_value=10.0,
        projected_30d=6.0,
        trend_direction="improving",
        days_to_target=30,
        confidence="high",
        evidence_refs=["findings.severity", "findings.count"],
        methodology="linear-regression-v1",
    )
    d = pred.to_dict()
    assert d["evidence_refs"] == ["findings.severity", "findings.count"]
    assert pred.has_evidence()


# ── DecisionIntelligenceEngineV2 ──────────────────────────────────────────────

def test_rank_with_roi_scores_and_ranks() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": "f-001", "title": "Fix SQL injection", "severity": "critical", "effort_band": "s", "confidence": "high", "evidence_refs": ["findings.f-001.severity"]},
        {"finding_id": "f-002", "title": "Fix XSS", "severity": "medium", "effort_band": "xl", "confidence": "medium", "evidence_refs": ["findings.f-002.severity"]},
    ]
    ranked = engine.rank_with_roi(recs)
    assert len(ranked) == 2
    assert ranked[0].rank == 1
    assert ranked[1].rank == 2
    # Critical with small effort should rank first
    assert ranked[0].finding_id == "f-001"


def test_rank_with_roi_all_have_evidence() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": f"f-{i}", "title": f"Fix {i}", "severity": "high", "effort_band": "m", "confidence": "high"}
        for i in range(5)
    ]
    ranked = engine.rank_with_roi(recs)
    for sd in ranked:
        assert sd.has_evidence(), f"{sd.finding_id} missing evidence"
        assert sd.roi_score > 0


def test_rank_with_roi_reachable_boosts_score() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": "f-payment", "title": "Payment SQL injection", "severity": "critical", "effort_band": "s"},
    ]
    unreachable = engine.rank_with_roi(recs, reachability_map={"f-payment": False})
    reachable = engine.rank_with_roi(recs, reachability_map={"f-payment": True})
    assert reachable[0].roi_score >= unreachable[0].roi_score


def test_scored_decision_serializes() -> None:
    sd = ScoredDecision(
        decision_id="sdec-001", finding_id="f-001", title="Fix SQL",
        severity="critical", roi_score=12.5, exposure_level="critical",
        effort_band="s", confidence="high",
        evidence_refs=["findings.f-001.severity"],
        rationale="Critical reachable finding in payment module.",
        rank=1,
    )
    d = sd.to_dict()
    assert d["rank"] == 1
    assert d["roi_score"] == 12.5
    assert sd.has_evidence()


# ── ExplainabilityEngine ──────────────────────────────────────────────────────

def test_explain_with_snapshot_validates_refs() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-001",
        summary="Payment module has critical SQL injection",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-001.severity"],
        confidence_raw="high",
    )
    snapshot = {"findings": {"f-001": {"severity": "critical", "file_path": "payments/checkout.py"}}}
    explanation = asyncio.run(engine.explain(conclusion, snapshot=snapshot))
    assert explanation.passes_evidence_gate()
    assert explanation.evidence[0].validated is True
    assert explanation.grounded is True
    assert explanation.confidence == "high"


def test_explain_without_snapshot_is_unvalidated() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-002",
        summary="High risk finding",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-002.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.passes_evidence_gate()  # still has refs
    assert explanation.evidence[0].validated is False
    assert explanation.grounded is False


def test_explain_no_refs_creates_fallback_evidence() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-003",
        summary="Generic finding",
        model_identity="deterministic-v1",
        evidence_refs=[],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.passes_evidence_gate()


def test_evidence_trail_with_finding_id() -> None:
    engine = ExplainabilityEngine()

    class Rec:
        recommendation_id = "rec-001"
        finding_id = "f-001"
        evidence_refs = ["findings.f-001.severity"]

    trail = asyncio.run(engine.build_evidence_trail(Rec()))
    assert trail.passes_evidence_gate()
    assert trail.recommendation_id == "rec-001"


def test_evidence_trail_validated_against_snapshot() -> None:
    engine = ExplainabilityEngine()
    snapshot = {"findings": {"f-001": {"severity": "high"}}}

    class Rec:
        recommendation_id = "rec-002"
        finding_id = "f-001"
        evidence_refs = ["findings.f-001.severity"]

    trail = asyncio.run(engine.build_evidence_trail(Rec(), snapshot=snapshot))
    assert trail.validated_against_snapshot is True
    assert trail.confidence == "high"


# ── IntelligenceAugmentation (fully wired) ────────────────────────────────────

def test_intelligence_augmentation_evidence_gate(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, profile="developer"))
    assert result.passes_evidence_gate(), "Evidence gate failed — some claims have no evidence_refs"
    assert result.brief.passes_evidence_gate()
    assert result.decision_queue.passes_evidence_gate()


def test_intelligence_augmentation_with_recs_roi_ranked(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    recs = [
        {"finding_id": "f-001", "title": "Fix SQL", "severity": "critical", "effort_band": "s", "evidence_refs": ["findings.f-001.severity"]},
        {"finding_id": "f-002", "title": "Fix XSS", "severity": "medium", "effort_band": "xl", "evidence_refs": ["findings.f-002.severity"]},
    ]
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, recommendations=recs))
    assert result.passes_evidence_gate()
    decisions = result.decision_queue.decisions
    assert len(decisions) == 2
    # ROI-ranked: critical/small effort first
    assert decisions[0].finding_id == "f-001"
    assert decisions[0].roi_score > decisions[1].roi_score


def test_auto_fix_candidate_evidence_gate() -> None:
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="remove dangerous eval",
        evidence_refs=["findings.f-001.severity"],
        confidence="high",
        requires_human_review=True,
    )
    assert candidate.passes_evidence_gate()


def test_auto_fix_no_evidence_fails_gate() -> None:
    candidate = AutoFixCandidate(
        finding_id="f-002",
        fix_code="pass",
        explanation="fix",
        evidence_refs=[],
        confidence="high",
        requires_human_review=True,
    )
    assert not candidate.passes_evidence_gate()


def test_intelligence_augmentation_result_to_dict(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws))
    d = result.to_dict()
    assert "brief" in d
    assert "decision_queue" in d
    assert "evidence_gate_passed" in d
    assert d["evidence_gate_passed"] is True


def test_y35_gate_every_ai_claim_has_evidence(tmp_path: Path) -> None:
    """Gate: every element of AugmentedIntelligence has ≥1 evidence_ref."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("# main\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    recs = [
        {"finding_id": f"f-{i}", "title": f"Finding {i}", "severity": "high",
         "effort_band": "m", "evidence_refs": [f"findings.f-{i}.severity"]}
        for i in range(3)
    ]
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, recommendations=recs))

    assert result.brief.passes_evidence_gate(), \
        f"Brief missing evidence_refs: {result.brief.evidence_refs}"
    for d in result.decision_queue.decisions:
        assert d.passes_evidence_gate(), \
            f"Decision {d.finding_id} missing evidence_refs: {d.evidence_refs}"
    for c in result.autofix_candidates:
        assert c.passes_evidence_gate(), \
            f"AutoFix {c.finding_id} missing evidence_refs"
    assert result.passes_evidence_gate(), "Full evidence gate failed"
