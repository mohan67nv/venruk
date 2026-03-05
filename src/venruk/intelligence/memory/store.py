"""
GA-7B MemoryStore — storage-independent persistence interface.

Architectural contract
----------------------
MemoryStore is the ONLY entry point for persisting and loading
RepositoryMemory state.  All storage backends implement this ABC.

Storage independence is guaranteed because:
  - The API works with MemoryState DTOs (pure Python, no I/O coupling)
  - No backend details leak into RepositoryMemory
  - InMemoryStore is always available as a zero-dependency default

Current implementations:
  InMemoryStore   — dict-backed, process-lifetime only (default)

Planned implementations (future PRs):
  FilesystemStore     — JSON files with atomic writes (GA-7B.1)
  PostgresStore       — Supabase / PostgreSQL backend (GA-8)
  CloudObjectStore    — S3 / GCS with JSON or Parquet (GA-8)
  EnterpriseGraphStore — Neo4j or comparable (GA-9)

All implementations must be substitutable without changing RepositoryMemory.

Performance (InMemoryStore)
---------------------------
load_state(): O(1) dict lookup
save_state(): O(N + E) to copy tuples into dict
append_node(): O(1)
append_edge(): O(1)

Trust Review
------------
Every state saved/loaded carries full provenance (scan_history,
graph_version, memory_version, created_at, updated_at).
No information is discarded on load/save roundtrip.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime

from venruk.intelligence.memory.models import MemoryEdge, MemoryNode, MemoryState


# ── Abstract interface ─────────────────────────────────────────────────────────

class MemoryStore(ABC):
    """
    Storage-independent persistence interface for RepositoryMemory state.

    All methods are synchronous. Async variants are reserved for future
    cloud storage backends (GA-8).
    """

    @abstractmethod
    def load_state(self, repo_id: str) -> MemoryState | None:
        """
        Load persisted MemoryState for a repository.

        Returns None if no state has been saved for this repo_id.
        Never raises on a missing repository — returns None.
        """

    @abstractmethod
    def save_state(self, state: MemoryState) -> None:
        """
        Persist the complete MemoryState for a repository.

        Overwrites any previous state. Implementations must be
        atomic: either the full state is saved or nothing is.
        """

    @abstractmethod
    def exists(self, repo_id: str) -> bool:
        """True when a persisted state exists for repo_id."""

    @abstractmethod
    def delete(self, repo_id: str) -> bool:
        """
        Delete persisted state for a repository.

        Returns True if deleted, False if no state existed.
        Used for GDPR Right-to-Erasure compliance.
        """

    @abstractmethod
    def list_repos(self) -> tuple[str, ...]:
        """Return all repository IDs with persisted state."""


# ── In-memory implementation ──────────────────────────────────────────────────

class InMemoryStore(MemoryStore):
    """
    Dict-backed MemoryStore.  Default for testing and single-process usage.

    Not persistent across process restarts.
    Not thread-safe.  Use an external lock for concurrent access.

    Suitable for:
      - Unit tests
      - CLI single-run analysis (no persistence required)
      - Future: as an L1 cache in front of a persistent store
    """

    def __init__(self) -> None:
        self._states: dict[str, MemoryState] = {}

    def load_state(self, repo_id: str) -> MemoryState | None:
        return self._states.get(repo_id)

    def save_state(self, state: MemoryState) -> None:
        self._states[state.repo_id] = state

    def exists(self, repo_id: str) -> bool:
        return repo_id in self._states

    def delete(self, repo_id: str) -> bool:
        if repo_id in self._states:
            del self._states[repo_id]
            return True
        return False

    def list_repos(self) -> tuple[str, ...]:
        return tuple(sorted(self._states.keys()))

    # Convenience for testing
    def __len__(self) -> int:
        return len(self._states)
