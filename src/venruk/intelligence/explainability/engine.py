"""
GA-7E ExplainabilityEngine — the top-level orchestrator.

This engine coordinates the three sub-engines:
  - ExplanationEngine:    generates human-readable explanations
  - RootCauseTracer:      traces evidence chains to root causes
  - ConfidenceAggregator: combines per-engine confidence scores

It consumes a PlatformResult (GA-7D) and produces ExplainabilityRecord,
RootCauseTrace, and ConfidenceBreakdown objects for any engineering
conclusion.

Usage
-----
::

    platform = EngineeringIntelligencePlatform(context=ctx)
    result = platform.analyze()

    explainer = ExplainabilityEngine()
    exp = explainer.explain("capability", cap_id, result)
    why = explainer.why("recommendation", rec_id, result)
    trace = explainer.trace("decision", dec_id, result)
"""
from __future__ import annotations

from typing import Any

from venruk.intelligence.explainability.confidence import ConfidenceAggregator
from venruk.intelligence.explainability.explain import ExplanationEngine
from venruk.intelligence.explainability.explainability_models import (
    EXPLAINABILITY_VERSION,
    ConfidenceBreakdown,
    ExplainabilityRecord,
    RootCauseTrace,
)
from venruk.intelligence.explainability.trace import RootCauseTracer


class ExplainabilityEngine:
    """
    Unified explainability API for the Venruk Engineering Intelligence Platform.

    This is the transparency layer — after GA-7E, every engineering
    conclusion must be explainable through this engine.
    """

    ENGINE_VERSION: str = EXPLAINABILITY_VERSION

    def __init__(self) -> None:
        self._explainer = ExplanationEngine()
        self._tracer = RootCauseTracer()
        self._aggregator = ConfidenceAggregator()

    # ── Primary API ────────────────────────────────────────────────────────

    def explain(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> ExplainabilityRecord:
        """
        Produce an explainability record for any engineering object.

        Parameters
        ----------
        object_type:       "decision", "recommendation", "capability",
                           "correlation", "initiative", "entity", "trend".
        object_id:         the ID of the object to explain.
        platform_result:   a GA-7D PlatformResult containing all connected objects.

        Returns
        -------
        ExplainabilityRecord with full explanation, evidence, and confidence breakdown.
        """
        if platform_result is None:
            return ExplainabilityRecord.build(
                object_id=object_id,
                object_type=object_type,
                explanation=f"No platform result available for {object_type} '{object_id}'.",
                confidence=0.0,
            )

        # Dispatch to type-specific explanation
        if object_type == "decision":
            decision = self._find_decision(object_id, platform_result)
            if decision:
                ev = tuple(str(getattr(e, "description", e)) for e in (getattr(decision, "evidence", ()) or ()))
                rec = self._explainer.explain_decision(
                    decision,
                    evidence=ev,
                    contributing_entities=getattr(decision, "affected_entity_ids", ()),
                    contributing_rules=(getattr(decision, "rule_id", ""),) if getattr(decision, "rule_id", "") else (),
                )
                return rec

        elif object_type == "recommendation":
            rec = self._find_recommendation(object_id, platform_result)
            if rec:
                ev = getattr(rec, "evidence", ())
                return self._explainer.explain_recommendation(rec, evidence=tuple(str(e) for e in (ev or ())))

        elif object_type == "capability":
            cap = self._find_capability(object_id, platform_result)
            if cap:
                ev = getattr(cap, "evidence", ()) or ()
                return self._explainer.explain_capability(cap, evidence=tuple(str(e) for e in ev))

        elif object_type == "initiative":
            init = self._find_initiative(object_id, platform_result)
            if init:
                ev = getattr(init, "evidence", ()) or ()
                return ExplainabilityRecord.build(
                    object_id=object_id,
                    object_type="initiative",
                    confidence=float(getattr(init, "confidence", 0.0)),
                    explanation=f"Initiative '{getattr(init, 'title', '')}': {getattr(init, 'description', '')}",
                    evidence=tuple(str(e)[:120] for e in (ev or ())),
                    contributing_engines=__import__('venruk.intelligence.explainability.explainability_models', fromlist=['ContributingEngines']).ContributingEngines(correlation_engine=True),
                )

        # Fallback — generic explanation
        return ExplainabilityRecord.build(
            object_id=object_id,
            object_type=object_type,
            explanation=f"Generic explanation for {object_type} '{object_id}'. No specific match found.",
        )

    def why(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> RootCauseTrace:
        """Trace root cause of an engineering conclusion."""
        return self._tracer.why(object_type, object_id, platform_result)

    def trace(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> RootCauseTrace:
        """Alias for why() — explicit trace semantics."""
        return self.why(object_type, object_id, platform_result)

    def evidence(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> dict[str, Any]:
        """Collect evidence for an object as a structured dict."""
        exp = self.explain(object_type, object_id, platform_result)
        return {
            "object_id": object_id,
            "object_type": object_type,
            "explanation": exp.explanation,
            "confidence": exp.confidence,
            "evidence": exp.evidence,
            "contributing_engines": exp.contributing_engines.contributing_names,
            "contributing_entities": exp.contributing_entities,
        }

    def confidence(
        self,
        object_type: str,
        object_id: str,
        platform_result: Any = None,
    ) -> float:
        """Return raw confidence for an object."""
        exp = self.explain(object_type, object_id, platform_result)
        return exp.confidence

    def confidence_breakdown(
        self,
        reasoning: float = 0.0,
        correlation: float = 0.0,
        memory: float = 0.0,
        pattern: float = 0.0,
        dna: float = 0.0,
    ) -> ConfidenceBreakdown:
        """Compute a ConfidenceBreakdown from per-engine scores."""
        return self._aggregator.aggregate(
            reasoning_confidence=reasoning,
            correlation_confidence=correlation,
            memory_confidence=memory,
            pattern_confidence=pattern,
            dna_confidence=dna,
        )

    # ── Internal finders ────────────────────────────────────────────────────

    @staticmethod
    def _find_decision(decision_id: str, result: Any) -> Any | None:
        for d in getattr(result, "decisions", ()) or ():
            if getattr(d, "decision_id", "") == decision_id:
                return d
        return None

    @staticmethod
    def _find_recommendation(rec_id: str, result: Any) -> Any | None:
        for r in getattr(result, "recommendations", ()) or ():
            if getattr(r, "recommendation_id", "") == rec_id:
                return r
        return None

    @staticmethod
    def _find_capability(cap_id: str, result: Any) -> Any | None:
        for c in getattr(result, "capabilities", ()) or ():
            if getattr(c, "capability_id", "") == cap_id:
                return c
        return None

    @staticmethod
    def _find_initiative(init_id: str, result: Any) -> Any | None:
        for i in getattr(result, "initiatives", ()) or ():
            if getattr(i, "initiative_id", "") == init_id:
                return i
        return None