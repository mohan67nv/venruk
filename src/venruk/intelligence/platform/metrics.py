"""OrchestratorMetrics — aggregated performance counters for one orchestrator run."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OrchestratorMetrics:
    """
    Aggregated timing and cache stats for a single orchestrator instance lifetime.

    All times in milliseconds.

    Fields
    ------
    query_engine_build_ms:   time to construct RepositoryQueryEngine.
    repository_engine_ms:    time for RepositoryIntelligenceEngine.run().
    knowledge_engine_ms:     time for KnowledgeEngine.build_context().
    reasoning_engine_ms:     time for ReasoningEngine.reason().
    correlation_engine_ms:   time for CorrelationEngine.correlate().
    evolution_engine_ms:     time for EvolutionEngine.analyze().
    total_ms:                wall-clock from first call to last result.
    cache_hits:              number of times a cached result was returned.
    cache_misses:            number of times computation was triggered.
    engines_run:             number of engines actually executed.
    engines_skipped:         number of engines skipped (config or insufficient data).
    engines_errored:         number of engines that raised exceptions.
    """
    query_engine_build_ms: float = 0.0
    repository_engine_ms: float = 0.0
    knowledge_engine_ms: float = 0.0
    reasoning_engine_ms: float = 0.0
    correlation_engine_ms: float = 0.0
    evolution_engine_ms: float = 0.0
    total_ms: float = 0.0
    cache_hits: int = 0
    cache_misses: int = 0
    engines_run: int = 0
    engines_skipped: int = 0
    engines_errored: int = 0

    @property
    def compute_ms(self) -> float:
        """Total compute time (sum of individual engine times)."""
        return (
            self.query_engine_build_ms
            + self.repository_engine_ms
            + self.knowledge_engine_ms
            + self.reasoning_engine_ms
            + self.correlation_engine_ms
            + self.evolution_engine_ms
        )
