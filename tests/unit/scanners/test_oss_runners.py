"""OSS runner unit tests (MRP-04 / ES4)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.core.models import ProjectManifest, ScanContext, ScanMode
from venruk.scanners.external.plugin import ExternalScannerPlugin
from venruk.scanners.external.runners import RUNNER_REGISTRY, run_oss_runners
from venruk.scanners.external.runners.semgrep import SemgrepRunner


def test_runner_registry_has_certified_tools() -> None:
    assert set(RUNNER_REGISTRY) >= {"semgrep", "trivy", "gitleaks"}


@patch("venruk.scanners.external.runners.base.shutil.which", return_value="/usr/bin/semgrep")
@patch("venruk.scanners.external.runners.base.subprocess.run")
def test_semgrep_runner_success(mock_run: MagicMock, _which: MagicMock, tmp_path: Path) -> None:
    reports = tmp_path / ".venruk-reports"

    def _write_report(*args, **kwargs):
        reports.mkdir(parents=True, exist_ok=True)
        (reports / "semgrep.json").write_text('{"results": [], "errors": []}')
        return MagicMock(returncode=0, stdout="", stderr="")

    mock_run.side_effect = _write_report
    result = SemgrepRunner().run(tmp_path, reports)
    assert result.ok
    assert result.report_path.endswith("semgrep.json")


@patch("venruk.scanners.external.runners.base.shutil.which", return_value=None)
def test_run_oss_runners_skips_missing_binary(_which: MagicMock, tmp_path: Path) -> None:
    msgs = run_oss_runners(["semgrep"], tmp_path)
    assert any("skipped" in m for m in msgs)


@patch("venruk.scanners.external.runners.base.shutil.which", return_value="/usr/bin/semgrep")
@patch("venruk.scanners.external.runners.base.subprocess.run")
def test_scanner_stage_auto_includes_external(
    mock_run: MagicMock, _which: MagicMock, tmp_path: Path
) -> None:
    from venruk.core.config import VenrukConfig
    from venruk.pipeline.context import PipelineContext
    from venruk.plugins.registry import PluginRegistry
    from venruk.stages.discovery import DiscoveryStage
    from venruk.stages.scanning import ScannerStage

    (tmp_path / "app.py").write_text("x = 1\n")
    reports = tmp_path / ".venruk-reports"
    reports.mkdir()
    finding_payload = json.dumps(
        {
            "results": [
                {
                    "check_id": "test.rule",
                    "path": "app.py",
                    "start": {"line": 1, "col": 1},
                    "end": {"line": 1, "col": 2},
                    "extra": {"severity": "ERROR", "message": "test"},
                }
            ],
            "errors": [],
        }
    )

    def _write_report(*args, **kwargs):
        reports.mkdir(parents=True, exist_ok=True)
        (reports / "semgrep.json").write_text(finding_payload)
        return MagicMock(returncode=0, stdout="", stderr="")

    mock_run.side_effect = _write_report

    config = VenrukConfig()
    registry = PluginRegistry()
    ctx = PipelineContext(
        root_path=tmp_path,
        config=config,
        registry=registry,
        oss_runners=["semgrep"],
    )
    ctx = DiscoveryStage(config).run(ctx)
    ctx = ScannerStage(config).run(ctx)
    assert "external" in ctx.scanner_names
    assert any(f.scanner == "external-semgrep" for f in ctx.scanner_findings)


def test_gitleaks_parser(tmp_path: Path) -> None:
    reports = tmp_path / ".venruk-reports"
    reports.mkdir()
    (reports / "gitleaks.json").write_text(
        json.dumps(
            [
                {
                    "RuleID": "aws-access-key",
                    "Description": "AWS key",
                    "File": "secrets.env",
                    "StartLine": 2,
                    "EndLine": 2,
                }
            ]
        )
    )
    manifest = ProjectManifest(
        root_path=str(tmp_path),
        source_files=[],
    )
    findings = ExternalScannerPlugin().scan(
        ScanContext(manifest=manifest, config={}, scan_mode=ScanMode.QUICK)
    )
    assert len(findings) == 1
    assert findings[0].scanner == "external-gitleaks"
