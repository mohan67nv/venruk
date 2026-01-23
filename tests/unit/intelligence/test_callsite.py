"""
Tests for Phase C2.7: CallSite Contracts.

Validates:
  1. CallResolutionState enum — values, str behaviour, JSON serialization.
  2. CallSite — construction, ID generation, determinism, immutability,
     serialization round-trip, from_dict, field validation.
  3. CallResolution — all four states, convenience constructors,
     validation rules, serialization round-trip.
  4. CallSiteReport — add / resolve mutations, all count properties,
     unresolved_count with implicit + explicit, resolution_rate, by_state,
     by_file, by_caller, summary, serialization round-trip.
  5. No graph dependency, no pipeline dependency (import isolation checks).
  6. Backward compatibility — existing tests unaffected.
"""

from __future__ import annotations

import json
import importlib
import sys

import pytest

from codecto.intelligence.callsite import (
    CallResolutionState,
    CallSite,
    CallResolution,
    CallSiteReport,
)
from codecto.intelligence.graph_schema import CALLSITE_ID_PREFIX


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_callsite(
    file_path: str = "src/api/users.py",
    start_line: int = 42,
    start_col: int = 8,
    end_line: int = 42,
    end_col: int = 24,
    caller: str = "callable:python:src/api/users.py:create_user:10-25",
    callee_expr: str = "validate(data)",
    callee_name: str = "validate",
) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(file_path, start_line, start_col),
        caller_callable_id=caller,
        file_path=file_path,
        callee_expression=callee_expr,
        callee_name=callee_name,
        start_line=start_line,
        start_col=start_col,
        end_line=end_line,
        end_col=end_col,
    )


# ── 1. CallResolutionState ────────────────────────────────────────────────────

class TestCallResolutionState:
    def test_all_four_variants_exist(self):
        assert CallResolutionState.RESOLVED
        assert CallResolutionState.UNRESOLVED
        assert CallResolutionState.AMBIGUOUS
        assert CallResolutionState.DYNAMIC

    def test_string_values(self):
        assert CallResolutionState.RESOLVED.value == "resolved"
        assert CallResolutionState.UNRESOLVED.value == "unresolved"
        assert CallResolutionState.AMBIGUOUS.value == "ambiguous"
        assert CallResolutionState.DYNAMIC.value == "dynamic"

    def test_is_str_subclass(self):
        assert isinstance(CallResolutionState.RESOLVED, str)

    def test_round_trip_from_value(self):
        for state in CallResolutionState:
            assert CallResolutionState(state.value) is state

    def test_json_serializable(self):
        data = {"state": CallResolutionState.RESOLVED.value}
        serialized = json.dumps(data)
        assert "resolved" in serialized

    def test_equality_with_string(self):
        assert CallResolutionState.RESOLVED == "resolved"
        assert CallResolutionState.AMBIGUOUS == "ambiguous"


# ── 2. CallSite ───────────────────────────────────────────────────────────────

class TestCallSiteGenerateId:
    def test_format_correct(self):
        cid = CallSite.generate_id("src/api/users.py", 42, 8)
        assert cid == "callsite:src/api/users.py:42:8"

    def test_uses_callsite_prefix(self):
        cid = CallSite.generate_id("mod.py", 1, 0)
        assert cid.startswith(CALLSITE_ID_PREFIX + ":")

    def test_deterministic_same_args(self):
        cid1 = CallSite.generate_id("src/a.py", 10, 4)
        cid2 = CallSite.generate_id("src/a.py", 10, 4)
        assert cid1 == cid2

    def test_different_line_different_id(self):
        assert CallSite.generate_id("a.py", 1, 0) != CallSite.generate_id("a.py", 2, 0)

    def test_different_col_different_id(self):
        assert CallSite.generate_id("a.py", 1, 0) != CallSite.generate_id("a.py", 1, 4)

    def test_different_file_different_id(self):
        assert CallSite.generate_id("a.py", 1, 0) != CallSite.generate_id("b.py", 1, 0)

    def test_zero_col_and_line_one(self):
        cid = CallSite.generate_id("mod.py", 1, 0)
        assert cid == "callsite:mod.py:1:0"


