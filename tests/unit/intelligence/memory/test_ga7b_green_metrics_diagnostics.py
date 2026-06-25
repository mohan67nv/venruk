"""GA-7B GREEN — MemoryMetrics and MemoryDiagnostics contract tests."""
from __future__ import annotations
import pytest
from venruk.intelligence.memory.metrics import MemoryMetrics
from venruk.intelligence.memory.diagnostics import MemoryDiagnostics, MergeDiagnostic
from venruk.intelligence.memory.models import MEMORY_VERSION, GRAPH_VERSION


class TestMemoryMetrics:
    def test_frozen(self):
        m = MemoryMetrics()
        with pytest.raises((AttributeError, TypeError)):
            m.total_nodes = 5

    def test_defaults_zero(self):
        m = MemoryMetrics()
        assert m.total_nodes == 0
        assert m.total_scans_merged == 0
        assert m.avg_merge_time_ms == 0.0

    def test_total_changes(self):
        m = MemoryMetrics(nodes_added_total=3, nodes_updated_total=2, edges_added_total=5)
        assert m.total_changes == 10

    def test_has_activity_false(self):
        m = MemoryMetrics()
        assert not m.has_activity

    def test_has_activity_true(self):
        m = MemoryMetrics(total_scans_merged=1)
        assert m.has_activity

    def test_memory_version(self):
        m = MemoryMetrics()
        assert m.memory_version == MEMORY_VERSION


class TestMergeDiagnostic:
    def test_frozen(self):
        d = MergeDiagnostic(scan_id="s1")
        with pytest.raises((AttributeError, TypeError)):
            d.scan_id = "changed"

    def test_had_warnings_false(self):
        d = MergeDiagnostic(scan_id="s1")
        assert not d.had_warnings

    def test_had_warnings_true(self):
        d = MergeDiagnostic(scan_id="s1", warnings=("w1",))
        assert d.had_warnings


class TestMemoryDiagnostics:
    def test_frozen(self):
        d = MemoryDiagnostics()
        with pytest.raises((AttributeError, TypeError)):
            d.repo_id = "changed"

    def test_all_merges_succeeded_empty(self):
        d = MemoryDiagnostics()
        assert d.all_merges_succeeded

    def test_all_merges_succeeded_true(self):
        d = MemoryDiagnostics(
            merge_diagnostics=(MergeDiagnostic("s1", succeeded=True),)
        )
        assert d.all_merges_succeeded

    def test_all_merges_succeeded_false(self):
        d = MemoryDiagnostics(
            merge_diagnostics=(MergeDiagnostic("s1", succeeded=False),)
        )
        assert not d.all_merges_succeeded

    def test_total_warnings(self):
        d = MemoryDiagnostics(
            merge_diagnostics=(
                MergeDiagnostic("s1", warnings=("w1", "w2")),
                MergeDiagnostic("s2", warnings=("w3",)),
            )
        )
        assert d.total_warnings == 3

    def test_has_errors_false(self):
        d = MemoryDiagnostics()
        assert not d.has_errors

    def test_has_errors_true(self):
        d = MemoryDiagnostics(last_error="Something failed.")
        assert d.has_errors

    def test_versions(self):
        d = MemoryDiagnostics()
        assert d.memory_version == MEMORY_VERSION
        assert d.graph_version == GRAPH_VERSION
