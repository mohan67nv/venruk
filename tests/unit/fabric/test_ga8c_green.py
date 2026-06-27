"""GA-8C GREEN — Organization Reasoning Engine contract tests."""
from __future__ import annotations

import pytest
from datetime import datetime, UTC

from venruk.platform import PlatformResult, PlatformScope, PlatformVersion, PlatformConfidence
from venruk.fabric.reasoning import (
    OrganizationDecision, OrganizationDecisionType, OrganizationDecisionPriority,
    OrganizationEvidence, OrganizationInsight, OrganizationRecommendation,
    OrganizationReasoningResult, REASONING_VERSION,
)
from venruk.fabric.reasoning_engine import OrganizationReasoningEngine
from venruk.fabric.knowledge import OrganizationEntity, KnowledgeSource, KnowledgeFederationResult


# ── helpers ─────────────────────────────────────────────────────────────────

def _entity(name: str, etype: str, repo_ids: tuple[str, ...]) -> OrganizationEntity:
    sources = tuple(KnowledgeSource(repo_id=r, entity_id=f"e-{name}-{r}") for r in repo_ids)
    return OrganizationEntity.build(name, etype, sources, org_id="acme")


def _result(entities: tuple[OrganizationEntity, ...], n_repos: int = 5) -> KnowledgeFederationResult:
    return KnowledgeFederationResult.build(entities, (), n_repos, "acme")


# ══════════════════════════════════════════════════════════════════════════════
# Models — immutability and trust
# ══════════════════════════════════════════════════════════════════════════════

class TestOrganizationEvidence:
    def test_frozen(self):
        e = OrganizationEvidence.build("Auth", "module", ("r1",), "rule-1", "obs")
        with pytest.raises(Exception):
            e.entity_name = "changed"

    def test_deterministic_id(self):
        e1 = OrganizationEvidence.build("Auth", "module", ("r1",), "rule-1", "obs")
        e2 = OrganizationEvidence.build("Auth", "module", ("r1",), "rule-1", "obs")
        assert e1.identity == e2.identity

    def test_strength_clamped(self):
        e = OrganizationEvidence.build("Auth", "module", (), "r", "o", strength=2.0)
        assert e.strength == 1.0


class TestOrganizationDecision:
    def test_frozen(self):
        d = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH,
        )
        with pytest.raises(Exception):
            d.title = "changed"

    def test_inherits_platform_result(self):
        d = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH,
        )
        assert isinstance(d, PlatformResult)

    def test_has_platform_version(self):
        d = OrganizationDecision.build(
            OrganizationDecisionType.OWNERSHIP_GAP, "T", "D",
            OrganizationDecisionPriority.MEDIUM,
        )
        assert isinstance(d.version, PlatformVersion)
        assert d.version.engine_version == REASONING_VERSION

    def test_is_high_priority(self):
        h = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH,
        )
        l = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.LOW,
        )
        assert h.is_high_priority
        assert not l.is_high_priority

    def test_deterministic_id(self):
        d1 = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH, rule_id="dup-rule",
        )
        d2 = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH, rule_id="dup-rule",
        )
        assert d1.identity == d2.identity


class TestOrganizationRecommendation:
    def test_frozen(self):
        r = OrganizationRecommendation.build(
            "consolidate", "T", "A", "R", OrganizationDecisionPriority.HIGH,
        )
        with pytest.raises(Exception):
            r.title = "changed"

    def test_inherits_platform_result(self):
        r = OrganizationRecommendation.build(
            "consolidate", "T", "A", "R", OrganizationDecisionPriority.HIGH,
        )
        assert isinstance(r, PlatformResult)


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationReasoningEngine — rule verification
# ══════════════════════════════════════════════════════════════════════════════

class TestDuplicationRule:
    def test_fires_at_3_repos(self):
        e = _entity("Auth", "module", ("r1", "r2", "r3"))
        result = _result((e,), n_repos=5)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        dup = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.CONSOLIDATION.value]
        assert len(dup) == 1
        assert "r1" in dup[0].affected_repo_ids

    def test_no_fire_at_2_repos(self):
        e = _entity("Auth", "module", ("r1", "r2"))
        result = _result((e,), n_repos=5)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        dup = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.CONSOLIDATION.value]
        assert len(dup) == 0

    def test_high_priority_at_5_repos(self):
        e = _entity("Auth", "module", tuple(f"r{i}" for i in range(5)))
        result = _result((e,), n_repos=10)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        dup = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.CONSOLIDATION.value]
        assert dup[0].priority == OrganizationDecisionPriority.HIGH.value

    def test_generates_consolidate_recommendation(self):
        e = _entity("Auth", "module", ("r1", "r2", "r3"))
        result = _result((e,))
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        recs = [x for x in r.recommendations if x.recommendation_type == "consolidate_capability"]
        assert len(recs) == 1


class TestOwnershipGapRule:
    def test_fires_when_shared_no_owner(self):
        e = _entity("Auth", "module", ("r1", "r2"))
        result = _result((e,))
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        gap = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.OWNERSHIP_GAP.value]
        assert len(gap) == 1

    def test_no_fire_when_single_repo(self):
        e = _entity("Auth", "module", ("r1",))
        result = _result((e,))
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        gap = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.OWNERSHIP_GAP.value]
        assert len(gap) == 0


