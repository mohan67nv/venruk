"""Built-in Architecture specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class ArchitectureSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.architecture",
        name="Architecture Specialist",
        supported_finding_types=(FindingCategory.ARCHITECTURE.value, FindingCategory.QUALITY.value),
        supported_languages=("*",),
        supported_ecosystems=("application",),
        confidence_model="deterministic-structure",
        evidence_requirements=("file_location", "rule_id", "component"),
    )

    _ARCH_KEYWORDS = ("coupling", "cycle", "layer", "architecture", "complexity", "god-class")

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if finding.category == FindingCategory.ARCHITECTURE:
            return True
        text = f"{finding.title} {finding.rule_id}".lower()
        return any(k in text for k in self._ARCH_KEYWORDS)

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        remediation = (
            "Refactor to reduce coupling or extract component boundary. "
            f"Review module dependencies around {finding.location.file_path}."
        )
        impact = "Architectural debt increases change cost and defect rate over time."
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Address architectural issue: {finding.title}",
            impact=impact,
            remediation=remediation,
            affected=(finding.location.file_path, "module-graph"),
        )
