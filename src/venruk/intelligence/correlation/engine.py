"""
CorrelationEngine — GA-6B Multi-Signal Correlation Engine.

Orchestrates the full correlation pipeline:
  1. Apply CorrelationStrategy objects to detect signal co-occurrences.
  2. Infer RootCause objects from grouped correlations.
  3. Form RootCauseCluster groups by thematic proximity.
  4. Synthesize EngineeringInitiative objects from clusters.

Performance Review
------------------
correlate():    O(S * N) where S = strategies (5), N = signal count.
_infer_root_causes():   O(C) where C = correlations.
_form_clusters():       O(R) where R = root causes.
_synthesize_initiatives(): O(CL) where CL = clusters.
Zero I/O.  Zero repository traversal.

Trust Review
------------
Deterministic, reproducible, explainable, versioned, auditable, immutable.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.correlation.models import (
    CORRELATION_VERSION,
    Correlation,
    CorrelationEvidence,
    CorrelationMetrics,
    CorrelationResult,
    CorrelationType,
    EngineeringInitiative,
    InitiativeImpact,
    InitiativePriority,
    RootCause,
    RootCauseCluster,
)
from venruk.intelligence.correlation.strategies import DEFAULT_STRATEGIES, CorrelationStrategy

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
    from venruk.intelligence.reasoning.models import EngineeringDecision
    from venruk.intelligence.repository.dna import RepositoryDNA


class CorrelationEngine:
    """
    Orchestrator for the GA-6B Multi-Signal Correlation Engine.

    Accepts pre-existing intelligence from GA-6A (EngineeringDecision[]),
    GA-5D (EngineeringKnowledgeContext), and GA-5C (RepositoryDNA).
    Produces a CorrelationResult with correlations, root causes, clusters,
    and engineering initiatives.

    Usage
    -----
    engine = CorrelationEngine()
    result = engine.correlate(context, dna=dna, decisions=reasoning_result.decisions)

    Custom strategies
    -----------------
    engine = CorrelationEngine(strategies=[MyStrategy(), ...])
    """

    CORRELATION_VERSION: str = CORRELATION_VERSION
    ENGINE_VERSION: str = "correlation-engine/1.0"

    def __init__(
        self, strategies: list[CorrelationStrategy] | None = None
    ) -> None:
        self._strategies: tuple[CorrelationStrategy, ...] = (
            tuple(strategies) if strategies is not None else DEFAULT_STRATEGIES
        )

    @property
    def strategies(self) -> tuple[CorrelationStrategy, ...]:
        return self._strategies

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None" = None,
        decisions: tuple["EngineeringDecision", ...] = (),
    ) -> CorrelationResult:
        """
        Run the full correlation pipeline and return a CorrelationResult.

        Steps
        -----
        1. Apply each strategy (error-isolated).
        2. Infer root causes from correlations.
        3. Form thematic clusters.
        4. Synthesize engineering initiatives.

        Time: O(S*N + C + R + CL).  Memory: O(C + R).  I/O: 0.
        """
        start = time.monotonic()

        all_correlations: list[Correlation] = []
        applied: list[str] = []
        fired: list[str] = []
        skipped: list[str] = []

        for strategy in self._strategies:
            try:
                if not strategy.applies_to(context, dna, decisions):
                    skipped.append(strategy.strategy_id)
                    continue
                applied.append(strategy.strategy_id)
                corrs = strategy.correlate(context, dna, decisions)
                if corrs:
                    fired.append(strategy.strategy_id)
                    all_correlations.extend(corrs)
            except Exception:  # noqa: BLE001
                skipped.append(strategy.strategy_id)

        correlations = tuple(all_correlations)
        root_causes = self._infer_root_causes(correlations, context, dna, decisions)
        clusters = self._form_clusters(root_causes, correlations)
        initiatives = self._synthesize_initiatives(clusters, root_causes, correlations, decisions)

        elapsed_ms = (time.monotonic() - start) * 1000.0
        high_conf = sum(1 for c in correlations if c.is_high_confidence)
        metrics = CorrelationMetrics(
            correlations_found=len(correlations),
            root_causes_identified=len(root_causes),
            clusters_formed=len(clusters),
            initiatives_generated=len(initiatives),
            signals_consumed=sum(c.signal_count for c in correlations),
            decisions_consumed=len(decisions),
            strategies_applied=len(applied),
            strategies_fired=len(fired),
            strategies_skipped=len(skipped),
            high_confidence_correlations=high_conf,
            correlation_time_ms=round(elapsed_ms, 3),
        )
        return CorrelationResult(
            scan_id=context.scan_id,
            correlations=correlations,
            root_causes=root_causes,
            clusters=clusters,
            initiatives=initiatives,
            metrics=metrics,
            produced_at=datetime.now(UTC),
        )

    # ── Root cause inference ───────────────────────────────────────────────────

    def _infer_root_causes(
        self,
        correlations: tuple[Correlation, ...],
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> tuple[RootCause, ...]:
        """
        Infer root causes from groups of correlations.

        Maps correlation types → explanatory root cause narratives.
        Each root cause aggregates the IDs and evidence of its correlations.
        O(C) where C = number of correlations.
        """
        if not correlations:
            return ()

        by_type: dict[CorrelationType, list[Correlation]] = {}
        for c in correlations:
            by_type.setdefault(c.correlation_type, []).append(c)

        now = datetime.now(UTC)
        root_causes: list[RootCause] = []

        # ── Security concentration → Architecture Security Risk ────────────────
        if CorrelationType.SECURITY_CONCENTRATION in by_type:
            sec_corrs = by_type[CorrelationType.SECURITY_CONCENTRATION]
            owner_name = (
                dna.ownership_distribution[0].owner
                if dna and dna.ownership_distribution
                else "a single owner"
            )
            sec_score = dna.security_maturity.score if dna else 0.0
            ev = CorrelationEvidence.build(
                "correlation_ref",
                sec_corrs[0].correlation_id,
                f"security_concentration:{sec_score:.2f}",
                sec_corrs[0].confidence,
                "Security gap is concentrated in a single owner's knowledge domain.",
            )
            root_causes.append(RootCause.build(
                title=f"Security Architecture Risk: knowledge silo around '{owner_name}'",
                description=(
                    f"Root cause: Security responsibilities are concentrated in '{owner_name}'. "
                    f"Security maturity is {sec_score:.0%}. "
                    "The architecture lacks distributed security ownership. "
                    "This means security findings in this person's domain have no "
                    "backup reviewer or escalation path."
                ),
                correlation_ids=tuple(c.correlation_id for c in sec_corrs),
                evidence=(ev,),
                confidence=round(sec_corrs[0].confidence, 2),
                severity="high" if sec_score < 0.2 else "medium",
                tags=("security", "root-cause", "ownership"),
                produced_at=now,
            ))

        # ── Technical debt cluster → Deferred Maintenance Root Cause ──────────
        if CorrelationType.TECHNICAL_DEBT_CLUSTER in by_type:
            debt_corrs = by_type[CorrelationType.TECHNICAL_DEBT_CLUSTER]
            ev = CorrelationEvidence.build(
                "correlation_ref",
                debt_corrs[0].correlation_id,
                "technical_debt_cluster:active",
                debt_corrs[0].confidence,
                "Multiple quality indicators below threshold simultaneously.",
            )
            root_causes.append(RootCause.build(
                title="Deferred Maintenance: compound quality indicator degradation",
                description=(
                    "Root cause: Quality investment has been systematically deferred "
                    "across testing, documentation, and repository health dimensions. "
                    "This is not a random distribution of technical debt; the "
                    "co-occurrence of all three indicators below threshold suggests "
                    "either a fast-growth phase where quality gates were intentionally "
                    "skipped, or a resource constraint that has persisted over time."
                ),
                correlation_ids=tuple(c.correlation_id for c in debt_corrs),
                evidence=(ev,),
                confidence=round(debt_corrs[0].confidence, 2),
                severity="high",
                tags=("debt", "root-cause", "maintenance"),
                produced_at=now,
            ))

        # ── Architectural bottleneck → Architecture Design Risk ────────────────
        if CorrelationType.ARCHITECTURAL_BOTTLENECK in by_type:
            arch_corrs = by_type[CorrelationType.ARCHITECTURAL_BOTTLENECK]
            ev = CorrelationEvidence.build(
                "correlation_ref",
                arch_corrs[0].correlation_id,
                "architectural_bottleneck:active",
                arch_corrs[0].confidence,
                "Pattern hotspots and ownership concentration co-occur.",
            )
            root_causes.append(RootCause.build(
                title="Architecture Design Risk: bottleneck subsystem without distribution",
                description=(
                    "Root cause: A structural bottleneck exists in the repository "
                    "where pattern complexity concentrates in a hotspot area that is "
                    "also owned by a small number of engineers. "
                    "This is a latent risk: if the bottleneck grows (via feature "
                    "additions or security patches), the small owning team becomes "
                    "the deployment critical path."
                ),
                correlation_ids=tuple(c.correlation_id for c in arch_corrs),
                evidence=(ev,),
                confidence=round(arch_corrs[0].confidence, 2),
                severity="medium",
                tags=("architecture", "root-cause", "bottleneck"),
                produced_at=now,
            ))

        # ── Compliance risk → Governance Gap ──────────────────────────────────
        if CorrelationType.COMPLIANCE_RISK in by_type:
            comp_corrs = by_type[CorrelationType.COMPLIANCE_RISK]
            ev = CorrelationEvidence.build(
                "correlation_ref",
                comp_corrs[0].correlation_id,
                "compliance_risk:active",
                comp_corrs[0].confidence,
                "Security, testing, and documentation all below compliance threshold.",
            )
            root_causes.append(RootCause.build(
                title="Governance Gap: repository is not enterprise compliance-ready",
                description=(
                    "Root cause: The repository lacks the minimum controls required "
                    "for enterprise compliance (GDPR, SOC 2, ISO 27001, CRA, NIS2). "
                    "Security controls, test evidence, and documented processes are "
                    "all insufficient. This is a governance risk, not just a "
                    "technical debt issue — it affects the organization's ability "
                    "to pass audits and satisfy customer security questionnaires."
                ),
                correlation_ids=tuple(c.correlation_id for c in comp_corrs),
                evidence=(ev,),
                confidence=round(comp_corrs[0].confidence, 2),
                severity="critical",
                tags=("compliance", "root-cause", "governance"),
                produced_at=now,
            ))

        # ── Systemic risk → Organizational Risk ───────────────────────────────
        if CorrelationType.SYSTEMIC_RISK in by_type:
            sys_corrs = by_type[CorrelationType.SYSTEMIC_RISK]
            ev = CorrelationEvidence.build(
                "correlation_ref",
                sys_corrs[0].correlation_id,
                "systemic_risk:active",
                sys_corrs[0].confidence,
                "Multiple high-priority decisions co-existing.",
            )
            root_causes.append(RootCause.build(
                title="Organizational Risk: systemic distress across multiple dimensions",
                description=(
                    "Root cause: Multiple high-priority engineering issues co-exist "
                    "simultaneously. This is not coincidental — it reflects an "
                    "organizational pattern where engineering quality investments "
                    "are consistently deprioritized in favor of feature delivery. "
                    "The root cause is a process gap, not a technical gap: "
                    "quality gates are not enforced as part of the delivery process."
                ),
                correlation_ids=tuple(c.correlation_id for c in sys_corrs),
                evidence=(ev,),
                confidence=round(sys_corrs[0].confidence, 2),
                severity="critical",
                tags=("systemic", "root-cause", "organizational"),
                produced_at=now,
            ))

        return tuple(root_causes)

    # ── Cluster formation ──────────────────────────────────────────────────────

    def _form_clusters(
        self,
        root_causes: tuple[RootCause, ...],
        correlations: tuple[Correlation, ...],
    ) -> tuple[RootCauseCluster, ...]:
        """
        Group root causes into thematic clusters.

        Cluster themes:
        - Security cluster: SECURITY_CONCENTRATION + COMPLIANCE_RISK
        - Debt cluster:     TECHNICAL_DEBT + SYSTEMIC_RISK
        - Architecture:     ARCHITECTURAL_BOTTLENECK

        O(R) where R = root causes.
        """
        if not root_causes:
            return ()

        correlation_types = {c.correlation_type for c in correlations}
        clusters: list[RootCauseCluster] = []

        # ── Security & Compliance Cluster ──────────────────────────────────────
        security_rcs = [
            rc for rc in root_causes
            if any(t in rc.tags for t in ("security", "compliance"))
        ]
        if len(security_rcs) >= 1:
            dominant = (
                CorrelationType.COMPLIANCE_RISK
                if CorrelationType.COMPLIANCE_RISK in correlation_types
                else CorrelationType.SECURITY_CONCENTRATION
            )
            clusters.append(RootCauseCluster.build(
                title="Security & Compliance Risk Cluster",
                description=(
                    "Security and compliance root causes co-occur, indicating that "
                    "security controls, testing evidence, and documented processes "
                    "are all insufficient for enterprise deployment."
                ),
                root_cause_ids=tuple(rc.root_cause_id for rc in security_rcs),
                dominant_type=dominant,
                confidence=round(
                    sum(rc.confidence for rc in security_rcs) / len(security_rcs), 2
                ),
            ))

        # ── Technical Quality Cluster ──────────────────────────────────────────
        debt_rcs = [
            rc for rc in root_causes
            if any(t in rc.tags for t in ("debt", "maintenance", "systemic"))
        ]
        if len(debt_rcs) >= 1:
            clusters.append(RootCauseCluster.build(
                title="Technical Quality Cluster",
                description=(
                    "Technical debt and systemic quality root causes co-occur. "
                    "Testing, documentation, and repository health are all degraded. "
                    "A coordinated quality initiative is required."
                ),
                root_cause_ids=tuple(rc.root_cause_id for rc in debt_rcs),
                dominant_type=CorrelationType.TECHNICAL_DEBT_CLUSTER,
                confidence=round(
                    sum(rc.confidence for rc in debt_rcs) / len(debt_rcs), 2
                ),
            ))

        # ── Architectural Risk Cluster ─────────────────────────────────────────
        arch_rcs = [
            rc for rc in root_causes
            if "architecture" in rc.tags or "bottleneck" in rc.tags
        ]
        if len(arch_rcs) >= 1:
            clusters.append(RootCauseCluster.build(
                title="Architectural Risk Cluster",
                description=(
                    "Architectural bottleneck and ownership root causes co-occur. "
                    "Structural complexity is concentrated without adequate "
                    "distribution of knowledge or responsibility."
                ),
                root_cause_ids=tuple(rc.root_cause_id for rc in arch_rcs),
                dominant_type=CorrelationType.ARCHITECTURAL_BOTTLENECK,
                confidence=round(
                    sum(rc.confidence for rc in arch_rcs) / len(arch_rcs), 2
                ),
            ))

        return tuple(clusters)

    # ── Initiative synthesis ───────────────────────────────────────────────────

    def _synthesize_initiatives(
        self,
        clusters: tuple[RootCauseCluster, ...],
        root_causes: tuple[RootCause, ...],
        correlations: tuple[Correlation, ...],
        decisions: tuple["EngineeringDecision", ...],
    ) -> tuple[EngineeringInitiative, ...]:
        """
        Synthesize EngineeringInitiative objects from root cause clusters.

        One initiative per cluster, plus one cross-cluster initiative if
        multiple critical clusters co-exist.

        O(CL) where CL = clusters.
        """
        if not clusters:
            return ()

        now = datetime.now(UTC)
        initiatives: list[EngineeringInitiative] = []
        all_decision_ids = tuple(d.decision_id for d in decisions)

        for cluster in clusters:
            initiative = self._cluster_to_initiative(
                cluster, root_causes, correlations, all_decision_ids, now
            )
            if initiative:
                initiatives.append(initiative)

        # Cross-cluster "Repository Reliability Program" when >= 2 clusters
        if len(clusters) >= 2:
            all_rc_ids = tuple(rc_id for cls in clusters for rc_id in cls.root_cause_ids)
            all_cls_ids = tuple(cls.cluster_id for cls in clusters)
            ev = CorrelationEvidence.build(
                "correlation_ref",
                "cross_cluster",
                f"cluster_count:{len(clusters)}",
                0.95,
                f"{len(clusters)} risk clusters co-exist, indicating systemic need.",
            )
            initiatives.append(EngineeringInitiative.build(
                title="Repository Reliability Program",
                description=(
                    f"{len(clusters)} independent risk clusters were identified. "
                    "A Repository Reliability Program addresses all clusters under "
                    "a single coordinated engineering initiative with shared "
                    "executive sponsorship and unified metrics."
                ),
                priority=InitiativePriority.CRITICAL,
                root_cause_ids=all_rc_ids,
                cluster_ids=all_cls_ids,
                decision_ids=all_decision_ids,
                impacts=(
                    InitiativeImpact.build(
                        "reliability",
                        "Consolidated remediation of all identified risk clusters.",
                        "transformative",
                    ),
                    InitiativeImpact.build(
                        "velocity",
                        "Reduces engineering slowdowns caused by fragile, untested code.",
                        "significant",
                    ),
                ),
                effort="quarters",
                confidence=0.95,
                evidence=(ev,),
                tags=("program", "reliability", "cross-cluster"),
                produced_at=now,
            ))

        return tuple(initiatives)

    def _cluster_to_initiative(
        self,
        cluster: RootCauseCluster,
        root_causes: tuple[RootCause, ...],
        correlations: tuple[Correlation, ...],
        all_decision_ids: tuple[str, ...],
        now: datetime,
    ) -> EngineeringInitiative | None:
        """Map a single cluster to an EngineeringInitiative. O(1)."""
        ev = CorrelationEvidence.build(
            "correlation_ref",
            cluster.cluster_id,
            f"cluster:{cluster.dominant_type.value}",
            cluster.confidence,
            f"Root cause cluster '{cluster.title}' identified.",
        )
        if cluster.dominant_type in (
            CorrelationType.SECURITY_CONCENTRATION,
            CorrelationType.COMPLIANCE_RISK,
        ):
            return EngineeringInitiative.build(
                title="Security Hardening Initiative",
                description=(
                    "Address security maturity, distribute security ownership, "
                    "and establish compliance controls. "
                    "Targets: GDPR, SOC 2, ISO 27001, CRA, NIS2 readiness."
                ),
                priority=InitiativePriority.CRITICAL,
                root_cause_ids=cluster.root_cause_ids,
                cluster_ids=(cluster.cluster_id,),
                decision_ids=all_decision_ids,
                impacts=(
                    InitiativeImpact.build(
                        "security",
                        "Addresses concentrated security vulnerabilities and knowledge silos.",
                        "transformative",
                    ),
                    InitiativeImpact.build(
                        "compliance",
                        "Establishes baseline security controls required for enterprise audits.",
                        "significant",
                    ),
                ),
                effort="months",
                confidence=cluster.confidence,
                evidence=(ev,),
                tags=("security", "compliance", "hardening"),
                produced_at=now,
            )
        elif cluster.dominant_type == CorrelationType.TECHNICAL_DEBT_CLUSTER:
            return EngineeringInitiative.build(
                title="Engineering Maturity Initiative",
                description=(
                    "Systematically increase testing coverage, improve documentation, "
                    "and restore repository health. "
                    "Targets: 30%+ test coverage, documented public APIs, "
                    "health score > 7/10."
                ),
                priority=InitiativePriority.HIGH,
                root_cause_ids=cluster.root_cause_ids,
                cluster_ids=(cluster.cluster_id,),
                decision_ids=all_decision_ids,
                impacts=(
                    InitiativeImpact.build(
                        "quality",
                        "Raises testing, documentation, and health metrics above threshold.",
                        "significant",
                    ),
                    InitiativeImpact.build(
                        "maintainability",
                        "Reduces regression risk and speeds up future development.",
                        "significant",
                    ),
                ),
                effort="months",
                confidence=cluster.confidence,
                evidence=(ev,),
                tags=("quality", "testing", "documentation", "maturity"),
                produced_at=now,
            )
        elif cluster.dominant_type == CorrelationType.ARCHITECTURAL_BOTTLENECK:
            return EngineeringInitiative.build(
                title="Architecture Modernization Initiative",
                description=(
                    "Distribute architectural complexity, reduce bottleneck "
                    "subsystems, and spread code ownership. "
                    "Targets: No single owner > 40%, eliminate pattern hotspots."
                ),
                priority=InitiativePriority.HIGH,
                root_cause_ids=cluster.root_cause_ids,
                cluster_ids=(cluster.cluster_id,),
                decision_ids=all_decision_ids,
                impacts=(
                    InitiativeImpact.build(
                        "reliability",
                        "Reduces deployment risk from architectural bottlenecks.",
                        "significant",
                    ),
                    InitiativeImpact.build(
                        "velocity",
                        "Enables parallel development by distributing ownership.",
                        "moderate",
                    ),
                ),
                effort="quarters",
                confidence=cluster.confidence,
                evidence=(ev,),
                tags=("architecture", "ownership", "distribution"),
                produced_at=now,
            )
        # Generic initiative for any other cluster type
        return EngineeringInitiative.build(
            title=f"Engineering Initiative: {cluster.title}",
            description=(
                f"Address root causes identified in cluster '{cluster.title}'. "
                f"Dominant risk type: {cluster.dominant_type.value}."
            ),
            priority=InitiativePriority.MEDIUM,
            root_cause_ids=cluster.root_cause_ids,
            cluster_ids=(cluster.cluster_id,),
            decision_ids=all_decision_ids,
            impacts=(
                InitiativeImpact.build(
                    "quality",
                    "Addresses identified engineering risks.",
                    "moderate",
                ),
            ),
            effort="months",
            confidence=cluster.confidence,
            evidence=(ev,),
            produced_at=now,
        )
