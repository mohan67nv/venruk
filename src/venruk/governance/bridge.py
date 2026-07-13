"""Composition bridges — Learning and Copilot for governed recommendations."""
from __future__ import annotations

from typing import Any

from venruk.governance.models import GovernanceAnalysisPayload, GovernedRecommendation
from venruk.learning.ingestion import LearningIngestionService
from venruk.platform import PlatformResult
from venruk.platform.outcome_contracts import OutcomeEvent


def extract_governance_payload(result: PlatformResult) -> GovernanceAnalysisPayload | None:
    payload = result.payload
    if isinstance(payload, GovernanceAnalysisPayload):
        return payload
    return None


def record_governed_to_learning(
    result: PlatformResult,
    learning_fabric: Any,
    *,
    organization_id: str = "default",
) -> int:
    """Record policy-aware recommendations as Gen3 outcomes."""
    payload = extract_governance_payload(result)
    if payload is None or not payload.recommendations:
        return 0

    recorded = 0
    ingestion = LearningIngestionService(learning_fabric)
    for gov in payload.recommendations:
        outcome = ingestion.ingest(
            OutcomeEvent(
                organization_id=organization_id,
                recommendation_id=gov.governed_id,
                recommendation_title=gov.recommendation.title,
                outcome_type="governed",
                source="governance",
                evidence=gov.governance.reasoning,
            )
        )
        if outcome is not None:
            recorded += 1
    return recorded


def governance_citations_for_copilot(
    result: PlatformResult,
    *,
    intent: str = "recommendation",
) -> list[dict[str, str]]:
    """Build Copilot citations from governed recommendations."""
    payload = extract_governance_payload(result)
    if payload is None:
        return []

    citations: list[dict[str, str]] = []
    scan_id = result.scan_id or ""

    citations.append(
        {
            "scan_id": scan_id,
            "source": "governance",
            "ref_id": "governance-analysis",
            "label": (
                f"{payload.recommendation_count} governed recommendations "
                f"({payload.blocked_count} blocked)"
            ),
        }
    )

    for gov in payload.recommendations[:10]:
        rec = gov.recommendation
        citations.append(
            {
                "scan_id": scan_id,
                "source": "governance",
                "ref_id": gov.governed_id,
                "label": f"{rec.title} [risk={gov.governance.risk_classification.value}]",
            }
        )
        if gov.policy_results:
            pr = gov.policy_results[0]
            citations.append(
                {
                    "scan_id": scan_id,
                    "source": pr.policy_id,
                    "ref_id": pr.policy_id,
                    "label": f"Policy {pr.verdict.value}: {pr.reasoning[:80]}",
                }
            )

    if intent == "recommendation":
        for gov in payload.recommendations[:5]:
            if gov.requires_approval:
                citations.append(
                    {
                        "scan_id": scan_id,
                        "source": "approval",
                        "ref_id": gov.governed_id,
                        "label": "Approval required before merge",
                    }
                )

    return citations


def merge_governance_copilot_evidence(
    gen1_result: Any,
    governance_result: PlatformResult,
    query: str,
    intent: str,
) -> tuple[Any, ...]:
    """Merge Gen1, governance, and specialist citations for Copilot."""
    from venruk.copilot.evidence.citation import Citation
    from venruk.copilot.evidence.resolver import EvidenceResolver

    base = EvidenceResolver().resolve(query, intent, gen1_result)
    extra = governance_citations_for_copilot(governance_result, intent=intent)
    merged = list(base)
    for item in extra:
        merged.append(
            Citation(
                scan_id=item.get("scan_id", ""),
                source=item.get("source", "governance"),
                ref_id=item.get("ref_id", ""),
                label=item.get("label", ""),
            )
        )
    return tuple(merged)
