"""Composition bridges — Learning and Copilot (no frozen package modification)."""
from __future__ import annotations

from typing import Any

from venruk.learning.ingestion import LearningIngestionService
from venruk.platform import PlatformResult
from venruk.platform.outcome_contracts import OutcomeEvent
from venruk.specialists.models import SpecialistAnalysisPayload, SpecialistRecommendation


def extract_payload(result: PlatformResult) -> SpecialistAnalysisPayload | None:
    payload = result.payload
    if isinstance(payload, SpecialistAnalysisPayload):
        return payload
    return None


def record_recommendations_to_learning(
    result: PlatformResult,
    learning_fabric: Any,
    *,
    organization_id: str = "default",
) -> int:
    """
    Record specialist recommendations as Gen3 outcomes via public LearningFabric API.

    Does not modify frozen learning/ internals.
    """
    payload = extract_payload(result)
    if payload is None or not payload.recommendations:
        return 0

    recorded = 0
    ingestion = LearningIngestionService(learning_fabric)
    for rec in payload.recommendations:
        outcome = ingestion.ingest(
            OutcomeEvent(
                organization_id=organization_id,
                recommendation_id=rec.recommendation_id,
                recommendation_title=rec.title,
                outcome_type="proposed",
                source="specialist",
                evidence=rec.evidence.explanation,
            )
        )
        if outcome is not None:
            recorded += 1
    return recorded


def specialist_citations_for_copilot(
    result: PlatformResult,
    *,
    intent: str = "recommendation",
) -> list[dict[str, str]]:
    """
    Build citation dicts consumable by Copilot evidence layer.

    Composition-only — Copilot EvidenceResolver can merge these without modification.
    """
    payload = extract_payload(result)
    if payload is None:
        return []

    citations: list[dict[str, str]] = []
    scan_id = result.scan_id or ""

    citations.append(
        {
            "scan_id": scan_id,
            "source": "specialist",
            "ref_id": "specialist-analysis",
            "label": f"{payload.recommendation_count} specialist recommendations",
        }
    )

    for rec in payload.recommendations[:10]:
        citations.append(
            {
                "scan_id": scan_id,
                "source": rec.specialist_source,
                "ref_id": rec.recommendation_id,
                "label": rec.title,
            }
        )

    if intent == "recommendation":
        for rec in payload.recommendations[:5]:
            citations.append(
                {
                    "scan_id": scan_id,
                    "source": "evidence",
                    "ref_id": rec.finding_id,
                    "label": rec.evidence.remediation[:120],
                }
            )

    return citations


def merge_copilot_evidence(
    gen1_result: Any,
    specialist_result: PlatformResult,
    query: str,
    intent: str,
) -> tuple[Any, ...]:
    """
    Merge Gen1 and specialist citations for Copilot grounding.

    Uses existing EvidenceResolver on Gen1 result, then appends specialist citations.
    """
    from venruk.copilot.evidence.citation import Citation
    from venruk.copilot.evidence.resolver import EvidenceResolver

    base = EvidenceResolver().resolve(query, intent, gen1_result)
    extra = specialist_citations_for_copilot(specialist_result, intent=intent)
    merged = list(base)
    for item in extra:
        merged.append(
            Citation(
                scan_id=item.get("scan_id", ""),
                source=item.get("source", "specialist"),
                ref_id=item.get("ref_id", ""),
                label=item.get("label", ""),
            )
        )
    return tuple(merged)
