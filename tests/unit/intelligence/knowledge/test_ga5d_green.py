"""GA-5D GREEN contract tests — Engineering Knowledge Layer."""
from __future__ import annotations
import dataclasses
import pytest
from datetime import datetime, UTC

from venruk.intelligence.knowledge.models import (
    KNOWLEDGE_VERSION, KnowledgeEntityType, KnowledgeRelationshipType,
    KnowledgeEvidence, KnowledgeMetrics, KnowledgeSnapshot,
)
from venruk.intelligence.knowledge.entity import KnowledgeEntity
from venruk.intelligence.knowledge.relationship import KnowledgeRelationship
from venruk.intelligence.knowledge.observation import (
    KnowledgeObservation, KnowledgeRecommendation,
)
from venruk.intelligence.knowledge.registry import KnowledgeRegistry
from venruk.intelligence.knowledge.graph import KnowledgeGraph
from venruk.intelligence.knowledge.context import EngineeringKnowledgeContext
from venruk.intelligence.knowledge.engine import KnowledgeEngine


# ── Fixtures ───────────────────────────────────────────────────────────────────

def _ev(ev_type="file_extension", value=".py", cap="cap.test"):
    return KnowledgeEvidence.build(ev_type, value, capability_id=cap)

def _entity(name="src/auth", etype=KnowledgeEntityType.MODULE, cap="cap.test", conf=1.0):
    return KnowledgeEntity.build(entity_type=etype, name=name,
                                  capability_id=cap, confidence=conf,
                                  evidence=(_ev(),))

def _rel(source_id, target_id, rtype=KnowledgeRelationshipType.DEPENDS_ON, cap="cap.test"):
    return KnowledgeRelationship.build(rtype, source_id, target_id, capability_id=cap)

def _populated_registry():
    reg = KnowledgeRegistry()
    e1 = _entity("module.auth")
    e2 = _entity("module.api")
    e3 = _entity("owner.alice", etype=KnowledgeEntityType.OWNER)
    reg.register_entity(e1)
    reg.register_entity(e2)
    reg.register_entity(e3)
    rel = _rel(e1.entity_id, e2.entity_id)
    reg.register_relationship(rel)
    return reg, e1, e2, e3


# ── KnowledgeEvidence ──────────────────────────────────────────────────────────

class TestKnowledgeEvidence:
    def test_frozen(self):
        ev = _ev()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ev.value = "changed"  # type: ignore[misc]

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            KnowledgeEvidence(evidence_id="e1", evidence_type="t", value="v", confidence=1.5)

    def test_build_deterministic_id(self):
        ev1 = KnowledgeEvidence.build("ext", ".py", capability_id="cap")
        ev2 = KnowledgeEvidence.build("ext", ".py", capability_id="cap")
        assert ev1.evidence_id == ev2.evidence_id

    def test_build_different_inputs_different_ids(self):
        ev1 = KnowledgeEvidence.build("ext", ".py")
        ev2 = KnowledgeEvidence.build("ext", ".ts")
        assert ev1.evidence_id != ev2.evidence_id

    def test_defaults(self):
        ev = KnowledgeEvidence(evidence_id="e1", evidence_type="t", value="v")
        assert ev.confidence == 1.0
        assert ev.file_path is None
        assert ev.finding_id is None


# ── KnowledgeEntityType enum ──────────────────────────────────────────────────

class TestKnowledgeEntityType:
    def test_repository(self):
        assert KnowledgeEntityType.REPOSITORY.value == "repository"

    def test_module(self):
        assert KnowledgeEntityType.MODULE.value == "module"

    def test_pattern(self):
        assert KnowledgeEntityType.PATTERN.value == "pattern"

    def test_owner(self):
        assert KnowledgeEntityType.OWNER.value == "owner"

    def test_compliance_control(self):
        assert KnowledgeEntityType.COMPLIANCE_CONTROL.value == "compliance_control"

    def test_unknown_forward_compat(self):
        assert KnowledgeEntityType.UNKNOWN.value == "unknown"


