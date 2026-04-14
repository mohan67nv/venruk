"""Built-in IaC specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class IaCSpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.iac",
        name="Infrastructure-as-Code Specialist",
        supported_finding_types=(
            FindingCategory.SECURITY.value,
            FindingCategory.CONFIGURATION.value,
            FindingCategory.IAC.value,
            FindingCategory.DOCKER.value,
            FindingCategory.KUBERNETES.value,
        ),
        supported_languages=("terraform", "yaml", "hcl", "dockerfile"),
        supported_ecosystems=("terraform", "kubernetes", "oci", "cloud"),
        confidence_model="deterministic-policy",
        evidence_requirements=("file_location", "rule_id", "resource"),
    )

    _IAC_SCANNERS = frozenset({"terraform", "kubernetes", "docker", "config_audit", "iac"})

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if finding.scanner in self._IAC_SCANNERS:
            return True
        if language and language in self._metadata.supported_languages:
            return super().supports(finding, language=language)
        ext = finding.location.file_path.rsplit(".", 1)[-1].lower()
        return ext in ("tf", "yaml", "yml", "dockerfile") and super().supports(
            finding, language=language
        )

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        remediation = (
            finding.fix_suggestion
            or f"Harden IaC resource per policy. Restrict {finding.rule_id} "
            f"in {finding.location.file_path}."
        )
        impact = (
            "Misconfigured infrastructure may expose cloud resources "
            "or violate compliance baselines."
        )
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            title=f"Harden IaC: {finding.title}",
            impact=impact,
            remediation=remediation,
            affected=(finding.location.file_path, finding.scanner),
        )
