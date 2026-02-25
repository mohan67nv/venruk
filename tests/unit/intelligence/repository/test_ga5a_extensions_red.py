"""
GA-5A Extensions — RED characterization tests.

All tests MUST FAIL before implementation.

Gaps proven:
  EXT-R1   RepositoryKnowledgeSnapshot does not exist
  EXT-R2   RepositoryMetrics (expanded) does not exist at module level
  EXT-R3   RepositoryDiagnostics does not exist
  EXT-R4   CapabilityResult does not exist
  EXT-R5   RepositoryCapabilityRegistry alias does not exist
  EXT-R6   RepositoryIntelligenceResult missing knowledge_snapshot
  EXT-R7   RepositoryIntelligenceResult missing capability_results
  EXT-R8   Performance constants not declared
  EXT-R9   RepositoryKnowledgeSnapshot has required provenance fields
"""
from __future__ import annotations
import pytest


class TestExt_R1_KnowledgeSnapshotMissing:
    def test_snapshot_importable(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot  # noqa
        except ImportError:
            pytest.fail("EXT-R1: RepositoryKnowledgeSnapshot missing")

    def test_snapshot_is_frozen(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            assert RepositoryKnowledgeSnapshot.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("EXT-R1b: not frozen")

    def test_snapshot_has_scan_id(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "scan_id" in fields
        except ImportError:
            pytest.fail("EXT-R1c")

    def test_snapshot_has_engine_version(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "engine_version" in fields
        except ImportError:
            pytest.fail("EXT-R1d")

    def test_snapshot_has_repository_commit(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "repository_commit" in fields
        except ImportError:
            pytest.fail("EXT-R1e")

    def test_snapshot_has_graph_hash(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "graph_hash" in fields
        except ImportError:
            pytest.fail("EXT-R1f")

    def test_snapshot_has_policy_version(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "policy_version" in fields
        except ImportError:
            pytest.fail("EXT-R1g")

    def test_snapshot_has_store_version(self):
        try:
            from venruk.intelligence.repository.models import RepositoryKnowledgeSnapshot
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryKnowledgeSnapshot)}
            assert "store_version" in fields
        except ImportError:
            pytest.fail("EXT-R1h")

    def test_snapshot_importable_from_package(self):
        try:
            from venruk.intelligence.repository import RepositoryKnowledgeSnapshot  # noqa
        except ImportError:
            pytest.fail("EXT-R1i: not exported from package __init__")


class TestExt_R2_RepositoryMetricsMissing:
    def test_repository_metrics_importable(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics  # noqa
        except ImportError:
            pytest.fail("EXT-R2: RepositoryMetrics missing")

    def test_repository_metrics_has_peak_memory(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryMetrics)}
            assert "peak_memory_bytes" in fields
        except ImportError:
            pytest.fail("EXT-R2b")

    def test_repository_metrics_has_index_hits(self):
        try:
            from venruk.intelligence.repository.models import RepositoryMetrics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryMetrics)}
            assert "index_hits" in fields
        except ImportError:
            pytest.fail("EXT-R2c")


class TestExt_R3_RepositoryDiagnosticsMissing:
    def test_diagnostics_importable(self):
        try:
            from venruk.intelligence.repository.models import RepositoryDiagnostics  # noqa
        except ImportError:
            pytest.fail("EXT-R3: RepositoryDiagnostics missing")

    def test_diagnostics_is_frozen(self):
        try:
            from venruk.intelligence.repository.models import RepositoryDiagnostics
            assert RepositoryDiagnostics.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("EXT-R3b")

    def test_diagnostics_has_warnings(self):
        try:
            from venruk.intelligence.repository.models import RepositoryDiagnostics
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryDiagnostics)}
            assert "warnings" in fields
        except ImportError:
            pytest.fail("EXT-R3c")


class TestExt_R4_CapabilityResultMissing:
    def test_capability_result_importable(self):
        try:
            from venruk.intelligence.repository.models import CapabilityResult  # noqa
        except ImportError:
            pytest.fail("EXT-R4: CapabilityResult missing")

    def test_capability_result_is_frozen(self):
        try:
            from venruk.intelligence.repository.models import CapabilityResult
            assert CapabilityResult.__dataclass_params__.frozen
        except ImportError:
            pytest.fail("EXT-R4b")

    def test_capability_result_has_observations(self):
        try:
            from venruk.intelligence.repository.models import CapabilityResult
            import dataclasses
            fields = {f.name for f in dataclasses.fields(CapabilityResult)}
            assert "observations" in fields
            assert "patterns" in fields
            assert "recommendations" in fields
        except ImportError:
            pytest.fail("EXT-R4c")


class TestExt_R5_RegistryAlias:
    def test_repository_capability_registry_exists(self):
        try:
            from venruk.intelligence.repository.registry import RepositoryCapabilityRegistry  # noqa
        except ImportError:
            pytest.fail("EXT-R5: RepositoryCapabilityRegistry alias missing")

    def test_alias_importable_from_package(self):
        try:
            from venruk.intelligence.repository import RepositoryCapabilityRegistry  # noqa
        except ImportError:
            pytest.fail("EXT-R5b: not in package __init__")


class TestExt_R6_R7_ResultExtensions:
    def test_result_has_knowledge_snapshot(self):
        try:
            from venruk.intelligence.repository.models import RepositoryIntelligenceResult
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryIntelligenceResult)}
            assert "knowledge_snapshot" in fields
        except ImportError:
            pytest.fail("EXT-R6: knowledge_snapshot missing from result")

    def test_result_has_capability_results(self):
        try:
            from venruk.intelligence.repository.models import RepositoryIntelligenceResult
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryIntelligenceResult)}
            assert "capability_results" in fields
        except ImportError:
            pytest.fail("EXT-R7: capability_results missing from result")

    def test_result_has_repository_diagnostics(self):
        try:
            from venruk.intelligence.repository.models import RepositoryIntelligenceResult
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryIntelligenceResult)}
            assert "repository_diagnostics" in fields
        except ImportError:
            pytest.fail("EXT-R7b: repository_diagnostics missing")

    def test_result_has_repository_metrics(self):
        try:
            from venruk.intelligence.repository.models import RepositoryIntelligenceResult
            import dataclasses
            fields = {f.name for f in dataclasses.fields(RepositoryIntelligenceResult)}
            assert "repository_metrics" in fields
        except ImportError:
            pytest.fail("EXT-R7c: repository_metrics missing")


class TestExt_R8_PerformanceConstants:
    def test_performance_budget_importable(self):
        try:
            from venruk.intelligence.repository.performance import PerformanceBudget  # noqa
        except ImportError:
            pytest.fail("EXT-R8: PerformanceBudget missing")

    def test_resource_policy_importable(self):
        try:
            from venruk.intelligence.repository.performance import ResourcePolicy  # noqa
        except ImportError:
            pytest.fail("EXT-R8b: ResourcePolicy missing")