# ── KnowledgeRelationshipType enum ────────────────────────────────────────────

class TestKnowledgeRelationshipType:
    def test_depends_on(self):
        assert KnowledgeRelationshipType.DEPENDS_ON.value == "depends_on"

    def test_owns(self):
        assert KnowledgeRelationshipType.OWNS.value == "owns"

    def test_discovered(self):
        assert KnowledgeRelationshipType.DISCOVERED.value == "discovered"

    def test_appears_in(self):
        assert KnowledgeRelationshipType.APPEARS_IN.value == "appears_in"


# ── KnowledgeEntity ───────────────────────────────────────────────────────────

class TestKnowledgeEntity:
    def test_frozen(self):
        e = _entity()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            e.name = "changed"  # type: ignore[misc]

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            KnowledgeEntity(entity_id="e1", entity_type=KnowledgeEntityType.MODULE,
                            name="x", confidence=2.0)

    def test_build_deterministic_id(self):
        e1 = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "src/auth", "cap")
        e2 = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "src/auth", "cap")
        assert e1.entity_id == e2.entity_id

    def test_build_different_name_different_id(self):
        e1 = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "src/auth")
        e2 = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "src/users")
        assert e1.entity_id != e2.entity_id

    def test_make_id_matches_build_id(self):
        eid = KnowledgeEntity.make_id(KnowledgeEntityType.MODULE, "src/auth", "cap")
        entity = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "src/auth", "cap")
        assert eid == entity.entity_id

    def test_defaults(self):
        e = _entity()
        assert e.knowledge_version == KNOWLEDGE_VERSION
        assert e.version == "1.0"

    def test_is_high_confidence_true(self):
        assert _entity(conf=0.9).is_high_confidence is True

    def test_is_high_confidence_false(self):
        assert _entity(conf=0.5).is_high_confidence is False

    def test_evidence_count(self):
        e = KnowledgeEntity.build(KnowledgeEntityType.MODULE, "x",
                                  evidence=(_ev(), _ev("path", "/src")))
        assert e.evidence_count == 2


# ── KnowledgeRelationship ─────────────────────────────────────────────────────

class TestKnowledgeRelationship:
    def test_frozen(self):
        e1 = _entity("a")
        e2 = _entity("b")
        r = _rel(e1.entity_id, e2.entity_id)
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            r.source_id = "changed"  # type: ignore[misc]

    def test_confidence_validation(self):
        with pytest.raises(ValueError):
            KnowledgeRelationship(
                relationship_id="r1",
                relationship_type=KnowledgeRelationshipType.DEPENDS_ON,
                source_id="a", target_id="b", confidence=1.5,
            )

    def test_self_reference_rejected(self):
        with pytest.raises(ValueError):
            KnowledgeRelationship(
                relationship_id="r1",
                relationship_type=KnowledgeRelationshipType.DEPENDS_ON,
                source_id="same", target_id="same",
            )

    def test_build_deterministic_id(self):
        r1 = KnowledgeRelationship.build(
            KnowledgeRelationshipType.DEPENDS_ON, "a", "b")
        r2 = KnowledgeRelationship.build(
            KnowledgeRelationshipType.DEPENDS_ON, "a", "b")
        assert r1.relationship_id == r2.relationship_id

    def test_triple(self):
        r = _rel("src", "tgt", KnowledgeRelationshipType.OWNS)
        assert r.triple == ("src", "owns", "tgt")


# ── KnowledgeObservation ──────────────────────────────────────────────────────

