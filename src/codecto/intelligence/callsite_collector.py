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
     unambiguous).  ``resolved_callee_id`` is set to the matching node ID.

  4. **AMBIGUOUS** — Either:
       - Multiple distinct FUNCTION/API nodes share the same ``name``
         (cross-file ambiguity), or
       - Exactly one node matches but it carries ``callable_collisions``
         metadata, meaning it absorbed two or more distinct callables with
         the same legacy ``func:<path>:<name>`` ID.
     ``candidate_callee_ids`` lists all candidate node IDs.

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
from codecto.intelligence.graph_schema import CALLABLE_COLLISION_KEY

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

        Args:
            call_sites: Raw ``CallSite`` records from ``ASTVisitor``.

        Returns:
            A ``CallSiteReport`` with one ``CallResolution`` per site.
        """
        report = CallSiteReport()
        for cs in call_sites:
            resolution = self._resolve_one(cs)
            report.add(cs, resolution)
        return report

    # ── Internal resolution logic ─────────────────────────────────────────────

    def _resolve_one(self, cs: CallSite) -> CallResolution:
        """
        Resolve a single ``CallSite`` to a ``CallResolution``.

        Resolution order:
          1. DYNAMIC  — callee name is in ``DYNAMIC_CALLEE_NAMES``.
          2. UNRESOLVED — no matching callable node in graph.
          3. AMBIGUOUS  — multiple node candidates, or one node with
                          ``callable_collisions`` (absorbs multiple callables).
          4. RESOLVED   — exactly one unambiguous node candidate.

        Args:
            cs: The call site to resolve.

        Returns:
            A ``CallResolution`` for this site.
        """
        # 1. Dynamic builtin — cannot be statically resolved
        if cs.callee_name in DYNAMIC_CALLEE_NAMES:
            return CallResolution.dynamic()

        # 2. Find all callable nodes whose simple name matches
        candidates = self._find_candidates(cs.callee_name)

        if not candidates:
            # 3. Nothing found — external call or out-of-scope symbol
            return CallResolution.unresolved()

        if len(candidates) == 1:
            node_id = candidates[0]
            node_data = self._graph.graph.nodes[node_id]
            # A single node that absorbed multiple callables is still ambiguous
            if node_data.get(CALLABLE_COLLISION_KEY):
                return CallResolution.ambiguous(candidates, confidence=0.5)
            # Genuine single candidate — unambiguous
            return CallResolution.resolved(node_id, confidence=1.0)

        # Multiple distinct nodes with the same name (cross-file or same-file)
        return CallResolution.ambiguous(candidates, confidence=0.5)

    def _find_candidates(self, callee_name: str) -> list[str]:
        """
        Return all FUNCTION/API node IDs whose ``name`` property matches
        ``callee_name``.

        This is a simple linear scan by name property — no import resolution
        or scope analysis.  The result is sorted for determinism.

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
