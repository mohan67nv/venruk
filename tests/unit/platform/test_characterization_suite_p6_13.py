"""P6-13 — full-stack characterization suite gate."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
GATE_PATHS = REPO_ROOT / "scripts" / "ci" / "test-gate-paths.txt"
EVIDENCE_PATH = REPO_ROOT / "docs/architecture/03-integration/phase6/evidence/p6-13-characterization-suite.json"

PHASE6_GATE_MARKERS = tuple(f"p6_{index}" for index in range(2, 14))


def _collect_test_count(stdout: str) -> int:
    for line in stdout.splitlines():
        if " tests collected" in line:
            return int(line.split()[0])
    raise AssertionError(f"could not parse test count from:\n{stdout}")


def test_full_stack_characterization_meets_2400_tests() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "--collect-only"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    count = _collect_test_count(result.stdout)
    assert count >= 2400, f"expected >= 2400 tests, got {count}"


def test_phase6_gate_paths_include_p6_13() -> None:
    lines = GATE_PATHS.read_text(encoding="utf-8").splitlines()
    joined = "\n".join(lines)
    for marker in PHASE6_GATE_MARKERS:
        assert marker in joined, f"missing gate path marker {marker}"
    assert "test_marketplace_revocation_p6_13.py" in joined
    assert "test_p6_13_scenarios.py" in joined


def test_characterization_suite_evidence() -> None:
    demo = Path("docs/operations/PROCUREMENT_DEMO_2031.md")
    diagrams = Path("docs/images/version6_procurement_complete/README.md")
    adr = Path("docs/adr/ADR-023-marketplace-revocation-rotation.md")
    assert demo.is_file()
    assert diagrams.is_file()
    assert adr.is_file()

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "--collect-only"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    count = _collect_test_count(result.stdout)
    evidence = {
        "sprint": "P6-13",
        "tests_collected": count,
        "minimum_required": 2400,
        "phase6_gate_markers": list(PHASE6_GATE_MARKERS),
        "procurement_demo_doc": str(demo),
        "status": "passed" if count >= 2400 else "failed",
    }
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    assert evidence["status"] == "passed"
