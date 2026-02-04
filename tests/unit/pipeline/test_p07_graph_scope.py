"""
P0.7 — Graph Scope Correction characterization tests.

TDD: written BEFORE the implementation.
Every test in groups 1-7 must be RED against the un-constrained build().
Group 8 (standalone fallback) must be GREEN before AND after.

Groups
------
1.  Out-of-scope files do not enter the graph via GraphStage          —  5 tests
2.  Only manifest/original_source_files are AST-parsed               —  4 tests
3.  EntrypointDetector cannot see excluded vendor API nodes           —  2 tests
4.  ReachabilityAnalyzer cannot traverse excluded vendor callables    —  2 tests
5.  source_files param filtering is correct in PythonGraphBuilder     —  4 tests
6.  GraphStage prefers original_source_files over manifest.source_files—  2 tests
7.  Python-only filter: non-Python files in manifest are skipped      —  2 tests
8.  Standalone build() still uses os.walk() when source_files omitted —  3 tests

Total: 24 tests
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.graph import KnowledgeGraph, NodeType
from codecto.pipeline.context import PipelineContext
from codecto.plugins.registry import PluginRegistry
from codecto.stages.graph import GraphStage


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F-001",
    file_path: str = "src/app.py",
    line: int = 1,
) -> Finding:
    return Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )


def _make_ctx(
    tmp_path: Path,
    source_files: list[str] | None = None,
    original_source_files: list[str] | None = None,
    findings: list[Finding] | None = None,
) -> PipelineContext:
    """Return a PipelineContext ready for GraphStage, with manifest populated."""
    from codecto.core.models import ProjectManifest
    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )
    manifest = ProjectManifest(root_path=str(tmp_path))
    manifest.source_files = source_files or []
    ctx.manifest = manifest
    ctx.original_source_files = original_source_files or []
    ctx.findings = findings or []
    return ctx


def _py_file(tmp_path: Path, rel: str, content: str = "def fn(): pass\n") -> str:
    """Write a Python file at tmp_path/rel and return its relative POSIX path."""
    full = tmp_path / rel
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content)
    return rel


def _api_py(content: str = "") -> str:
    return (
        "from flask import Flask\n"
        "app = Flask(__name__)\n"
        "@app.route('/secret')\n"
        "def secret_route():\n"
        "    pass\n"
    ) + content


# ══════════════════════════════════════════════════════════════════════════════
# 1. Out-of-scope files do not enter the graph via GraphStage
# ══════════════════════════════════════════════════════════════════════════════

class TestOutOfScopeFilesExcluded:
    """
    Files that exist on disk but are NOT in manifest.source_files must not
    produce FILE, FUNCTION, CLASS, or API nodes in the graph after GraphStage.
    """

    def test_vendor_file_not_in_manifest_produces_no_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "vendor/lib/helper.py", "def vendor_func(): pass\n")
        _py_file(tmp_path, "src/app.py", "def project_func(): pass\n")
        # manifest only contains the project file, not the vendor file
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert "func:vendor/lib/helper.py:vendor_func" not in node_ids, (
            "vendor_func from vendor/lib/helper.py leaked into the graph. "
            "GraphStage must respect manifest.source_files."
        )

    def test_tox_lib_file_not_in_manifest_produces_no_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, ".tox/py310/lib/tox_helper.py", "def tox_func(): pass\n")
        _py_file(tmp_path, "src/app.py", "def project_func(): pass\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("tox_func" in n for n in node_ids), (
            "tox_func from .tox leaked into the graph."
        )

    def test_build_dir_file_not_in_manifest_produces_no_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "build/lib/built.py", "def build_func(): pass\n")
        _py_file(tmp_path, "src/app.py", "x = 1\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("build_func" in n for n in node_ids), (
            "build_func from build/ leaked into the graph."
        )

    def test_dist_dir_file_not_in_manifest_produces_no_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "dist/pkg/dist_module.py", "def dist_func(): pass\n")
        _py_file(tmp_path, "src/app.py", "x = 1\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("dist_func" in n for n in node_ids), (
            "dist_func from dist/ leaked into the graph."
        )

    def test_generated_file_not_in_manifest_produces_no_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(
            tmp_path,
            "generated/protobuf_pb2.py",
            "def generated_func(): pass\n",
        )
        _py_file(tmp_path, "src/app.py", "x = 1\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("generated_func" in n for n in node_ids), (
            "generated_func from generated/ leaked into the graph."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 2. Only manifest/original_source_files are AST-parsed
# ══════════════════════════════════════════════════════════════════════════════

class TestOnlyManifestFilesAreParsed:
    """
    Project source files listed in the manifest ARE parsed.
    Files not listed are NOT parsed, even if they exist on disk.
    """

    def test_manifest_file_produces_function_node(self, tmp_path: Path) -> None:
        _py_file(tmp_path, "src/app.py", "def project_func(): pass\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)
        assert "func:src/app.py:project_func" in ctx.graph.graph

    def test_manifest_file_produces_file_node(self, tmp_path: Path) -> None:
        _py_file(tmp_path, "src/app.py", "x = 1\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)
        assert "file:src/app.py" in ctx.graph.graph

    def test_unlisted_sibling_file_does_not_produce_nodes(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "src/app.py", "def project_func(): pass\n")
        _py_file(tmp_path, "src/unlisted.py", "def unlisted_func(): pass\n")
        # Only app.py is in the manifest
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert "func:src/app.py:project_func" in node_ids
        assert "func:src/unlisted.py:unlisted_func" not in node_ids, (
            "unlisted.py is on disk but NOT in manifest — it must not be parsed."
        )

    def test_graph_node_count_bounded_by_manifest(self, tmp_path: Path) -> None:
        """With only 1 manifest file, AST nodes must be ≤ nodes from that file alone."""
        _py_file(tmp_path, "src/only.py", "def only_func(): pass\n")
        # Write many extra files NOT in manifest
        for i in range(5):
            _py_file(tmp_path, f"extra/module_{i}.py", f"def extra_{i}(): pass\n")
        ctx = _make_ctx(tmp_path, source_files=["src/only.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("extra_" in n for n in node_ids), (
            "Extra files not in manifest must not produce graph nodes."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 3. EntrypointDetector cannot see excluded vendor API nodes
# ══════════════════════════════════════════════════════════════════════════════

class TestEntrypointDetectorScope:
    """
    After P0.7, API nodes from out-of-manifest vendor files must not appear
    in EntrypointDetector output.
    """

    def test_vendor_api_node_not_detected_as_entrypoint(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.entrypoints import EntrypointDetector

        # Vendor file with API decorator — NOT in manifest
        _py_file(tmp_path, "vendor/flask_app.py", _api_py())
        # Project file — in manifest
        _py_file(tmp_path, "src/real_api.py", _api_py())
        ctx = _make_ctx(
            tmp_path,
            source_files=["src/real_api.py"],
            findings=[],
        )
        GraphStage().run(ctx)
        entrypoints = EntrypointDetector().detect(ctx.graph)

        ep_node_ids = {ep.node_id for ep in entrypoints}
        vendor_ep_ids = {n for n in ep_node_ids if "vendor" in n}
        assert not vendor_ep_ids, (
            f"Vendor API nodes became entrypoints: {vendor_ep_ids}. "
            "They must be excluded from the graph."
        )

    def test_only_manifest_api_nodes_are_entrypoints(self, tmp_path: Path) -> None:
        from codecto.intelligence.entrypoints import EntrypointDetector

        _py_file(tmp_path, "src/real_api.py", _api_py())
        _py_file(tmp_path, "vendor/flask_app.py", _api_py())
        ctx = _make_ctx(tmp_path, source_files=["src/real_api.py"])
        GraphStage().run(ctx)
        entrypoints = EntrypointDetector().detect(ctx.graph)

        # The real_api.py route must be detected
        assert len(entrypoints) >= 1
        # All detected entrypoints must be from in-manifest files
        for ep in entrypoints:
            assert "vendor" not in ep.node_id, (
                f"Entrypoint {ep.node_id} is from a vendor file."
            )


# ══════════════════════════════════════════════════════════════════════════════
# 4. ReachabilityAnalyzer cannot traverse excluded vendor callables
# ══════════════════════════════════════════════════════════════════════════════

class TestReachabilityAnalyzerScope:
    """
    After P0.7, the ReachabilityAnalyzer's call graph index must not contain
    callable nodes from out-of-manifest vendor files.
    """

    def test_vendor_callable_not_in_call_graph_index(self, tmp_path: Path) -> None:
        _py_file(tmp_path, "vendor/util.py", "def vendor_helper(): pass\n")
        _py_file(tmp_path, "src/app.py", "def project_func(): pass\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        node_ids = set(ctx.graph.graph.nodes())
        assert not any("vendor_helper" in n for n in node_ids), (
            "vendor_helper is in the graph and would be indexed by ReachabilityAnalyzer."
        )

    def test_canonical_index_does_not_contain_vendor_aliases(
        self, tmp_path: Path
    ) -> None:
        """
        After P0.7, no canonical alias from a vendor file path should exist
        in the graph's node aliases.
        """
        _py_file(tmp_path, "vendor/service.py", "def vendor_svc(): pass\n")
        _py_file(tmp_path, "src/app.py", "def real_func(): pass\n")
        ctx = _make_ctx(tmp_path, source_files=["src/app.py"])
        GraphStage().run(ctx)

        for node_id, data in ctx.graph.graph.nodes(data=True):
            for alias in data.get("aliases", []):
                assert "vendor" not in alias, (
                    f"Node {node_id} has a vendor alias {alias!r}. "
                    "Vendor callables must not be in the graph."
                )


# ══════════════════════════════════════════════════════════════════════════════
# 5. source_files param filtering in PythonGraphBuilder
# ══════════════════════════════════════════════════════════════════════════════

class TestPythonGraphBuilderSourceFilesParam:
    """
    Unit tests directly on PythonGraphBuilder.build(source_files=...) API.
    """

    def test_build_with_source_files_parses_only_those_files(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        _py_file(tmp_path, "included.py", "def included_func(): pass\n")
        _py_file(tmp_path, "excluded.py", "def excluded_func(): pass\n")

        kg = KnowledgeGraph()
        PythonGraphBuilder(kg, tmp_path).build(source_files=["included.py"])

        assert "func:included.py:included_func" in kg.graph
        assert "func:excluded.py:excluded_func" not in kg.graph, (
            "excluded.py is on disk but not in source_files — must be skipped."
        )

    def test_build_with_empty_source_files_parses_nothing(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        _py_file(tmp_path, "module.py", "def fn(): pass\n")
        kg = KnowledgeGraph()
        PythonGraphBuilder(kg, tmp_path).build(source_files=[])

        func_nodes = [n for n, d in kg.graph.nodes(data=True) if d.get("type") == NodeType.FUNCTION]
        assert func_nodes == [], (
            "Empty source_files list must produce zero function nodes."
        )

    def test_build_with_source_files_nonexistent_file_does_not_raise(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        kg = KnowledgeGraph()
        # Should not raise even if a file in source_files doesn't exist on disk
        PythonGraphBuilder(kg, tmp_path).build(
            source_files=["does_not_exist.py"]
        )

    def test_build_with_source_files_filters_non_python_entries(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        _py_file(tmp_path, "app.py", "def fn(): pass\n")
        (tmp_path / "README.md").write_text("# hello\n")
        kg = KnowledgeGraph()
        # Non-.py entries must be silently skipped
        PythonGraphBuilder(kg, tmp_path).build(
            source_files=["app.py", "README.md"]
        )
        assert "func:app.py:fn" in kg.graph


# ══════════════════════════════════════════════════════════════════════════════
# 6. GraphStage prefers original_source_files over manifest.source_files
# ══════════════════════════════════════════════════════════════════════════════

class TestGraphStageScopePreference:
    """
    When context.original_source_files is non-empty, GraphStage must use it
    (pre-cache-pruned full list) rather than context.manifest.source_files
    (which may be narrowed to only changed files during incremental scans).
    """

    def test_original_source_files_takes_precedence_when_non_empty(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "src/full.py", "def full_func(): pass\n")
        _py_file(tmp_path, "src/changed.py", "def changed_func(): pass\n")

        # manifest.source_files is narrowed to only the changed file (incremental)
        # original_source_files has the full set
        ctx = _make_ctx(
            tmp_path,
            source_files=["src/changed.py"],           # manifest (narrowed)
            original_source_files=["src/full.py", "src/changed.py"],  # full scope
        )
        GraphStage().run(ctx)

        # full.py must appear because original_source_files includes it
        assert "func:src/full.py:full_func" in ctx.graph.graph, (
            "full.py was in original_source_files but not parsed. "
            "GraphStage should prefer original_source_files."
        )

    def test_manifest_source_files_used_when_original_is_empty(
        self, tmp_path: Path
    ) -> None:
        _py_file(tmp_path, "src/manifest_only.py", "def manifest_func(): pass\n")
        _py_file(tmp_path, "vendor/extra.py", "def vendor_func(): pass\n")

        # No original_source_files — GraphStage falls back to manifest.source_files
        ctx = _make_ctx(
            tmp_path,
            source_files=["src/manifest_only.py"],
            original_source_files=[],       # empty → fall back to manifest
        )
        GraphStage().run(ctx)

        assert "func:src/manifest_only.py:manifest_func" in ctx.graph.graph
        assert not any("vendor_func" in n for n in ctx.graph.graph.nodes()), (
            "vendor_func must not appear — original_source_files is empty, "
            "so manifest.source_files is used, which doesn't include vendor/extra.py."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 7. Python-only filter: non-Python entries in source_files are skipped
# ══════════════════════════════════════════════════════════════════════════════

class TestPythonOnlyFilter:
    """
    manifest.source_files may contain non-Python files (JS, YAML, etc.).
    GraphStage must pass only .py entries to PythonGraphBuilder.
    """

    def test_non_python_manifest_files_do_not_raise(self, tmp_path: Path) -> None:
        (tmp_path / "config.yaml").write_text("key: value\n")
        _py_file(tmp_path, "app.py", "def fn(): pass\n")
        ctx = _make_ctx(
            tmp_path,
            source_files=["app.py", "config.yaml"],
        )
        # Must not raise even when YAML is in source_files
        GraphStage().run(ctx)
        assert "func:app.py:fn" in ctx.graph.graph

    def test_non_python_files_do_not_produce_graph_nodes(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "routes.js").write_text("function route() {}\n")
        _py_file(tmp_path, "server.py", "def serve(): pass\n")
        ctx = _make_ctx(
            tmp_path,
            source_files=["server.py", "routes.js"],
        )
        GraphStage().run(ctx)
        # routes.js must not produce any node (only Python is parsed)
        assert not any("routes.js" in n for n in ctx.graph.graph.nodes())


# ══════════════════════════════════════════════════════════════════════════════
# 8. Standalone build() fallback — must be GREEN before AND after P0.7
# ══════════════════════════════════════════════════════════════════════════════

class TestStandaloneBuildFallback:
    """
    PythonGraphBuilder.build() with no source_files argument must continue
    to use os.walk() — backward compatibility for the 40+ existing tests
    and standalone CLI callers.
    """

    def test_build_without_source_files_uses_os_walk(self, tmp_path: Path) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        _py_file(tmp_path, "mod.py", "def walkfunc(): pass\n")
        kg = KnowledgeGraph()
        PythonGraphBuilder(kg, tmp_path).build()  # no source_files arg

        assert "func:mod.py:walkfunc" in kg.graph, (
            "build() without source_files must still walk the directory."
        )

    def test_build_with_none_source_files_uses_os_walk(self, tmp_path: Path) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        _py_file(tmp_path, "mod.py", "def walkfunc2(): pass\n")
        kg = KnowledgeGraph()
        PythonGraphBuilder(kg, tmp_path).build(source_files=None)  # explicit None

        assert "func:mod.py:walkfunc2" in kg.graph

    def test_build_signature_accepts_source_files_keyword(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        kg = KnowledgeGraph()
        # Must not raise — confirms new parameter exists
        PythonGraphBuilder(kg, tmp_path).build(source_files=[])
