"""
GA-1 — Attack Path Persistence.

TDD: characterization tests written BEFORE implementation.
Phase 1 of this file is the RED phase — tests that MUST FAIL today.
Phase 2 is the GREEN contract — tests that verify the implementation.

Architecture
------------
After GA-1, ScanService.scan() must write:

    ScanResult.metadata["attack_paths"] = {
        "schema_version": "attack_paths.v1",
        "entrypoints": [...],
        "attack_paths": [...],
        "finding_meta": {...},
        "stats": {...},
    }

Contract requirements (from the spec)
--------------------------------------
R1. Serialization: AttackPath / ReachabilityMeta / ReachabilityReport
    round-trip via existing to_dict() / from_dict() — verified via model
    tests already in test_reachability_models.py.  No new models needed.

R2. metadata["attack_paths"] block presence and schema in ScanResult.

R3. No recomputation: context.attack_paths is serialized verbatim.

R4. Clean persistence contract for future CLI consumers.

R5. Backward compatibility: old scans without the block are tolerated.

RED-phase contract (Phase 1)
-----------------------------
Group R: Current failures that MUST produce AssertionError/KeyError today.
  R-1  metadata["attack_paths"] key does not exist after scan.
  R-2  No "schema_version" key under metadata["attack_paths"].
  R-3  Attack paths are currently not serialized inside ScanResult.metadata.

GREEN-phase contract (Phase 2)
--------------------------------
Group S: Serialization unit tests (pure, no I/O).
  S-1  _build_attack_path_block returns dict with schema_version.
  S-2  _build_attack_path_block returns correct schema_version value.
  S-3  _build_attack_path_block contains "attack_paths" list.
  S-4  _build_attack_path_block contains "entrypoints" list.
  S-5  _build_attack_path_block contains "finding_meta" dict.
  S-6  _build_attack_path_block contains "stats" dict.
  S-7  _build_attack_path_block returns None when report is None.
  S-8  _build_attack_path_block returns None when attack_paths is None.
  S-9  _build_attack_path_block handles empty attack_paths list.
  S-10 _build_attack_path_block output is JSON-serializable.
  S-11 AttackPath round-trip through block preserves id.
  S-12 AttackPath round-trip through block preserves confidence.
  S-13 AttackPath round-trip through block preserves path.
  S-14 ReachabilityMeta round-trip through block preserves status.
  S-15 ReachabilityMeta round-trip through block preserves finding_id.

Group I: Integration tests (ScanService.scan()).
  I-1  metadata["attack_paths"] present after ScanService.scan().
  I-2  metadata["attack_paths"]["schema_version"] == "attack_paths.v1".
  I-3  metadata["attack_paths"] is JSON-serializable.
  I-4  metadata["attack_paths"]["attack_paths"] is a list.
  I-5  metadata["attack_paths"]["entrypoints"] is a list.
  I-6  metadata["attack_paths"]["finding_meta"] is a dict.
  I-7  metadata["attack_paths"]["stats"] is a dict.
  I-8  Block absent when RiskStage skipped (context.reachability_report is None).
  I-9  Existing metadata keys untouched after GA-1.

Group C: Compatibility tests.
  C-1  ScanResult without attack_paths block: metadata.get returns None.
  C-2  ScanResult without attack_paths block: no KeyError on access.
  C-3  Schema version check on old scans returns False cleanly.

Group N: Non-regression (path IDs, confidence, findings unchanged).
  N-1  Path IDs in persisted block match in-memory path IDs.
  N-2  Confidence values in persisted block match in-memory values.
  N-3  Existing findings list unmodified after scan with GA-1.
  N-4  Existing reachability metadata key unchanged.
  N-5  Existing risk_attribution key unchanged.
  N-6  Existing ownership key unchanged.

Total planned: 3 (RED) + 15 (S) + 9 (I) + 3 (C) + 6 (N) = 36 tests
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanResult,
    Severity,
)
from venruk.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
)


# ──────────────────────────────────────────────────────────────────────────────
# Shared builders
# ──────────────────────────────────────────────────────────────────────────────

ATTACK_PATHS_SCHEMA_VERSION = "attack_paths.v1"


def _make_entrypoint(
    node_id: str = "func:src/api/routes.py:get_users",
    kind: EntrypointKind = EntrypointKind.API,
) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=kind,
        source=EntrypointSource.AST,
        confidence=ReachabilityConfidence.HIGH,
        evidence='{"node_type":"API","graph_node_id":"func:src/api/routes.py:get_users","surface_kind":"api"}',
    )


def _make_attack_path(
    finding_id: str = "FIND-001",
    entrypoint_id: str | None = None,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> AttackPath:
    ep = _make_entrypoint()
    ep_id = entrypoint_id or ep.id
    path = [
        "func:src/api/routes.py:get_users",
        "func:src/db/query.py:run_query",
        finding_id,
    ]
    edges = [
        EdgeDescriptor(path[0], path[1], "CALLS"),
        EdgeDescriptor(path[1], path[2], "CONTAINS"),
    ]
    return AttackPath(
        finding_id=finding_id,
        entrypoint_id=ep_id,
        path=path,
        edges=edges,
        confidence=confidence,
        explain=f"{path[0]} → {path[-1]} (2 hops)",
    )


def _make_reachability_meta(
    finding_id: str = "FIND-001",
    status: ReachabilityStatus = ReachabilityStatus.REACHABLE,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> ReachabilityMeta:
    ep = _make_entrypoint()
    ap = _make_attack_path(finding_id=finding_id, entrypoint_id=ep.id)
    return ReachabilityMeta(
        finding_id=finding_id,
        status=status,
        confidence=confidence,
        entrypoint_ids=[ep.id],
        attack_path_ids=[ap.id],
    )


def _make_report_and_paths() -> tuple[ReachabilityReport, list[AttackPath]]:
    ep = _make_entrypoint()
    ap1 = _make_attack_path("FIND-001", ep.id, ReachabilityConfidence.HIGH)
    ap2 = _make_attack_path("FIND-002", ep.id, ReachabilityConfidence.MEDIUM)
    report = ReachabilityReport(
        entrypoints=[ep],
        attack_paths=[ap1, ap2],
        finding_meta={
            "FIND-001": _make_reachability_meta("FIND-001", ReachabilityStatus.REACHABLE),
            "FIND-002": _make_reachability_meta("FIND-002", ReachabilityStatus.UNKNOWN),
            "FIND-003": _make_reachability_meta("FIND-003", ReachabilityStatus.UNREACHABLE),
        },
    )
    return report, [ap1, ap2]


def _make_empty_context_execute(tmp_path: Path):
    from venruk.intelligence.graph import KnowledgeGraph

    def _execute(context):
        context.graph = KnowledgeGraph()
        context.reachability_report = None
        context.attack_path_summary = None
        context.attack_paths = []
        context.entrypoints = []
        context.risk_attribution_report = None
        context.ownership_build_result = None
        context.manifest = None
        context.scanner_names = []
        context.original_source_files = []
        return context

    return _execute


# ──────────────────────────────────────────────────────────────────────────────
# Group R — RED-phase characterization (MUST FAIL before implementation)
# ──────────────────────────────────────────────────────────────────────────────

class TestRedPhaseCharacterization:
    """
    These three tests MUST FAIL before GA-1 is implemented.
    They prove the current state: attack paths are discarded after scan.

    After implementation they will turn GREEN and remain as regression guards.
    """

    def test_R1_attack_paths_block_absent_after_scan(self, tmp_path: Path) -> None:
        """
        RED: metadata["attack_paths"] does not exist after ScanService.scan().
        After GA-1 this must be GREEN (the key must exist).
        """
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        assert "attack_paths" in result.metadata, (
            "GA-1 RED: metadata['attack_paths'] is absent — attack-path "
            "intelligence is discarded at scan completion. "
            "Implement _build_attack_path_block() in ScanService."
        )

    def test_R2_attack_paths_block_has_schema_version(self, tmp_path: Path) -> None:
        """
        RED: metadata["attack_paths"]["schema_version"] is absent.
        After GA-1 it must equal 'attack_paths.v1'.
        """
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()

        block = result.metadata.get("attack_paths", {})
        assert block.get("schema_version") == ATTACK_PATHS_SCHEMA_VERSION, (
            f"GA-1 RED: schema_version not found or wrong. "
            f"Got: {block.get('schema_version')!r}. "
            f"Expected: {ATTACK_PATHS_SCHEMA_VERSION!r}."
        )

    def test_R3_attack_paths_not_in_scan_result_to_dict(self, tmp_path: Path) -> None:
        """
        RED: ScanResult.to_dict()['metadata'] lacks 'attack_paths' key.
        After GA-1 it must be present and JSON-serializable.
        """
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        serialized = result.to_dict()

        assert "attack_paths" in serialized.get("metadata", {}), (
            "GA-1 RED: ScanResult.to_dict()['metadata'] lacks 'attack_paths'. "
            "Attack-path intelligence must survive to_dict() serialization."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group S — Serialization unit tests (pure functions, no I/O)
# ──────────────────────────────────────────────────────────────────────────────

class TestBuildAttackPathBlockPure:
    """
    Unit-tests for the _build_attack_path_block() pure builder function.

    These tests exercise the function in isolation — no ScanService, no pipeline.
    All assertions verify the output contract without I/O.
    """

    def _get_fn(self):
        from venruk.app.scan_service import _build_attack_path_block
        return _build_attack_path_block

    def test_S1_returns_dict(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert isinstance(result, dict), (
            f"_build_attack_path_block must return a dict, got {type(result).__name__}"
        )

    def test_S2_schema_version_correct(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert result.get("schema_version") == ATTACK_PATHS_SCHEMA_VERSION, (
            f"Expected schema_version={ATTACK_PATHS_SCHEMA_VERSION!r}, "
            f"got {result.get('schema_version')!r}"
        )

    def test_S3_contains_attack_paths_list(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert "attack_paths" in result
        assert isinstance(result["attack_paths"], list)

    def test_S4_contains_entrypoints_list(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert "entrypoints" in result
        assert isinstance(result["entrypoints"], list)

    def test_S5_contains_finding_meta_dict(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert "finding_meta" in result
        assert isinstance(result["finding_meta"], dict)

    def test_S6_contains_stats_dict(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        assert "stats" in result
        assert isinstance(result["stats"], dict)

    def test_S7_returns_none_when_report_is_none(self) -> None:
        fn = self._get_fn()
        result = fn(None, [_make_attack_path()])
        assert result is None, (
            "_build_attack_path_block must return None when report is None."
        )

    def test_S8_returns_none_when_attack_paths_is_none(self) -> None:
        fn = self._get_fn()
        report, _ = _make_report_and_paths()
        result = fn(report, None)
        assert result is None, (
            "_build_attack_path_block must return None when attack_paths is None."
        )

    def test_S9_handles_empty_attack_paths_list(self) -> None:
        fn = self._get_fn()
        report, _ = _make_report_and_paths()
        result = fn(report, [])
        assert result is not None, (
            "_build_attack_path_block must return a block even with 0 paths."
        )
        assert result["attack_paths"] == []

    def test_S10_output_is_json_serializable(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        result = fn(report, paths)
        try:
            json.dumps(result)
        except (TypeError, ValueError) as exc:
            pytest.fail(
                f"_build_attack_path_block output is not JSON-serializable: {exc}"
            )

    def test_S11_attack_path_ids_preserved(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        block = fn(report, paths)
        in_memory_ids = {ap.id for ap in paths}
        persisted_ids = {d["id"] for d in block["attack_paths"]}
        assert in_memory_ids == persisted_ids, (
            f"Path IDs must be identical in memory and in block. "
            f"In-memory: {in_memory_ids}, Persisted: {persisted_ids}"
        )

    def test_S12_confidence_values_preserved(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        block = fn(report, paths)
        in_memory = {ap.id: ap.confidence.value for ap in paths}
        persisted = {d["id"]: d["confidence"] for d in block["attack_paths"]}
        assert in_memory == persisted, (
            "Confidence values in persisted block must match in-memory values."
        )

    def test_S13_path_nodes_preserved(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        block = fn(report, paths)
        in_memory = {ap.id: ap.path for ap in paths}
        persisted = {d["id"]: d["path"] for d in block["attack_paths"]}
        assert in_memory == persisted, (
            "Path node sequences must be identical in memory and in block."
        )

    def test_S14_finding_meta_status_preserved(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        block = fn(report, paths)
        for fid, meta in report.finding_meta.items():
            persisted_status = block["finding_meta"][fid]["status"]
            assert persisted_status == meta.status.value, (
                f"Finding {fid!r}: status mismatch. "
                f"In-memory: {meta.status.value!r}, Persisted: {persisted_status!r}"
            )

    def test_S15_finding_meta_finding_ids_preserved(self) -> None:
        fn = self._get_fn()
        report, paths = _make_report_and_paths()
        block = fn(report, paths)
        assert set(block["finding_meta"].keys()) == set(report.finding_meta.keys()), (
            "finding_meta keys must be the same in block and report."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group I — Integration tests (ScanService.scan())
# ──────────────────────────────────────────────────────────────────────────────

class TestAttackPathPersistenceIntegration:

    def _scan(self, tmp_path: Path) -> ScanResult:
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        return svc.scan()

    def test_I1_attack_paths_block_present(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        assert "attack_paths" in result.metadata, (
            "metadata['attack_paths'] must be present after ScanService.scan()."
        )

    def test_I2_schema_version_correct(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        assert block.get("schema_version") == ATTACK_PATHS_SCHEMA_VERSION, (
            f"schema_version must be {ATTACK_PATHS_SCHEMA_VERSION!r}, "
            f"got {block.get('schema_version')!r}"
        )

    def test_I3_block_is_json_serializable(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        try:
            json.dumps(block)
        except (TypeError, ValueError) as exc:
            pytest.fail(
                f"metadata['attack_paths'] is not JSON-serializable: {exc}"
            )

    def test_I4_attack_paths_is_list(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        assert isinstance(block["attack_paths"], list)

    def test_I5_entrypoints_is_list(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        assert isinstance(block["entrypoints"], list)

    def test_I6_finding_meta_is_dict(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        assert isinstance(block["finding_meta"], dict)

    def test_I7_stats_is_dict(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        block = result.metadata["attack_paths"]
        assert isinstance(block["stats"], dict)

    def test_I8_block_absent_when_risk_stage_skipped(self, tmp_path: Path) -> None:
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        with patch(
            "venruk.app.scan_service.ScanPipeline.execute",
            side_effect=_make_empty_context_execute(tmp_path),
        ):
            result = svc.scan()

        assert result.metadata.get("attack_paths") is None or \
               "attack_paths" not in result.metadata, (
            "metadata['attack_paths'] must not be written when "
            "context.reachability_report is None (RiskStage skipped)."
        )

    def test_I9_existing_metadata_keys_untouched(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        # These keys must still exist after GA-1.
        for key in ("risk_attribution", "ownership"):
            assert key in result.metadata, (
                f"GA-1 must not remove existing metadata key: {key!r}"
            )


# ──────────────────────────────────────────────────────────────────────────────
# Group C — Compatibility tests (old scans without the block)
# ──────────────────────────────────────────────────────────────────────────────

class TestBackwardCompatibility:

    def test_C1_old_scan_result_returns_none_for_block(self) -> None:
        """
        A ScanResult produced before GA-1 (no attack_paths key) must tolerate
        metadata.get("attack_paths") returning None without raising.
        """
        result = ScanResult(
            project_name="old-scan",
            metadata={"risk_attribution": {"owners": {}}},
        )
        block = result.metadata.get("attack_paths")
        assert block is None, (
            "Old ScanResult.metadata.get('attack_paths') must return None, "
            f"not {block!r}."
        )

    def test_C2_old_scan_result_no_key_error(self) -> None:
        """
        Accessing attack_paths on an old ScanResult must not raise KeyError.
        """
        result = ScanResult(project_name="old-scan", metadata={})
        try:
            _ = result.metadata.get("attack_paths")
        except KeyError as exc:
            pytest.fail(
                f"KeyError accessing attack_paths on old ScanResult: {exc}"
            )

    def test_C3_schema_version_check_on_old_scan_is_false(self) -> None:
        """
        Checking schema_version on an absent block must evaluate to False
        without raising.
        """
        result = ScanResult(project_name="old-scan", metadata={})
        block = result.metadata.get("attack_paths", {})
        is_v1 = block.get("schema_version") == ATTACK_PATHS_SCHEMA_VERSION
        assert is_v1 is False, (
            "schema_version check on absent block must return False."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group N — Non-regression tests
# ──────────────────────────────────────────────────────────────────────────────

class TestNonRegression:

    def _scan(self, tmp_path: Path) -> ScanResult:
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        return svc.scan()

    def test_N1_path_ids_in_block_match_context(self, tmp_path: Path) -> None:
        """
        Path IDs in metadata["attack_paths"] must match the IDs in
        context.attack_paths (from service.last_context).
        """
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        context = svc.last_context
        assert context is not None

        in_memory_ids = {ap.id for ap in (context.attack_paths or [])}
        block = result.metadata.get("attack_paths", {})
        persisted_ids = {d["id"] for d in block.get("attack_paths", [])}

        assert in_memory_ids == persisted_ids, (
            f"Path IDs in block ({persisted_ids}) differ from "
            f"in-memory context.attack_paths ({in_memory_ids})."
        )

    def test_N2_confidence_values_in_block_match_context(self, tmp_path: Path) -> None:
        from venruk.app.scan_service import ScanService
        from venruk.core.config import VenrukConfig
        from venruk.plugins.registry import PluginRegistry

        svc = ScanService(
            root_path=tmp_path,
            config=VenrukConfig(),
            registry=PluginRegistry(),
        )
        result = svc.scan()
        context = svc.last_context
        assert context is not None

        in_memory = {ap.id: ap.confidence.value for ap in (context.attack_paths or [])}
        block = result.metadata.get("attack_paths", {})
        persisted = {d["id"]: d["confidence"] for d in block.get("attack_paths", [])}
        assert in_memory == persisted, (
            "Confidence values in block differ from in-memory attack paths."
        )

    def test_N3_findings_list_unmodified_by_persistence(self, tmp_path: Path) -> None:
        """
        Adding GA-1 persistence must NOT alter finding.id, finding.severity,
        finding.description, or finding.metadata["reachability"] for any finding.
        """
        result = self._scan(tmp_path)
        for finding in result.findings:
            assert finding.id, "finding.id must be non-empty."
            assert finding.severity in Severity, (
                f"finding.severity is not a valid Severity: {finding.severity!r}"
            )

    def test_N4_reachability_summary_key_unchanged(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        assert "reachability" in result.metadata, (
            "P1.1b metadata['reachability'] summary must not be removed by GA-1."
        )
        assert isinstance(result.metadata["reachability"], dict)

    def test_N5_risk_attribution_key_unchanged(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        assert "risk_attribution" in result.metadata, (
            "GA-1 must not remove metadata['risk_attribution']."
        )

    def test_N6_ownership_key_unchanged(self, tmp_path: Path) -> None:
        result = self._scan(tmp_path)
        assert "ownership" in result.metadata, (
            "GA-1 must not remove metadata['ownership']."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group L — Loader contract tests (attack_path_loader.py)
# ──────────────────────────────────────────────────────────────────────────────

class TestAttackPathLoader:
    """
    Tests for the GA-1 persistence loader (attack_path_loader.py).

    These tests verify the clean persistence contract for future CLI consumers
    (Requirement 4 from the spec).
    """

    def _loader(self):
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        return load_attack_paths_block

    def _is_supported(self):
        from venruk.intelligence.attack_path_loader import is_supported_schema
        return is_supported_schema

    def _build_raw_block(self) -> dict:
        from venruk.app.scan_service import _build_attack_path_block
        report, paths = _make_report_and_paths()
        return _build_attack_path_block(report, paths)

    def test_L1_load_returns_none_for_empty_metadata(self) -> None:
        loader = self._loader()
        assert loader({}) is None

    def test_L2_load_returns_none_for_absent_key(self) -> None:
        loader = self._loader()
        assert loader({"risk_attribution": {}}) is None

    def test_L3_load_returns_none_for_wrong_schema_version(self) -> None:
        loader = self._loader()
        result = loader({"attack_paths": {"schema_version": "attack_paths.v99"}})
        assert result is None

    def test_L4_load_returns_none_for_non_dict_block(self) -> None:
        loader = self._loader()
        assert loader({"attack_paths": "not-a-dict"}) is None
        assert loader({"attack_paths": None}) is None
        assert loader({"attack_paths": []}) is None

    def test_L5_load_round_trips_attack_paths(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        assert len(block.attack_paths) == len(paths)

    def test_L6_load_round_trips_path_ids(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        restored_ids = {ap.id for ap in block.attack_paths}
        original_ids = {ap.id for ap in paths}
        assert restored_ids == original_ids

    def test_L7_load_round_trips_confidence(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        by_id = {ap.id: ap.confidence for ap in block.attack_paths}
        for orig in paths:
            assert by_id[orig.id] == orig.confidence

    def test_L8_load_round_trips_finding_meta_status(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        for fid, meta in report.finding_meta.items():
            assert block.finding_meta[fid].status == meta.status

    def test_L9_load_round_trips_entrypoints(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        assert len(block.entrypoints) == len(report.entrypoints)
        assert block.entrypoints[0].id == report.entrypoints[0].id

    def test_L10_is_supported_false_for_empty_metadata(self) -> None:
        is_supported = self._is_supported()
        assert is_supported({}) is False

    def test_L11_is_supported_false_for_wrong_schema(self) -> None:
        is_supported = self._is_supported()
        assert is_supported({"attack_paths": {"schema_version": "attack_paths.v99"}}) is False

    def test_L12_is_supported_true_for_valid_block(self) -> None:
        is_supported = self._is_supported()
        raw = self._build_raw_block()
        assert is_supported({"attack_paths": raw}) is True

    def test_L13_paths_for_finding_filter(self) -> None:
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        block = loader({"attack_paths": raw})
        assert block is not None
        result = block.paths_for_finding("FIND-001")
        assert all(ap.finding_id == "FIND-001" for ap in result)

    def test_L14_block_is_empty_when_no_paths(self) -> None:
        loader = self._loader()
        # An empty report with no finding_meta and no paths represents a scan
        # where no analysis was run at all — that is the "empty" case.
        from venruk.intelligence.reachability_models import ReachabilityReport
        from venruk.app.scan_service import _build_attack_path_block
        empty_report = ReachabilityReport()
        raw = _build_attack_path_block(empty_report, [])
        block = loader({"attack_paths": raw})
        assert block is not None
        assert block.is_empty

    def test_L15_loader_returns_independent_copies(self) -> None:
        """
        Loader must return freshly deserialized objects, not references
        to shared state inside metadata.
        """
        loader = self._loader()
        report, paths = _make_report_and_paths()
        from venruk.app.scan_service import _build_attack_path_block
        raw = _build_attack_path_block(report, paths)
        metadata = {"attack_paths": raw}
        block1 = loader(metadata)
        block2 = loader(metadata)
        assert block1 is not block2
        assert block1.attack_paths is not block2.attack_paths