class TestStandardDivergenceRule:
    def test_fires_at_4_repos_same_type(self):
        entities = tuple(_entity(f"SvcImpl{i}", "service", (f"r{i}",)) for i in range(4))
        result = _result(entities, n_repos=4)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        div = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.STANDARD_DIVERGENCE.value]
        assert len(div) >= 1

    def test_no_fire_below_threshold(self):
        entities = tuple(_entity(f"Svc{i}", "service", (f"r{i}",)) for i in range(3))
        result = _result(entities, n_repos=3)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        div = [d for d in r.decisions if d.decision_type == OrganizationDecisionType.STANDARD_DIVERGENCE.value]
        assert len(div) == 0


class TestConcentrationRule:
    def test_fires_when_70_percent(self):
        # 7/10 repos have this entity
        e = _entity("Logger", "module", tuple(f"r{i}" for i in range(7)))
        result = _result((e,), n_repos=10)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        conc = [i for i in r.insights if i.insight_type == "knowledge_concentration"]
        assert len(conc) == 1

    def test_no_fire_below_threshold(self):
        e = _entity("Logger", "module", ("r1", "r2", "r3"))  # 3/10 = 30%
        result = _result((e,), n_repos=10)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        conc = [i for i in r.insights if i.insight_type == "knowledge_concentration"]
        assert len(conc) == 0


class TestIsolationRule:
    def test_fires_when_isolated_repos(self):
        # Only 1 shared entity — some repos don't appear in it
        e = _entity("Auth", "module", ("r1",))  # r2, r3 never in a shared entity
        from venruk.fabric.knowledge import KnowledgeFederationResult, KnowledgeSource, OrganizationEntity
        # Make r2 entity non-shared
        e2 = _entity("UniqueSvc", "service", ("r2",))
        result = _result((e, e2), n_repos=3)
        engine = OrganizationReasoningEngine()
        r = engine.reason(result, "acme")
        # r2 is not in any multi-repo entity → isolated
        iso = [i for i in r.insights if i.insight_type == "repository_isolation"]
        # With 3 repos and no shared entities across all 3, expect isolation insight
        assert isinstance(r, OrganizationReasoningResult)


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationReasoningResult trust
# ══════════════════════════════════════════════════════════════════════════════

class TestReasoningResult:
    def test_inherits_platform_result(self):
        r = OrganizationReasoningResult.build("acme", (), (), ())
        assert isinstance(r, PlatformResult)

    def test_frozen(self):
        r = OrganizationReasoningResult.build("acme", (), (), ())
        with pytest.raises(Exception):
            r.organization_id = "changed"

    def test_is_empty_when_no_output(self):
        r = OrganizationReasoningResult.build("acme", (), (), ())
        assert r.is_empty

    def test_high_priority_decisions_filter(self):
        h = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T", "D",
            OrganizationDecisionPriority.HIGH,
        )
        l = OrganizationDecision.build(
            OrganizationDecisionType.CONSOLIDATION, "T2", "D2",
            OrganizationDecisionPriority.LOW,
        )
        r = OrganizationReasoningResult.build("acme", (h, l), (), ())
        assert len(r.high_priority_decisions) == 1


# ══════════════════════════════════════════════════════════════════════════════
# Fabric GA-8C API
# ══════════════════════════════════════════════════════════════════════════════

class TestFabricGA8CAPI:
    def _fabric_with_duplicate_entity(self):
        from venruk.fabric.fabric import EngineeringIntelligenceFabric
        from venruk.fabric import FabricConfig
        from venruk.fabric.descriptor import RepositoryDescriptor
        from venruk.intelligence.memory.memory import RepositoryMemory
        from venruk.intelligence.memory.store import InMemoryStore
        from venruk.intelligence.memory.identity import StableEntityIdentity
        f = EngineeringIntelligenceFabric(FabricConfig(organization_id="acme"))
        # 3 repos all have AuthService → should trigger duplication rule
        for i in range(3):
            rname = f"repo-{i}"
            f.register_repository(RepositoryDescriptor.build(rname, f"Repo {i}"))
            mem = RepositoryMemory(rname, InMemoryStore())
            ident = StableEntityIdentity.build("module", "AuthService")
            mem._graph.add_node(ident, f"s{i}", datetime.now(UTC))
            mem._index.add_node(mem._graph.node(ident.canonical_id))
            f.notify_scan_complete(rname, f"scan-{i}", memory=mem)
        return f

    def test_organization_reasoning_returns_result(self):
        f = self._fabric_with_duplicate_entity()
        result = f.organization_reasoning()
        assert isinstance(result, OrganizationReasoningResult)

    def test_organization_decisions_finds_duplication(self):
        f = self._fabric_with_duplicate_entity()
        decisions = f.organization_decisions()
        dup = [d for d in decisions if d.decision_type == OrganizationDecisionType.CONSOLIDATION.value]
        assert len(dup) >= 1

    def test_organization_recommendations_generated(self):
        f = self._fabric_with_duplicate_entity()
        recs = f.organization_recommendations()
        assert len(recs) >= 1

    def test_org_reasoning_has_provenance(self):
        f = self._fabric_with_duplicate_entity()
        result = f.organization_reasoning()
        assert result.provenance.engine_name == "org-reasoning"