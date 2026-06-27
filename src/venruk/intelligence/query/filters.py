"""
Reusable query filters for the RepositoryQueryEngine.

Filters are immutable value objects.  They are passed to engine query methods
to narrow result sets without the caller knowing how findings are indexed.

Design contract
---------------
- Filters are pure data — no logic, no imports of engine internals.
- All filter fields are optional; an all-default filter means "match everything".
- Filters compose: callers may pass a FindingFilter that embeds a SeverityFilter.
- Future filters (SemanticFilter, OwnershipFilter, TeamFilter) follow the same
  pattern and slot into the same engine.find_findings(filter=...) interface.

Usage example
-------------
::

    from venruk.intelligence.query import RepositoryQueryEngine, FindingFilter
    from venruk.core.models import Severity

    results = engine.find_findings(
        FindingFilter(
            severity=[Severity.CRITICAL, Severity.HIGH],
            owner="team-payments",
            tags=["sql"],
        )
    )
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.core.models import FindingCategory, Severity
    from venruk.intelligence.reachability_models import ReachabilityStatus


@dataclass(frozen=True)
class SeverityFilter:
    """
    Filter findings by one or more severity levels.

    When ``severities`` is empty the filter matches all severities.
    """

    severities: tuple["Severity", ...] = ()

    def matches(self, severity: "Severity") -> bool:
        if not self.severities:
            return True
        return severity in self.severities


@dataclass(frozen=True)
class OwnerFilter:
    """
    Filter findings by code owner.

    ``owners`` is a set of owner strings.  Empty set matches all owners
    (including unowned).  ``include_unowned`` matches findings whose
    ``Finding.owner`` is None.
    """

    owners: frozenset[str] = field(default_factory=frozenset)
    include_unowned: bool = False

    def matches(self, owner: str | None) -> bool:
        if not self.owners and not self.include_unowned:
            return True  # unrestricted
        if owner is None:
            return self.include_unowned
        return owner in self.owners


@dataclass(frozen=True)
class RiskFilter:
    """
    Filter findings by minimum risk score (0.0–10.0) and/or reachability.

    ``min_risk_score``: findings with a lower risk score are excluded.
    ``reachable_only``: when True, only REACHABLE findings are included.
    """

    min_risk_score: float = 0.0
    reachable_only: bool = False

    def matches_score(self, risk_score: float) -> bool:
        return risk_score >= self.min_risk_score

    def matches_reachability(self, status: "ReachabilityStatus | None") -> bool:
        if not self.reachable_only:
            return True
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return status == ReachabilityStatus.REACHABLE


@dataclass(frozen=True)
class FindingFilter:
    """
    Composable finding filter.

    All fields are optional.  An empty FindingFilter matches everything.
    Multiple non-empty fields are combined with AND logic.

    Fields
    ------
    severity:
        Match findings with any of the given severities.
    category:
        Match findings with any of the given categories.
    owner:
        Match findings belonging to this owner (exact string match).
    owners:
        Match findings belonging to any of these owners.
    tags:
        Match findings that have ALL of the given tags.
    rule_ids:
        Match findings with any of the given rule IDs.
    file_path:
        Match findings in this exact file path.
    directory:
        Match findings in files under this directory prefix.
    is_reachable:
        When True, only reachable findings. When False, only non-reachable.
        When None (default), no reachability filter applied.
    is_root_cause:
        When True, only root-cause findings.
    min_risk_score:
        Minimum risk score threshold.
    """

    severity: tuple["Severity", ...] = ()
    category: tuple["FindingCategory", ...] = ()
    owner: str | None = None
    owners: frozenset[str] = field(default_factory=frozenset)
    tags: tuple[str, ...] = ()
    rule_ids: frozenset[str] = field(default_factory=frozenset)
    file_path: str | None = None
    directory: str | None = None
    is_reachable: bool | None = None
    is_root_cause: bool | None = None
    min_risk_score: float = 0.0
