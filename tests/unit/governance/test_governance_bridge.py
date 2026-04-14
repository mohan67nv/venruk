"""Unit tests — Governance bridges."""
from __future__ import annotations

from unittest.mock import MagicMock

from venruk.governance.bridge import (
    governance_citations_for_copilot,
    record_governed_to_learning,
)
from venruk.governance.models import (
    GovernanceAnalysisPayload,
    GovernanceAssessment,
    GovernedRecommendation,
    PolicyCategory,
    PolicyEvaluationResult,
    PolicyVerdict,
    ReadinessLevel,
    RiskClassification,
)
from venruk.platform import PlatformResult
from venruk.specialists.models import (
    EvidenceItem,
    RecommendationEffort,
    RecommendationEvidence,
    RecommendationPriority,
    SpecialistRecommendation,
)


def _sample_governance_result() -> PlatformResult:
    evidence = RecommendationEvidence(
        items=(EvidenceItem(kind="file", ref="app.py", detail="app.py:1"),),
        confidence=0.9,
        files=("app.py",),
        rules=("CC-PY2-001",),
        explanation="Security issue",
        impact="High risk",
        remediation="Remove eval",
    )
    rec = SpecialistRecommendation(
        recommendation_id="rec.sec",
        title="Fix eval",
        severity="high",
        priority=RecommendationPriority.P1,
        effort=RecommendationEffort.SMALL,
        confidence=0.9,
        affected_components=("app.py",),
        specialist_source="specialist.security",
        evidence=evidence,
        finding_id="f1",
    )
    policy = PolicyEvaluationResult(
        policy_id="policy.compliance",
        policy_name="Compliance",
        verdict=PolicyVerdict.REQUIRE_APPROVAL,
        reasoning="High severity requires approval",
        evidence_summary="Security issue",
        confidence=0.9,
        business_impact="Compliance risk",
        category=PolicyCategory.COMPLIANCE,
    )
    gov = GovernedRecommendation(
        recommendation=rec,
        policy_results=(policy,),
        governance=GovernanceAssessment(
            risk_classification=RiskClassification.HIGH,
            compliance_mappings=("SOC2-CC6",),
            ownership_validated=True,
            approval_required=True,
            deployment_readiness=ReadinessLevel.CONDITIONAL,
            release_readiness=ReadinessLevel.CONDITIONAL,
            reasoning="Approval required",
        ),
        governed_id="gov.test123",
    )
    payload = GovernanceAnalysisPayload(
        recommendations=(gov,),
        policies_evaluated=("policy.compliance",),
        specialist_count=1,
        approval_required_count=1,
    )
    return PlatformResult(scan_id="scan-1", repo_id="demo", payload=payload)


def test_learning_bridge_records_governed() -> None:
    learning = MagicMock()
    count = record_governed_to_learning(_sample_governance_result(), learning)
    assert count == 1
    learning.record_outcome.assert_called_once()
    assert learning.record_outcome.call_args.kwargs["outcome_type"] == "governed"


def test_copilot_citations_include_policy() -> None:
    cites = governance_citations_for_copilot(_sample_governance_result())
    assert any(c["source"] == "governance" for c in cites)
    assert any(c["source"] == "policy.compliance" for c in cites)
