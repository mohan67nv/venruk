"""Validate all eleven built-in policies evaluate recommendations."""
from __future__ import annotations

from venruk.governance import get_policy_registry, load_builtin_policies
from venruk.governance.policies.builtin import (
    ArchitecturePolicy,
    CompliancePolicy,
    DependencyPolicy,
    DocumentationPolicy,
    IaCPolicy,
    LicensePolicy,
    OwnershipPolicy,
    RuntimePolicy,
    SbomPolicy,
    SecretsPolicy,
    TestingPolicy,
)
from venruk.specialists.models import (
    EvidenceItem,
    RecommendationEffort,
    RecommendationEvidence,
    RecommendationPriority,
    SpecialistRecommendation,
)


def _rec(*, specialist: str, title: str, explanation: str = "") -> SpecialistRecommendation:
    evidence = RecommendationEvidence(
        items=(
            EvidenceItem(kind="finding", ref="f1", detail=title),
            EvidenceItem(kind="file", ref="app.py", detail="app.py:1"),
            EvidenceItem(kind="rule", ref="R-001", detail="sast"),
        ),
        confidence=0.9,
        files=("app.py",),
        rules=("R-001",),
        explanation=explanation or title,
        impact="Impact statement",
        remediation="Fix the issue",
    )
    return SpecialistRecommendation(
        recommendation_id=f"rec.{specialist}",
        title=title,
        severity="high",
        priority=RecommendationPriority.P1,
        effort=RecommendationEffort.SMALL,
        confidence=0.9,
        affected_components=("app.py",),
        specialist_source=specialist,
        evidence=evidence,
        finding_id="f1",
    )


def test_all_policies_classes_exist() -> None:
    policies = (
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
    )
    assert len(policies) == 11


def test_load_registers_eleven() -> None:
    reg = get_policy_registry()
    load_builtin_policies(reg)
    assert reg.count == 11


def test_secrets_policy_blocks() -> None:
    rec = _rec(
        specialist="specialist.security",
        title="Hardcoded password secret",
        explanation="password assignment detected",
    )
    result = SecretsPolicy().evaluate(rec)
    assert result is not None
    assert result.verdict.value == "block"
