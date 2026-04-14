"""Built-in engineering policies — Sprint P5-4."""
from __future__ import annotations

from venruk.governance.base import BasePolicy
from venruk.governance.models import PolicyCategory, PolicyPriority, PolicyVerdict
from venruk.governance.policies._helpers import _meta, build_policy_result
from venruk.governance.registry import PolicyRegistry
from venruk.specialists.models import SpecialistRecommendation


class ArchitecturePolicy(BasePolicy):
    _metadata = _meta(
        "policy.architecture",
        "Architecture Policy",
        PolicyCategory.ARCHITECTURE,
        ("specialist.architecture",),
        priority=PolicyPriority.P1,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            business_impact="Architectural violations increase long-term maintenance cost.",
        )


class DependencyPolicy(BasePolicy):
    _metadata = _meta(
        "policy.dependency",
        "Dependency Policy",
        PolicyCategory.DEPENDENCY,
        ("specialist.dependencies",),
        priority=PolicyPriority.P0,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            business_impact="Vulnerable dependencies expose supply-chain risk.",
        )


class DocumentationPolicy(BasePolicy):
    _metadata = _meta(
        "policy.documentation",
        "Documentation Policy",
        PolicyCategory.DOCUMENTATION,
        ("specialist.documentation",),
        priority=PolicyPriority.P3,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.WARN,
            business_impact="Documentation gaps slow onboarding and increase review time.",
        )


class TestingPolicy(BasePolicy):
    _metadata = _meta(
        "policy.testing",
        "Testing Policy",
        PolicyCategory.TESTING,
        ("specialist.testing",),
        priority=PolicyPriority.P2,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            business_impact="Missing tests increase regression risk in production.",
        )


class LicensePolicy(BasePolicy):
    _metadata = _meta(
        "policy.license",
        "License Policy",
        PolicyCategory.LICENSE,
        ("specialist.dependencies",),
        priority=PolicyPriority.P1,
        description="Evaluate license compliance for dependency recommendations",
    )

    def supports(self, recommendation: SpecialistRecommendation) -> bool:
        if recommendation.specialist_source != "specialist.dependencies":
            return False
        text = f"{recommendation.title} {recommendation.evidence.explanation}".lower()
        return "lic" in text or "license" in text or "dep-lic" in recommendation.recommendation_id.lower()

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.WARN,
            reasoning="License policy requires review of dependency license terms.",
            business_impact="License violations may block enterprise distribution.",
        )


class SecretsPolicy(BasePolicy):
    _metadata = _meta(
        "policy.secrets",
        "Secrets Policy",
        PolicyCategory.SECRETS,
        ("specialist.security",),
        priority=PolicyPriority.P0,
    )

    def supports(self, recommendation: SpecialistRecommendation) -> bool:
        if not super().supports(recommendation):
            return False
        text = f"{recommendation.title} {recommendation.evidence.explanation}".lower()
        return any(k in text for k in ("secret", "password", "credential", "token", "key"))

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.BLOCK,
            business_impact="Exposed secrets require immediate rotation and audit.",
        )


class IaCPolicy(BasePolicy):
    _metadata = _meta(
        "policy.iac",
        "Infrastructure-as-Code Policy",
        PolicyCategory.IAC,
        ("specialist.iac",),
        priority=PolicyPriority.P0,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            business_impact="IaC misconfigurations may expose cloud infrastructure.",
        )


class RuntimePolicy(BasePolicy):
    _metadata = _meta(
        "policy.runtime",
        "Runtime Policy",
        PolicyCategory.RUNTIME,
        ("specialist.security", "specialist.performance"),
        priority=PolicyPriority.P1,
        description="Runtime safety and performance governance",
    )

    def supports(self, recommendation: SpecialistRecommendation) -> bool:
        if not super().supports(recommendation):
            return False
        if recommendation.specialist_source == "specialist.performance":
            return True
        text = recommendation.title.lower()
        return any(k in text for k in ("injection", "ssrf", "eval", "runtime"))

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            business_impact="Runtime vulnerabilities may be exploited in production.",
        )


class SbomPolicy(BasePolicy):
    _metadata = _meta(
        "policy.sbom",
        "SBOM Policy",
        PolicyCategory.SBOM,
        ("specialist.dependencies",),
        priority=PolicyPriority.P2,
        description="Supply-chain transparency via SBOM requirements",
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=PolicyVerdict.WARN,
            reasoning="SBOM policy requires dependency changes to be reflected in bill of materials.",
            business_impact="Incomplete SBOM blocks supply-chain audit compliance.",
        )


class OwnershipPolicy(BasePolicy):
    _metadata = _meta(
        "policy.ownership",
        "Ownership Policy",
        PolicyCategory.OWNERSHIP,
        (
            "specialist.architecture",
            "specialist.security",
            "specialist.dependencies",
            "specialist.documentation",
            "specialist.testing",
            "specialist.performance",
            "specialist.iac",
        ),
        priority=PolicyPriority.P2,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        has_owner = bool(recommendation.affected_components)
        verdict = PolicyVerdict.ALLOW if has_owner else PolicyVerdict.WARN
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=verdict,
            reasoning=(
                "Component ownership validated."
                if has_owner
                else "No explicit owner mapped — assign before merge."
            ),
            business_impact="Unowned components delay remediation and audit response.",
        )


class CompliancePolicy(BasePolicy):
    _metadata = _meta(
        "policy.compliance",
        "Compliance Policy",
        PolicyCategory.COMPLIANCE,
        (
            "specialist.security",
            "specialist.dependencies",
            "specialist.iac",
            "specialist.secrets",
        ),
        priority=PolicyPriority.P0,
    )

    def evaluate(self, recommendation: SpecialistRecommendation):
        sev = recommendation.severity.lower()
        verdict = (
            PolicyVerdict.BLOCK if sev == "critical"
            else PolicyVerdict.REQUIRE_APPROVAL if sev == "high"
            else PolicyVerdict.WARN
        )
        return build_policy_result(
            self._metadata,
            recommendation,
            verdict=verdict,
            reasoning="Compliance policy maps finding to organizational control framework.",
            business_impact="Non-compliance may block release certification.",
        )


def load_builtin_policies(registry: PolicyRegistry) -> None:
    if registry.count > 0:
        return
    for policy in (
        ArchitecturePolicy(),
        DependencyPolicy(),
        DocumentationPolicy(),
        TestingPolicy(),
        LicensePolicy(),
        SecretsPolicy(),
        IaCPolicy(),
        RuntimePolicy(),
        SbomPolicy(),
        OwnershipPolicy(),
        CompliancePolicy(),
    ):
        registry.register(policy)
