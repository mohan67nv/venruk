"""Built-in Security specialist."""
from __future__ import annotations

from venruk.core.models import Finding, FindingCategory, ScanContext
from venruk.specialists.base import BaseSpecialist
from venruk.specialists.builtin._helpers import build_recommendation
from venruk.specialists.models import RecommendationEvidence, SpecialistMetadata, SpecialistRecommendation


class SecuritySpecialist(BaseSpecialist):
    _metadata = SpecialistMetadata(
        identifier="specialist.security",
        name="Security Specialist",
        supported_finding_types=(FindingCategory.SECURITY.value, FindingCategory.SECRET.value),
        supported_languages=("*",),
        supported_ecosystems=("application",),
        confidence_model="deterministic-severity",
        evidence_requirements=("file_location", "rule_id", "cwe", "snippet"),
    )

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        if finding.is_root_cause:
            return None
        remediation = (
            finding.fix_suggestion
            or f"Eliminate {finding.rule_id}: apply secure alternative and add regression test."
        )
        impact = (
            f"Security vulnerability ({finding.severity.value}) — "
            f"exploitation may compromise confidentiality or integrity."
        )
        return build_recommendation(
            specialist_id=self.metadata.identifier,
            specialist_name=self.metadata.name,
            finding=finding,
            evidence=evidence,
            impact=impact,
            remediation=remediation,
            affected=(finding.location.file_path, finding.scanner),
        )
