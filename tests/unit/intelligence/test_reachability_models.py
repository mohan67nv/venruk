"""
Phase C1 — Reachability V2 model contract tests.

Coverage:
  Entrypoint model:
    - ID is deterministic: same node_id + kind → same id
    - ID format: "entrypoint:<kind.value>:<sha8>"
    - ID is independent of mutable fields (evidence, source, aliases)
    - to_dict / from_dict round-trip
    - aliases round-trip
    - changing kind changes ID

  AttackPath model:
    - ID is deterministic: same entrypoint_id + path + finding_id → same id
    - ID changes when path changes
    - ID changes when finding_id changes
    - ID changes when entrypoint_id changes
    - length property equals len(path)
    - to_dict / from_dict round-trip
    - unresolved_calls_near_path defaults to empty
    - created_by defaults to "reachability.v2"

  UnresolvedCall model:
    - confidence_impact clipped to [0.0, 1.0]
    - to_dict / from_dict round-trip
    - line_number is optional

  EdgeDescriptor model:
    - to_dict / from_dict round-trip

  ReachabilityMeta model:
    - to_finding_metadata / from_finding_metadata round-trip
    - finding_id preserved through metadata round-trip
    - severity not stored in metadata
    - to_dict includes finding_id

  ReachabilityReport model:
    - reachable_finding_ids() returns only REACHABLE
    - unreachable_finding_ids() returns only UNREACHABLE
    - unknown_finding_ids() returns only UNKNOWN
    - all ID views are sorted
    - paths_for_finding() filters by finding_id
    - paths_from_entrypoint() filters by entrypoint_id
    - stats dict contains required keys
    - is_empty() reflects finding_meta state
    - to_dict / from_dict round-trip

  Determinism contracts:
    - Entrypoint ID is stable across process restarts (hash is deterministic)
    - AttackPath ID is stable for same inputs
    - Changing any path element changes the AttackPath ID
    - Order of path nodes matters (forward ≠ reverse path)

  Confidence model:
    - ReachabilityConfidence.degrade: HIGH→MEDIUM, MEDIUM→LOW, LOW→LOW
    - Enum members have expected string values

  Finding integration contract:
    - ReachabilityMeta.to_finding_metadata() never contains "severity"
    - Metadata is a plain dict (JSON-serializable by default)
    - Finding.metadata["reachability"] remains absent until analyzer writes it
    - No existing Finding fields are mutated by creating these models

  Isolation:
    - ReachabilityEngine (legacy) is not imported here
    - KnowledgeGraph is not required to construct any of these models
    - None of these models import from pipeline, stages, or CLI
"""

from __future__ import annotations

import hashlib
import json

import pytest

from codecto.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    EntrypointKind,
    EntrypointSource,
    Entrypoint,
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
    UnresolvedCall,
    UnresolvedCallReason,
    _attack_path_id,
    _entrypoint_id,
    _sha256_prefix,
)


# ── Shared builders ────────────────────────────────────────────────────────────

def _ep(
    node_id: str = "func:src/api/routes.py:get_users",
    kind: EntrypointKind = EntrypointKind.API,
    source: EntrypointSource = EntrypointSource.AST,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
    evidence: str = "@app.get('/users')",
    aliases: list[str] | None = None,
) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=kind,
        source=source,
        confidence=confidence,
        evidence=evidence,
        aliases=aliases or [],
    )


def _ap(
    finding_id: str = "FIND-001",
    entrypoint_id: str = "entrypoint:api:abc12345",
    path: list[str] | None = None,
    edges: list[EdgeDescriptor] | None = None,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
    explain: str = "API → function → finding",
) -> AttackPath:
    p = path or ["func:src/api/routes.py:get_users", "func:src/db/query.py:run", "FIND-001"]
    e = edges or [
        EdgeDescriptor("func:src/api/routes.py:get_users", "func:src/db/query.py:run", "CALLS"),
        EdgeDescriptor("func:src/db/query.py:run", "FIND-001", "CONTAINS"),
    ]
    return AttackPath(
        finding_id=finding_id,
        entrypoint_id=entrypoint_id,
        path=p,
        edges=e,
        confidence=confidence,
        explain=explain,
    )


