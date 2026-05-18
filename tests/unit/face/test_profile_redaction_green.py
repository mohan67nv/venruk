"""Profile redaction contract — Face S2."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.contracts.scan_report.exporter import apply_profile_redaction, export_scan_report
from venruk.contracts.scan_report.v1 import (
    DEVELOPER_ONLY_INTELLIGENCE_KEYS,
    EXECUTIVE_MAX_DECISIONS,
    ReportProfile,
)
from venruk.intelligence.services import derive_intelligence
from venruk.projections import reset_read_model_cache
from venruk.workspace import create_workspace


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


def test_executive_profile_strips_developer_only_intelligence_keys(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    developer = apply_profile_redaction(intel.to_dict(), ReportProfile.DEVELOPER)
    executive = apply_profile_redaction(intel.to_dict(), ReportProfile.EXECUTIVE)

    for key in DEVELOPER_ONLY_INTELLIGENCE_KEYS:
        assert key in developer.get("recommendations", {})
        assert key not in executive.get("recommendations", {})

    exec_items = executive["recommendations"]["decision_queue"]["items"]
    dev_items = developer["recommendations"]["decision_queue"]["items"]
    assert len(exec_items) <= EXECUTIVE_MAX_DECISIONS
    assert len(exec_items) <= len(dev_items)


def test_face_service_executive_report_applies_redaction(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False, report_profile=ReportProfile.EXECUTIVE)
    report = bundle.report.to_dict()
    assert report["profile"] == "executive"
    recommendations = report["intelligence"]["recommendations"]
    for key in DEVELOPER_ONLY_INTELLIGENCE_KEYS:
        assert key not in recommendations

    direct = export_scan_report(
        bundle.snapshot,
        bundle.workspace,
        bundle.intelligence,
        profile=ReportProfile.EXECUTIVE,
    ).to_dict()
    assert direct["intelligence"]["recommendations"].keys() == recommendations.keys()
