"""
Risk Attribution Engine.

Phase pre-D2 (legacy):
  Calculates cumulative organizational risk by aggregating Finding severity
  and Blast Radius from the Reachability Engine.

Phase D2 additions:
  ``calculate_risk_report()`` — a richer attribution method that consumes:
    * Finding severity + blast radius (same as legacy)
    * ``ReachabilityReport``  — reachability status per finding
    * ``list[AttackPath]``    — attack paths leading to each finding
    * TEAM/OWNER ownership    — resolved by ``EnrichmentStage`` before this runs

  The legacy ``calculate_risk()`` is PRESERVED UNCHANGED.  Its return type,
  dict structure, and key names are locked by the D1.0 characterization tests
  and by ``ScanResult.metadata["risk_attribution"]`` consumers.

API contract (D2)
-----------------
  ``calculate_risk(findings)``
      Pre-D2 method.  Returns ``dict[owner_name, dict]``.
      Unchanged.

  ``calculate_risk_report(findings, reachability_report, attack_paths)``
      D2 method.  Returns ``RiskAttributionReport``.
      Fully additive; does not replace or modify ``calculate_risk`` output.

Reachability enrichment
-----------------------
  When a ``ReachabilityReport`` is supplied:
    * ``RiskRecord.reachability_status`` = report's verdict for the finding.
    * ``RiskRecord.reachability_confidence`` = report's confidence.
    * ``RiskRecord.attack_path_ids`` = IDs of paths leading to the finding.
    * ``OwnerRiskSummary.reachable_findings`` etc. are incremented.

  When no report is supplied (or finding not in report):
    * ``RiskRecord.reachability_status`` = ``"not_analyzed"``.
    * ``RiskRecord.reachability_confidence`` = ``"N/A"``.

Graph side effects (D2)
-----------------------
  When ``update_graph=True`` (default ``False``), ``calculate_risk_report()``
  writes risk metadata onto existing TEAM/OWNER nodes and creates
  ``RISK_ATTRIBUTED_TO`` edges (finding → team/owner).  The caller is
  responsible for ensuring the graph already has those nodes (created by
  ``OwnershipGraphBuilder.build()`` in ``EnrichmentStage``).

  Graph updates are opt-in so the method remains pure by default and is
  testable without a real graph.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from codecto.core.models import Finding, Severity
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.risk_attribution_models import (
    NOT_ANALYZED,
    OwnerRiskSummary,
    RiskAttributionReport,
    RiskRecord,
)
from codecto.utils.logger import get_logger

if TYPE_CHECKING:
    from codecto.intelligence.reachability_models import AttackPath, ReachabilityReport

logger = get_logger(__name__)

# Resolution methods that indicate a team-slug owner (TEAM node).
_TEAM_METHODS: frozenset[str] = frozenset({"CODEOWNERS", "Service Metadata", "Fallback"})


class RiskAttributionEngine:
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph

    # ── Legacy API (PRESERVED UNCHANGED) ─────────────────────────────────────

    def calculate_risk(self, findings: list[Finding]) -> dict[str, dict]:
        """
        Aggregate risk by owner.
        Returns a mapping of:
        {
            "OwnerName": {
                "critical": int,
                "high": int,
                "medium": int,
                "low": int,
                "total_findings": int,
                "risk_score": float,
                "blast_radius_services": int
            }
        }
        """
        attribution: dict[str, dict] = {}

        for finding in findings:
            owner = finding.owner or "Unknown"

            if owner not in attribution:
                attribution[owner] = {
                    "critical": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                    "info": 0,
                    "total_findings": 0,
                    "risk_score": 0.0,
                    "blast_radius_services": 0
                }

            attribution[owner][finding.severity.value] += 1
            attribution[owner]["total_findings"] += 1
            attribution[owner]["risk_score"] += finding.severity.weight

            # Very basic blast radius aggregation from the graph
            # In a real app, this would use a full paths search
            if self.graph.graph.has_node(finding.id):
                # How many outgoing edges (downstream impact)
                out_edges = list(self.graph.graph.out_edges(finding.id))
                attribution[owner]["blast_radius_services"] += len(out_edges)

        return attribution

    # ── D2 enriched API ───────────────────────────────────────────────────────

    def calculate_risk_report(
        self,
        findings: list[Finding],
        reachability_report: "ReachabilityReport | None" = None,
        attack_paths: "list[AttackPath] | None" = None,
        update_graph: bool = False,
    ) -> RiskAttributionReport:
        """
        Build a rich ``RiskAttributionReport`` enriched with reachability and
        ownership graph context.

        Args:
            findings:            List of enriched findings (``finding.owner``
                                 and ``finding.metadata["ownership_resolution_method"]``
                                 must be set by ``EnrichmentStage``).
            reachability_report: Optional ``ReachabilityReport`` from
                                 ``RiskStage``.  When ``None``, reachability
                                 status is recorded as ``"not_analyzed"``.
            attack_paths:        Optional list of ``AttackPath`` objects.  Used
                                 to populate ``RiskRecord.attack_path_ids`` and
                                 ``OwnerRiskSummary.attack_path_count``.
            update_graph:        If ``True``, write risk metadata onto graph
                                 nodes and create ``RISK_ATTRIBUTED_TO`` edges.
                                 Default ``False`` (pure computation).

        Returns:
            ``RiskAttributionReport`` with per-finding records and per-owner
            summaries.
        """
        # ── 0. Pre-build lookup tables ────────────────────────────────────────
        reach_meta = (
            reachability_report.finding_meta if reachability_report else {}
        )
        # finding_id → list[attack_path_id]
        paths_for_finding: dict[str, list[str]] = {}
        for ap in (attack_paths or []):
            paths_for_finding.setdefault(ap.finding_id, []).append(ap.id)

        # ── 1. Build per-finding RiskRecord objects ───────────────────────────
        records: list[RiskRecord] = []
        # Mutable accumulator for per-owner totals before freezing to
        # OwnerRiskSummary objects.
        _acc: dict[str, dict[str, Any]] = {}

        for finding in findings:
            owner_name = finding.owner or "Unknown"
            method = finding.metadata.get("ownership_resolution_method", "Fallback")
            owner_node_id = self._owner_node_id(owner_name, method)

            # Reachability lookup
            meta = reach_meta.get(finding.id)
            if meta is not None:
                reach_status = meta.status.value  # "reachable" / "unreachable" / "unknown"
                reach_conf = meta.confidence.value  # "HIGH" / "MEDIUM" / "LOW"
            else:
                reach_status = NOT_ANALYZED
                reach_conf = "N/A"

            path_ids = tuple(sorted(paths_for_finding.get(finding.id, [])))

            # Blast radius for this finding (same logic as legacy)
            blast = 0
            if self.graph.graph.has_node(finding.id):
                blast = len(list(self.graph.graph.out_edges(finding.id)))

            # Build evidence
            from codecto.intelligence.analysis_provenance import (
                AnalysisEvidence,
                EvidenceKind,
                EvidenceRef,
            )
            evidence_refs = [
                EvidenceRef(EvidenceKind.FINDING, finding.id),
                EvidenceRef(
                    EvidenceKind.OWNER,
                    owner_name,
                    detail=f"Resolved via {method}",
                ),
            ]
            if reach_status != NOT_ANALYZED:
                evidence_refs.append(
                    EvidenceRef(
                        EvidenceKind.REACHABILITY_VERDICT,
                        finding.id,
                        detail=f"{reach_status} ({reach_conf})",
                    )
                )
            evidence = AnalysisEvidence.from_refs(
                evidence_refs, producer="risk_attribution_engine.v2"
            )

            record = RiskRecord(
                finding_id=finding.id,
                owner=owner_name,
                owner_node_id=owner_node_id,
                severity=finding.severity.value,
                severity_weight=finding.severity.weight,
                reachability_status=reach_status,
                reachability_confidence=reach_conf,
                attack_path_ids=path_ids,
                evidence=evidence,
            )
            records.append(record)

            # Accumulate per-owner totals
            if owner_name not in _acc:
                _acc[owner_name] = {
                    "owner_node_id": owner_node_id,
                    "critical": 0, "high": 0, "medium": 0,
                    "low": 0, "info": 0,
                    "total_findings": 0,
                    "risk_score": 0.0,
                    "blast_radius_services": 0,
                    "reachable_findings": 0,
                    "unreachable_findings": 0,
                    "unknown_findings": 0,
                    "not_analyzed_findings": 0,
                    "attack_path_count": 0,
                    "_finding_ids": [],
                }
            acc = _acc[owner_name]
            acc[finding.severity.value] += 1
            acc["total_findings"] += 1
            acc["risk_score"] += finding.severity.weight
            acc["blast_radius_services"] += blast
            acc[f"{reach_status}_findings"] += 1
            acc["attack_path_count"] += len(path_ids)
            acc["_finding_ids"].append(finding.id)

        # ── 2. Build OwnerRiskSummary objects ─────────────────────────────────
        owner_summaries: dict[str, OwnerRiskSummary] = {}
        for owner_name, acc in _acc.items():
            # Owner-level evidence
            owner_evidence_refs = [
                EvidenceRef(EvidenceKind.OWNER, owner_name),
            ] + [
                EvidenceRef(EvidenceKind.FINDING, fid)
                for fid in sorted(acc["_finding_ids"])
            ]
            owner_evidence = AnalysisEvidence.from_refs(
                owner_evidence_refs, producer="risk_attribution_engine.v2"
            )
            owner_summaries[owner_name] = OwnerRiskSummary(
                owner=owner_name,
                owner_node_id=acc["owner_node_id"],
                critical=acc["critical"],
                high=acc["high"],
                medium=acc["medium"],
                low=acc["low"],
                info=acc["info"],
                total_findings=acc["total_findings"],
                risk_score=acc["risk_score"],
                blast_radius_services=acc["blast_radius_services"],
                reachable_findings=acc["reachable_findings"],
                unreachable_findings=acc["unreachable_findings"],
                unknown_findings=acc["unknown_findings"],
                not_analyzed_findings=acc["not_analyzed_findings"],
                attack_path_count=acc["attack_path_count"],
                evidence=owner_evidence,
            )

        # ── 3. Sort records: severity weight descending, finding_id ascending ─
        sorted_records = tuple(
            sorted(records, key=lambda r: (-r.severity_weight, r.finding_id))
        )

        report = RiskAttributionReport(
            owner_summaries=owner_summaries,
            records=sorted_records,
        )

        # ── 4. Optional graph update ──────────────────────────────────────────
        if update_graph:
            self._write_graph(report)

        logger.debug(
            "risk_attribution_report_built",
            owners=len(owner_summaries),
            records=len(sorted_records),
            reachable=sum(s.reachable_findings for s in owner_summaries.values()),
            unreachable=sum(s.unreachable_findings for s in owner_summaries.values()),
        )

        return report

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _owner_node_id(owner_name: str, method: str) -> str:
        """Return the graph node ID for this owner."""
        if method in _TEAM_METHODS:
            return GraphIdResolver.format_team_id(owner_name)
        return GraphIdResolver.format_owner_id(owner_name)

    def _write_graph(self, report: RiskAttributionReport) -> None:
        """
        Optionally update TEAM/OWNER nodes with risk metadata and create
        ``RISK_ATTRIBUTED_TO`` edges (finding → owner).

        Called only when ``update_graph=True``.  Silently skips nodes that
        are absent from the graph (graceful degradation).
        """
        from codecto.intelligence.analysis_provenance import (
            AnalysisEvidence,
            EvidenceKind,
            EvidenceRef,
        )

        for record in report.records:
            owner_id = record.owner_node_id

            # Upsert TEAM/OWNER node risk properties (idempotent)
            summary = report.owner_summaries.get(record.owner)
            if summary and owner_id in self.graph.graph:
                self.graph.graph.nodes[owner_id].update({
                    "risk_score": summary.risk_score,
                    "total_findings": summary.total_findings,
                    "reachable_findings": summary.reachable_findings,
                    "unreachable_findings": summary.unreachable_findings,
                })

            # RISK_ATTRIBUTED_TO: finding → owner
            if (
                self.graph.graph.has_node(record.finding_id)
                and owner_id in self.graph.graph
            ):
                edge_evidence = AnalysisEvidence.from_refs(
                    [
                        EvidenceRef(EvidenceKind.FINDING, record.finding_id),
                        EvidenceRef(
                            EvidenceKind.REACHABILITY_VERDICT,
                            record.finding_id,
                            detail=f"{record.reachability_status} ({record.reachability_confidence})",
                        ),
                    ],
                    producer="risk_attribution_engine.v2",
                )
                self.graph.add_edge(
                    record.finding_id,
                    owner_id,
                    EdgeType.RISK_ATTRIBUTED_TO,
                    {
                        "risk_score": record.severity_weight,
                        "reachability_status": record.reachability_status,
                        "evidence": edge_evidence.to_dict(),
                    },
                )
