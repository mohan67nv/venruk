"""Policy evaluation pipeline."""
from __future__ import annotations

import time

from venruk.governance.governance import GovernanceEvaluator
from venruk.governance.models import GovernedRecommendation, PolicyEvaluationResult
from venruk.governance.registry import PolicyRegistry, get_policy_registry
from venruk.platform import generate_id
from venruk.specialists.models import SpecialistRecommendation
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class PolicyEvaluationPipeline:
    """Evaluate registered policies against specialist recommendations."""

    def __init__(self, registry: PolicyRegistry | None = None) -> None:
        self._registry = registry or get_policy_registry()
        self._governance = GovernanceEvaluator()

    def select_policies(
        self, recommendation: SpecialistRecommendation
    ) -> list:
        return [p for p in self._registry.all_policies() if p.supports(recommendation)]

    def evaluate_recommendation(
        self, recommendation: SpecialistRecommendation
    ) -> GovernedRecommendation:
        start = time.perf_counter()
        results: list[PolicyEvaluationResult] = []
        for policy in self.select_policies(recommendation):
            outcome = policy.evaluate(recommendation)
            if outcome is not None:
                results.append(outcome)
        governance = self._governance.assess(recommendation, tuple(results))
        governed_id = generate_id(
            "gov",
            recommendation.recommendation_id,
            *(r.policy_id for r in results),
        )
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.debug(
            "policy_evaluated",
            rec_id=recommendation.recommendation_id,
            policies=len(results),
            elapsed_ms=round(elapsed_ms, 2),
        )
        return GovernedRecommendation(
            recommendation=recommendation,
            policy_results=tuple(results),
            governance=governance,
            governed_id=governed_id,
        )

    def evaluate_all(
        self, recommendations: list[SpecialistRecommendation]
    ) -> list[GovernedRecommendation]:
        return [self.evaluate_recommendation(r) for r in recommendations]
