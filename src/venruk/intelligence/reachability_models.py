"""
Reachability V2 data models.

Phase C1 — model-only introduction.  No traversal logic, no graph changes,
no severity mutation, no behavior changes to existing code.

These models represent the target data contract for Reachability V2.
They exist here so that:
  - Type annotations can reference them before the analyzer is implemented.
  - Tests can pin the contract independently of implementation.
  - The CLI and reporting layer can import stable types now.
  - The future ReachabilityAnalyzer has a clear interface to satisfy.

Relationship to existing code
------------------------------
- ``ReachabilityEngine`` (reachability.py) was the pre-V2 implementation.
  It was retired in P0.2 (ScanService) and P0.3 (attack-path CLI) and
  deleted in P0.4.  The canonical authority is ``ReachabilityAnalyzer``
  (reachability_analyzer.py) via RiskStage.
- ``Entrypoint``, ``AttackPath``, ``UnresolvedCall``, ``ReachabilityReport``
  are purely additive.  No existing module imports them yet.
- ``Finding.metadata["reachability"]`` is the integration point.
  ``ReachabilityMeta.to_finding_metadata()`` returns the dict that the future
  analyzer will write there.  Consumers check
  ``finding.metadata.get("reachability", {})``; if absent the key is missing,
  not None.

Deterministic ID rules (Phase C1 contract)
-------------------------------------------
These rules must not change once the analyzer is implemented; changing them
invalidates cached paths and breaks CLI reproducibility.

  Entrypoint.id:
    ``"entrypoint:<kind.value>:<sha256(node_id)[:8]>"``

  AttackPath.id:
    ``sha256("|".join([entrypoint_id] + path_node_ids + [finding_id]))[:16]``
    Path order is preserved (not sorted) to distinguish different paths through
    the same nodes.

  UnresolvedCall has no ID; it is a diagnostic record keyed by position.

Confidence model
----------------
Confidence is assessed at three levels: ``HIGH``, ``MEDIUM``, ``LOW``.

  HIGH   — direct AST evidence or explicit configuration
  MEDIUM — heuristic detection (framework convention, naming pattern)
  LOW    — fallback / no supporting evidence

Confidence degrades along a path:
  - Each ``UnresolvedCall`` near the path reduces confidence by one tier.
  - A path that starts from a ``LOW``-confidence entrypoint stays at LOW
    regardless of call clarity.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.intelligence.analysis_provenance import AnalysisEvidence


# ── Supporting enums ──────────────────────────────────────────────────────────

class EntrypointKind(str, Enum):
    """
    Characterises what kind of externally-reachable surface the entrypoint is.

    Used in the Entrypoint ID and in reporting to group attack paths by surface.
    """

    API = "api"
    """HTTP API route (e.g. FastAPI / Flask / Django endpoint)."""

    CLI = "cli"
    """Command-line entry point (e.g. Click command, argparse main)."""

    WEBHOOK = "webhook"
    """Inbound webhook handler."""

    JOB = "job"
    """Scheduled or background job (Celery task, cron function)."""

    MESSAGE_CONSUMER = "message_consumer"
    """Event/queue consumer (Kafka, RabbitMQ, SQS handler)."""

    UNKNOWN = "unknown"
    """Kind could not be determined; entrypoint is tentative."""


class EntrypointSource(str, Enum):
    """
    Records how the entrypoint was discovered.

    Source is used to derive initial confidence: AST and CONFIG are strongest;
    MANUAL is authoritative; FRAMEWORK and HEURISTIC are weaker.
    """

    AST = "ast"
    """Detected from Python AST (e.g. route decorator on a function node)."""

    FRAMEWORK = "framework"
    """Detected via framework-specific convention beyond a simple decorator."""

    CONFIG = "config"
    """Explicitly listed in the Venruk configuration file."""

    MANUAL = "manual"
    """Added programmatically by a CLI call or test fixture."""

    HEURISTIC = "heuristic"
    """Inferred by naming pattern, file location, or other indirect signal."""


class ReachabilityStatus(str, Enum):
    """
    Reachability verdict for a single finding.

    Stored in ``finding.metadata["reachability"]["status"]``.
    """

    REACHABLE = "reachable"
    """A complete path from at least one entrypoint to the finding exists."""

    UNREACHABLE = "unreachable"
    """
    No path was found AND the analysis had sufficient coverage to assert
    absence.  Do NOT mutate ``finding.severity`` based on this status.
    """

    UNKNOWN = "unknown"
    """
    Analysis could not determine reachability — typically because call
    resolution was incomplete near the finding.  Treat as REACHABLE
    for triage purposes.
    """


class ReachabilityConfidence(str, Enum):
    """
    Confidence in a reachability verdict or entrypoint classification.

    Distinct from ``ConfidenceLevel`` in core models; this covers only
    the reachability analysis domain.
    """

    HIGH = "HIGH"
    """
    Direct AST or CONFIG evidence.
    For paths: all call edges were resolved, no heuristics.
    """

    MEDIUM = "MEDIUM"
    """
    Heuristic evidence or one unresolved call near the path.
    """

    LOW = "LOW"
    """
    Indirect inference or multiple unresolved calls.
    Treat verdicts with LOW confidence as advisory only.
    """

    @classmethod
    def degrade(cls, current: ReachabilityConfidence) -> ReachabilityConfidence:
        """
        Return the next-lower confidence tier.

        ``HIGH → MEDIUM → LOW → LOW`` (floor is LOW).
        """
        if current == cls.HIGH:
            return cls.MEDIUM
        return cls.LOW


class UnresolvedCallReason(str, Enum):
    """
    Why a callee name could not be resolved to a graph node.

    Used in diagnostics and to decide how much to degrade path confidence.
    """

    MISSING_SYMBOL = "missing_symbol"
    """The callee name was not found in any known function/class node."""

    DYNAMIC_CALL = "dynamic_call"
    """The callee is constructed dynamically (``getattr``, dispatch table)."""

    EXTERNAL_DEPENDENCY = "external_dependency"
    """The callee is from a third-party library not in the graph."""

    AMBIGUOUS_MATCH = "ambiguous_match"
    """Multiple functions share the callee name; cannot determine which."""


# ── ID helpers ────────────────────────────────────────────────────────────────

def _sha256_prefix(text: str, length: int = 8) -> str:
    """Return the first ``length`` hex characters of SHA-256(text)."""
    return hashlib.sha256(text.encode()).hexdigest()[:length]


def _entrypoint_id(node_id: str, kind: EntrypointKind) -> str:
    """
    Compute a deterministic Entrypoint ID.

    Format: ``"entrypoint:<kind.value>:<sha256(node_id)[:8]>"``

    The node_id is hashed rather than embedded directly to keep the ID short
    and safe for use in CLI output, filenames, and cache keys even when the
    node_id contains slashes or colons.
    """
    return f"entrypoint:{kind.value}:{_sha256_prefix(node_id)}"


def _attack_path_id(
    entrypoint_id: str, path: list[str], finding_id: str
) -> str:
    """
    Compute a deterministic AttackPath ID.

    Format: ``sha256("<entrypoint_id>|<node0>|<node1>|...|<finding_id>")[:16]``

    Path order is preserved to distinguish forward/reverse traversals through
    the same nodes.  The separator ``|`` is chosen because it cannot appear in
    canonical node IDs (which use ``:`` as an internal separator).
    """
    content = "|".join([entrypoint_id] + path + [finding_id])
    return _sha256_prefix(content, 16)


# ── Models ────────────────────────────────────────────────────────────────────

@dataclass
class UnresolvedCall:
    """
    Diagnostic record for a callee that could not be resolved to a graph node.

    These are produced by the call-resolution step of Reachability V2 and
    aggregated in ``ReachabilityReport.unresolved_calls``.  They do NOT become
    graph nodes; they are advisory diagnostics only.

    ``confidence_impact`` is a float in ``[0.0, 1.0]`` indicating how much
    this unresolved call should degrade path confidence:
      0.0  — no impact (e.g. external library call, expected unknown)
      0.5  — one confidence tier degradation (HIGH → MEDIUM, MEDIUM → LOW)
      1.0  — full degradation (path confidence drops to LOW)
    """

    caller_node_id: str
    """Canonical graph node ID of the function making the call."""

    callee_name: str
    """Name of the callee that could not be resolved."""

    file_path: str
    """Canonical repo-relative POSIX path of the source file."""

    reason: UnresolvedCallReason
    """Why resolution failed."""

    line_number: int | None = None
    """Source line number of the call site, if available."""

    confidence_impact: float = 0.5
    """
    Degree to which this unresolved call degrades path confidence.
    Clipped to ``[0.0, 1.0]``.  Default 0.5 (one tier degradation).
    """

    suggested_next_step: str | None = None
    """Optional hint for the user, e.g. 'Add this library to the scan config'."""

    def __post_init__(self) -> None:
        self.confidence_impact = max(0.0, min(1.0, self.confidence_impact))

    def to_dict(self) -> dict[str, Any]:
        return {
            "caller_node_id": self.caller_node_id,
            "callee_name": self.callee_name,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "reason": self.reason.value,
            "confidence_impact": self.confidence_impact,
            "suggested_next_step": self.suggested_next_step,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UnresolvedCall:
        return cls(
            caller_node_id=data["caller_node_id"],
            callee_name=data["callee_name"],
            file_path=data["file_path"],
            reason=UnresolvedCallReason(data["reason"]),
            line_number=data.get("line_number"),
            confidence_impact=data.get("confidence_impact", 0.5),
            suggested_next_step=data.get("suggested_next_step"),
        )


@dataclass
class EdgeDescriptor:
    """
    Lightweight description of a single graph edge in an AttackPath.

    Used for serialization and CLI rendering without requiring the full
    networkx graph to be present.
    """

    source_id: str
    """Canonical node ID of the edge source."""

    target_id: str
    """Canonical node ID of the edge target."""

    edge_type: str
    """Edge type string, e.g. ``"CALLS"``, ``"CONTAINS"``."""

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "edge_type": self.edge_type,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EdgeDescriptor:
        return cls(
            source_id=data["source_id"],
            target_id=data["target_id"],
            edge_type=data["edge_type"],
        )


@dataclass
class Entrypoint:
    """
    A graph node that can initiate externally-controlled execution.

    Entrypoints are the starting points for reachability traversal.  Each
    ``Entrypoint`` maps to a single canonical graph node ID (typically an
    ``API``, ``FUNCTION``, or ``FILE`` node produced by GraphStage).

    The ``id`` field is deterministic — given the same ``node_id`` and
    ``kind``, the same ``id`` is always produced.  This ensures that an
    entrypoint detected in one scan can be compared to one detected in the
    next without a stable database.

    Phase C1: model only.  The future ``EntrypointDetector`` will construct
    these from the KnowledgeGraph's API nodes and from configured lists.
    """

    node_id: str
    """Canonical graph node ID (e.g. ``"func:src/api/routes.py:get_users"``)."""

    kind: EntrypointKind
    """Surface type of this entrypoint."""

    source: EntrypointSource
    """How this entrypoint was discovered."""

    confidence: ReachabilityConfidence
    """Initial confidence in this entrypoint classification."""

    evidence: str
    """
    Human-readable description of what identified this as an entrypoint.
    Examples: ``"@app.get('/users')"`` , ``"cli command: venruk scan"``
    """

    id: str = field(init=False)
    """
    Deterministic ID computed from ``node_id`` and ``kind``.
    Format: ``"entrypoint:<kind.value>:<sha256(node_id)[:8]>"``.
    """

    aliases: list[str] = field(default_factory=list)
    """
    Optional alternate IDs by which this entrypoint can be referenced.
    Populated with legacy IDs when the underlying graph node ID changes
    (e.g. after canonical ID migration).
    """

    def __post_init__(self) -> None:
        self.id = _entrypoint_id(self.node_id, self.kind)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "node_id": self.node_id,
            "kind": self.kind.value,
            "source": self.source.value,
            "confidence": self.confidence.value,
            "evidence": self.evidence,
            "aliases": list(self.aliases),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Entrypoint:
        ep = cls(
            node_id=data["node_id"],
            kind=EntrypointKind(data["kind"]),
            source=EntrypointSource(data["source"]),
            confidence=ReachabilityConfidence(data["confidence"]),
            evidence=data["evidence"],
            aliases=list(data.get("aliases") or []),
        )
        return ep


@dataclass
class AttackPath:
    """
    A complete, traced execution path from an entrypoint to a finding.

    ``AttackPath`` is a stable record that can be serialized, cached, and
    compared across scans.  Its ``id`` is deterministic: the same path
    through the same nodes produces the same ID regardless of when the
    scan ran.

    ``path`` contains ordered canonical node IDs from entrypoint to finding.
    ``edges`` mirrors ``path`` as a sequence of ``(source, target, edge_type)``
    descriptors for consumers that need edge metadata without re-querying the
    graph.

    Severity is never stored here.  The AttackPath describes HOW a finding
    is reachable; severity is a property of the finding itself.

    Phase C1: model only.  The future ``AttackPathBuilder`` will construct
    these from graph traversal output.
    """

    finding_id: str
    """ID of the finding this path leads to."""

    entrypoint_id: str
    """ID of the ``Entrypoint`` this path starts from."""

    path: list[str]
    """
    Ordered canonical node IDs, starting with the entrypoint node and ending
    with the finding node.  Must have at least two elements.
    """

    edges: list[EdgeDescriptor]
    """Edge descriptors for each step in ``path``.  Length equals len(path)-1."""

    confidence: ReachabilityConfidence
    """Aggregate confidence for this path."""

    explain: str
    """
    Short, human-readable explanation of why this path is valid.
    Example: ``"API route GET /users → calls get_user_data → contains SQLI-001"``
    """

    id: str = field(init=False)
    """
    Deterministic ID computed from entrypoint_id, path, and finding_id.
    Format: sha256 of ``"<entrypoint_id>|<n0>|<n1>|...|<finding_id>")[:16]``.
    """

    unresolved_calls_near_path: list[UnresolvedCall] = field(default_factory=list)
    """
    Unresolved calls found in functions adjacent to this path.
    Populated for diagnostic purposes; does not invalidate the path.
    """

    created_by: str = "reachability.v2"
    """Analysis component that created this path.  Used for provenance."""

    # ── C5.1: optional analysis provenance ───────────────────────────────────
    evidence: "AnalysisEvidence | None" = field(default=None)
    """
    Optional ``AnalysisEvidence`` set produced during path construction.

    Phase C5.1: additive / optional.  When ``None``, the path behaves
    exactly as in pre-C5.1 code.  Consumers that understand provenance
    may attach evidence references (graph nodes, call sites, entrypoints)
    that explain how the path was built.

    Serialised as ``"evidence": { … }`` in ``to_dict()`` only when present;
    absent from the dict when ``None`` so older consumers are unaffected.
    """

    def __post_init__(self) -> None:
        self.id = _attack_path_id(self.entrypoint_id, self.path, self.finding_id)

    @property
    def length(self) -> int:
        """Number of nodes in the path (including entrypoint and finding)."""
        return len(self.path)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": self.id,
            "finding_id": self.finding_id,
            "entrypoint_id": self.entrypoint_id,
            "path": list(self.path),
            "edges": [e.to_dict() for e in self.edges],
            "confidence": self.confidence.value,
            "length": self.length,
            "explain": self.explain,
            "unresolved_calls_near_path": [
                u.to_dict() for u in self.unresolved_calls_near_path
            ],
            "created_by": self.created_by,
        }
        # C5.1: only emit evidence when present (backward-compatible omission)
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AttackPath:
        # C5.1: restore evidence only when the key is present in the dict
        evidence: "AnalysisEvidence | None" = None
        if "evidence" in data and data["evidence"] is not None:
            from venruk.intelligence.analysis_provenance import AnalysisEvidence
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            finding_id=data["finding_id"],
            entrypoint_id=data["entrypoint_id"],
            path=list(data["path"]),
            edges=[EdgeDescriptor.from_dict(e) for e in data.get("edges", [])],
            confidence=ReachabilityConfidence(data["confidence"]),
            explain=data["explain"],
            unresolved_calls_near_path=[
                UnresolvedCall.from_dict(u)
                for u in data.get("unresolved_calls_near_path", [])
            ],
            created_by=data.get("created_by", "reachability.v2"),
            evidence=evidence,
        )


@dataclass
class ReachabilityMeta:
    """
    Reachability analysis result for a single finding.

    This is the dict that gets written into ``finding.metadata["reachability"]``
    by the future ``ReachabilityAnalyzer``.  It is kept as a model rather than
    a raw dict so consumers can validate and type it.

    Integration with Finding:

        analyzer writes:
            finding.metadata["reachability"] = meta.to_finding_metadata()

        consumers read:
            raw = finding.metadata.get("reachability", {})
            if raw:
                meta = ReachabilityMeta.from_finding_metadata(raw)

    The finding's ``severity`` is NEVER modified by reachability analysis.
    """

    finding_id: str
    """ID of the finding this metadata describes."""

    status: ReachabilityStatus
    """Reachability verdict."""

    confidence: ReachabilityConfidence
    """Confidence in the verdict."""

    entrypoint_ids: list[str] = field(default_factory=list)
    """IDs of all entrypoints from which the finding is reachable."""

    attack_path_ids: list[str] = field(default_factory=list)
    """IDs of all AttackPaths that lead to this finding."""

    unresolved_call_count: int = 0
    """
    Number of unresolved calls encountered during analysis of this finding's
    neighborhood.  High counts reduce confidence in UNREACHABLE verdicts.
    """

    analysis_version: str = "reachability.v2"
    """Version of the reachability analysis that produced this metadata."""

    def to_finding_metadata(self) -> dict[str, Any]:
        """
        Return the dict to be stored in ``finding.metadata["reachability"]``.
        """
        return {
            "status": self.status.value,
            "confidence": self.confidence.value,
            "entrypoint_ids": list(self.entrypoint_ids),
            "attack_path_ids": list(self.attack_path_ids),
            "unresolved_call_count": self.unresolved_call_count,
            "analysis_version": self.analysis_version,
        }

    @classmethod
    def from_finding_metadata(cls, finding_id: str, raw: dict[str, Any]) -> ReachabilityMeta:
        """Reconstruct from ``finding.metadata["reachability"]``."""
        return cls(
            finding_id=finding_id,
            status=ReachabilityStatus(raw["status"]),
            confidence=ReachabilityConfidence(raw["confidence"]),
            entrypoint_ids=list(raw.get("entrypoint_ids") or []),
            attack_path_ids=list(raw.get("attack_path_ids") or []),
            unresolved_call_count=int(raw.get("unresolved_call_count", 0)),
            analysis_version=raw.get("analysis_version", "reachability.v2"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            **self.to_finding_metadata(),
        }


@dataclass
class FindingDiagnostics:
    """
    Audit record that supports a single finding's reachability verdict.

    Populated by ``ReachabilityAnalyzer._analyze_internal()`` and stored in
    ``ReachabilityReport.finding_diagnostics``.  Contains every observable
    that the analyzer used to reach its verdict, enabling downstream tools
    (audit logs, triage UIs, C4 AttackPathBuilder) to explain and verify
    decisions without re-running the analysis.

    All fields are optional / default-zero so that partial analysis still
    produces valid records.
    """

    finding_id: str
    """ID of the finding this record describes."""

    entrypoints_checked: int = 0
    """Number of non-ghost entrypoints whose BFS cache was consulted."""

    nodes_visited: int = 0
    """Total number of callable nodes reached across all entrypoint BFS runs."""

    hard_gaps_in_scope: int = 0
    """
    Gap nodes (UNRESOLVED or DYNAMIC call sites) that were actually visited
    during BFS.  Non-zero means the analysis could not assert UNREACHABLE.
    """

    soft_gaps_in_scope: int = 0
    """
    Soft-gap nodes (AMBIGUOUS call sites) that were visited.  Non-zero
    degrades UNREACHABLE confidence from HIGH to MEDIUM.
    """

    depth_limit_hit: bool = False
    """
    True if any entrypoint's BFS terminated early due to the depth limit.
    When True, UNREACHABLE verdicts become UNKNOWN (absence not proven).
    """

    ghost_entrypoints_skipped: int = 0
    """
    Number of entrypoints whose node_id was absent from the graph.
    These were silently dropped; their absence does NOT contribute to
    UNREACHABLE evidence.
    """

    target_callables_found: int = 0
    """How many callable nodes in the graph contain the finding location."""

    ambiguous_aliases_in_resolution: int = 0
    """
    Number of RESOLVED call sites whose callee canonical alias was claimed
    by multiple graph nodes (alias collision).  Those sites were downgraded
    to AMBIGUOUS-style edges during traversal.
    """

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "entrypoints_checked": self.entrypoints_checked,
            "nodes_visited": self.nodes_visited,
            "hard_gaps_in_scope": self.hard_gaps_in_scope,
            "soft_gaps_in_scope": self.soft_gaps_in_scope,
            "depth_limit_hit": self.depth_limit_hit,
            "ghost_entrypoints_skipped": self.ghost_entrypoints_skipped,
            "target_callables_found": self.target_callables_found,
            "ambiguous_aliases_in_resolution": self.ambiguous_aliases_in_resolution,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FindingDiagnostics":
        return cls(
            finding_id=data["finding_id"],
            entrypoints_checked=int(data.get("entrypoints_checked", 0)),
            nodes_visited=int(data.get("nodes_visited", 0)),
            hard_gaps_in_scope=int(data.get("hard_gaps_in_scope", 0)),
            soft_gaps_in_scope=int(data.get("soft_gaps_in_scope", 0)),
            depth_limit_hit=bool(data.get("depth_limit_hit", False)),
            ghost_entrypoints_skipped=int(data.get("ghost_entrypoints_skipped", 0)),
            target_callables_found=int(data.get("target_callables_found", 0)),
            ambiguous_aliases_in_resolution=int(
                data.get("ambiguous_aliases_in_resolution", 0)
            ),
        )


@dataclass
class ReachabilityReport:
    """
    Aggregated output of a full Reachability V2 analysis run.

    Produced by the future ``ReachabilityAnalyzer`` and consumed by:
    - ``ReportingStage`` (rendering to console/JSON)
    - CLI commands (``attack-path``, ``copilot``)
    - PipelineContext (stored in ``context.reachability_report``)

    Phase C1: model only.  Instantiation and population are the
    responsibility of the future ``ReachabilityAnalyzer``.

    C3.1 additions (backward compatible — all new fields default to empty):
      ``finding_diagnostics``     — per-finding audit records.
      ``ghost_entrypoint_ids``    — entrypoint node IDs absent from the graph.
      ``ambiguous_alias_ids``     — canonical aliases claimed by 2+ nodes.
    """

    analysis_version: str = "reachability.v2"

    entrypoints: list[Entrypoint] = field(default_factory=list)
    """All entrypoints detected or configured for this analysis."""

    attack_paths: list[AttackPath] = field(default_factory=list)
    """All attack paths found across all findings and entrypoints."""

    unresolved_calls: list[UnresolvedCall] = field(default_factory=list)
    """All unresolved calls encountered during analysis (global diagnostic)."""

    finding_meta: dict[str, ReachabilityMeta] = field(default_factory=dict)
    """Reachability verdict per finding, keyed by finding_id."""

    # ── C3.1 audit fields ────────────────────────────────────────────────────

    finding_diagnostics: dict[str, "FindingDiagnostics"] = field(default_factory=dict)
    """
    Per-finding audit records.  Keyed by finding_id.  Parallel to
    ``finding_meta`` but contains the observables used to reach each verdict
    rather than the verdict itself.
    """

    ghost_entrypoint_ids: list[str] = field(default_factory=list)
    """
    Node IDs of entrypoints that were skipped because the node was absent
    from the graph at analysis time.  Listed for diagnostic purposes;
    absent nodes do NOT contribute evidence for UNREACHABLE verdicts.
    """

    ambiguous_alias_ids: list[str] = field(default_factory=list)
    """
    Canonical alias strings that were claimed by two or more graph nodes.
    RESOLVED call sites targeting these aliases were downgraded to
    AMBIGUOUS-style traversal edges during analysis.
    """

    # ── C5.1: optional analysis provenance ───────────────────────────────────
    analysis_evidence: "AnalysisEvidence | None" = field(default=None)
    """
    Optional ``AnalysisEvidence`` set describing the artefacts consulted
    during this analysis run (entrypoints used, graph nodes visited,
    call sites resolved, etc.).

    Phase C5.1: additive / optional.  Omitted from ``to_dict()`` output when
    ``None`` so consumers that only know the pre-C5.1 schema are unaffected.

    Consumers that understand provenance can inspect ``analysis_evidence`` to
    audit or explain the reachability results without re-running analysis.
    """

    # ── GA-3A: guardrail observability ────────────────────────────────────────
    limits_hit: dict[str, Any] = field(default_factory=dict)
    """
    GA-3A guardrail observability.  Populated ONLY when at least one safety
    limit was reached during analysis.  Empty dict when no limits were hit,
    so consumers can gate on ``if report.limits_hit:``.

    Keys (all optional — only present when the corresponding limit was hit):
      ``max_total_attack_paths_hit``  bool   — total path cap was reached.
      ``max_paths_per_finding_hit``   bool   — per-finding cap was reached.
      ``max_entrypoints_bfs_hit``     bool   — entrypoint BFS cap was applied.
      ``entrypoints_skipped``         int    — number of entrypoints that were
                                               dropped before BFS (≥ 0).
    """

    # ── Filtered views ────────────────────────────────────────────────────────

    def reachable_finding_ids(self) -> list[str]:
        """Return sorted IDs of findings with ``REACHABLE`` status."""
        return sorted(
            fid for fid, m in self.finding_meta.items()
            if m.status == ReachabilityStatus.REACHABLE
        )

    def unreachable_finding_ids(self) -> list[str]:
        """Return sorted IDs of findings with ``UNREACHABLE`` status."""
        return sorted(
            fid for fid, m in self.finding_meta.items()
            if m.status == ReachabilityStatus.UNREACHABLE
        )

    def unknown_finding_ids(self) -> list[str]:
        """Return sorted IDs of findings with ``UNKNOWN`` status."""
        return sorted(
            fid for fid, m in self.finding_meta.items()
            if m.status == ReachabilityStatus.UNKNOWN
        )

    def paths_for_finding(self, finding_id: str) -> list[AttackPath]:
        """Return all AttackPaths that lead to ``finding_id``."""
        return [p for p in self.attack_paths if p.finding_id == finding_id]

    def paths_from_entrypoint(self, entrypoint_id: str) -> list[AttackPath]:
        """Return all AttackPaths that start from ``entrypoint_id``."""
        return [p for p in self.attack_paths if p.entrypoint_id == entrypoint_id]

    # ── Aggregated stats ──────────────────────────────────────────────────────

    @property
    def stats(self) -> dict[str, int]:
        """Summary counts for logging and report headers."""
        return {
            "entrypoints": len(self.entrypoints),
            "attack_paths": len(self.attack_paths),
            "unresolved_calls": len(self.unresolved_calls),
            "findings_analyzed": len(self.finding_meta),
            "findings_reachable": len(self.reachable_finding_ids()),
            "findings_unreachable": len(self.unreachable_finding_ids()),
            "findings_unknown": len(self.unknown_finding_ids()),
        }

    # ── Serialization ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "analysis_version": self.analysis_version,
            "stats": self.stats,
            "entrypoints": [e.to_dict() for e in self.entrypoints],
            "attack_paths": [p.to_dict() for p in self.attack_paths],
            "unresolved_calls": [u.to_dict() for u in self.unresolved_calls],
            "finding_meta": {
                fid: m.to_dict() for fid, m in self.finding_meta.items()
            },
            # C3.1 audit fields — consumers that only know v1 schema
            # will encounter these as unknown keys and should ignore them.
            "finding_diagnostics": {
                fid: diag.to_dict() for fid, diag in self.finding_diagnostics.items()
            },
            "ghost_entrypoint_ids": list(self.ghost_entrypoint_ids),
            "ambiguous_alias_ids": list(self.ambiguous_alias_ids),
        }
        # C5.1: only emit analysis_evidence when present
        if self.analysis_evidence is not None:
            d["analysis_evidence"] = self.analysis_evidence.to_dict()
        # GA-3A: only emit limits_hit when non-empty (no limits hit is the normal case)
        if self.limits_hit:
            d["limits_hit"] = dict(self.limits_hit)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReachabilityReport":
        # C5.1: restore analysis_evidence only when the key is present
        analysis_evidence: "AnalysisEvidence | None" = None
        if "analysis_evidence" in data and data["analysis_evidence"] is not None:
            from venruk.intelligence.analysis_provenance import AnalysisEvidence
            analysis_evidence = AnalysisEvidence.from_dict(data["analysis_evidence"])
        return cls(
            analysis_version=data.get("analysis_version", "reachability.v2"),
            entrypoints=[
                Entrypoint.from_dict(e) for e in data.get("entrypoints", [])
            ],
            attack_paths=[
                AttackPath.from_dict(p) for p in data.get("attack_paths", [])
            ],
            unresolved_calls=[
                UnresolvedCall.from_dict(u) for u in data.get("unresolved_calls", [])
            ],
            finding_meta={
                fid: ReachabilityMeta.from_finding_metadata(fid, m)
                for fid, m in data.get("finding_meta", {}).items()
            },
            finding_diagnostics={
                fid: FindingDiagnostics.from_dict(d)
                for fid, d in data.get("finding_diagnostics", {}).items()
            },
            ghost_entrypoint_ids=list(data.get("ghost_entrypoint_ids", [])),
            ambiguous_alias_ids=list(data.get("ambiguous_alias_ids", [])),
            analysis_evidence=analysis_evidence,
            limits_hit=dict(data.get("limits_hit") or {}),
        )

    def is_empty(self) -> bool:
        """``True`` if no analysis has been run yet (no finding_meta)."""
        return not self.finding_meta
