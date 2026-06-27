"""Built-in Testing specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class TestingSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.testing",
        name="Testing Specialist",
        supported_finding_types=(FindingCategory.QUALITY.value, FindingCategory.SECURITY.value),
        supported_languages=("python", "javascript", "typescript", "go", "java", "*"),
        supported_ecosystems=("application",),
        confidence_model="deterministic-heuristic",
        evidence_requirements=("file_location", "rule_id", "snippet"),
    )

    _TEST_KEYWORDS = ("test", "assert", "coverage", "pytest", "unittest", "mock")

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if not super().supports(finding, language=language):
            return False
        text = f"{finding.title} {finding.rule_id} {finding.description}".lower()
        if any(k in text for k in self._TEST_KEYWORDS):
            return True
        # Security findings benefit from regression tests
        return finding.category == FindingCategory.SECURITY

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        remediation = (
            f"Add regression test covering {finding.rule_id} at {finding.location.short}. "
            "Include negative and edge-case assertions."
        )
        impact = "Missing tests allow regressions to reach production undetected."
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Add regression test for {finding.rule_id}",
            impact=impact,
            remediation=remediation,
            affected=(finding.location.file_path, "test-suite"),
        )
