"""Governance pipeline — Specialist → Policy → Governance → PlatformResult."""
from __future__ import annotations

import time
from datetime import UTC, datetime

from venruk.governance.evaluator import PolicyEvaluationPipeline
from venruk.governance.models import GovernanceAnalysisPayload
from venruk.governance.policies import load_builtin_policies
from venruk.governance.registry import PolicyRegistry, get_policy_registry
from venruk.platform import PlatformDiagnostics, PlatformMetrics, PlatformResult
from venruk.specialists.models import SpecialistAnalysisPayload
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class GovernancePipeline:
    """
    Enterprise governance layer sitting between specialist analysis and learning.

    Pipeline: Specialist recommendations → Policy evaluation → Governance → PlatformResult
    """

    def __init__(
        self,
        registry: PolicyRegistry | None = None,
        *,
        evaluator: PolicyEvaluationPipeline | None = None,
    ) -> None:
        self._registry = registry or get_policy_registry()
        self._evaluator = evaluator or PolicyEvaluationPipeline(self._registry)
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            load_builtin_policies(self._registry)
            self._loaded = True

    def run(self, specialist_result: PlatformResult) -> PlatformResult:
        """Evaluate policies against specialist recommendations."""
        self._ensure_loaded()
        start = time.perf_counter()

        payload = specialist_result.payload
        if not isinstance(payload, SpecialistAnalysisPayload):
            logger.warning("governance_skip", reason="invalid specialist payload")
            return PlatformResult(
                scan_id=specialist_result.scan_id,
                repo_id=specialist_result.repo_id,
                produced_at=datetime.now(UTC),
                payload=GovernanceAnalysisPayload(
                    recommendations=(),
                    policies_evaluated=tuple(self._registry.identifiers),
                    specialist_count=0,
                ),
            )

        governed = self._evaluator.evaluate_all(list(payload.recommendations))
        policies_used: set[str] = set()
        blocked = 0
        approval = 0
        for g in governed:
            for pr in g.policy_results:
                policies_used.add(pr.policy_id)
            if g.blocks_release:
                blocked += 1
            if g.requires_approval:
                approval += 1

        elapsed_ms = (time.perf_counter() - start) * 1000
        out_payload = GovernanceAnalysisPayload(
            recommendations=tuple(governed),
            policies_evaluated=tuple(sorted(policies_used)),
            specialist_count=payload.recommendation_count,
            blocked_count=blocked,
            approval_required_count=approval,
        )

        logger.info(
            "governance_pipeline_complete",
            recommendations=len(governed),
            policies=len(policies_used),
            blocked=blocked,
            elapsed_ms=round(elapsed_ms, 2),
        )

        return PlatformResult(
            scan_id=specialist_result.scan_id,
            repo_id=specialist_result.repo_id,
            produced_at=datetime.now(UTC),
            diagnostics=PlatformDiagnostics(),
            metrics=PlatformMetrics(total_time_ms=elapsed_ms),
            payload=out_payload,
        )
