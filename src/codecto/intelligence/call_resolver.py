"""
Call Resolution Diagnostics for Reachability V2.

Phase C2.5 — CallResolver only.

Responsibility
--------------
``CallResolver`` inspects ``FUNCTION`` and ``API`` nodes in a ``KnowledgeGraph``
and evaluates every callee name recorded in each node's ``calls`` property.
For each callee that could not be connected via a ``CALLS`` edge, it emits
an ``UnresolvedCall`` diagnostic.

The resolver is **read-only** — it never adds nodes, edges, or modifies any
property on the graph.

Background: how PythonGraphBuilder records calls
-------------------------------------------------
``ASTVisitor.visit_Call()`` appends every detected callee name to the caller
node's ``calls`` property (a ``list[str]``).  After the full file walk,
``_resolve_call_edges()`` iterates those lists and creates a ``CALLS`` edge for
each name that can be matched to a known FUNCTION/API node in the graph.  Names
that remain unmatched receive no edge.

``CallResolver.resolve()`` performs the converse: for each declared callee name
that lacks a corresponding outgoing ``CALLS`` edge, it determines *why* it was
not resolved and emits the appropriate diagnostic.

Resolution categories
---------------------
RESOLVED
    A ``CALLS`` edge from this caller to a node whose ``name`` property matches
    the callee name exists.  No diagnostic generated.

DYNAMIC_CALL
    The callee name is a Python built-in dispatch primitive: ``getattr``,
    ``setattr``, ``eval``, ``exec``, ``globals``, ``locals``, ``vars``,
    ``__import__``.  These cannot be statically resolved to a single target.
    ``confidence_impact = 0.5`` (one confidence tier degradation).

AMBIGUOUS_MATCH
    Two or more FUNCTION/API nodes share the callee name.
    ``_resolve_call_edges()`` picked one arbitrarily (last seen); this resolver
    surfaces the ambiguity.
    ``confidence_impact = 0.3`` (partial degradation — a candidate exists).

MISSING_SYMBOL
    No FUNCTION/API node carries this name.  The callee is either in an
    unscanned module, an external dependency, or a typo.
    ``confidence_impact = 0.5`` (one confidence tier degradation).

Confidence impact values
------------------------
These values match the ``UnresolvedCall.confidence_impact`` contract in
``reachability_models.py``:

    0.0  — no impact
    0.3  — partial / AMBIGUOUS_MATCH
    0.5  — one-tier / MISSING_SYMBOL, DYNAMIC_CALL
    1.0  — full degradation (not used here)

Ordering
--------
Results are sorted by ``(caller_node_id, callee_name, reason.value)`` before
being returned.  This guarantees deterministic output regardless of networkx
graph iteration order.

Future integration
------------------
``ReachabilityAnalyzer`` (Phase C3) will call:

    resolver = CallResolver()
    unresolved = resolver.resolve(context.graph)

and use ``unresolved`` to degrade confidence on AttackPaths whose routes pass
through callers with high ``confidence_impact`` diagnostics.

No pipeline wiring, ``PipelineContext`` changes, or ``ScanService`` changes
are introduced in this phase.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from codecto.intelligence.graph import EdgeType, NodeType
from codecto.intelligence.reachability_models import (
    UnresolvedCall,
    UnresolvedCallReason,
)

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph


# ── Dynamic-dispatch sentinel names ───────────────────────────────────────────

#: Callee names that are always classified as DYNAMIC_CALL regardless of
#: whether a matching graph node exists.  These functions are used for
#: runtime dispatch and cannot be statically traced to a single target.
DYNAMIC_CALL_NAMES: frozenset[str] = frozenset({
    "getattr",
    "setattr",
    "hasattr",
    "delattr",
    "eval",
    "exec",
    "globals",
    "locals",
    "vars",
    "__import__",
})


# ── Confidence-impact constants ────────────────────────────────────────────────

#: DYNAMIC_CALL: dispatch cannot be traced; caller site is a genuine gap.
_IMPACT_DYNAMIC: float = 0.5

#: AMBIGUOUS_MATCH: one candidate exists but identity is uncertain.
_IMPACT_AMBIGUOUS: float = 0.3

#: MISSING_SYMBOL: callee absent from graph; likely external or unscanned.
_IMPACT_MISSING: float = 0.5


# ── Suggested next steps ──────────────────────────────────────────────────────

_HINT_DYNAMIC = (
    "Dynamic dispatch detected; verify call targets manually or add "
    "explicit import resolution to the scan configuration."
)
_HINT_AMBIGUOUS = (
    "Multiple functions share this name; qualify the callee with its "
    "file path to produce an unambiguous graph node ID."
)
_HINT_MISSING = (
    "Symbol not found in the graph; it may be defined in an external "
    "library, an unscanned module, or via a non-standard import pattern."
)


# ── CallResolver ──────────────────────────────────────────────────────────────

class CallResolver:
    """
    Evaluates ``CALLS`` relationships in a ``KnowledgeGraph`` and emits
    ``UnresolvedCall`` diagnostics for every callee that could not be
    resolved to a concrete graph node.

    The resolver is **stateless** — a single instance may be reused across
    multiple graphs without side effects.

    Usage::

        resolver = CallResolver()
        diagnostics = resolver.resolve(graph)   # list[UnresolvedCall], sorted

    The graph is accessed **read-only**; no nodes, edges, or properties are
    added, removed, or modified.
    """

    def resolve(self, graph: KnowledgeGraph) -> list[UnresolvedCall]:
        """
        Inspect all ``FUNCTION`` and ``API`` nodes and return sorted diagnostics
        for every callee that was not resolved to a ``CALLS`` edge.

        Algorithm
        ---------
        1. Build a name → ``list[node_id]`` lookup for every FUNCTION/API node.
        2. For every FUNCTION/API node that has a non-empty ``calls`` property:
           a. Collect the set of callee names already connected by outgoing
              ``CALLS`` edges (resolved names).
           b. For each unresolved callee name, classify the reason and emit an
              ``UnresolvedCall`` diagnostic.
        3. Sort and return.

        Ordering: ``(caller_node_id, callee_name, reason.value)`` ascending.

        Parameters
        ----------
        graph:
            A ``KnowledgeGraph`` instance (may be empty or partially built).

        Returns
        -------
        list[UnresolvedCall]
            Sorted diagnostics.  Returns ``[]`` when all calls are resolved or
            the graph contains no FUNCTION/API nodes with declared calls.
        """
        # ── Step 1: build name → [node_id] lookup ────────────────────────────
        func_name_map: dict[str, list[str]] = {}
        for node_id, data in graph.graph.nodes(data=True):
            if data.get("type") in (NodeType.FUNCTION, NodeType.API):
                name = data.get("name")
                if name:
                    func_name_map.setdefault(name, []).append(node_id)

        # ── Step 2: collect diagnostics ───────────────────────────────────────
        diagnostics: list[UnresolvedCall] = []

        for caller_id, caller_data in graph.graph.nodes(data=True):
            if caller_data.get("type") not in (NodeType.FUNCTION, NodeType.API):
                continue

            declared_calls: list[str] = caller_data.get("calls", [])
            if not declared_calls:
                continue

            # Names already connected via outgoing CALLS edges.
            resolved_names: set[str] = set()
            for _, target_id, edge_data in graph.graph.out_edges(caller_id, data=True):
                if edge_data.get("type") == EdgeType.CALLS:
                    target_name = graph.graph.nodes[target_id].get("name")
                    if target_name:
                        resolved_names.add(target_name)

            file_path: str = caller_data.get("path", "")

            for callee_name in declared_calls:
                if callee_name in resolved_names:
                    continue  # connected by a CALLS edge — no diagnostic

                reason, impact, hint = _classify(callee_name, func_name_map)
                diagnostics.append(
                    UnresolvedCall(
                        caller_node_id=caller_id,
                        callee_name=callee_name,
                        file_path=file_path,
                        reason=reason,
                        line_number=None,  # AST visitor does not record line per call
                        confidence_impact=impact,
                        suggested_next_step=hint,
                    )
                )

        # ── Step 3: deterministic sort ────────────────────────────────────────
        diagnostics.sort(
            key=lambda uc: (uc.caller_node_id, uc.callee_name, uc.reason.value)
        )
        return diagnostics


# ── Classification helper ─────────────────────────────────────────────────────

def _classify(
    callee_name: str,
    func_name_map: dict[str, list[str]],
) -> tuple[UnresolvedCallReason, float, str]:
    """
    Classify an unresolved callee name and return ``(reason, impact, hint)``.

    Priority order:
      1. DYNAMIC_CALL  — callee is a known dynamic-dispatch sentinel.
      2. AMBIGUOUS_MATCH — multiple nodes share the name.
      3. MISSING_SYMBOL  — no node carries the name.
    """
    if callee_name in DYNAMIC_CALL_NAMES:
        return UnresolvedCallReason.DYNAMIC_CALL, _IMPACT_DYNAMIC, _HINT_DYNAMIC

    candidates = func_name_map.get(callee_name, [])
    if len(candidates) > 1:
        return UnresolvedCallReason.AMBIGUOUS_MATCH, _IMPACT_AMBIGUOUS, _HINT_AMBIGUOUS

    return UnresolvedCallReason.MISSING_SYMBOL, _IMPACT_MISSING, _HINT_MISSING
