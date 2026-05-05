"""
Entrypoint detection for Reachability V2.

Phase C2 — EntrypointDetector.
Phase C2.1 — Extended entrypoint surfaces (CLI, task, lambda, webhook, MQ consumer).

Responsibility
--------------
``EntrypointDetector`` scans a ``KnowledgeGraph`` and returns ``Entrypoint``
records for every node that represents an externally-reachable surface.

Supported surface types
-----------------------
All surfaces are stored as ``NodeType.API`` nodes in the graph with a
``callable_kind`` property that carries the finer-grained classification.

  NodeType.API / callable_kind=API_HANDLER
      HTTP route handler: FastAPI, Flask, Starlette, Django, Sanic, etc.
      Detected via ``@app.get``, ``@router.post``, ``@app.route``, etc.

  NodeType.API / callable_kind=CLI_HANDLER
      CLI command handler: Typer ``@app.command()``, Click ``@cli.command()``,
      bare ``@click.command``, etc.

  NodeType.API / callable_kind=CELERY_TASK
      Celery / Huey / RQ tasks: ``@app.task``, ``@celery.task``,
      ``@shared_task``, ``@huey.task``, etc.

  NodeType.API / callable_kind=LAMBDA_HANDLER
      AWS Lambda / GCP Cloud Function / Azure Function entry points.
      Detected via ``@app.lambda_handler`` decorator or conventional naming
      (``handler``, ``lambda_handler``, ``main_handler`` at module scope).

  NodeType.API / callable_kind=WEBHOOK_HANDLER
      Inbound webhook handlers: ``@app.webhook``, ``@bot.event``, etc.

  NodeType.API / callable_kind=MESSAGE_CONSUMER
      Event/queue consumers: ``@app.subscribe``, ``@consumer``, etc.

  NodeType.API / callable_kind=SCHEDULED_JOB
      Scheduled / cron job handlers: ``@scheduler.scheduled_job``,
      ``@periodic_task``, etc.

Confidence rules
----------------
  HIGH   — direct AST evidence of a known framework decorator
  MEDIUM — conventional naming (e.g. ``handler``, ``lambda_handler``) without
            an explicit decorator
  LOW    — fallback / unknown surface origin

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
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from venruk.intelligence.graph import NodeType
from venruk.intelligence.graph_schema import CallableKind
from venruk.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
)

if TYPE_CHECKING:
    from venruk.intelligence.graph import KnowledgeGraph


# ── Callable-kind → EntrypointKind mapping ────────────────────────────────────

_KIND_MAP: dict[str, EntrypointKind] = {
    CallableKind.API_HANDLER:     EntrypointKind.API,
    CallableKind.CLI_HANDLER:     EntrypointKind.CLI,
    CallableKind.CELERY_TASK:     EntrypointKind.JOB,
    CallableKind.LAMBDA_HANDLER:  EntrypointKind.JOB,
    CallableKind.WEBHOOK_HANDLER: EntrypointKind.WEBHOOK,
    CallableKind.MESSAGE_CONSUMER: EntrypointKind.MESSAGE_CONSUMER,
    CallableKind.SCHEDULED_JOB:   EntrypointKind.JOB,
}

# CallableKinds that imply HIGH confidence (explicit decorator evidence)
_HIGH_CONFIDENCE_KINDS: frozenset[str] = frozenset({
    CallableKind.API_HANDLER,
    CallableKind.CLI_HANDLER,
    CallableKind.CELERY_TASK,
    CallableKind.WEBHOOK_HANDLER,
    CallableKind.MESSAGE_CONSUMER,
    CallableKind.SCHEDULED_JOB,
})

# CallableKinds that imply only MEDIUM confidence (naming convention)
_MEDIUM_CONFIDENCE_KINDS: frozenset[str] = frozenset({
    CallableKind.LAMBDA_HANDLER,
})


# ── Evidence builders ─────────────────────────────────────────────────────────

def _build_evidence(node_id: str, node_data: dict, ep_kind: EntrypointKind) -> str:
    """
    Construct the evidence string for a detected entrypoint.

    The base payload always contains ``node_type``, ``graph_node_id``, and
    ``surface_kind``.  Known properties (``api_method``, ``api_route``,
    ``callable_kind``) are included when available.

    The result is a compact JSON string so that downstream tooling can parse
    it deterministically without ad-hoc string parsing.
    """
    payload: dict[str, str] = {
        "node_type":    "API",
        "graph_node_id": node_id,
        "surface_kind": ep_kind.value,
    }
    callable_kind = node_data.get("callable_kind")
    if callable_kind:
        payload["callable_kind"] = str(callable_kind)
    api_method = node_data.get("api_method")
    api_route  = node_data.get("api_route")
    if api_method and api_method not in ("UNKNOWN",):
        payload["api_method"] = str(api_method)
    if api_route and api_route not in ("UNKNOWN",):
        payload["api_route"] = str(api_route)
    name = node_data.get("name") or node_data.get("title")
    if name:
        payload["name"] = str(name)
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


# ── EntrypointDetector ────────────────────────────────────────────────────────

class EntrypointDetector:
    """
    Detects externally-reachable ``Entrypoint`` records from a ``KnowledgeGraph``.

    Supports all ``NodeType.API`` nodes regardless of their ``callable_kind``:
    HTTP routes, CLI commands, Celery tasks, Lambda handlers, webhooks,
    message-queue consumers, and scheduled jobs.

    The detector is stateless; a single instance may be reused across scans.

    Usage::

        detector = EntrypointDetector()
        entrypoints = detector.detect(graph)   # list[Entrypoint], sorted
    """

    def detect(self, graph: KnowledgeGraph) -> list[Entrypoint]:
        """
        Scan *graph* and return a sorted, deduplicated list of ``Entrypoint``
        records for all externally-reachable nodes.

        The graph is accessed **read-only**; no nodes or edges are added,
        removed, or modified.

        Ordering: ``(node_id, kind.value)`` ascending — stable regardless of
        networkx iteration order.

        Deduplication: only the first occurrence of each ``node_id`` within a
        given ``kind`` produces an ``Entrypoint``.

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
            if node_data.get("type") != NodeType.API:
                continue
            if node_id in seen_node_ids:
                continue
            seen_node_ids.add(node_id)

            callable_kind: str = node_data.get("callable_kind", CallableKind.API_HANDLER)
            ep_kind = _KIND_MAP.get(callable_kind, EntrypointKind.API)

            # Confidence: HIGH for explicit decorator evidence, MEDIUM for
            # naming-convention-only detection (Lambda conventional names).
            if callable_kind in _HIGH_CONFIDENCE_KINDS:
                confidence = ReachabilityConfidence.HIGH
            elif callable_kind in _MEDIUM_CONFIDENCE_KINDS:
                confidence = ReachabilityConfidence.MEDIUM
            else:
                confidence = ReachabilityConfidence.HIGH  # default: trust AST

            entrypoint = Entrypoint(
                node_id=node_id,
                kind=ep_kind,
                source=EntrypointSource.AST,
                confidence=confidence,
                evidence=_build_evidence(node_id, node_data, ep_kind),
            )
            raw.append(entrypoint)

        return sorted(raw, key=lambda ep: (ep.node_id, ep.kind.value))
