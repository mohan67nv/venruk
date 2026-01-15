"""
Unit tests for Phase 3 — Architecture Scanner.

Tests cover:
- Import graph construction
- Circular dependency detection (Tarjan's algorithm)
- Coupling metrics (Ca, Ce, Instability)
- God class and god module detection
- SRP concern group detection
"""
from __future__ import annotations

import textwrap

from codecto.scanners.architecture.coupling import (
    GOD_CLASS_ATTR_THRESHOLD,
    GOD_CLASS_METHOD_THRESHOLD,
    GOD_MODULE_DEF_THRESHOLD,
    _detect_concern_groups,
    analyse_class_metrics,
    analyse_module_metrics,
)
from codecto.scanners.architecture.import_graph import (
    ImportGraph,
    build_import_graph,
)

# ── Import Graph tests ──────────────────────────────────────────────────────────

class TestImportGraph:
    def _make_graph(self) -> ImportGraph:
        """Create a test graph: A→B, B→C, C→A (cycle), D→A."""
        g = ImportGraph()
        for name in ("a", "b", "c", "d"):
            g.add_module(name, f"/src/{name}.py")
        g.add_edge("a", "b")
        g.add_edge("b", "c")
        g.add_edge("c", "a")  # Creates cycle: a→b→c→a
        g.add_edge("d", "a")
        return g

    def test_afferent_coupling(self):
        g = self._make_graph()
        # Module "a" is imported by c and d
        assert g.nodes["a"].afferent_coupling == 2

    def test_efferent_coupling(self):
        g = self._make_graph()
        # Module "a" imports b
        assert g.nodes["a"].efferent_coupling == 1

    def test_instability(self):
        g = self._make_graph()
        # a: Ce=1, Ca=2 → I = 1/(1+2) = 0.333
        node_a = g.nodes["a"]
        assert abs(node_a.instability - (1/3)) < 0.01

    def test_fully_stable_module(self):
        g = ImportGraph()
        g.add_module("core", "/core.py")
        # core is never imported, never imports
        assert g.nodes["core"].instability == 0.0

    def test_find_cycles_detects_three_node_cycle(self):
        g = self._make_graph()
        cycles = g.find_cycles()
        assert len(cycles) >= 1
        # Cycle should contain a, b, c
        cycle_members = set()
        for cycle in cycles:
            cycle_members.update(cycle)
        assert {"a", "b", "c"}.issubset(cycle_members)

    def test_no_cycles_in_dag(self):
        g = ImportGraph()
        for name in ("a", "b", "c"):
            g.add_module(name, f"/{name}.py")
        g.add_edge("a", "b")
        g.add_edge("b", "c")
        # a→b→c is a DAG (no cycle)
        cycles = g.find_cycles()
        assert cycles == []

    def test_self_loop_not_a_cycle(self):
        """A module importing itself is unusual but shouldn't crash."""
        g = ImportGraph()
        g.add_module("selfref", "/selfref.py")
        g.add_edge("selfref", "selfref")
        # Self-loops should not be counted as a SCC of size > 1
        cycles = g.find_cycles()
        assert all(len(c) > 1 for c in cycles)


class TestBuildImportGraph:
    def test_builds_graph_from_python_files(self, tmp_path):
        # Create a simple two-module project
        pkg = tmp_path / "mypkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("")
        (pkg / "a.py").write_text("from mypkg import b\n")
        (pkg / "b.py").write_text("# no imports\n")

        files = [str(pkg / "a.py"), str(pkg / "b.py"), str(pkg / "__init__.py")]
        graph = build_import_graph(files, str(tmp_path))

        assert len(graph.nodes) >= 2

    def test_syntax_error_file_skipped(self, tmp_path):
        """A file with a syntax error should be skipped, not crash."""
        f = tmp_path / "broken.py"
        f.write_text("def broken(:\n")
        graph = build_import_graph([str(f)], str(tmp_path))
        # Node may or may not be present, but no exception raised
        assert isinstance(graph, ImportGraph)


