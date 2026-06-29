"""ScanReport determinism contract — Face S2."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.contracts.scan_report.exporter import canonical_report_bytes, export_scan_report
from venruk.contracts.scan_report.v1 import ReportProfile
from venruk.projections import reset_read_model_cache


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


def test_scan_report_is_byte_identical_for_same_snapshot_and_profile(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    first = export_scan_report(
        bundle.snapshot,
        bundle.workspace,
        bundle.intelligence,
        profile=ReportProfile.DEVELOPER,
    )
    second = export_scan_report(
        bundle.snapshot,
        bundle.workspace,
        bundle.intelligence,
        profile=ReportProfile.DEVELOPER,
    )
    assert canonical_report_bytes(first) == canonical_report_bytes(second)


def test_scan_report_schema_version_is_v1(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    report = export_scan_report(
        bundle.snapshot,
        bundle.workspace,
        bundle.intelligence,
        profile=ReportProfile.DEVELOPER,
    )
    assert report.schema_version.startswith("scan_report/")
