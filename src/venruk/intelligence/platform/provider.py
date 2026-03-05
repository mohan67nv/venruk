"""
OrchestratorProvider — convenience factory for EngineeringIntelligenceOrchestrator.

For consumers that already have an IntelligenceContextProvider, this module
provides a single-call factory that wires everything together.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.intelligence.platform.models import OrchestratorConfig

if TYPE_CHECKING:
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.intelligence.platform.orchestrator import EngineeringIntelligenceOrchestrator


class OrchestratorProvider:
    """
    Convenience factory for EngineeringIntelligenceOrchestrator.

    Creates an orchestrator from an IntelligenceContext (already loaded
    from the Intelligence Store).

    Usage
    -----
    ::

        from venruk.intelligence.context import IntelligenceContextProvider
        from venruk.intelligence.platform.provider import OrchestratorProvider

        ctx_provider = IntelligenceContextProvider(store)
        ctx = ctx_provider.latest()

        provider = OrchestratorProvider()
        orchestrator = provider.from_context(ctx)

        dna     = orchestrator.repository_dna()
        summary = orchestrator.summary()
    """

    def from_context(
        self,
        context: "IntelligenceContext",
        config: OrchestratorConfig | None = None,
    ) -> "EngineeringIntelligenceOrchestrator":
        """
        Build an EngineeringIntelligenceOrchestrator from an IntelligenceContext.

        Parameters
        ----------
        context: pre-loaded IntelligenceContext from the Intelligence Store.
        config:  optional OrchestratorConfig; defaults to OrchestratorConfig().

        Returns
        -------
        EngineeringIntelligenceOrchestrator — lazy, cacheing, immutable API.
        """
        from venruk.intelligence.platform.orchestrator import EngineeringIntelligenceOrchestrator

        return EngineeringIntelligenceOrchestrator(
            context=context,
            config=config or OrchestratorConfig(),
        )
