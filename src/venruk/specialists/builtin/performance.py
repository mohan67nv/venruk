"""Built-in Performance specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class PerformanceSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.performance",
        name="Performance Specialist",
        supported_finding_types=(
            FindingCategory.QUALITY.value,
            FindingCategory.PERFORMANCE.value,
        ),
        supported_languages=("python", "javascript", "go", "java", "*"),
        supported_ecosystems=("application",),
        confidence_model="deterministic-heuristic",
        evidence_requirements=("file_location", "rule_id", "snippet"),
    )

    _PERF_KEYWORDS = (
        "performance", "slow", "n+1", "loop", "alloc", "cache",
        "complexity", "redos", "blocking", "sync",
    )

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if not super().supports(finding, language=language):
            return False
        text = f"{finding.title} {finding.rule_id} {finding.description}".lower()
        return any(k in text for k in self._PERF_KEYWORDS)

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        remediation = (
            f"Profile and optimize hot path at {finding.location.short}. "
            "Consider caching, batching, or algorithmic improvement."
        )
        impact = "Performance issues degrade user experience and increase infrastructure cost."
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Optimize performance: {finding.title}",
            impact=impact,
            remediation=remediation,
        )
