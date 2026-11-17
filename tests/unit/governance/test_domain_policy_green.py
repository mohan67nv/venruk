"""P-06 Wave 2 — domain policy org/repo isolation tests (H-05)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest

from venruk.governance.ci_policy import CIPolicyVerdict
from venruk.governance.domain_policy import DomainPolicyEngine, PolicyDomainScope


@dataclass
class _Finding:
    id: str
    severity: str


@dataclass
class _Scan:
    findings: list[_Finding]
    metadata: dict


@pytest.fixture()
def engine(tmp_path) -> DomainPolicyEngine:
    return DomainPolicyEngine(tmp_path)


def test_policy_scope_org_isolation(engine: DomainPolicyEngine) -> None:
    engine.create_policy(
        org_id="org-a",
        repo_id=None,
        rule_id="org-a-only",
        description="Org A block reachable critical",
        block_reachable_critical=True,
    )
    scan = _Scan(
        findings=[_Finding(id="f1", severity="critical")],
        metadata={"attack_paths": {"finding_meta": {"f1": {"reachable": True}}}},
    )
    org_a = engine.evaluate_isolated(
        requesting_org_id="org-a",
        policy_org_id="org-a",
        repo_id=None,
        scan_result=scan,
    )
    org_b = engine.evaluate_isolated(
        requesting_org_id="org-b",
        policy_org_id="org-a",
        repo_id=None,
        scan_result=scan,
    )
    assert org_a
    assert org_a[0].verdict == CIPolicyVerdict.BLOCK
    assert org_b == []


def test_policy_scope_repo_specific_rule(engine: DomainPolicyEngine) -> None:
    engine.create_policy(
        org_id="org-a",
        repo_id="repo-1",
        rule_id="repo-1-stale",
        description="Repo 1 staleness",
        max_stale_days=7,
    )
    stale = datetime.now(UTC) - timedelta(days=10)
    repo1_eval = engine.evaluate_scan(
        org_id="org-a",
        repo_id="repo-1",
        scan_result=_Scan(findings=[], metadata={}),
        last_scan=stale,
    )
    repo2_eval = engine.evaluate_scan(
        org_id="org-a",
        repo_id="repo-2",
        scan_result=_Scan(findings=[], metadata={}),
        last_scan=stale,
    )
    assert any(item.rule_id == "repo-1-stale" and item.verdict == CIPolicyVerdict.BLOCK for item in repo1_eval)
    assert all(item.rule_id != "repo-1-stale" for item in repo2_eval)


def test_policy_domain_scope_matching() -> None:
    org_wide = PolicyDomainScope(org_id="org-a", repo_id=None)
    repo_scope = PolicyDomainScope(org_id="org-a", repo_id="repo-1")
    other_repo = PolicyDomainScope(org_id="org-a", repo_id="repo-2")
    assert org_wide.matches(repo_scope)
    assert repo_scope.matches(org_wide)
    assert not repo_scope.matches(other_repo)
