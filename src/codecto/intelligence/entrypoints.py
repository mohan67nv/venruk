"""
Entrypoint detection for Reachability V2.

Phase C2 — EntrypointDetector only.

Responsibility
--------------
``EntrypointDetector`` scans a ``KnowledgeGraph`` and returns ``Entrypoint``
records for every node that represents an externally-reachable surface.

Phase C2 supports **one** surface type: ``NodeType.API`` nodes.

API nodes are created by ``PythonGraphBuilder`` (``ast_builder.py``) when
it encounters a function decorated with a recognised HTTP-route decorator
(``@app.get``, ``@router.post``, etc.).  Each such function receives
``type = NodeType.API`` plus optional properties ``api_method``, ``api_route``,
``title``, and ``name``.

Surfaces NOT supported in this phase (deferred to later phases):
  - CLI entry points  (Click commands, argparse ``main``)
  - Lambda / serverless handlers
  - Queue / event consumers
  - Scheduled jobs / cron functions
  - Framework-level inference beyond explicit decorators

Ordering
--------
Results are sorted by ``(node_id, kind.value)`` before being returned.
This guarantees that scans of identical graphs always produce the same
output sequence, which is required for deterministic ``AttackPath`` IDs
in Phase C3.

Graph contract
--------------
``EntrypointDetector.detect()`` is **read-only**.  It inspects node data
via ``graph.graph.nodes(data=True)`` and never calls ``add_node``,
``add_edge``, or any mutation method on the ``KnowledgeGraph``.

Future integration
------------------
``ReachabilityAnalyzer`` (Phase C3) will call:

    detector = EntrypointDetector()
    entrypoints = detector.detect(context.graph)

No pipeline wiring, ``PipelineContext`` changes, or ``ScanService`` changes
are introduced here.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from codecto.intelligence.graph import NodeType
from codecto.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
)

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph


# ── Evidence builders ─────────────────────────────────────────────────────────

def _build_api_evidence(node_id: str, node_data: dict) -> str:
    """
    Construct the evidence string for an API entrypoint.

    The base payload always contains ``node_type`` and ``graph_node_id``.
    When the node carries ``api_method`` and ``api_route`` properties from
    ``PythonGraphBuilder``, those are included to produce a richer description.

    The result is a compact JSON string so that downstream tooling (CLI,
    reporting) can parse it deterministically without ad-hoc string parsing.

    Example outputs:
        '{"node_type": "API", "graph_node_id": "func:src/api/routes.py:get_users"}'
        '{"node_type": "API", "graph_node_id": "func:src/api/routes.py:create_item",
          "api_method": "POST", "api_route": "/items"}'
    """
    payload: dict[str, str] = {
        "node_type": "API",
        "graph_node_id": node_id,
    }
    api_method = node_data.get("api_method")
    api_route = node_data.get("api_route")
    if api_method and api_method != "UNKNOWN":
        payload["api_method"] = str(api_method)
    if api_route and api_route != "UNKNOWN":
        payload["api_route"] = str(api_route)
    return json.dumps(payload, ensure_ascii=False)


# ── EntrypointDetector ────────────────────────────────────────────────────────

class EntrypointDetector:
    """
    Detects externally-reachable ``Entrypoint`` records from a ``KnowledgeGraph``.

    Phase C2 supports ``NodeType.API`` only.

    Usage::

        detector = EntrypointDetector()
        entrypoints = detector.detect(graph)   # list[Entrypoint], sorted

    The detector is stateless; a single instance may be reused across scans.
    """

    def detect(self, graph: KnowledgeGraph) -> list[Entrypoint]:
        """
        Scan *graph* and return a sorted, deduplicated list of ``Entrypoint``
        records for all externally-reachable nodes.

        The graph is accessed **read-only**; no nodes or edges are added,
        removed, or modified.

        Ordering: ``(node_id, kind.value)`` ascending, so output is stable
        regardless of iteration order of the underlying ``networkx.DiGraph``.

        Deduplication: only the first occurrence of each ``node_id`` within a
        given ``kind`` produces an ``Entrypoint`` (duplicate suppression by
        ``node_id``).

        Parameters
        ----------
        graph:
            A ``KnowledgeGraph`` instance (may be empty).

        Returns
        -------
        list[Entrypoint]
            Sorted, deduplicated entrypoints.  Returns ``[]`` for an empty
            or node-free graph.
        """
        seen_node_ids: set[str] = set()
        raw: list[Entrypoint] = []

        for node_id, node_data in graph.graph.nodes(data=True):
            node_type = node_data.get("type")
            if node_type != NodeType.API:
                continue
            if node_id in seen_node_ids:
                continue
            seen_node_ids.add(node_id)

            entrypoint = Entrypoint(
                node_id=node_id,
                kind=EntrypointKind.API,
                source=EntrypointSource.AST,
                confidence=ReachabilityConfidence.HIGH,
                evidence=_build_api_evidence(node_id, node_data),
            )
            raw.append(entrypoint)

        return sorted(raw, key=lambda ep: (ep.node_id, ep.kind.value))
