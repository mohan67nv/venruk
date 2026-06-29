"""P1-G1-01 — large-python-app must report seeded vulnerabilities (MRP-01)."""

from __future__ import annotations

from pathlib import Path

from tests.benchmark.run_benchmark import run_all_rules
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode

FIXTURE_ROOT = (
    Path(__file__).resolve().parents[3]
    / "docs/platform_qualification/fixtures/large-python-app"
)
SEED_FILE = "seed_vulnerabilities.py"


def test_large_fixture_has_seed_module() -> None:
    assert (FIXTURE_ROOT / SEED_FILE).is_file()


def test_large_fixture_scan_finds_seeded_patterns() -> None:
    """Full pipeline must report findings (was 0 pre-MRP-01)."""
    scan = ScanService(root_path=FIXTURE_ROOT).scan(scan_mode=ScanMode.QUICK, persist=False)
    assert len(scan.findings) >= 1, "large-python-app must not return zero findings"


def test_seed_file_sast_detects_hardcoded_and_injection() -> None:
    """Direct SAST rule pass on seed module."""
    seed_path = FIXTURE_ROOT / SEED_FILE
    source = seed_path.read_text(encoding="utf-8")
    rule_ids = set(run_all_rules(source, str(seed_path)))
    assert "CC-CRY-001" in rule_ids
    assert len(rule_ids) >= 3