class TestKnowledgeObservation:
    def test_frozen(self):
        obs = KnowledgeObservation.build("pattern", "Title", "Desc")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            obs.title = "changed"  # type: ignore[misc]

    def test_invalid_severity(self):
        with pytest.raises(ValueError):
            KnowledgeObservation(observation_id="o1", kind="k",
                                 title="t", description="d", severity="fatal")

    def test_build_deterministic(self):
        o1 = KnowledgeObservation.build("pattern", "T", "D", "cap")
        o2 = KnowledgeObservation.build("pattern", "T", "D", "cap")
        assert o1.observation_id == o2.observation_id

    def test_defaults(self):
        obs = KnowledgeObservation.build("k", "T", "D")
        assert obs.confidence == 1.0
        assert obs.severity == "info"
        assert obs.knowledge_version == KNOWLEDGE_VERSION


# ── KnowledgeRecommendation ───────────────────────────────────────────────────

class TestKnowledgeRecommendation:
    def test_frozen(self):
        rec = KnowledgeRecommendation.build("Fix it", "Desc")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            rec.title = "changed"  # type: ignore[misc]

    def test_invalid_priority(self):
        with pytest.raises(ValueError):
            KnowledgeRecommendation(recommendation_id="r1", title="t",
                                    description="d", priority="urgent")

    def test_build_deterministic(self):
        r1 = KnowledgeRecommendation.build("Fix it", "D", "cap")
        r2 = KnowledgeRecommendation.build("Fix it", "D", "cap")
        assert r1.recommendation_id == r2.recommendation_id


# ── KnowledgeMetrics ─────────────────────────────────────────────────────────

class TestKnowledgeMetrics:
    def test_frozen(self):
        m = KnowledgeMetrics()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            m.entity_count = 5  # type: ignore[misc]

    def test_defaults_zero(self):
        m = KnowledgeMetrics()
        assert m.entity_count == 0
        assert m.relationship_count == 0
        assert m.graph_density == 0.0
        assert m.knowledge_generation_time_ms == 0.0


# ── KnowledgeSnapshot ─────────────────────────────────────────────────────────

class TestKnowledgeSnapshot:
    def test_frozen(self):
        s = KnowledgeSnapshot()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            s.scan_id = "changed"  # type: ignore[misc]

    def test_is_reproducible_with_scan_id(self):
        s = KnowledgeSnapshot(scan_id="scan-1")
        assert s.is_reproducible() is True

    def test_is_reproducible_without_scan_id(self):
        s = KnowledgeSnapshot()
        assert s.is_reproducible() is False

    def test_default_knowledge_version(self):
        s = KnowledgeSnapshot()
        assert s.knowledge_version == KNOWLEDGE_VERSION


# ── KnowledgeRegistry ─────────────────────────────────────────────────────────

