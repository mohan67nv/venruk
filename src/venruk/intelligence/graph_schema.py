"""
Knowledge Graph schema contracts, version constant, and optional property definitions.

Phase A  — schema versioning, legacy ID freeze, optional metadata contract.
Phase C2.6 — callable identity contract: CallableKind, canonical callable ID prefix,
              CALLABLE_METADATA_PROPERTIES tuple.

Purpose
-------
This module is the single source of truth for the KnowledgeGraph schema.
It documents the current (legacy) schema exactly as it exists, introduces a
versioning mechanism, and defines optional enrichment properties that new code
SHOULD set but existing code is not required to set.

Versioning
----------
GRAPH_SCHEMA_VERSION is stamped on every KnowledgeGraph at creation time.
Increment it only when making backward-incompatible changes.

  kg.v1  — Phase A (current).
           Legacy node/edge IDs frozen.  Optional metadata properties introduced.
           Callable identity metadata added in Phase C2.6 (non-breaking: additive).
           Canonical callable IDs carried as aliases alongside legacy func IDs.

Optional Properties (Phase A)
------------------------------
New code SHOULD supply these on add_node() / add_edge() calls.
Existing legacy code need not be changed.

  node:
    source      (str)        — which system produced this node.  See NodeSource.
    confidence  (str)        — how certain the producer is.  See ConfidenceValue.
    aliases     (list[str])  — alternate IDs by which this node can be resolved.
    label       (str)        — human-readable display name (distinct from "title").
    schema_version (str)     — schema version at time of node creation.

  edge:
    source      (str)        — which system produced this edge.  See EdgeSource.
    confidence  (str)        — producer certainty.
    evidence    (str)        — pointer to the artifact that produced this edge,
                               e.g. file path + line, CODEOWNERS rule, scanner ID.

Required Properties (enforced by GraphValidator)
-------------------------------------------------
  node:  type   (NodeType enum value)
  edge:  type   (EdgeType enum value)

Callable Identity Contract (Phase C2.6)
----------------------------------------
FUNCTION and API nodes SHOULD carry these additional metadata properties.
PythonGraphBuilder emits them starting from Phase C2.6.
Legacy/manual nodes may omit them; GraphValidator reports INFO for missing fields.

  language        (str)   — language identifier, e.g. "python".  See CallableKind.
  qualified_name  (str)   — fully-qualified callable name within the file.
                            Examples:
                              "create_user"              (module-level function)
                              "UserService.validate"     (class method)
                              "UserService.create.<locals>.normalize"  (nested)
  callable_kind   (str)   — kind of callable.  See CallableKind.
  start_line      (int)   — first line of the callable definition (1-based).
  end_line        (int)   — last line of the callable definition (1-based).

Canonical Callable ID (Phase C2.6 — stored in aliases, NOT as primary node ID)
--------------------------------------------------------------------------------
The canonical callable ID is:

    callable:<language>:<repo_relative_path>:<qualified_name>:<start_line>-<end_line>

Examples:
    callable:python:src/api/users.py:create_user:10-25
    callable:python:src/services/user.py:UserService.validate:40-58
    callable:python:src/tasks/report.py:generate.<locals>.format_row:88-94

This canonical ID is stored in the node's ``aliases`` list alongside the
legacy ``func:<path>:<name>`` ID.  The PRIMARY node ID remains ``func:<path>:<name>``
to preserve all existing CLI commands, graph queries, and test contracts.

``GraphIdResolver.resolve()`` finds nodes by canonical alias transparently.
``GraphIdResolver.format_callable_id()`` constructs the canonical form.
``GraphIdResolver.resolve_callable()`` looks up by canonical form.

Legacy Node ID Prefixes (Phase A — frozen)
------------------------------------------
These prefixes match the IDs currently in the codebase.  They must not be
changed without also updating every consumer and adding aliases.
GraphIdResolver uses these prefixes to build and resolve IDs.

  "file:<posix-path>"                — source/config/manifest file
  "func:<posix-path>:<func-name>"    — function or method (legacy primary ID;
                                       canonical alias is callable:python:...)
  "class:<posix-path>:<class-name>"  — class definition
  "team:<name>"                      — engineering team (set by OwnershipEngine)
  "<finding.id>"                     — scanner finding (UUID, unformatted)
"""

from __future__ import annotations

# ── Schema version ────────────────────────────────────────────────────────────

GRAPH_SCHEMA_VERSION: str = "kg.v1"
"""
Current KnowledgeGraph schema version.

Increment to "kg.v2" when Phase B canonical ID migration begins.
"""


# ── Well-known source values ──────────────────────────────────────────────────

