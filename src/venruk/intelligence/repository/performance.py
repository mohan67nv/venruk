"""
Repository Intelligence — Performance Review constants and budgets.

Every intelligence engine MUST satisfy this Performance Review before
being merged into main.  This module defines the platform-wide budgets,
complexity targets, and resource policies.

Design principles
-----------------
1. Developers should never feel that Venruk slows their machine.
2. Intelligence must increase while resource consumption grows
   sub-linearly whenever possible.
3. Repository-wide operations should be index-driven.
4. No engine should repeatedly compute information that already exists.

Performance Review checklist (mandatory for every new engine)
--------------------------------------------------------------
✓ Time complexity documented
✓ Memory complexity documented
✓ Disk I/O budget stated
✓ CPU behavior stated
✓ Cache strategy defined
✓ Streaming opportunities identified
✓ Lazy-loading opportunities identified
✓ Parallelization opportunities identified
✓ Incremental execution opportunities identified
✓ Expected latency stated
✓ Worst-case behavior documented
"""
from __future__ import annotations

from dataclasses import dataclass


# ── Per-run performance budgets ───────────────────────────────────────────────

@dataclass(frozen=True)
class PerformanceBudget:
    """
    Resource budget for one RepositoryIntelligenceEngine.run() call.

    These are advisory targets, not hard limits (no enforcement in GA-5A).
    Enforcement is planned for GA-5M (Resource Guardrails).

    Defaults represent comfortable budgets for a 50k-line codebase with
    10 registered capabilities running on a developer laptop.

    Fields
    ------
    max_duration_ms:
        Total engine run must complete within this many milliseconds.
    max_memory_mb:
        Peak RSS memory delta allowed during the run.
    max_disk_reads:
        Maximum file read operations.  0 = no disk reads during run
        (all data must be pre-loaded into IntelligenceContext).
    max_disk_writes:
        Maximum file write operations.  0 = engine never writes to disk.
    max_observations:
        Maximum observations the engine may produce.
        Prevents unbounded output on pathological repositories.
    max_patterns:
        Maximum patterns the engine may produce.
    max_recommendations:
        Maximum recommendations the engine may produce.
    max_insights:
        Maximum cross-capability insights synthesized.
    """
    max_duration_ms: float = 5_000.0
    max_memory_mb: float = 256.0
    max_disk_reads: int = 0
    max_disk_writes: int = 0
    max_observations: int = 10_000
    max_patterns: int = 1_000
    max_recommendations: int = 500
    max_insights: int = 100

    def is_within_budget(
        self,
        duration_ms: float,
        memory_mb: float = 0.0,
        observation_count: int = 0,
    ) -> bool:
        """Return True when all checked metrics are within budget."""
        if duration_ms > self.max_duration_ms:
            return False
        if memory_mb > self.max_memory_mb:
            return False
        if observation_count > self.max_observations:
            return False
        return True


# Pre-defined budgets for common deployment profiles
BUDGET_DEVELOPER = PerformanceBudget(
    max_duration_ms=5_000.0,
    max_memory_mb=256.0,
    max_disk_reads=0,
    max_disk_writes=0,
)

BUDGET_CI = PerformanceBudget(
    max_duration_ms=30_000.0,
    max_memory_mb=512.0,
    max_disk_reads=0,
    max_disk_writes=0,
)

BUDGET_SERVER = PerformanceBudget(
    max_duration_ms=60_000.0,
    max_memory_mb=2048.0,
    max_disk_reads=0,
    max_disk_writes=0,
)


@dataclass(frozen=True)
class ResourcePolicy:
    """
    Platform-wide resource governance policy for Repository Intelligence.

    ResourcePolicy defines platform-level invariants that all engines and
    capabilities must respect.  These complement PerformanceBudget
    (per-run targets) with hard architectural rules.

    Fields
    ------
    allow_disk_reads_during_run:
        If False, capabilities must not perform any disk reads during run().
        All data must arrive via RepositoryKnowledge.
        Default: False — enforces the store-first architecture.
    allow_disk_writes_during_run:
        If False, capabilities must not write to disk during run().
        Default: False — engines are pure computation.
    allow_network_during_run:
        If False, capabilities must not make network calls during run().
        Default: False — offline-first architecture.
    allow_ast_traversal:
        If False, capabilities must query via RepositoryKnowledge and never
        directly traverse AST nodes.
        Default: False — GA-5A enforces index-driven queries only.
    allow_graph_traversal:
        If False, capabilities must not directly traverse the code graph.
        Use RepositoryQueryEngine instead.
        Default: False — prevents O(V+E) traversal per capability.
    allow_parallel_capability_execution:
        If True, the engine may run capabilities in parallel.
        Default: False — GA-5A runs serially for determinism.
        Parallelization is a GA-5M reserved enhancement.
    max_capabilities_per_run:
        Hard limit on registered capabilities per engine instance.
    """
    allow_disk_reads_during_run: bool = False
    allow_disk_writes_during_run: bool = False
    allow_network_during_run: bool = False
    allow_ast_traversal: bool = False
    allow_graph_traversal: bool = False
    allow_parallel_capability_execution: bool = False
    max_capabilities_per_run: int = 64


# Default policy: strictest safe settings
DEFAULT_RESOURCE_POLICY = ResourcePolicy()

# Relaxed policy for testing
TEST_RESOURCE_POLICY = ResourcePolicy(
    allow_ast_traversal=True,
    allow_graph_traversal=True,
)
