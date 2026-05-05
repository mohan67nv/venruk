"""Built-in Documentation specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext, Severity
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class DocumentationSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.documentation",
        name="Documentation Specialist",
        supported_finding_types=(FindingCategory.QUALITY.value,),
        supported_languages=("python", "javascript", "typescript", "go", "java", "*"),
        supported_ecosystems=("application",),
        confidence_model="deterministic-heuristic",
        evidence_requirements=("file_location", "rule_id"),
    )

    _DOC_KEYWORDS = ("docstring", "document", "readme", "comment", "doc", "missing-doc")

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if not super().supports(finding, language=language):
            return False
        text = f"{finding.title} {finding.rule_id} {finding.description}".lower()
        return any(k in text for k in self._DOC_KEYWORDS) or finding.severity == Severity.INFO

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        remediation = (
            "Add module-level and public API docstrings. "
            f"Document behavior at {finding.location.short}."
        )
        impact = "Poor documentation increases onboarding time and review friction."
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Improve documentation: {finding.location.file_path}",
            impact=impact,
            remediation=remediation,
        )