class TestCallSiteConstruction:
    def test_basic_construction(self):
        cs = _make_callsite()
        assert cs.file_path == "src/api/users.py"
        assert cs.start_line == 42
        assert cs.start_col == 8
        assert cs.callee_name == "validate"

    def test_id_matches_generate_id(self):
        cs = _make_callsite(file_path="src/a.py", start_line=5, start_col=2)
        assert cs.id == CallSite.generate_id("src/a.py", 5, 2)

    def test_frozen_immutable(self):
        cs = _make_callsite()
        with pytest.raises((AttributeError, TypeError)):
            cs.start_line = 99  # type: ignore[misc]

    def test_callee_expression_preserved(self):
        cs = _make_callsite(callee_expr="self.repo.save(entity, flush=True)")
        assert cs.callee_expression == "self.repo.save(entity, flush=True)"

    def test_multiline_call_span(self):
        cs = _make_callsite(start_line=10, end_line=14, start_col=4, end_col=1)
        assert cs.end_line == 14
        assert cs.end_col == 1

    def test_caller_callable_id_preserved(self):
        caller = "callable:python:src/api/users.py:UserService.create:10-30"
        cs = _make_callsite(caller=caller)
        assert cs.caller_callable_id == caller


class TestCallSiteSerialization:
    def test_as_dict_keys(self):
        cs = _make_callsite()
        d = cs.as_dict()
        expected_keys = {
            "id", "caller_callable_id", "file_path", "callee_expression",
            "callee_name", "start_line", "start_col", "end_line", "end_col",
        }
        assert set(d.keys()) == expected_keys

    def test_as_dict_values_correct(self):
        cs = _make_callsite(file_path="src/a.py", start_line=5, start_col=2)
        d = cs.as_dict()
        assert d["file_path"] == "src/a.py"
        assert d["start_line"] == 5
        assert d["start_col"] == 2

    def test_from_dict_round_trip(self):
        cs = _make_callsite()
        restored = CallSite.from_dict(cs.as_dict())
        assert restored == cs

    def test_json_serializable(self):
        cs = _make_callsite()
        serialized = json.dumps(cs.as_dict())
        data = json.loads(serialized)
        restored = CallSite.from_dict(data)
        assert restored == cs

    def test_from_dict_coerces_int_fields(self):
        cs = _make_callsite(start_line=7, start_col=3, end_line=7, end_col=20)
        d = cs.as_dict()
        d["start_line"] = "7"   # stringified ints from JSON
        d["start_col"] = "3"
        d["end_line"] = "7"
        d["end_col"] = "20"
        restored = CallSite.from_dict(d)
        assert restored.start_line == 7
        assert restored.start_col == 3


# ── 3. CallResolution ─────────────────────────────────────────────────────────

