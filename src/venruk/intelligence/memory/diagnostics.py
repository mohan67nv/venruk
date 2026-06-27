"""
GA-7B MemoryDiagnostics — per-operation diagnostics for RepositoryMemory.

Captures:
  - per-merge diagnostics (merge time, warnings, counts)
  - overall health status
  - store availability

Trust Review
------------
Diagnostics are operational metadata.  No PII.  No source code.
Carry memory_version and graph_version for schema identification.
"""
from __future__ import annotations

from dataclasses import dataclass

from venruk.intelligence.memory.models import GRAPH_VERSION, MEMORY_VERSION


@dataclass(frozen=True)
class MergeDiagnostic:
    """Diagnostic record for a single merge_scan() call."""
    scan_id: str
    nodes_added: int = 0
    nodes_updated: int = 0
    edges_added: int = 0
    entries_added: int = 0
    merge_time_ms: float = 0.0
    warnings: tuple[str, ...] = ()
    succeeded: bool = True

    @property
    def had_warnings(self) -> bool:
        return len(self.warnings) > 0


@dataclass(frozen=True)
class MemoryDiagnostics:
    """
    Aggregated diagnostics for a RepositoryMemory instance.

    Fields
    ------
    repo_id:            repository identifier.
    merge_diagnostics:  per-merge diagnostic records (latest merges).
    store_available:    True when the MemoryStore backend is reachable.
    last_error:         most recent error message, if any.
    memory_version:     schema version.
    graph_version:      graph schema version.
    """
    repo_id: str = ""
    merge_diagnostics: tuple[MergeDiagnostic, ...] = ()
    store_available: bool = True
    last_error: str = ""
    memory_version: str = MEMORY_VERSION
    graph_version: str = GRAPH_VERSION

    @property
    def all_merges_succeeded(self) -> bool:
        return all(m.succeeded for m in self.merge_diagnostics)

    @property
    def total_warnings(self) -> int:
        return sum(len(m.warnings) for m in self.merge_diagnostics)

    @property
    def has_errors(self) -> bool:
        return bool(self.last_error)
