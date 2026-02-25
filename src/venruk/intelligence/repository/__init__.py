"""
Repository Intelligence Foundation — GA-5A Platform Contract v2.

Public API
----------

Core orchestration
~~~~~~~~~~~~~~~~~~
RepositoryIntelligenceEngine    Orchestrator. Register capabilities, call run().
RepositoryCapability            ABC. Subclass to implement a capability.
RepositoryCapabilityRegistry    Canonical registry name (Platform Contract v2).
CapabilityRegistry              Backward-compatible alias.
RepositoryKnowledge             Read-only knowledge surface for capabilities.
RepositoryIntelligenceProvider  Entry point: build() → RepositoryIntelligenceContext.
RepositoryIntelligenceContext   Immutable result context.

Provenance
~~~~~~~~~~
RepositoryKnowledgeSnapshot     Full reproducibility record for every run.

Domain models
~~~~~~~~~~~~~
RepositoryObservation           Factual observation from one capability.
RepositoryPattern               Recurring structural pattern.
RepositoryInsight               Cross-capability synthesized conclusion.
RepositoryRecommendation        Actionable recommendation (priority 1-5).
RepositoryIntelligenceResult    Permanent output contract.
CapabilityResult                Per-capability output bundle.
CapabilityDiagnostics           Per-capability execution metadata.
RepositoryDiagnostics           Run-level health report.
RepositoryMetrics               Extended performance metrics.

Enums
~~~~~
ObservationKind, InsightKind, CapabilityStatus

Registry constants
~~~~~~~~~~~~~~~~~~
PLANNED_CAPABILITIES  Tuple of 11 future capability IDs.

Performance
~~~~~~~~~~~
PerformanceBudget    Per-run resource targets.
ResourcePolicy       Platform-wide architectural invariants.
BUDGET_DEVELOPER     Pre-defined developer budget.
BUDGET_CI            Pre-defined CI budget.
BUDGET_SERVER        Pre-defined server budget.
DEFAULT_RESOURCE_POLICY  Default (strict) resource policy.
"""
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
    # Engine
    "RepositoryIntelligenceEngine",
    # Capability
    "RepositoryCapability",
    # Registry
    "RepositoryCapabilityRegistry",
    "CapabilityRegistry",
    "PLANNED_CAPABILITIES",
    "CapabilityAlreadyRegisteredError",
    "CapabilityNotFoundError",
    # Knowledge
    "RepositoryKnowledge",
    # Provider + Context
    "RepositoryIntelligenceProvider",
    "RepositoryIntelligenceContext",
    # Provenance
    "RepositoryKnowledgeSnapshot",
    # Models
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
