"""
Unit tests for ScanService.

These tests verify:
  - ScanService.scan() returns a valid ScanResult.
  - last_manifest and last_graph are populated after scan().
  - Orchestrator.run() delegates to ScanService and produces the same
    result shape (backward-compat contract).
  - ScanResult fields (project_name, scanners_run, scan_mode, scores,
    findings list) are present and correctly typed.

Heavy intelligence stages (graph, AST, tech-debt, ownership, risk,
reachability) are tested through the integration test suite.  Here we
run the full stack on a tiny, harmless project so we don't need mocks
for every dependency.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.app.scan_service import ScanService
from codecto.core.models import ScanMode, ScanResult
from codecto.core.orchestrator import Orchestrator
from codecto.plugins.registry import PluginRegistry, reset_registry


@pytest.fixture(autouse=True)
def isolated_registry() -> None:
    """Reset the global plugin registry between tests."""
    reset_registry()
    yield
    reset_registry()


@pytest.fixture
def tiny_project(tmp_path: Path) -> Path:
    """A minimal Python project that won't trigger real findings."""
    (tmp_path / "main.py").write_text("def hello() -> str:\n    return 'hi'\n")
    return tmp_path


class TestScanServiceBasicBehaviour:
    def test_returns_scan_result(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result, ScanResult)

    def test_project_name_set(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.project_name  # non-empty string

    def test_findings_is_a_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.findings, list)

    def test_scores_present(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scores is not None
        assert 0.0 <= result.scores.overall_score <= 100.0

    def test_scan_mode_quick_by_default(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scan_mode == ScanMode.QUICK

    def test_scanner_names_list_populated(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan(modules=["secrets"])
        assert "secrets" in result.scanners_run

    def test_duration_is_non_negative(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.duration_seconds >= 0.0

    def test_last_manifest_populated_after_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan()
        assert service.last_manifest is not None
        assert service.last_manifest.root_path == str(tiny_project)

    def test_last_graph_populated_after_scan(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        service.scan()
        assert service.last_graph is not None

    def test_files_scanned_non_negative(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.files_scanned >= 0

    def test_explicit_modules_respected(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan(modules=["sast", "quality"])
        assert set(result.scanners_run) == {"sast", "quality"}


class TestScanServiceResultShape:
    def test_scan_id_is_set(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert result.scan_id  # non-empty

    def test_languages_detected_is_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.languages_detected, list)

    def test_frameworks_detected_is_list(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.frameworks_detected, list)

    def test_metadata_is_dict(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert isinstance(result.metadata, dict)

    def test_risk_attribution_in_metadata(self, tiny_project: Path) -> None:
        service = ScanService(root_path=tiny_project)
        result = service.scan()
        assert "risk_attribution" in result.metadata


class TestOrchestratorDelegation:
    """Verify backward-compat: Orchestrator.run() == ScanService.scan() in shape."""

    def test_orchestrator_run_returns_scan_result(self, tiny_project: Path) -> None:
        result = Orchestrator(root_path=tiny_project).run()
        assert isinstance(result, ScanResult)

    def test_orchestrator_manifest_attr_set_after_run(
        self, tiny_project: Path
    ) -> None:
        orch = Orchestrator(root_path=tiny_project)
        orch.run()
        assert orch._manifest is not None

    def test_orchestrator_graph_attr_set_after_run(
        self, tiny_project: Path
    ) -> None:
        orch = Orchestrator(root_path=tiny_project)
        orch.run()
        assert orch.graph is not None

    def test_orchestrator_accepts_same_kwargs(self, tiny_project: Path) -> None:
        orch = Orchestrator(root_path=tiny_project)
        result = orch.run(
            modules=["secrets"],
            scan_mode=ScanMode.QUICK,
            changed_only=False,
            ai_filter=False,
        )
        assert isinstance(result, ScanResult)

    def test_orchestrator_and_service_produce_equivalent_scan_mode(
        self, tiny_project: Path
    ) -> None:
        orch_result = Orchestrator(root_path=tiny_project).run()
        svc_result = ScanService(root_path=tiny_project).scan()
        assert orch_result.scan_mode == svc_result.scan_mode

    def test_orchestrator_scanners_run_matches_service(
        self, tiny_project: Path
    ) -> None:
        modules = ["secrets"]
        orch_result = Orchestrator(root_path=tiny_project).run(modules=modules)
        reset_registry()
        svc_result = ScanService(root_path=tiny_project).scan(modules=modules)
        assert set(orch_result.scanners_run) == set(svc_result.scanners_run)
