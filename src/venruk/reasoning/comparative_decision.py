"""ENG-0206 — Comparative Decision Intelligence (authority: reasoning/)."""
from __future__ import annotations

from typing import Any

from venruk.intelligence.decision_intelligence.models import (
    ComparativeDecision,
    DecisionOption,
)
from venruk.intelligence.explainability import ExplainabilityEngine
from venruk.intelligence.services.serialization import enum_value, recommendation_action_item


class DecisionIntelligenceEngine:
    """
    L1 Decision Intelligence — generates fix-now vs defer options per recommendation.

    Authority module: ``venruk.reasoning`` (Sprint 3 consolidation).
    """

    _EFFORT_COST: dict[str, str] = {
        "small": "~1h",
        "medium": "~2–4h",
        "large": "~1–2d",
        "xs": "~30m",
        "xl": "~3–5d",
    }

    _SEVERITY_IMPACT: dict[str, str] = {
        "critical": "−2 critical findings · −15 risk score",
        "high": "−1 high finding · −8 risk score",
        "medium": "−1 medium finding · −4 risk score",
        "low": "−1 low finding · −2 risk score",
    }

    def __init__(self) -> None:
        self._explainer = ExplainabilityEngine()

    def evaluate(
        self,
        workspace: Any,
        *,
        scan_id: str = "",
        limit: int = 5,
    ) -> tuple[ComparativeDecision, ...]:
        decisions: list[ComparativeDecision] = []
        for rec in workspace.recommendations[:limit]:
            decision = self._evaluate_one(
                rec,
                scan_id=scan_id
                or getattr(getattr(workspace, "repository_summary", None), "scan_id", ""),
            )
            if decision is not None:
                decisions.append(decision)
        return tuple(decisions)

    def _evaluate_one(self, rec: Any, *, scan_id: str) -> ComparativeDecision | None:
        item = recommendation_action_item(rec, scan_id=scan_id)
        title = str(item.get("title") or "Recommendation")
        finding_id = str(item.get("finding_id") or "")
        recommendation_id = str(item.get("recommendation_id") or "")
        severity = enum_value(item.get("severity"), default="medium")
        effort = enum_value(item.get("effort_band"), default="medium").lower()
        confidence = float(item.get("confidence") or 0.75)
        rationale = str(item.get("rationale") or "")

        decision_id = f"dec.{abs(hash(recommendation_id or title)) % 10 ** 10}"
        base_evidence = self._base_evidence(item, rationale, severity, finding_id)
        explainability = self._explainer.explain(
            "recommendation",
            recommendation_id or decision_id,
        )
        if explainability.evidence:
            base_evidence = base_evidence + tuple(explainability.evidence)
        elif explainability.explanation:
            base_evidence = base_evidence + (explainability.explanation[:160],)

        if not base_evidence:
            return None

        fix_option = DecisionOption(
            option_id=f"{decision_id}.fix",
            label="Option A",
            title=f"Fix now: {title}",
            impact=self._SEVERITY_IMPACT.get(severity, "Reduces open finding count"),
            risk="Low after remediation",
            cost=self._EFFORT_COST.get(effort, "~2–4h"),
            delay="none",
            confidence=min(0.99, confidence + 0.05),
            evidence=base_evidence,
            recommended=True,
            explainability_id=explainability.record_id,
        )
        defer_option = DecisionOption(
            option_id=f"{decision_id}.defer",
            label="Option B",
            title=f"Defer with documented acceptance: {title}",
            impact="Risk accepted until next release window",
            risk=f"Elevated · {severity} finding remains open",
            cost="minimal (documentation only)",
            delay="until next sprint",
            confidence=max(0.35, confidence - 0.25),
            evidence=base_evidence + ("Deferral requires approval when governance blocks release.",),
            recommended=False,
            explainability_id=explainability.record_id,
        )

        if not self._passes_explainability_gate(fix_option, defer_option):
            return None

        return ComparativeDecision(
            decision_id=decision_id,
            title=title,
            severity=severity,
            finding_id=finding_id,
            recommendation_id=recommendation_id,
            options=(fix_option, defer_option),
            explainability_id=explainability.record_id,
        )

    @staticmethod
    def _base_evidence(
        item: dict[str, Any],
        rationale: str,
        severity: str,
        finding_id: str,
    ) -> tuple[str, ...]:
        evidence: list[str] = []
        if finding_id:
            evidence.append(f"Finding {finding_id} · severity {severity}")
        if rationale:
            evidence.append(rationale[:200])
        command = item.get("command")
        if command:
            evidence.append(f"Remediation path: {command}")
        return tuple(evidence)

    @staticmethod
    def _passes_explainability_gate(*options: DecisionOption) -> bool:
        return all(len(option.evidence) >= 1 for option in options)
