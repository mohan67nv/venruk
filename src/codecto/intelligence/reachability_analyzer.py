"""
ReachabilityAnalyzer — Phase C3.1 Hardening.

C3.1 changes vs C3 (all backward-compatible)
---------------------------------------------
1. Finding Lookup Index
   ``_file_callable_index`` is built once per analyzer instance.
   ``_find_target_callables`` is now an O(log N) index lookup instead of
   an O(N) full graph scan.

2. Ghost Entrypoint Protection
   Entrypoints whose ``node_id`` is absent from the graph are skipped and
   recorded in ``_ghost_entrypoints``.  They do NOT contribute "visited"
   nodes, so they cannot trigger false UNREACHABLE verdicts.

3. Alias Collision-Safe Resolution
   ``_build_canonical_index`` additionally builds ``_ambiguous_aliases`` —
   the set of canonical alias strings claimed by two or more graph nodes.
   RESOLVED call sites whose callee alias is ambiguous are downgraded to
   AMBIGUOUS-style edges (``uncertain=True``, edges to ALL claiming nodes)
   instead of arbitrarily picking the last-write-wins node.

4. Depth-Limit Safety
   ``_bfs_from`` returns ``(reached, hit_limit: bool)``.  If any entrypoint's
   BFS terminated early due to ``max_depth``, UNREACHABLE is replaced with
   UNKNOWN — traversal that stopped cannot prove absence.

5. Ambiguous Calls as Soft Gaps (C3.2 soundness)
   ``_soft_gap_set`` captures callables with AMBIGUOUS call sites.
   These are "soft gaps": traversal follows all listed candidates but the
   candidate set may be incomplete.  Since C3.2, visited soft gaps block
   negative proofs the same way hard gaps do — verdict is UNKNOWN, not
   UNREACHABLE.

6. Reachability Audit Metadata
   ``_analyze_internal`` returns a ``FindingDiagnostics`` record alongside
   the existing ``(ReachabilityMeta, list[AttackPath])`` pair.
   ``analyze_all`` stores these in ``ReachabilityReport.finding_diagnostics``.

7. Replace assert Guards
   All ``assert X is not None`` guards are replaced with explicit
   ``RuntimeError`` raises that survive Python's ``-O`` optimization flag.

8. Cache Global Visited Set
   ``_all_visited_cache`` is built once after all entrypoint BFS runs.
   ``_all_visited_nodes()`` is now O(1) instead of O(E × R).

Public API contract
-------------------
- ``analyze(finding) → ReachabilityMeta``  — unchanged.
- ``analyze_all(findings) → ReachabilityReport``  — unchanged; report gains
  three new backward-compatible fields.
- ``Finding.severity`` is NEVER modified.
- The graph, call-site report, and findings are NEVER mutated.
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
    FindingDiagnostics,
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

# ── Confidence ordering ───────────────────────────────────────────────────────

_CONF_RANK: dict[ReachabilityConfidence, int] = {
    ReachabilityConfidence.HIGH: 3,
    ReachabilityConfidence.MEDIUM: 2,
    ReachabilityConfidence.LOW: 1,
}


def _higher(
    a: ReachabilityConfidence, b: ReachabilityConfidence
) -> ReachabilityConfidence:
    """Return whichever confidence level is higher."""
    return a if _CONF_RANK[a] >= _CONF_RANK[b] else b


# ── Internal types ────────────────────────────────────────────────────────────

@dataclass
class _CallEdge:
    """
    A directed call edge in the internal call graph.

    ``target``     — primary graph node ID (``func:<path>:<name>``).
    ``confidence`` — edge confidence: 1.0 RESOLVED, 0.5 AMBIGUOUS,
                     0.7 legacy CALLS fallback.
    ``uncertain``  — True for AMBIGUOUS and alias-collision-downgraded edges.
    ``source``     — diagnostic tag: ``"resolved"``, ``"ambiguous"``,
                     ``"ambiguous_alias"``, or ``"legacy"``.
    """

    target: str
    confidence: float
    uncertain: bool
    source: str


@dataclass
class _PathInfo:
    """
    BFS-computed path from an entrypoint to a target callable.

    ``path``           — ordered node IDs from entrypoint to target (inclusive).
    ``confidence``     — aggregate confidence for this path.
    ``entrypoint_id``  — ``Entrypoint.id`` of the originating entrypoint.
    ``uncertain_hops`` — number of AMBIGUOUS or alias-collision hops.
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
    ``analyze_all()``.  Subsequent calls reuse cached results — O(1) per
    finding after index construction.

    Args:
        graph:            Fully-built ``KnowledgeGraph``.
        call_site_report: ``CallSiteReport`` from ``PythonGraphBuilder.build()``.
        entrypoints:      ``Entrypoint`` list from ``EntrypointDetector.detect()``.
        max_depth:        BFS depth limit (default 20).  When any BFS hits this
                          limit, UNREACHABLE verdicts for unfound targets are
                          replaced with UNKNOWN — truncated traversal cannot
                          prove absence.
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

        # ── Lazy indices — all None until _ensure_ready() ────────────────────
        # Item 1: O(1) file→callable lookup
        self._file_callable_index: dict[str, list[tuple[int, int, int, str]]] | None = None

        # Item 3: alias collision tracking
        self._canonical_index: dict[str, str] | None = None
        self._ambiguous_aliases: set[str] | None = None
        self._alias_all_nodes: dict[str, list[str]] | None = None  # alias → all nodes

        self._call_graph_index: dict[str, list[_CallEdge]] | None = None

        # Item 5: hard gaps (UNRESOLVED/DYNAMIC) and soft gaps (AMBIGUOUS)
        self._gap_set: set[str] | None = None          # hard gaps
        self._soft_gap_set: set[str] | None = None     # soft gaps

        self._reachability_cache: dict[str, dict[str, _PathInfo]] | None = None

        # Item 4: depth-limit tracking (ep_node_id → hit_limit)
        self._depth_limit_hit: dict[str, bool] = {}

        # Item 2: ghost entrypoint tracking
        self._ghost_entrypoints: set[str] = set()

        # Item 8: cached union of all visited nodes
        self._all_visited_cache: set[str] | None = None

    # ── Public API ────────────────────────────────────────────────────────────

    def analyze(self, finding: Finding) -> ReachabilityMeta:
        """
        Determine reachability of a single finding.

        Finding severity is NEVER modified.
        Finding metadata is NOT written by this method; callers may write via
        ``finding.metadata["reachability"] = meta.to_finding_metadata()``.
        """
        meta, _, _diag = self._analyze_internal(finding)
        return meta

    def analyze_all(self, findings: list[Finding]) -> ReachabilityReport:
        """
        Analyze reachability for all findings and produce a ``ReachabilityReport``.

        Indices are built once; all per-finding lookups are O(1) cache reads.
        """
        self._ensure_ready()
        report = ReachabilityReport(entrypoints=list(self._entrypoints))
        attack_path_store: dict[str, AttackPath] = {}

        for finding in findings:
            meta, attack_paths, diag = self._analyze_internal(finding)
            report.finding_meta[finding.id] = meta
            report.finding_diagnostics[finding.id] = diag
            for ap in attack_paths:
                attack_path_store[ap.id] = ap

        report.attack_paths = list(attack_path_store.values())

        # Collect UnresolvedCall diagnostics for visited gap nodes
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

        # Populate C3.1 audit fields on the report
        report.ghost_entrypoint_ids = sorted(self._ghost_entrypoints)
        if self._ambiguous_aliases is not None:
            report.ambiguous_alias_ids = sorted(self._ambiguous_aliases)

        return report

    # ── Index construction ────────────────────────────────────────────────────

    def _ensure_ready(self) -> None:
        """Build all lazy indices if not already built (idempotent)."""
        if self._canonical_index is not None:
            return

        logger.debug("ReachabilityAnalyzer: building indices…")

        # Item 3 — alias-collision-safe canonical index
        (
            self._canonical_index,
            self._ambiguous_aliases,
            self._alias_all_nodes,
        ) = self._build_canonical_index()

        # Item 1 — O(1) file→callable lookup index
        self._file_callable_index = self._build_file_callable_index()

        # Build call graph AFTER canonical index (needs _resolve_node_id)
        self._call_graph_index = self._build_call_graph_index()

        # Item 5 — hard and soft gap sets
        self._gap_set = self._build_gap_set()
        self._soft_gap_set = self._build_soft_gap_set()

        # Items 2 + 4 + 8 — ghost tracking, depth limits, reachability cache
        self._reachability_cache = self._build_reachability_cache()

        # Item 8 — build cached visited set once, after all BFS runs
        self._all_visited_cache = set()
        for ep_cache in self._reachability_cache.values():
            self._all_visited_cache |= set(ep_cache.keys())

        logger.debug(
            "ReachabilityAnalyzer: %d entrypoints (%d ghosts), "
            "%d callable nodes in call graph, %d hard gaps, %d soft gaps, "
            "%d ambiguous aliases",
            len(self._entrypoints),
            len(self._ghost_entrypoints),
            len(self._call_graph_index),
            len(self._gap_set),
            len(self._soft_gap_set),
            len(self._ambiguous_aliases),
        )

    def _build_canonical_index(
        self,
    ) -> tuple[dict[str, str], set[str], dict[str, list[str]]]:
        """
        Build the canonical alias → primary node ID index plus collision metadata.

        Returns
        -------
        canonical_index : dict[str, str]
            Last-write-wins mapping.  Used for common-case lookups.

        ambiguous_aliases : set[str]
            Aliases claimed by two or more distinct graph nodes.  RESOLVED
            call sites targeting these aliases are downgraded to AMBIGUOUS
            traversal edges in ``_build_call_graph_index``.

        alias_all_nodes : dict[str, list[str]]
            All node IDs that claimed each alias.  Used to emit edges to
            every colliding node when an alias is ambiguous.
        """
        canonical_index: dict[str, str] = {}
        alias_all_nodes: dict[str, list[str]] = {}

        for node_id, data in self._graph.graph.nodes(data=True):
            for alias in data.get("aliases", []):
                canonical_index[alias] = node_id  # last-write-wins
                alias_all_nodes.setdefault(alias, []).append(node_id)

        ambiguous_aliases = {
            alias
            for alias, nodes in alias_all_nodes.items()
            if len(nodes) > 1
        }
        if ambiguous_aliases:
            logger.warning(
                "ReachabilityAnalyzer: %d ambiguous canonical aliases detected "
                "(claimed by 2+ graph nodes). Affected RESOLVED call sites will "
                "be downgraded to AMBIGUOUS traversal edges.",
                len(ambiguous_aliases),
            )

        return canonical_index, ambiguous_aliases, alias_all_nodes

    def _build_file_callable_index(
        self,
    ) -> dict[str, list[tuple[int, int, int, str]]]:
        """
        Build a ``file_path → [(span, start_line, end_line, node_id)]`` index
        for O(1) file lookup in ``_find_target_callables``.

        Only FUNCTION and API nodes are indexed.  Each entry carries
        ``(span, start_line, end_line, node_id)`` pre-sorted by span ascending
        so that innermost (smallest-span) callables appear first when filtering
        by line.  Legacy nodes without line metadata use
        ``(10_000, 0, 99_999, node_id)`` and therefore sort last.
        """
        index: dict[str, list[tuple[int, int, int, str]]] = {}

        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("type") not in (NodeType.FUNCTION, NodeType.API):
                continue
            file_path = data.get("path")
            if not file_path:
                continue

            start = data.get("start_line")
            end = data.get("end_line")
            if start is None or end is None:
                # Legacy node without line metadata
                entry: tuple[int, int, int, str] = (10_000, 0, 99_999, node_id)
            else:
                entry = (end - start, int(start), int(end), node_id)

            index.setdefault(file_path, []).append(entry)

        for entries in index.values():
            entries.sort()

        return index

    def _build_call_graph_index(self) -> dict[str, list[_CallEdge]]:
        """
        Build ``node_id → list[_CallEdge]`` from ``CallSiteReport`` + legacy edges.

        Sources (in priority order):
          1. RESOLVED call sites → confidence 1.0.  If the callee alias is
             ambiguous (alias collision), downgraded to per-node AMBIGUOUS
             edges (confidence 0.5, uncertain=True).
          2. AMBIGUOUS call sites → confidence 0.5, uncertain=True per candidate.
          3. Legacy CALLS edges → confidence 0.7, only for callables that have
             NO CallSite data at all.

        DYNAMIC and UNRESOLVED call sites produce no outgoing edge but ensure
        the caller appears in the index (marking it as visited-able) and the
        gap sets.

        Deduplication: the same (caller, callee) pair appears at most once.
        """
        if self._canonical_index is None or self._ambiguous_aliases is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: canonical index not ready. "
                "Call _ensure_ready() first."
            )

        index: dict[str, list[_CallEdge]] = {}
        covered_pairs: set[tuple[str, str]] = set()
        callers_with_callsite_data: set[str] = set()

        for cs in self._csr.call_sites:
            res = self._csr.resolutions.get(cs.id)
            caller = self._resolve_node_id(cs.caller_callable_id)
            if caller is None:
                continue

            callers_with_callsite_data.add(caller)
            if caller not in index:
                index[caller] = []

            if res is None or res.state == CallResolutionState.UNRESOLVED:
                continue

            if res.state == CallResolutionState.DYNAMIC:
                continue

            if res.state == CallResolutionState.RESOLVED:
                callee_id = res.resolved_callee_id
                if callee_id in self._ambiguous_aliases:
                    # Alias collision — downgrade to AMBIGUOUS-style edges
                    for node_id in self._alias_all_nodes.get(callee_id, []):
                        if (caller, node_id) not in covered_pairs:
                            index[caller].append(
                                _CallEdge(node_id, 0.5, True, "ambiguous_alias")
                            )
                            covered_pairs.add((caller, node_id))
                else:
                    callee = self._resolve_node_id(callee_id)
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
                continue
            if (src, dst) not in covered_pairs:
                index.setdefault(src, []).append(
                    _CallEdge(dst, 0.7, False, "legacy")
                )
                covered_pairs.add((src, dst))

        return index

    def _build_gap_set(self) -> set[str]:
        """
        Build the HARD gap set: node IDs with UNRESOLVED or DYNAMIC call sites.

        Nodes in this set represent holes in the call graph where traversal
        cannot follow.  If any hard-gap node is visited, UNREACHABLE becomes
        UNKNOWN for unfound targets.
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

    def _build_soft_gap_set(self) -> set[str]:
        """
        Build the SOFT gap set: node IDs with AMBIGUOUS call sites.

        AMBIGUOUS calls ARE followed (all candidates), so traversal is not
        blocked at the edge level.  However, the candidate set may be
        incomplete — some true callees might not appear as candidates.
        Since C3.2, if a soft-gap node is visited and the target is not
        found, the verdict is UNKNOWN (absence not proven).
        """
        gaps: set[str] = set()
        for cs in self._csr.call_sites:
            res = self._csr.resolutions.get(cs.id)
            if res and res.state == CallResolutionState.AMBIGUOUS:
                caller = self._resolve_node_id(cs.caller_callable_id)
                if caller:
                    gaps.add(caller)
        return gaps

    def _build_reachability_cache(
        self,
    ) -> dict[str, dict[str, _PathInfo]]:
        """
        Run BFS from every non-ghost entrypoint once and cache all reachable nodes.

        Ghost entrypoints (node_id absent from graph) are recorded in
        ``_ghost_entrypoints`` and skipped.  Depth-limit hits are recorded
        in ``_depth_limit_hit`` keyed by entrypoint node_id.

        Returns ``{entrypoint_node_id: {reached_node_id: _PathInfo}}``.
        """
        if self._call_graph_index is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: call graph index not ready. "
                "Call _ensure_ready() first."
            )

        cache: dict[str, dict[str, _PathInfo]] = {}

        for ep in self._entrypoints:
            # Item 2: Ghost entrypoint protection
            if ep.node_id not in self._graph.graph:
                self._ghost_entrypoints.add(ep.node_id)
                logger.warning(
                    "ReachabilityAnalyzer: entrypoint %s is not in the graph "
                    "(ghost entrypoint — skipped).",
                    ep.node_id,
                )
                continue

            reached, hit_limit = self._bfs_from(ep)
            cache[ep.node_id] = reached
            self._depth_limit_hit[ep.node_id] = hit_limit

        return cache

    def _bfs_from(
        self, ep: Entrypoint
    ) -> tuple[dict[str, _PathInfo], bool]:
        """
        BFS from ``ep.node_id``.

        Returns
        -------
        reached : dict[str, _PathInfo]
            All callable nodes reachable from the entrypoint, each with
            the highest-confidence path found within ``max_depth`` hops.
            The entrypoint itself is included at depth 0.

        hit_depth_limit : bool
            True if at least one node was pruned because it would have been
            enqueued beyond ``max_depth``.  When True, absence of a target
            in ``reached`` does NOT prove UNREACHABLE.
        """
        if self._call_graph_index is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: call graph index not ready."
            )

        reached: dict[str, _PathInfo] = {}
        hit_limit = False

        Item = tuple[str, list[str], ReachabilityConfidence, int, int]
        queue: deque[Item] = deque()
        queue.append((ep.node_id, [ep.node_id], ep.confidence, 0, 0))
        # Sentinel: large value meaning "not yet visited".  Must be much larger
        # than max_depth so that edges to unvisited nodes are never pruned before
        # they get a chance to be enqueued (and then pruned by the depth guard).
        _NOT_VISITED = 999_999
        best_depth: dict[str, int] = {}

        while queue:
            node_id, path, conf, uncertain_hops, depth = queue.popleft()

            if depth > self._max_depth:
                hit_limit = True
                continue

            prev_depth = best_depth.get(node_id, self._max_depth + 1)
            if depth > prev_depth:
                continue

            existing = reached.get(node_id)
            if existing is not None and _CONF_RANK[existing.confidence] >= _CONF_RANK[conf]:
                if depth >= prev_depth:
                    continue

            best_depth[node_id] = depth
            reached[node_id] = _PathInfo(
                path=list(path),
                confidence=conf,
                entrypoint_id=ep.id,
                uncertain_hops=uncertain_hops,
            )

            for edge in self._call_graph_index.get(node_id, []):
                target = edge.target
                if best_depth.get(target, _NOT_VISITED) <= depth + 1:
                    continue

                new_conf = conf
                new_uncertain = uncertain_hops
                if edge.uncertain:
                    new_conf = ReachabilityConfidence.degrade(new_conf)
                    new_uncertain += 1

                queue.append(
                    (target, path + [target], new_conf, new_uncertain, depth + 1)
                )

        return reached, hit_limit

    # ── Finding → callable mapping ────────────────────────────────────────────

    def _find_target_callables(self, finding: Finding) -> list[str]:
        """
        Return graph node IDs of callables that contain the finding location.

        Uses ``_file_callable_index`` for O(1) file lookup instead of a full
        O(N) graph scan.  Results are sorted by span ascending (innermost
        callable first for nested functions).

        Calls ``_ensure_ready()`` lazily so this method can be called directly
        in tests or tooling without an explicit warm-up call.
        """
        self._ensure_ready()
        if self._file_callable_index is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: file callable index not ready. "
                "Call _ensure_ready() first."
            )

        file_path = finding.location.file_path
        line = finding.location.start_line

        candidates: list[tuple[int, str]] = []

        for span, start, end, node_id in self._file_callable_index.get(file_path, []):
            if start <= line <= end:
                candidates.append((span, node_id))

        candidates.sort()
        return [nid for _, nid in candidates]

    # ── Core analysis ─────────────────────────────────────────────────────────

    def _analyze_internal(
        self, finding: Finding
    ) -> tuple[ReachabilityMeta, list[AttackPath], FindingDiagnostics]:
        """
        Determine reachability for a single finding.

        Returns ``(ReachabilityMeta, list[AttackPath], FindingDiagnostics)``.
        ``analyze()`` discards the attack paths and diagnostics;
        ``analyze_all()`` collects all three.
        """
        self._ensure_ready()

        # Item 7: runtime guards replacing assert statements
        if self._reachability_cache is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: reachability_cache not ready after _ensure_ready()."
            )
        if self._gap_set is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: gap_set not ready after _ensure_ready()."
            )
        if self._soft_gap_set is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: soft_gap_set not ready after _ensure_ready()."
            )

        target_callables = self._find_target_callables(finding)

        # Pre-compute shared values used for verdict and diagnostics
        # Item 8: O(1) cached visited set
        all_visited = self._all_visited_nodes()
        hard_gap_count = len(all_visited & self._gap_set)
        soft_gap_count = len(all_visited & self._soft_gap_set)

        # Item 4: depth-limit safety
        any_depth_limit = any(
            self._depth_limit_hit.get(ep.node_id, False)
            for ep in self._entrypoints
            if ep.node_id not in self._ghost_entrypoints
        )

        ghost_count = len(self._ghost_entrypoints)
        active_ep_count = len(self._entrypoints) - ghost_count

        # Count alias collisions that affected this analysis (report-level metric)
        alias_collision_count = (
            len(self._ambiguous_aliases) if self._ambiguous_aliases else 0
        )

        def _make_diag(
            target_found: int = len(target_callables),
        ) -> FindingDiagnostics:
            return FindingDiagnostics(
                finding_id=finding.id,
                entrypoints_checked=active_ep_count,
                nodes_visited=len(all_visited),
                hard_gaps_in_scope=hard_gap_count,
                soft_gaps_in_scope=soft_gap_count,
                depth_limit_hit=any_depth_limit,
                ghost_entrypoints_skipped=ghost_count,
                target_callables_found=target_found,
                ambiguous_aliases_in_resolution=alias_collision_count,
            )

        if not target_callables:
            logger.debug(
                "Finding %s: no callable found at %s:%d — UNKNOWN",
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
                _make_diag(0),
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
                _make_diag(),
            )

        # ── BFS cache lookup: REACHABLE? ──────────────────────────────────────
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
                break  # One representative path per entrypoint (C3)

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
                _make_diag(),
            )

        # ── Target not found: UNKNOWN vs UNREACHABLE ─────────────────────────
        #
        # C3.2 verdict matrix (soundness):
        #   REACHABLE  — target found in BFS cache (handled above)
        #   UNKNOWN    — absence not proven:
        #                  hard_gap_count > 0   (cannot follow all paths)
        #                  soft_gap_count > 0   (candidate set may be incomplete)
        #                  any_depth_limit      (traversal truncated)
        #                  not all_visited      (no valid entrypoints explored)
        #   UNREACHABLE — absence proven:
        #                  target not found AND zero hard gaps AND zero soft gaps
        #                  AND no depth limit AND graph was explored
        #
        if hard_gap_count > 0:
            status = ReachabilityStatus.UNKNOWN
            conf = (
                ReachabilityConfidence.MEDIUM
                if hard_gap_count <= 5
                else ReachabilityConfidence.LOW
            )
        elif any_depth_limit:
            status = ReachabilityStatus.UNKNOWN
            conf = ReachabilityConfidence.MEDIUM
        elif not all_visited:
            status = ReachabilityStatus.UNKNOWN
            conf = ReachabilityConfidence.LOW
        elif soft_gap_count > 0:
            # C3.2: soft gaps block negative proofs — candidate set may be incomplete
            status = ReachabilityStatus.UNKNOWN
            conf = (
                ReachabilityConfidence.MEDIUM
                if soft_gap_count <= 5
                else ReachabilityConfidence.LOW
            )
        else:
            status = ReachabilityStatus.UNREACHABLE
            conf = ReachabilityConfidence.HIGH

        return (
            ReachabilityMeta(
                finding_id=finding.id,
                status=status,
                confidence=conf,
                unresolved_call_count=hard_gap_count,
            ),
            [],
            _make_diag(),
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _resolve_node_id(self, id_str: str) -> str | None:
        """
        Resolve a canonical alias or legacy node ID to the graph's primary node ID.

        Resolution order:
          1. If ``id_str`` is already a primary node ID in the graph: return as-is.
          2. Otherwise look up in ``_canonical_index`` (last-write-wins alias).
          3. Return ``None`` if unresolvable.

        Note: for callee resolution where alias ambiguity matters, callers
        should check ``_ambiguous_aliases`` and use ``_alias_all_nodes``
        directly (as ``_build_call_graph_index`` does).
        """
        if self._canonical_index is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: canonical index not ready. "
                "Call _ensure_ready() first."
            )
        if id_str in self._graph.graph:
            return id_str
        return self._canonical_index.get(id_str)

    def _all_visited_nodes(self) -> set[str]:
        """
        Return the union of all nodes visited across all entrypoint BFS runs.

        Item 8: returns the cached set built in ``_ensure_ready()`` — O(1).
        """
        if self._all_visited_cache is None:
            raise RuntimeError(
                "ReachabilityAnalyzer: all_visited_cache not ready. "
                "Call _ensure_ready() first."
            )
        return self._all_visited_cache

    def _build_attack_path(self, finding: Finding, pi: _PathInfo) -> AttackPath:
        """Construct an ``AttackPath`` from a BFS ``_PathInfo`` result."""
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
        """Construct an ``UnresolvedCall`` diagnostic from a gap call site."""
        caller = self._resolve_node_id(cs.caller_callable_id) or cs.caller_callable_id
        reason = (
            UnresolvedCallReason.DYNAMIC_CALL
            if state == CallResolutionState.DYNAMIC
            else UnresolvedCallReason.MISSING_SYMBOL
        )
        return UnresolvedCall(
            caller_node_id=caller,
            callee_name=cs.callee_name,
            file_path=cs.file_path,
            reason=reason,
            line_number=cs.start_line,
            confidence_impact=0.5,
        )
