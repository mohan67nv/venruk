"""
ReasoningEngine — orchestrator for the Engineering Reasoning Engine.

Transforms EngineeringKnowledgeContext + optional RepositoryDNA into
EngineeringDecisions, EngineeringInsights, and EngineeringActions.

Architecture position
---------------------
  Engineering Knowledge Layer (GA-5D)
      ↓  EngineeringKnowledgeContext
  ReasoningEngine                        ← this engine
      ↓  ReasoningResult
  AI Copilot / Compliance / Automation (future)

Design contracts
----------------
Stateless: ReasoningEngine holds no per-run state.
Each reason() call produces a fresh ReasoningResult.
Error isolation: individual rule failures do not abort the run.
Insight synthesis: cross-rule insights are synthesized after all rules fire.

Performance Review
------------------
reason():        O(N * R) where N = knowledge size, R = number of rules.
                 Each rule is O(N). R is typically small (6-20 rules).
Synthesis:       O(D) where D = number of decisions.
Zero I/O:        no filesystem, network, or AST access.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from venruk.intelligence.reasoning.diagnostics import (
    ReasoningDiagnostics,
    ReasoningResult,
)
from venruk.intelligence.reasoning.metrics import ReasoningMetrics
from venruk.intelligence.reasoning.models import (
    REASONING_VERSION,
    DecisionConfidence,
    DecisionPriority,
    EngineeringDecision,
    EngineeringInsight,
)
from venruk.intelligence.reasoning.rules import DEFAULT_RULES, ReasoningRule

if TYPE_CHECKING:
    from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
    from venruk.intelligence.repository.dna import RepositoryDNA


class ReasoningEngine:
    """
    Orchestrator for the Engineering Reasoning Engine.

    Applies deterministic reasoning rules over EngineeringKnowledgeContext
    to produce EngineeringDecisions, EngineeringInsights, and
    EngineeringActions.

    Usage
    -----
    engine = ReasoningEngine()
    result = engine.reason(knowledge_context, dna=repository_dna)

    Custom rules
    ------------
    engine = ReasoningEngine(rules=[MyRule(), ...])
    result = engine.reason(ctx)
    """

    REASONING_VERSION: str = REASONING_VERSION
    ENGINE_VERSION: str = "reasoning-engine/1.0"

    def __init__(self, rules: list[ReasoningRule] | None = None) -> None:
        self._rules: tuple[ReasoningRule, ...] = (
            tuple(rules) if rules is not None else DEFAULT_RULES
        )

    @property
    def rules(self) -> tuple[ReasoningRule, ...]:
        return self._rules

    def reason(
        self,
        context: "EngineeringKnowledgeContext",
        dna: "RepositoryDNA | None" = None,
    ) -> ReasoningResult:
        """
        Apply all rules to the knowledge context and produce a ReasoningResult.

        Rules are applied in order.  Each rule is error-isolated: a rule
        that raises an exception is recorded in diagnostics but does not
        abort the run.

        After all rules fire, cross-rule insights are synthesized.

        Time: O(N * R).  Memory: O(D) for D decisions.  I/O: 0.
        """
        start = time.monotonic()

        all_decisions: list[EngineeringDecision] = []
        applied: list[str] = []
        fired: list[str] = []
        skipped: list[str] = []
        errored: list[str] = []
        warnings: list[str] = []

        for rule in self._rules:
            try:
                if not rule.applies_to(context, dna):
                    skipped.append(rule.rule_id)
                    continue
                applied.append(rule.rule_id)
                decisions = rule.evaluate(context, dna)
                if decisions:
                    fired.append(rule.rule_id)
                    all_decisions.extend(decisions)
            except Exception as exc:  # noqa: BLE001
                errored.append(rule.rule_id)
                warnings.append(f"Rule {rule.rule_id!r} raised: {exc}")

        # Synthesize cross-rule insights
        insights = self._synthesize_insights(all_decisions)

        # Flatten actions
        all_actions = tuple(
            action
            for decision in all_decisions
            for action in decision.actions
        )

        elapsed_ms = (time.monotonic() - start) * 1000.0
        high_priority = sum(
            1 for d in all_decisions
            if d.priority in (DecisionPriority.CRITICAL, DecisionPriority.HIGH)
        )

        metrics = ReasoningMetrics(
            decisions_count=len(all_decisions),
            insights_count=len(insights),
            actions_count=len(all_actions),
            rules_applied=len(applied),
            rules_fired=len(fired),
            rules_skipped=len(skipped),
            rules_errored=len(errored),
            reasoning_time_ms=round(elapsed_ms, 3),
            knowledge_entities_consumed=context.entity_count,
            knowledge_relationships_consumed=context.relationship_count,
            high_priority_decisions=high_priority,
        )
        diagnostics = ReasoningDiagnostics(
            rules_applied=tuple(applied),
            rules_fired=tuple(fired),
            rules_skipped=tuple(skipped),
            rules_errored=tuple(errored),
            warnings=tuple(warnings),
        )
        return ReasoningResult(
            scan_id=context.scan_id,
            decisions=tuple(all_decisions),
            insights=insights,
            actions=all_actions,
            metrics=metrics,
            diagnostics=diagnostics,
            produced_at=datetime.now(UTC),
        )

    # ── Insight synthesis ─────────────────────────────────────────────────────

    def _synthesize_insights(
        self, decisions: list[EngineeringDecision]
    ) -> tuple[EngineeringInsight, ...]:
        """
        Synthesize cross-rule insights from all fired decisions.

        Current synthesis rules:
        1. Systemic Engineering Debt: >= 3 MEDIUM+ decisions.
        2. Maturity Gap: testing AND documentation gaps both present.
        3. Critical Risk Cluster: >= 2 CRITICAL decisions.

        O(D) where D = number of decisions.
        """
        if not decisions:
            return ()

        insights: list[EngineeringInsight] = []
        now = datetime.now(UTC)

        # Insight 1: Systemic Engineering Debt
        medium_plus = [
            d for d in decisions
            if d.priority in (DecisionPriority.CRITICAL,
                               DecisionPriority.HIGH, DecisionPriority.MEDIUM)
        ]
        if len(medium_plus) >= 3:
            insights.append(EngineeringInsight.build(
                insight_type="systemic",
                title=f"Systemic Engineering Debt ({len(medium_plus)} issues)",
                description=(
                    f"{len(medium_plus)} engineering decisions at MEDIUM or higher "
                    "priority indicate systemic technical debt. This pattern often "
                    "signals accumulated deferred maintenance. A dedicated "
                    "debt-reduction sprint is recommended."
                ),
                decision_ids=tuple(d.decision_id for d in medium_plus),
                priority=DecisionPriority.HIGH,
                confidence=DecisionConfidence.from_score(
                    0.9, evidence_count=len(medium_plus)
                ),
                tags=("systemic", "debt", "compound"),
                produced_at=now,
            ))

        # Insight 2: Maturity Gap (testing + docs both low)
        testing_dec = [d for d in decisions if "testing" in d.tags]
        doc_dec = [d for d in decisions if "documentation" in d.tags]
        if testing_dec and doc_dec:
            insights.append(EngineeringInsight.build(
                insight_type="compound",
                title="Compound Maturity Gap: Testing and Documentation",
                description=(
                    "Both testing maturity and documentation maturity are low. "
                    "This compound gap significantly increases the risk of "
                    "regressions and knowledge loss. Addressing both together "
                    "as part of a maturity initiative is more effective than "
                    "tackling them independently."
                ),
                decision_ids=tuple(
                    d.decision_id for d in (testing_dec + doc_dec)
                ),
                priority=DecisionPriority.HIGH,
                confidence=DecisionConfidence.from_score(0.95, evidence_count=2),
                tags=("maturity", "compound", "testing", "documentation"),
                produced_at=now,
            ))

        # Insight 3: Critical Risk Cluster
        critical_dec = [
            d for d in decisions
            if d.priority == DecisionPriority.CRITICAL
        ]
        if len(critical_dec) >= 2:
            insights.append(EngineeringInsight.build(
                insight_type="anomaly",
                title=f"Critical Risk Cluster: {len(critical_dec)} critical issues",
                description=(
                    f"{len(critical_dec)} critical-priority decisions were raised "
                    "simultaneously. This cluster indicates the repository requires "
                    "immediate executive attention. A dedicated remediation plan "
                    "should be initiated within 48 hours."
                ),
                decision_ids=tuple(d.decision_id for d in critical_dec),
                priority=DecisionPriority.CRITICAL,
                confidence=DecisionConfidence.from_score(1.0, evidence_count=len(critical_dec)),
                tags=("critical", "cluster", "immediate-action"),
                produced_at=now,
            ))

        return tuple(insights)
