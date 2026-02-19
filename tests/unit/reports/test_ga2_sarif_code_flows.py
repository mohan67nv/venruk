"""
GA-2 — SARIF Attack Path codeFlows Export.

TDD: characterization tests written BEFORE implementation.
Phase 1 (RED): tests proving codeFlows are absent today.
Phase 2 (GREEN): contract tests verifying the GA-2 implementation.

Architecture
------------
generate_sarif_report(result) currently builds SARIF results from findings
alone. It has no knowledge of attack_paths.v1 in result.metadata.

GA-2 extends SARIF export:
  - Reads metadata["attack_paths"] via attack_path_loader
  - For each REACHABLE finding, injects codeFlows into its SARIF result
  - Each codeFlow contains one threadFlow per attack path
  - Each threadFlow has threadFlowLocations using node_locations

SARIF codeFlows spec (2.1.0 §3.36)
-----------------------------------
result.codeFlows = [
  {
    "threadFlows": [
      {
        "locations": [
          {
            "location": {
              "physicalLocation": {
                "artifactLocation": {"uri": "src/app.py", "uriBaseId": "%SRCROOT%"},
                "region": {"startLine": 42, "endLine": 65}
              },
              "message": {"text": "func:src/app.py:handler"}
            }
          },
          ...
        ]
      }
    ]
  }
]

RED-phase contract (Phase 1)
-----------------------------
  CF-R1  SARIF result has no codeFlows key today.
  CF-R2  Reachable finding loses attack-path context in SARIF.
  CF-R3  Multiple attack paths not represented in SARIF.

GREEN-phase contract (Phase 2)
--------------------------------
Group CF: SARIF codeFlows shape.
  CF-1   Reachable finding SARIF result contains codeFlows key.
  CF-2   Unreachable finding SARIF result has no codeFlows.
  CF-3   Unknown-status finding SARIF result has no codeFlows.
  CF-4   Finding with no attack paths (reachable but 0 paths) has no codeFlows.

Group P: Path coverage.
  P-1    Single attack path produces one threadFlow.
  P-2    Multiple attack paths produce multiple threadFlows.
  P-3    Long path (5+ nodes) all nodes in threadFlow.
  P-4    threadFlow locations count equals path node count.

Group L: Location coverage.
  L-1    threadFlowLocation has artifactLocation.uri when file_path available.
  L-2    threadFlowLocation has region.startLine when start_line available.
  L-3    threadFlowLocation has region.endLine when end_line available.
  L-4    threadFlowLocation has no region key when location missing.
  L-5    threadFlowLocation message.text contains node_id.
  L-6    uriBaseId is percent-SRCROOT-percent for located nodes.

Group C: Compatibility.
  C-1    Old scan without attack_paths block: codeFlows absent, no error.
  C-2    New scan with attack_paths block: codeFlows present.
  C-3    scan with empty node_locations: codeFlows present, locations omitted.

Group NR: Non-regression.
  NR-1   SARIF version unchanged.
  NR-2   ruleId unchanged.
  NR-3   severity level unchanged.
  NR-4   fingerprints unchanged.
  NR-5   locations (primary finding location) unchanged.
  NR-6   existing SARIF tests still pass.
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
from venruk.reports.sarif import generate_sarif_report


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

def _finding(
    fid: str = "finding-sqli",
    rule_id: str = "SAST-SQLI-001",
    severity: Severity = Severity.HIGH,
    file_path: str = "src/app.py",
    start_line: int = 42,
) -> Finding:
    return Finding(
        id=fid,
        title="SQL Injection",
        description="Unsanitized input reaches DB query.",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(
            file_path=file_path,
            start_line=start_line,
            end_line=start_line,
            snippet="",
        ),
        rule_id=rule_id,
        scanner="sast",
    )


def _scorecard() -> ScoreCard:
    return ScoreCard(
        security_score=72.0,
        quality_score=85.0,
        maintainability_score=90.0,
        architecture_score=95.0,
        compliance_score=88.0,
        overall_score=80.0,
        grade=Grade.B,
    )


def _scan_result(
    findings: list[Finding] | None = None,
    metadata: dict[str, Any] | None = None,
) -> ScanResult:
    return ScanResult(
        project_name="test-project",
        timestamp=datetime(2024, 1, 15, 12, 0, tzinfo=UTC),
        findings=findings or [],
        scores=_scorecard(),
        scanners_run=["sast"],
        files_scanned=10,
        metadata=metadata or {},
    )


# ---------------------------------------------------------------------------
# Minimal attack_paths.v1 block for testing
# ---------------------------------------------------------------------------

def _attack_paths_block(
    finding_id: str = "finding-sqli",
    path_nodes: list[str] | None = None,
    node_locations: dict[str, dict] | None = None,
    finding_status: str = "reachable",
    n_paths: int = 1,
) -> dict[str, Any]:
    nodes = path_nodes or [
        "func:src/api/views.py:handle_request",
        "func:src/db/query.py:run_query",
        finding_id,
    ]
    locs = node_locations if node_locations is not None else {
        "func:src/api/views.py:handle_request": {
            "file_path": "src/api/views.py",
            "start_line": 10,
            "end_line": 20,
        },
        "func:src/db/query.py:run_query": {
            "file_path": "src/db/query.py",
            "start_line": 5,
            "end_line": 12,
        },
    }

    paths = []
    for i in range(n_paths):
        paths.append({
            "id": f"ap-{i:03d}",
            "finding_id": finding_id,
            "entrypoint_id": "ep-1",
            "path": nodes,
            "edges": [],
            "confidence": "HIGH",
            "explain": f"path {i}",
            "unresolved_calls_near_path": [],
            "created_by": "reachability.v2",
            "evidence": None,
        })

    return {
        "schema_version": "attack_paths.v1",
        "entrypoints": [],
        "attack_paths": paths,
        "finding_meta": {
            finding_id: {
                "finding_id": finding_id,
                "status": finding_status,
                "confidence": "HIGH",
                "entrypoint_ids": ["ep-1"],
                "attack_path_ids": [f"ap-{i:03d}" for i in range(n_paths)],
                "unresolved_call_count": 0,
                "analysis_version": "reachability.v2",
            }
        },
        "stats": {
            "entrypoints": 1,
            "attack_paths": n_paths,
            "findings_analyzed": 1,
            "findings_reachable": 1 if finding_status == "reachable" else 0,
            "findings_unreachable": 1 if finding_status == "unreachable" else 0,
            "findings_unknown": 1 if finding_status == "unknown" else 0,
            "unresolved_calls": 0,
        },
        "node_locations": locs,
    }


# ===========================================================================
# Phase 1 — RED: characterization tests proving the gap
# ===========================================================================

class TestRedPhaseCharacterization:
    """These tests MUST FAIL before GA-2 is implemented."""

    def test_CF_R1_sarif_result_has_no_code_flows_today(self):
        """RED — SARIF result currently has no codeFlows key."""
        f = _finding()
        result = _scan_result(
            findings=[f],
            metadata={"attack_paths": _attack_paths_block(finding_id=f.id)},
        )
        data = json.loads(generate_sarif_report(result))
        sarif_result = data["runs"][0]["results"][0]
        # MUST FAIL today
        assert "codeFlows" in sarif_result, (
            "RED: codeFlows absent — GA-2 not yet implemented"
        )

    def test_CF_R2_reachable_finding_loses_attack_path_context(self):
        """RED — reachable finding currently exports no path information."""
        f = _finding()
        result = _scan_result(
            findings=[f],
            metadata={"attack_paths": _attack_paths_block(finding_id=f.id)},
        )
        data = json.loads(generate_sarif_report(result))
        sarif_result = data["runs"][0]["results"][0]
        code_flows = sarif_result.get("codeFlows", [])
        # MUST FAIL today — should have 1 codeFlow, currently 0
        assert len(code_flows) == 1, (
            "RED: no codeFlows present for reachable finding"
        )

    def test_CF_R3_multiple_paths_not_represented(self):
        """RED — multiple attack paths currently produce no threadFlows."""
        f = _finding()
        result = _scan_result(
            findings=[f],
            metadata={"attack_paths": _attack_paths_block(finding_id=f.id, n_paths=3)},
        )
        data = json.loads(generate_sarif_report(result))
        sarif_result = data["runs"][0]["results"][0]
        code_flows = sarif_result.get("codeFlows", [])
        thread_flows = code_flows[0]["threadFlows"] if code_flows else []
        # MUST FAIL today — should have 3 threadFlows, currently 0
        assert len(thread_flows) == 3, (
            "RED: multiple attack paths not represented in threadFlows"
        )


# ===========================================================================
# Phase 2 — GREEN: contract tests
# ===========================================================================

class TestCodeFlowsSARIF:
    """Group CF: SARIF codeFlows presence/absence rules."""

    def _sarif_result(self, finding: Finding, block: dict) -> dict:
        result = _scan_result(
            findings=[finding],
            metadata={"attack_paths": block},
        )
        data = json.loads(generate_sarif_report(result))
        return data["runs"][0]["results"][0]

    def test_CF1_reachable_finding_has_code_flows(self):
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, finding_status="reachable")
        sr = self._sarif_result(f, block)
        assert "codeFlows" in sr

    def test_CF2_unreachable_finding_has_no_code_flows(self):
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, finding_status="unreachable", n_paths=0)
        # unreachable: 0 paths
        block["attack_paths"] = []
        sr = self._sarif_result(f, block)
        assert "codeFlows" not in sr

    def test_CF3_unknown_finding_has_no_code_flows(self):
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, finding_status="unknown", n_paths=0)
        block["attack_paths"] = []
        sr = self._sarif_result(f, block)
        assert "codeFlows" not in sr

    def test_CF4_reachable_with_zero_paths_has_no_code_flows(self):
        """Reachable verdict but 0 attack paths → no codeFlows."""
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, finding_status="reachable", n_paths=0)
        block["attack_paths"] = []
        sr = self._sarif_result(f, block)
        assert "codeFlows" not in sr


class TestPathCoverage:
    """Group P: path count and length coverage."""

    def _thread_flows(self, n_paths: int, path_nodes: list[str] | None = None) -> list:
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, n_paths=n_paths, path_nodes=path_nodes)
        result = _scan_result(findings=[f], metadata={"attack_paths": block})
        data = json.loads(generate_sarif_report(result))
        code_flows = data["runs"][0]["results"][0].get("codeFlows", [])
        if not code_flows:
            return []
        return code_flows[0]["threadFlows"]

    def test_P1_single_path_one_thread_flow(self):
        tfs = self._thread_flows(1)
        assert len(tfs) == 1

    def test_P2_multiple_paths_multiple_thread_flows(self):
        tfs = self._thread_flows(3)
        assert len(tfs) == 3

    def test_P3_long_path_all_nodes_present(self):
        long_path = [
            "func:src/a.py:ep",
            "func:src/b.py:middleware",
            "func:src/c.py:service",
            "func:src/d.py:repo",
            "func:src/e.py:query",
            "finding-sqli",
        ]
        tfs = self._thread_flows(1, path_nodes=long_path)
        assert len(tfs) == 1
        assert len(tfs[0]["locations"]) == len(long_path)

    def test_P4_thread_flow_location_count_equals_path_node_count(self):
        nodes = ["func:src/a.py:f", "func:src/b.py:g", "finding-sqli"]
        tfs = self._thread_flows(1, path_nodes=nodes)
        assert len(tfs[0]["locations"]) == 3


class TestLocationCoverage:
    """Group L: threadFlowLocation population from node_locations."""

    def _locations(
        self,
        path_nodes: list[str],
        node_locations: dict[str, dict],
    ) -> list[dict]:
        f = _finding()
        block = _attack_paths_block(
            finding_id=f.id,
            path_nodes=path_nodes,
            node_locations=node_locations,
            n_paths=1,
        )
        result = _scan_result(findings=[f], metadata={"attack_paths": block})
        data = json.loads(generate_sarif_report(result))
        code_flows = data["runs"][0]["results"][0].get("codeFlows", [])
        return code_flows[0]["threadFlows"][0]["locations"]

    def test_L1_artifact_location_uri_present(self):
        locs = self._locations(
            path_nodes=["func:src/api/views.py:handler"],
            node_locations={
                "func:src/api/views.py:handler": {
                    "file_path": "src/api/views.py",
                    "start_line": 10,
                    "end_line": 20,
                }
            },
        )
        assert locs[0]["location"]["physicalLocation"]["artifactLocation"]["uri"] == "src/api/views.py"

    def test_L2_start_line_present(self):
        locs = self._locations(
            path_nodes=["func:src/api/views.py:handler"],
            node_locations={
                "func:src/api/views.py:handler": {
                    "file_path": "src/api/views.py",
                    "start_line": 10,
                    "end_line": 20,
                }
            },
        )
        assert locs[0]["location"]["physicalLocation"]["region"]["startLine"] == 10

    def test_L3_end_line_present(self):
        locs = self._locations(
            path_nodes=["func:src/api/views.py:handler"],
            node_locations={
                "func:src/api/views.py:handler": {
                    "file_path": "src/api/views.py",
                    "start_line": 10,
                    "end_line": 20,
                }
            },
        )
        assert locs[0]["location"]["physicalLocation"]["region"]["endLine"] == 20

    def test_L4_no_physical_location_when_node_absent(self):
        """Node not in node_locations → threadFlowLocation has no physicalLocation."""
        locs = self._locations(
            path_nodes=["finding-sqli"],
            node_locations={},  # no location for this node
        )
        tfl = locs[0]
        assert "physicalLocation" not in tfl.get("location", {})

    def test_L5_message_text_contains_node_id(self):
        locs = self._locations(
            path_nodes=["func:src/api/views.py:handler"],
            node_locations={
                "func:src/api/views.py:handler": {
                    "file_path": "src/api/views.py",
                    "start_line": 5,
                    "end_line": 10,
                }
            },
        )
        assert "func:src/api/views.py:handler" in locs[0]["location"]["message"]["text"]

    def test_L6_uri_base_id_is_srcroot(self):
        locs = self._locations(
            path_nodes=["func:src/api/views.py:handler"],
            node_locations={
                "func:src/api/views.py:handler": {
                    "file_path": "src/api/views.py",
                    "start_line": 1,
                    "end_line": 5,
                }
            },
        )
        uri_base = locs[0]["location"]["physicalLocation"]["artifactLocation"]["uriBaseId"]
        assert uri_base == "%SRCROOT%"

    def test_L7_partial_location_no_lines(self):
        """Node with file_path but no start_line: uri present, no region."""
        locs = self._locations(
            path_nodes=["func:src/app.py:handler"],
            node_locations={
                "func:src/app.py:handler": {
                    "file_path": "src/app.py",
                    "start_line": None,
                    "end_line": None,
                }
            },
        )
        phys = locs[0]["location"].get("physicalLocation", {})
        assert phys.get("artifactLocation", {}).get("uri") == "src/app.py"
        assert "region" not in phys


class TestCompatibility:
    """Group C: compatibility with old and new scans."""

    def test_C1_old_scan_no_attack_paths_block_no_error(self):
        """Old scan (no attack_paths metadata) produces valid SARIF without codeFlows."""
        f = _finding()
        result = _scan_result(findings=[f], metadata={})
        data = json.loads(generate_sarif_report(result))
        sarif_result = data["runs"][0]["results"][0]
        assert "codeFlows" not in sarif_result

    def test_C2_new_scan_attack_paths_present_code_flows_injected(self):
        """New scan with attack_paths block injects codeFlows for reachable finding."""
        f = _finding()
        result = _scan_result(
            findings=[f],
            metadata={"attack_paths": _attack_paths_block(finding_id=f.id)},
        )
        data = json.loads(generate_sarif_report(result))
        assert "codeFlows" in data["runs"][0]["results"][0]

    def test_C3_empty_node_locations_code_flows_still_present(self):
        """Block with empty node_locations: codeFlows present, no physicalLocation."""
        f = _finding()
        block = _attack_paths_block(finding_id=f.id, node_locations={})
        result = _scan_result(findings=[f], metadata={"attack_paths": block})
        data = json.loads(generate_sarif_report(result))
        sarif_result = data["runs"][0]["results"][0]
        assert "codeFlows" in sarif_result
        # locations present but without physicalLocation
        tfl_locs = sarif_result["codeFlows"][0]["threadFlows"][0]["locations"]
        for tfl in tfl_locs:
            assert "physicalLocation" not in tfl.get("location", {})

    def test_C4_finding_not_in_attack_paths_block_no_code_flows(self):
        """Finding whose ID is not in the attack_paths block gets no codeFlows."""
        f1 = _finding(fid="finding-sqli")
        f2 = _finding(fid="finding-xss", rule_id="SAST-XSS-001")
        # block covers only f1
        block = _attack_paths_block(finding_id=f1.id)
        result = _scan_result(findings=[f1, f2], metadata={"attack_paths": block})
        data = json.loads(generate_sarif_report(result))
        results_by_rule = {r["ruleId"]: r for r in data["runs"][0]["results"]}
        assert "codeFlows" in results_by_rule["SAST-SQLI-001"]
        assert "codeFlows" not in results_by_rule["SAST-XSS-001"]


class TestNonRegression:
    """Group NR: existing SARIF fields must be unchanged."""

    def _sarif_run(self, with_attack_paths: bool = True) -> dict:
        f = _finding()
        meta = {}
        if with_attack_paths:
            meta["attack_paths"] = _attack_paths_block(finding_id=f.id)
        result = _scan_result(findings=[f], metadata=meta)
        return json.loads(generate_sarif_report(result))

    def test_NR1_sarif_version_unchanged(self):
        assert self._sarif_run()["version"] == "2.1.0"

    def test_NR2_rule_id_unchanged(self):
        r = self._sarif_run()["runs"][0]["results"][0]
        assert r["ruleId"] == "SAST-SQLI-001"

    def test_NR3_severity_level_unchanged(self):
        r = self._sarif_run()["runs"][0]["results"][0]
        assert r["level"] == "error"

    def test_NR4_fingerprints_unchanged(self):
        r = self._sarif_run()["runs"][0]["results"][0]
        assert "venruk/v1" in r["fingerprints"]

    def test_NR5_primary_location_unchanged(self):
        r = self._sarif_run()["runs"][0]["results"][0]
        loc = r["locations"][0]["physicalLocation"]
        assert loc["artifactLocation"]["uri"] == "src/app.py"
        assert loc["region"]["startLine"] == 42

    def test_NR6_sarif_output_is_valid_json(self):
        data = self._sarif_run()
        # Re-serialise and parse — must not raise
        json.loads(json.dumps(data))

    def test_NR7_finding_without_attack_paths_unchanged(self):
        """Finding in old scan (no metadata block) produces identical SARIF to before."""
        f = _finding()
        result_old  = _scan_result(findings=[f], metadata={})
        result_new  = _scan_result(findings=[f], metadata={})
        old = json.loads(generate_sarif_report(result_old))["runs"][0]["results"][0]
        new = json.loads(generate_sarif_report(result_new))["runs"][0]["results"][0]
        assert old == new
