"""
Engineering Reasoning Rules — GA-6A.

All rules are deterministic, explainable, and O(N) over indexed knowledge.

ReasoningRule (ABC)
    The abstract base class all rules implement.

Concrete rules
--------------
OwnerConcentrationRule      Bus-factor warning when top owner > threshold.
WeakTestingMaturityRule     Testing recommendation when maturity low.
DocumentationGapRule        Documentation recommendation when coverage low.
RepositoryHealthRule        Maintenance recommendation when health low.
SecurityMaturityRule        Security recommendation when sec maturity low.
PatternHotspotRule          Architectural recommendation from pattern signals.

Design contracts
----------------
No AI, no LLMs, no embeddings.
All reasoning is deterministic and explainable.
Rules consume EngineeringKnowledgeContext and optional RepositoryDNA.
Rules never access the filesystem, network, or AST.
Rules are O(N) over indexed data.

DEFAULT_RULES is the canonical list used by ReasoningEngine by default.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from venruk.intelligence.reasoning.models import (
    DecisionConfidence,
    DecisionEvidence,
    DecisionPriority,
    DecisionType,
    EngineeringAction,
    EngineeringDecision,
)

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
    from venruk.intelligence.repository.dna import RepositoryDNA


# ── Thresholds (module-level constants — easy to audit) ───────────────────────

OWNER_CONCENTRATION_HIGH: float = 0.80   # > 80% → CRITICAL bus factor
OWNER_CONCENTRATION_MEDIUM: float = 0.60  # > 60% → HIGH bus factor
TESTING_MATURITY_HIGH_RISK: float = 0.10  # < 10% → HIGH priority
TESTING_MATURITY_MEDIUM_RISK: float = 0.30  # < 30% → MEDIUM priority
DOC_MATURITY_THRESHOLD: float = 0.15      # < 15% → documentation gap
HEALTH_SCORE_CRITICAL: float = 3.0        # < 3.0 → CRITICAL maintenance
HEALTH_SCORE_LOW: float = 5.0             # < 5.0 → MEDIUM maintenance
SECURITY_MATURITY_THRESHOLD: float = 0.40  # < 0.4 → security recommendation
PATTERN_HOTSPOT_OBS_COUNT: int = 3         # >= 3 pattern observations → hotspot


# ── Abstract base ─────────────────────────────────────────────────────────────

class ReasoningRule(ABC):
    """
    Abstract base for all deterministic reasoning rules.

    Each rule is a stateless, pure function of its inputs.
    No global state.  No side effects.  No I/O.

    Subclasses must define:
        rule_id:      unique, stable rule identifier.
        rule_version: version of this rule's logic.
        description:  human-readable purpose.
    """
    rule_id: str = "rule.base"
    rule_version: str = "1.0"
    description: str = ""

    @abstractmethod
    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        """Return True if this rule can evaluate the given context."""

    @abstractmethod
    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        """
        Evaluate the rule and return zero or more decisions.
        Must be O(N) over indexed knowledge. No I/O.
        """

    def _now(self) -> datetime:
        return datetime.now(UTC)


# ── Rule 1: Owner Concentration ───────────────────────────────────────────────

class OwnerConcentrationRule(ReasoningRule):
    """
    Bus-factor warning when one owner holds a disproportionate share.

    Signals: RepositoryDNA.ownership_distribution
    Fires when: top owner fraction > OWNER_CONCENTRATION_MEDIUM (0.60)
    Decision type: BUS_FACTOR_WARNING
    """
    rule_id: str = "rule.owner_concentration"
    rule_version: str = "1.0"
    description: str = (
        "Detects single-owner concentration risk (bus-factor). "
        "Fires when top owner holds > 60% of findings."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return dna is not None and len(dna.ownership_distribution) > 0

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        if dna is None or not dna.ownership_distribution:
            return []
        top = dna.ownership_distribution[0]
        frac = top.fraction
        if frac <= OWNER_CONCENTRATION_MEDIUM:
            return []
        priority = (
            DecisionPriority.CRITICAL if frac > OWNER_CONCENTRATION_HIGH
            else DecisionPriority.HIGH
        )
        pct = round(frac * 100, 1)
        ev = DecisionEvidence.build(
            "ownership_analysis",
            referenced_id=context.scan_id,
            value=f"{top.owner}:{pct}%",
            confidence=1.0,
            description=f"Owner '{top.owner}' holds {pct}% of findings.",
        )
        action = EngineeringAction.build(
            title=f"Distribute ownership from '{top.owner}'",
            description=(
                f"Assign code ownership to at least 2 additional engineers "
                f"to reduce bus-factor risk. Current concentration: {pct}%."
            ),
            action_type="review_ownership",
            effort="medium",
            priority=priority,
        )
        decision = EngineeringDecision.build(
            decision_type=DecisionType.BUS_FACTOR_WARNING,
            title=f"Bus-Factor Risk: '{top.owner}' owns {pct}% of codebase",
            description=(
                f"Owner '{top.owner}' is responsible for {pct}% of all findings. "
                f"This creates a single point of failure (bus-factor risk). "
                f"Recommended: distribute ownership to reduce dependency."
            ),
            priority=priority,
            confidence=DecisionConfidence.from_score(1.0, evidence_count=1),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("bus-factor", "ownership", "risk"),
            produced_at=self._now(),
        )
        return [decision]


# ── Rule 2: Weak Testing Maturity ─────────────────────────────────────────────

class WeakTestingMaturityRule(ReasoningRule):
    """
    Testing recommendation when repository testing maturity is low.

    Signals: RepositoryDNA.testing_maturity.score
    Fires when: score < TESTING_MATURITY_MEDIUM_RISK (0.30)
    Decision type: TESTING_RECOMMENDATION
    """
    rule_id: str = "rule.weak_testing_maturity"
    rule_version: str = "1.0"
    description: str = (
        "Recommends testing investment when testing maturity score < 0.30."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return dna is not None

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        if dna is None or dna.testing_maturity.score >= TESTING_MATURITY_MEDIUM_RISK:
            return []
        score = dna.testing_maturity.score
        priority = (
            DecisionPriority.HIGH if score < TESTING_MATURITY_HIGH_RISK
            else DecisionPriority.MEDIUM
        )
        pct = round(score * 100, 1)
        ev = DecisionEvidence.build(
            "maturity_score",
            referenced_id=context.scan_id,
            value=f"testing_maturity:{score:.3f}",
            confidence=1.0,
            description=f"Testing maturity score: {score:.3f} ({dna.testing_maturity.level})",
        )
        action = EngineeringAction.build(
            title="Increase test coverage",
            description=(
                f"Current testing maturity is {dna.testing_maturity.level} ({pct}%). "
                "Add unit tests, integration tests, and ensure test files are "
                "co-located with source modules. Target > 30% test file fraction."
            ),
            action_type="add_tests",
            effort="high",
            priority=priority,
        )
        return [EngineeringDecision.build(
            decision_type=DecisionType.TESTING_RECOMMENDATION,
            title=f"Low Testing Maturity: {dna.testing_maturity.level} ({pct}%)",
            description=(
                f"Testing maturity score is {score:.3f}, indicating "
                f"{dna.testing_maturity.level} test coverage. "
                "This increases the risk of regressions and reduces "
                "developer confidence in refactoring."
            ),
            priority=priority,
            confidence=DecisionConfidence.from_score(0.95, evidence_count=1),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("testing", "quality", "maturity"),
            produced_at=self._now(),
        )]


# ── Rule 3: Documentation Gap ─────────────────────────────────────────────────

class DocumentationGapRule(ReasoningRule):
    """
    Documentation recommendation when documentation maturity is low.

    Signals: RepositoryDNA.documentation_maturity.score
    Fires when: score < DOC_MATURITY_THRESHOLD (0.15)
    Decision type: DOCUMENTATION_RECOMMENDATION
    """
    rule_id: str = "rule.documentation_gap"
    rule_version: str = "1.0"
    description: str = (
        "Recommends documentation investment when doc maturity score < 0.15."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return dna is not None

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        if dna is None or dna.documentation_maturity.score >= DOC_MATURITY_THRESHOLD:
            return []
        score = dna.documentation_maturity.score
        ev = DecisionEvidence.build(
            "maturity_score",
            referenced_id=context.scan_id,
            value=f"doc_maturity:{score:.3f}",
            confidence=1.0,
            description=f"Documentation maturity: {score:.3f} ({dna.documentation_maturity.level})",
        )
        action = EngineeringAction.build(
            title="Add README and inline documentation",
            description=(
                "Add README.md files to top-level modules, document public APIs, "
                "and create architecture decision records (ADRs) for key design choices."
            ),
            action_type="add_docs",
            effort="medium",
            priority=DecisionPriority.MEDIUM,
        )
        return [EngineeringDecision.build(
            decision_type=DecisionType.DOCUMENTATION_RECOMMENDATION,
            title=f"Documentation Gap: {dna.documentation_maturity.level} maturity",
            description=(
                f"Documentation maturity score is {score:.3f}. "
                "The repository lacks sufficient documentation for onboarding, "
                "knowledge transfer, and long-term maintainability."
            ),
            priority=DecisionPriority.MEDIUM,
            confidence=DecisionConfidence.from_score(0.90, evidence_count=1),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("documentation", "maturity", "knowledge-transfer"),
            produced_at=self._now(),
        )]


# ── Rule 4: Repository Health ─────────────────────────────────────────────────

class RepositoryHealthRule(ReasoningRule):
    """
    Maintenance recommendation when composite repository health is low.

    Signals: RepositoryDNA.repository_health_score (0.0-10.0)
    Fires when: score < HEALTH_SCORE_LOW (5.0)
    Decision type: MAINTENANCE_RECOMMENDATION
    """
    rule_id: str = "rule.repository_health"
    rule_version: str = "1.0"
    description: str = (
        "Recommends maintenance investment when health score < 5.0/10."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return dna is not None

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        if dna is None or dna.repository_health_score >= HEALTH_SCORE_LOW:
            return []
        score = dna.repository_health_score
        priority = (
            DecisionPriority.CRITICAL if score < HEALTH_SCORE_CRITICAL
            else DecisionPriority.MEDIUM
        )
        grade = dna.health_grade()
        ev = DecisionEvidence.build(
            "dna_characteristic",
            referenced_id=context.scan_id,
            value=f"health_score:{score:.2f}/10.0",
            confidence=0.9,
            description=f"Repository health score: {score:.2f}/10.0 (Grade {grade})",
        )
        action = EngineeringAction.build(
            title=f"Improve repository health (current: {score:.1f}/10, Grade {grade})",
            description=(
                f"Repository health score is {score:.2f}/10 (Grade {grade}). "
                "Address testing gaps (20% weight), security findings (30%), "
                "documentation coverage (10%), ownership distribution (20%), "
                "and finding density (20%)."
            ),
            action_type="architectural_change",
            effort="high",
            priority=priority,
        )
        return [EngineeringDecision.build(
            decision_type=DecisionType.MAINTENANCE_RECOMMENDATION,
            title=f"Repository Health Degraded: {score:.1f}/10 (Grade {grade})",
            description=(
                f"Composite repository health score is {score:.2f}/10.0 (Grade {grade}). "
                "This composite score reflects testing coverage, security posture, "
                "documentation quality, ownership distribution, and finding density. "
                "Immediate maintenance investment recommended."
            ),
            priority=priority,
            confidence=DecisionConfidence.from_score(0.9, evidence_count=1),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("health", "maintenance", "quality"),
            produced_at=self._now(),
        )]


# ── Rule 5: Security Maturity ─────────────────────────────────────────────────

class SecurityMaturityRule(ReasoningRule):
    """
    Security recommendation when security maturity is insufficient.

    Signals: RepositoryDNA.security_maturity.score
    Fires when: score < SECURITY_MATURITY_THRESHOLD (0.40)
    Decision type: SECURITY_RECOMMENDATION
    """
    rule_id: str = "rule.security_maturity"
    rule_version: str = "1.0"
    description: str = (
        "Recommends security investment when security maturity score < 0.40."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return dna is not None

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        if dna is None or dna.security_maturity.score >= SECURITY_MATURITY_THRESHOLD:
            return []
        score = dna.security_maturity.score
        level = dna.security_maturity.level
        priority = (
            DecisionPriority.HIGH if score < 0.2
            else DecisionPriority.MEDIUM
        )
        ev = DecisionEvidence.build(
            "maturity_score",
            referenced_id=context.scan_id,
            value=f"security_maturity:{score:.3f}",
            confidence=1.0,
            description=f"Security maturity: {score:.3f} ({level})",
        )
        action = EngineeringAction.build(
            title="Conduct security review and address vulnerabilities",
            description=(
                "Review security findings, prioritize critical vulnerabilities, "
                "add SAST scanning to CI pipeline, and establish a security "
                "review process for all PRs."
            ),
            action_type="security_fix",
            effort="high",
            priority=priority,
        )
        return [EngineeringDecision.build(
            decision_type=DecisionType.SECURITY_RECOMMENDATION,
            title=f"Security Maturity Gap: {level} ({round(score*100, 1)}%)",
            description=(
                f"Security maturity score is {score:.3f} ({level}). "
                "The repository has insufficient security scanning coverage. "
                "Security findings should be addressed and security gates added "
                "to the development pipeline."
            ),
            priority=priority,
            confidence=DecisionConfidence.from_score(0.95, evidence_count=1),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("security", "maturity", "vulnerability"),
            produced_at=self._now(),
        )]


# ── Rule 6: Pattern Hotspot ───────────────────────────────────────────────────

class PatternHotspotRule(ReasoningRule):
    """
    Architectural recommendation when pattern observations signal hotspots.

    Signals: KnowledgeRegistry observations with kind="pattern" or "structural"
    Fires when: >= PATTERN_HOTSPOT_OBS_COUNT (3) pattern observations exist.
    Decision type: ARCHITECTURAL_RECOMMENDATION
    """
    rule_id: str = "rule.pattern_hotspot"
    rule_version: str = "1.0"
    description: str = (
        "Detects structural pattern hotspots from knowledge observations. "
        f"Fires when >= {PATTERN_HOTSPOT_OBS_COUNT} pattern-type observations exist."
    )

    def applies_to(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> bool:
        return context.observation_count > 0

    def evaluate(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None",
    ) -> list[EngineeringDecision]:
        pattern_obs = [
            obs for obs in context.registry.all_observations()
            if obs.kind in ("pattern", "structural", "knowledge")
        ]
        if len(pattern_obs) < PATTERN_HOTSPOT_OBS_COUNT:
            return []
        count = len(pattern_obs)
        ev = DecisionEvidence.build(
            "pattern_ref",
            referenced_id=context.scan_id,
            value=f"pattern_observations:{count}",
            confidence=0.85,
            description=f"{count} structural pattern observations detected in the repository.",
        )
        action = EngineeringAction.build(
            title=f"Review {count} structural patterns with an architect",
            description=(
                f"{count} structural pattern observations were detected. "
                "Review these patterns for consolidation opportunities, "
                "architectural debt, and naming convention inconsistencies."
            ),
            action_type="architectural_change",
            effort="medium",
            priority=DecisionPriority.MEDIUM,
        )
        return [EngineeringDecision.build(
            decision_type=DecisionType.ARCHITECTURAL_RECOMMENDATION,
            title=f"Structural Pattern Hotspot: {count} patterns detected",
            description=(
                f"{count} structural pattern observations were produced by "
                "repository intelligence capabilities. These patterns indicate "
                "architectural inconsistencies that warrant a design review."
            ),
            priority=DecisionPriority.MEDIUM,
            confidence=DecisionConfidence.from_score(0.85, evidence_count=count),
            rule_id=self.rule_id,
            evidence=(ev,),
            actions=(action,),
            tags=("architecture", "patterns", "structural"),
            produced_at=self._now(),
        )]


# ── Default rule registry ─────────────────────────────────────────────────────

DEFAULT_RULES: tuple[ReasoningRule, ...] = (
    OwnerConcentrationRule(),
    WeakTestingMaturityRule(),
    DocumentationGapRule(),
    RepositoryHealthRule(),
    SecurityMaturityRule(),
    PatternHotspotRule(),
)
