"""Unit tests — Specialist bridges (Learning + Copilot composition)."""
from __future__ import annotations

from unittest.mock import MagicMock

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.platform import PlatformResult
from venruk.specialists.bridge import (
    merge_copilot_evidence,
    record_recommendations_to_learning,
    specialist_citations_for_copilot,
)
from venruk.specialists.models import (
    EvidenceItem,
    RecommendationEffort,
    RecommendationEvidence,
    RecommendationPriority,
    SpecialistAnalysisPayload,
    SpecialistRecommendation,
)


def _sample_result() -> PlatformResult:
    evidence = RecommendationEvidence(
        items=(
            EvidenceItem(kind="finding", ref="f1", detail="eval"),
            EvidenceItem(kind="file", ref="app.py", detail="app.py:10"),
            EvidenceItem(kind="rule", ref="CC-PY2-001", detail="sast"),
        ),
        confidence=0.9,
        files=("app.py",),
        rules=("CC-PY2-001",),
        explanation="Security finding in app.py",
        impact="High severity injection risk",
        remediation="Remove eval() usage",
    )
    rec = SpecialistRecommendation(
        recommendation_id="rec.test123",
        title="Fix eval usage",
        severity="high",
        priority=RecommendationPriority.P1,
        effort=RecommendationEffort.SMALL,
        confidence=0.9,
        affected_components=("app.py",),
        specialist_source="specialist.security",
        evidence=evidence,
        finding_id="f1",
    )
    payload = SpecialistAnalysisPayload(
        recommendations=(rec,),
        findings_analyzed=1,
        specialists_invoked=("specialist.security",),
    )
    return PlatformResult(scan_id="scan-abc", repo_id="demo", payload=payload)


def test_learning_bridge_records_outcomes() -> None:
    learning = MagicMock()
    learning.record_outcome.return_value = MagicMock()
    count = record_recommendations_to_learning(
        _sample_result(), learning, organization_id="org-1"
    )
    assert count == 1
    learning.record_outcome.assert_called_once()
    call_kw = learning.record_outcome.call_args.kwargs
    assert call_kw["recommendation_id"] == "rec.test123"
    assert call_kw["outcome_type"] == "proposed"


def test_copilot_citations_include_evidence() -> None:
    citations = specialist_citations_for_copilot(_sample_result(), intent="recommendation")
    assert len(citations) >= 2
    assert any(c["source"] == "specialist.security" for c in citations)


def test_merge_copilot_evidence_composes() -> None:
    gen1 = MagicMock()
    gen1.scan_id = "scan-abc"
    gen1.finding_count = 5
    merged = merge_copilot_evidence(
        gen1, _sample_result(), "explain finding", "recommendation"
    )
    assert len(merged) >= 2
