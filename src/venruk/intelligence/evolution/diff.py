"""
GA-6C Evolution diff utilities.

snapshot_from_platform()  — build an EvolutionSnapshot from platform outputs.
compute_delta()           — produce an EvolutionDelta from two snapshots.

No filesystem I/O.  No repository traversal.  O(1) per call.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.evolution.models import EVOLUTION_VERSION, EvolutionDelta, EvolutionSnapshot

if TYPE_CHECKING:
    from venruk.intelligence.correlation.models import CorrelationResult
    from venruk.intelligence.reasoning.models import ReasoningDecision
    from venruk.intelligence.reasoning.diagnostics import ReasoningResult
    from venruk.intelligence.repository.dna import RepositoryDNA


def snapshot_from_platform(
    scan_id: str,
    captured_at: datetime | None = None,
    dna: "RepositoryDNA | None" = None,
    reasoning_result: "ReasoningResult | None" = None,
    correlation_result: "CorrelationResult | None" = None,
    knowledge_version: str = "",
    reasoning_version: str = "",
    correlation_version: str = "",
) -> EvolutionSnapshot:
    """
    Build an EvolutionSnapshot from existing platform intelligence outputs.

    This is the canonical factory for EvolutionSnapshot.  It extracts the
    measurable scalar dimensions from RepositoryDNA, ReasoningResult, and
    CorrelationResult — all of which are already-computed, zero-I/O objects.

    Parameters
    ----------
    scan_id:            unique scan identifier.
    captured_at:        timestamp of the scan (defaults to UTC now).
    dna:                RepositoryDNA from GA-5C (optional).
    reasoning_result:   ReasoningResult from GA-6A (optional).
    correlation_result: CorrelationResult from GA-6B (optional).
    knowledge_version:  GA-5D schema version.
    reasoning_version:  GA-6A schema version.
    correlation_version: GA-6B schema version.

    Returns
    -------
    EvolutionSnapshot  — immutable, deterministic.

    Performance: O(1).  Zero I/O.
    """
    ts = captured_at or datetime.now(UTC)

    # Extract from DNA
    health_score = 0.0
    testing_maturity = 0.0
    security_maturity = 0.0
    documentation_maturity = 0.0
    owner_concentration = 0.0

    if dna is not None:
        health_score = dna.repository_health_score / 10.0  # normalise to 0-1
        testing_maturity = dna.testing_maturity.score
        security_maturity = dna.security_maturity.score
        documentation_maturity = dna.documentation_maturity.score
        if dna.ownership_distribution:
            owner_concentration = dna.ownership_distribution[0].fraction

    # Extract from ReasoningResult
    decision_count = 0
    high_priority_count = 0
    decision_types: tuple[str, ...] = ()

    if reasoning_result is not None:
        from venruk.intelligence.reasoning.models import DecisionPriority
        decision_count = reasoning_result.decision_count
        high_priority_count = len(reasoning_result.high_priority_decisions)
        decision_types = tuple(sorted({
            d.decision_type.value for d in reasoning_result.decisions
        }))
        if reasoning_version == "" and reasoning_result.reasoning_version:
            reasoning_version = reasoning_result.reasoning_version

    # Extract from CorrelationResult
    correlation_count = 0
    initiative_count = 0
    root_cause_count = 0
    critical_root_cause_count = 0
    correlation_types: tuple[str, ...] = ()
    initiative_titles: tuple[str, ...] = ()

    if correlation_result is not None:
        correlation_count = correlation_result.correlation_count
        initiative_count = correlation_result.initiative_count
        root_cause_count = len(correlation_result.root_causes)
        critical_root_cause_count = sum(
            1 for rc in correlation_result.root_causes if rc.severity == "critical"
        )
        correlation_types = tuple(sorted({
            c.correlation_type.value for c in correlation_result.correlations
        }))
        initiative_titles = tuple(sorted(
            i.title for i in correlation_result.initiatives
        ))
        if correlation_version == "" and correlation_result.correlation_version:
            correlation_version = correlation_result.correlation_version

    return EvolutionSnapshot.build(
        scan_id=scan_id,
        captured_at=ts,
        health_score=round(health_score, 4),
        testing_maturity=round(testing_maturity, 4),
        security_maturity=round(security_maturity, 4),
        documentation_maturity=round(documentation_maturity, 4),
        owner_concentration=round(owner_concentration, 4),
        decision_count=decision_count,
        high_priority_decision_count=high_priority_count,
        correlation_count=correlation_count,
        initiative_count=initiative_count,
        root_cause_count=root_cause_count,
        critical_root_cause_count=critical_root_cause_count,
        decision_types=decision_types,
        correlation_types=correlation_types,
        initiative_titles=initiative_titles,
        knowledge_version=knowledge_version,
        reasoning_version=reasoning_version,
        correlation_version=correlation_version,
    )


def compute_delta(
    older: EvolutionSnapshot,
    newer: EvolutionSnapshot,
) -> EvolutionDelta:
    """
    Compute the deterministic EvolutionDelta between two consecutive snapshots.

    Positive deltas for health/maturity dimensions = improvement.
    Negative deltas for ownership/decisions/correlations = improvement.

    Parameters
    ----------
    older: the earlier EvolutionSnapshot.
    newer: the later EvolutionSnapshot.

    Returns
    -------
    EvolutionDelta — immutable, deterministic.

    Performance: O(1).  Zero I/O.
    """
    delta_id = f"edel.{abs(hash(older.snapshot_id + newer.snapshot_id)) % 10 ** 10}"

    # Period in days (best effort, floor to 0 if timestamps are equal)
    try:
        period_seconds = (newer.captured_at - older.captured_at).total_seconds()
        period_days = max(period_seconds / 86_400.0, 0.0)
    except Exception:  # noqa: BLE001
        period_days = 0.0

    # Qualitative type changes (added / resolved)
    older_dec = set(older.decision_types)
    newer_dec = set(newer.decision_types)
    older_corr = set(older.correlation_types)
    newer_corr = set(newer.correlation_types)

    return EvolutionDelta(
        delta_id=delta_id,
        from_snapshot_id=older.snapshot_id,
        to_snapshot_id=newer.snapshot_id,
        from_scan_id=older.scan_id,
        to_scan_id=newer.scan_id,
        period_days=round(period_days, 2),
        delta_health_score=round(newer.health_score - older.health_score, 4),
        delta_testing_maturity=round(newer.testing_maturity - older.testing_maturity, 4),
        delta_security_maturity=round(newer.security_maturity - older.security_maturity, 4),
        delta_documentation_maturity=round(
            newer.documentation_maturity - older.documentation_maturity, 4
        ),
        delta_owner_concentration=round(
            newer.owner_concentration - older.owner_concentration, 4
        ),
        delta_decision_count=newer.decision_count - older.decision_count,
        delta_high_priority_decisions=(
            newer.high_priority_decision_count - older.high_priority_decision_count
        ),
        delta_correlation_count=newer.correlation_count - older.correlation_count,
        delta_initiative_count=newer.initiative_count - older.initiative_count,
        delta_root_cause_count=newer.root_cause_count - older.root_cause_count,
        new_decision_types=tuple(sorted(newer_dec - older_dec)),
        resolved_decision_types=tuple(sorted(older_dec - newer_dec)),
        new_correlation_types=tuple(sorted(newer_corr - older_corr)),
        resolved_correlation_types=tuple(sorted(older_corr - newer_corr)),
        evolution_version=EVOLUTION_VERSION,
        produced_at=datetime.now(UTC),
    )
