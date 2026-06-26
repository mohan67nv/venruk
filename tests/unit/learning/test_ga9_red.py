"""GA-9 RED — Engineering Learning Platform characterization tests."""
from __future__ import annotations
import pytest


class TestRed_9_R1_SnapshotStore:
    def test_snapshot_store_importable(self):
        try:
            from venruk.learning.snapshot import SnapshotStore
        except ImportError:
            pytest.fail("9-R1: SnapshotStore missing")

    def test_snapshot_types_importable(self):
        try:
            from venruk.learning.snapshot import (
                OrganizationSnapshot, HealthSnapshot, ReasoningSnapshot,
                KnowledgeSnapshot, RiskSnapshot, SnapshotRef,
            )
        except ImportError:
            pytest.fail("9-R1: Snapshot types missing")

    def test_snapshots_frozen(self):
        from venruk.learning.snapshot import OrganizationSnapshot
        assert OrganizationSnapshot.__dataclass_params__.frozen

    def test_snapshot_has_content_hash(self):
        from venruk.learning.snapshot import OrganizationSnapshot
        s = OrganizationSnapshot(
            snapshot_id="test", subject_id="org-1",
            snapshot_type="organization", content_hash="abc",
        )
        assert s.content_hash == "abc"

    def test_in_memory_store_importable(self):
        try:
            from venruk.learning.snapshot import InMemorySnapshotStore
        except ImportError:
            pytest.fail("9-R1: InMemorySnapshotStore missing")


class TestRed_9_R2_Timeline:
    def test_timeline_importable(self):
        try:
            from venruk.learning.timeline import Timeline, TimelineEvent, TimelineIndex
        except ImportError:
            pytest.fail("9-R2: Timeline components missing")

    def test_timeline_event_frozen(self):
        from venruk.learning.timeline import TimelineEvent
        assert TimelineEvent.__dataclass_params__.frozen

    def test_timeline_index_has_lookup(self):
        from venruk.learning.timeline import TimelineIndex
        assert hasattr(TimelineIndex(), "lookup_range")


class TestRed_9_R3_Engines:
    def test_pattern_engine_importable(self):
        try:
            from venruk.learning.engines import PatternEngine
        except ImportError:
            pytest.fail("9-R3: PatternEngine missing")

    def test_trend_engine_importable(self):
        try:
            from venruk.learning.engines import TrendEngine
        except ImportError:
            pytest.fail("9-R3: TrendEngine missing")

    def test_evolution_engine_importable(self):
        try:
            from venruk.learning.engines import EvolutionEngine
        except ImportError:
            pytest.fail("9-R3: EvolutionEngine missing")

    def test_outcome_engine_importable(self):
        try:
            from venruk.learning.engines import OutcomeEngine
        except ImportError:
            pytest.fail("9-R3: OutcomeEngine missing")

    def test_historical_search_importable(self):
        try:
            from venruk.learning.engines import HistoricalSearchEngine
        except ImportError:
            pytest.fail("9-R3: HistoricalSearchEngine missing")


class TestRed_9_R4_LearningFabric:
    def test_learning_fabric_importable(self):
        try:
            from venruk.learning.fabric import LearningFabric
        except ImportError:
            pytest.fail("9-R4: LearningFabric missing")

    def test_learning_fabric_has_snapshot_now(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "snapshot_now")

    def test_learning_fabric_has_patterns(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "patterns")

    def test_learning_fabric_has_trends(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "trends")

    def test_learning_fabric_has_timeline(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "timeline")

    def test_learning_fabric_has_historical_search(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "historical_search")

    def test_learning_fabric_has_outcomes(self):
        from venruk.learning.fabric import LearningFabric
        assert hasattr(LearningFabric(), "outcomes")