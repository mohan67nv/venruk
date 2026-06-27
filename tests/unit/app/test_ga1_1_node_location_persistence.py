"""
GA-1.1 — Attack Path Node Location Persistence.

TDD: characterization tests written BEFORE implementation.
Phase 1 (RED): tests that MUST FAIL today — proving locations are absent.
Phase 2 (GREEN): contract tests verifying the GA-1.1 implementation.

Architecture
------------
GA-1 persisted attack paths as a list of node IDs only.
GA-1.1 extends attack_paths.v1 (no v2) to include a ``node_locations`` map:

    metadata["attack_paths"] = {
        "schema_version": "attack_paths.v1",   # unchanged
        "entrypoints": [...],
        "attack_paths": [...],
        "finding_meta": {...},
        "stats": {...},
        "node_locations": {                     # NEW in GA-1.1
            "<node_id>": {
                "file_path": "src/foo.py",
                "start_line": 10,
                "end_line": 20,
            },
            ...
        },
    }

Location data originates EXCLUSIVELY from graph node metadata (``path``,
``start_line``, ``end_line`` properties stored by PythonGraphBuilder).
Node IDs are never parsed.

RED-phase contract (Phase 1)
-----------------------------
  L-R1  node_locations key absent in current block.
  L-R2  AttackPathsBlock has no node_location_for() helper today.
  L-R3  Old GA-1 block deserializes successfully (backward-compat baseline).

GREEN-phase contract (Phase 2)
--------------------------------
Group L: Location serialization unit tests.
  L-1   _build_attack_path_block with graph produces node_locations key.
  L-2   node_locations maps node_id -> dict with file_path.
  L-3   node_locations maps node_id -> dict with start_line.
  L-4   node_locations maps node_id -> dict with end_line.
  L-5   node_locations omits nodes whose graph data lacks location fields.
  L-6   node_locations covers every node ID across all attack paths.
  L-7   node_locations is JSON-serializable.
  L-8   node_locations for mixed node types (FUNCTION + VULNERABILITY).
  L-9   Empty attack_paths list yields empty node_locations dict.
  L-10  node_locations absent when graph is None.
  L-11  node with partial location (only file_path, no lines) stored correctly.
  L-12  terminal finding node with location in graph is included.

Group C: Compatibility tests.
  C-1   Old GA-1 block (no node_locations key) loads without error.
  C-2   Old GA-1 block returns empty dict for node_locations attribute.
  C-3   New block with node_locations loads without error.
  C-4   is_supported_schema unchanged for both old and new blocks.
  C-5   node_location_for() helper returns location dict for known node.
  C-6   node_location_for() returns None for unknown node.

Group N: Non-regression.
  N-1   path IDs unchanged after GA-1.1.
  N-2   confidence unchanged after GA-1.1.
  N-3   attack_paths list unchanged after GA-1.1.
  N-4   finding_meta unchanged after GA-1.1.
  N-5   stats unchanged after GA-1.1.
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from venruk.intelligence.reachability_models import (
    AttackPath,
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_report(**kwargs) -> ReachabilityReport:
    r = ReachabilityReport()
    for k, v in kwargs.items():
        getattr(r, k)  # ensure attr exists (will raise AttributeError otherwise)
        object.__setattr__(r, k, v)  # works for non-frozen dataclass attrs
    return r


def _make_attack_path(
    finding_id: str = "finding-1",
    entrypoint_id: str = "ep-1",
    path_nodes: list[str] | None = None,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> AttackPath:
    return AttackPath(
        finding_id=finding_id,
        entrypoint_id=entrypoint_id,
        path=path_nodes if path_nodes is not None else [
            "func:src/app.py:handle_request",
            "finding-1",
        ],
        edges=[],
        confidence=confidence,
        explain="test path",
    )


def _make_graph(node_map: dict[str, dict]) -> MagicMock:
    """Create a KnowledgeGraph-like mock with realistic node data access."""
    nx_graph = MagicMock()
    nx_graph.__contains__ = lambda self, key: key in node_map
    nx_graph.nodes = node_map
    g = MagicMock()
    g.graph = nx_graph
    return g


# ---------------------------------------------------------------------------
# GA-1 baseline block (pre-GA-1.1, no node_locations key)
# ---------------------------------------------------------------------------

_GA1_BASELINE_BLOCK: dict[str, Any] = {
    "schema_version": "attack_paths.v1",
    "entrypoints": [],
    "attack_paths": [
        {
            "id": "ap-legacy-id",
            "finding_id": "finding-legacy",
            "entrypoint_id": "ep-legacy",
            "path": ["func:src/old.py:handler", "finding-legacy"],
            "edges": [],
            "confidence": "HIGH",
            "explain": "legacy path — no locations",
            "unresolved_calls_near_path": [],
            "created_by": "reachability.v2",
            "evidence": None,
        }
    ],
    "finding_meta": {
        "finding-legacy": {
            "finding_id": "finding-legacy",
            "status": "reachable",
            "confidence": "HIGH",
            "entrypoint_ids": ["ep-legacy"],
            "attack_path_ids": ["ap-legacy-id"],
            "unresolved_call_count": 0,
            "analysis_version": "reachability.v2",
        }
    },
    "stats": {
        "entrypoints": 1,
        "attack_paths": 1,
        "findings_analyzed": 1,
        "findings_reachable": 1,
        "findings_unreachable": 0,
        "findings_unknown": 0,
        "unresolved_calls": 0,
    },
    # NOTE: no "node_locations" key — this is a pre-GA-1.1 block
}


# ===========================================================================
# Phase 1 — RED: characterization tests proving the gap
# ===========================================================================

class TestRedPhaseCharacterization:
    """
    These tests MUST FAIL before GA-1.1 is implemented.
    They prove that:
      - node_locations is absent from the current block
      - AttackPathsBlock has no node_location_for helper
      - (baseline) old GA-1 blocks still deserialize fine
    """

    def test_L_R1_node_locations_absent_from_current_block(self):
        """RED — _build_attack_path_block() does NOT produce node_locations today."""
        from venruk.app.scan_service import _build_attack_path_block

        ap = _make_attack_path(path_nodes=["func:src/app.py:handle_request", "finding-1"])
        report = ReachabilityReport()
        graph = _make_graph({
            "func:src/app.py:handle_request": {
                "path": "src/app.py",
                "start_line": 10,
                "end_line": 25,
            },
        })

        # Current GA-1 signature does NOT accept graph keyword.
        block = _build_attack_path_block(report, [ap])

        # MUST FAIL today — node_locations not yet in the block.
        assert "node_locations" in block, (
            "RED: node_locations absent — GA-1.1 not yet implemented"
        )

    def test_L_R2_loader_has_no_location_helper_today(self):
        """RED — AttackPathsBlock has no node_location_for() method today."""
        from venruk.intelligence.attack_path_loader import AttackPathsBlock

        block = AttackPathsBlock(schema_version="attack_paths.v1")
        # MUST FAIL today — method does not exist yet.
        assert hasattr(block, "node_location_for"), (
            "RED: node_location_for must not exist until GA-1.1"
        )

    def test_L_R3_old_ga1_block_deserializes_successfully(self):
        """
        BASELINE — must stay GREEN at all times.
        Old GA-1 blocks round-trip through the loader cleanly.
        """
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        block = load_attack_paths_block({"attack_paths": _GA1_BASELINE_BLOCK})
        assert block is not None
        assert block.schema_version == "attack_paths.v1"
        assert len(block.attack_paths) == 1
        assert block.attack_paths[0].finding_id == "finding-legacy"


# ===========================================================================
# Phase 2 — GREEN: contract tests for GA-1.1 implementation
# ===========================================================================

class TestNodeLocationSerialization:
    """Group L: Pure unit tests for _build_attack_path_block(... graph=...)."""

    def _build(self, path_nodes: list[str], graph_nodes: dict) -> dict:
        from venruk.app.scan_service import _build_attack_path_block

        ap = _make_attack_path(path_nodes=path_nodes)
        return _build_attack_path_block(ReachabilityReport(), [ap], graph=_make_graph(graph_nodes))

    # ── L-1 through L-7: core shape ──────────────────────────────────────────

    def test_L1_node_locations_key_present(self):
        block = self._build(
            path_nodes=["func:src/app.py:handler", "finding-1"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py", "start_line": 5, "end_line": 15},
            },
        )
        assert block is not None
        assert "node_locations" in block

    def test_L2_node_locations_has_file_path(self):
        block = self._build(
            path_nodes=["func:src/app.py:handler", "finding-1"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py", "start_line": 5, "end_line": 15},
            },
        )
        loc = block["node_locations"]["func:src/app.py:handler"]
        assert loc["file_path"] == "src/app.py"

    def test_L3_node_locations_has_start_line(self):
        block = self._build(
            path_nodes=["func:src/app.py:handler", "finding-1"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py", "start_line": 5, "end_line": 15},
            },
        )
        assert block["node_locations"]["func:src/app.py:handler"]["start_line"] == 5

    def test_L4_node_locations_has_end_line(self):
        block = self._build(
            path_nodes=["func:src/app.py:handler", "finding-1"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py", "start_line": 5, "end_line": 15},
            },
        )
        assert block["node_locations"]["func:src/app.py:handler"]["end_line"] == 15

    def test_L5_node_without_location_omitted(self):
        """Nodes with no path field in graph data are not included."""
        block = self._build(
            path_nodes=["finding-1"],
            graph_nodes={
                "finding-1": {"title": "SQL Injection", "severity": "HIGH"},
            },
        )
        assert "finding-1" not in block["node_locations"]

    def test_L6_node_locations_covers_all_path_nodes(self):
        """Every unique node ID across all attack paths must be collected."""
        from venruk.app.scan_service import _build_attack_path_block

        ap1 = _make_attack_path(
            finding_id="f1", entrypoint_id="ep-1",
            path_nodes=["func:src/a.py:foo", "func:src/b.py:bar"],
        )
        ap2 = _make_attack_path(
            finding_id="f2", entrypoint_id="ep-1",
            path_nodes=["func:src/a.py:foo", "func:src/c.py:baz"],
        )
        graph = _make_graph({
            "func:src/a.py:foo": {"path": "src/a.py", "start_line": 1,  "end_line": 5},
            "func:src/b.py:bar": {"path": "src/b.py", "start_line": 10, "end_line": 20},
            "func:src/c.py:baz": {"path": "src/c.py", "start_line": 3,  "end_line": 8},
        })
        block = _build_attack_path_block(ReachabilityReport(), [ap1, ap2], graph=graph)
        locs = block["node_locations"]
        assert "func:src/a.py:foo" in locs
        assert "func:src/b.py:bar" in locs
        assert "func:src/c.py:baz" in locs

    def test_L7_node_locations_json_serializable(self):
        block = self._build(
            path_nodes=["func:src/app.py:handler"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py", "start_line": 1, "end_line": 10},
            },
        )
        serialized = json.dumps(block)
        assert "node_locations" in json.loads(serialized)

    def test_L8_mixed_node_types_function_and_finding(self):
        """FUNCTION node gets location; VULNERABILITY node without path does not."""
        from venruk.app.scan_service import _build_attack_path_block

        ap = _make_attack_path(
            finding_id="vuln-001", entrypoint_id="ep-1",
            path_nodes=["func:src/app.py:handler", "vuln-001"],
        )
        graph = _make_graph({
            "func:src/app.py:handler": {"path": "src/app.py", "start_line": 5, "end_line": 15},
            "vuln-001": {"title": "SQL Injection", "severity": "CRITICAL"},
        })
        block = _build_attack_path_block(ReachabilityReport(), [ap], graph=graph)
        locs = block["node_locations"]
        assert "func:src/app.py:handler" in locs
        assert "vuln-001" not in locs

    def test_L9_empty_attack_paths_yields_empty_locations(self):
        from venruk.app.scan_service import _build_attack_path_block

        block = _build_attack_path_block(ReachabilityReport(), [], graph=_make_graph({}))
        assert block is not None
        assert block["node_locations"] == {}

    def test_L10_graph_none_yields_empty_node_locations(self):
        """When graph=None, node_locations is {} (not absent, not an error)."""
        from venruk.app.scan_service import _build_attack_path_block

        ap = _make_attack_path(path_nodes=["func:src/app.py:handler"])
        block = _build_attack_path_block(ReachabilityReport(), [ap], graph=None)
        assert block is not None
        assert block.get("node_locations", {}) == {}

    def test_L11_partial_location_only_file_path(self):
        """Node with only path (no start_line/end_line) stores file_path with None lines."""
        block = self._build(
            path_nodes=["func:src/app.py:handler"],
            graph_nodes={
                "func:src/app.py:handler": {"path": "src/app.py"},
            },
        )
        loc = block["node_locations"].get("func:src/app.py:handler")
        assert loc is not None
        assert loc["file_path"] == "src/app.py"
        # lines may be absent or None — both are acceptable
        assert loc.get("start_line") is None
        assert loc.get("end_line") is None

    def test_L12_terminal_finding_node_with_path_in_graph_included(self):
        """If a finding-type node has a path property in the graph, include it."""
        block = self._build(
            path_nodes=["vuln-with-loc"],
            graph_nodes={
                "vuln-with-loc": {
                    "path": "src/views.py",
                    "start_line": 42,
                    "end_line": 42,
                    "title": "XSS",
                },
            },
        )
        loc = block["node_locations"].get("vuln-with-loc")
        assert loc is not None
        assert loc["file_path"] == "src/views.py"
        assert loc["start_line"] == 42


class TestCompatibility:
    """Group C: backward-compat tests for old GA-1 and new GA-1.1 blocks."""

    def test_C1_old_block_loads_without_error(self):
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        block = load_attack_paths_block({"attack_paths": _GA1_BASELINE_BLOCK})
        assert block is not None

    def test_C2_old_block_node_locations_returns_empty_dict(self):
        """node_locations attribute on old-scan block is {} not an error."""
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        block = load_attack_paths_block({"attack_paths": _GA1_BASELINE_BLOCK})
        assert block is not None
        assert block.node_locations == {}

    def test_C3_new_block_with_node_locations_loads_without_error(self):
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        new_block = dict(_GA1_BASELINE_BLOCK)
        new_block["node_locations"] = {
            "func:src/old.py:handler": {
                "file_path": "src/old.py",
                "start_line": 1,
                "end_line": 10,
            }
        }
        block = load_attack_paths_block({"attack_paths": new_block})
        assert block is not None
        assert block.node_locations["func:src/old.py:handler"]["file_path"] == "src/old.py"

    def test_C4_is_supported_schema_unchanged(self):
        from venruk.intelligence.attack_path_loader import is_supported_schema

        assert is_supported_schema({"attack_paths": _GA1_BASELINE_BLOCK}) is True
        new_block = dict(_GA1_BASELINE_BLOCK)
        new_block["node_locations"] = {}
        assert is_supported_schema({"attack_paths": new_block}) is True

    def test_C5_node_location_for_returns_location_dict(self):
        """node_location_for(node_id) returns the stored location dict."""
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        new_block = dict(_GA1_BASELINE_BLOCK)
        new_block["node_locations"] = {
            "func:src/old.py:handler": {
                "file_path": "src/old.py",
                "start_line": 1,
                "end_line": 10,
            }
        }
        block = load_attack_paths_block({"attack_paths": new_block})
        assert block is not None
        loc = block.node_location_for("func:src/old.py:handler")
        assert loc is not None
        assert loc["file_path"] == "src/old.py"
        assert loc["start_line"] == 1

    def test_C6_node_location_for_missing_node_returns_none(self):
        """node_location_for() returns None for a node_id not in the map."""
        from venruk.intelligence.attack_path_loader import load_attack_paths_block

        block = load_attack_paths_block({"attack_paths": _GA1_BASELINE_BLOCK})
        assert block is not None
        assert block.node_location_for("nonexistent-node") is None


class TestNonRegression:
    """Group N: GA-1.1 must not change any existing GA-1 output fields."""

    def _pair(self, path_nodes, graph_nodes):
        """Return (block_without_graph, block_with_graph) for comparison."""
        from venruk.app.scan_service import _build_attack_path_block

        report = ReachabilityReport()
        ap = _make_attack_path(path_nodes=path_nodes)
        block_before = _build_attack_path_block(report, [ap])
        block_after  = _build_attack_path_block(report, [ap], graph=_make_graph(graph_nodes))
        return block_before, block_after

    def test_N1_path_ids_unchanged(self):
        before, after = self._pair(
            path_nodes=["func:src/a.py:f"],
            graph_nodes={"func:src/a.py:f": {"path": "src/a.py", "start_line": 1, "end_line": 2}},
        )
        assert before["attack_paths"][0]["id"] == after["attack_paths"][0]["id"]

    def test_N2_confidence_unchanged(self):
        before, after = self._pair(
            path_nodes=["func:src/a.py:f"],
            graph_nodes={"func:src/a.py:f": {"path": "src/a.py", "start_line": 1, "end_line": 2}},
        )
        assert before["attack_paths"][0]["confidence"] == after["attack_paths"][0]["confidence"]

    def test_N3_attack_paths_list_unchanged(self):
        before, after = self._pair(
            path_nodes=["func:src/a.py:f", "f-1"],
            graph_nodes={"func:src/a.py:f": {"path": "src/a.py", "start_line": 1, "end_line": 2}},
        )
        assert before["attack_paths"] == after["attack_paths"]

    def test_N4_finding_meta_unchanged(self):
        from venruk.app.scan_service import _build_attack_path_block

        meta = ReachabilityMeta(
            finding_id="f-nr",
            status=ReachabilityStatus.REACHABLE,
            confidence=ReachabilityConfidence.HIGH,
            entrypoint_ids=["ep-1"],
            attack_path_ids=["ap-1"],
        )
        report = ReachabilityReport()
        report.finding_meta["f-nr"] = meta

        before = _build_attack_path_block(report, [])
        after  = _build_attack_path_block(report, [], graph=_make_graph({}))
        assert before["finding_meta"] == after["finding_meta"]

    def test_N5_stats_unchanged(self):
        from venruk.app.scan_service import _build_attack_path_block

        report = ReachabilityReport()
        report.stats["entrypoints"] = 2
        report.stats["attack_paths"] = 3

        before = _build_attack_path_block(report, [])
        after  = _build_attack_path_block(report, [], graph=_make_graph({}))
        assert before["stats"] == after["stats"]
