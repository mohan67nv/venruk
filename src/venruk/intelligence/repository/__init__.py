"""
Repository Intelligence Foundation — GA-5A.

The permanent home of Repository Intelligence capabilities.

Public API
----------
RepositoryIntelligenceEngine
    Orchestrator.  Register capabilities, call run(knowledge).

RepositoryCapability
    ABC.  Subclass to implement a new intelligence capability.

CapabilityRegistry
    Register and retrieve capabilities by ID.

RepositoryKnowledge
    Unified read-only knowledge surface passed to every capability.

RepositoryIntelligenceProvider
    Entry point.  Build RepositoryIntelligenceContext from IntelligenceContext.

RepositoryIntelligenceContext
    Immutable result context returned by the provider.

Domain models
-------------
RepositoryObservation, RepositoryPattern, RepositoryInsight,
RepositoryRecommendation, RepositoryIntelligenceResult

Enums
-----
ObservationKind, InsightKind, CapabilityStatus

Registry constants
------------------
PLANNED_CAPABILITIES — tuple of future capability IDs

Usage
-----
::

    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.intelligence.repository import (
        RepositoryIntelligenceProvider,
        CapabilityRegistry,
    )

    # Build intelligence context (GA-4C)
    load_result = provider.load_latest()

    # Run repository intelligence (GA-5A)
    registry = CapabilityRegistry()
    # registry.register(MyCapability())  # add capabilities

    ri_provider = RepositoryIntelligenceProvider(load_result.context, registry=registry)
    ri_ctx = ri_provider.build()
    print(ri_ctx.metrics)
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
    CapabilityStatus,
    InsightKind,
    ObservationKind,
    RepositoryInsight,
    RepositoryIntelligenceMetrics,
    RepositoryIntelligenceResult,
    RepositoryObservation,
    RepositoryPattern,
    RepositoryRecommendation,
)
from venruk.intelligence.repository.registry import (
    PLANNED_CAPABILITIES,
    CapabilityAlreadyRegisteredError,
    CapabilityNotFoundError,
    CapabilityRegistry,
)

__all__ = [
    # Engine
    "RepositoryIntelligenceEngine",
    # Capability
    "RepositoryCapability",
    # Registry
    "CapabilityRegistry",
    "PLANNED_CAPABILITIES",
    "CapabilityAlreadyRegisteredError",
    "CapabilityNotFoundError",
    # Knowledge
    "RepositoryKnowledge",
    # Provider + Context
    "RepositoryIntelligenceProvider",
    "RepositoryIntelligenceContext",
    # Models
    "RepositoryObservation",
    "RepositoryPattern",
    "RepositoryInsight",
    "RepositoryRecommendation",
    "RepositoryIntelligenceResult",
    "CapabilityDiagnostics",
    "RepositoryIntelligenceMetrics",
    # Enums
    "ObservationKind",
    "InsightKind",
    "CapabilityStatus",
]
