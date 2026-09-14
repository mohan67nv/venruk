"""Pattern discovery facade (L2) — Gen3 PatternEngine + outcome stream grouping."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from venruk.intelligence.fleet_pattern_aggregator import FleetPatternAggregator
from venruk.learning.engines import OutcomeType
from venruk.learning.fabric import LearningFabric
from venruk.product.learning.models import (
    DEFAULT_PATTERN_SUPPORT_THRESHOLD,
    OrganizationPattern,
    OutcomeRecord,
)

_FINAL_TO_FABRIC: dict[str, str] = {
    "merged": OutcomeType.ADOPTED.value,
    "improvement": OutcomeType.ADOPTED.value,
    "rejected": OutcomeType.REJECTED.value,
    "regression": OutcomeType.PARTIAL.value,
    "rollback": OutcomeType.REJECTED.value,
    "deferred": OutcomeType.IGNORED.value,
    "false_positive": OutcomeType.REJECTED.value,
}


class PatternDiscoveryService:
    """Discover organization patterns from OLP outcomes via LearningFabric."""

    def __init__(
        self,
        fabric: LearningFabric,
        *,
        fleet_aggregator: FleetPatternAggregator | None = None,
        support_threshold: int = DEFAULT_PATTERN_SUPPORT_THRESHOLD,
    ) -> None:
        self._fabric = fabric
        self._fleet = fleet_aggregator
        self._threshold = support_threshold

    def sync_outcomes_to_fabric(self, outcomes: list[OutcomeRecord]) -> int:
        """Mirror OLP outcomes into Gen3 OutcomeEngine (sole orchestrator reuse)."""
        synced = 0
        for outcome in outcomes:
            outcome_type = _FINAL_TO_FABRIC.get(outcome.final_outcome, OutcomeType.UNKNOWN.value)
            title = outcome.issue_type or outcome.source
            evidence = (
                f"outcome={outcome.outcome_id};repo={outcome.repository};"
                f"cause={outcome.root_cause_ref[:80]}"
            )
            self._fabric.record_outcome(
                outcome.organization,
                outcome.outcome_id,
                title,
                outcome_type,
                evidence=evidence,
            )
            self._record_fleet_stats(outcome)
            synced += 1
        return synced

    def discover(
        self,
        organization: str,
        outcomes: list[OutcomeRecord],
    ) -> list[OrganizationPattern]:
        """Group recurring outcomes; confirm when support ≥ threshold."""
        groups: dict[tuple[str, str], list[OutcomeRecord]] = defaultdict(list)
        for outcome in outcomes:
            if outcome.organization != organization:
                continue
            key = (
                outcome.issue_type or "unknown",
                (outcome.root_cause_ref or outcome.outcome_id)[:120],
            )
            groups[key].append(outcome)

        patterns: list[OrganizationPattern] = []
        for (issue_type, root_cause), group in sorted(groups.items()):
            if len(group) < self._threshold:
                continue
            group = sorted(group, key=lambda o: o.recorded_at)
            kind = "ci_failure" if issue_type.startswith("ci_") else "recurring_issue"
            statement = (
                f"Recurring {issue_type}: {root_cause[:100]} "
                f"({len(group)} outcomes)"
            )
            patterns.append(
                OrganizationPattern.build(
                    kind=kind,
                    statement=statement,
                    support_outcome_ids=tuple(o.outcome_id for o in group),
                    first_seen=group[0].recorded_at,
                    last_seen=group[-1].recorded_at,
                    organization=organization,
                    evidence_refs=tuple(
                        f"outcome={o.outcome_id}" for o in group[:5]
                    ),
                )
            )

        # Gen3 snapshot patterns when fleet snapshots exist (additive).
        for gen3_pat in self._fabric.patterns(organization):
            first = str(gen3_pat.first_seen) if gen3_pat.first_seen else ""
            last = str(gen3_pat.last_seen) if gen3_pat.last_seen else ""
            patterns.append(
                OrganizationPattern.build(
                    kind="recurring_decision",
                    statement=gen3_pat.description,
                    support_outcome_ids=(),
                    first_seen=first,
                    last_seen=last,
                    organization=organization,
                    confidence=float(gen3_pat.confidence.score),
                    evidence_refs=tuple(gen3_pat.supporting_snapshot_ids),
                    pattern_id=gen3_pat.identity,
                )
            )
        return patterns

    def _record_fleet_stats(self, outcome: OutcomeRecord) -> None:
        if self._fleet is None:
            return
        rule_ids = outcome.learning_metadata.get("rule_ids") or []
        if not rule_ids and outcome.issue_type:
            rule_ids = [outcome.issue_type]
        outcome_kind: Any
        if outcome.final_outcome in ("rejected", "false_positive"):
            outcome_kind = "false_positive"
        elif outcome.final_outcome in ("merged", "improvement"):
            outcome_kind = "fixed"
        else:
            outcome_kind = "accepted_risk"
        for rule_id in rule_ids:
            try:
                self._fleet.record_outcome(str(rule_id), outcome_kind)
            except ValueError:
                pass
