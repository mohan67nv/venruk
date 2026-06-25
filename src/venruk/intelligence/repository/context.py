"""
RepositoryIntelligenceContext and RepositoryIntelligenceProvider — GA-5A.

RepositoryIntelligenceContext
    Immutable domain object that bundles the full intelligence result with
    the knowledge and provenance that produced it.  Consumers receive this
    and never access engine internals.

RepositoryIntelligenceProvider
    The entry point for obtaining repository intelligence.  Builds the
    knowledge, runs the engine, and returns a RepositoryIntelligenceContext.
    Analogous to IntelligenceContextProvider in the GA-4C layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge
    from venruk.intelligence.repository.models import RepositoryIntelligenceResult
    from venruk.intelligence.repository.registry import CapabilityRegistry


@dataclass(frozen=True)
class RepositoryIntelligenceContext:
    """
    Immutable result context for one repository intelligence run.

    Contains the full intelligence result alongside the knowledge and
    scan context that produced it.  Consumers receive this object and
    never access the engine or capability internals.

    Fields
    ------
    result:
        The complete RepositoryIntelligenceResult from the engine run.
    intelligence_context:
        The underlying IntelligenceContext (scan result, attack paths, etc.)
    scan_id:
        The scan this intelligence was produced from.
    capabilities_run:
        Number of capabilities that executed (for diagnostics).
    engine_version:
        Version string of the RepositoryIntelligenceEngine.
    """
    result: "RepositoryIntelligenceResult"
    intelligence_context: "IntelligenceContext"
    scan_id: str
    capabilities_run: int = 0
    engine_version: str = "repository-intelligence/1.0"

    @property
    def observations(self):
        return self.result.observations

    @property
    def patterns(self):
        return self.result.patterns

    @property
    def insights(self):
        return self.result.insights

    @property
    def recommendations(self):
        return self.result.recommendations

    @property
    def top_recommendations(self, n: int = 5):
        return self.result.top_recommendations(n)

    @property
    def metrics(self):
        return self.result.metrics

    @property
    def is_empty(self) -> bool:
        return self.result.is_empty


class RepositoryIntelligenceProvider:
    """
    Entry point for building repository intelligence.

    Assembles RepositoryKnowledge, runs the RepositoryIntelligenceEngine,
    and returns a RepositoryIntelligenceContext.

    This is the GA-5A equivalent of IntelligenceContextProvider.  Consumers
    depend only on this provider; they never instantiate the engine or
    knowledge objects directly.

    Parameters
    ----------
    intelligence_context:
        The IntelligenceContext loaded by IntelligenceContextProvider.
    registry:
        The CapabilityRegistry to use.  If None, uses the default registry.
    identity_context:
        Optional TF-1 identity context (future).
    audit_emitter:
        Optional TF-1 audit emitter (future).

    Usage
    -----
    ::

        # Full pipeline
        store = StoreFactory.resolve(project_root)
        provider = IntelligenceContextProvider(store)
        load_result = provider.load_latest()
        if load_result.ok:
            registry = CapabilityRegistry()
            registry.register(SecurityHotspotCapability())
            ri_provider = RepositoryIntelligenceProvider(
                load_result.context, registry=registry
            )
            ri_ctx = ri_provider.build()
            for rec in ri_ctx.top_recommendations:
                print(rec.title)
    """

    def __init__(
        self,
        intelligence_context: "IntelligenceContext",
        *,
        registry: "CapabilityRegistry | None" = None,
        identity_context: Any = None,
        audit_emitter: Any = None,
    ) -> None:
        self._intel_ctx = intelligence_context
        self._registry = registry
        self._identity_context = identity_context
        self._audit_emitter = audit_emitter

    def build(self) -> RepositoryIntelligenceContext:
        """
        Build and return a RepositoryIntelligenceContext.

        Constructs RepositoryKnowledge, runs the engine, and wraps
        the result in a RepositoryIntelligenceContext.

        Always returns a valid context — never raises.
        If no capabilities are registered, the result will be empty.
        """
        from venruk.intelligence.query.engine import RepositoryQueryEngine
        from venruk.intelligence.repository.engine import RepositoryIntelligenceEngine
        from venruk.intelligence.repository.knowledge import RepositoryKnowledge
        from venruk.intelligence.repository.registry import CapabilityRegistry

        registry = self._registry if self._registry is not None else CapabilityRegistry()
        query_engine = RepositoryQueryEngine(self._intel_ctx)
        knowledge = RepositoryKnowledge(
            context=self._intel_ctx,
            engine=query_engine,
        )
        ri_engine = RepositoryIntelligenceEngine(
            registry=registry,
            identity_context=self._identity_context,
            audit_emitter=self._audit_emitter,
        )
        result = ri_engine.run(knowledge)

        return RepositoryIntelligenceContext(
            result=result,
            intelligence_context=self._intel_ctx,
            scan_id=self._intel_ctx.scan_id,
            capabilities_run=result.metrics.capabilities_run,
            engine_version=result.engine_version,
        )
