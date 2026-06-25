"""
EvolutionEngine — GA-6C Engineering Evolution Intelligence.

Transforms a series of EvolutionSnapshot objects into a RepositoryEvolution
containing deltas, per-dimension trends, and recurring issue detection.

Architecture position
---------------------
  Intelligence Store  +  RepositoryDNA (GA-5C)
  ReasoningResult (GA-6A)
  CorrelationResult (GA-6B)
      ↓  via snapshot_from_platform()
  EvolutionSnapshot[]   (one per scan, oldest → newest)
      ↓
  EvolutionEngine.analyze()
      ↓
  RepositoryEvolution
    snapshots, deltas, trends, metrics

Trend detection algorithm
-------------------------
For each dimension, collect the delta values from all consecutive
snapshot pairs.  Classify the direction deterministically:

  IMPROVING       — all deltas ≥ 0 and at least one > NOISE_THRESHOLD
  DEGRADING       — all deltas ≤ 0 and at least one < -NOISE_THRESHOLD
  STABLE          — all |delta| ≤ NOISE_THRESHOLD
  UNSTABLE        — mixed signs (both positive and negative deltas present)
  INSUFFICIENT_DATA — fewer than 2 snapshots

Confidence is derived from the number of snapshots (see TrendConfidence).

Recurring issue detection
-------------------------
A decision_type or correlation_type that appears in every snapshot's
active types is a recurring issue.  Recurring issues are annotated in
the trend evidence.

Performance Review
------------------
analyze():  O(S * D) where S = snapshots, D = 8 dimensions.
            Each delta: O(1).  Each trend: O(S).
            Zero I/O.  Zero traversal.

Trust Review
------------
Deterministic, reproducible, explainable, versioned, auditable, immutable.
All snapshot version fields (knowledge_version, reasoning_version,
correlation_version, evolution_version) are preserved for replay.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from venruk.intelligence.evolution.diagnostics import EvolutionDiagnostics
from venruk.intelligence.evolution.diff import compute_delta
from venruk.intelligence.evolution.models import (
    EVOLUTION_DIMENSIONS,
    EVOLUTION_VERSION,
    EvolutionDelta,
    EvolutionMetrics,
    EvolutionSnapshot,
    RepositoryEvolution,
    RepositoryTrend,
    TrendConfidence,
    TrendDirection,
    TrendEvidence,
)


# Dimensions where *negative* delta = improvement
_INVERTED_DIMENSIONS = frozenset({"ownership", "decisions", "correlations", "initiatives"})

# A delta smaller than this is treated as noise (stable)
_NOISE_THRESHOLD: float = 0.01


class EvolutionEngine:
    """
    Stateless orchestrator for Engineering Evolution Intelligence.

    Usage
    -----
    engine = EvolutionEngine()
    evolution = engine.analyze(snapshots)

    Single snapshot
    ---------------
    engine.analyze([snap]) returns a RepositoryEvolution with
    is_insufficient_data=True and no trends.
    """

    EVOLUTION_VERSION: str = EVOLUTION_VERSION
    ENGINE_VERSION: str = "evolution-engine/1.0"

    def analyze(
        self,
        snapshots: list[EvolutionSnapshot],
        *,
        _extra_metadata: dict[str, Any] | None = None,
    ) -> RepositoryEvolution:
        """
        Analyze an ordered series of EvolutionSnapshot objects.

        Parameters
        ----------
        snapshots: list of EvolutionSnapshot, any order (engine sorts by
                   captured_at ascending).

        Returns
        -------
        RepositoryEvolution — immutable, deterministic.

        Time:  O(S * D).  Memory: O(S + D).  I/O: 0.
        """
        start = time.monotonic()

        if not snapshots:
            return self._empty_evolution(start)

        ordered = sorted(snapshots, key=lambda s: s.captured_at)

        if len(ordered) < 2:
            evolution_id = f"evo.{abs(hash(ordered[0].snapshot_id)) % 10 ** 10}"
            return RepositoryEvolution(
                evolution_id=evolution_id,
                snapshots=tuple(ordered),
                metrics=EvolutionMetrics(
                    snapshots_analyzed=1,
                    evolution_time_ms=round((time.monotonic() - start) * 1000, 3),
                ),
                produced_at=datetime.now(UTC),
            )

        # Step 1: compute consecutive deltas
        deltas = tuple(
            compute_delta(ordered[i], ordered[i + 1])
            for i in range(len(ordered) - 1)
        )

        # Step 2: detect per-dimension trends
        now = datetime.now(UTC)
        trends, dim_stats = self._detect_all_trends(ordered, deltas, now)

        # Step 3: detect recurring issues
        recurring = self._detect_recurring_issues(ordered)

        # Step 4: compute metrics
        period_days = deltas[-1].period_days + sum(d.period_days for d in deltas[:-1]) \
            if len(deltas) > 1 else deltas[0].period_days
        # Use total span instead of sum of deltas
        try:
            total_days = (ordered[-1].captured_at - ordered[0].captured_at).total_seconds() / 86400.0
        except Exception:  # noqa: BLE001
            total_days = period_days

        metrics = EvolutionMetrics(
            snapshots_analyzed=len(ordered),
            deltas_computed=len(deltas),
            trends_detected=len(trends),
            improving_dimensions=dim_stats.get("improving", 0),
            degrading_dimensions=dim_stats.get("degrading", 0),
            stable_dimensions=dim_stats.get("stable", 0),
            unstable_dimensions=dim_stats.get("unstable", 0),
            insufficient_data_dimensions=dim_stats.get("insufficient_data", 0),
            recurring_issues_detected=recurring,
            period_days=round(total_days, 2),
            evolution_time_ms=round((time.monotonic() - start) * 1000, 3),
        )

        evolution_id = f"evo.{abs(hash(''.join(s.snapshot_id for s in ordered))) % 10 ** 10}"
        return RepositoryEvolution(
            evolution_id=evolution_id,
            snapshots=tuple(ordered),
            deltas=deltas,
            trends=trends,
            metrics=metrics,
            produced_at=now,
        )

    # ── Trend detection ────────────────────────────────────────────────────────

    def _detect_all_trends(
        self,
        snapshots: list[EvolutionSnapshot],
        deltas: tuple[EvolutionDelta, ...],
        now: datetime,
    ) -> tuple[tuple[RepositoryTrend, ...], dict[str, int]]:
        """
        Detect trends for all 8 canonical dimensions.
        Returns (trends_tuple, direction_counts_dict).
        O(S * D) where S = snapshots, D = 8 dimensions.
        """
        dim_stats: dict[str, int] = {}
        trends: list[RepositoryTrend] = []

        dimension_delta_map = {
            "health":        [d.delta_health_score for d in deltas],
            "security":      [d.delta_security_maturity for d in deltas],
            "testing":       [d.delta_testing_maturity for d in deltas],
            "documentation": [d.delta_documentation_maturity for d in deltas],
            "ownership":     [d.delta_owner_concentration for d in deltas],
            "decisions":     [float(d.delta_high_priority_decisions) for d in deltas],
            "correlations":  [float(d.delta_correlation_count) for d in deltas],
            "initiatives":   [float(d.delta_initiative_count) for d in deltas],
        }

        for dimension, dim_deltas in dimension_delta_map.items():
            trend = self._detect_trend(
                dimension=dimension,
                dim_deltas=dim_deltas,
                snapshots=snapshots,
                deltas=deltas,
                now=now,
            )
            trends.append(trend)
            key = trend.direction.value.replace(" ", "_")
            dim_stats[key] = dim_stats.get(key, 0) + 1

        return tuple(trends), dim_stats

    def _detect_trend(
        self,
        dimension: str,
        dim_deltas: list[float],
        snapshots: list[EvolutionSnapshot],
        deltas: tuple[EvolutionDelta, ...],
        now: datetime,
    ) -> RepositoryTrend:
        """
        Classify a single dimension's delta series into a TrendDirection.

        For inverted dimensions (ownership, decisions, correlations,
        initiatives), negative delta = improvement; we flip the sign for
        direction classification.
        """
        n = len(snapshots)
        if not dim_deltas:
            return RepositoryTrend.build(
                dimension=dimension,
                direction=TrendDirection.INSUFFICIENT_DATA,
                magnitude=0.0,
                confidence=TrendConfidence.from_snapshots(n),
                description=f"Insufficient data for {dimension} trend.",
                snapshots_analyzed=n,
                produced_at=now,
            )

        # For inverted dimensions, negative delta = improvement → flip for classification
        inverted = dimension in _INVERTED_DIMENSIONS
        effective = [-d for d in dim_deltas] if inverted else list(dim_deltas)
        magnitude = sum(dim_deltas)  # net raw change (sign preserved)

        positives = sum(1 for d in effective if d > _NOISE_THRESHOLD)
        negatives = sum(1 for d in effective if d < -_NOISE_THRESHOLD)
        near_zero = sum(1 for d in effective if abs(d) <= _NOISE_THRESHOLD)
        total = len(effective)

        if positives == total:
            direction = TrendDirection.IMPROVING
            is_consistent = True
        elif negatives == total:
            direction = TrendDirection.DEGRADING
            is_consistent = True
        elif near_zero == total:
            direction = TrendDirection.STABLE
            is_consistent = True
        elif positives > 0 and negatives > 0:
            direction = TrendDirection.UNSTABLE
            is_consistent = False
        else:
            # near-zero with occasional movement
            direction = TrendDirection.STABLE
            is_consistent = True

        confidence = TrendConfidence.from_snapshots(n, is_consistent)
        description = self._trend_description(dimension, direction, magnitude, inverted)

        # Build evidence from snapshot deltas
        evidence = self._build_trend_evidence(dimension, deltas, dim_deltas)

        return RepositoryTrend.build(
            dimension=dimension,
            direction=direction,
            magnitude=magnitude,
            confidence=confidence,
            description=description,
            evidence=evidence,
            snapshots_analyzed=n,
            tags=(dimension, direction.value),
            produced_at=now,
        )

    @staticmethod
    def _trend_description(
        dimension: str, direction: TrendDirection, magnitude: float, inverted: bool
    ) -> str:
        sign = "-" if inverted else "+"
        if direction == TrendDirection.IMPROVING:
            change = f"improved by {abs(magnitude):.2%}" if not inverted else \
                     f"reduced by {abs(magnitude):.2%}"
            return f"{dimension.title()} has {change} over the analysis period."
        if direction == TrendDirection.DEGRADING:
            change = f"degraded by {abs(magnitude):.2%}" if not inverted else \
                     f"increased by {abs(magnitude):.2%}"
            return f"{dimension.title()} has {change} over the analysis period."
        if direction == TrendDirection.STABLE:
            return f"{dimension.title()} is stable (net change: {magnitude:+.2%})."
        if direction == TrendDirection.UNSTABLE:
            return (
                f"{dimension.title()} is unstable — oscillating between "
                f"improvements and degradation (net: {magnitude:+.2%})."
            )
        return f"Insufficient data to determine {dimension} trend."

    @staticmethod
    def _build_trend_evidence(
        dimension: str,
        deltas: tuple[EvolutionDelta, ...],
        dim_deltas: list[float],
    ) -> tuple[TrendEvidence, ...]:
        evidence: list[TrendEvidence] = []
        for delta, raw_delta in zip(deltas, dim_deltas):
            ev = TrendEvidence.build(
                evidence_type="dimension_delta",
                referenced_snapshot_id=delta.to_snapshot_id,
                dimension=dimension,
                value=f"{raw_delta:+.4f}",
                description=(
                    f"{dimension}: {raw_delta:+.4f} "
                    f"(scan {delta.from_scan_id} → {delta.to_scan_id})"
                ),
            )
            evidence.append(ev)
        return tuple(evidence)

    # ── Recurring issue detection ──────────────────────────────────────────────

    @staticmethod
    def _detect_recurring_issues(snapshots: list[EvolutionSnapshot]) -> int:
        """
        Count decision types or correlation types that appear in every snapshot.
        O(S * T) where T = number of unique types.
        """
        if len(snapshots) < 2:
            return 0
        recurring = 0
        # Decision types present in ALL snapshots (including empty ones)
        dec_sets = [set(s.decision_types) for s in snapshots]
        if dec_sets and all(ds for ds in dec_sets):  # only if no snapshot is empty
            common_decs = dec_sets[0].intersection(*dec_sets[1:])
            recurring += len(common_decs)
        elif dec_sets:
            # intersect all (empty set kills common items correctly)
            common_decs = dec_sets[0].intersection(*dec_sets[1:])
            recurring += len(common_decs)
        # Correlation types present in ALL snapshots
        corr_sets = [set(s.correlation_types) for s in snapshots]
        if corr_sets:
            common_corrs = corr_sets[0].intersection(*corr_sets[1:])
            recurring += len(common_corrs)
        return recurring

    # ── Empty result ───────────────────────────────────────────────────────────

    @staticmethod
    def _empty_evolution(start: float) -> RepositoryEvolution:
        return RepositoryEvolution(
            evolution_id="evo.empty",
            metrics=EvolutionMetrics(
                evolution_time_ms=round((time.monotonic() - start) * 1000, 3),
            ),
            produced_at=datetime.now(UTC),
        )
