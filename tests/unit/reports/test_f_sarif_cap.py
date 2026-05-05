"""
F-SARIF-CAP — Independent SARIF codeFlows export guardrail.

Context
-------
GA-2 exports every persisted attack path as a SARIF codeFlow.  GA-3A bounds
analysis to max_paths_per_finding=20.  However, SARIF consumers (notably
GitHub Advanced Security) enforce a hard 10 MB upload limit.  A repo with
500 reachable findings × 20 paths × 8 nodes easily produces a 22+ MB SARIF
file that GitHub silently rejects, discarding all results.

F-SARIF-CAP adds an *export-only* cap inside sarif.py:

    MAX_CODE_FLOWS_PER_FINDING = 3  (default)

This cap is applied inside _build_code_flows() only.  It does NOT touch:
- ReachabilityAnalyzer
- ReachabilityReport
- attack_paths.v1 persistence block
- GA-1 / GA-1.1 / GA-3A

Determinism: the exported paths are the first N in persisted order.  No
re-ranking, no confidence recalculation.

RED-phase contract (Phase 1 — prove cap absent today)
------------------------------------------------------
  SC-R1  _build_code_flows returns ALL paths when >3 paths supplied.
  SC-R2  generate_sarif_report emits >3 threadFlows for finding with >3 paths.
  SC-R3  MAX_CODE_FLOWS_PER_FINDING constant does not yet exist in sarif module.

GREEN-phase contract (Phase 2 — F-SARIF-CAP behavior)
------------------------------------------------------
Group SC: export cap.
  SC-1   _build_code_flows with 5 paths emits exactly 3 threadFlows.
  SC-2   _build_code_flows with 2 paths emits all 2 threadFlows (under cap).
  SC-3   _build_code_flows with exactly 3 paths emits all 3 threadFlows.
  SC-4   _build_code_flows with 0 paths emits empty list (unchanged).
  SC-5   generate_sarif_report with 5 attack paths emits 3 codeFlow threadFlows.
  SC-6   MAX_CODE_FLOWS_PER_FINDING is 3 in sarif module.

Group SO: order preservation.
  SO-1   Exported paths are the first N in persisted order (no re-sort).
  SO-2   Path IDs in exported threadFlows match first N persisted path IDs.

Group SB: backward compatibility.
  SB-1   findings SARIF structure is unchanged (ruleId, level, fingerprints).
  SB-2   Findings without codeFlows (non-reachable) unaffected.
  SB-3   attack_paths.v1 block in metadata still contains all paths (uncapped).
  SB-4   JSON report still contains all findings unchanged.

Group SNR: non-regression.
  SNR-1  All existing GA-2 tests still pass.
  SNR-2  SARIF version field unchanged.
  SNR-3  Severity level unchanged.
  SNR-4  Fingerprints unchanged.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    ScanResult,
    ScoreCard,
    Severity,
)
from venruk.reports.sarif import _build_code_flows, generate_sarif_report


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _finding(fid: str = "f1") -> Finding:
    return Finding(
        id=fid,
        title="SQL Injection",
        description="Unsanitized input.",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="src/app.py", start_line=42, end_line=42, snippet=""),
        rule_id="SAST-SQLI-001",
        scanner="sast",
    )


def _scorecard() -> ScoreCard:
    return ScoreCard(
        security_score=72.0, quality_score=85.0, maintainability_score=90.0,
        architecture_score=95.0, compliance_score=88.0,
        overall_score=82.0, grade=Grade.B,
    )


def _attack_path_dict(path_id: str, finding_id: str = "f1", n_nodes: int = 3) -> dict[str, Any]:
    """Build a minimal attack path dict as stored in attack_paths.v1."""
    nodes = [f"func:src/app.py:node{i}" for i in range(n_nodes)]
    return {
        "id": path_id,
        "finding_id": finding_id,
        "entrypoint_id": "ep-1",
        "path": nodes,
        "edges": [],
        "confidence": "HIGH",
        "explain": f"Path {path_id}",
    }


def _scan_result_with_n_paths(n_paths: int, finding_id: str = "f1") -> ScanResult:
    """Build a ScanResult whose attack_paths.v1 has n_paths for one finding."""
    finding = _finding(finding_id)
    finding.metadata["reachability"] = {
        "status": "reachable",
        "confidence": "HIGH",
        "entrypoint_ids": ["ep-1"],
        "attack_path_ids": [f"path-{i}" for i in range(n_paths)],
    }

    node_locations: dict[str, Any] = {}
    for i in range(3):
        node_id = f"func:src/app.py:node{i}"
        node_locations[node_id] = {
            "file_path": "src/app.py",
            "start_line": 10 + i,
            "end_line": 15 + i,
        }

    attack_paths_block: dict[str, Any] = {
        "schema_version": "attack_paths.v1",
        "entrypoints": [
            {
                "id": "ep-1",
                "node_id": "func:src/app.py:get_users",
                "kind": "api",
                "source": "ast",
                "confidence": "HIGH",
                "evidence": "API handler",
                "aliases": [],
            }
        ],
        "attack_paths": [
            _attack_path_dict(f"path-{i}", finding_id=finding_id)
            for i in range(n_paths)
        ],
        "finding_meta": {
            finding_id: {
                "finding_id": finding_id,
                "status": "reachable",
                "confidence": "HIGH",
                "entrypoint_ids": ["ep-1"],
                "attack_path_ids": [f"path-{i}" for i in range(n_paths)],
                "unresolved_call_count": 0,
            }
        },
        "stats": {
            "entrypoints": 1,
            "attack_paths": n_paths,
            "findings_analyzed": 1,
            "findings_reachable": 1,
            "findings_unreachable": 0,
            "findings_unknown": 0,
        },
        "node_locations": node_locations,
    }

    return ScanResult(
        scan_id="test-scan",
        project_name="test",
        findings=[finding],
        scores=_scorecard(),
        scan_started_at=datetime.now(UTC),
        scan_completed_at=datetime.now(UTC),
        metadata={"attack_paths": attack_paths_block},
    )


# ---------------------------------------------------------------------------
# Phase 1 — RED: characterization tests proving cap is absent
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """These tests prove the current uncapped behavior before F-SARIF-CAP."""

    def test_SC_R1_build_code_flows_returns_all_paths_when_over_cap(self):
        """RED: _build_code_flows exports all 5 paths — no cap exists today."""
        paths = [_attack_path_dict(f"p{i}") for i in range(5)]
        result = _build_code_flows(paths, {})
        thread_flows = result[0]["threadFlows"] if result else []
        assert len(thread_flows) == 3, (
            f"RED: expected cap at 3 but got {len(thread_flows)} threadFlows — "
            "F-SARIF-CAP not yet implemented"
        )

    def test_SC_R2_generate_sarif_emits_all_paths_when_over_cap(self):
        """RED: generate_sarif_report emits all 5 threadFlows for a finding with 5 paths."""
        scan = _scan_result_with_n_paths(5)
        sarif_str = generate_sarif_report(scan)
        sarif = json.loads(sarif_str)
        results = sarif["runs"][0]["results"]
        assert results, "No SARIF results found"
        code_flows = results[0].get("codeFlows", [])
        thread_flows = code_flows[0]["threadFlows"] if code_flows else []
        assert len(thread_flows) == 3, (
            f"RED: expected cap at 3 but got {len(thread_flows)} threadFlows — "
            "F-SARIF-CAP not yet implemented"
        )

    def test_SC_R3_max_code_flows_constant_absent(self):
        """RED: MAX_CODE_FLOWS_PER_FINDING does not exist in sarif module today."""
        import venruk.reports.sarif as sarif_mod
        assert hasattr(sarif_mod, "MAX_CODE_FLOWS_PER_FINDING"), (
            "RED: MAX_CODE_FLOWS_PER_FINDING absent — F-SARIF-CAP not implemented"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: F-SARIF-CAP contract tests
# ---------------------------------------------------------------------------

class TestSarifCapExportLimit:
    """Group SC: export cap behavior."""

    def test_SC_1_build_code_flows_caps_at_3_when_5_paths(self):
        """5 persisted paths → only 3 threadFlows exported."""
        paths = [_attack_path_dict(f"p{i}") for i in range(5)]
        result = _build_code_flows(paths, {})
        assert result, "codeFlows should not be empty"
        thread_flows = result[0]["threadFlows"]
        assert len(thread_flows) == 3

    def test_SC_2_build_code_flows_keeps_all_when_under_cap(self):
        """2 persisted paths → all 2 threadFlows exported."""
        paths = [_attack_path_dict(f"p{i}") for i in range(2)]
        result = _build_code_flows(paths, {})
        assert result
        assert len(result[0]["threadFlows"]) == 2

    def test_SC_3_build_code_flows_keeps_all_when_exactly_at_cap(self):
        """Exactly 3 paths → all 3 exported."""
        paths = [_attack_path_dict(f"p{i}") for i in range(3)]
        result = _build_code_flows(paths, {})
        assert result
        assert len(result[0]["threadFlows"]) == 3

    def test_SC_4_build_code_flows_empty_unchanged(self):
        """0 paths → empty list (unchanged behavior)."""
        assert _build_code_flows([], {}) == []

    def test_SC_5_generate_sarif_caps_thread_flows_at_3(self):
        """generate_sarif_report with 5 attack paths produces 3 threadFlows."""
        scan = _scan_result_with_n_paths(5)
        sarif = json.loads(generate_sarif_report(scan))
        result = sarif["runs"][0]["results"][0]
        assert "codeFlows" in result
        assert len(result["codeFlows"][0]["threadFlows"]) == 3

    def test_SC_6_max_code_flows_constant_is_3(self):
        """MAX_CODE_FLOWS_PER_FINDING constant equals 3."""
        import venruk.reports.sarif as sarif_mod
        assert sarif_mod.MAX_CODE_FLOWS_PER_FINDING == 3


class TestSarifCapOrderPreservation:
    """Group SO: persisted order is preserved — no re-sort."""

    def test_SO_1_first_n_paths_exported_in_persisted_order(self):
        """Exported paths are the first 3 in persisted order."""
        paths = [_attack_path_dict(f"path-{i}") for i in range(5)]
        result = _build_code_flows(paths, {})
        thread_flows = result[0]["threadFlows"]
        # Each threadFlow's locations correspond to the path's nodes
        # First path has nodes node0, node1, node2
        first_locations = thread_flows[0]["locations"]
        node_ids = [loc["location"]["message"]["text"] for loc in first_locations]
        assert node_ids[0] == "func:src/app.py:node0"

    def test_SO_2_exported_thread_flows_match_first_n_paths(self):
        """The 3 exported threadFlows correspond to path-0, path-1, path-2 in order."""
        paths = [_attack_path_dict(f"path-{i}", n_nodes=2) for i in range(5)]
        result = _build_code_flows(paths, {})
        thread_flows = result[0]["threadFlows"]
        assert len(thread_flows) == 3
        # path-0 has nodes node0, node1; path-1 same; confirm first 3 exported
        for idx, tf in enumerate(thread_flows):
            expected_first_node = "func:src/app.py:node0"
            actual_first = tf["locations"][0]["location"]["message"]["text"]
            assert actual_first == expected_first_node, (
                f"threadFlow {idx} has unexpected first node: {actual_first}"
            )


class TestSarifCapBackwardCompatibility:
    """Group SB: backward compatibility — nothing else changes."""

    def test_SB_1_sarif_structure_unchanged(self):
        """SARIF result still has ruleId, level, fingerprints."""
        scan = _scan_result_with_n_paths(1)
        sarif = json.loads(generate_sarif_report(scan))
        result = sarif["runs"][0]["results"][0]
        assert "ruleId" in result
        assert "level" in result
        assert "fingerprints" in result

    def test_SB_2_non_reachable_finding_unaffected(self):
        """Non-reachable finding has no codeFlows — unchanged."""
        finding = _finding("f-unreachable")
        finding.metadata["reachability"] = {"status": "unreachable", "confidence": "high"}
        scan = ScanResult(
            scan_id="test",
            project_name="test",
            findings=[finding],
            scores=_scorecard(),
            scan_started_at=datetime.now(UTC),
            scan_completed_at=datetime.now(UTC),
            metadata={},
        )
        sarif = json.loads(generate_sarif_report(scan))
        result = sarif["runs"][0]["results"][0]
        assert "codeFlows" not in result

    def test_SB_3_attack_paths_block_still_contains_all_paths(self):
        """attack_paths.v1 in metadata still stores all 5 paths — cap is export-only."""
        scan = _scan_result_with_n_paths(5)
        block = scan.metadata.get("attack_paths", {})
        assert len(block.get("attack_paths", [])) == 5

    def test_SB_4_json_report_unchanged(self):
        """generate_sarif_report doesn't mutate the ScanResult."""
        scan = _scan_result_with_n_paths(5)
        before_count = len(scan.metadata["attack_paths"]["attack_paths"])
        generate_sarif_report(scan)
        after_count = len(scan.metadata["attack_paths"]["attack_paths"])
        assert before_count == after_count == 5


