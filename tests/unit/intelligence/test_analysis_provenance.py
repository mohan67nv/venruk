"""
Phase C5.1: Analysis Provenance Foundation tests.

Coverage plan
─────────────
1.  EvidenceKind enum                          —  8 tests
2.  EvidenceRef construction & validation      — 10 tests
3.  EvidenceRef equality and hashing           —  8 tests
4.  EvidenceRef serialization (to/from_dict)   — 10 tests
5.  AnalysisEvidence construction              — 10 tests
6.  AnalysisEvidence deduplication             —  8 tests
7.  AnalysisEvidence sorting / ordering        —  8 tests
8.  AnalysisEvidence views (by_kind, ref_ids)  —  8 tests
9.  AnalysisEvidence merge                     —  8 tests
10. AnalysisEvidence operators (__len__, __bool__, __contains__)  — 8 tests
11. AnalysisEvidence serialization (to/from_dict)  — 10 tests
12. AttackPath optional evidence field         — 10 tests
13. ReachabilityReport optional evidence field — 10 tests
14. Cross-cutting: determinism & round-trips   —  8 tests

Total: 124 tests
"""

from __future__ import annotations

import json

import pytest

from codecto.intelligence.analysis_provenance import (
    AnalysisEvidence,
    EvidenceKind,
    EvidenceRef,
)
from codecto.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    ReachabilityConfidence,
    ReachabilityReport,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ref(kind: EvidenceKind = EvidenceKind.GRAPH_NODE, ref_id: str = "n:x", detail: str = "") -> EvidenceRef:
    return EvidenceRef(kind=kind, ref_id=ref_id, detail=detail)


def _ap(path: list[str] | None = None) -> AttackPath:
    path = path or ["ep:1", "fn:2"]
    return AttackPath(
        finding_id="F-001",
        entrypoint_id="entrypoint:api:aabbccdd",
        path=path,
        edges=[
            EdgeDescriptor(source_id=path[i], target_id=path[i + 1], edge_type="CALLS")
            for i in range(len(path) - 1)
        ],
        confidence=ReachabilityConfidence.HIGH,
        explain="test path",
    )


# ══════════════════════════════════════════════════════════════════════════════
# 1. EvidenceKind enum
# ══════════════════════════════════════════════════════════════════════════════

class TestEvidenceKind:
    def test_str_values_are_lowercase_snake(self):
        for kind in EvidenceKind:
            assert kind.value == kind.value.lower()

    def test_ast_node_value(self):
        assert EvidenceKind.AST_NODE.value == "ast_node"

    def test_graph_node_value(self):
        assert EvidenceKind.GRAPH_NODE.value == "graph_node"

    def test_call_site_value(self):
        assert EvidenceKind.CALL_SITE.value == "call_site"

    def test_entrypoint_value(self):
        assert EvidenceKind.ENTRYPOINT.value == "entrypoint"

    def test_unknown_via_missing(self):
        k = EvidenceKind("totally_unknown_kind_xyz")
        assert k == EvidenceKind.UNKNOWN

    def test_known_kinds_round_trip(self):
        for kind in EvidenceKind:
            assert EvidenceKind(kind.value) == kind

    def test_is_str_enum(self):
        assert isinstance(EvidenceKind.GRAPH_NODE, str)


# ══════════════════════════════════════════════════════════════════════════════
# 2. EvidenceRef construction & validation
# ══════════════════════════════════════════════════════════════════════════════

class TestEvidenceRefConstruction:
    def test_basic_construction(self):
        ref = EvidenceRef(kind=EvidenceKind.GRAPH_NODE, ref_id="func:src/a.py:foo")
        assert ref.kind == EvidenceKind.GRAPH_NODE
        assert ref.ref_id == "func:src/a.py:foo"
        assert ref.detail == ""

    def test_detail_stored(self):
        ref = EvidenceRef(EvidenceKind.CALL_SITE, "callsite:src/a.py:5:4", "call on line 5")
        assert ref.detail == "call on line 5"

    def test_empty_ref_id_raises(self):
        with pytest.raises(ValueError, match="non-empty"):
            EvidenceRef(kind=EvidenceKind.GRAPH_NODE, ref_id="")

    def test_frozen_immutable(self):
        ref = _ref()
        with pytest.raises((AttributeError, TypeError)):
            ref.ref_id = "new_id"  # type: ignore[misc]

    def test_all_kinds_constructable(self):
        for kind in EvidenceKind:
            ref = EvidenceRef(kind=kind, ref_id="test-id")
            assert ref.kind == kind

    def test_ref_id_with_colons(self):
        ref = EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a/b.py:MyClass.method")
        assert ":" in ref.ref_id

    def test_cve_ref(self):
        ref = EvidenceRef(EvidenceKind.CVE, "CVE-2023-12345")
        assert ref.ref_id == "CVE-2023-12345"

    def test_heuristic_ref(self):
        ref = EvidenceRef(EvidenceKind.HEURISTIC, "route_decorator_match")
        assert ref.kind == EvidenceKind.HEURISTIC

    def test_owner_ref(self):
        ref = EvidenceRef(EvidenceKind.OWNER, "team-backend")
        assert ref.ref_id == "team-backend"

    def test_finding_ref(self):
        ref = EvidenceRef(EvidenceKind.FINDING, "VULN-001")
        assert ref.ref_id == "VULN-001"


