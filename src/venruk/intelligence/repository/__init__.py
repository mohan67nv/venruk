"""
Repository Intelligence Foundation - GA-5A/5B/5C Platform Contract.
"""

PLATFORM_INVARIANT_NO_TRAVERSAL: str = (
    "No intelligence engine is allowed to perform repository traversal "
    "if the Repository Query Engine already exposes the required knowledge."
)

from venruk.intelligence.repository.capabilities import (
    RepositoryDNACapability,
    RepositoryPatternCapability,
)
from venruk.intelligence.repository.capability import RepositoryCapability
from venruk.intelligence.repository.context import (
    RepositoryIntelligenceContext,
    RepositoryIntelligenceProvider,
)
from venruk.intelligence.repository.dna import (
    ArchitecturalStyleCandidate,
    DNACharacteristic,
    DNAConfidence,
    DNAEvidence,
    MaturityScore,
    OwnershipShare,
    RepositoryDNA,
    RepositorySizeProfile,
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
    # Engine
    "RepositoryIntelligenceEngine",
    # ABC
    "RepositoryCapability",
    # Capabilities
    "RepositoryPatternCapability",
    "RepositoryDNACapability",
    # Registry
    "RepositoryCapabilityRegistry",
    "CapabilityRegistry",
    "PLANNED_CAPABILITIES",
    "CapabilityAlreadyRegisteredError",
    "CapabilityNotFoundError",
    # Knowledge + Provider + Context
    "RepositoryKnowledge",
    "RepositoryIntelligenceProvider",
    "RepositoryIntelligenceContext",
    # DNA models (GA-5C)
    "RepositoryDNA",
    "DNAEvidence",
    "DNAConfidence",
    "DNACharacteristic",
    "MaturityScore",
    "RepositorySizeProfile",
    "OwnershipShare",
    "ArchitecturalStyleCandidate",
    # Provenance
    "RepositoryKnowledgeSnapshot",
    # Domain models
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
    # Pattern models (GA-5B)
    "PatternCategory",
    "PatternSeverity",
    "PatternEvidence",
    # Enums
    "ObservationKind",
    "InsightKind",
    "CapabilityStatus",
    # Performance
    "PerformanceBudget",
    "ResourcePolicy",
    "BUDGET_DEVELOPER",
    "BUDGET_CI",
    "BUDGET_SERVER",
    "DEFAULT_RESOURCE_POLICY",
]
