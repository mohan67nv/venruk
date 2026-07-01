"""MRP-08 / AR AS9 — unified outcome ingestion."""
from __future__ import annotations

from unittest.mock import MagicMock

from venruk.learning.ingestion import LearningIngestionService
from venruk.platform.event_bus import OutcomeEventBus, reset_outcome_event_bus
from venruk.platform.outcome_contracts import OutcomeEvent


def test_learning_ingestion_records_and_publishes() -> None:
    reset_outcome_event_bus()
    fabric = MagicMock()
    fabric.record_outcome.return_value = object()
    bus = OutcomeEventBus()
    received: list[OutcomeEvent] = []
    bus.subscribe("proposed", received.append)

    svc = LearningIngestionService(fabric, event_bus=bus)
    event = OutcomeEvent(
        organization_id="org-1",
        recommendation_id="rec-1",
        recommendation_title="Fix SQL injection",
        outcome_type="proposed",
        source="specialist",
        evidence="parameterize query",
    )
    outcome = svc.ingest(event)

    assert outcome is not None
    fabric.record_outcome.assert_called_once()
    assert len(received) == 1
    assert received[0].recommendation_id == "rec-1"


def test_specialist_bridge_routes_through_ingestion_service() -> None:
    from venruk.specialists.bridge import record_recommendations_to_learning
    from venruk.specialists.models import (
        EvidenceItem,
        RecommendationEffort,
        RecommendationEvidence,
        RecommendationPriority,
        SpecialistAnalysisPayload,
        SpecialistRecommendation,
    )
    from venruk.platform import PlatformResult

    evidence = RecommendationEvidence(
        items=(EvidenceItem(kind="finding", ref="f1", detail=""),),
        confidence=0.8,
        files=("app.py",),
        rules=("R1",),
        explanation="issue",
        impact="high",
        remediation="fix",
    )
    rec = SpecialistRecommendation(
        recommendation_id="r1",
        title="Rotate secret",
        severity="high",
        priority=RecommendationPriority.P1,
        effort=RecommendationEffort.SMALL,
        confidence=0.8,
        affected_components=("app.py",),
        specialist_source="security",
        evidence=evidence,
        finding_id="f1",
    )
    payload = SpecialistAnalysisPayload(
        recommendations=(rec,),
        findings_analyzed=1,
        specialists_invoked=("security",),
    )
    result = PlatformResult(scan_id="scan-1", repo_id="demo", payload=payload)
    fabric = MagicMock()
    fabric.record_outcome.return_value = object()

    count = record_recommendations_to_learning(result, fabric, organization_id="org-x")

    assert count == 1
    fabric.record_outcome.assert_called_once()
