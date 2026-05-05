"""Governance domain models — Phase 5 Enterprise Governance Layer."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)
from venruk.specialists.models import SpecialistRecommendation

GOVERNANCE_API_VERSION = "governance/1.0"


class PolicyCategory(str, Enum):
    ARCHITECTURE = "architecture"
    DEPENDENCY = "dependency"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    LICENSE = "license"
    SECRETS = "secrets"
    IAC = "iac"
    RUNTIME = "runtime"
    SBOM = "sbom"
    OWNERSHIP = "ownership"
    COMPLIANCE = "compliance"


class PolicyPriority(str, Enum):
    P0 = "p0"
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"


class PolicySeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class PolicyScope(str, Enum):
    REPOSITORY = "repository"
    WORKSPACE = "workspace"
    ORGANIZATION = "organization"
    ENTERPRISE = "enterprise"


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    WARN = "warn"
    BLOCK = "block"
    REQUIRE_APPROVAL = "require_approval"


class RiskClassification(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    ACCEPTABLE = "acceptable"


class ReadinessLevel(str, Enum):
    NOT_READY = "not_ready"
    CONDITIONAL = "conditional"
    READY = "ready"


@dataclass(frozen=True)
class PolicyMetadata:
    identifier: str
    name: str
    description: str
    category: PolicyCategory
    priority: PolicyPriority = PolicyPriority.P2
    scope: PolicyScope = PolicyScope.REPOSITORY
    supported_languages: tuple[str, ...] = ("*",)
    supported_ecosystems: tuple[str, ...] = ()
    supported_specialists: tuple[str, ...] = ()
    severity_mapping: tuple[tuple[str, PolicySeverity], ...] = ()
    confidence_model: str = "deterministic-rule"
    required_evidence: tuple[str, ...] = ("explanation", "remediation", "files")

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "priority": self.priority.value,
            "scope": self.scope.value,
            "supported_languages": list(self.supported_languages),
            "supported_ecosystems": list(self.supported_ecosystems),
            "supported_specialists": list(self.supported_specialists),
            "confidence_model": self.confidence_model,
            "required_evidence": list(self.required_evidence),
        }


@dataclass(frozen=True)
class PolicyEvaluationResult:
    """Result of evaluating one policy against a recommendation."""

    policy_id: str
    policy_name: str
    verdict: PolicyVerdict
    reasoning: str
    evidence_summary: str
    confidence: float
    business_impact: str
    category: PolicyCategory
    platform_version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version=GOVERNANCE_API_VERSION,
            engine_version=GOVERNANCE_API_VERSION,
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="governance-policy",
            engine_version=GOVERNANCE_API_VERSION,
        )
    )
    lifecycle: PlatformLifecycle = field(
        default_factory=lambda: PlatformLifecycle(produced_at=datetime.now(UTC))
    )
    scope: PlatformScope = PlatformScope.REPOSITORY

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "verdict": self.verdict.value,
            "reasoning": self.reasoning,
            "evidence_summary": self.evidence_summary,
            "confidence": self.confidence,
            "business_impact": self.business_impact,
            "category": self.category.value,
            "scope": self.scope.value,
        }


@dataclass(frozen=True)
class GovernanceAssessment:
    """Organization-aware governance decision on a recommendation."""

    risk_classification: RiskClassification
    compliance_mappings: tuple[str, ...]
    ownership_validated: bool
    approval_required: bool
    deployment_readiness: ReadinessLevel
    release_readiness: ReadinessLevel
    reasoning: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "risk_classification": self.risk_classification.value,
            "compliance_mappings": list(self.compliance_mappings),
            "ownership_validated": self.ownership_validated,
            "approval_required": self.approval_required,
            "deployment_readiness": self.deployment_readiness.value,
            "release_readiness": self.release_readiness.value,
            "reasoning": self.reasoning,
        }


@dataclass(frozen=True)
class GovernedRecommendation:
    """Policy-aware recommendation with governance metadata."""

    recommendation: SpecialistRecommendation
    policy_results: tuple[PolicyEvaluationResult, ...]
    governance: GovernanceAssessment
    governed_id: str
    platform_version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version=GOVERNANCE_API_VERSION,
            engine_version=GOVERNANCE_API_VERSION,
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="governance",
            engine_version=GOVERNANCE_API_VERSION,
        )
    )
    confidence: PlatformConfidence = field(
        default_factory=lambda: PlatformConfidence(
            score=0.85,
            source="governance-evaluation",
            explanation="Policy-evaluated recommendation",
        )
    )
    lifecycle: PlatformLifecycle = field(
        default_factory=lambda: PlatformLifecycle(produced_at=datetime.now(UTC))
    )
    scope: PlatformScope = PlatformScope.REPOSITORY

    @property
    def blocks_release(self) -> bool:
        return any(r.verdict == PolicyVerdict.BLOCK for r in self.policy_results)

    @property
    def requires_approval(self) -> bool:
        return self.governance.approval_required or any(
            r.verdict == PolicyVerdict.REQUIRE_APPROVAL for r in self.policy_results
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "governed_id": self.governed_id,
            "recommendation": self.recommendation.to_dict(),
            "policy_results": [r.to_dict() for r in self.policy_results],
            "governance": self.governance.to_dict(),
            "blocks_release": self.blocks_release,
            "requires_approval": self.requires_approval,
        }


@dataclass(frozen=True)
class GovernanceAnalysisPayload:
    """Typed payload for governance PlatformResult."""

    recommendations: tuple[GovernedRecommendation, ...]
    policies_evaluated: tuple[str, ...]
    specialist_count: int
    blocked_count: int = 0
    approval_required_count: int = 0

    @property
    def recommendation_count(self) -> int:
        return len(self.recommendations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendations": [r.to_dict() for r in self.recommendations],
            "policies_evaluated": list(self.policies_evaluated),
            "specialist_count": self.specialist_count,
            "blocked_count": self.blocked_count,
            "approval_required_count": self.approval_required_count,
            "recommendation_count": self.recommendation_count,
        }
