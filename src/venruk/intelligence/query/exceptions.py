"""
Query-specific exception hierarchy for the RepositoryQueryEngine.

These exceptions carry domain semantics and must never expose filesystem
paths, JSON structures, or storage backend details.  They are the only
exception types consumers should catch from the query layer.
"""
from __future__ import annotations


class QueryError(Exception):
    """Base class for all query engine errors."""


class FindingNotFoundError(QueryError):
    """Raised when a finding ID cannot be resolved in the context."""

    def __init__(self, finding_id: str) -> None:
        self.finding_id = finding_id
        super().__init__(f"Finding '{finding_id}' not found in the repository context")


class EngineNotReadyError(QueryError):
    """
    Raised when the engine cannot be constructed because its context is
    in an invalid or incompatible state (e.g. None scan_result).
    """


class UnsupportedQueryError(QueryError):
    """
    Raised by future reserved stubs that have not yet been implemented.
    Consumers should catch this to detect capability boundaries.
    """

    def __init__(self, method: str, since: str = "GA-5") -> None:
        self.method = method
        self.since = since
        super().__init__(
            f"'{method}' is reserved for the Repository Intelligence Engine "
            f"({since}) and has not been implemented yet."
        )
