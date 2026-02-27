"""
Repository Intelligence Foundation - GA-5A Platform Contract v2 / GA-5B.
"""

# Platform invariant - formally adopted in GA-5B
PLATFORM_INVARIANT_NO_TRAVERSAL: str = (
    "No intelligence engine is allowed to perform repository traversal "
    "if the Repository Query Engine already exposes the required knowledge."
)

from venruk.intelligence.repository.capabilities import RepositoryPatternCapability
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.context import (
    RepositoryIntelligenceContext,
    RepositoryIntelligenceProvider,
)
from venruk.intelligence.repository.engine import RepositoryIntelligenceEngine
from venruk.intelligence.repository.knowledge import RepositoryKnowledge
from venruk.intelligence.repository.models import (
    CapabilityDiagnostics,
    CapabilityResult,
    CapabilityStatus,
    InsightKind,
    ObservationKind,
    PatternCategory,
    PatternEvidence,
    PatternSeverity,
    RepositoryDiagnostics,
    RepositoryInsight,
    RepositoryIntelligenceMetrics,
    RepositoryIntelligenceResult,
    RepositoryKnowledgeSnapshot,
    RepositoryMetrics,
    RepositoryObservation,
    RepositoryPattern,
    RepositoryRecommendation,
)
from venruk.intelligence.repository.performance import (
    BUDGET_CI,
    BUDGET_DEVELOPER,
    BUDGET_SERVER,
    DEFAULT_RESOURCE_POLICY,
    PerformanceBudget,
    ResourcePolicy,
)
from venruk.intelligence.repository.registry import (
    PLANNED_CAPABILITIES,
    CapabilityAlreadyRegisteredError,
    CapabilityNotFoundError,
    CapabilityRegistry,
    RepositoryCapabilityRegistry,
)

__all__ = [
    "PLATFORM_INVARIANT_NO_TRAVERSAL",
    "RepositoryIntelligenceEngine",
    "RepositoryCapability",
    "RepositoryPatternCapability",
    "RepositoryCapabilityRegistry",
    "CapabilityRegistry",
    "PLANNED_CAPABILITIES",
    "CapabilityAlreadyRegisteredError",
    "CapabilityNotFoundError",
    "RepositoryKnowledge",
    "RepositoryIntelligenceProvider",
    "RepositoryIntelligenceContext",
    "RepositoryKnowledgeSnapshot",
    "RepositoryObservation",
    "RepositoryPattern",
    "RepositoryInsight",
    "RepositoryRecommendation",
    "RepositoryIntelligenceResult",
    "CapabilityResult",
    "CapabilityDiagnostics",
    "RepositoryDiagnostics",
    "RepositoryMetrics",
    "RepositoryIntelligenceMetrics",
    "PatternCategory",
    "PatternSeverity",
    "PatternEvidence",
    "ObservationKind",
    "InsightKind",
    "CapabilityStatus",
    "PerformanceBudget",
    "ResourcePolicy",
    "BUDGET_DEVELOPER",
    "BUDGET_CI",
    "BUDGET_SERVER",
    "DEFAULT_RESOURCE_POLICY",
]
