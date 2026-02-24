"""
Repository Query Engine — GA-4D.

The canonical query layer over all repository intelligence.

Public API
----------
RepositoryQueryEngine
    The primary query engine.  Constructed from IntelligenceContext.
    All queries run against in-memory indexes built at construction time.

FindingResult / ReachabilityResult / RiskResult / ScanSummary
    Immutable DTOs returned by query methods.

FindingFilter / SeverityFilter / OwnerFilter / RiskFilter
    Composable filter value objects.

QueryError / FindingNotFoundError / EngineNotReadyError
    Typed exceptions from the query layer.

Usage
-----
::

    from venruk.store import StoreFactory
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.intelligence.query import RepositoryQueryEngine

    store = StoreFactory.resolve(project_root)
    provider = IntelligenceContextProvider(store)
    result = provider.load_latest()
    if result.ok:
        engine = RepositoryQueryEngine(result.context)
        summary = engine.summary()
        criticals = engine.find_by_severity(Severity.CRITICAL)
        top_risks = engine.highest_risk(n=5)
"""
from venruk.intelligence.query.engine import RepositoryQueryEngine
from venruk.intelligence.query.exceptions import (
    EngineNotReadyError,
    FindingNotFoundError,
    QueryError,
    UnsupportedQueryError,
)
from venruk.intelligence.query.filters import (
    FindingFilter,
    OwnerFilter,
    RiskFilter,
    SeverityFilter,
)
from venruk.intelligence.query.models import (
    FindingResult,
    ReachabilityResult,
    RiskDistribution,
    RiskResult,
    RiskSummary,
    ScanSummary,
)

__all__ = [
    # Engine
    "RepositoryQueryEngine",
    # DTOs
    "FindingResult",
    "ReachabilityResult",
    "RiskResult",
    "RiskDistribution",
    "RiskSummary",
    "ScanSummary",
    # Filters
    "FindingFilter",
    "SeverityFilter",
    "OwnerFilter",
    "RiskFilter",
    # Exceptions
    "QueryError",
    "FindingNotFoundError",
    "EngineNotReadyError",
    "UnsupportedQueryError",
]