class TestKnowledgeRegistry:
    def test_register_entity_returns_true_for_new(self):
        reg = KnowledgeRegistry()
        assert reg.register_entity(_entity()) is True

    def test_register_entity_returns_false_for_duplicate(self):
        reg = KnowledgeRegistry()
        e = _entity()
        reg.register_entity(e)
        assert reg.register_entity(e) is False

    def test_duplicate_rejected_count(self):
        reg = KnowledgeRegistry()
        e = _entity()
        reg.register_entity(e)
        reg.register_entity(e)
        assert reg.build_metrics().duplicate_entities_rejected == 1

    def test_get_entity_found(self):
        reg = KnowledgeRegistry()
        e = _entity()
        reg.register_entity(e)
        assert reg.get_entity(e.entity_id) is e

    def test_get_entity_not_found(self):
        reg = KnowledgeRegistry()
        assert reg.get_entity("nonexistent") is None

    def test_get_entities_by_type(self):
        reg = KnowledgeRegistry()
        e1 = _entity("a", KnowledgeEntityType.MODULE)
        e2 = _entity("b", KnowledgeEntityType.OWNER)
        e3 = _entity("c", KnowledgeEntityType.MODULE)
        for e in (e1, e2, e3):
            reg.register_entity(e)
        modules = reg.get_entities_by_type(KnowledgeEntityType.MODULE)
        assert len(modules) == 2

    def test_get_entities_by_capability(self):
        reg = KnowledgeRegistry()
        e1 = _entity("a", cap="cap.pattern")
        e2 = _entity("b", cap="cap.dna")
        reg.register_entity(e1)
        reg.register_entity(e2)
        result = reg.get_entities_by_capability("cap.pattern")
        assert len(result) == 1

    def test_entity_count(self):
        reg, e1, e2, e3 = _populated_registry()
        assert reg.entity_count == 3

    def test_register_relationship_accepts_new(self):
        reg = KnowledgeRegistry()
        e1 = _entity("a"); e2 = _entity("b")
        reg.register_entity(e1); reg.register_entity(e2)
        r = _rel(e1.entity_id, e2.entity_id)
        assert reg.register_relationship(r) is True

    def test_register_relationship_rejects_duplicate(self):
        reg, e1, e2, e3 = _populated_registry()
        r = _rel(e1.entity_id, e2.entity_id)
        assert reg.register_relationship(r) is False

    def test_relationship_count(self):
        reg, e1, e2, e3 = _populated_registry()
        assert reg.relationship_count == 1

    def test_get_relationships_by_source(self):
        reg, e1, e2, e3 = _populated_registry()
        rels = reg.get_relationships_by_source(e1.entity_id)
        assert len(rels) == 1
        assert rels[0].target_id == e2.entity_id

    def test_register_observation(self):
        reg = KnowledgeRegistry()
        obs = KnowledgeObservation.build("pattern", "T", "D")
        reg.register_observation(obs)
        assert reg.observation_count == 1

    def test_register_recommendation(self):
        reg = KnowledgeRegistry()
        rec = KnowledgeRecommendation.build("Fix", "Desc")
        reg.register_recommendation(rec)
        assert reg.recommendation_count == 1

    def test_build_metrics_graph_density(self):
        reg, e1, e2, e3 = _populated_registry()
        metrics = reg.build_metrics()
        # 3 entities, 1 relationship → density = 1/(3*2) = 0.1666...
        assert metrics.graph_density > 0.0

    def test_build_metrics_zero_density_single_entity(self):
        reg = KnowledgeRegistry()
        reg.register_entity(_entity())
        m = reg.build_metrics()
        assert m.graph_density == 0.0

    def test_build_snapshot_scan_id(self):
        reg, *_ = _populated_registry()
        snap = reg.build_snapshot("scan-abc")
        assert snap.scan_id == "scan-abc"

    def test_build_snapshot_capabilities(self):
        reg = KnowledgeRegistry()
        reg.register_entity(_entity("a", cap="cap.dna"))
        reg.register_entity(_entity("b", cap="cap.pattern"))
        snap = reg.build_snapshot("s")
        assert "cap.dna" in snap.capabilities_contributed
        assert "cap.pattern" in snap.capabilities_contributed


# ── KnowledgeGraph ────────────────────────────────────────────────────────────

