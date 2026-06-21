"""
ReachabilityAnalyzer — Phase C3.

Goal
----
Determine whether a ``Finding`` is ``REACHABLE``, ``UNKNOWN``, or
``UNREACHABLE`` by BFS from ``EntrypointDetector``-produced entrypoints
through resolved ``CallSite`` call chains.

Design principles
-----------------
- **Read-only.** Graph, call-site report, and findings are never mutated.
- **Severity is NEVER modified.**  ``Finding.severity`` is not touched.
- **No new graph nodes or edges.**  Analysis is a pure read.
- **No AttackPathBuilder.**  One representative ``AttackPath`` is produced
  per reachable finding (sufficient for ``ReachabilityMeta.attack_path_ids``);
  full multi-path enumeration is the responsibility of the future
  ``AttackPathBuilder``.
- **No CLI or RiskStage changes.**  This module is consumed only by
  ``PipelineContext`` (future wiring) and tests.

Traversal strategy
------------------
Four internal indices are built lazily on the first ``analyze()`` call:

``_canonical_index``
    Maps canonical alias IDs (``callable:python:...``) to primary graph
    node IDs (``func:<path>:<name>``).  Used to normalise
    ``caller_callable_id`` and ``resolved_callee_id`` from ``CallSiteReport``
    (which are canonical after C2.8.1) back to graph node IDs.

``_call_graph_index``
    Maps ``node_id → list[_CallEdge]``.  Built from three sources in order
    of priority:

      1. RESOLVED ``CallSite`` records  → confidence 1.0, not uncertain.
      2. AMBIGUOUS ``CallSite`` records → confidence 0.5, uncertain=True.
      3. Legacy ``CALLS`` edges         → confidence 0.7, used only for
         callable nodes that have *no* ``CallSite`` data at all.

    DYNAMIC and UNRESOLVED call sites produce no outgoing edge but mark
    the caller as a "gap node".

``_gap_set``
    Set of node IDs whose call sites include at least one UNRESOLVED or
    DYNAMIC entry.  Used to decide UNKNOWN vs UNREACHABLE when the target
    is not found.

``_reachability_cache``
    ``entrypoint_node_id → {reached_node_id: _PathInfo}``.
    Built by running BFS from each entrypoint once; thereafter any
    ``analyze()`` call is a cache lookup — O(targets).

Verdict rules
-------------
REACHABLE
    Target callable reached from any entrypoint's BFS tree.

UNREACHABLE
    Target not reached **AND** no gap node was visited during BFS from any
    entrypoint (the explored call graph has full resolution — no hidden
    paths possible).

UNKNOWN
    Target not reached **BUT** at least one gap node was visited (call
    graph has unresolvable holes — absence of a path is not proof of
    UNREACHABLE).  Also returned when:
    - No entrypoints detected (no surface to trace from).
    - Finding cannot be located inside any tracked callable.

Confidence
----------
Starts at the entrypoint's ``ReachabilityConfidence`` (normally HIGH).
Degrades by one tier for each AMBIGUOUS or DYNAMIC hop traversed.
UNREACHABLE verdicts are HIGH when zero gaps were visited, MEDIUM when
some gaps exist in explored nodes but no gaps in the entrypoint set itself.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from codecto.intelligence.callsite import CallResolutionState, CallSiteReport
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    Entrypoint,
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
    UnresolvedCall,
    UnresolvedCallReason,
)
from codecto.utils.logger import get_logger

if TYPE_CHECKING:
    from codecto.core.models import Finding

logger = get_logger(__name__)

# ── Confidence ordering (for comparison) ─────────────────────────────────────

_CONF_RANK: dict[ReachabilityConfidence, int] = {
    ReachabilityConfidence.HIGH: 3,
    ReachabilityConfidence.MEDIUM: 2,
    ReachabilityConfidence.LOW: 1,
}


def _higher(
    a: ReachabilityConfidence, b: ReachabilityConfidence
) -> ReachabilityConfidence:
    """Return whichever confidence is higher."""
    return a if _CONF_RANK[a] >= _CONF_RANK[b] else b


# ── Internal types ────────────────────────────────────────────────────────────

@dataclass
class _CallEdge:
    """
    A directed call edge in the internal call graph.

    ``target``     — primary graph node ID (``func:<path>:<name>``) of the callee.
    ``confidence`` — edge-level confidence: 1.0 (RESOLVED), 0.5 (AMBIGUOUS),
                     0.7 (legacy CALLS fallback).
    ``uncertain``  — True when following this edge introduces uncertainty
                     (AMBIGUOUS candidates; DYNAMIC is handled via gap set).
    ``source``     — diagnostic tag: ``"resolved"``, ``"ambiguous"``,
                     or ``"legacy"``.
    """

    target: str
    confidence: float
    uncertain: bool
    source: str


@dataclass
class _PathInfo:
    """
    BFS-computed path from an entrypoint to a target callable.

    ``path``              — ordered node IDs, inclusive of start and target.
    ``confidence``        — aggregate confidence for this path.
    ``entrypoint_id``     — ``Entrypoint.id`` of the originating entrypoint.
    ``uncertain_hops``    — number of AMBIGUOUS or DYNAMIC hops on the path.
    """

    path: list[str]
    confidence: ReachabilityConfidence
    entrypoint_id: str
    uncertain_hops: int


# ── ReachabilityAnalyzer ──────────────────────────────────────────────────────

class ReachabilityAnalyzer:
    """
    Determines reachability of findings from entrypoints.

    Usage::

        detector = EntrypointDetector()
        entrypoints = detector.detect(graph)
        analyzer = ReachabilityAnalyzer(graph, builder.call_site_report, entrypoints)
        report = analyzer.analyze_all(scan_result.findings)

    All indices are built lazily on the first call to ``analyze()`` or
    ``analyze_all()``.  Subsequent calls reuse cached BFS results.

    Args:
        graph:            Fully-built ``KnowledgeGraph``.
        call_site_report: ``CallSiteReport`` from ``PythonGraphBuilder.build()``.
        entrypoints:      ``Entrypoint`` list from ``EntrypointDetector.detect()``.
        max_depth:        BFS depth limit (default 20).  Prevents runaway
                          traversal on recursive or circular call graphs.
    """

    def __init__(
        self,
        graph: KnowledgeGraph,
        call_site_report: CallSiteReport,
        entrypoints: list[Entrypoint],
        max_depth: int = 20,
    ) -> None:
        self._graph = graph
        self._csr = call_site_report
        self._entrypoints = list(entrypoints)
        self._max_depth = max_depth

        # Lazy indices — populated on first _ensure_ready() call
        self._canonical_index: dict[str, str] | None = None
        self._call_graph_index: dict[str, list[_CallEdge]] | None = None
        self._gap_set: set[str] | None = None
        self._reachability_cache: dict[str, dict[str, _PathInfo]] | None = None

    # ── Public API ────────────────────────────────────────────────────────────

    def analyze(self, finding: Finding) -> ReachabilityMeta:
        """
        Determine reachability of a single finding.

        The finding's ``severity`` is NEVER modified.

        Args:
            finding: A ``Finding`` from a scanner run.

        Returns:
            A ``ReachabilityMeta`` with ``status``, ``confidence``,
            ``entrypoint_ids``, ``attack_path_ids``, and
            ``unresolved_call_count``.  Does NOT write to
            ``finding.metadata``; callers may do so via
            ``finding.metadata["reachability"] = meta.to_finding_metadata()``.
        """
        meta, _ = self._analyze_internal(finding)
        return meta

    def analyze_all(self, findings: list[Finding]) -> ReachabilityReport:
        """
        Analyze reachability for all findings and produce a ``ReachabilityReport``.

        Builds all indices once, then runs O(1) cache lookups per finding.

        Args:
            findings: All ``Finding`` objects to analyze.

        Returns:
            A fully-populated ``ReachabilityReport``.
        """
        self._ensure_ready()
        report = ReachabilityReport(entrypoints=list(self._entrypoints))
        attack_path_store: dict[str, AttackPath] = {}

        for finding in findings:
            meta, attack_paths = self._analyze_internal(finding)
            report.finding_meta[finding.id] = meta
            for ap in attack_paths:
                attack_path_store[ap.id] = ap

        report.attack_paths = list(attack_path_store.values())

        # Collect UnresolvedCall diagnostics for visited nodes
        all_visited = self._all_visited_nodes()
        seen_diag: set[str] = set()
        for cs in self._csr.call_sites:
            res = self._csr.resolutions.get(cs.id)
            state = res.state if res else CallResolutionState.UNRESOLVED
            if state not in (
                CallResolutionState.UNRESOLVED,
                CallResolutionState.DYNAMIC,
            ):
                continue
            caller = self._resolve_node_id(cs.caller_callable_id)
            if not caller or caller not in all_visited:
                continue
            dedup_key = f"{caller}:{cs.callee_name}:{cs.start_line}"
            if dedup_key in seen_diag:
                continue
            seen_diag.add(dedup_key)
            report.unresolved_calls.append(
                self._build_unresolved_call(cs, state)
            )

        return report

    # ── Index construction ────────────────────────────────────────────────────

    def _ensure_ready(self) -> None:
        """Build all lazy indices if not already built."""
        if self._canonical_index is not None:
            return
        logger.debug("ReachabilityAnalyzer: building indices…")
        self._canonical_index = self._build_canonical_index()
        self._call_graph_index = self._build_call_graph_index()
        self._gap_set = self._build_gap_set()
        self._reachability_cache = self._build_reachability_cache()
        logger.debug(
            "ReachabilityAnalyzer: %d entrypoints, %d callable nodes in call graph, "
            "%d gap nodes",
            len(self._entrypoints),
            len(self._call_graph_index),
            len(self._gap_set),
        )

    def _build_canonical_index(self) -> dict[str, str]:
        """
        Map every canonical alias (``callable:python:...``) to the graph's
        primary node ID (``func:<path>:<name>``).

        This allows ``caller_callable_id`` and ``resolved_callee_id`` values
        from ``CallSiteReport`` (which use canonical form after C2.8.1) to be
        resolved to graph node IDs for BFS traversal.
        """
        index: dict[str, str] = {}
        for node_id, data in self._graph.graph.nodes(data=True):
            for alias in data.get("aliases", []):
                index[alias] = node_id
        return index

    def _build_call_graph_index(self) -> dict[str, list[_CallEdge]]:
        """
        Build ``node_id → list[_CallEdge]`` from ``CallSiteReport`` + legacy edges.

        Priority:
          1. RESOLVED call sites   → confidence 1.0, not uncertain.
          2. AMBIGUOUS call sites  → confidence 0.5, uncertain=True per candidate.
          3. Legacy CALLS edges    → confidence 0.7, fallback for callables
                                     that have no CallSite data at all.

        DYNAMIC and UNRESOLVED sites contribute to the gap set but produce
        no outgoing edges.

        Deduplication: the same (caller, callee) pair is added at most once
        from CallSite data; legacy edges skip pairs already covered.
        """
        index: dict[str, list[_CallEdge]] = {}
        covered_pairs: set[tuple[str, str]] = set()
        callers_with_callsite_data: set[str] = set()

        for cs in self._csr.call_sites:
            res = self._csr.resolutions.get(cs.id)
            caller = self._resolve_node_id(cs.caller_callable_id)
            if caller is None:
                continue

            callers_with_callsite_data.add(caller)
            # Ensure caller has an entry even when it has only gap call sites
            if caller not in index:
                index[caller] = []

            if res is None or res.state == CallResolutionState.UNRESOLVED:
                continue  # Gap — no followable edge

            if res.state == CallResolutionState.DYNAMIC:
                continue  # Dynamic gap — no followable edge

            if res.state == CallResolutionState.RESOLVED:
                callee = self._resolve_node_id(res.resolved_callee_id)
                if callee and (caller, callee) not in covered_pairs:
                    index[caller].append(
                        _CallEdge(callee, 1.0, False, "resolved")
                    )
                    covered_pairs.add((caller, callee))

            elif res.state == CallResolutionState.AMBIGUOUS:
                for cid in res.candidate_callee_ids:
                    callee = self._resolve_node_id(cid)
                    if callee and (caller, callee) not in covered_pairs:
                        index[caller].append(
                            _CallEdge(callee, 0.5, True, "ambiguous")
                        )
                        covered_pairs.add((caller, callee))

        # Legacy CALLS edges: only for callables with NO CallSite data
        for src, dst, edata in self._graph.graph.edges(data=True):
            if edata.get("type") != EdgeType.CALLS:
                continue
            if src in callers_with_callsite_data:
                continue  # Has CallSite data — legacy edges not needed
            if (src, dst) not in covered_pairs:
                index.setdefault(src, []).append(
                    _CallEdge(dst, 0.7, False, "legacy")
                )
                covered_pairs.add((src, dst))

        return index

    def _build_gap_set(self) -> set[str]:
        """
        Build the set of node IDs that have at least one DYNAMIC or UNRESOLVED
        call site (i.e. the call graph has holes at this node).

        These nodes are "gap nodes": traversal through them may miss paths.
        If any gap node is visited during BFS and the target is not found,
        the verdict must be UNKNOWN rather than UNREACHABLE.
        """
        gaps: set[str] = set()
        for cs in self._csr.call_sites:
            res = self._csr.resolutions.get(cs.id)
            state = res.state if res else CallResolutionState.UNRESOLVED
            if state in (
                CallResolutionState.UNRESOLVED,
                CallResolutionState.DYNAMIC,
            ):
                caller = self._resolve_node_id(cs.caller_callable_id)
                if caller:
                    gaps.add(caller)
        return gaps

    def _build_reachability_cache(
        self,
    ) -> dict[str, dict[str, _PathInfo]]:
        """
        Run BFS from every entrypoint once and cache all reachable nodes.

        Returns ``{entrypoint_node_id: {reached_node_id: _PathInfo}}``.
        Subsequent ``analyze()`` calls are O(|target_callables|) lookups.
        """
        cache: dict[str, dict[str, _PathInfo]] = {}
        for ep in self._entrypoints:
            cache[ep.node_id] = self._bfs_from(ep)
        return cache

    def _bfs_from(self, ep: Entrypoint) -> dict[str, _PathInfo]:
        """
        BFS from ``ep.node_id``.

        Returns ``{node_id: _PathInfo}`` for every callable reachable from
        the entrypoint within ``max_depth`` hops.  The entrypoint itself is
        included as depth-0 (a finding located inside the entrypoint callable
        is immediately REACHABLE).

        Confidence starts at the entrypoint's confidence level.  Each
        AMBIGUOUS edge degrades it by one tier.

        A visited-set guards against cycles.  When a node is reached via
        multiple paths, the highest-confidence path is retained.
        """
        assert self._call_graph_index is not None

        start_conf = ep.confidence
        reached: dict[str, _PathInfo] = {}

        # State: (node_id, path, confidence, uncertain_hops, depth)
        Item = tuple[str, list[str], ReachabilityConfidence, int, int]
        queue: deque[Item] = deque()
        queue.append((ep.node_id, [ep.node_id], start_conf, 0, 0))
        # best_depth[node] = shortest hop count found so far (for pruning)
        best_depth: dict[str, int] = {}

        while queue:
            node_id, path, conf, uncertain_hops, depth = queue.popleft()

            if depth > self._max_depth:
                continue

            # Keep only if this is the first visit or a higher-confidence path
            prev_depth = best_depth.get(node_id, self._max_depth + 1)
            if depth > prev_depth:
                continue  # Already reached via shorter path

            existing = reached.get(node_id)
            if existing is not None and _CONF_RANK[existing.confidence] >= _CONF_RANK[conf]:
                if depth >= prev_depth:
                    continue  # Not improving

            best_depth[node_id] = depth
            reached[node_id] = _PathInfo(
                path=list(path),
                confidence=conf,
                entrypoint_id=ep.id,
                uncertain_hops=uncertain_hops,
            )

            for edge in self._call_graph_index.get(node_id, []):
                target = edge.target
                if best_depth.get(target, self._max_depth + 1) <= depth + 1:
                    continue  # Already explored at same or shorter depth

                new_conf = conf
                new_uncertain = uncertain_hops
                if edge.uncertain:
                    new_conf = ReachabilityConfidence.degrade(new_conf)
                    new_uncertain += 1

                queue.append(
                    (target, path + [target], new_conf, new_uncertain, depth + 1)
                )

        return reached

    # ── Finding → callable mapping ────────────────────────────────────────────

    def _find_target_callables(self, finding: Finding) -> list[str]:
        """
        Return all graph node IDs of callables that contain the finding location.

        Matching rules:
          1. ``data["path"]`` must equal ``finding.location.file_path``.
          2. ``data["start_line"] ≤ finding.location.start_line ≤ data["end_line"]``.
          3. If a callable lacks line metadata (legacy node), it matches on
             path alone (conservative inclusion).

        Results are sorted by span ascending so that the most specific
        (innermost) callable appears first.  For a nested function, the
        inner function is preferred over the outer enclosing it.

        Returns an empty list if the file has no tracked callables or the
        finding is at the module level (between top-level callables).
        """
        file_path = finding.location.file_path
        line = finding.location.start_line

        scored: list[tuple[int, str]] = []  # (span, node_id)

        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("type") not in (NodeType.FUNCTION, NodeType.API):
                continue
            if data.get("path") != file_path:
                continue

            start = data.get("start_line")
            end = data.get("end_line")

            if start is None or end is None:
                # Legacy node without line metadata — conservative inclusion
                scored.append((10_000, node_id))
                continue

            if start <= line <= end:
                scored.append((end - start, node_id))

        scored.sort(key=lambda x: x[0])
        return [nid for _, nid in scored]

    # ── Core analysis ─────────────────────────────────────────────────────────

    def _analyze_internal(
        self, finding: Finding
    ) -> tuple[ReachabilityMeta, list[AttackPath]]:
        """
        Determine reachability for a single finding.

        Returns ``(ReachabilityMeta, list[AttackPath])``.
        ``analyze()`` discards the attack paths; ``analyze_all()`` collects them.
        """
        self._ensure_ready()
        assert self._reachability_cache is not None
        assert self._gap_set is not None

        target_callables = self._find_target_callables(finding)

        if not target_callables:
            logger.debug(
                "Finding %s: no callable found at %s:%d — returning UNKNOWN",
                finding.id,
                finding.location.file_path,
                finding.location.start_line,
            )
            return (
                ReachabilityMeta(
                    finding_id=finding.id,
                    status=ReachabilityStatus.UNKNOWN,
                    confidence=ReachabilityConfidence.LOW,
                    unresolved_call_count=0,
                ),
                [],
            )

        if not self._entrypoints:
            return (
                ReachabilityMeta(
                    finding_id=finding.id,
                    status=ReachabilityStatus.UNKNOWN,
                    confidence=ReachabilityConfidence.LOW,
                    unresolved_call_count=0,
                ),
                [],
            )

        # ── Try to find a reachable path from any entrypoint ─────────────────
        best_path_info: _PathInfo | None = None
        reachable_ep_ids: list[str] = []
        attack_paths: list[AttackPath] = []

        for ep in self._entrypoints:
            ep_cache = self._reachability_cache.get(ep.node_id, {})
            for target in target_callables:
                if target not in ep_cache:
                    continue
                pi = ep_cache[target]
                reachable_ep_ids.append(ep.id)
                ap = self._build_attack_path(finding, pi)
                attack_paths.append(ap)
                if best_path_info is None or (
                    _CONF_RANK[pi.confidence] > _CONF_RANK[best_path_info.confidence]
                ):
                    best_path_info = pi
                break  # One path per entrypoint is enough for C3

        if best_path_info is not None:
            return (
                ReachabilityMeta(
                    finding_id=finding.id,
                    status=ReachabilityStatus.REACHABLE,
                    confidence=best_path_info.confidence,
                    entrypoint_ids=sorted(set(reachable_ep_ids)),
                    attack_path_ids=sorted(ap.id for ap in attack_paths),
                    unresolved_call_count=0,
                ),
                attack_paths,
            )

        # ── Target not found — UNKNOWN vs UNREACHABLE ─────────────────────────
        # Collect all nodes visited during BFS from all entrypoints
        all_visited: set[str] = self._all_visited_nodes()

        # Gap count = gap nodes that were actually visited (could hide a path)
        gap_count = len(all_visited & self._gap_set)

        if gap_count == 0 and all_visited:
            # Full coverage, no holes — can confidently assert UNREACHABLE
            status = ReachabilityStatus.UNREACHABLE
            conf = ReachabilityConfidence.HIGH
        else:
            # Holes in coverage — cannot assert UNREACHABLE
            status = ReachabilityStatus.UNKNOWN
            conf = (
                ReachabilityConfidence.MEDIUM
                if gap_count <= 5
                else ReachabilityConfidence.LOW
            )

        return (
            ReachabilityMeta(
                finding_id=finding.id,
                status=status,
                confidence=conf,
                unresolved_call_count=gap_count,
            ),
            [],
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _resolve_node_id(self, id_str: str) -> str | None:
        """
        Resolve a canonical alias or legacy node ID to the graph's primary node ID.

        Resolution order:
          1. If ``id_str`` is already a primary node ID in the graph: return as-is.
          2. Otherwise look it up in ``_canonical_index`` (alias resolution).
          3. Return ``None`` if unresolvable.
        """
        assert self._canonical_index is not None
        if id_str in self._graph.graph:
            return id_str
        return self._canonical_index.get(id_str)

    def _all_visited_nodes(self) -> set[str]:
        """Return the union of all nodes reached from all entrypoints."""
        assert self._reachability_cache is not None
        result: set[str] = set()
        for ep_cache in self._reachability_cache.values():
            result |= set(ep_cache.keys())
        return result

    def _build_attack_path(self, finding: Finding, pi: _PathInfo) -> AttackPath:
        """
        Construct an ``AttackPath`` from a ``_PathInfo`` BFS result.

        Edges are synthesised as CALLS type for each consecutive node pair
        in the path.  The explanation summarises the path in human-readable
        form.

        Phase C3 produces one representative path per finding/entrypoint pair.
        Multi-path enumeration is deferred to the future ``AttackPathBuilder``.
        """
        path = pi.path
        edges = [
            EdgeDescriptor(
                source_id=path[i],
                target_id=path[i + 1],
                edge_type="CALLS",
            )
            for i in range(len(path) - 1)
        ]

        hops = len(path) - 1
        if hops == 0:
            explain = f"Finding is located directly inside entrypoint {path[0]}"
        elif hops == 1:
            explain = f"{path[0]} → {path[-1]} (1 hop)"
        else:
            explain = f"{path[0]} → … → {path[-1]} ({hops} hops)"

        return AttackPath(
            finding_id=finding.id,
            entrypoint_id=pi.entrypoint_id,
            path=path,
            edges=edges,
            confidence=pi.confidence,
            explain=explain,
        )

    def _build_unresolved_call(
        self,
        cs,  # CallSite
        state: CallResolutionState,
    ) -> UnresolvedCall:
        """
        Construct an ``UnresolvedCall`` diagnostic from a gap call site.
        """
        caller = self._resolve_node_id(cs.caller_callable_id) or cs.caller_callable_id

        if state == CallResolutionState.DYNAMIC:
            reason = UnresolvedCallReason.DYNAMIC_CALL
        else:
            reason = UnresolvedCallReason.MISSING_SYMBOL

        return UnresolvedCall(
            caller_node_id=caller,
            callee_name=cs.callee_name,
            file_path=cs.file_path,
            reason=reason,
            line_number=cs.start_line,
            confidence_impact=0.5,
        )