# ── Coupling (God object) tests ────────────────────────────────────────────────

NORMAL_CLASS = textwrap.dedent("""\
    class MyService:
        def __init__(self):
            self.db = None
            self.cache = None

        def get_user(self, uid):
            return self.db.get(uid)

        def create_user(self, data):
            return self.db.save(data)

        def _validate(self, data):
            pass
""")

# Generate a god class with 25 public methods
_GOD_METHODS = "\n".join(
    f"    def public_method_{i}(self): pass" for i in range(GOD_CLASS_METHOD_THRESHOLD + 5)
)
GOD_CLASS_CODE = f"class GodClass:\n{_GOD_METHODS}\n"

# Generate a god class with many attributes
_GOD_ATTRS = "        " + "\n        ".join(
    f"self.attr_{i} = None" for i in range(GOD_CLASS_ATTR_THRESHOLD + 5)
)
GOD_ATTR_CLASS = f"class ManyAttrClass:\n    def __init__(self):\n{_GOD_ATTRS}\n"

# Generate a god module
_GOD_FUNCS = "\n".join(
    f"def public_func_{i}(): pass" for i in range(GOD_MODULE_DEF_THRESHOLD + 5)
)


class TestClassMetrics:
    def test_normal_class_not_god(self):
        metrics = analyse_class_metrics(NORMAL_CLASS, "test.py")
        assert len(metrics) == 1
        assert not metrics[0].is_god_class

    def test_too_many_methods_is_god(self):
        metrics = analyse_class_metrics(GOD_CLASS_CODE, "test.py")
        assert len(metrics) == 1
        assert metrics[0].is_god_class
        assert metrics[0].public_method_count >= GOD_CLASS_METHOD_THRESHOLD

    def test_too_many_attrs_is_god(self):
        metrics = analyse_class_metrics(GOD_ATTR_CLASS, "test.py")
        assert len(metrics) == 1
        assert metrics[0].is_god_class
        assert metrics[0].instance_attr_count >= GOD_CLASS_ATTR_THRESHOLD

    def test_class_name_captured(self):
        metrics = analyse_class_metrics(NORMAL_CLASS, "test.py")
        assert metrics[0].name == "MyService"

    def test_line_numbers_positive(self):
        metrics = analyse_class_metrics(NORMAL_CLASS, "test.py")
        assert metrics[0].start_line >= 1
        assert metrics[0].end_line >= metrics[0].start_line

    def test_syntax_error_returns_empty(self):
        metrics = analyse_class_metrics("class Broken(:\n", "test.py")
        assert metrics == []


class TestModuleMetrics:
    def test_normal_module_not_god(self):
        metrics = analyse_module_metrics("def simple(): pass\n", "test.py")
        assert not metrics.is_god_module

    def test_god_module_detected(self):
        metrics = analyse_module_metrics(_GOD_FUNCS, "test.py")
        assert metrics.is_god_module

    def test_private_funcs_not_counted(self):
        code = "\n".join(f"def _private_{i}(): pass" for i in range(50))
        metrics = analyse_module_metrics(code, "test.py")
        assert not metrics.is_god_module  # private functions ignored


class TestConcernGroups:
    def test_mixed_verbs_detected(self):
        methods = [
            "get_user", "get_order", "get_payment",
            "save_user", "save_order",
            "send_email", "send_notification",
        ]
        groups = _detect_concern_groups(methods)
        assert "get" in groups
        assert "save" in groups
        assert "send" in groups

    def test_single_verb_not_concern(self):
        # Only one method with "get" prefix — not a pattern
        methods = ["get_user", "save_order", "delete_file"]
        groups = _detect_concern_groups(methods)
        # None of these appear more than once
        assert len(groups) == 0

    def test_short_prefixes_excluded(self):
        # Very short prefixes (≤2 chars) like "is" should be excluded
        methods = ["is_valid", "is_ready"]
        groups = _detect_concern_groups(methods)
        # "is" is ≤2 chars, should be excluded
        assert "is" not in groups