class TestKnowledgeGraph:
    def _graph(self):
        reg, e1, e2, e3 = _populated_registry()
        return KnowledgeGraph.from_registry(reg), e1, e2, e3

    def test_from_registry_entity_count(self):
        g, e1, e2, e3 = self._graph()
        assert g.entity_count == 3

    def test_from_registry_relationship_count(self):
        g, *_ = self._graph()
        assert g.relationship_count == 1

    def test_get_entity_found(self):
        g, e1, *_ = self._graph()
        assert g.get_entity(e1.entity_id) is e1

    def test_get_entity_not_found(self):
        g, *_ = self._graph()
        assert g.get_entity("nonexistent") is None

    def test_neighbors(self):
        g, e1, e2, e3 = self._graph()
        nbrs = g.neighbors(e1.entity_id)
        assert len(nbrs) == 1
        assert nbrs[0].entity_id == e2.entity_id

    def test_neighbors_no_outgoing(self):
        g, e1, e2, e3 = self._graph()
        nbrs = g.neighbors(e2.entity_id)
        assert nbrs == []

    def test_predecessors(self):
        g, e1, e2, e3 = self._graph()
        preds = g.predecessors(e2.entity_id)
        assert len(preds) == 1
        assert preds[0].entity_id == e1.entity_id

    def test_reachable_from(self):
        g, e1, e2, e3 = self._graph()
        reachable = g.reachable_from(e1.entity_id)
        assert e2.entity_id in reachable

    def test_shortest_path_exists(self):
        g, e1, e2, e3 = self._graph()
        path = g.shortest_path(e1.entity_id, e2.entity_id)
        assert path is not None
        assert path[0] == e1.entity_id
        assert path[-1] == e2.entity_id

    def test_shortest_path_no_path(self):
        g, e1, e2, e3 = self._graph()
        path = g.shortest_path(e2.entity_id, e1.entity_id)
        assert path is None

    def test_empty_registry_graph(self):
        g = KnowledgeGraph.from_registry(KnowledgeRegistry())
        assert g.entity_count == 0
        assert g.relationship_count == 0

    def test_neighbors_filter_by_type(self):
        reg = KnowledgeRegistry()
        e1 = _entity("a"); e2 = _entity("b"); e3 = _entity("c")
        for e in (e1, e2, e3): reg.register_entity(e)
        r1 = _rel(e1.entity_id, e2.entity_id, KnowledgeRelationshipType.DEPENDS_ON)
        r2 = _rel(e1.entity_id, e3.entity_id, KnowledgeRelationshipType.OWNS)
        reg.register_relationship(r1); reg.register_relationship(r2)
        g = KnowledgeGraph.from_registry(reg)
        nbrs_dep = g.neighbors(e1.entity_id, KnowledgeRelationshipType.DEPENDS_ON)
        assert len(nbrs_dep) == 1
        assert nbrs_dep[0].entity_id == e2.entity_id


# ── EngineeringKnowledgeContext ───────────────────────────────────────────────

class TestEngineeringKnowledgeContext:
    def _ctx(self):
        engine = KnowledgeEngine()
        reg = engine.create_registry()
        reg.register_entity(_entity())
        return engine.build_context("scan-abc", reg)

    def test_frozen(self):
        ctx = self._ctx()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ctx.scan_id = "changed"  # type: ignore[misc]

    def test_scan_id(self):
        ctx = self._ctx()
        assert ctx.scan_id == "scan-abc"

    def test_entity_count_delegates(self):
        ctx = self._ctx()
        assert ctx.entity_count == 1

    def test_is_empty_false(self):
        ctx = self._ctx()
        assert ctx.is_empty is False

    def test_is_empty_true(self):
        engine = KnowledgeEngine()
        ctx = engine.build_context("s", engine.create_registry())
        assert ctx.is_empty is True

    def test_summary_string(self):
        ctx = self._ctx()
        s = ctx.summary()
        assert "scan-abc" in s
        assert "entities=1" in s

    def test_knowledge_version(self):
        ctx = self._ctx()
        assert ctx.knowledge_version == KNOWLEDGE_VERSION

    def test_snapshot_scan_id(self):
        ctx = self._ctx()
        assert ctx.snapshot.scan_id == "scan-abc"

    def test_graph_accessible(self):
        ctx = self._ctx()
        assert ctx.graph is not None
        assert ctx.graph.entity_count == 1


# ── KnowledgeEngine ───────────────────────────────────────────────────────────

