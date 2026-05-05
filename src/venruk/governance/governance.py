"""Governance evaluation — risk, compliance, readiness."""
from __future__ import annotations

from venruk.governance.models import (
    GovernanceAssessment,
    PolicyEvaluationResult,
    PolicyVerdict,
    ReadinessLevel,
    RiskClassification,
)
from venruk.specialists.models import SpecialistRecommendation


_COMPLIANCE_MAP = {
    "specialist.security": ("SOC2-CC6", "OWASP-A03"),
    "specialist.secrets": ("SOC2-CC6", "CIS-1.1"),
    "specialist.dependencies": ("SOC2-CC7", "NIST-SI-2"),
    "specialist.iac": ("SOC2-CC6", "CIS-4.1"),
    "specialist.license": ("SOC2-CC9", "OSS-compliance"),
    "specialist.compliance": ("SOC2-CC1", "GDPR-Art32"),
}


class GovernanceEvaluator:
    """Apply organization-aware governance concepts to policy results."""

    def assess(
        self,
        recommendation: SpecialistRecommendation,
        policy_results: tuple[PolicyEvaluationResult, ...],
    ) -> GovernanceAssessment:
        risk = self._classify_risk(recommendation, policy_results)
        compliance = self._compliance_mappings(recommendation, policy_results)
        blocks = any(r.verdict == PolicyVerdict.BLOCK for r in policy_results)
        needs_approval = any(
            r.verdict in (PolicyVerdict.REQUIRE_APPROVAL, PolicyVerdict.BLOCK)
            for r in policy_results
        )
        ownership_ok = not any(
            r.policy_id == "policy.ownership" and r.verdict == PolicyVerdict.WARN
            for r in policy_results
        )
        deploy = ReadinessLevel.NOT_READY if blocks else (
            ReadinessLevel.CONDITIONAL if needs_approval else ReadinessLevel.READY
        )
        release = deploy if risk in (RiskClassification.CRITICAL, RiskClassification.HIGH) else (
            ReadinessLevel.CONDITIONAL if needs_approval else ReadinessLevel.READY
        )
        reasoning = self._build_reasoning(recommendation, policy_results, risk)
        return GovernanceAssessment(
            risk_classification=risk,
            compliance_mappings=compliance,
            ownership_validated=ownership_ok,
            approval_required=needs_approval,
            deployment_readiness=deploy,
            release_readiness=release,
            reasoning=reasoning,
        )

    def _classify_risk(
        self,
        rec: SpecialistRecommendation,
        results: tuple[PolicyEvaluationResult, ...],
    ) -> RiskClassification:
        if any(r.verdict == PolicyVerdict.BLOCK for r in results):
            return RiskClassification.CRITICAL
        sev = rec.severity.lower()
        if sev == "critical":
            return RiskClassification.CRITICAL
        if sev == "high" or any(r.verdict == PolicyVerdict.REQUIRE_APPROVAL for r in results):
            return RiskClassification.HIGH
        if sev == "medium" or any(r.verdict == PolicyVerdict.WARN for r in results):
            return RiskClassification.MEDIUM
        if sev == "low":
            return RiskClassification.LOW
        return RiskClassification.ACCEPTABLE

    def _compliance_mappings(
        self,
        rec: SpecialistRecommendation,
        results: tuple[PolicyEvaluationResult, ...],
    ) -> tuple[str, ...]:
        tags: set[str] = set(_COMPLIANCE_MAP.get(rec.specialist_source, ()))
        for r in results:
            if r.category.value == "compliance":
                tags.add(f"policy:{r.policy_id}")
            if r.verdict in (PolicyVerdict.BLOCK, PolicyVerdict.REQUIRE_APPROVAL):
                tags.add(f"control:{r.category.value}")
        return tuple(sorted(tags))

    def _build_reasoning(
        self,
        rec: SpecialistRecommendation,
        results: tuple[PolicyEvaluationResult, ...],
        risk: RiskClassification,
    ) -> str:
        verdicts = ", ".join(f"{r.policy_id}={r.verdict.value}" for r in results)
        return (
            f"Governance assessment for '{rec.title}': risk={risk.value}. "
            f"Policy evaluations: {verdicts or 'none'}."
        )
