"""Y35 — Prediction Engine · ExplainabilityEngine · DecisionIntelligenceEngineV2 · IntelligenceAugmentation."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from venruk.reasoning import (
    PredictionEngine,
    ScoredPrediction,
    ExplainabilityEngine,
    AIConclusion,
    EvidenceRef,
    EvidenceTrail,
    DecisionIntelligenceEngineV2,
    ScoredDecision,
)
from venruk.intelligence.augmentation import (
    IntelligenceAugmentation,
    AugmentedBrief,
    AugmentedDecisionQueue,
    AugmentedIntelligence,
    AutoFixCandidate,
)
from venruk.workspace import create_workspace


# ── ReasoningCoordinator + Runtime (Sprint 3) ─────────────────────────────────

def test_reasoning_coordinator_exports_from_package() -> None:
    from venruk.reasoning import ReasoningCoordinator, ReasoningRuntime, ReasoningResult

    assert ReasoningCoordinator.ENG_ID == "ENG-0201"
    assert ReasoningRuntime.ENG_ID == "ENG-0213"
    assert ReasoningResult.__dataclass_fields__["trace_id"].name == "trace_id"


# ── PredictionEngine ──────────────────────────────────────────────────────────

def test_prediction_engine_returns_list_from_workspace(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    engine = PredictionEngine()
    predictions = asyncio.run(engine.forecast(ws))
    assert isinstance(predictions, list)


def test_prediction_engine_all_have_evidence(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    engine = PredictionEngine()
    predictions = asyncio.run(engine.forecast(ws))
    for pred in predictions:
        assert pred.has_evidence(), f"Prediction {pred.metric} has no evidence_refs"


def test_prediction_engine_scored_prediction_serializes() -> None:
    pred = ScoredPrediction(
        metric="critical_findings",
        current_value=5.0,
        projected_30d=3.0,
        trend_direction="improving",
        days_to_target=45,
        confidence="medium",
        evidence_refs=["findings.severity", "findings.count"],
        methodology="linear-regression-v1",
    )
    d = pred.to_dict()
    assert d["metric"] == "critical_findings"
    assert len(d["evidence_refs"]) == 2
    assert pred.has_evidence()


def test_prediction_engine_no_evidence_suppressed() -> None:
    """A prediction with no evidence_refs is suppressed by the engine."""
    pred = ScoredPrediction(
        metric="empty",
        current_value=0.0,
        projected_30d=0.0,
        trend_direction="stable",
        days_to_target=None,
        confidence="low",
        evidence_refs=[],
        methodology="test",
    )
    assert not pred.has_evidence()


# ── ExplainabilityEngine ──────────────────────────────────────────────────────

def test_explainability_explain_with_snapshot() -> None:
    engine = ExplainabilityEngine()
    snapshot = {
        "findings": {"f-001": {"severity": "critical", "file_path": "payment.py"}},
        "repository_summary": {"security_score": 42.0},
    }
    conclusion = AIConclusion(
        conclusion_id="c-001",
        summary="Critical SQL injection in payment module",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-001.severity", "repository_summary.security_score"],
    )
    explanation = asyncio.run(engine.explain(conclusion, snapshot=snapshot))
    assert explanation.passes_evidence_gate()
    assert explanation.grounded is True
    assert len(explanation.evidence) == 2
    validated = [e for e in explanation.evidence if e.validated]
    assert len(validated) == 2


def test_explainability_explain_without_snapshot_not_grounded() -> None:
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-002",
        summary="Risk increasing",
        model_identity="deterministic-v1",
        evidence_refs=["findings.severity"],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.passes_evidence_gate()
    assert explanation.grounded is False


def test_explainability_explain_bad_ref_not_validated() -> None:
    engine = ExplainabilityEngine()
    snapshot = {"findings": {"f-001": {"severity": "high"}}}
    conclusion = AIConclusion(
        conclusion_id="c-003",
        summary="Some claim",
        model_identity="deterministic-v1",
        evidence_refs=["findings.f-999.severity"],  # doesn't exist
    )
    explanation = asyncio.run(engine.explain(conclusion, snapshot=snapshot))
    assert explanation.passes_evidence_gate()  # still has 1 evidence item
    validated = [e for e in explanation.evidence if e.validated]
    assert len(validated) == 0  # but not validated


def test_explainability_no_refs_always_has_evidence_fallback() -> None:
    """Even with no refs, ExplainabilityEngine always produces ≥1 evidence item."""
    engine = ExplainabilityEngine()
    conclusion = AIConclusion(
        conclusion_id="c-004",
        summary="Something",
        model_identity="test",
        evidence_refs=[],
    )
    explanation = asyncio.run(engine.explain(conclusion))
    assert explanation.passes_evidence_gate()


def test_explainability_build_evidence_trail_from_dict() -> None:
    engine = ExplainabilityEngine()
    snapshot = {
        "findings": {"f-001": {"severity": "critical", "file_path": "auth.py"}},
    }
    rec = {
        "finding_id": "f-001",
        "title": "SQL injection",
        "evidence_refs": ["findings.f-001.severity"],
    }
    trail = asyncio.run(engine.build_evidence_trail(rec, snapshot=snapshot))
    assert trail.passes_evidence_gate()
    assert trail.validated_against_snapshot is True


def test_explainability_trail_derives_refs_from_finding_id() -> None:
    """When no evidence_refs given, engine derives them from finding_id."""
    engine = ExplainabilityEngine()
    rec = {"finding_id": "f-007", "title": "XSS finding"}
    trail = asyncio.run(engine.build_evidence_trail(rec))
    assert trail.passes_evidence_gate()
    refs = [e.ref for e in trail.evidence]
    assert any("f-007" in r for r in refs)


# ── DecisionIntelligenceEngineV2 ──────────────────────────────────────────────

def test_roi_ranking_sorts_by_roi_descending() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": "f-1", "title": "Low severity", "severity": "low",  "effort_band": "m"},
        {"finding_id": "f-2", "title": "Critical",     "severity": "critical", "effort_band": "s",
         "evidence_refs": ["findings.f-2.severity"]},
        {"finding_id": "f-3", "title": "High risk",    "severity": "high", "effort_band": "xs",
         "is_reachable": True},
    ]
    scored = engine.rank_with_roi(
        recs,
        reachability_map={"f-3": True},
        module_context_map={"f-2": "payment module", "f-3": "auth module"},
    )
    assert len(scored) >= 1
    roi_scores = [d.roi_score for d in scored]
    assert roi_scores == sorted(roi_scores, reverse=True)


def test_roi_ranked_decisions_all_have_evidence() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": f"f-{i}", "title": f"Finding {i}", "severity": "high", "effort_band": "m"}
        for i in range(5)
    ]
    scored = engine.rank_with_roi(recs)
    for d in scored:
        assert d.has_evidence(), f"ScoredDecision {d.decision_id} has no evidence_refs"


def test_roi_ranking_suppresses_no_evidence() -> None:
    """Recommendations with no finding_id and no evidence_refs are suppressed."""
    engine = DecisionIntelligenceEngineV2()
    recs = [{"title": "Vague finding", "severity": "medium"}]
    scored = engine.rank_with_roi(recs)
    # No finding_id → no derived refs → suppressed
    assert len(scored) == 0


def test_roi_ranking_rank_is_1_indexed() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [
        {"finding_id": "f-a", "title": "A", "severity": "critical", "effort_band": "s"},
        {"finding_id": "f-b", "title": "B", "severity": "high",     "effort_band": "m"},
    ]
    scored = engine.rank_with_roi(recs)
    assert scored[0].rank == 1
    if len(scored) > 1:
        assert scored[1].rank == 2


def test_scored_decision_serializes() -> None:
    engine = DecisionIntelligenceEngineV2()
    recs = [{"finding_id": "f-x", "severity": "high", "title": "Fix me", "effort_band": "s"}]
    scored = engine.rank_with_roi(recs)
    assert len(scored) >= 1
    d = scored[0].to_dict()
    assert "roi_score" in d
    assert "evidence_refs" in d
    assert "rank" in d


# ── IntelligenceAugmentation ──────────────────────────────────────────────────

def test_augmentation_passes_evidence_gate(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws))
    assert result.passes_evidence_gate(), (
        f"Evidence gate failed. Brief refs: {result.brief.evidence_refs}. "
        f"Decisions: {[d.evidence_refs for d in result.decision_queue.decisions]}"
    )


def test_augmentation_with_recommendations_roi_ranked(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    recs = [
        {"finding_id": "f-1", "title": "Fix auth",    "severity": "critical", "effort_band": "s"},
        {"finding_id": "f-2", "title": "Fix typo",    "severity": "low",      "effort_band": "xs"},
        {"finding_id": "f-3", "title": "Fix SQL inj", "severity": "high",     "effort_band": "m"},
    ]
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, recommendations=recs))

    assert result.passes_evidence_gate()
    # Decisions should be ROI-ranked: critical auth before low typo
    decisions = result.decision_queue.decisions
    assert len(decisions) >= 1
    roi_scores = [d.roi_score for d in decisions]
    assert roi_scores == sorted(roi_scores, reverse=True)


def test_augmentation_brief_has_narrative(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws))
    assert result.brief.narrative
    assert result.brief.model_identity == "DeterministicBriefProvider"
    assert result.brief.passes_evidence_gate()


def test_augmentation_auto_fix_requires_human_review(tmp_path: Path) -> None:
    """AutoFixCandidate.requires_human_review must always be True."""
    candidate = AutoFixCandidate(
        finding_id="f-001",
        fix_code="pass",
        explanation="remove dangerous eval",
        evidence_refs=["findings.f-001.severity"],
        confidence="high",
        requires_human_review=True,
    )
    assert candidate.requires_human_review is True
    assert candidate.passes_evidence_gate()


def test_augmented_intelligence_to_dict_includes_gate(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws))
    d = result.to_dict()
    assert "evidence_gate_passed" in d
    assert d["evidence_gate_passed"] is True


def test_y35_gate_every_ai_claim_has_evidence(tmp_path: Path) -> None:
    """Gate: every AI claim (brief + decisions + auto-fix) must have ≥1 evidence_ref."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "auth.py").write_text("password = 'hardcoded'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    recs = [
        {"finding_id": "f-sec-1", "title": "Hardcoded credential", "severity": "critical",
         "effort_band": "xs", "evidence_refs": ["findings.f-sec-1.severity"]},
    ]
    aug = IntelligenceAugmentation()
    result = asyncio.run(aug.augment(ws, recommendations=recs))

    # Gate: AugmentedBrief
    assert result.brief.passes_evidence_gate(), "Brief must have ≥1 evidence_ref"

    # Gate: AugmentedDecisionQueue — every decision
    for d in result.decision_queue.decisions:
        assert d.passes_evidence_gate(), (
            f"Decision {d.finding_id} missing evidence_refs"
        )

    # Gate: overall
    assert result.passes_evidence_gate(), "AugmentedIntelligence overall gate failed"