class NodeSource:
    """
    Well-known values for the optional node ``source`` property.

    Producers should set ``source`` to indicate which system created the node.
    Unknown or legacy nodes may omit ``source``; the validator will warn.
    """

    AST = "ast"
    """Node was produced by PythonGraphBuilder from Python AST parsing."""

    SCANNER = "scanner"
    """Node represents a finding injected by a scanner plugin."""

    OWNERSHIP = "ownership"
    """Node was created by OwnershipEngine (e.g. TEAM nodes)."""

    RISK = "risk"
    """Node was created by RiskStage (e.g. ATTACK_PATH, BLAST_RADIUS)."""

    MEMORY = "memory"
    """Node was created by the AI memory store."""

    MANUAL = "manual"
    """Node was created through a CLI command or manual call to add_node()."""

    SYSTEM = "system"
    """Node was created by internal system processes (e.g. REPOSITORY root node)."""


class EdgeSource:
    """
    Well-known values for the optional edge ``source`` property.

    Producers should set ``source`` to indicate which system created the edge.
    """

    AST = "ast"
    """Edge was derived from AST parsing (CONTAINS, CALLS)."""

    SCANNER = "scanner"
    """Edge links a finding node to a file node."""

    OWNERSHIP = "ownership"
    """Edge was created by OwnershipEngine (OWNS)."""

    RISK = "risk"
    """Edge was created by reachability or attack-path analysis."""

    SYSTEM = "system"
    """Edge was created by internal system processes."""


# ── Well-known confidence values ──────────────────────────────────────────────

class ConfidenceValue:
    """
    Allowed values for the optional node/edge ``confidence`` property.

    Producers should indicate how certain they are about the node or edge.
    Consumers (reachability, risk) can use this to weight paths.
    """

    LOW = "LOW"
    """Heuristic or indirect evidence; may be incorrect."""

    MEDIUM = "MEDIUM"
    """Reasonable confidence; likely correct but not verified."""

    HIGH = "HIGH"
    """Strong evidence; validated by the producer."""

    SYSTEM = "SYSTEM"
    """System-generated fact; treated as authoritative (e.g. filesystem scan)."""


# ── Node and edge property contracts ─────────────────────────────────────────

REQUIRED_NODE_PROPERTIES: tuple[str, ...] = ("type",)
"""Node properties that MUST be present.  GraphValidator raises ERROR if missing."""

OPTIONAL_NODE_PROPERTIES: tuple[str, ...] = (
    "source",
    "confidence",
    "aliases",
    "label",
    "schema_version",
)
"""Node properties that SHOULD be present.  GraphValidator reports INFO if missing."""

REQUIRED_EDGE_PROPERTIES: tuple[str, ...] = ("type",)
"""Edge properties that MUST be present.  GraphValidator raises ERROR if missing."""

OPTIONAL_EDGE_PROPERTIES: tuple[str, ...] = (
    "source",
    "confidence",
    "evidence",
)
"""Edge properties that SHOULD be present.  GraphValidator reports INFO if missing."""


# ── Legacy node ID prefix registry (Phase A — frozen) ────────────────────────

LEGACY_ID_PREFIXES: dict[str, str] = {
    "file":  "file:<posix-path>  — source/config/manifest file node",
    "func":  "func:<posix-path>:<func-name>  — function or method node",
    "class": "class:<posix-path>:<class-name>  — class definition node",
    "team":  "team:<name>  — engineering team node (set by OwnershipEngine)",
}
"""
Registry of legacy ID prefix patterns.

These are the ID schemes currently emitted by PythonGraphBuilder,
GraphStage, KnowledgeGraph.build_from_scan(), and OwnershipEngine.
They are frozen in Phase A.  Phase B will introduce canonical IDs
alongside these as aliases.

Do not add new prefixes here without also updating GraphIdResolver.
"""

# Finding nodes use the scanner-generated UUID directly (no prefix).
# This is a known design choice; future canonical IDs will use:
#   "finding:<scanner>:<rule_id>:<location_fingerprint>"
FINDING_NODE_HAS_NO_PREFIX: str = (
    "Finding nodes use finding.id (UUID) directly as their graph node ID. "
    "No prefix.  GraphIdResolver resolves them via exact match or rule_id search."
)


# ── Callable kind values (Phase C2.6) ─────────────────────────────────────────

