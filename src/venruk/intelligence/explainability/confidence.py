"""
GA-7E ConfidenceAggregator — deterministic confidence score combination.

Aggregates confidence scores from multiple engines (Reasoning, Correlation,
Memory, Patterns, DNA) into a single explainable ConfidenceBreakdown.

All aggregation is weighted averaging — no ML, no probabilistic models.

Weights
-------
reasoning_engine:     0.30
correlation_engine:   0.20
memory_engine:        0.15
pattern_engine:       0.15
repository_dna:       0.10
knowledge_engine:     0.10

When a source is absent, its weight is redistributed proportionally.
"""
from __future__ import annotations

from venruk.intelligence.explainability.explainability_models import ConfidenceBreakdown


class ConfidenceAggregator:
    """
    Deterministic confidence score aggregator.

    Combines per-engine confidence scores into a single weighted
    ConfidenceBreakdown with full explainability.

    Usage
    -----
    ::

        agg = ConfidenceAggregator()
        breakdown = agg.aggregate(
            reasoning_confidence=0.85,
            memory_confidence=0.90,
            pattern_confidence=0.70,
        )
        print(breakdown.final_confidence)  # ~0.82
        print(breakdown.dimensions)         # 3
    """

    AGGREGATOR_VERSION: str = "confidence-aggregator/1.0"

    # Default weights
    _WEIGHTS: dict[str, float] = {
        "reasoning_confidence": 0.30,
        "correlation_confidence": 0.20,
        "memory_confidence": 0.15,
        "pattern_confidence": 0.15,
        "repository_evidence": 0.10,
        "rule_confidence": 0.05,
        "dna_confidence": 0.05,
    }

    def aggregate(
        self,
        reasoning_confidence: float = 0.0,
        correlation_confidence: float = 0.0,
        memory_confidence: float = 0.0,
        pattern_confidence: float = 0.0,
        repository_evidence: float = 0.0,
        rule_confidence: float = 0.0,
        dna_confidence: float = 0.0,
        notes: str = "",
    ) -> ConfidenceBreakdown:
        """
        Combine per-engine confidence scores into a weighted breakdown.

        Missing sources (score=0.0) are excluded; their weights are
        redistributed among active sources.
        """
        scores = {
            "repository_evidence": repository_evidence,
            "reasoning_confidence": reasoning_confidence,
            "correlation_confidence": correlation_confidence,
            "memory_confidence": memory_confidence,
            "pattern_confidence": pattern_confidence,
            "rule_confidence": rule_confidence,
            "dna_confidence": dna_confidence,
        }

        active = {k: v for k, v in scores.items() if v > 0}
        if not active:
            return ConfidenceBreakdown()

        # Redistribute weights among active sources
        active_weights = {
            k: self._WEIGHTS.get(k, 0.0)
            for k in active
        }
        total_weight = sum(active_weights.values())
        if total_weight == 0:
            return ConfidenceBreakdown()

        # Normalize and compute weighted average
        normalized = {k: w / total_weight for k, w in active_weights.items()}
        weighted_sum = sum(normalized[k] * active[k] for k in active)
        final = round(min(1.0, weighted_sum), 4)

        return ConfidenceBreakdown(
            repository_evidence=scores["repository_evidence"],
            reasoning_confidence=scores["reasoning_confidence"],
            correlation_confidence=scores["correlation_confidence"],
            memory_confidence=scores["memory_confidence"],
            pattern_confidence=scores["pattern_confidence"],
            rule_confidence=scores["rule_confidence"],
            dna_confidence=scores["dna_confidence"],
            final_confidence=final,
            dimensions=len(active),
            notes=notes,
        )