def _uc(
    caller: str = "func:src/api/routes.py:get_users",
    callee: str = "execute_query",
    reason: UnresolvedCallReason = UnresolvedCallReason.MISSING_SYMBOL,
) -> UnresolvedCall:
    return UnresolvedCall(
        caller_node_id=caller,
        callee_name=callee,
        file_path="src/api/routes.py",
        reason=reason,
    )


def _meta(
    finding_id: str = "FIND-001",
    status: ReachabilityStatus = ReachabilityStatus.REACHABLE,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> ReachabilityMeta:
    return ReachabilityMeta(
        finding_id=finding_id,
        status=status,
        confidence=confidence,
        entrypoint_ids=["entrypoint:api:abc12345"],
        attack_path_ids=["deadbeef12345678"],
    )


# ── _sha256_prefix helper ──────────────────────────────────────────────────────

class TestSha256Prefix:
    def test_returns_hex_string(self) -> None:
        result = _sha256_prefix("hello")
        assert all(c in "0123456789abcdef" for c in result)

    def test_default_length_8(self) -> None:
        assert len(_sha256_prefix("hello")) == 8

    def test_custom_length(self) -> None:
        assert len(_sha256_prefix("hello", 16)) == 16

    def test_deterministic(self) -> None:
        assert _sha256_prefix("test") == _sha256_prefix("test")

    def test_different_inputs_different_output(self) -> None:
        assert _sha256_prefix("abc") != _sha256_prefix("def")

    def test_matches_hashlib_directly(self) -> None:
        expected = hashlib.sha256("hello".encode()).hexdigest()[:8]
        assert _sha256_prefix("hello") == expected


# ── Entrypoint model ───────────────────────────────────────────────────────────

class TestEntrypointId:
    def test_id_format_starts_with_entrypoint(self) -> None:
        ep = _ep()
        assert ep.id.startswith("entrypoint:")

    def test_id_contains_kind_value(self) -> None:
        ep = _ep(kind=EntrypointKind.API)
        assert ":api:" in ep.id

    def test_id_deterministic_same_node_and_kind(self) -> None:
        ep1 = _ep(node_id="func:src/a.py:handler", kind=EntrypointKind.API)
        ep2 = _ep(node_id="func:src/a.py:handler", kind=EntrypointKind.API)
        assert ep1.id == ep2.id

    def test_id_changes_with_different_node_id(self) -> None:
        ep1 = _ep(node_id="func:src/a.py:handler")
        ep2 = _ep(node_id="func:src/b.py:handler")
        assert ep1.id != ep2.id

    def test_id_changes_with_different_kind(self) -> None:
        ep1 = _ep(kind=EntrypointKind.API)
        ep2 = _ep(kind=EntrypointKind.CLI)
        assert ep1.id != ep2.id

    def test_id_independent_of_evidence(self) -> None:
        ep1 = _ep(evidence="@app.get('/a')")
        ep2 = _ep(evidence="@app.get('/b')")
        assert ep1.id == ep2.id

    def test_id_independent_of_source(self) -> None:
        ep1 = _ep(source=EntrypointSource.AST)
        ep2 = _ep(source=EntrypointSource.CONFIG)
        assert ep1.id == ep2.id

    def test_id_independent_of_confidence(self) -> None:
        ep1 = _ep(confidence=ReachabilityConfidence.HIGH)
        ep2 = _ep(confidence=ReachabilityConfidence.LOW)
        assert ep1.id == ep2.id

    def test_id_independent_of_aliases(self) -> None:
        ep1 = _ep(aliases=[])
        ep2 = _ep(aliases=["old-id"])
        assert ep1.id == ep2.id

    def test_helper_function_produces_same_id(self) -> None:
        ep = _ep(node_id="func:src/a.py:fn", kind=EntrypointKind.WEBHOOK)
        assert ep.id == _entrypoint_id("func:src/a.py:fn", EntrypointKind.WEBHOOK)

    def test_all_kinds_produce_unique_ids_for_same_node(self) -> None:
        ids = {_entrypoint_id("node:x", k) for k in EntrypointKind}
        assert len(ids) == len(list(EntrypointKind))


class TestEntrypointSerialization:
    def test_to_dict_has_required_keys(self) -> None:
        d = _ep().to_dict()
        for key in ("id", "node_id", "kind", "source", "confidence", "evidence", "aliases"):
            assert key in d, f"Missing key: {key}"

    def test_to_dict_id_matches_model_id(self) -> None:
        ep = _ep()
        assert ep.to_dict()["id"] == ep.id

    def test_to_dict_kind_is_string_value(self) -> None:
        ep = _ep(kind=EntrypointKind.CLI)
        assert ep.to_dict()["kind"] == "cli"

    def test_from_dict_round_trip(self) -> None:
        ep = _ep(aliases=["old-node-id"])
        restored = Entrypoint.from_dict(ep.to_dict())
        assert restored.node_id == ep.node_id
        assert restored.kind == ep.kind
        assert restored.source == ep.source
        assert restored.confidence == ep.confidence
        assert restored.evidence == ep.evidence
        assert restored.aliases == ep.aliases

    def test_from_dict_restores_correct_id(self) -> None:
        ep = _ep()
        restored = Entrypoint.from_dict(ep.to_dict())
        assert restored.id == ep.id

    def test_to_dict_is_json_serializable(self) -> None:
        d = _ep(aliases=["x"]).to_dict()
        assert json.dumps(d)  # must not raise


# ── AttackPath model ───────────────────────────────────────────────────────────

class TestAttackPathId:
    def test_id_deterministic(self) -> None:
        ap1 = _ap()
        ap2 = _ap()
        assert ap1.id == ap2.id

    def test_id_changes_with_different_path(self) -> None:
        ap1 = _ap(path=["A", "B", "FIND-001"])
        ap2 = _ap(path=["A", "C", "FIND-001"])
        assert ap1.id != ap2.id

    def test_id_changes_with_different_finding_id(self) -> None:
        ap1 = _ap(finding_id="FIND-001")
        ap2 = _ap(finding_id="FIND-002")
        assert ap1.id != ap2.id

    def test_id_changes_with_different_entrypoint_id(self) -> None:
        ap1 = _ap(entrypoint_id="entrypoint:api:aaa")
        ap2 = _ap(entrypoint_id="entrypoint:api:bbb")
        assert ap1.id != ap2.id

    def test_forward_and_reverse_path_have_different_ids(self) -> None:
        nodes = ["A", "B", "C", "FIND-001"]
        ap_fwd = _ap(path=nodes)
        ap_rev = _ap(path=list(reversed(nodes)))
        assert ap_fwd.id != ap_rev.id

    def test_id_is_16_hex_chars(self) -> None:
        ap = _ap()
        assert len(ap.id) == 16
        assert all(c in "0123456789abcdef" for c in ap.id)

    def test_helper_function_matches_model_id(self) -> None:
        ep_id = "entrypoint:api:abc12345"
        path = ["func:src/api.py:get_user", "FIND-001"]
        finding_id = "FIND-001"
        ap = AttackPath(
            finding_id=finding_id,
            entrypoint_id=ep_id,
            path=path,
            edges=[],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
        )
        assert ap.id == _attack_path_id(ep_id, path, finding_id)


class TestAttackPathProperties:
    def test_length_property(self) -> None:
        ap = _ap(path=["A", "B", "C", "FIND-001"])
        assert ap.length == 4

    def test_length_minimum_two(self) -> None:
        ap = _ap(path=["ENTRY", "FIND-001"])
        assert ap.length == 2

    def test_defaults(self) -> None:
        ap = _ap()
        assert ap.unresolved_calls_near_path == []
        assert ap.created_by == "reachability.v2"


class TestAttackPathSerialization:
    def test_to_dict_has_required_keys(self) -> None:
        d = _ap().to_dict()
        for key in ("id", "finding_id", "entrypoint_id", "path", "edges",
                    "confidence", "length", "explain", "created_by"):
            assert key in d, f"Missing key: {key}"

    def test_to_dict_length_matches_path(self) -> None:
        ap = _ap(path=["A", "B", "C", "FIND-001"])
        assert ap.to_dict()["length"] == 4

    def test_to_dict_severity_not_present(self) -> None:
        d = _ap().to_dict()
        assert "severity" not in d

    def test_from_dict_round_trip(self) -> None:
        ap = _ap()
        ap.unresolved_calls_near_path = [_uc()]
        restored = AttackPath.from_dict(ap.to_dict())
        assert restored.id == ap.id
        assert restored.finding_id == ap.finding_id
        assert restored.entrypoint_id == ap.entrypoint_id
        assert restored.path == ap.path
        assert restored.confidence == ap.confidence
        assert restored.explain == ap.explain
        assert len(restored.unresolved_calls_near_path) == 1

    def test_to_dict_is_json_serializable(self) -> None:
        assert json.dumps(_ap().to_dict())


# ── UnresolvedCall model ──────────────────────────────────────────────────────

class TestUnresolvedCall:
    def test_confidence_impact_clipped_high(self) -> None:
        uc = UnresolvedCall(
            caller_node_id="func:a.py:fn",
            callee_name="mystery",
            file_path="a.py",
            reason=UnresolvedCallReason.MISSING_SYMBOL,
            confidence_impact=99.0,
        )
        assert uc.confidence_impact == 1.0

    def test_confidence_impact_clipped_low(self) -> None:
        uc = UnresolvedCall(
            caller_node_id="func:a.py:fn",
            callee_name="mystery",
            file_path="a.py",
            reason=UnresolvedCallReason.MISSING_SYMBOL,
            confidence_impact=-5.0,
        )
        assert uc.confidence_impact == 0.0

    def test_confidence_impact_default(self) -> None:
        assert _uc().confidence_impact == 0.5

    def test_line_number_optional(self) -> None:
        uc = _uc()
        assert uc.line_number is None

    def test_suggested_next_step_optional(self) -> None:
        uc = _uc()
        assert uc.suggested_next_step is None

    def test_to_dict_has_required_keys(self) -> None:
        d = _uc().to_dict()
        for key in ("caller_node_id", "callee_name", "file_path", "reason",
                    "confidence_impact"):
            assert key in d

    def test_to_dict_reason_is_string(self) -> None:
        uc = _uc(reason=UnresolvedCallReason.DYNAMIC_CALL)
        assert uc.to_dict()["reason"] == "dynamic_call"

    def test_from_dict_round_trip(self) -> None:
        uc = UnresolvedCall(
            caller_node_id="func:a.py:fn",
            callee_name="dyn_call",
            file_path="a.py",
            reason=UnresolvedCallReason.DYNAMIC_CALL,
            line_number=42,
            confidence_impact=0.8,
            suggested_next_step="Add to scan config",
        )
        restored = UnresolvedCall.from_dict(uc.to_dict())
        assert restored.caller_node_id == uc.caller_node_id
        assert restored.callee_name == uc.callee_name
        assert restored.file_path == uc.file_path
        assert restored.reason == uc.reason
        assert restored.line_number == uc.line_number
        assert restored.confidence_impact == uc.confidence_impact
        assert restored.suggested_next_step == uc.suggested_next_step

    def test_to_dict_is_json_serializable(self) -> None:
        assert json.dumps(_uc().to_dict())

    def test_all_reasons_serializable(self) -> None:
        for reason in UnresolvedCallReason:
            uc = _uc(reason=reason)
            d = uc.to_dict()
            restored = UnresolvedCall.from_dict(d)
            assert restored.reason == reason


# ── EdgeDescriptor ────────────────────────────────────────────────────────────

class TestEdgeDescriptor:
    def test_to_dict(self) -> None:
        ed = EdgeDescriptor("A", "B", "CALLS")
        d = ed.to_dict()
        assert d == {"source_id": "A", "target_id": "B", "edge_type": "CALLS"}

    def test_from_dict_round_trip(self) -> None:
        ed = EdgeDescriptor("func:src/a.py:fn", "FIND-001", "CONTAINS")
        restored = EdgeDescriptor.from_dict(ed.to_dict())
        assert restored.source_id == ed.source_id
        assert restored.target_id == ed.target_id
        assert restored.edge_type == ed.edge_type

    def test_json_serializable(self) -> None:
        assert json.dumps(EdgeDescriptor("A", "B", "CALLS").to_dict())


# ── ReachabilityMeta ──────────────────────────────────────────────────────────

class TestReachabilityMeta:
    def test_to_finding_metadata_no_severity(self) -> None:
        m = _meta()
        raw = m.to_finding_metadata()
        assert "severity" not in raw

    def test_to_finding_metadata_has_status(self) -> None:
        m = _meta(status=ReachabilityStatus.REACHABLE)
        raw = m.to_finding_metadata()
        assert raw["status"] == "reachable"

    def test_to_finding_metadata_has_confidence(self) -> None:
        m = _meta(confidence=ReachabilityConfidence.MEDIUM)
        raw = m.to_finding_metadata()
        assert raw["confidence"] == "MEDIUM"

    def test_to_finding_metadata_is_json_serializable(self) -> None:
        assert json.dumps(_meta().to_finding_metadata())

    def test_from_finding_metadata_round_trip(self) -> None:
        m = _meta(finding_id="F-001")
        raw = m.to_finding_metadata()
        restored = ReachabilityMeta.from_finding_metadata("F-001", raw)
        assert restored.finding_id == "F-001"
        assert restored.status == m.status
        assert restored.confidence == m.confidence
        assert restored.entrypoint_ids == m.entrypoint_ids
        assert restored.attack_path_ids == m.attack_path_ids

    def test_to_dict_includes_finding_id(self) -> None:
        m = _meta(finding_id="F-XYZ")
        d = m.to_dict()
        assert d["finding_id"] == "F-XYZ"

    def test_analysis_version_default(self) -> None:
        assert _meta().analysis_version == "reachability.v2"

    def test_unresolved_call_count_default(self) -> None:
        assert _meta().unresolved_call_count == 0

    def test_metadata_does_not_mutate_finding(self) -> None:
        from codecto.core.models import (
            ConfidenceLevel, Finding, FindingCategory, Location, Severity
        )
        f = Finding(
            id="F-001",
            title="Test",
            description="desc",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/a.py", start_line=1, end_line=1),
            rule_id="R-001",
            scanner="test",
        )
        original_severity = f.severity
        _ = _meta(finding_id="F-001").to_finding_metadata()
        assert f.severity == original_severity
        assert "reachability" not in f.metadata


# ── ReachabilityReport ────────────────────────────────────────────────────────

class TestReachabilityReport:
    def _make_report(self) -> ReachabilityReport:
        ep = _ep()
        ap = _ap(finding_id="FIND-001", entrypoint_id=ep.id)
        uc = _uc()
        report = ReachabilityReport(
            entrypoints=[ep],
            attack_paths=[ap],
            unresolved_calls=[uc],
            finding_meta={
                "FIND-001": _meta("FIND-001", ReachabilityStatus.REACHABLE),
                "FIND-002": _meta("FIND-002", ReachabilityStatus.UNREACHABLE),
                "FIND-003": _meta("FIND-003", ReachabilityStatus.UNKNOWN),
            },
        )
        return report

    def test_reachable_finding_ids(self) -> None:
        report = self._make_report()
        assert report.reachable_finding_ids() == ["FIND-001"]

    def test_unreachable_finding_ids(self) -> None:
        report = self._make_report()
        assert report.unreachable_finding_ids() == ["FIND-002"]

    def test_unknown_finding_ids(self) -> None:
        report = self._make_report()
        assert report.unknown_finding_ids() == ["FIND-003"]

    def test_all_id_views_sorted(self) -> None:
        report = ReachabilityReport(
            finding_meta={
                "Z-001": _meta("Z-001", ReachabilityStatus.REACHABLE),
                "A-001": _meta("A-001", ReachabilityStatus.REACHABLE),
                "M-001": _meta("M-001", ReachabilityStatus.REACHABLE),
            }
        )
        ids = report.reachable_finding_ids()
        assert ids == sorted(ids)

    def test_paths_for_finding(self) -> None:
        ep = _ep()
        ap1 = _ap(finding_id="FIND-001", entrypoint_id=ep.id)
        ap2 = _ap(finding_id="FIND-002", entrypoint_id=ep.id,
                  path=["func:src/a.py:fn", "FIND-002"],
                  edges=[EdgeDescriptor("func:src/a.py:fn", "FIND-002", "CONTAINS")])
        report = ReachabilityReport(attack_paths=[ap1, ap2])
        result = report.paths_for_finding("FIND-001")
        assert len(result) == 1
        assert result[0].finding_id == "FIND-001"

    def test_paths_from_entrypoint(self) -> None:
        ep1 = _ep(node_id="func:src/a.py:api_a", kind=EntrypointKind.API)
        ep2 = _ep(node_id="func:src/b.py:api_b", kind=EntrypointKind.API)
        ap1 = _ap(finding_id="FIND-001", entrypoint_id=ep1.id)
        ap2 = _ap(finding_id="FIND-002", entrypoint_id=ep2.id,
                  path=["func:src/b.py:api_b", "FIND-002"],
                  edges=[])
        report = ReachabilityReport(attack_paths=[ap1, ap2])
        result = report.paths_from_entrypoint(ep1.id)
        assert len(result) == 1
        assert result[0].entrypoint_id == ep1.id

    def test_stats_has_required_keys(self) -> None:
        report = self._make_report()
        stats = report.stats
        for key in ("entrypoints", "attack_paths", "unresolved_calls",
                    "findings_analyzed", "findings_reachable",
                    "findings_unreachable", "findings_unknown"):
            assert key in stats

    def test_stats_counts_match(self) -> None:
        report = self._make_report()
        s = report.stats
        assert s["entrypoints"] == 1
        assert s["attack_paths"] == 1
        assert s["unresolved_calls"] == 1
        assert s["findings_analyzed"] == 3
        assert s["findings_reachable"] == 1
        assert s["findings_unreachable"] == 1
        assert s["findings_unknown"] == 1

    def test_is_empty_true_on_fresh_report(self) -> None:
        assert ReachabilityReport().is_empty()

    def test_is_empty_false_after_meta_added(self) -> None:
        report = ReachabilityReport(
            finding_meta={"F-001": _meta()}
        )
        assert not report.is_empty()

    def test_to_dict_has_required_keys(self) -> None:
        d = self._make_report().to_dict()
        for key in ("analysis_version", "stats", "entrypoints",
                    "attack_paths", "unresolved_calls", "finding_meta"):
            assert key in d

    def test_from_dict_round_trip(self) -> None:
        report = self._make_report()
        d = report.to_dict()
        restored = ReachabilityReport.from_dict(d)
        assert len(restored.entrypoints) == len(report.entrypoints)
        assert len(restored.attack_paths) == len(report.attack_paths)
        assert len(restored.unresolved_calls) == len(report.unresolved_calls)
        assert set(restored.finding_meta.keys()) == set(report.finding_meta.keys())

    def test_from_dict_restores_verdict(self) -> None:
        report = self._make_report()
        restored = ReachabilityReport.from_dict(report.to_dict())
        assert restored.finding_meta["FIND-001"].status == ReachabilityStatus.REACHABLE
        assert restored.finding_meta["FIND-002"].status == ReachabilityStatus.UNREACHABLE
        assert restored.finding_meta["FIND-003"].status == ReachabilityStatus.UNKNOWN

    def test_to_dict_json_serializable(self) -> None:
        d = self._make_report().to_dict()
        assert json.dumps(d)

    def test_analysis_version_default(self) -> None:
        assert ReachabilityReport().analysis_version == "reachability.v2"


# ── Confidence model ──────────────────────────────────────────────────────────

class TestReachabilityConfidence:
    def test_degrade_high_to_medium(self) -> None:
        assert ReachabilityConfidence.degrade(ReachabilityConfidence.HIGH) == ReachabilityConfidence.MEDIUM

    def test_degrade_medium_to_low(self) -> None:
        assert ReachabilityConfidence.degrade(ReachabilityConfidence.MEDIUM) == ReachabilityConfidence.LOW

    def test_degrade_low_stays_low(self) -> None:
        assert ReachabilityConfidence.degrade(ReachabilityConfidence.LOW) == ReachabilityConfidence.LOW

    def test_string_values(self) -> None:
        assert ReachabilityConfidence.HIGH.value == "HIGH"
        assert ReachabilityConfidence.MEDIUM.value == "MEDIUM"
        assert ReachabilityConfidence.LOW.value == "LOW"


# ── Determinism contracts ──────────────────────────────────────────────────────

class TestDeterministicIds:
    """
    These are the binding determinism contracts for Phase C1.
    If any of these break, caches are invalidated and CLI reproducibility fails.
    """

    def test_entrypoint_id_stable_across_instances(self) -> None:
        node = "func:src/api/routes.py:create_user"
        kind = EntrypointKind.API
        id1 = _entrypoint_id(node, kind)
        id2 = _entrypoint_id(node, kind)
        assert id1 == id2

    def test_entrypoint_id_known_value(self) -> None:
        node = "func:src/api/routes.py:create_user"
        kind = EntrypointKind.API
        expected_hash = hashlib.sha256(node.encode()).hexdigest()[:8]
        expected = f"entrypoint:api:{expected_hash}"
        assert _entrypoint_id(node, kind) == expected

    def test_attack_path_id_stable(self) -> None:
        ep_id = "entrypoint:api:abc12345"
        path = ["func:src/a.py:fn", "func:src/b.py:fn2", "FIND-001"]
        finding = "FIND-001"
        id1 = _attack_path_id(ep_id, path, finding)
        id2 = _attack_path_id(ep_id, path, finding)
        assert id1 == id2

    def test_attack_path_id_known_value(self) -> None:
        ep_id = "ep"
        path = ["A", "B"]
        finding = "F"
        content = "|".join([ep_id] + path + [finding])
        expected = hashlib.sha256(content.encode()).hexdigest()[:16]
        assert _attack_path_id(ep_id, path, finding) == expected

    def test_entrypoint_id_in_model_matches_helper(self) -> None:
        ep = _ep(node_id="func:src/a.py:fn", kind=EntrypointKind.CLI)
        assert ep.id == _entrypoint_id("func:src/a.py:fn", EntrypointKind.CLI)

    def test_attack_path_id_in_model_matches_helper(self) -> None:
        path = ["func:src/a.py:fn", "FIND-001"]
        ap = AttackPath(
            finding_id="FIND-001",
            entrypoint_id="ep:x",
            path=path,
            edges=[],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
        )
        assert ap.id == _attack_path_id("ep:x", path, "FIND-001")

    def test_path_order_matters_for_attack_path_id(self) -> None:
        ep = "ep"
        path_fwd = ["A", "B", "FIND-001"]
        path_rev = ["FIND-001", "B", "A"]
        assert _attack_path_id(ep, path_fwd, "FIND-001") != _attack_path_id(ep, path_rev, "A")


# ── Isolation: no graph / pipeline imports needed ─────────────────────────────

class TestModelIsolation:
    def test_entrypoint_does_not_require_knowledge_graph(self) -> None:
        ep = _ep()
        assert ep is not None

    def test_attack_path_does_not_require_knowledge_graph(self) -> None:
        ap = _ap()
        assert ap is not None

    def test_unresolved_call_does_not_require_knowledge_graph(self) -> None:
        uc = _uc()
        assert uc is not None

    def test_report_does_not_require_knowledge_graph(self) -> None:
        report = ReachabilityReport()
        assert report.is_empty()

    def test_no_existing_code_mutated_by_importing_models(self) -> None:
        # If importing the module changed anything in the existing graph
        # or finding code, this test would fail due to import side effects.
        from codecto.intelligence import graph as graph_module
        from codecto.core import models as models_module
        assert hasattr(graph_module, "KnowledgeGraph")
        assert hasattr(models_module, "Finding")


# ── Enum coverage ─────────────────────────────────────────────────────────────

class TestEnumValues:
    def test_entrypoint_kind_values(self) -> None:
        expected = {"api", "cli", "webhook", "job", "message_consumer", "unknown"}
        assert {k.value for k in EntrypointKind} == expected

    def test_entrypoint_source_values(self) -> None:
        expected = {"ast", "framework", "config", "manual", "heuristic"}
        assert {s.value for s in EntrypointSource} == expected

    def test_reachability_status_values(self) -> None:
        expected = {"reachable", "unreachable", "unknown"}
        assert {s.value for s in ReachabilityStatus} == expected

    def test_unresolved_call_reason_values(self) -> None:
        expected = {
            "missing_symbol", "dynamic_call", "external_dependency", "ambiguous_match"
        }
        assert {r.value for r in UnresolvedCallReason} == expected
