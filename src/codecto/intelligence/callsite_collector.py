"""
CallSiteCollector — Phase C2.8: CallSite AST Integration.

Purpose
-------
Resolves raw ``CallSite`` records (captured by ``ASTVisitor``) against a
fully-built ``KnowledgeGraph`` and produces a ``CallSiteReport`` containing
initial ``CallResolution`` placeholders.

Resolution strategy (Phase C2.8 — simple name-based, no import analysis)
--------------------------------------------------------------------------
For each ``CallSite``:

  1. **DYNAMIC** — ``callee_name`` is in ``DYNAMIC_CALLEE_NAMES``
     (``getattr``, ``setattr``, ``eval``, ``exec``, ``globals``, ``locals``).
     These calls cannot be statically resolved and are immediately classified
     without searching the graph.

  2. **UNRESOLVED** — No FUNCTION or API node in the graph has ``name``
     equal to ``callee_name``.  The callee may be a stdlib function, a
     third-party call, or a name not yet analysed.

  3. **RESOLVED** — Exactly one FUNCTION/API node matches the name AND that
     node has no ``callable_collisions`` metadata (i.e. the node ID is
     unambiguous).  ``resolved_callee_id`` is set to the node's canonical
     callable alias when exactly one such alias exists; otherwise to the
     legacy node ID.  (Phase C2.8.1 P1#1 — canonical callee ID contract.)

  4. **AMBIGUOUS** — Either:
       - Multiple distinct FUNCTION/API nodes share the same ``name``
         (cross-file ambiguity), or
       - Exactly one node matches but it carries ``callable_collisions``
         metadata, meaning it absorbed two or more distinct callables with
         the same legacy ``func:<path>:<name>`` ID.
     ``candidate_callee_ids`` lists all candidate node IDs.

Canonical callee ID contract (Phase C2.8.1 P1#1)
-------------------------------------------------
When the resolution state is RESOLVED:

  * If the resolved node has exactly one canonical callable alias
    (``callable:<lang>:<path>:<qname>:<start>-<end>``):
    ``resolved_callee_id`` is set to that alias.
  * Otherwise (legacy node with no canonical alias, or unexpected state):
    ``resolved_callee_id`` is set to the legacy ``func:`` node ID.

This mirrors the ``caller_callable_id`` convention established in C2.6:
both sides of a resolved call chain now carry canonical IDs, enabling
``ReachabilityAnalyzer`` to link them without an extra alias-lookup step.

Candidate lookup index (Phase C2.8.1 P0#2)
-------------------------------------------
``collect()`` pre-builds a ``name → sorted[node_ids]`` index once per
invocation — O(callable_nodes) — and uses it for O(1) per-site lookup,
replacing the previous O(callable_nodes × call_sites) linear scan.

The public ``_find_candidates(callee_name)`` method still performs a fresh
linear scan for each call; it is retained as a test utility only and is NOT
used in the hot path.

Design constraints
------------------
- Read-only graph access; no nodes or edges are created.
- Legacy ``calls: list[str]`` and CALLS edges are not touched.
- No import resolution — callee lookup is by simple ``name`` property only.
- Compatible with ``ReachabilityAnalyzer`` (future): every ``CallSite`` in
  the returned report carries a ``CallResolution`` that the analyzer can
  refine using canonical alias lookup and cross-file import analysis.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from codecto.intelligence.callsite import (
    CallResolution,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.graph_schema import CALLABLE_COLLISION_KEY, CALLABLE_ID_PREFIX

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph


# ── Dynamic callee names ──────────────────────────────────────────────────────

DYNAMIC_CALLEE_NAMES: frozenset[str] = frozenset({
    "getattr",
    "setattr",
    "eval",
    "exec",
    "globals",
    "locals",
})
"""
Callee names that are classified as DYNAMIC without graph lookup.

These Python builtins are used to invoke callables indirectly in ways that
cannot be resolved through simple name matching:

  - ``getattr(obj, 'method')()``  — method name is a runtime string
  - ``eval(expr)``               — expression evaluated at runtime
  - ``exec(code)``               — code executed at runtime
  - ``globals()[name]()``        — name resolved from global dict at runtime
  - ``locals()[name]()``         — name resolved from local dict at runtime
  - ``setattr(obj, name, fn)``   — sets attribute at runtime (indirect call)

