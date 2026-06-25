"""
GA-7A Engineering Intelligence Orchestrator.

The single entry point for all Venruk intelligence consumers.

Architecture position
---------------------
  IntelligenceContext (GA-4C)
      ↓
  RepositoryQueryEngine (GA-4D)     ─┐
  RepositoryIntelligenceEngine (GA-5A) ─┤
  KnowledgeEngine (GA-5D)           ─┤  ← orchestrated in dependency order
  ReasoningEngine (GA-6A)           ─┤
  CorrelationEngine (GA-6B)         ─┤
  EvolutionEngine (GA-6C)           ─┘
      ↓
  EngineeringIntelligenceOrchestrator   ← this file (GA-7A)
      ↓
  Public API: summary(), repository_dna(), knowledge(), reasoning(),
              correlation(), evolution(), decisions(), initiatives(),
              metrics(), diagnostics(), analysis_complete(), …
      ↓
  Dashboard / CLI / REST / AI Copilot / IDE plugins

Execution model
---------------
LAZY + CACHED.
  Every engine runs at most once per orchestrator instance.
  Results are stored in private attributes after first computation.
  Repeated calls return the cached result with zero recomputation.
  No engine runs until a consumer method is called.

Dependency graph
----------------
  IntelligenceContext
      └─ RepositoryQueryEngine (no upstream deps)
          └─ RepositoryKnowledge (wraps context + rqe)
              └─ RepositoryIntelligenceEngine.run()
                  └─ RepositoryDNA (extracted from capability results)
                      └─ KnowledgeEngine.build_context()
                          └─ ReasoningEngine.reason()
                              └─ CorrelationEngine.correlate()
                                  └─ EvolutionEngine.analyze()

Error isolation
---------------
Each engine execution is wrapped in try/except.
A failing engine records its error in OrchestratorDiagnostics
but does NOT abort subsequent engines.
analysis_complete() returns False if any requested engine failed.

Performance invariants
----------------------
- O(E₁ + E₂ + … + Eₙ) total — one pass per engine, no duplication.
- Zero repository traversal, zero filesystem I/O during analysis.
- RepositoryQueryEngine indexes built once; reused by all consumers.
- KnowledgeRegistry built once; reused by ReasoningEngine and CorrelationEngine.

Trust Review (TF-1)
-------------------
All provenance (version strings, produced_at, scan_id) is propagated
through every layer and surfaced in OrchestratorDiagnostics and
IntelligenceSummary.  No trust metadata is discarded.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from venruk.intelligence.platform.diagnostics import EngineStatus, OrchestratorDiagnostics
from venruk.intelligence.platform.metrics import OrchestratorMetrics
from venruk.intelligence.platform.models import (
    ORCHESTRATOR_ENGINE_VERSION,
    PLATFORM_VERSION,
    IntelligenceSummary,
    OrchestratorConfig,
    PlatformVersions,
)

if TYPE_CHECKING:
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.intelligence.correlation.models import CorrelationResult, EngineeringInitiative
    from venruk.intelligence.evolution.models import RepositoryEvolution
    from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
    from venruk.intelligence.reasoning.diagnostics import ReasoningResult
    from venruk.intelligence.reasoning.models import EngineeringDecision
    from venruk.intelligence.repository.dna import RepositoryDNA
    from venruk.intelligence.repository.models import RepositoryIntelligenceResult
    from venruk.intelligence.query.engine import RepositoryQueryEngine


_SENTINEL = object()  # marker for "not yet computed"


class EngineeringIntelligenceOrchestrator:
    """
    Lazy, cached, single-entry-point orchestrator for all Venruk intelligence.

    Construction
    ------------
    ::

        from venruk.intelligence.platform import EngineeringIntelligenceOrchestrator
        from venruk.intelligence.platform.models import OrchestratorConfig

        orchestrator = EngineeringIntelligenceOrchestrator(
            context=intelligence_context,
            config=OrchestratorConfig(run_evolution=False),
        )

    Public API
    ----------
    ::

        orchestrator.analysis_complete()   # bool
        orchestrator.summary()             # IntelligenceSummary
        orchestrator.repository_dna()      # RepositoryDNA | None
        orchestrator.knowledge()           # EngineeringKnowledgeContext | None
        orchestrator.reasoning()           # ReasoningResult | None
        orchestrator.correlation()         # CorrelationResult | None
        orchestrator.evolution()           # RepositoryEvolution | None
        orchestrator.decisions()           # tuple[EngineeringDecision, ...]
        orchestrator.initiatives()         # tuple[EngineeringInitiative, ...]
        orchestrator.metrics()             # OrchestratorMetrics
        orchestrator.diagnostics()         # OrchestratorDiagnostics
        orchestrator.repository_health()   # float | None  (0–10)
        orchestrator.query_engine()        # RepositoryQueryEngine | None

    Reserved API (not yet implemented, raise NotImplementedError)
    -------------------------------------------------------------
    ::

        orchestrator.search(query)         # reserved for GA-7B
        orchestrator.ask(question)         # reserved for AI Copilot

    Immutability guarantee
    ----------------------
    The orchestrator is effectively immutable after construction.
    Computed results are cached but never reassigned externally.
    All result objects are frozen dataclasses from their respective engines.
    """

    PLATFORM_VERSION: str = PLATFORM_VERSION
    ENGINE_VERSION: str = ORCHESTRATOR_ENGINE_VERSION

    def __init__(
        self,
        context: "IntelligenceContext",
        config: OrchestratorConfig | None = None,
    ) -> None:
        self._context = context
        self._config = config or OrchestratorConfig()

        # Timing accumulators (mutable, private)
        self._t_qe: float = 0.0
        self._t_re: float = 0.0
        self._t_ke: float = 0.0
        self._t_reason: float = 0.0
        self._t_corr: float = 0.0
        self._t_evo: float = 0.0
        self._t_start: float = time.monotonic()

        # Cache sentinels — _SENTINEL means "not yet computed", None means "ran but no output"
        self._cache_qe: Any = _SENTINEL
        self._cache_repo: Any = _SENTINEL
        self._cache_dna: Any = _SENTINEL
        self._cache_knowledge: Any = _SENTINEL
        self._cache_reasoning: Any = _SENTINEL
        self._cache_correlation: Any = _SENTINEL
        self._cache_evolution: Any = _SENTINEL
        self._cache_summary: Any = _SENTINEL
        self._cache_metrics: Any = _SENTINEL
        self._cache_diagnostics: Any = _SENTINEL

        # Engine status records (mutable accumulators, frozen when diagnostics() is called)
        self._status_qe = EngineStatus("query_engine")
        self._status_repo = EngineStatus("repository_engine")
        self._status_ke = EngineStatus("knowledge_engine")
        self._status_reason = EngineStatus("reasoning_engine")
        self._status_corr = EngineStatus("correlation_engine")
        self._status_evo = EngineStatus("evolution_engine")

        # Warning / error accumulator
        self._warnings: list[str] = []
        self._errors: list[str] = []

        # Cache hit/miss counters
        self._hits = 0
        self._misses = 0

    # ── Core lazy computation methods ─────────────────────────────────────────

    def query_engine(self) -> "RepositoryQueryEngine | None":
        """Build or return cached RepositoryQueryEngine."""
        if self._cache_qe is not _SENTINEL:
            self._hits += 1
            return self._cache_qe  # type: ignore[return-value]
        self._misses += 1
        t0 = time.monotonic()
        try:
            from venruk.intelligence.query.engine import RepositoryQueryEngine
            rqe = RepositoryQueryEngine(self._context)
            self._cache_qe = rqe
            self._t_qe = (time.monotonic() - t0) * 1000
            self._status_qe = EngineStatus("query_engine", ran=True, elapsed_ms=self._t_qe)
        except Exception as exc:  # noqa: BLE001
            self._cache_qe = None
            self._t_qe = (time.monotonic() - t0) * 1000
            msg = f"RepositoryQueryEngine failed: {exc}"
            self._errors.append(msg)
            self._status_qe = EngineStatus("query_engine", ran=True, error=msg, elapsed_ms=self._t_qe)
        return self._cache_qe  # type: ignore[return-value]

    def _repository_result(self) -> "RepositoryIntelligenceResult | None":
        """Run RepositoryIntelligenceEngine (DNA + patterns) or return cache."""
        if self._cache_repo is not _SENTINEL:
            if self._cache_repo is not None:
                self._hits += 1
            return self._cache_repo  # type: ignore[return-value]
        self._misses += 1
        rqe = self.query_engine()
        if rqe is None:
            self._cache_repo = None
            self._status_repo = EngineStatus("repository_engine", skipped=True)
            return None
        t0 = time.monotonic()
        try:
            from venruk.intelligence.repository.engine import RepositoryIntelligenceEngine
            from venruk.intelligence.repository.knowledge import RepositoryKnowledge
            from venruk.intelligence.repository.registry import CapabilityRegistry
            from venruk.intelligence.repository.capabilities.dna import RepositoryDNACapability
            from venruk.intelligence.repository.capabilities.pattern import RepositoryPatternCapability

            registry = CapabilityRegistry()
            registry.register(RepositoryPatternCapability())
            registry.register(RepositoryDNACapability())

            knowledge = RepositoryKnowledge(self._context, rqe)
            repo_engine = RepositoryIntelligenceEngine(registry=registry)
            result = repo_engine.run(knowledge)
            self._cache_repo = result
            elapsed = (time.monotonic() - t0) * 1000
            self._t_re = elapsed
            self._status_repo = EngineStatus("repository_engine", ran=True, elapsed_ms=elapsed)
        except Exception as exc:  # noqa: BLE001
            self._cache_repo = None
            elapsed = (time.monotonic() - t0) * 1000
            self._t_re = elapsed
            msg = f"RepositoryIntelligenceEngine failed: {exc}"
            self._errors.append(msg)
            self._status_repo = EngineStatus("repository_engine", ran=True, error=msg, elapsed_ms=elapsed)
        return self._cache_repo  # type: ignore[return-value]

    def repository_dna(self) -> "RepositoryDNA | None":
        """Return RepositoryDNA from GA-5C (lazy, cached)."""
        if self._cache_dna is not _SENTINEL:
            if self._cache_dna is not None:
                self._hits += 1
            return self._cache_dna  # type: ignore[return-value]
        self._misses += 1
        repo_result = self._repository_result()
        if repo_result is None:
            self._cache_dna = None
            return None
        # DNA is stored in RepositoryObservation.metadata["repository_dna"]
        # for observations emitted by RepositoryDNACapability
        dna = None
        for obs in repo_result.observations:
            candidate = obs.metadata.get("repository_dna") if obs.metadata else None
            if candidate is not None:
                dna = candidate
                break
        # Fallback: run DNA capability directly if no observation carries it
        if dna is None:
            try:
                from venruk.intelligence.repository.capabilities.dna import RepositoryDNACapability
                from venruk.intelligence.repository.knowledge import RepositoryKnowledge
                rqe = self.query_engine()
                if rqe is not None:
                    knowledge = RepositoryKnowledge(self._context, rqe)
                    cap = RepositoryDNACapability()
                    obs_list = cap.run(knowledge)
                    for obs in obs_list:
                        candidate = obs.metadata.get("repository_dna") if obs.metadata else None
                        if candidate is not None:
                            dna = candidate
                            break
            except Exception as exc:  # noqa: BLE001
                self._warnings.append(f"RepositoryDNA fallback failed: {exc}")
        self._cache_dna = dna
        return dna

    def knowledge(self) -> "EngineeringKnowledgeContext | None":
        """Return EngineeringKnowledgeContext from GA-5D (lazy, cached)."""
        if self._cache_knowledge is not _SENTINEL:
            if self._cache_knowledge is not None:
                self._hits += 1
            return self._cache_knowledge  # type: ignore[return-value]
        self._misses += 1
        repo_result = self._repository_result()
        if repo_result is None:
            self._cache_knowledge = None
            self._status_ke = EngineStatus("knowledge_engine", skipped=True)
            return None
        t0 = time.monotonic()
        try:
            from venruk.intelligence.knowledge.engine import KnowledgeEngine
            ke = KnowledgeEngine()
            registry = ke.create_registry()
            # Ingest observations from repository intelligence result
            ke.ingest_observations(
                list(repo_result.observations),
                capability_id="repository-intelligence",
                registry=registry,
            )
            scan_id = (
                self._config.scan_id
                or self._context.scan_id
            )
            ctx = ke.build_context(scan_id, registry)
            self._cache_knowledge = ctx
            elapsed = (time.monotonic() - t0) * 1000
            self._t_ke = elapsed
            self._status_ke = EngineStatus("knowledge_engine", ran=True, elapsed_ms=elapsed)
        except Exception as exc:  # noqa: BLE001
            self._cache_knowledge = None
            elapsed = (time.monotonic() - t0) * 1000
            self._t_ke = elapsed
            msg = f"KnowledgeEngine failed: {exc}"
            self._errors.append(msg)
            self._status_ke = EngineStatus("knowledge_engine", ran=True, error=msg, elapsed_ms=elapsed)
        return self._cache_knowledge  # type: ignore[return-value]

    def reasoning(self) -> "ReasoningResult | None":
        """Return ReasoningResult from GA-6A (lazy, cached)."""
        if self._cache_reasoning is not _SENTINEL:
            if self._cache_reasoning is not None:
                self._hits += 1
            return self._cache_reasoning  # type: ignore[return-value]
        self._misses += 1
        if not self._config.run_reasoning:
            self._cache_reasoning = None
            self._status_reason = EngineStatus("reasoning_engine", skipped=True)
            return None
        knowledge_ctx = self.knowledge()
        if knowledge_ctx is None:
            self._cache_reasoning = None
            self._status_reason = EngineStatus("reasoning_engine", skipped=True)
            return None
        t0 = time.monotonic()
        try:
            from venruk.intelligence.reasoning.engine import ReasoningEngine
            result = ReasoningEngine().reason(knowledge_ctx, dna=self.repository_dna())
            self._cache_reasoning = result
            elapsed = (time.monotonic() - t0) * 1000
            self._t_reason = elapsed
            self._status_reason = EngineStatus("reasoning_engine", ran=True, elapsed_ms=elapsed)
        except Exception as exc:  # noqa: BLE001
            self._cache_reasoning = None
            elapsed = (time.monotonic() - t0) * 1000
            self._t_reason = elapsed
            msg = f"ReasoningEngine failed: {exc}"
            self._errors.append(msg)
            self._status_reason = EngineStatus("reasoning_engine", ran=True, error=msg, elapsed_ms=elapsed)
        return self._cache_reasoning  # type: ignore[return-value]

    def correlation(self) -> "CorrelationResult | None":
        """Return CorrelationResult from GA-6B (lazy, cached)."""
        if self._cache_correlation is not _SENTINEL:
            if self._cache_correlation is not None:
                self._hits += 1
            return self._cache_correlation  # type: ignore[return-value]
        self._misses += 1
        if not self._config.run_correlation:
            self._cache_correlation = None
            self._status_corr = EngineStatus("correlation_engine", skipped=True)
            return None
        knowledge_ctx = self.knowledge()
        if knowledge_ctx is None:
            self._cache_correlation = None
            self._status_corr = EngineStatus("correlation_engine", skipped=True)
            return None
        reasoning_result = self.reasoning()
        decisions = reasoning_result.decisions if reasoning_result is not None else ()
        t0 = time.monotonic()
        try:
            from venruk.intelligence.correlation.engine import CorrelationEngine
            result = CorrelationEngine().correlate(
                knowledge_ctx,
                dna=self.repository_dna(),
                decisions=decisions,
            )
            self._cache_correlation = result
            elapsed = (time.monotonic() - t0) * 1000
            self._t_corr = elapsed
            self._status_corr = EngineStatus("correlation_engine", ran=True, elapsed_ms=elapsed)
        except Exception as exc:  # noqa: BLE001
            self._cache_correlation = None
            elapsed = (time.monotonic() - t0) * 1000
            self._t_corr = elapsed
            msg = f"CorrelationEngine failed: {exc}"
            self._errors.append(msg)
            self._status_corr = EngineStatus("correlation_engine", ran=True, error=msg, elapsed_ms=elapsed)
        return self._cache_correlation  # type: ignore[return-value]

    def evolution(self) -> "RepositoryEvolution | None":
        """Return RepositoryEvolution from GA-6C (lazy, cached)."""
        if self._cache_evolution is not _SENTINEL:
            if self._cache_evolution is not None:
                self._hits += 1
            return self._cache_evolution  # type: ignore[return-value]
        self._misses += 1
        if not self._config.run_evolution:
            self._cache_evolution = None
            self._status_evo = EngineStatus("evolution_engine", skipped=True)
            return None
        t0 = time.monotonic()
        try:
            from venruk.intelligence.evolution.diff import snapshot_from_platform
            from venruk.intelligence.evolution.engine import EvolutionEngine
            from venruk.intelligence.knowledge.models import KNOWLEDGE_VERSION
            from venruk.intelligence.reasoning.models import REASONING_VERSION
            from venruk.intelligence.correlation.models import CORRELATION_VERSION

            ts = self._config.captured_at or datetime.now(UTC)
            scan_id = self._config.scan_id or self._context.scan_id

            # Build current snapshot from all available results
            current_snap = snapshot_from_platform(
                scan_id=scan_id,
                captured_at=ts,
                dna=self.repository_dna(),
                reasoning_result=self.reasoning(),
                correlation_result=self.correlation(),
                knowledge_version=KNOWLEDGE_VERSION,
                reasoning_version=REASONING_VERSION,
                correlation_version=CORRELATION_VERSION,
            )

            # Merge prior snapshots from config with the current one
            all_snaps = list(self._config.evolution_snapshots) + [current_snap]
            result = EvolutionEngine().analyze(all_snaps)
            self._cache_evolution = result
            elapsed = (time.monotonic() - t0) * 1000
            self._t_evo = elapsed
            self._status_evo = EngineStatus("evolution_engine", ran=True, elapsed_ms=elapsed)
        except Exception as exc:  # noqa: BLE001
            self._cache_evolution = None
            elapsed = (time.monotonic() - t0) * 1000
            self._t_evo = elapsed
            msg = f"EvolutionEngine failed: {exc}"
            self._errors.append(msg)
            self._status_evo = EngineStatus("evolution_engine", ran=True, error=msg, elapsed_ms=elapsed)
        return self._cache_evolution  # type: ignore[return-value]

    # ── Convenience accessors ──────────────────────────────────────────────────

    def decisions(self) -> tuple["EngineeringDecision", ...]:
        """Return all EngineeringDecision objects from GA-6A."""
        r = self.reasoning()
        return r.decisions if r is not None else ()

    def initiatives(self) -> tuple["EngineeringInitiative", ...]:
        """Return all EngineeringInitiative objects from GA-6B."""
        r = self.correlation()
        return r.initiatives if r is not None else ()

    def repository_health(self) -> float | None:
        """Repository health score (0–10) from RepositoryDNA."""
        dna = self.repository_dna()
        return dna.repository_health_score if dna is not None else None

    def analysis_complete(self) -> bool:
        """
        True when all requested engines ran without error.

        A summary is still produced when this returns False, but results
        from failed engines will be None.
        """
        statuses = [
            self._status_qe,
            self._status_repo,
            self._status_ke,
            self._status_reason if self._config.run_reasoning else None,
            self._status_corr if self._config.run_correlation else None,
            self._status_evo if self._config.run_evolution else None,
        ]
        return all(
            (s.succeeded or s.skipped) for s in statuses if s is not None
        )

    # ── Aggregated outputs ─────────────────────────────────────────────────────

    def metrics(self) -> OrchestratorMetrics:
        """Return aggregated OrchestratorMetrics."""
        if self._cache_metrics is not _SENTINEL:
            self._hits += 1
            return self._cache_metrics  # type: ignore[return-value]
        total_ms = (time.monotonic() - self._t_start) * 1000
        m = OrchestratorMetrics(
            query_engine_build_ms=self._t_qe,
            repository_engine_ms=self._t_re,
            knowledge_engine_ms=self._t_ke,
            reasoning_engine_ms=self._t_reason,
            correlation_engine_ms=self._t_corr,
            evolution_engine_ms=self._t_evo,
            total_ms=round(total_ms, 3),
            cache_hits=self._hits,
            cache_misses=self._misses,
            engines_run=sum(
                1 for s in (
                    self._status_qe, self._status_repo, self._status_ke,
                    self._status_reason, self._status_corr, self._status_evo,
                ) if s.ran
            ),
            engines_skipped=sum(
                1 for s in (
                    self._status_qe, self._status_repo, self._status_ke,
                    self._status_reason, self._status_corr, self._status_evo,
                ) if s.skipped
            ),
            engines_errored=sum(
                1 for s in (
                    self._status_qe, self._status_repo, self._status_ke,
                    self._status_reason, self._status_corr, self._status_evo,
                ) if s.error
            ),
        )
        self._cache_metrics = m
        return m

    def diagnostics(self) -> OrchestratorDiagnostics:
        """Return aggregated OrchestratorDiagnostics."""
        if self._cache_diagnostics is not _SENTINEL:
            self._hits += 1
            return self._cache_diagnostics  # type: ignore[return-value]
        from venruk.intelligence.knowledge.models import KNOWLEDGE_VERSION
        from venruk.intelligence.reasoning.models import REASONING_VERSION
        from venruk.intelligence.correlation.models import CORRELATION_VERSION
        from venruk.intelligence.evolution.models import EVOLUTION_VERSION
        d = OrchestratorDiagnostics(
            query_engine=self._status_qe,
            repository_engine=self._status_repo,
            knowledge_engine=self._status_ke,
            reasoning_engine=self._status_reason,
            correlation_engine=self._status_corr,
            evolution_engine=self._status_evo,
            platform_version=PLATFORM_VERSION,
            knowledge_version=KNOWLEDGE_VERSION,
            reasoning_version=REASONING_VERSION,
            correlation_version=CORRELATION_VERSION,
            evolution_version=EVOLUTION_VERSION,
            warnings=tuple(self._warnings),
            errors=tuple(self._errors),
            trust_status="not_evaluated",
        )
        self._cache_diagnostics = d
        return d

    def summary(self) -> IntelligenceSummary:
        """
        Return a single IntelligenceSummary containing all key scalars.

        Triggers lazy execution of all requested engines.
        """
        if self._cache_summary is not _SENTINEL:
            self._hits += 1
            return self._cache_summary  # type: ignore[return-value]

        # Trigger full execution pipeline
        _ = self.query_engine()
        _ = self._repository_result()
        dna = self.repository_dna()
        _ = self.knowledge()
        reasoning_result = self.reasoning()
        correlation_result = self.correlation()
        evolution_result = self.evolution()

        # Version snapshot
        from venruk.intelligence.knowledge.models import KNOWLEDGE_VERSION
        from venruk.intelligence.reasoning.models import REASONING_VERSION
        from venruk.intelligence.correlation.models import CORRELATION_VERSION
        from venruk.intelligence.evolution.models import EVOLUTION_VERSION

        versions = PlatformVersions(
            knowledge_version=KNOWLEDGE_VERSION,
            reasoning_version=REASONING_VERSION,
            correlation_version=CORRELATION_VERSION,
            evolution_version=EVOLUTION_VERSION,
        )

        # RQE scalars
        rqe = self._cache_qe if self._cache_qe is not _SENTINEL else None
        finding_count = None
        critical_count = None
        high_count = None
        if rqe is not None:
            try:
                from venruk.core.models import Severity
                finding_count = len(rqe.find_findings())
                critical_count = len(rqe.find_by_severity(Severity.CRITICAL))
                high_count = len(rqe.find_by_severity(Severity.HIGH))
            except Exception:  # noqa: BLE001
                pass

        s = IntelligenceSummary(
            scan_id=self._config.scan_id or self._context.scan_id,
            produced_at=datetime.now(UTC),
            analysis_complete=self.analysis_complete(),
            platform_versions=versions,
            # DNA scalars
            repository_health_score=dna.repository_health_score if dna else None,
            health_grade=dna.health_grade() if dna else None,
            testing_maturity_level=dna.testing_maturity.level if dna else None,
            security_maturity_level=dna.security_maturity.level if dna else None,
            documentation_maturity_level=dna.documentation_maturity.level if dna else None,
            owner_concentration=(
                dna.ownership_distribution[0].fraction
                if dna and dna.ownership_distribution else None
            ),
            # Query engine scalars
            finding_count=finding_count,
            critical_finding_count=critical_count,
            high_finding_count=high_count,
            # Reasoning scalars
            decision_count=(
                reasoning_result.decision_count if reasoning_result else None
            ),
            high_priority_decision_count=(
                len(reasoning_result.high_priority_decisions) if reasoning_result else None
            ),
            # Correlation scalars
            correlation_count=(
                correlation_result.correlation_count if correlation_result else None
            ),
            initiative_count=(
                correlation_result.initiative_count if correlation_result else None
            ),
            root_cause_count=(
                len(correlation_result.root_causes) if correlation_result else None
            ),
            # Evolution scalars
            improving_trend_count=(
                len(evolution_result.improving_trends) if evolution_result else None
            ),
            degrading_trend_count=(
                len(evolution_result.degrading_trends) if evolution_result else None
            ),
            unstable_trend_count=(
                len(evolution_result.unstable_trends) if evolution_result else None
            ),
            recurring_issue_count=(
                evolution_result.metrics.recurring_issues_detected
                if evolution_result else None
            ),
            analysis_period_days=(
                evolution_result.metrics.period_days if evolution_result else None
            ),
        )
        self._cache_summary = s
        return s

    # ── Reserved API ──────────────────────────────────────────────────────────

    def search(self, query: str) -> None:
        """Reserved for GA-7B Repository Semantic Search."""
        raise NotImplementedError(
            "search() is reserved for GA-7B Repository Semantic Search. "
            "Use query_engine() for structured queries."
        )

    def ask(self, question: str) -> None:
        """Reserved for AI Copilot integration."""
        raise NotImplementedError(
            "ask() is reserved for the AI Copilot. "
            "Use summary() or decisions() for structured intelligence."
        )
