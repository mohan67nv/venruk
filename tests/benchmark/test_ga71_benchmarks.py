"""GA-7.1 Benchmark Infrastructure — reusable performance measurement tools.

This module provides infrastructure for measuring performance of Venruk's
engineering intelligence pipeline. It is NOT a test suite — it produces
performance data for the engineering team to monitor over time.

Usage
-----
  python -m pytest tests/benchmark/test_ga71_benchmarks.py -v

  Or invoke specific benchmarks:
  pytest tests/benchmark/test_ga71_benchmarks.py -k "memory" -v

The benchmark infrastructure is designed to:
  1. Use deterministic test fixtures (reproducible results)
  2. Measure cold-start and warm-start scenarios
  3. Track performance across engine layers
  4. Support comparison across commits (CI pipeline)
"""
from __future__ import annotations

import time
import statistics
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Callable

from venruk.intelligence.memory.memory import RepositoryMemory
from venruk.intelligence.memory.store import InMemoryStore
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.graph import PersistentSemanticGraph


# ═══════════════════════════════════════════════════════════════════════════════
# Benchmark utilities
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class BenchmarkResult:
    """Result of a single benchmark run."""
    name: str
    iterations: int = field(repr=False)
    total_ms: float = 0.0
    mean_ms: float = 0.0
    median_ms: float = 0.0
    p95_ms: float = 0.0
    p99_ms: float = 0.0
    min_ms: float = 0.0
    max_ms: float = 0.0

    def __str__(self) -> str:
        return (
            f"{self.name}: mean={self.mean_ms:.1f}ms "
            f"(median={self.median_ms:.1f}ms, p95={self.p95_ms:.1f}ms, "
            f"{self.iterations} runs)"
        )


def run_benchmark(
    name: str,
    func: Callable[[], object],
    warmup: int = 3,
    iterations: int = 10,
) -> BenchmarkResult:
    """Run a deterministic benchmark on a given function.

    Parameters
    ----------
    name: human-readable benchmark name
    func: zero-arg callable to benchmark
    warmup: number of warm-up iterations (excluded from stats)
    iterations: number of measurement iterations

    Returns
    -------
    BenchmarkResult with descriptive statistics.
    """
    # Warm-up (JIT, cache priming)
    for _ in range(warmup):
        func()

    # Measure
    times: list[float] = []
    for _ in range(iterations):
        t0 = time.monotonic()
        func()
        times.append((time.monotonic() - t0) * 1000)  # ms

    times.sort()
    n = len(times)
    return BenchmarkResult(
        name=name,
        iterations=n,
        total_ms=sum(times),
        mean_ms=statistics.mean(times),
        median_ms=statistics.median(times),
        p95_ms=times[int(n * 0.95)] if n > 1 else times[0],
        p99_ms=times[int(n * 0.99)] if n > 1 else times[0],
        min_ms=times[0],
        max_ms=times[-1],
    )


def build_large_memory(
    entity_count: int = 1000,
    edge_factor: int = 3,
) -> tuple[RepositoryMemory, list[str]]:
    """Build a RepositoryMemory with many entities and edges for benchmarking.

    Creates a synthetic graph with `entity_count` entities and
    approximately entity_count * edge_factor edges in a chain topology.

    Parameters
    ----------
    entity_count: number of entities to create
    edge_factor: average edges per entity (approximate)

    Returns
    -------
    (RepositoryMemory, list of entity IDs for root and leaf)
    """
    mem = RepositoryMemory("benchmark-repo", InMemoryStore())
    ts = datetime.now(UTC)

    # Create entities
    ids: list[str] = []
    for i in range(entity_count):
        ident = StableEntityIdentity.build("module", f"Entity_{i:06d}")
        mem._graph.add_node(ident, scan_id="s1", scan_time=ts)
        mem._index.add_node(mem._graph.node(ident.canonical_id))
        ids.append(ident.canonical_id)

    # Create edges (chain topology: 0→1→2→...→n-1 plus random extra edges)
    for i in range(entity_count - 1):
        mem._graph.add_edge(ids[i], ids[i + 1], "depends_on", scan_id="s1")
    # Add some cross-links for realism
    for i in range(0, entity_count - 1, max(1, entity_count // edge_factor)):
        for j in range(1, edge_factor):
            if i + j < entity_count:
                mem._graph.add_edge(ids[i], ids[i + j], "refers_to", scan_id="s1")

    return mem, ids


# ═══════════════════════════════════════════════════════════════════════════════
# Benchmark tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestMemoryColdStart:
    """Benchmark cold-start memory construction at scale."""

    def test_bench_memory_build_1k(self):
        """Build RepositoryMemory with 1,000 entities and ~3,000 edges."""
        result = run_benchmark(
            "memory_build_1k",
            lambda: build_large_memory(1000, edge_factor=3),
            warmup=1,
            iterations=3,
        )
        print(f"\n  {result}")
        assert result.mean_ms < 5000, f"Memory build too slow: {result.mean_ms:.0f}ms"


class TestGraphTraversal:
    """Benchmark graph traversal performance."""

    def test_bench_bfs_small(self):
        """BFS traversal on 500 nodes with 3x edges (~1500 edges)."""
        mem, ids = build_large_memory(500, edge_factor=3)
        plat_mod = __import__("venruk.intelligence.platform.platform", fromlist=[
            "EngineeringIntelligencePlatform",
        ])
        platform = plat_mod.EngineeringIntelligencePlatform(memory=mem)

        def bench():
            platform.dependency_chain(ids[0], max_depth=10)

        result = run_benchmark("bfs_500", bench, warmup=3, iterations=10)
        print(f"\n  {result}")
        assert result.p95_ms < 50, f"BFS too slow: p95={result.p95_ms:.0f}ms"


class TestImpactBenchmarks:
    """Benchmark impact analysis."""

    def test_bench_impact_small(self):
        """Impact analysis on 500 entities."""
        mem, ids = build_large_memory(500, edge_factor=2)
        plat_mod = __import__("venruk.intelligence.platform.platform", fromlist=[
            "EngineeringIntelligencePlatform",
        ])
        platform = plat_mod.EngineeringIntelligencePlatform(memory=mem)

        def bench():
            platform.impact(ids[0])

        result = run_benchmark("impact_500", bench, warmup=2, iterations=5)
        print(f"\n  {result}")
        assert result.mean_ms < 500, f"Impact too slow: {result.mean_ms:.0f}ms"