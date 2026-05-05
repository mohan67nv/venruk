"""Specialist analysis framework — public API (Phase 5 Layer 1)."""
from venruk.specialists.base import BaseSpecialist, SpecialistProtocol
from venruk.specialists.bridge import (
    merge_copilot_evidence,
    record_recommendations_to_learning,
    specialist_citations_for_copilot,
)
from venruk.specialists.evidence import EvidenceCollector
from venruk.specialists.models import (
    EvidenceItem,
    RecommendationEffort,
    RecommendationEvidence,
    RecommendationPriority,
    SpecialistAnalysisPayload,
    SpecialistMetadata,
    SpecialistRecommendation,
)
from venruk.specialists.pipeline import SpecialistAnalysisPipeline
from venruk.specialists.registry import (
    SpecialistRegistry,
    get_specialist_registry,
    reset_specialist_registry,
)
from venruk.specialists.selector import SpecialistSelector

__all__ = [
    "BaseSpecialist",
    "EvidenceCollector",
    "EvidenceItem",
    "RecommendationEffort",
    "RecommendationEvidence",
    "RecommendationPriority",
    "SpecialistAnalysisPayload",
    "SpecialistAnalysisPipeline",
    "SpecialistMetadata",
    "SpecialistProtocol",
    "SpecialistRecommendation",
    "SpecialistRegistry",
    "SpecialistSelector",
    "get_specialist_registry",
    "merge_copilot_evidence",
    "record_recommendations_to_learning",
    "reset_specialist_registry",
    "specialist_citations_for_copilot",
]