class CallableKind:
    """
    Well-known values for the ``callable_kind`` property on FUNCTION and API nodes.

    Phase C2.6 — callable identity contract.

    ``PythonGraphBuilder`` emits one of these values on every FUNCTION/API node
    it creates.  Consumers (``EntrypointDetector``, future ``ReachabilityAnalyzer``)
    use this to understand how the callable can be reached.
    """

    MODULE_FUNCTION = "module_function"
    """
    Top-level function defined directly in a module (not inside a class or
    another function).  Can be imported and called from any module that imports
    this file.
    """

    METHOD = "method"
    """
    Instance method, class method, or static method defined inside a class body.
    Reachability requires knowing the class instance or type.
    """

    API_HANDLER = "api_handler"
    """
    HTTP route handler detected via a framework decorator
    (``@app.get``, ``@router.post``, etc.).  Classified as ``NodeType.API``
    in the graph.  Directly reachable from external HTTP traffic.
    """

    NESTED_FUNCTION = "nested_function"
    """
    Function defined inside another function's body (closure).  Its
    ``qualified_name`` contains the ``<locals>`` marker:
    ``outer_func.<locals>.inner_func``.

    Nested functions are generally NOT directly reachable from outside their
    enclosing callable unless they escape through return values or closures.
    """

    CLI_HANDLER = "cli_handler"
    """
    CLI command handler detected via a CLI framework decorator:
    Typer ``@app.command()``, Click ``@cli.command()`` / ``@click.command()``.
    Directly reachable by any user who can run the CLI binary.
    """

    CELERY_TASK = "celery_task"
    """
    Celery / Huey / RQ task detected via ``@app.task``, ``@celery.task``,
    ``@shared_task``, ``@huey.task``, or ``@queue.task``.
    Reachable by the message broker (Redis, RabbitMQ, SQS).
    """

    LAMBDA_HANDLER = "lambda_handler"
    """
    AWS Lambda / GCP Cloud Function / Azure Function entry point detected
    via conventional naming (``def handler``, ``def lambda_handler``,
    ``def main``) in handler-pattern files, or via ``@app.lambda_handler``.
    """

    WEBHOOK_HANDLER = "webhook_handler"
    """
    Inbound webhook handler detected via framework-specific webhook decorators
    (``@app.webhook``, ``@bot.event``, Discord/Slack webhook patterns).
    Reachable by external services that can POST to the webhook endpoint.
    """

    MESSAGE_CONSUMER = "message_consumer"
    """
    Event/queue consumer detected via messaging framework decorators:
    ``@app.on_event``, ``@consumer.subscribe``, ``@kafka_consumer``,
    ``@sqs_consumer``, ``@app.subscribe``.
    """

    SCHEDULED_JOB = "scheduled_job"
    """
    Scheduled / cron job handler detected via APScheduler, Celery Beat,
    or Django-Q decorators (``@scheduler.scheduled_job``, ``@periodic_task``).
    """


# ── Callable identity metadata properties (Phase C2.6) ───────────────────────

CALLABLE_METADATA_PROPERTIES: tuple[str, ...] = (
    "language",
    "qualified_name",
    "callable_kind",
    "start_line",
    "end_line",
)
"""
Properties that FUNCTION and API nodes SHOULD carry starting from Phase C2.6.

These are checked by ``GraphValidator`` at INFO level; missing values do not
invalidate the graph but indicate that the node predates callable identity
hardening.

  language       (str)  — language tag, e.g. "python".
  qualified_name (str)  — class/scope-qualified name, e.g. "UserService.validate".
  callable_kind  (str)  — one of the ``CallableKind`` constants.
  start_line     (int)  — first line of the callable definition (1-based).
  end_line       (int)  — last line of the callable definition (1-based).
"""

CALLABLE_ID_PREFIX: str = "callable"
"""
Prefix for canonical callable IDs introduced in Phase C2.6.

Canonical callable IDs are stored in the node's ``aliases`` list alongside
the legacy ``func:<path>:<name>`` primary ID:

    callable:<language>:<repo_relative_path>:<qualified_name>:<start_line>-<end_line>

Examples:
    callable:python:src/api/users.py:create_user:10-25
    callable:python:src/services/user.py:UserService.validate:40-58
"""

CALLABLE_COLLISION_KEY: str = "callable_collisions"
"""
Property key for the callable-collision metadata list stored on graph nodes.

Phase C2.7 collision hardening.

Set by ``PythonGraphBuilder`` / ``ASTVisitor`` when two or more distinct
callables share the same legacy ``func:<path>:<name>`` node ID — for example
when ``UserService.validate`` and ``AdminService.validate`` both reside in the
same file and produce the same legacy primary ID.

When present, the value is a ``list[dict]`` where each entry represents one
colliding callable:

    [
        {
            "qualified_name": str,       # class-qualified callable name
            "start_line":     int,       # first line of the definition (1-based)
            "end_line":       int,       # last line of the definition (1-based)
            "canonical_id":   str|None,  # canonical alias (callable:…) or None
        },
        ...
    ]

The number of entries equals the number of DISTINCT callables that were
written to this node ID.  The ``qualified_name`` field on the node itself
holds the value from the LAST overwrite (last wins in networkx).

``GraphValidator`` reports a WARNING for any node carrying this key.
``GraphIdResolver.find_colliding_callable_nodes()`` enumerates all such nodes.
"""

CALLSITE_ID_PREFIX: str = "callsite"
"""
Prefix for CallSite record IDs introduced in Phase C2.7.

A CallSite ID uniquely identifies a specific call expression at a source
location.  The ID encodes the containing file path and the call expression's
start position (line and column), which are stable across re-parses as long
as the source is not reformatted:

    callsite:<repo_relative_path>:<start_line>:<start_col>

Examples:
    callsite:src/services/user.py:42:8
    callsite:src/api/users.py:17:4

CallSite records are NOT graph nodes.  They exist as a pure data-contract
layer (``intelligence/callsite.py``) independent of the KnowledgeGraph.
The future ``CallSiteExtractor`` will populate ``CallSiteReport`` instances
from AST data and attach them to ``PipelineContext``.
"""