# ══════════════════════════════════════════════════════════════════════════════
# 3. EvidenceRef equality and hashing
# ══════════════════════════════════════════════════════════════════════════════

class TestEvidenceRefEqualityAndHashing:
    def test_equal_same_kind_and_id(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        b = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        assert a == b

    def test_equal_ignores_detail(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "x", detail="some detail")
        b = EvidenceRef(EvidenceKind.GRAPH_NODE, "x", detail="different detail")
        assert a == b

    def test_not_equal_different_id(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        b = EvidenceRef(EvidenceKind.GRAPH_NODE, "y")
        assert a != b

    def test_not_equal_different_kind(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        b = EvidenceRef(EvidenceKind.CALL_SITE, "x")
        assert a != b

    def test_hash_equal_for_same_kind_id(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        b = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        assert hash(a) == hash(b)

    def test_hash_usable_in_set(self):
        refs = {
            EvidenceRef(EvidenceKind.GRAPH_NODE, "x"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "x"),
            EvidenceRef(EvidenceKind.CALL_SITE, "y"),
        }
        assert len(refs) == 2

    def test_not_equal_to_non_evidence_ref(self):
        ref = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        assert ref != "x"
        assert ref != 42

    def test_reflexive_equality(self):
        ref = _ref()
        assert ref == ref


# ══════════════════════════════════════════════════════════════════════════════
# 4. EvidenceRef serialization (to/from_dict)
# ══════════════════════════════════════════════════════════════════════════════

class TestEvidenceRefSerialization:
    def test_to_dict_contains_kind_and_ref_id(self):
        ref = EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a.py:foo")
        d = ref.to_dict()
        assert d["kind"] == "graph_node"
        assert d["ref_id"] == "func:src/a.py:foo"

    def test_to_dict_omits_empty_detail(self):
        ref = EvidenceRef(EvidenceKind.GRAPH_NODE, "x")
        assert "detail" not in ref.to_dict()

    def test_to_dict_includes_detail_when_nonempty(self):
        ref = EvidenceRef(EvidenceKind.GRAPH_NODE, "x", detail="note")
        assert ref.to_dict()["detail"] == "note"

    def test_from_dict_round_trip_no_detail(self):
        ref = EvidenceRef(EvidenceKind.CALL_SITE, "callsite:x:5:4")
        assert EvidenceRef.from_dict(ref.to_dict()) == ref

    def test_from_dict_round_trip_with_detail(self):
        ref = EvidenceRef(EvidenceKind.ENTRYPOINT, "entrypoint:api:abc", "entry")
        restored = EvidenceRef.from_dict(ref.to_dict())
        assert restored.detail == "entry"

    def test_from_dict_unknown_kind_becomes_unknown(self):
        d = {"kind": "future_kind_xyz", "ref_id": "abc"}
        ref = EvidenceRef.from_dict(d)
        assert ref.kind == EvidenceKind.UNKNOWN
        assert ref.ref_id == "abc"

    def test_to_dict_json_serializable(self):
        ref = EvidenceRef(EvidenceKind.CVE, "CVE-2023-12345", detail="critical")
        json.dumps(ref.to_dict())  # must not raise

    def test_from_dict_missing_detail_defaults_empty(self):
        d = {"kind": "graph_node", "ref_id": "x"}
        ref = EvidenceRef.from_dict(d)
        assert ref.detail == ""

    def test_all_kinds_survive_round_trip(self):
        for kind in EvidenceKind:
            ref = EvidenceRef(kind, "test-id-for-" + kind.value)
            restored = EvidenceRef.from_dict(ref.to_dict())
            assert restored.kind == kind
            assert restored.ref_id == ref.ref_id

    def test_dict_has_exactly_two_or_three_keys(self):
        ref_no_detail = EvidenceRef(EvidenceKind.RULE, "SEC-001")
        ref_with_detail = EvidenceRef(EvidenceKind.RULE, "SEC-001", "injection rule")
        assert set(ref_no_detail.to_dict()) == {"kind", "ref_id"}
        assert set(ref_with_detail.to_dict()) == {"kind", "ref_id", "detail"}


# ══════════════════════════════════════════════════════════════════════════════
# 5. AnalysisEvidence construction
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceConstruction:
    def test_empty_factory(self):
        ev = AnalysisEvidence.empty()
        assert len(ev) == 0
        assert ev.producer == ""
        assert ev.version == "provenance.v1"

    def test_empty_with_producer(self):
        ev = AnalysisEvidence.empty(producer="test.v1")
        assert ev.producer == "test.v1"

    def test_from_refs_single(self):
        ref = _ref(EvidenceKind.GRAPH_NODE, "n1")
        ev = AnalysisEvidence.from_refs([ref])
        assert len(ev) == 1
        assert ref in ev

    def test_from_refs_empty_list(self):
        ev = AnalysisEvidence.from_refs([])
        assert len(ev) == 0

    def test_from_refs_producer_preserved(self):
        ev = AnalysisEvidence.from_refs([], producer="reachability_analyzer.v2")
        assert ev.producer == "reachability_analyzer.v2"

    def test_from_refs_version_preserved(self):
        ev = AnalysisEvidence.from_refs([], version="provenance.v99")
        assert ev.version == "provenance.v99"

    def test_refs_is_tuple(self):
        ev = AnalysisEvidence.from_refs([_ref(ref_id="n1"), _ref(ref_id="n2")])
        assert isinstance(ev.refs, tuple)

    def test_frozen_immutable(self):
        ev = AnalysisEvidence.empty()
        with pytest.raises((AttributeError, TypeError)):
            ev.producer = "other"  # type: ignore[misc]

    def test_default_version_is_provenance_v1(self):
        ev = AnalysisEvidence.from_refs([])
        assert ev.version == "provenance.v1"

    def test_multiple_refs_stored(self):
        refs = [_ref(ref_id=f"n{i}") for i in range(5)]
        ev = AnalysisEvidence.from_refs(refs)
        assert len(ev) == 5


# ══════════════════════════════════════════════════════════════════════════════
# 6. AnalysisEvidence deduplication
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceDeduplication:
    def test_duplicate_kind_and_id_deduplicated(self):
        ref = _ref(EvidenceKind.GRAPH_NODE, "n1")
        ev = AnalysisEvidence.from_refs([ref, ref])
        assert len(ev) == 1

    def test_first_occurrence_kept_by_detail(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "n1", detail="first")
        b = EvidenceRef(EvidenceKind.GRAPH_NODE, "n1", detail="second")
        ev = AnalysisEvidence.from_refs([a, b])
        assert len(ev) == 1
        assert ev.refs[0].detail == "first"

    def test_same_id_different_kind_not_deduplicated(self):
        a = EvidenceRef(EvidenceKind.GRAPH_NODE, "n1")
        b = EvidenceRef(EvidenceKind.CALL_SITE, "n1")
        ev = AnalysisEvidence.from_refs([a, b])
        assert len(ev) == 2

    def test_three_duplicates_reduced_to_one(self):
        ref = _ref(ref_id="n1")
        ev = AnalysisEvidence.from_refs([ref, ref, ref])
        assert len(ev) == 1

    def test_dedup_across_mixed_kinds(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n1"),
            EvidenceRef(EvidenceKind.CALL_SITE, "c1"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n1"),  # duplicate
        ]
        ev = AnalysisEvidence.from_refs(refs)
        assert len(ev) == 2

    def test_empty_after_deduplication_still_valid(self):
        ref = _ref()
        ev = AnalysisEvidence.from_refs([ref, ref])
        assert len(ev) == 1
        assert bool(ev)

    def test_from_dict_deduplication_idempotent(self):
        """from_dict should deduplicate even if dict contains duplicates."""
        d = {
            "refs": [
                {"kind": "graph_node", "ref_id": "n1"},
                {"kind": "graph_node", "ref_id": "n1"},
            ],
            "producer": "",
            "version": "provenance.v1",
        }
        ev = AnalysisEvidence.from_dict(d)
        assert len(ev) == 1

    def test_dedup_is_stable(self):
        """Dedup twice on same input → same result."""
        refs = [_ref(ref_id=f"n{i % 3}") for i in range(9)]
        ev1 = AnalysisEvidence.from_refs(refs)
        ev2 = AnalysisEvidence.from_refs(refs)
        assert ev1 == ev2


# ══════════════════════════════════════════════════════════════════════════════
# 7. AnalysisEvidence sorting / ordering
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceSorting:
    def test_refs_sorted_by_kind_then_ref_id(self):
        refs = [
            EvidenceRef(EvidenceKind.CALL_SITE, "z-callsite"),
            EvidenceRef(EvidenceKind.AST_NODE, "a-node"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "b-node"),
        ]
        ev = AnalysisEvidence.from_refs(refs)
        kinds = [r.kind.value for r in ev.refs]
        assert kinds == sorted(kinds)

    def test_same_kind_sorted_by_ref_id(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, "z-node"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "a-node"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "m-node"),
        ]
        ev = AnalysisEvidence.from_refs(refs)
        ids = [r.ref_id for r in ev.refs]
        assert ids == sorted(ids)

    def test_insertion_order_does_not_affect_result(self):
        refs_fwd = [EvidenceRef(EvidenceKind.GRAPH_NODE, f"n{i}") for i in range(5)]
        refs_rev = list(reversed(refs_fwd))
        ev1 = AnalysisEvidence.from_refs(refs_fwd)
        ev2 = AnalysisEvidence.from_refs(refs_rev)
        assert ev1 == ev2

    def test_to_dict_refs_in_sorted_order(self):
        refs = [
            EvidenceRef(EvidenceKind.RULE, "SEC-002"),
            EvidenceRef(EvidenceKind.RULE, "SEC-001"),
        ]
        ev = AnalysisEvidence.from_refs(refs)
        ids = [r["ref_id"] for r in ev.to_dict()["refs"]]
        assert ids == sorted(ids)

    def test_mixed_kinds_sorted_correctly(self):
        refs = [
            EvidenceRef(EvidenceKind.UNKNOWN, "u1"),
            EvidenceRef(EvidenceKind.AST_NODE, "a1"),
            EvidenceRef(EvidenceKind.CVE, "cve1"),
        ]
        ev = AnalysisEvidence.from_refs(refs)
        kind_values = [r.kind.value for r in ev.refs]
        assert kind_values == sorted(kind_values)

    def test_sorting_deterministic_across_python_restarts(self):
        """Simulate two independent constructions — order must match."""
        refs_a = [EvidenceRef(EvidenceKind.GRAPH_NODE, f"node-{i}") for i in range(10)]
        refs_b = [EvidenceRef(EvidenceKind.GRAPH_NODE, f"node-{i}") for i in range(9, -1, -1)]
        ev_a = AnalysisEvidence.from_refs(refs_a)
        ev_b = AnalysisEvidence.from_refs(refs_b)
        assert ev_a.refs == ev_b.refs

    def test_single_ref_trivially_sorted(self):
        ref = _ref()
        ev = AnalysisEvidence.from_refs([ref])
        assert ev.refs == (ref,)

    def test_empty_refs_tuple(self):
        ev = AnalysisEvidence.empty()
        assert ev.refs == ()


# ══════════════════════════════════════════════════════════════════════════════
# 8. AnalysisEvidence views (by_kind, ref_ids)
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceViews:
    def _evidence_with_mixed_kinds(self) -> AnalysisEvidence:
        return AnalysisEvidence.from_refs([
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n1"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n2"),
            EvidenceRef(EvidenceKind.CALL_SITE, "c1"),
            EvidenceRef(EvidenceKind.ENTRYPOINT, "e1"),
        ])

    def test_by_kind_filters_correctly(self):
        ev = self._evidence_with_mixed_kinds()
        gn = ev.by_kind(EvidenceKind.GRAPH_NODE)
        assert all(r.kind == EvidenceKind.GRAPH_NODE for r in gn.refs)
        assert len(gn) == 2

    def test_by_kind_returns_analysis_evidence(self):
        ev = self._evidence_with_mixed_kinds()
        assert isinstance(ev.by_kind(EvidenceKind.GRAPH_NODE), AnalysisEvidence)

    def test_by_kind_preserves_producer(self):
        ev = AnalysisEvidence.from_refs([_ref()], producer="test")
        filtered = ev.by_kind(EvidenceKind.GRAPH_NODE)
        assert filtered.producer == "test"

    def test_by_kind_missing_kind_returns_empty(self):
        ev = self._evidence_with_mixed_kinds()
        assert len(ev.by_kind(EvidenceKind.CVE)) == 0

    def test_ref_ids_no_filter(self):
        ev = self._evidence_with_mixed_kinds()
        ids = ev.ref_ids()
        assert len(ids) == 4
        assert all(isinstance(i, str) for i in ids)

    def test_ref_ids_with_kind_filter(self):
        ev = self._evidence_with_mixed_kinds()
        ids = ev.ref_ids(EvidenceKind.GRAPH_NODE)
        assert ids == ["n1", "n2"]

    def test_ref_ids_preserves_sort_order(self):
        ev = AnalysisEvidence.from_refs([
            EvidenceRef(EvidenceKind.RULE, "SEC-003"),
            EvidenceRef(EvidenceKind.RULE, "SEC-001"),
            EvidenceRef(EvidenceKind.RULE, "SEC-002"),
        ])
        ids = ev.ref_ids(EvidenceKind.RULE)
        assert ids == sorted(ids)

    def test_ref_ids_empty_when_no_match(self):
        ev = self._evidence_with_mixed_kinds()
        assert ev.ref_ids(EvidenceKind.SBOM_COMPONENT) == []


# ══════════════════════════════════════════════════════════════════════════════
# 9. AnalysisEvidence merge
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceMerge:
    def test_merge_combines_refs(self):
        a = AnalysisEvidence.from_refs([_ref(ref_id="n1")])
        b = AnalysisEvidence.from_refs([_ref(ref_id="n2")])
        merged = a.merge(b)
        assert len(merged) == 2

    def test_merge_deduplicates(self):
        ref = _ref()
        a = AnalysisEvidence.from_refs([ref])
        b = AnalysisEvidence.from_refs([ref])
        merged = a.merge(b)
        assert len(merged) == 1

    def test_merge_uses_self_producer(self):
        a = AnalysisEvidence.from_refs([], producer="prod-a")
        b = AnalysisEvidence.from_refs([], producer="prod-b")
        assert a.merge(b).producer == "prod-a"

    def test_merge_uses_self_version(self):
        a = AnalysisEvidence.from_refs([], version="v1")
        b = AnalysisEvidence.from_refs([], version="v2")
        assert a.merge(b).version == "v1"

    def test_merge_result_is_sorted(self):
        a = AnalysisEvidence.from_refs([EvidenceRef(EvidenceKind.RULE, "SEC-002")])
        b = AnalysisEvidence.from_refs([EvidenceRef(EvidenceKind.RULE, "SEC-001")])
        merged = a.merge(b)
        ids = [r.ref_id for r in merged.refs]
        assert ids == sorted(ids)

    def test_merge_empty_with_empty(self):
        a = AnalysisEvidence.empty()
        b = AnalysisEvidence.empty()
        assert len(a.merge(b)) == 0

    def test_merge_empty_with_nonempty(self):
        a = AnalysisEvidence.empty()
        b = AnalysisEvidence.from_refs([_ref()])
        assert len(a.merge(b)) == 1

    def test_merge_is_not_in_place(self):
        """Merge must return a new object; originals unchanged."""
        a = AnalysisEvidence.from_refs([_ref(ref_id="n1")])
        b = AnalysisEvidence.from_refs([_ref(ref_id="n2")])
        merged = a.merge(b)
        assert len(a) == 1
        assert len(b) == 1
        assert len(merged) == 2


# ══════════════════════════════════════════════════════════════════════════════
# 10. AnalysisEvidence operators
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceOperators:
    def test_len_empty(self):
        assert len(AnalysisEvidence.empty()) == 0

    def test_len_nonempty(self):
        ev = AnalysisEvidence.from_refs([_ref(ref_id="n1"), _ref(ref_id="n2")])
        assert len(ev) == 2

    def test_bool_empty_is_false(self):
        assert not bool(AnalysisEvidence.empty())

    def test_bool_nonempty_is_true(self):
        assert bool(AnalysisEvidence.from_refs([_ref()]))

    def test_contains_ref_present(self):
        ref = _ref()
        ev = AnalysisEvidence.from_refs([ref])
        assert ref in ev

    def test_contains_ref_absent(self):
        ref_a = _ref(ref_id="a")
        ref_b = _ref(ref_id="b")
        ev = AnalysisEvidence.from_refs([ref_a])
        assert ref_b not in ev

    def test_contains_non_ref_false(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        assert "not-a-ref" not in ev

    def test_equality_same_refs(self):
        refs = [_ref(ref_id=f"n{i}") for i in range(3)]
        ev1 = AnalysisEvidence.from_refs(refs)
        ev2 = AnalysisEvidence.from_refs(refs)
        assert ev1 == ev2


# ══════════════════════════════════════════════════════════════════════════════
# 11. AnalysisEvidence serialization (to/from_dict)
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalysisEvidenceSerialization:
    def test_to_dict_contains_required_keys(self):
        ev = AnalysisEvidence.empty()
        d = ev.to_dict()
        assert "refs" in d
        assert "producer" in d
        assert "version" in d

    def test_to_dict_refs_is_list(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        assert isinstance(ev.to_dict()["refs"], list)

    def test_from_dict_round_trip_empty(self):
        ev = AnalysisEvidence.empty(producer="test", version="provenance.v1")
        assert AnalysisEvidence.from_dict(ev.to_dict()) == ev

    def test_from_dict_round_trip_with_refs(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a.py:foo", "note"),
            EvidenceRef(EvidenceKind.CALL_SITE, "callsite:src/a.py:5:4"),
            EvidenceRef(EvidenceKind.ENTRYPOINT, "entrypoint:api:abcd"),
        ]
        ev = AnalysisEvidence.from_refs(refs, producer="test.v1")
        restored = AnalysisEvidence.from_dict(ev.to_dict())
        assert restored == ev
        assert restored.producer == ev.producer

    def test_to_dict_json_serializable(self):
        ev = AnalysisEvidence.from_refs(
            [EvidenceRef(EvidenceKind.CVE, "CVE-2023-12345", "critical")]
        )
        json.dumps(ev.to_dict())  # must not raise

    def test_from_dict_missing_refs_key_defaults_empty(self):
        d = {"producer": "x", "version": "provenance.v1"}
        ev = AnalysisEvidence.from_dict(d)
        assert len(ev) == 0

    def test_from_dict_producer_preserved(self):
        d = {"refs": [], "producer": "my-producer", "version": "provenance.v1"}
        ev = AnalysisEvidence.from_dict(d)
        assert ev.producer == "my-producer"

    def test_from_dict_version_preserved(self):
        d = {"refs": [], "producer": "", "version": "provenance.v99"}
        ev = AnalysisEvidence.from_dict(d)
        assert ev.version == "provenance.v99"

    def test_serialized_dict_is_json_stable(self):
        """Same evidence → same JSON bytes with sort_keys=True."""
        refs = [EvidenceRef(EvidenceKind.GRAPH_NODE, f"n{i}") for i in range(5)]
        ev = AnalysisEvidence.from_refs(refs, producer="prod")
        j1 = json.dumps(ev.to_dict(), sort_keys=True)
        j2 = json.dumps(ev.to_dict(), sort_keys=True)
        assert j1 == j2

    def test_from_dict_unknown_kind_round_trips(self):
        d = {
            "refs": [{"kind": "future_unknown_kind", "ref_id": "abc"}],
            "producer": "",
            "version": "provenance.v1",
        }
        ev = AnalysisEvidence.from_dict(d)
        assert ev.refs[0].kind == EvidenceKind.UNKNOWN
        # Re-serializing unknown kind must not raise
        ev.to_dict()


# ══════════════════════════════════════════════════════════════════════════════
# 12. AttackPath optional evidence field
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathOptionalEvidence:
    def test_default_evidence_is_none(self):
        ap = _ap()
        assert ap.evidence is None

    def test_evidence_can_be_set(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        ap = AttackPath(
            finding_id="F-001",
            entrypoint_id="ep:1",
            path=["ep:1", "fn:2"],
            edges=[EdgeDescriptor("ep:1", "fn:2", "CALLS")],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
            evidence=ev,
        )
        assert ap.evidence is ev

    def test_to_dict_no_evidence_key_when_none(self):
        ap = _ap()
        d = ap.to_dict()
        assert "evidence" not in d

    def test_to_dict_includes_evidence_when_set(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        ap = _ap()
        ap_with_ev = AttackPath(
            finding_id=ap.finding_id,
            entrypoint_id=ap.entrypoint_id,
            path=list(ap.path),
            edges=list(ap.edges),
            confidence=ap.confidence,
            explain=ap.explain,
            evidence=ev,
        )
        d = ap_with_ev.to_dict()
        assert "evidence" in d
        assert isinstance(d["evidence"], dict)

    def test_from_dict_no_evidence_key_gives_none(self):
        ap = _ap()
        restored = AttackPath.from_dict(ap.to_dict())
        assert restored.evidence is None

    def test_from_dict_evidence_restored(self):
        ev = AnalysisEvidence.from_refs([
            EvidenceRef(EvidenceKind.ENTRYPOINT, "ep:1"),
            EvidenceRef(EvidenceKind.CALL_SITE, "callsite:src/a.py:5:4"),
        ], producer="builder.v1")
        ap = AttackPath(
            finding_id="F-001",
            entrypoint_id="ep:1",
            path=["ep:1", "fn:2"],
            edges=[EdgeDescriptor("ep:1", "fn:2", "CALLS")],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
            evidence=ev,
        )
        restored = AttackPath.from_dict(ap.to_dict())
        assert restored.evidence is not None
        assert len(restored.evidence) == 2
        assert restored.evidence.producer == "builder.v1"

    def test_evidence_does_not_affect_attack_path_id(self):
        ap_no_ev = _ap()
        ev = AnalysisEvidence.from_refs([_ref()])
        ap_with_ev = AttackPath(
            finding_id=ap_no_ev.finding_id,
            entrypoint_id=ap_no_ev.entrypoint_id,
            path=list(ap_no_ev.path),
            edges=list(ap_no_ev.edges),
            confidence=ap_no_ev.confidence,
            explain=ap_no_ev.explain,
            evidence=ev,
        )
        assert ap_no_ev.id == ap_with_ev.id

    def test_to_dict_with_evidence_json_serializable(self):
        ev = AnalysisEvidence.from_refs([_ref(EvidenceKind.CVE, "CVE-2023-12345")])
        ap = AttackPath(
            finding_id="F-001",
            entrypoint_id="ep:1",
            path=["ep:1", "fn:2"],
            edges=[EdgeDescriptor("ep:1", "fn:2", "CALLS")],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
            evidence=ev,
        )
        json.dumps(ap.to_dict())  # must not raise

    def test_existing_attack_path_tests_still_pass_without_evidence(self):
        """Regression: existing AttackPath construction without evidence field works."""
        ap = AttackPath(
            finding_id="F-001",
            entrypoint_id="ep:1",
            path=["ep:1", "fn:2"],
            edges=[EdgeDescriptor("ep:1", "fn:2", "CALLS")],
            confidence=ReachabilityConfidence.MEDIUM,
            explain="hops: 1",
        )
        d = ap.to_dict()
        assert d["confidence"] == "MEDIUM"
        assert "evidence" not in d

    def test_round_trip_preserves_evidence_refs(self):
        ev = AnalysisEvidence.from_refs([
            EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a.py:foo"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/b.py:bar"),
        ])
        ap = AttackPath(
            finding_id="F-001",
            entrypoint_id="ep:1",
            path=["ep:1", "fn:2"],
            edges=[EdgeDescriptor("ep:1", "fn:2", "CALLS")],
            confidence=ReachabilityConfidence.HIGH,
            explain="test",
            evidence=ev,
        )
        restored = AttackPath.from_dict(ap.to_dict())
        assert set(restored.evidence.ref_ids()) == {"func:src/a.py:foo", "func:src/b.py:bar"}


# ══════════════════════════════════════════════════════════════════════════════
# 13. ReachabilityReport optional evidence field
# ══════════════════════════════════════════════════════════════════════════════

class TestReachabilityReportOptionalEvidence:
    def test_default_analysis_evidence_is_none(self):
        report = ReachabilityReport()
        assert report.analysis_evidence is None

    def test_analysis_evidence_can_be_set(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        report = ReachabilityReport(analysis_evidence=ev)
        assert report.analysis_evidence is ev

    def test_to_dict_no_analysis_evidence_key_when_none(self):
        report = ReachabilityReport()
        d = report.to_dict()
        assert "analysis_evidence" not in d

    def test_to_dict_includes_analysis_evidence_when_set(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        report = ReachabilityReport(analysis_evidence=ev)
        d = report.to_dict()
        assert "analysis_evidence" in d
        assert isinstance(d["analysis_evidence"], dict)

    def test_from_dict_no_analysis_evidence_key_gives_none(self):
        report = ReachabilityReport()
        restored = ReachabilityReport.from_dict(report.to_dict())
        assert restored.analysis_evidence is None

    def test_from_dict_analysis_evidence_restored(self):
        ev = AnalysisEvidence.from_refs([
            EvidenceRef(EvidenceKind.ENTRYPOINT, "ep:abc"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a.py:foo"),
        ], producer="reachability_analyzer.v2")
        report = ReachabilityReport(analysis_evidence=ev)
        restored = ReachabilityReport.from_dict(report.to_dict())
        assert restored.analysis_evidence is not None
        assert len(restored.analysis_evidence) == 2
        assert restored.analysis_evidence.producer == "reachability_analyzer.v2"

    def test_to_dict_with_evidence_json_serializable(self):
        ev = AnalysisEvidence.from_refs([_ref(EvidenceKind.CVE, "CVE-2023-99999")])
        report = ReachabilityReport(analysis_evidence=ev)
        json.dumps(report.to_dict())  # must not raise

    def test_existing_report_round_trip_still_works(self):
        """Regression: to_dict/from_dict without evidence field is unchanged."""
        report = ReachabilityReport()
        d = report.to_dict()
        restored = ReachabilityReport.from_dict(d)
        assert restored.is_empty()
        assert restored.analysis_evidence is None

    def test_stats_unaffected_by_evidence(self):
        ev = AnalysisEvidence.from_refs([_ref()])
        report = ReachabilityReport(analysis_evidence=ev)
        stats = report.stats
        assert "entrypoints" in stats
        assert "attack_paths" in stats

    def test_round_trip_preserves_all_original_fields(self):
        """Adding evidence must not disturb existing fields in the round-trip."""
        ev = AnalysisEvidence.from_refs([EvidenceRef(EvidenceKind.ENTRYPOINT, "ep:1")])
        report = ReachabilityReport(
            analysis_version="reachability.v2",
            ghost_entrypoint_ids=["func:src/ghost.py:ghost"],
            ambiguous_alias_ids=["callable:python:src/a.py:foo:1-5"],
            analysis_evidence=ev,
        )
        restored = ReachabilityReport.from_dict(report.to_dict())
        assert restored.ghost_entrypoint_ids == ["func:src/ghost.py:ghost"]
        assert restored.ambiguous_alias_ids == ["callable:python:src/a.py:foo:1-5"]
        assert restored.analysis_evidence is not None


# ══════════════════════════════════════════════════════════════════════════════
# 14. Cross-cutting: determinism & round-trips
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismAndRoundTrips:
    def test_same_refs_same_serialized_output(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n2"),
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n1"),
            EvidenceRef(EvidenceKind.CALL_SITE, "c1"),
        ]
        ev1 = AnalysisEvidence.from_refs(refs, producer="test")
        ev2 = AnalysisEvidence.from_refs(list(reversed(refs)), producer="test")
        assert json.dumps(ev1.to_dict(), sort_keys=True) == json.dumps(ev2.to_dict(), sort_keys=True)

    def test_evidence_ref_round_trip_all_kinds_with_detail(self):
        for kind in EvidenceKind:
            ref = EvidenceRef(kind, f"id-for-{kind.value}", detail=f"note-{kind.value}")
            restored = EvidenceRef.from_dict(ref.to_dict())
            assert restored == ref
            assert restored.detail == ref.detail

    def test_analysis_evidence_equality_symmetric(self):
        refs = [_ref(ref_id=f"n{i}") for i in range(3)]
        ev1 = AnalysisEvidence.from_refs(refs)
        ev2 = AnalysisEvidence.from_refs(refs)
        assert ev1 == ev2
        assert ev2 == ev1

    def test_empty_evidence_to_dict_from_dict_equality(self):
        ev = AnalysisEvidence.empty(producer="x", version="provenance.v1")
        restored = AnalysisEvidence.from_dict(ev.to_dict())
        assert restored == ev

    def test_evidence_ref_with_unicode_detail(self):
        ref = EvidenceRef(EvidenceKind.HEURISTIC, "heur-001", detail="路由匹配 route match")
        d = ref.to_dict()
        restored = EvidenceRef.from_dict(d)
        assert restored.detail == ref.detail

    def test_large_evidence_collection_round_trip(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, f"func:src/{i:04d}.py:fn")
            for i in range(100)
        ]
        ev = AnalysisEvidence.from_refs(refs, producer="stress-test")
        restored = AnalysisEvidence.from_dict(ev.to_dict())
        assert len(restored) == 100
        assert restored.producer == "stress-test"

    def test_by_kind_then_merge_round_trip(self):
        refs = [
            EvidenceRef(EvidenceKind.GRAPH_NODE, "n1"),
            EvidenceRef(EvidenceKind.CALL_SITE, "c1"),
            EvidenceRef(EvidenceKind.ENTRYPOINT, "e1"),
        ]
        ev = AnalysisEvidence.from_refs(refs, producer="p")
        part_gn = ev.by_kind(EvidenceKind.GRAPH_NODE)
        part_cs = ev.by_kind(EvidenceKind.CALL_SITE)
        part_ep = ev.by_kind(EvidenceKind.ENTRYPOINT)
        merged = part_gn.merge(part_cs).merge(part_ep)
        assert len(merged) == 3

    def test_json_dumps_consistent_across_constructions(self):
        def make_ev():
            return AnalysisEvidence.from_refs([
                EvidenceRef(EvidenceKind.CVE, "CVE-2023-12345"),
                EvidenceRef(EvidenceKind.GRAPH_NODE, "func:src/a.py:foo"),
            ], producer="test-producer")
        j1 = json.dumps(make_ev().to_dict(), sort_keys=True)
        j2 = json.dumps(make_ev().to_dict(), sort_keys=True)
        assert j1 == j2
