"""E2E integration — Sprint P5-2 pipeline validation."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner

from venruk.app.scan_service import ScanService
from venruk.cli.app import app
from venruk.core.models import ScanMode
from venruk.plugins.loader import load_builtin_plugins
from venruk.plugins.metadata import get_scanner_metadata_registry
from venruk.plugins.registry import get_registry
from venruk.scanners.rulepack.loader import RulePackLoader
from venruk.sbom import SBOMExporter, SBOMFormat, build_sbom_from_dependencies, collect_sbom_components
from venruk.store import StoreFactory


@pytest.fixture
def small_repo(tmp_path: Path) -> Path:
    root = tmp_path / "small"
    root.mkdir()
    (root / "main.py").write_text("password = 'secret123'\nresult = eval(x)\n")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "small-demo"\nversion = "0.1.0"\n'
        'dependencies = ["requests>=2.28.0"]\n'
    )
    return root


@pytest.fixture
def medium_repo(tmp_path: Path) -> Path:
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(80):
        (root / f"mod_{i:03d}.py").write_text(
            f"def fn_{i}():\n    return eval(str({i}))\n"
        )
    (root / "pyproject.toml").write_text(
        '[project]\nname = "medium-demo"\nversion = "0.1.0"\n'
        'dependencies = ["requests>=2.28.0", "click>=8.0"]\n'
    )
    return root


def test_e2e_small_repo_pipeline(small_repo: Path) -> None:
    """Repo → Registry → Rule Pack → SBOM → Store → CLI."""
    # Scanner registry metadata
    reg = get_registry()
    load_builtin_plugins(reg)
    meta_reg = get_scanner_metadata_registry()
    meta_reg.build_from_plugins(force=True)
    assert meta_reg.get("sast").security_capable
    assert meta_reg.get("sbom").sbom_capable

    # Rule pack load
    loader = RulePackLoader()
    start = time.perf_counter()
    loader.discover_and_load()
    rule_load_ms = (time.perf_counter() - start) * 1000
    assert loader.registry.total_rules == 18
    assert rule_load_ms < 500

    # Scan + persist
    service = ScanService(root_path=small_repo)
    result = service.scan(scan_mode=ScanMode.QUICK, persist=True)
    assert result.scan_id
    assert service.last_persisted

    store = StoreFactory.resolve(small_repo)
    loaded = store.load_scan(result.scan_id)
    assert loaded.scan_id == result.scan_id

    # SBOM generation
    components = collect_sbom_components(small_repo)
    doc = build_sbom_from_dependencies(small_repo, components)
    sbom_json = SBOMExporter().export(doc, SBOMFormat.CYCLONEDX)
    parsed = json.loads(sbom_json)
    assert parsed["bomFormat"] == "CycloneDX"
    assert doc.metadata.confidence.score >= 0.8

    # CLI export
    runner = CliRunner()
    out_file = small_repo / "out.json"
    cli_result = runner.invoke(
        app,
        ["sbom", "export", str(small_repo), "--output", str(out_file), "--format", "cyclonedx"],
    )
    assert cli_result.exit_code == 0, cli_result.stdout + cli_result.stderr
    assert out_file.exists()


def test_e2e_medium_repo_performance(medium_repo: Path) -> None:
    start = time.perf_counter()
    service = ScanService(root_path=medium_repo)
    result = service.scan(scan_mode=ScanMode.QUICK, persist=False)
    duration_s = time.perf_counter() - start
    assert duration_s < 120, f"Medium scan {duration_s:.1f}s exceeds 120s CI budget"
    assert result.findings is not None
    assert len(result.findings) >= 1
    assert "sast" in result.scanners_run