class TestKnowledgeEngine:
    def test_instantiable(self):
        assert KnowledgeEngine() is not None

    def test_create_registry(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        assert isinstance(reg, KnowledgeRegistry)
        assert reg.entity_count == 0

    def test_build_context_returns_context(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        ctx = eng.build_context("scan-1", reg)
        assert isinstance(ctx, EngineeringKnowledgeContext)

    def test_metrics_timing_populated(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        ctx = eng.build_context("s", reg)
        assert ctx.metrics.knowledge_generation_time_ms >= 0.0

    def test_ingest_entities_accepted_count(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        entities = [_entity(f"mod.{i}") for i in range(5)]
        accepted = eng.ingest_entities(entities, reg)
        assert accepted == 5

    def test_ingest_entities_deduplication(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        e = _entity("a")
        accepted = eng.ingest_entities([e, e, e], reg)
        assert accepted == 1
        assert reg.entity_count == 1

    def test_ingest_relationships_accepted(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        e1 = _entity("a"); e2 = _entity("b")
        reg.register_entity(e1); reg.register_entity(e2)
        r = _rel(e1.entity_id, e2.entity_id)
        accepted = eng.ingest_relationships([r], reg)
        assert accepted == 1

    def test_ingest_observations_knowledge_obs(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        obs = KnowledgeObservation.build("k", "T", "D", "cap")
        count = eng.ingest_observations([obs], "cap", reg)
        assert count == 1
        assert reg.observation_count == 1

    def test_ingest_observations_recommendation_not_counted(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        rec = KnowledgeRecommendation.build("Fix", "Desc")
        count = eng.ingest_observations([rec], "cap", reg)
        assert count == 0
        assert reg.recommendation_count == 1

    def test_ingest_observations_duck_type_bridge(self):
        """Bridge: RepositoryObservation duck type wrapped as KnowledgeObservation."""
        from unittest.mock import MagicMock
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        fake_obs = MagicMock()
        fake_obs.title = "Repeated Rule Violation"
        fake_obs.description = "Rule X appears in 5 files"
        fake_obs.kind = MagicMock()
        fake_obs.kind.value = "pattern"
        fake_obs.severity = "medium"
        fake_obs.confidence = 0.9
        count = eng.ingest_observations([fake_obs], "cap.pattern", reg)
        assert count == 1
        assert reg.observation_count == 1
        obs = reg.all_observations()[0]
        assert obs.kind == "pattern"
        assert obs.created_by == "cap.pattern"

    def test_build_context_with_contributions(self):
        eng = KnowledgeEngine()
        reg = eng.create_registry()
        for i in range(5):
            reg.register_entity(_entity(f"mod.{i}"))
        ctx = eng.build_context("scan-full", reg)
        assert ctx.entity_count == 5
        assert ctx.snapshot.capabilities_contributed == ("cap.test",)


# ── Top-level package exports ─────────────────────────────────────────────────

class TestPackageExports:
    def test_all_imports_from_package(self):
        from venruk.intelligence.knowledge import (
            KNOWLEDGE_VERSION, KnowledgeEntityType, KnowledgeRelationshipType,
            KnowledgeEvidence, KnowledgeMetrics, KnowledgeSnapshot,
            KnowledgeEntity, KnowledgeRelationship,
            KnowledgeObservation, KnowledgeRecommendation,
            KnowledgeRegistry, KnowledgeGraph,
            EngineeringKnowledgeContext, KnowledgeEngine,
        )
        assert KNOWLEDGE_VERSION == "knowledge/1.0"

    def test_backward_compat_ga5b_ga5c_unchanged(self):
        """GA-5B and GA-5C capabilities must remain importable and unchanged."""
        from venruk.intelligence.repository.capabilities import (
            RepositoryPatternCapability, RepositoryDNACapability,
        )
        assert RepositoryPatternCapability.capability_id == "capability.repository_pattern"
        assert RepositoryDNACapability.capability_id == "capability.repository_dna"

    def test_knowledge_engine_constants(self):
        assert KnowledgeEngine.KNOWLEDGE_VERSION == "knowledge/1.0"
        assert "knowledge-engine" in KnowledgeEngine.ENGINE_VERSION
