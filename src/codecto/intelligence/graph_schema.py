"""
Knowledge Graph schema contracts, version constant, and optional property definitions.

Phase A of the Knowledge Graph Hardening Roadmap.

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
           No canonical IDs yet.  No required source/confidence enforcement.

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

Legacy Node ID Prefixes (Phase A — frozen)
------------------------------------------
These prefixes match the IDs currently in the codebase.  They must not be
changed without also updating every consumer and adding aliases.
GraphIdResolver uses these prefixes to build and resolve IDs.

  "file:<posix-path>"                — source/config/manifest file
  "func:<posix-path>:<func-name>"    — function or method (may collide across
                                       files that share a function name — known
                                       issue scheduled for Phase B canonical IDs)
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
