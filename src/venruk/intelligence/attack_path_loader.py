"""
Attack Path Persistence — GA-1 loader contract.

Provides read-only helpers for consuming the ``attack_paths.v1`` block
that ScanService writes into ``ScanResult.metadata["attack_paths"]``.

This module is the **only** entry point future CLI commands, API consumers,
and dashboard integrations should use when loading persisted attack-path
intelligence from a ScanResult.

Design principles
-----------------
1.  Never recompute.  All data is taken verbatim from the serialized block.
2.  Backward compatible.  Absent block → graceful empty result, never an error.
3.  Schema-versioned.  Consumers can call ``is_supported_schema()`` to gate
    on schema versions they understand before attempting deserialization.
4.  Isolation.  No imports from graph, pipeline, stages, or CLI.

Usage (future CLI consumer)
---------------------------
::

    from venruk.intelligence.attack_path_loader import (
        load_attack_paths_block,
        AttackPathsBlock,
    )

    # result is a ScanResult (loaded from JSON or returned by ScanService)
    block = load_attack_paths_block(result.metadata)
    if block is None:
        # Old scan — no persisted paths
        ...
    else:
        for ap in block.attack_paths:
            print(ap.id, ap.confidence, ap.explain)
        for fid, meta in block.finding_meta.items():
            print(fid, meta.status)

Non-regression contract
-----------------------
This loader NEVER modifies ScanResult.metadata, finding.severity, or any
other field on the objects it returns.  All returned objects are freshly
deserialized; the caller receives independent copies, not references to
shared state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.intelligence.reachability_models import (
    AttackPath,
    Entrypoint,
    FindingDiagnostics,
    ReachabilityMeta,
)

# The only schema version this loader understands.
ATTACK_PATHS_SCHEMA_VERSION = "attack_paths.v1"


# ── Deserialized block ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class AttackPathsBlock:
    """
    Deserialized view of the ``attack_paths.v1`` metadata block.

    All fields mirror ``_build_attack_path_block()`` output; see that function
    for field semantics.

    ``attack_paths`` is the enriched list (from AttackPathBuilder), not the
    raw list from ReachabilityReport.attack_paths.

    ``finding_meta`` maps finding_id → ReachabilityMeta for all findings that
    were analyzed in the scan that produced this block.

    ``stats`` is a plain dict of aggregate counts.  Consumers that only need
    counts can read this without touching the full path list.

    ``node_locations`` (GA-1.1) maps node_id → location dict with keys
    ``file_path``, ``start_line`` (optional), ``end_line`` (optional).
    Old blocks that predate GA-1.1 will have an empty dict here — never None.

    ``limits_hit`` (GA-3A observability) contains the guardrail flags that
    fired during analysis (e.g. ``max_total_attack_paths_hit: True``).
    Empty dict ``{}`` when no guardrail triggered.  Old blocks that predate
    this field will have an empty dict here — never None.

    ``finding_diagnostics`` (GA-3A observability) maps finding_id →
    ``FindingDiagnostics`` for every finding that was analyzed.  Allows
    downstream consumers to understand why a verdict was reached.  Old blocks
    will have an empty dict here — never None.

    ``analysis_complete`` (GA-3A observability) is True when ``limits_hit``
    is empty (no guardrail fired) and False when any guardrail truncated
    the analysis.  Old blocks that predate this field default to True —
    the conservative assumption that pre-fix scans were complete.
    """

    schema_version: str
    entrypoints: list[Entrypoint] = field(default_factory=list)
    attack_paths: list[AttackPath] = field(default_factory=list)
    finding_meta: dict[str, ReachabilityMeta] = field(default_factory=dict)
    stats: dict[str, Any] = field(default_factory=dict)
    node_locations: dict[str, dict[str, Any]] = field(default_factory=dict)
    limits_hit: dict[str, Any] = field(default_factory=dict)
    finding_diagnostics: dict[str, FindingDiagnostics] = field(default_factory=dict)
    analysis_complete: bool = True

    @property
    def is_empty(self) -> bool:
        """True when no attack paths were persisted (empty-scan case)."""
        return len(self.attack_paths) == 0 and len(self.finding_meta) == 0

    def paths_for_finding(self, finding_id: str) -> list[AttackPath]:
        """Return all attack paths that lead to ``finding_id``."""
        return [ap for ap in self.attack_paths if ap.finding_id == finding_id]

    def paths_from_entrypoint(self, entrypoint_id: str) -> list[AttackPath]:
        """Return all attack paths that originate from ``entrypoint_id``."""
        return [ap for ap in self.attack_paths if ap.entrypoint_id == entrypoint_id]

    def node_location_for(self, node_id: str) -> dict[str, Any] | None:
        """
        Return the persisted location dict for ``node_id``, or ``None``.

        Returns a dict with ``file_path`` and optionally ``start_line`` /
        ``end_line`` when the node had location metadata at scan time.

        Returns ``None`` when:
        - the node was not in any persisted attack path, or
        - the node's graph entry lacked a ``path`` property, or
        - this block predates GA-1.1 (``node_locations`` is empty).
        """
        return self.node_locations.get(node_id)


# ── Public API ────────────────────────────────────────────────────────────────

def is_supported_schema(metadata: dict[str, Any]) -> bool:
    """
    Return True when ``metadata`` contains an ``attack_paths`` block whose
    ``schema_version`` this loader supports.

    Safe to call on old ScanResult metadata (absent key → False, not error).
    """
    block = metadata.get("attack_paths")
    if not isinstance(block, dict):
        return False
    return block.get("schema_version") == ATTACK_PATHS_SCHEMA_VERSION


def load_attack_paths_block(
    metadata: dict[str, Any],
) -> AttackPathsBlock | None:
    """
    Deserialize the ``attack_paths.v1`` block from ``ScanResult.metadata``.

    Returns ``None`` when:
    - ``metadata["attack_paths"]`` is absent (old scan, pre-GA-1).
    - ``metadata["attack_paths"]`` is not a dict (corrupt or unexpected type).
    - ``schema_version`` is absent or not ``"attack_paths.v1"``.

    Callers must handle ``None`` — it indicates a scan that predates GA-1 or
    a scan where RiskStage was skipped (e.g., no source files found).

    This function never raises on missing or malformed block data; it returns
    ``None`` in all such cases to keep old-scan handling uniform.

    No recomputation occurs.  All deserialization uses the existing
    ``from_dict()`` methods on the model classes.

    Args:
        metadata:  ``ScanResult.metadata`` dict.

    Returns:
        Populated ``AttackPathsBlock``, or ``None`` if the block is absent /
        unsupported.
    """
    raw: Any = metadata.get("attack_paths")
    if not isinstance(raw, dict):
        return None
    if raw.get("schema_version") != ATTACK_PATHS_SCHEMA_VERSION:
        return None

    try:
        entrypoints = [
            Entrypoint.from_dict(e) for e in raw.get("entrypoints", [])
        ]
        attack_paths = [
            AttackPath.from_dict(ap) for ap in raw.get("attack_paths", [])
        ]
        finding_meta = {
            fid: ReachabilityMeta.from_finding_metadata(fid, _extract_meta_raw(m))
            for fid, m in raw.get("finding_meta", {}).items()
        }
        stats = dict(raw.get("stats", {}))
        # GA-1.1: node_locations is optional; absent in pre-GA-1.1 blocks → {}
        node_locations: dict[str, dict] = {
            nid: dict(loc)
            for nid, loc in raw.get("node_locations", {}).items()
            if isinstance(loc, dict)
        }
        # GA-3A observability: all three fields are optional and absent in
        # pre-fix blocks.  Safe defaults preserve backward compatibility:
        #   limits_hit          → {}    (no guardrail data available)
        #   finding_diagnostics → {}    (no diagnostic data available)
        #   analysis_complete   → True  (conservative: assume pre-fix scans complete)
        limits_hit: dict[str, Any] = dict(raw.get("limits_hit") or {})
        finding_diagnostics: dict[str, FindingDiagnostics] = {
            fid: FindingDiagnostics.from_dict(d)
            for fid, d in (raw.get("finding_diagnostics") or {}).items()
            if isinstance(d, dict)
        }
        analysis_complete: bool = bool(raw.get("analysis_complete", True))
    except (KeyError, ValueError, TypeError):
        return None

    return AttackPathsBlock(
        schema_version=ATTACK_PATHS_SCHEMA_VERSION,
        entrypoints=entrypoints,
        attack_paths=attack_paths,
        finding_meta=finding_meta,
        stats=stats,
        node_locations=node_locations,
        limits_hit=limits_hit,
        finding_diagnostics=finding_diagnostics,
        analysis_complete=analysis_complete,
    )


# ── Internal helpers ──────────────────────────────────────────────────────────

def _extract_meta_raw(meta_dict: dict[str, Any]) -> dict[str, Any]:
    """
    ``ReachabilityMeta.to_dict()`` includes a top-level ``finding_id`` key in
    addition to the ``to_finding_metadata()`` fields.  Strip ``finding_id``
    before passing to ``from_finding_metadata()`` to match its expected input.
    """
    return {k: v for k, v in meta_dict.items() if k != "finding_id"}