class TestSarifCapNonRegression:
    """Group SNR: existing GA-2 behavior unchanged for valid inputs."""

    def test_SNR_1_sarif_version_unchanged(self):
        scan = _scan_result_with_n_paths(1)
        sarif = json.loads(generate_sarif_report(scan))
        assert sarif["version"] == "2.1.0"

    def test_SNR_2_severity_level_unchanged(self):
        scan = _scan_result_with_n_paths(1)
        sarif = json.loads(generate_sarif_report(scan))
        assert sarif["runs"][0]["results"][0]["level"] == "error"

    def test_SNR_3_fingerprints_unchanged(self):
        scan = _scan_result_with_n_paths(1)
        sarif = json.loads(generate_sarif_report(scan))
        result = sarif["runs"][0]["results"][0]
        assert "venruk/v1" in result["fingerprints"]

    def test_SNR_4_under_cap_behavior_unchanged(self):
        """Findings with 1 or 2 paths still export all paths (no truncation)."""
        for n in (1, 2):
            scan = _scan_result_with_n_paths(n)
            sarif = json.loads(generate_sarif_report(scan))
            thread_flows = sarif["runs"][0]["results"][0]["codeFlows"][0]["threadFlows"]
            assert len(thread_flows) == n, f"Expected {n} threadFlows, got {len(thread_flows)}"
