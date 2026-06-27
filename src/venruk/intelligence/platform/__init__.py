"""
GA-7D Engineering Intelligence Platform — unified public API.

The single entry point for all Venruk intelligence consumers.

Usage
-----
::

    from venruk.intelligence.platform import (
        EngineeringIntelligencePlatform,
        PlatformConfig,
        PlatformResult,
        PlatformSummary,
    )

    # From an IntelligenceContext:
    platform = EngineeringIntelligencePlatform(context=ctx)
    result = platform.analyze()
    health = platform.repository_health()
    caps = platform.capabilities()
    similar = platform.similar_capabilities("cap.123")
    results = platform.search("authentication")
    summary = platform.summary()

    # Backward-compatible GA-7A orchestrator access:
    from venruk.intelligence.platform import (
        EngineeringIntelligenceOrchestrator,
        OrchestratorConfig,
        OrchestratorProvider,
    )
"""
# GA-7A (existing, backward-compatible)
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

# GA-7D (new unified platform API)
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.intelligence.platform.platform_models import (
    PLATFORM_API_VERSION,
    PlatformConfig,
    PlatformResult,
    PlatformSummary,
)

__all__ = [
    # Versions
    "PLATFORM_VERSION",
    "ORCHESTRATOR_ENGINE_VERSION",
    "PLATFORM_API_VERSION",
    # GA-7D: Unified platform (canonical entry point)
    "EngineeringIntelligencePlatform",
    "PlatformConfig",
    "PlatformResult",
    "PlatformSummary",
    # GA-7A: Orchestrator (backward-compatible)
    "EngineeringIntelligenceOrchestrator",
    "OrchestratorConfig",
    "PlatformVersions",
    "IntelligenceSummary",
    "OrchestratorMetrics",
    "OrchestratorDiagnostics",
    "EngineStatus",
    "OrchestratorProvider",
]