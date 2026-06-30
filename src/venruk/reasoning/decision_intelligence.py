"""
Y35 — DecisionIntelligenceEngine.rank_with_roi(): ROI-weighted ranked decision queue.

Compares options, calculates cost-vs-benefit, evaluates tradeoffs.
Feeds DecisionQueueWidget's ranking in the adaptive composition path.

Every ScoredDecision emitted:
- has at least one evidence_ref
- has a positive roi_score (otherwise suppressed)
- carries an explainability trail

Gen6 upgrade: replace heuristic ROI with ML model trained on fleet resolution outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from venruk.intelligence.business_impact import estimate_business_impact, ExposureLevel
from venruk.intelligence.decision_intelligence.models import ComparativeDecision


@dataclass(frozen=True)
class ScoredDecision:
    """
    A recommendation ranked by ROI, with explainability trail.

    Contract: evidence_refs MUST be non-empty. Suppressed if empty.
    """
    decision_id: str
    finding_id: str
    title: str
    severity: str
    roi_score: float                          # higher = fix this first
    exposure_level: str                       # from BusinessImpact
    effort_band: str
    confidence: Literal["high", "medium", "low"]
    evidence_refs: list[str]                  # snapshot field paths
    rationale: str
    rank: int                                 # position in ROI-sorted queue (1-indexed)

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "finding_id": self.finding_id,
            "title": self.title,
            "severity": self.severity,
            "roi_score": self.roi_score,
            "exposure_level": self.exposure_level,
            "effort_band": self.effort_band,
            "confidence": self.confidence,
            "evidence_refs": self.evidence_refs,
            "rationale": self.rationale,
            "rank": self.rank,
        }

    def has_evidence(self) -> bool:
        return len(self.evidence_refs) > 0


# ── Effort band → fix hours mapping (heuristic-v1) ──────────────────────────
_EFFORT_HOURS: dict[str, float] = {
    "xs": 0.5, "s": 1.0, "small": 1.0,
    "m": 3.0, "medium": 3.0,
    "l": 12.0, "large": 12.0,
    "xl": 40.0,
}

_CONFIDENCE_SCORE: dict[str, Literal["high", "medium", "low"]] = {
    "high": "high", "medium": "medium", "low": "low",
}


class DecisionIntelligenceEngineV2:
    """
    Y35 — ROI-weighted Decision Queue ranking.

    Takes a list of recommendations (any shape with finding_id/severity/effort_band/
    evidence_refs attributes or dict keys) and returns them ranked by fix_roi_score,
    with business impact context attached.

    Every emitted ScoredDecision has at least one evidence_ref — enforced by gate.
    """

    def rank_with_roi(
        self,
        recommendations: list[Any],
        *,
        module_context_map: dict[str, str] | None = None,
        reachability_map: dict[str, bool] | None = None,
    ) -> list[ScoredDecision]:
        """
        Rank recommendations by ROI score (descending).

        Args:
            recommendations: list of recommendation dicts or objects.
            module_context_map: {finding_id: module_context_string}
            reachability_map: {finding_id: bool}
        Returns:
            ROI-ranked list of ScoredDecision with rank 1 = highest priority.
        """
        module_ctx = module_context_map or {}
        reachability = reachability_map or {}
        scored: list[ScoredDecision] = []

        for rec in recommendations:
            decision = self._score_one(rec, module_ctx, reachability)
            if decision is not None and decision.has_evidence() and decision.roi_score > 0:
                scored.append(decision)

        scored.sort(key=lambda d: d.roi_score, reverse=True)

        # Assign rank (1-indexed)
        return [
            ScoredDecision(
                decision_id=d.decision_id,
                finding_id=d.finding_id,
                title=d.title,
                severity=d.severity,
                roi_score=d.roi_score,
                exposure_level=d.exposure_level,
                effort_band=d.effort_band,
                confidence=d.confidence,
                evidence_refs=d.evidence_refs,
                rationale=d.rationale,
                rank=i + 1,
            )
            for i, d in enumerate(scored)
        ]

    def _score_one(
        self,
        rec: Any,
        module_ctx: dict[str, str],
        reachability: dict[str, bool],
    ) -> ScoredDecision | None:
        # Normalize: support both dict and object shapes
        if isinstance(rec, dict):
            get = rec.get
        else:
            def get(key: str, default: Any = None) -> Any:
                return getattr(rec, key, default)

        finding_id = str(get("finding_id") or get("id") or "")
        title = str(get("title") or get("action") or "Recommendation")
        severity = str(get("severity") or "medium").lower()
        effort = str(get("effort_band") or get("effort") or "m").lower()
        confidence_raw = str(get("confidence") or "medium").lower()
        rationale = str(get("rationale") or "")
        evidence_refs_raw = list(get("evidence_refs") or [])

        # Always add finding_id ref if available
        if finding_id:
            finding_ref = f"findings.{finding_id}.severity"
            if finding_ref not in evidence_refs_raw:
                evidence_refs_raw.append(finding_ref)

        if not evidence_refs_raw:
            return None

        module = module_ctx.get(finding_id, "unknown module")
        is_reachable = reachability.get(finding_id, False)
        fix_hours = _EFFORT_HOURS.get(effort, 3.0)

        impact = estimate_business_impact(
            finding_id or "unknown",
            severity=severity,
            is_reachable=is_reachable,
            module_context=module,
            fix_effort_hours=fix_hours,
        )

        confidence: Literal["high", "medium", "low"] = _CONFIDENCE_SCORE.get(confidence_raw, "medium")

        decision_id = f"sdec.{abs(hash(finding_id or title)) % 10 ** 10}"

        return ScoredDecision(
            decision_id=decision_id,
            finding_id=finding_id,
            title=title,
            severity=severity,
            roi_score=impact.fix_roi_score,
            exposure_level=impact.exposure_level.value,
            effort_band=effort,
            confidence=confidence,
            evidence_refs=evidence_refs_raw,
            rationale=rationale or f"Severity: {severity}. Module: {module}.",
            rank=0,  # assigned after sort
        )
