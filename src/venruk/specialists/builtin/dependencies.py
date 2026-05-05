"""Built-in Dependencies specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class DependenciesSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.dependencies",
        name="Dependencies Specialist",
        supported_finding_types=(FindingCategory.DEPENDENCY.value,),
        supported_languages=("*",),
        supported_ecosystems=("pypi", "npm", "maven", "go"),
        confidence_model="deterministic-cve",
        evidence_requirements=("file_location", "rule_id", "package"),
    )

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        pkg = finding.metadata.get("package", finding.title)
        remediation = (
            finding.fix_suggestion
            or f"Upgrade or replace vulnerable dependency '{pkg}'. Pin to patched version."
        )
        impact = (
            "Supply-chain risk: vulnerable dependency may enable remote exploitation "
            "or license compliance failure."
        )
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Remediate dependency: {pkg}",
            impact=impact,
            remediation=remediation,
            affected=(str(pkg), finding.location.file_path),
        )
