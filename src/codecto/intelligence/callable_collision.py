"""
Callable collision diagnostics for the CodeCTO Knowledge Graph.

Phase C2.7 — Collision Hardening (pre-CallSite).

Background
----------
The legacy node ID scheme ``func:<path>:<name>`` does not include class context
or line spans.  Two methods with the same simple name in the same file produce
the SAME primary node ID, causing the second ``add_node()`` call to silently
overwrite the first in networkx's DiGraph:

    class UserService:
        def validate(self): ...        # → func:src/a.py:validate

    class AdminService:
        def validate(self): ...        # → func:src/a.py:validate  (COLLISION)

Both callables become the single node ``func:src/a.py:validate``; the
``qualified_name`` field holds whichever was written last.

What this module does
---------------------
1. ``CallableCollision``  — immutable record of a single collision event.
2. ``CollisionReport``    — accumulates collisions across an entire build,
                            provides analytics and migration readiness.
3. ``CallableMigrationReadiness`` — snapshot of whether the graph is ready to
                            promote canonical callable IDs to primary IDs.
4. ``build_migration_readiness()`` — constructs the readiness snapshot from a
                            built graph and a collision report.

Design constraints
------------------
- Read-only with respect to the graph during report generation.
- Does NOT introduce new graph nodes or edges.
- Does NOT block scans; all diagnostics are advisory.
- Compatible with Phase C2.6 alias metadata: each collision entry records the
  canonical ID (``callable:python:…``) so that consumers can still resolve the
  original callables via alias lookup.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from codecto.intelligence.graph_schema import CALLABLE_COLLISION_KEY, CALLABLE_ID_PREFIX

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph


# ── Single collision event ────────────────────────────────────────────────────

@dataclass(frozen=True)
class CallableCollision:
    """
    An immutable record of one callable collision event during graph construction.

    A collision occurs when ``PythonGraphBuilder`` encounters a second (or
    subsequent) callable whose legacy ``func:<path>:<name>`` ID is already
    present in the graph.  The incoming callable overwrites the stored node
    properties (networkx last-write-wins), but:

      - Both canonical aliases are preserved in the node's ``aliases`` list.
      - A ``callable_collisions`` list is attached to the node for downstream
        diagnostics (see ``CALLABLE_COLLISION_KEY``).
      - This ``CallableCollision`` record is emitted so callers can inspect
        and act on the event without re-scanning the graph.

    Attributes:
        func_id:                  The legacy primary node ID that collided.
        file_path:                Repo-relative POSIX path of the source file.
        func_name:                Simple (unqualified) function name.
        existing_qualified_name:  Qualified name already in the graph node.
        incoming_qualified_name:  Qualified name of the callable being added.
        existing_start_line:      Start line of the existing callable (1-based).
        incoming_start_line:      Start line of the incoming callable (1-based).
        existing_end_line:        End line of the existing callable (1-based).
        incoming_end_line:        End line of the incoming callable (1-based).
        existing_canonical_id:    Canonical alias of the existing callable, or
                                  ``None`` if the node predates Phase C2.6.
        incoming_canonical_id:    Canonical alias of the incoming callable.
    """

    func_id: str
    file_path: str
    func_name: str
    existing_qualified_name: str
    incoming_qualified_name: str
    existing_start_line: int
    incoming_start_line: int
    existing_end_line: int
    incoming_end_line: int
    existing_canonical_id: str | None
    incoming_canonical_id: str

    def as_dict(self) -> dict:
        """Serialize to a plain dict (JSON-safe)."""
        return {
            "func_id": self.func_id,
            "file_path": self.file_path,
            "func_name": self.func_name,
            "existing_qualified_name": self.existing_qualified_name,
            "incoming_qualified_name": self.incoming_qualified_name,
            "existing_start_line": self.existing_start_line,
            "incoming_start_line": self.incoming_start_line,
            "existing_end_line": self.existing_end_line,
            "incoming_end_line": self.incoming_end_line,
            "existing_canonical_id": self.existing_canonical_id,
            "incoming_canonical_id": self.incoming_canonical_id,
        }


# ── Collision report ──────────────────────────────────────────────────────────

@dataclass
class CollisionReport:
    """
    Aggregated callable collisions detected during a single graph build.

    ``PythonGraphBuilder`` accumulates a ``CollisionReport`` as it parses source
    files.  After ``build()`` returns, callers can inspect the report to:

      - Count collision sites.
      - Identify affected files.
      - Group by legacy ``func_id``.
      - Assess migration readiness (via ``migration_readiness()``).

    Attributes:
        collisions: Ordered list of all collision events recorded during the
                    build.  Append-only after construction.
    """

    collisions: list[CallableCollision] = field(default_factory=list)

    # ── Predicates ────────────────────────────────────────────────────────────

    @property
    def total(self) -> int:
        """Total number of collision events recorded."""
        return len(self.collisions)

    @property
    def has_collisions(self) -> bool:
        """``True`` when at least one collision was detected."""
        return bool(self.collisions)

    # ── Aggregated views ──────────────────────────────────────────────────────

    @property
    def affected_files(self) -> list[str]:
        """
        List of unique file paths (insertion order) that contain at least one
        collision, deduplicated.
        """
        seen: set[str] = set()
        result: list[str] = []
        for c in self.collisions:
            if c.file_path not in seen:
                seen.add(c.file_path)
                result.append(c.file_path)
        return result

    def by_file(self) -> dict[str, list[CallableCollision]]:
        """Return collisions grouped by ``file_path``."""
        result: dict[str, list[CallableCollision]] = {}
        for c in self.collisions:
            result.setdefault(c.file_path, []).append(c)
        return result

    def by_func_id(self) -> dict[str, list[CallableCollision]]:
        """Return collisions grouped by legacy ``func_id``."""
        result: dict[str, list[CallableCollision]] = {}
        for c in self.collisions:
            result.setdefault(c.func_id, []).append(c)
        return result

    # ── Summary ───────────────────────────────────────────────────────────────

    def summary(self) -> str:
        """One-line human-readable summary."""
        if not self.collisions:
            return "No callable collisions detected. All func IDs are unique."
        unique_ids = len({c.func_id for c in self.collisions})
        return (
            f"{self.total} callable collision event(s) on {unique_ids} "
            f"func_id(s) across {len(self.affected_files)} file(s). "
            "Promote canonical callable IDs to primary to resolve."
        )

    # ── Migration readiness ───────────────────────────────────────────────────

    def migration_readiness(self, graph: "KnowledgeGraph") -> "CallableMigrationReadiness":
        """
        Build a migration readiness snapshot from the built graph and this
        report.

        Args:
            graph: The ``KnowledgeGraph`` populated during the same build that
                   produced this report.

        Returns:
            A ``CallableMigrationReadiness`` instance describing whether
            canonical callable IDs can safely be promoted to primary IDs.
        """
        return _build_migration_readiness(graph, self)


# ── Migration readiness snapshot ──────────────────────────────────────────────

@dataclass
class CallableMigrationReadiness:
    """
    Snapshot of whether the graph is ready to promote canonical callable IDs
    to primary node IDs (replacing ``func:<path>:<name>``).

    This is the output of ``CollisionReport.migration_readiness()`` and is
    intended to be logged or surfaced in ``graph_stats`` for developer
    visibility.

    The migration is considered ready when:
      - ``all_canonical_ids_unique`` is ``True`` (no duplicate canonical aliases
        across nodes — this should always hold given span encoding).
      - ``migration_blockers`` is empty.

    Attributes:
        total_callables:          Total FUNCTION + API nodes in the graph.
        collision_free_callables: Nodes without ``callable_collisions`` metadata.
        colliding_func_ids:       Number of distinct legacy IDs that are shared
                                  by two or more callables.
        total_collision_events:   Total collision events recorded during build.
        all_canonical_ids_unique: ``True`` when every canonical alias appears on
                                  exactly one node.  Should always be ``True``
                                  because canonical IDs encode line spans.
        duplicate_canonical_aliases: Canonical aliases shared across multiple
                                  nodes (should be empty list).
        migration_blockers:       Human-readable strings describing blockers.
    """

    total_callables: int
    collision_free_callables: int
    colliding_func_ids: int
    total_collision_events: int
    all_canonical_ids_unique: bool
    duplicate_canonical_aliases: list[str]
    migration_blockers: list[str]

    @property
    def migration_ready(self) -> bool:
        """``True`` when canonical IDs can be safely promoted to primary IDs."""
        return not self.migration_blockers

    @property
    def collision_rate(self) -> float:
        """Fraction of callable nodes that carry at least one collision."""
        if self.total_callables == 0:
            return 0.0
        return (self.total_callables - self.collision_free_callables) / self.total_callables

    def summary(self) -> str:
        """Multi-line human-readable summary for log output."""
        lines = [
            f"total_callables={self.total_callables}",
            f"collision_free={self.collision_free_callables}",
            f"colliding_func_ids={self.colliding_func_ids}",
            f"total_collision_events={self.total_collision_events}",
            f"canonical_unique={self.all_canonical_ids_unique}",
            f"migration_ready={self.migration_ready}",
        ]
        if not self.migration_ready:
            for blocker in self.migration_blockers:
                lines.append(f"BLOCKER: {blocker}")
        return "  ".join(lines)


# ── Internal builder ──────────────────────────────────────────────────────────

def _build_migration_readiness(
    graph: "KnowledgeGraph",
    collision_report: CollisionReport,
) -> CallableMigrationReadiness:
    """
    Construct a ``CallableMigrationReadiness`` snapshot by scanning the graph.

    This function performs a single linear scan over all nodes and is safe to
    call at any time after ``PythonGraphBuilder.build()``.

    Args:
        graph:            The built ``KnowledgeGraph``.
        collision_report: The ``CollisionReport`` produced during the same build.

    Returns:
        A ``CallableMigrationReadiness`` instance.
    """
    from codecto.intelligence.graph import NodeType  # runtime import, avoids circular

    callable_types = (NodeType.FUNCTION, NodeType.API)

    total_callables = 0
    colliding_nodes = 0

    alias_to_node_ids: dict[str, list[str]] = {}

    for node_id, data in graph.graph.nodes(data=True):
        if data.get("type") in callable_types:
            total_callables += 1
            if data.get(CALLABLE_COLLISION_KEY):
                colliding_nodes += 1

        for alias in data.get("aliases", []):
            if alias.startswith(CALLABLE_ID_PREFIX + ":"):
                alias_to_node_ids.setdefault(alias, []).append(node_id)

    duplicate_aliases = [
        alias for alias, nodes in alias_to_node_ids.items() if len(nodes) > 1
    ]
    all_canonical_ids_unique = not duplicate_aliases

    colliding_func_ids = len({c.func_id for c in collision_report.collisions})

    blockers: list[str] = []
    if duplicate_aliases:
        blockers.append(
            f"{len(duplicate_aliases)} canonical callable alias(es) appear on multiple "
            "nodes — canonical IDs must be unique before promotion."
        )

    return CallableMigrationReadiness(
        total_callables=total_callables,
        collision_free_callables=total_callables - colliding_nodes,
        colliding_func_ids=colliding_func_ids,
        total_collision_events=collision_report.total,
        all_canonical_ids_unique=all_canonical_ids_unique,
        duplicate_canonical_aliases=duplicate_aliases,
        migration_blockers=blockers,
    )
