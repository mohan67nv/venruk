"""OrchestratorDiagnostics — per-engine audit trail for one orchestrator run."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EngineStatus:
    """Status record for a single engine execution."""
    engine_name: str
    ran: bool = False
    cached: bool = False
    skipped: bool = False
    error: str = ""
    elapsed_ms: float = 0.0

    @property
    def succeeded(self) -> bool:
        return self.ran and not self.error

    @property
    def status_label(self) -> str:
        if self.error:
            return "error"
        if self.cached:
            return "cached"
        if self.skipped:
            return "skipped"
        if self.ran:
            return "ok"
        return "not_run"


@dataclass(frozen=True)
class OrchestratorDiagnostics:
    """
    Aggregated per-engine diagnostics for the orchestrator.

    Consumed by dashboard health panels, enterprise audit endpoints,
    and CLI verbose output.

    Fields
    ------
    query_engine:       status of RepositoryQueryEngine construction.
    repository_engine:  status of RepositoryIntelligenceEngine.run().
    knowledge_engine:   status of KnowledgeEngine.build_context().
    reasoning_engine:   status of ReasoningEngine.reason().
    correlation_engine: status of CorrelationEngine.correlate().
    evolution_engine:   status of EvolutionEngine.analyze().
    platform_version:   schema version.
    knowledge_version:  GA-5D version.
    reasoning_version:  GA-6A version.
    correlation_version: GA-6B version.
    evolution_version:  GA-6C version.
    warnings:           non-fatal issues encountered.
    errors:             fatal issues encountered.
    trust_status:       opaque trust metadata (future TF-1 integration).
    """
    query_engine: EngineStatus = None  # type: ignore[assignment]
    repository_engine: EngineStatus = None  # type: ignore[assignment]
    knowledge_engine: EngineStatus = None  # type: ignore[assignment]
    reasoning_engine: EngineStatus = None  # type: ignore[assignment]
    correlation_engine: EngineStatus = None  # type: ignore[assignment]
    evolution_engine: EngineStatus = None  # type: ignore[assignment]
    platform_version: str = ""
    knowledge_version: str = ""
    reasoning_version: str = ""
    correlation_version: str = ""
    evolution_version: str = ""
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    trust_status: str = "not_evaluated"

    def __post_init__(self) -> None:
        # Replace None sentinels with default EngineStatus objects.
        for fname in (
            "query_engine", "repository_engine", "knowledge_engine",
            "reasoning_engine", "correlation_engine", "evolution_engine",
        ):
            if object.__getattribute__(self, fname) is None:
                object.__setattr__(self, fname, EngineStatus(fname))

    @property
    def all_succeeded(self) -> bool:
        return all(
            s.succeeded or s.skipped
            for s in (
                self.query_engine,
                self.repository_engine,
                self.knowledge_engine,
                self.reasoning_engine,
                self.correlation_engine,
                self.evolution_engine,
            )
            if s is not None
        )

    @property
    def engine_statuses(self) -> tuple[EngineStatus, ...]:
        return (
            self.query_engine,
            self.repository_engine,
            self.knowledge_engine,
            self.reasoning_engine,
            self.correlation_engine,
            self.evolution_engine,
        )