class TestCallResolutionResolved:
    def test_resolved_state(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        assert r.state is CallResolutionState.RESOLVED

    def test_resolved_callee_id_set(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        assert r.resolved_callee_id == "callable:python:src/a.py:foo:1-5"

    def test_resolved_default_confidence(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        assert r.confidence == 1.0

    def test_resolved_custom_confidence(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5", confidence=0.9)
        assert r.confidence == 0.9

    def test_resolved_candidate_ids_empty(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        assert r.candidate_callee_ids == ()

    def test_resolved_requires_callee_id(self):
        with pytest.raises(ValueError, match="resolved_callee_id"):
            CallResolution(state=CallResolutionState.RESOLVED, resolved_callee_id=None)

    def test_resolved_frozen(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        with pytest.raises((AttributeError, TypeError)):
            r.confidence = 0.5  # type: ignore[misc]


class TestCallResolutionUnresolved:
    def test_unresolved_state(self):
        r = CallResolution.unresolved()
        assert r.state is CallResolutionState.UNRESOLVED

    def test_unresolved_default_confidence(self):
        r = CallResolution.unresolved()
        assert r.confidence == 0.0

    def test_unresolved_no_callee_id(self):
        r = CallResolution.unresolved()
        assert r.resolved_callee_id is None
        assert r.candidate_callee_ids == ()


class TestCallResolutionAmbiguous:
    def test_ambiguous_state(self):
        r = CallResolution.ambiguous(["callable:python:src/a.py:A.go:1-3", "callable:python:src/a.py:B.go:5-7"])
        assert r.state is CallResolutionState.AMBIGUOUS

    def test_ambiguous_candidates_stored(self):
        candidates = ["callable:python:src/a.py:A.go:1-3", "callable:python:src/a.py:B.go:5-7"]
        r = CallResolution.ambiguous(candidates)
        assert r.candidate_callee_ids == tuple(candidates)

    def test_ambiguous_default_confidence(self):
        r = CallResolution.ambiguous(["callable:python:src/a.py:A.go:1-3"])
        assert r.confidence == 0.5

    def test_ambiguous_resolved_callee_id_is_none(self):
        r = CallResolution.ambiguous(["callable:python:src/a.py:A.go:1-3"])
        assert r.resolved_callee_id is None

    def test_ambiguous_requires_candidates(self):
        with pytest.raises(ValueError, match="candidate_callee_ids"):
            CallResolution(
                state=CallResolutionState.AMBIGUOUS,
                candidate_callee_ids=(),
            )

    def test_ambiguous_accepts_tuple(self):
        r = CallResolution.ambiguous(("callable:python:src/a.py:A.go:1-3",))
        assert len(r.candidate_callee_ids) == 1


class TestCallResolutionDynamic:
    def test_dynamic_state(self):
        r = CallResolution.dynamic()
        assert r.state is CallResolutionState.DYNAMIC

    def test_dynamic_confidence_zero(self):
        r = CallResolution.dynamic()
        assert r.confidence == 0.0

    def test_dynamic_no_callee_id(self):
        r = CallResolution.dynamic()
        assert r.resolved_callee_id is None
        assert r.candidate_callee_ids == ()


class TestCallResolutionValidation:
    def test_confidence_above_one_raises(self):
        with pytest.raises(ValueError, match="confidence"):
            CallResolution(state=CallResolutionState.UNRESOLVED, confidence=1.1)

    def test_confidence_below_zero_raises(self):
        with pytest.raises(ValueError, match="confidence"):
            CallResolution(state=CallResolutionState.UNRESOLVED, confidence=-0.1)

    def test_confidence_exactly_zero_ok(self):
        r = CallResolution(state=CallResolutionState.UNRESOLVED, confidence=0.0)
        assert r.confidence == 0.0

    def test_confidence_exactly_one_ok(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5", confidence=1.0)
        assert r.confidence == 1.0


class TestCallResolutionSerialization:
    def test_as_dict_keys(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        d = r.as_dict()
        assert set(d.keys()) == {"state", "resolved_callee_id", "candidate_callee_ids", "confidence"}

    def test_state_serialized_as_string(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        assert r.as_dict()["state"] == "resolved"

    def test_candidate_ids_serialized_as_list(self):
        r = CallResolution.ambiguous(["a", "b"])
        d = r.as_dict()
        assert isinstance(d["candidate_callee_ids"], list)
        assert d["candidate_callee_ids"] == ["a", "b"]

    def test_resolved_round_trip(self):
        r = CallResolution.resolved("callable:python:src/a.py:foo:1-5", confidence=0.9)
        assert CallResolution.from_dict(r.as_dict()) == r

    def test_unresolved_round_trip(self):
        r = CallResolution.unresolved()
        assert CallResolution.from_dict(r.as_dict()) == r

    def test_ambiguous_round_trip(self):
        r = CallResolution.ambiguous(["a", "b"], confidence=0.4)
        assert CallResolution.from_dict(r.as_dict()) == r

    def test_dynamic_round_trip(self):
        r = CallResolution.dynamic()
        assert CallResolution.from_dict(r.as_dict()) == r

    def test_json_serializable(self):
        for r in [
            CallResolution.resolved("callable:python:src/a.py:foo:1-5"),
            CallResolution.unresolved(),
            CallResolution.ambiguous(["a", "b"]),
            CallResolution.dynamic(),
        ]:
            serialized = json.dumps(r.as_dict())
            restored = CallResolution.from_dict(json.loads(serialized))
            assert restored == r


# ── 4. CallSiteReport ─────────────────────────────────────────────────────────

class TestCallSiteReportEmpty:
    def test_empty_report_total_zero(self):
        r = CallSiteReport()
        assert r.total == 0

    def test_empty_report_all_counts_zero(self):
        r = CallSiteReport()
        assert r.resolved_count == 0
        assert r.unresolved_count == 0
        assert r.ambiguous_count == 0
        assert r.dynamic_count == 0

    def test_empty_report_rate_zero(self):
        r = CallSiteReport()
        assert r.resolution_rate == 0.0

    def test_empty_summary_contains_zeros(self):
        r = CallSiteReport()
        s = r.summary()
        assert "total=0" in s
        assert "resolved=0" in s


class TestCallSiteReportAdd:
    def test_add_without_resolution(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs)
        assert report.total == 1
        assert cs.id not in report.resolutions

    def test_add_with_resolution(self):
        report = CallSiteReport()
        cs = _make_callsite()
        res = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        report.add(cs, res)
        assert report.total == 1
        assert report.resolutions[cs.id] == res

    def test_add_multiple(self):
        report = CallSiteReport()
        for i in range(5):
            report.add(_make_callsite(start_line=i + 1, start_col=0))
        assert report.total == 5

    def test_add_replaces_existing_resolution(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs, CallResolution.unresolved())
        report.add(cs, CallResolution.resolved("callable:python:src/a.py:foo:1-5"))
        # The second add should replace the resolution
        assert report.resolutions[cs.id].state is CallResolutionState.RESOLVED


class TestCallSiteReportResolve:
    def test_resolve_attaches_resolution(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs)
        res = CallResolution.resolved("callable:python:src/a.py:foo:1-5")
        report.resolve(cs.id, res)
        assert report.resolutions[cs.id] == res

    def test_resolve_unknown_id_raises(self):
        report = CallSiteReport()
        with pytest.raises(KeyError, match="callsite"):
            report.resolve(
                "callsite:nonexistent.py:99:0",
                CallResolution.unresolved(),
            )

    def test_resolve_replaces_existing(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs, CallResolution.unresolved())
        report.resolve(cs.id, CallResolution.resolved("callable:python:src/a.py:foo:1-5"))
        assert report.resolutions[cs.id].state is CallResolutionState.RESOLVED


class TestCallSiteReportCounts:
    def _make_report(self) -> CallSiteReport:
        """Create a report with 2 resolved, 1 ambiguous, 1 dynamic, 1 implicit unresolved."""
        report = CallSiteReport()
        cs_resolved_1 = _make_callsite(start_line=1)
        cs_resolved_2 = _make_callsite(start_line=2)
        cs_ambiguous = _make_callsite(start_line=3)
        cs_dynamic = _make_callsite(start_line=4)
        cs_implicit_unresolved = _make_callsite(start_line=5)  # no resolution entry

        report.add(cs_resolved_1, CallResolution.resolved("callable:python:a.py:foo:1-3"))
        report.add(cs_resolved_2, CallResolution.resolved("callable:python:a.py:bar:5-7"))
        report.add(cs_ambiguous, CallResolution.ambiguous(["a", "b"]))
        report.add(cs_dynamic, CallResolution.dynamic())
        report.add(cs_implicit_unresolved)  # no resolution
        return report

    def test_total(self):
        assert self._make_report().total == 5

    def test_resolved_count(self):
        assert self._make_report().resolved_count == 2

    def test_ambiguous_count(self):
        assert self._make_report().ambiguous_count == 1

    def test_dynamic_count(self):
        assert self._make_report().dynamic_count == 1

    def test_unresolved_count_includes_implicit(self):
        # 1 explicit UNRESOLVED + 1 implicit (no entry) = 2? No: we have 0 explicit UNRESOLVED.
        # Implicit unresolved: the 5th cs with no entry = 1
        assert self._make_report().unresolved_count == 1

    def test_unresolved_count_includes_explicit_unresolved(self):
        report = CallSiteReport()
        cs_explicit = _make_callsite(start_line=1)
        cs_implicit = _make_callsite(start_line=2)
        report.add(cs_explicit, CallResolution.unresolved())
        report.add(cs_implicit)  # no resolution
        assert report.unresolved_count == 2

    def test_resolution_rate(self):
        report = self._make_report()
        assert report.resolution_rate == pytest.approx(2 / 5)

    def test_resolution_rate_all_resolved(self):
        report = CallSiteReport()
        for i in range(3):
            cs = _make_callsite(start_line=i + 1)
            report.add(cs, CallResolution.resolved(f"callable:python:a.py:f{i}:{i}-{i+1}"))
        assert report.resolution_rate == pytest.approx(1.0)

    def test_resolution_rate_empty(self):
        assert CallSiteReport().resolution_rate == 0.0


class TestCallSiteReportByState:
    def test_by_state_resolved(self):
        report = CallSiteReport()
        cs_r = _make_callsite(start_line=1)
        cs_u = _make_callsite(start_line=2)
        report.add(cs_r, CallResolution.resolved("callable:python:a.py:foo:1-3"))
        report.add(cs_u)
        resolved = report.by_state(CallResolutionState.RESOLVED)
        assert cs_r in resolved
        assert cs_u not in resolved

    def test_by_state_unresolved_includes_implicit(self):
        report = CallSiteReport()
        cs_implicit = _make_callsite(start_line=1)
        cs_explicit = _make_callsite(start_line=2)
        report.add(cs_implicit)
        report.add(cs_explicit, CallResolution.unresolved())
        unresolved = report.by_state(CallResolutionState.UNRESOLVED)
        assert cs_implicit in unresolved
        assert cs_explicit in unresolved

    def test_by_state_ambiguous(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs, CallResolution.ambiguous(["a", "b"]))
        assert cs in report.by_state(CallResolutionState.AMBIGUOUS)

    def test_by_state_dynamic(self):
        report = CallSiteReport()
        cs = _make_callsite()
        report.add(cs, CallResolution.dynamic())
        assert cs in report.by_state(CallResolutionState.DYNAMIC)

    def test_by_state_returns_empty_for_missing(self):
        report = CallSiteReport()
        report.add(_make_callsite(), CallResolution.resolved("callable:python:a.py:foo:1-3"))
        assert report.by_state(CallResolutionState.DYNAMIC) == []


class TestCallSiteReportFilters:
    def test_by_file(self):
        report = CallSiteReport()
        cs_a = _make_callsite(file_path="src/a.py", start_line=1)
        cs_b = _make_callsite(file_path="src/b.py", start_line=1)
        report.add(cs_a)
        report.add(cs_b)
        result = report.by_file("src/a.py")
        assert cs_a in result
        assert cs_b not in result

    def test_by_file_empty(self):
        report = CallSiteReport()
        report.add(_make_callsite(file_path="src/a.py"))
        assert report.by_file("src/b.py") == []

    def test_by_caller(self):
        caller_a = "callable:python:src/a.py:ServiceA.call:1-10"
        caller_b = "callable:python:src/b.py:ServiceB.call:1-10"
        report = CallSiteReport()
        cs_a = _make_callsite(caller=caller_a, start_line=1)
        cs_b = _make_callsite(caller=caller_b, start_line=1)
        report.add(cs_a)
        report.add(cs_b)
        result = report.by_caller(caller_a)
        assert cs_a in result
        assert cs_b not in result

    def test_by_caller_empty(self):
        report = CallSiteReport()
        report.add(_make_callsite(caller="callable:python:src/a.py:foo:1-5"))
        assert report.by_caller("callable:python:src/b.py:bar:1-5") == []


class TestCallSiteReportSummary:
    def test_summary_contains_all_fields(self):
        report = CallSiteReport()
        report.add(_make_callsite(start_line=1), CallResolution.resolved("callable:python:a.py:f:1-3"))
        report.add(_make_callsite(start_line=2))
        s = report.summary()
        assert "total=" in s
        assert "resolved=" in s
        assert "unresolved=" in s
        assert "ambiguous=" in s
        assert "dynamic=" in s
        assert "rate=" in s

    def test_summary_values_correct(self):
        report = CallSiteReport()
        report.add(_make_callsite(start_line=1), CallResolution.resolved("callable:python:a.py:f:1-3"))
        report.add(_make_callsite(start_line=2))
        s = report.summary()
        assert "total=2" in s
        assert "resolved=1" in s
        assert "unresolved=1" in s


class TestCallSiteReportSerialization:
    def test_empty_report_round_trip(self):
        report = CallSiteReport()
        restored = CallSiteReport.from_dict(report.as_dict())
        assert restored.total == 0
        assert restored.resolutions == {}

    def test_round_trip_with_call_sites(self):
        report = CallSiteReport()
        report.add(_make_callsite(start_line=1))
        report.add(_make_callsite(start_line=2), CallResolution.resolved("callable:python:a.py:foo:1-3"))
        report.add(_make_callsite(start_line=3), CallResolution.ambiguous(["a", "b"]))

        restored = CallSiteReport.from_dict(report.as_dict())
        assert restored.total == 3
        assert len(restored.resolutions) == 2

    def test_call_site_fields_preserved_after_round_trip(self):
        cs = _make_callsite(file_path="src/api.py", start_line=77, callee_name="persist")
        report = CallSiteReport()
        report.add(cs)
        restored = CallSiteReport.from_dict(report.as_dict())
        assert restored.call_sites[0].file_path == "src/api.py"
        assert restored.call_sites[0].start_line == 77
        assert restored.call_sites[0].callee_name == "persist"

    def test_resolution_state_preserved_after_round_trip(self):
        cs = _make_callsite()
        report = CallSiteReport()
        report.add(cs, CallResolution.dynamic())
        restored = CallSiteReport.from_dict(report.as_dict())
        assert restored.resolutions[cs.id].state is CallResolutionState.DYNAMIC

    def test_json_serializable(self):
        report = CallSiteReport()
        report.add(_make_callsite(start_line=1), CallResolution.resolved("callable:python:a.py:foo:1-3"))
        report.add(_make_callsite(start_line=2), CallResolution.ambiguous(["a", "b"]))
        report.add(_make_callsite(start_line=3))
        json_str = json.dumps(report.as_dict())
        restored = CallSiteReport.from_dict(json.loads(json_str))
        assert restored.total == 3

    def test_as_dict_structure(self):
        report = CallSiteReport()
        d = report.as_dict()
        assert "call_sites" in d
        assert "resolutions" in d
        assert isinstance(d["call_sites"], list)
        assert isinstance(d["resolutions"], dict)


# ── 5. Isolation checks ───────────────────────────────────────────────────────

class TestModuleIsolation:
    """Verify callsite.py has no imports from graph or pipeline layers."""

    def test_no_graph_import(self):
        import codecto.intelligence.callsite as mod
        source_file = mod.__file__
        with open(source_file) as f:
            source = f.read()
        # Must not import from intelligence.graph (the networkx layer)
        assert "from codecto.intelligence.graph import" not in source
        assert "import codecto.intelligence.graph" not in source

    def test_no_graph_ids_import(self):
        import codecto.intelligence.callsite as mod
        source_file = mod.__file__
        with open(source_file) as f:
            source = f.read()
        assert "from codecto.intelligence.graph_ids" not in source
        assert "import codecto.intelligence.graph_ids" not in source

    def test_no_pipeline_import(self):
        import codecto.intelligence.callsite as mod
        source_file = mod.__file__
        with open(source_file) as f:
            source = f.read()
        assert "from codecto.pipeline" not in source
        assert "from codecto.stages" not in source
        assert "from codecto.app" not in source

    def test_no_ast_builder_import(self):
        import codecto.intelligence.callsite as mod
        source_file = mod.__file__
        with open(source_file) as f:
            source = f.read()
        assert "ast_builder" not in source

    def test_no_reachability_import(self):
        import codecto.intelligence.callsite as mod
        source_file = mod.__file__
        with open(source_file) as f:
            source = f.read()
        assert "from codecto.intelligence.reachability" not in source
        assert "import codecto.intelligence.reachability" not in source


# ── 6. CALLSITE_ID_PREFIX constant ────────────────────────────────────────────

class TestCallsiteIdPrefixConstant:
    def test_prefix_is_callsite(self):
        assert CALLSITE_ID_PREFIX == "callsite"

    def test_generate_id_uses_prefix(self):
        cid = CallSite.generate_id("a.py", 1, 0)
        assert cid.startswith("callsite:")

    def test_prefix_in_graph_schema(self):
        from codecto.intelligence.graph_schema import CALLSITE_ID_PREFIX as p
        assert p == "callsite"


# ── 7. Determinism ────────────────────────────────────────────────────────────

class TestDeterminism:
    def test_callsite_id_deterministic_across_calls(self):
        ids = [CallSite.generate_id("src/a.py", 10, 4) for _ in range(100)]
        assert len(set(ids)) == 1

    def test_callsite_equality_same_fields(self):
        cs1 = _make_callsite(start_line=10, start_col=4)
        cs2 = _make_callsite(start_line=10, start_col=4)
        assert cs1 == cs2

    def test_callsite_inequality_different_line(self):
        cs1 = _make_callsite(start_line=10, start_col=4)
        cs2 = _make_callsite(start_line=11, start_col=4)
        assert cs1 != cs2

    def test_callresolution_equality(self):
        r1 = CallResolution.resolved("callable:python:a.py:foo:1-5", confidence=0.9)
        r2 = CallResolution.resolved("callable:python:a.py:foo:1-5", confidence=0.9)
        assert r1 == r2

    def test_callresolution_inequality_different_state(self):
        r1 = CallResolution.unresolved()
        r2 = CallResolution.dynamic()
        assert r1 != r2
