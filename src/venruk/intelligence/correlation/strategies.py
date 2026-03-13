"""
GA-6B Correlation Strategies — deterministic multi-signal correlation.

Each CorrelationStrategy combines multiple signals from:
  - EngineeringKnowledgeContext (entities, observations, relationships)
  - RepositoryDNA (maturity scores, ownership, health)
  - EngineeringDecision[] from GA-6A (existing reasoning decisions)

No AI, no LLMs, no embeddings.
All strategies are deterministic and fully explainable.
All strategies are O(N). Zero I/O. No repository traversal.

Concrete strategies
-------------------
BusFactorSecurityStrategy     Owner concentration + security gap → SECURITY_CONCENTRATION
TechnicalDebtClusterStrategy  Testing + docs + health gaps → TECHNICAL_DEBT_CLUSTER
ArchitecturalRiskStrategy     Pattern hotspots + ownership + arch decisions → ARCHITECTURAL_BOTTLENECK
ComplianceRiskStrategy        Security + testing + docs all low → COMPLIANCE_RISK
SystemicRiskStrategy          >= 4 HIGH+ decisions → SYSTEMIC_RISK

DEFAULT_STRATEGIES is the canonical list used by CorrelationEngine.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.correlation.models import (
    Correlation,
    CorrelationEvidence,
    CorrelationType,
)
from venruk.intelligence.reasoning.models import DecisionPriority, DecisionType

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
    from venruk.intelligence.reasoning.models import EngineeringDecision
    from venruk.intelligence.repository.dna import RepositoryDNA


# ── Thresholds (auditable constants) ──────────────────────────────────────────

SECURITY_OWNER_RISK_THRESHOLD: float = 0.60     # owner fraction
SECURITY_MATURITY_LOW: float = 0.40             # security maturity score
TESTING_DEBT_THRESHOLD: float = 0.30            # testing maturity score
DOC_DEBT_THRESHOLD: float = 0.20                # doc maturity score
HEALTH_DEBT_THRESHOLD: float = 6.0              # health score out of 10
COMPLIANCE_SECURITY_THRESHOLD: float = 0.50     # all three maturities
SYSTEMIC_DECISION_COUNT: int = 4                # min decisions to fire systemic rule
ARCHITECTURAL_OBS_THRESHOLD: int = 2            # pattern observations to fire arch risk


# ── Abstract base ──────────────────────────────────────────────────────────────

class CorrelationStrategy(ABC):
    """
    Abstract base for all deterministic correlation strategies.

    Stateless, pure function of its inputs.
    No global state.  No side effects.  No I/O.
    """
    strategy_id: str = "strategy.base"
    strategy_version: str = "1.0"
    description: str = ""

    @abstractmethod
    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        """Return True if this strategy can evaluate the given inputs."""

    @abstractmethod
    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        """Evaluate and return zero or more Correlation objects. O(N). No I/O."""

    def _now(self) -> datetime:
        return datetime.now(UTC)


# ── Strategy 1: Bus Factor + Security Concentration ───────────────────────────

class BusFactorSecurityStrategy(CorrelationStrategy):
    """
    Correlates owner concentration with a security maturity gap.

    Signals:
    - GA-6A BUS_FACTOR_WARNING decision
    - GA-6A SECURITY_RECOMMENDATION decision
    OR
    - DNA: top owner fraction > 0.60 AND security maturity < 0.40

    When a single person owns most of the codebase AND security maturity
    is low, the security risk is concentrated in a single knowledge domain.
    This is more dangerous than either signal alone.
    """
    strategy_id: str = "strategy.bus_factor_security"
    strategy_version: str = "1.0"
    description: str = (
        "Correlates owner concentration with security gap. "
        "Bus-factor + low security = security knowledge silo."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        return dna is not None

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        if dna is None:
            return []
        owner_dist = dna.ownership_distribution
        if not owner_dist:
            return []
        top_frac = owner_dist[0].fraction
        sec_score = dna.security_maturity.score
        if top_frac <= SECURITY_OWNER_RISK_THRESHOLD or sec_score >= SECURITY_MATURITY_LOW:
            return []

        bus_decs = [d for d in decisions if d.decision_type == DecisionType.BUS_FACTOR_WARNING]
        sec_decs = [d for d in decisions if d.decision_type == DecisionType.SECURITY_RECOMMENDATION]

        owner_ev = CorrelationEvidence.build(
            "ownership_analysis",
            referenced_id=context.scan_id,
            value=f"top_owner:{top_frac:.0%}",
            confidence=1.0,
            description=f"Top owner '{owner_dist[0].owner}' holds {top_frac:.0%} of findings.",
        )
        sec_ev = CorrelationEvidence.build(
            "maturity_score",
            referenced_id=context.scan_id,
            value=f"security_maturity:{sec_score:.2f}",
            confidence=1.0,
            description=f"Security maturity: {dna.security_maturity.level} ({sec_score:.0%})",
        )
        signals = (owner_ev, sec_ev)
        dec_ids = tuple(d.decision_id for d in bus_decs + sec_decs)
        confidence = round(top_frac * (1.0 - sec_score), 2)

        return [Correlation.build(
            CorrelationType.SECURITY_CONCENTRATION,
            title="Security Risk Concentrated in Single Owner",
            description=(
                f"Owner '{owner_dist[0].owner}' holds {top_frac:.0%} of the codebase "
                f"while security maturity is only {sec_score:.0%} ({dna.security_maturity.level}). "
                "Security vulnerabilities are concentrated in a single person's "
                "knowledge domain, creating a compounded risk: any absence of this "
                "person leaves security findings unaddressed."
            ),
            confidence=max(confidence, 0.1),
            strategy_id=self.strategy_id,
            signals=signals,
            decision_ids=dec_ids,
            tags=("security", "bus-factor", "ownership", "concentration"),
            produced_at=self._now(),
        )]


# ── Strategy 2: Technical Debt Cluster ────────────────────────────────────────

class TechnicalDebtClusterStrategy(CorrelationStrategy):
    """
    Correlates weak testing + documentation gap + health decline into a
    compound technical debt cluster.

    When all three indicators are simultaneously low, the debt is systemic
    rather than isolated, indicating deferred maintenance across dimensions.
    """
    strategy_id: str = "strategy.technical_debt_cluster"
    strategy_version: str = "1.0"
    description: str = (
        "Detects compound technical debt: weak testing + documentation gap "
        "+ health decline co-occurring simultaneously."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        return dna is not None

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        if dna is None:
            return []
        t_score = dna.testing_maturity.score
        d_score = dna.documentation_maturity.score
        h_score = dna.repository_health_score

        failing = sum([
            t_score < TESTING_DEBT_THRESHOLD,
            d_score < DOC_DEBT_THRESHOLD,
            h_score < HEALTH_DEBT_THRESHOLD,
        ])
        if failing < 2:
            return []

        signals = []
        if t_score < TESTING_DEBT_THRESHOLD:
            signals.append(CorrelationEvidence.build(
                "maturity_score", context.scan_id,
                f"testing:{t_score:.2f}", 1.0,
                f"Testing maturity {t_score:.0%} < threshold {TESTING_DEBT_THRESHOLD:.0%}",
            ))
        if d_score < DOC_DEBT_THRESHOLD:
            signals.append(CorrelationEvidence.build(
                "maturity_score", context.scan_id,
                f"docs:{d_score:.2f}", 1.0,
                f"Documentation maturity {d_score:.0%} < threshold {DOC_DEBT_THRESHOLD:.0%}",
            ))
        if h_score < HEALTH_DEBT_THRESHOLD:
            signals.append(CorrelationEvidence.build(
                "dna_characteristic", context.scan_id,
                f"health:{h_score:.1f}/10", 0.9,
                f"Health score {h_score:.1f}/10 < threshold {HEALTH_DEBT_THRESHOLD}",
            ))

        test_decs = [d for d in decisions if d.decision_type == DecisionType.TESTING_RECOMMENDATION]
        doc_decs = [d for d in decisions if d.decision_type == DecisionType.DOCUMENTATION_RECOMMENDATION]
        maint_decs = [d for d in decisions if d.decision_type == DecisionType.MAINTENANCE_RECOMMENDATION]
        dec_ids = tuple(d.decision_id for d in test_decs + doc_decs + maint_decs)
        confidence = round(failing / 3.0, 2)

        return [Correlation.build(
            CorrelationType.TECHNICAL_DEBT_CLUSTER,
            title=f"Compound Technical Debt ({failing}/3 indicators)",
            description=(
                f"{failing} out of 3 quality indicators are below threshold: "
                f"testing={t_score:.0%}, documentation={d_score:.0%}, "
                f"health={h_score:.1f}/10. "
                "This pattern indicates systemic deferred maintenance across multiple "
                "quality dimensions simultaneously. Isolated fixes are insufficient; "
                "a coordinated quality initiative is required."
            ),
            confidence=confidence,
            strategy_id=self.strategy_id,
            signals=tuple(signals),
            decision_ids=dec_ids,
            tags=("debt", "quality", "systemic", "testing", "documentation"),
            produced_at=self._now(),
        )]


# ── Strategy 3: Architectural Risk ────────────────────────────────────────────

class ArchitecturalRiskStrategy(CorrelationStrategy):
    """
    Correlates pattern hotspots with owner concentration and architectural
    decisions into an architectural bottleneck signal.

    Pattern observations + single owner + architectural decisions = a
    structural bottleneck where one person owns a complex, hotspot-dense
    area of the codebase.
    """
    strategy_id: str = "strategy.architectural_risk"
    strategy_version: str = "1.0"
    description: str = (
        "Correlates pattern hotspots + owner concentration + architectural "
        "decisions into an architectural bottleneck signal."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        arch_decs = [
            d for d in decisions
            if d.decision_type == DecisionType.ARCHITECTURAL_RECOMMENDATION
        ]
        return context.observation_count > 0 or len(arch_decs) >= 1

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        arch_decs = [
            d for d in decisions
            if d.decision_type == DecisionType.ARCHITECTURAL_RECOMMENDATION
        ]
        bus_decs = [
            d for d in decisions
            if d.decision_type == DecisionType.BUS_FACTOR_WARNING
        ]
        pattern_obs_count = sum(
            1 for obs in context.registry.all_observations()
            if obs.kind in ("pattern", "structural", "knowledge")
        )
        if not arch_decs or (pattern_obs_count < ARCHITECTURAL_OBS_THRESHOLD and not bus_decs):
            return []

        signals = [
            CorrelationEvidence.build(
                "observation_ref", context.scan_id,
                f"pattern_observations:{pattern_obs_count}",
                0.85,
                f"{pattern_obs_count} structural pattern observations detected.",
            )
        ]
        if bus_decs:
            signals.append(CorrelationEvidence.build(
                "decision", bus_decs[0].decision_id,
                "bus_factor_warning:active", 1.0,
                "Owner concentration warning is active.",
            ))
        if arch_decs:
            signals.append(CorrelationEvidence.build(
                "decision", arch_decs[0].decision_id,
                "architectural_recommendation:active", 1.0,
                "Architectural recommendation is active.",
            ))

        all_dec_ids = tuple(d.decision_id for d in arch_decs + bus_decs)
        has_owner = dna is not None and dna.ownership_distribution and \
            dna.ownership_distribution[0].fraction > 0.5
        confidence = 0.7 + (0.15 if has_owner else 0.0) + (0.1 if pattern_obs_count >= 3 else 0.0)

        return [Correlation.build(
            CorrelationType.ARCHITECTURAL_BOTTLENECK,
            title=f"Architectural Bottleneck: {pattern_obs_count} patterns + ownership risk",
            description=(
                f"{pattern_obs_count} structural pattern observations co-occur with "
                f"{len(arch_decs)} architectural recommendation(s) "
                f"{'and owner concentration risk ' if has_owner else ''}"
                "indicating an architectural bottleneck. The complexity is "
                "concentrated in a hotspot area without adequate distribution "
                "of knowledge or responsibility."
            ),
            confidence=round(min(confidence, 1.0), 2),
            strategy_id=self.strategy_id,
            signals=tuple(signals),
            decision_ids=all_dec_ids,
            tags=("architecture", "bottleneck", "patterns", "structural"),
            produced_at=self._now(),
        )]


# ── Strategy 4: Compliance Risk ────────────────────────────────────────────────

class ComplianceRiskStrategy(CorrelationStrategy):
    """
    Detects compliance readiness gap when security, testing, and documentation
    are all simultaneously below enterprise thresholds.

    GDPR, SOC 2, ISO 27001, CRA, NIS2, DORA all require: security controls,
    audit trails, test evidence, and documented processes. When all three
    indicators are low, the repository is not compliance-ready.
    """
    strategy_id: str = "strategy.compliance_risk"
    strategy_version: str = "1.0"
    description: str = (
        "Detects compliance readiness gap: security + testing + docs "
        "all below enterprise thresholds (GDPR, SOC2, ISO27001, CRA, NIS2)."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        return dna is not None

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        if dna is None:
            return []
        s_score = dna.security_maturity.score
        t_score = dna.testing_maturity.score
        d_score = dna.documentation_maturity.score
        if not (
            s_score < COMPLIANCE_SECURITY_THRESHOLD
            and t_score < COMPLIANCE_SECURITY_THRESHOLD
            and d_score < COMPLIANCE_SECURITY_THRESHOLD
        ):
            return []

        signals = (
            CorrelationEvidence.build(
                "maturity_score", context.scan_id,
                f"security:{s_score:.2f}", 1.0,
                f"Security maturity {s_score:.0%} < compliance threshold {COMPLIANCE_SECURITY_THRESHOLD:.0%}",
            ),
            CorrelationEvidence.build(
                "maturity_score", context.scan_id,
                f"testing:{t_score:.2f}", 1.0,
                f"Testing maturity {t_score:.0%} < compliance threshold",
            ),
            CorrelationEvidence.build(
                "maturity_score", context.scan_id,
                f"docs:{d_score:.2f}", 1.0,
                f"Documentation maturity {d_score:.0%} < compliance threshold",
            ),
        )
        sec_decs = [d for d in decisions if d.decision_type == DecisionType.SECURITY_RECOMMENDATION]
        test_decs = [d for d in decisions if d.decision_type == DecisionType.TESTING_RECOMMENDATION]
        doc_decs = [d for d in decisions if d.decision_type == DecisionType.DOCUMENTATION_RECOMMENDATION]
        dec_ids = tuple(d.decision_id for d in sec_decs + test_decs + doc_decs)
        avg = (s_score + t_score + d_score) / 3.0
        confidence = round(1.0 - avg, 2)

        return [Correlation.build(
            CorrelationType.COMPLIANCE_RISK,
            title="Compliance Readiness Gap: Security + Testing + Documentation below threshold",
            description=(
                f"Security ({s_score:.0%}), testing ({t_score:.0%}), and documentation "
                f"({d_score:.0%}) maturity are all below the compliance threshold "
                f"({COMPLIANCE_SECURITY_THRESHOLD:.0%}). "
                "This repository is not ready for GDPR, SOC 2, ISO 27001, CRA, NIS2, "
                "or DORA audits. All three dimensions must be addressed in a "
                "coordinated compliance initiative."
            ),
            confidence=max(confidence, 0.1),
            strategy_id=self.strategy_id,
            signals=signals,
            decision_ids=dec_ids,
            tags=("compliance", "gdpr", "soc2", "iso27001", "cra", "nis2"),
            produced_at=self._now(),
        )]


# ── Strategy 5: Systemic Risk ──────────────────────────────────────────────────

class SystemicRiskStrategy(CorrelationStrategy):
    """
    Detects systemic risk when a large number of high-priority decisions
    co-exist from GA-6A reasoning.

    When >= SYSTEMIC_DECISION_COUNT decisions at HIGH or above priority
    all fire simultaneously, this is not random noise — it is a signal
    that the repository is in systemic distress across multiple dimensions.
    """
    strategy_id: str = "strategy.systemic_risk"
    strategy_version: str = "1.0"
    description: str = (
        f"Detects systemic risk when >= {SYSTEMIC_DECISION_COUNT} "
        "HIGH+ priority decisions co-exist."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> bool:
        return len(decisions) >= SYSTEMIC_DECISION_COUNT

    def correlate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
        decisions: tuple["EngineeringDecision", ...],
    ) -> list[Correlation]:
        high_plus = [
            d for d in decisions
            if d.priority in (DecisionPriority.CRITICAL, DecisionPriority.HIGH)
        ]
        if len(high_plus) < SYSTEMIC_DECISION_COUNT:
            return []

        signals = tuple(
            CorrelationEvidence.build(
                "decision", d.decision_id,
                f"{d.decision_type.value}:{d.priority.value}",
                1.0,
                f"Decision '{d.title}' at {d.priority.value} priority.",
            )
            for d in high_plus
        )
        # Unique decision types for richer description
        types = sorted({d.decision_type.value for d in high_plus})
        confidence = min(0.5 + len(high_plus) * 0.05, 1.0)

        return [Correlation.build(
            CorrelationType.SYSTEMIC_RISK,
            title=f"Systemic Risk: {len(high_plus)} high-priority issues co-exist",
            description=(
                f"{len(high_plus)} high-priority or critical engineering decisions "
                f"are active simultaneously across {len(types)} dimension(s): "
                f"{', '.join(types)}. "
                "This pattern indicates the repository is in systemic distress. "
                "Individual fixes will be insufficient; a coordinated engineering "
                "program with executive sponsorship is required."
            ),
            confidence=round(confidence, 2),
            strategy_id=self.strategy_id,
            signals=signals,
            decision_ids=tuple(d.decision_id for d in high_plus),
            tags=("systemic", "critical", "multi-dimensional"),
            produced_at=self._now(),
        )]


# ── Default strategy registry ─────────────────────────────────────────────────

DEFAULT_STRATEGIES: tuple[CorrelationStrategy, ...] = (
    BusFactorSecurityStrategy(),
    TechnicalDebtClusterStrategy(),
    ArchitecturalRiskStrategy(),
    ComplianceRiskStrategy(),
    SystemicRiskStrategy(),
)
