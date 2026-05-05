"""
RepositoryKnowledge — unified read API for intelligence capabilities.

RepositoryKnowledge is the single object passed to every capability's run()
method.  It provides a complete, read-only view of the repository's intelligence
without exposing storage backends, JSON, filesystem paths, or schema versions.

Design contract
---------------
- Read-only.  Capabilities must never mutate knowledge.
- Stable.  The same knowledge object is shared across all capabilities in
  one engine run.  No capability gets a different view.
- Complete.  Everything a capability could need is accessible here:
  findings, attack paths, reachability, risk, ownership, scan metadata.
- Delegating.  RepositoryKnowledge delegates all query work to the
  RepositoryQueryEngine and IntelligenceContext it wraps.

Why not just pass IntelligenceContext directly to capabilities?
--------------------------------------------------------------
Capabilities should not need to construct their own query engine or know
about IntelligenceContext internals.  RepositoryKnowledge:
  1. Pre-constructs the query engine once (shared, not per-capability).
  2. Adds convenience accessors that are common across capabilities.
  3. Provides a stable API surface — if the query engine API changes,
     only RepositoryKnowledge needs updating, not every capability.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.intelligence.query.engine import RepositoryQueryEngine
    from venruk.intelligence.query.models import FindingResult, RiskResult


class RepositoryKnowledge:
    """
    Unified read-only knowledge surface for intelligence capabilities.

    Parameters
    ----------
    context:
        The IntelligenceContext for the scan being analyzed.
    engine:
        A RepositoryQueryEngine pre-constructed from *context*.
        Shared across all capability runs in one engine execution.

    Usage (inside a capability)
    ---------------------------
    ::

        def run(self, knowledge: RepositoryKnowledge):
            criticals = knowledge.engine.find_by_severity(Severity.CRITICAL)
            reachable = knowledge.engine.reachable_findings()
            owners = knowledge.engine.owners()
            grade = knowledge.grade
    """

    def __init__(
        self,
        context: "IntelligenceContext",
        engine: "RepositoryQueryEngine",
    ) -> None:
        self._context = context
        self._engine = engine

    # ── Primary access points ────────────────────────────────────────────────

    @property
    def context(self) -> "IntelligenceContext":
        """The raw IntelligenceContext (for capabilities that need it)."""
        return self._context

    @property
    def engine(self) -> "RepositoryQueryEngine":
        """The pre-built RepositoryQueryEngine (primary query interface)."""
        return self._engine

    # ── Convenience accessors ────────────────────────────────────────────────

    @property
    def scan_id(self) -> str:
        return self._context.scan_id

    @property
    def grade(self) -> str:
        return self._context.grade

    @property
    def has_findings(self) -> bool:
        return len(self._context.findings) > 0

    @property
    def has_attack_paths(self) -> bool:
        return self._context.has_attack_paths

    @property
    def analysis_complete(self) -> bool:
        return self._context.analysis_complete

    @property
    def total_findings(self) -> int:
        return len(self._context.findings)

    @property
    def store_backend(self) -> str:
        return self._context.store_backend

    # ── Aggregate shortcuts ───────────────────────────────────────────────────

    def all_findings(self) -> "list[FindingResult]":
        """All findings as FindingResult DTOs."""
        return self._engine.find_findings()

    def reachable_findings(self) -> "list[FindingResult]":
        """Findings with REACHABLE reachability status."""
        return self._engine.reachable_findings()

    def risk_summary(self) -> Any:
        """Pre-computed risk summary."""
        return self._engine.risk_summary()

    def highest_risk(self, n: int = 10) -> "list[RiskResult]":
        """Top-n findings by risk score."""
        return self._engine.highest_risk(n=n)

    def owners(self) -> list[str]:
        """Sorted list of all distinct code owners."""
        return self._engine.owners()

    def scan_summary(self) -> Any:
        """Full ScanSummary DTO."""
        return self._engine.summary()
