"""
GA-7A Engineering Intelligence Platform — public API.

The single entry point for all Venruk intelligence consumers.

Usage
-----
::

    from venruk.intelligence.platform import (
        EngineeringIntelligenceOrchestrator,
        OrchestratorConfig,
        OrchestratorProvider,
    )

    # From a pre-loaded IntelligenceContext:
    orchestrator = EngineeringIntelligenceOrchestrator(
        context=intelligence_context,
        config=OrchestratorConfig(),
    )

    # Or via the convenience provider:
    provider = OrchestratorProvider()
    orchestrator = provider.from_context(intelligence_context)

    # Lazy API — engines run only when first accessed:
    dna     = orchestrator.repository_dna()
    summary = orchestrator.summary()
    print(summary.health_score_str)
"""
from venruk.intelligence.platform.diagnostics import EngineStatus, OrchestratorDiagnostics
from venruk.intelligence.platform.metrics import OrchestratorMetrics
from venruk.intelligence.platform.models import (
    ORCHESTRATOR_ENGINE_VERSION,
    PLATFORM_VERSION,
    IntelligenceSummary,
    OrchestratorConfig,
    PlatformVersions,
)
from venruk.intelligence.platform.orchestrator import EngineeringIntelligenceOrchestrator
from venruk.intelligence.platform.provider import OrchestratorProvider

__all__ = [
    # Version
    "PLATFORM_VERSION",
    "ORCHESTRATOR_ENGINE_VERSION",
    # Core orchestrator
    "EngineeringIntelligenceOrchestrator",
    # Config
    "OrchestratorConfig",
    "PlatformVersions",
    # Summary
    "IntelligenceSummary",
    # Metrics
    "OrchestratorMetrics",
    # Diagnostics
    "OrchestratorDiagnostics",
    "EngineStatus",
    # Provider
    "OrchestratorProvider",
]