Calls to these names are immediately resolved as ``DYNAMIC`` with
``confidence=0.0``.
"""


# ── Collector ─────────────────────────────────────────────────────────────────

class CallSiteCollector:
    """
    Resolves a list of raw ``CallSite`` records against a ``KnowledgeGraph``
    and returns a ``CallSiteReport`` with initial ``CallResolution`` entries.

    This class is stateless after construction; ``collect()`` can be called
    multiple times on different call-site lists using the same graph.

    Usage::

        collector = CallSiteCollector(graph)
        report = collector.collect(visitor.call_sites)

    The returned ``CallSiteReport`` is ready for consumption by
    ``ReachabilityAnalyzer`` (future) or direct inspection by CLI commands.

    Args:
        graph: A fully-built ``KnowledgeGraph`` (all files parsed and
               ``_resolve_call_edges()`` complete).
    """

    def __init__(self, graph: "KnowledgeGraph") -> None:
        self._graph = graph

    def collect(self, call_sites: list[CallSite]) -> CallSiteReport:
        """
        Resolve all call sites and return a populated ``CallSiteReport``.

        Each ``CallSite`` receives exactly one ``CallResolution`` entry.
        Sites are processed in the order given; the report preserves that
        order.

        Performance: builds a ``name → sorted[node_ids]`` index once —
        O(callable_nodes) — then performs O(1) lookup per call site.

        Args:
            call_sites: Raw ``CallSite`` records from ``ASTVisitor``.

        Returns:
            A ``CallSiteReport`` with one ``CallResolution`` per site.
        """
        name_index = self._build_name_index()
        report = CallSiteReport()
        for cs in call_sites:
            resolution = self._resolve_one(cs, name_index)
            report.add(cs, resolution)
        return report

    # ── Internal resolution logic ─────────────────────────────────────────────

    def _build_name_index(self) -> dict[str, list[str]]:
        """
        Build a ``name → sorted[node_ids]`` index over all FUNCTION/API nodes.

        Called once per ``collect()`` invocation — O(callable_nodes).  The
        resulting dict is passed to ``_resolve_one()`` for O(1) per-site
        lookup, replacing the previous O(callable_nodes) linear scan per site.

        Each bucket is sorted lexicographically for deterministic ordering
        across Python versions and across different graph iteration orders.

        Returns:
            Dict mapping simple callable name to sorted list of node IDs.
        """
        from codecto.intelligence.graph import NodeType  # runtime import

        callable_types = (NodeType.FUNCTION, NodeType.API)
        index: dict[str, list[str]] = {}
        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("type") in callable_types:
                name = data.get("name")
                if name:
                    index.setdefault(name, []).append(node_id)
        for bucket in index.values():
            bucket.sort()
        return index

    def _resolve_one(
        self,
        cs: CallSite,
        name_index: dict[str, list[str]],
    ) -> CallResolution:
        """
        Resolve a single ``CallSite`` to a ``CallResolution``.

        Resolution order:
          1. DYNAMIC  — callee name is in ``DYNAMIC_CALLEE_NAMES``.
          2. UNRESOLVED — no matching callable node in index.
          3. AMBIGUOUS  — multiple node candidates, or one node with
                          ``callable_collisions`` (absorbs multiple callables).
          4. RESOLVED   — exactly one unambiguous node candidate.

        Canonical callee ID (P1#1): when RESOLVED, ``resolved_callee_id`` is
        set to the node's single canonical callable alias if one exists, or to
        the legacy node ID otherwise.

        Args:
            cs:         The call site to resolve.
            name_index: Pre-built name-to-node-IDs index from
                        ``_build_name_index()``.

        Returns:
            A ``CallResolution`` for this site.
        """
        # 1. Dynamic builtin — cannot be statically resolved
        if cs.callee_name in DYNAMIC_CALLEE_NAMES:
            return CallResolution.dynamic()

        # 2. Find all callable nodes whose simple name matches (O(1) lookup)
        candidates = name_index.get(cs.callee_name, [])

        if not candidates:
            # 3. Nothing found — external call or out-of-scope symbol
            return CallResolution.unresolved()

        if len(candidates) == 1:
            node_id = candidates[0]
            node_data = self._graph.graph.nodes[node_id]
            # A single node that absorbed multiple callables is still ambiguous
            if node_data.get(CALLABLE_COLLISION_KEY):
                return CallResolution.ambiguous(candidates, confidence=0.5)
            # Genuine single candidate — resolve with canonical callee ID (P1#1)
            aliases = node_data.get("aliases", [])
            canonical_aliases = [
                a for a in aliases if a.startswith(CALLABLE_ID_PREFIX + ":")
            ]
            callee_id = canonical_aliases[0] if len(canonical_aliases) == 1 else node_id
            return CallResolution.resolved(callee_id, confidence=1.0)

        # Multiple distinct nodes with the same name (cross-file or same-file)
        return CallResolution.ambiguous(candidates, confidence=0.5)

    def _find_candidates(self, callee_name: str) -> list[str]:
        """
        Return all FUNCTION/API node IDs whose ``name`` property matches
        ``callee_name``.

        .. warning::
            This method performs a full linear scan of all graph nodes for
            each call — O(callable_nodes).  It is retained as a **test
            utility** only and is NOT called in the hot path.  Production
            code uses the pre-built index inside ``collect()``.

        Args:
            callee_name: Simple (unqualified) function or method name.

        Returns:
            Sorted list of matching node IDs.
        """
        from codecto.intelligence.graph import NodeType  # runtime import

        callable_types = (NodeType.FUNCTION, NodeType.API)
        return sorted(
            node_id
            for node_id, data in self._graph.graph.nodes(data=True)
            if data.get("type") in callable_types
            and data.get("name") == callee_name
        )
