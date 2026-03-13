"""
GA-7C Repository Capability Intelligence — public package interface.

This package provides the first feature built directly on top of
Repository Semantic Memory (GA-7B). It transforms accumulated
engineering memory into practical developer assistance.

Architectural position
----------------------
  Repository Semantic Memory (GA-7B)
            ↓
  RepositoryCapabilityEngine (GA-7C)
    ├── CapabilityDiscoveryEngine
    ├── CapabilityCatalog
    ├── DuplicateCapabilityDetector
    ├── EngineeringRecommendationEngine
    └── RepositorySearchEngine
            ↓
  Consumers: CLI, Dashboard, IDE Plugin, AI Copilot

Consumer-facing entry point
----------------------------
  from venruk.intelligence.capabilities import RepositoryCapabilityEngine

  engine = RepositoryCapabilityEngine()
  result = engine.analyze(memory)
  caps = result.capabilities
  recs = result.recommendations
  search = engine.search("authentication", memory)
"""
from venruk.intelligence.capabilities.capability_models import (
    CAPABILITY_VERSION,
    CapabilityIdentity,
    CapabilityStatus,
    RepositoryCapability,
)
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.capabilities.discovery import CapabilityDiscoveryEngine
from venruk.intelligence.capabilities.duplicate import (
    DuplicateCapabilityDetector,
    DuplicateReport,
)
from venruk.intelligence.capabilities.engine import (
    CapabilityDiagnostics,
    CapabilityEngineMetrics,
    CapabilityIntelligenceResult,
    RepositoryCapabilityEngine,
)
from venruk.intelligence.capabilities.recommendation import (
    EngineeringRecommendation,
    EngineeringRecommendationEngine,
    ImpactLevel,
    RecommendationType,
)
from venruk.intelligence.capabilities.search import (
    RepositorySearchEngine,
    SearchResult,
)

__all__ = [
    # Version
    "CAPABILITY_VERSION",
    # Core models
    "RepositoryCapability",
    "CapabilityIdentity",
    "CapabilityStatus",
    # Discovery
    "CapabilityDiscoveryEngine",
    # Catalog
    "CapabilityCatalog",
    # Duplicate detection
    "DuplicateCapabilityDetector",
    "DuplicateReport",
    # Recommendations
    "EngineeringRecommendationEngine",
    "EngineeringRecommendation",
    "RecommendationType",
    "ImpactLevel",
    # Search
    "RepositorySearchEngine",
    "SearchResult",
    # Engine
    "RepositoryCapabilityEngine",
    "CapabilityIntelligenceResult",
    "CapabilityEngineMetrics",
    "CapabilityDiagnostics",
]