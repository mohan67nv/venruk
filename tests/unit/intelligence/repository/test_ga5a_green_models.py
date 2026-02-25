"""GA-5A GREEN tests — domain models."""
from __future__ import annotations
import dataclasses
import pytest
from venruk.intelligence.repository.models import (
    CapabilityDiagnostics, CapabilityStatus, InsightKind, ObservationKind,
    RepositoryInsight, RepositoryIntelligenceMetrics, RepositoryIntelligenceResult,
    RepositoryObservation, RepositoryPattern, RepositoryRecommendation,
)


def _obs(**kw):
    defaults = dict(
        observation_id="obs-1", capability_id="cap.test",
        kind=ObservationKind.SECURITY, title="Test", description="desc",
    )
    defaults.update(kw)
    return RepositoryObservation(**defaults)


def _pat(**kw):
    defaults = dict(
        pattern_id="pat-1", capability_id="cap.test",
        kind=ObservationKind.SECURITY, name="SQL inj", description="desc",
        occurrence_count=3,
    )
    defaults.update(kw)
    return RepositoryPattern(**defaults)


def _insight(**kw):
    defaults = dict(
        insight_id="ins-1", kind=InsightKind.RISK,
        title="Risk", description="desc",
    )
    defaults.update(kw)
    return RepositoryInsight(**defaults)


def _rec(**kw):
    defaults = dict(
        recommendation_id="rec-1", capability_id="cap.test",
        title="Fix it", description="desc", priority=1,
    )
    defaults.update(kw)
    return RepositoryRecommendation(**defaults)


class TestRepositoryObservation:
    def test_frozen(self):
        obs = _obs()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            obs.title = "changed"

    def test_defaults(self):
        obs = _obs()
        assert obs.severity == "info"
        assert obs.confidence == 1.0
        assert obs.affected_files == ()
        assert obs.affected_findings == ()
        assert obs.metadata == {}

    def test_confidence_validation_low(self):
        with pytest.raises(ValueError):
            _obs(confidence=-0.1)

    def test_confidence_validation_high(self):
        with pytest.raises(ValueError):
            _obs(confidence=1.1)

    def test_valid_confidence_boundary(self):
        assert _obs(confidence=0.0).confidence == 0.0
        assert _obs(confidence=1.0).confidence == 1.0

    def test_affected_files_tuple(self):
        obs = _obs(affected_files=("a.py", "b.py"))
        assert obs.affected_files == ("a.py", "b.py")

    def test_kind_enum(self):
        for kind in ObservationKind:
            assert _obs(kind=kind).kind == kind


class TestRepositoryPattern:
    def test_frozen(self):
        pat = _pat()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            pat.name = "changed"

    def test_negative_occurrence_count_raises(self):
        with pytest.raises(ValueError):
            _pat(occurrence_count=-1)

    def test_zero_occurrence_count_valid(self):
        pat = _pat(occurrence_count=0)
        assert pat.occurrence_count == 0

    def test_related_observation_ids(self):
        pat = _pat(related_observation_ids=("obs-1", "obs-2"))
        assert "obs-1" in pat.related_observation_ids


class TestRepositoryInsight:
    def test_frozen(self):
        ins = _insight()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            ins.title = "changed"

    def test_insight_kinds(self):
        for kind in InsightKind:
            assert _insight(kind=kind).kind == kind

    def test_supporting_ids(self):
        ins = _insight(supporting_observation_ids=("obs-1",))
        assert "obs-1" in ins.supporting_observation_ids


class TestRepositoryRecommendation:
    def test_frozen(self):
        rec = _rec()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            rec.title = "changed"

    def test_priority_must_be_1_to_5(self):
        with pytest.raises(ValueError):
            _rec(priority=0)
        with pytest.raises(ValueError):
            _rec(priority=6)

    def test_valid_priority_range(self):
        for p in range(1, 6):
            assert _rec(priority=p).priority == p

    def test_defaults(self):
        rec = _rec()
        assert rec.effort == "medium"
        assert rec.impact == "medium"


class TestRepositoryIntelligenceResult:
    def test_frozen(self):
        result = RepositoryIntelligenceResult()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            result.scan_id = "changed"

    def test_empty_defaults(self):
        r = RepositoryIntelligenceResult()
        assert r.observations == ()
        assert r.patterns == ()
        assert r.insights == ()
        assert r.recommendations == ()
        assert r.is_empty is True

    def test_not_empty_with_observations(self):
        r = RepositoryIntelligenceResult(observations=(_obs(),))
        assert r.is_empty is False

    def test_observations_by_kind(self):
        sec = _obs(observation_id="s1", kind=ObservationKind.SECURITY)
        qual = _obs(observation_id="q1", kind=ObservationKind.QUALITY)
        r = RepositoryIntelligenceResult(observations=(sec, qual))
        assert len(r.observations_by_kind(ObservationKind.SECURITY)) == 1
        assert len(r.observations_by_kind(ObservationKind.QUALITY)) == 1
        assert len(r.observations_by_kind(ObservationKind.DEAD_CODE)) == 0

    def test_recommendations_by_priority(self):
        r3 = _rec(recommendation_id="r3", priority=3)
        r1 = _rec(recommendation_id="r1", priority=1)
        r2 = _rec(recommendation_id="r2", priority=2)
        result = RepositoryIntelligenceResult(recommendations=(r3, r1, r2))
        sorted_recs = result.recommendations_by_priority()
        assert sorted_recs[0].priority == 1
        assert sorted_recs[1].priority == 2
        assert sorted_recs[2].priority == 3

    def test_top_recommendations(self):
        # priorities 1–5 only (validation enforces 1–5)
        recs = tuple(_rec(recommendation_id=f"r{i}", priority=min(i, 5)) for i in range(1, 6))
        result = RepositoryIntelligenceResult(recommendations=recs)
        assert len(result.top_recommendations(3)) == 3
        assert result.top_recommendations(3)[0].priority == 1

    def test_metrics_default(self):
        r = RepositoryIntelligenceResult()
        assert r.metrics.total_observations == 0


class TestCapabilityDiagnostics:
    def test_success_status(self):
        d = CapabilityDiagnostics("cap.test", CapabilityStatus.SUCCESS)
        assert d.status == CapabilityStatus.SUCCESS
        assert d.error_message is None

    def test_failed_status_with_message(self):
        d = CapabilityDiagnostics("cap.test", CapabilityStatus.FAILED, error_message="boom")
        assert d.error_message == "boom"
