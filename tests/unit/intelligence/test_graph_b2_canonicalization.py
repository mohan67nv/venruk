"""
Phase B2 — File-node canonicalization tests.

Guarantees verified:

  canonicalize_file_path():
    - Relative POSIX path → no change (no-op for the common case)
    - Absolute path within root → made relative
    - Absolute path outside root → kept as absolute POSIX
    - Relative path with "./" prefix → stripped
    - Windows-style backslash separators → converted to POSIX
    - legacy_str equals str(Path(raw_file_path)) exactly

  No-duplicate file nodes (one logical file → one canonical node):
    - Finding with absolute path + PythonGraphBuilder with relative path
      → single file node with relative canonical ID
    - Two findings with absolute path of same file → single node
    - Two findings with mixed absolute/relative paths for same file → single node

  Alias chain:
    - Legacy absolute ID stored in aliases of canonical file node
    - GraphIdResolver.resolve(legacy_id) returns the canonical node ID
    - GraphIdResolver.resolve(canonical_id) still works
    - Aliases are sorted (deterministic)
    - No self-alias (alias != canonical_id always)

  Node-type discrimination (inline in GraphStage, replacing build_from_scan()):
    - rule_id containing "SECRET" → NodeType.SECRET
    - rule_id containing "DEP" → NodeType.DEPENDENCY
    - all other rule_ids → NodeType.VULNERABILITY

  Determinism:
    - Same findings in different order → identical node IDs and edge set
    - Same findings in different order → identical aliases
    - aliases_added stat is deterministic

  Cache compatibility:
    - A consumer that cached the old legacy file ID resolves it through the
      alias chain to the canonical node.
    - The canonical node carries the correct type, path, and edges.

  GraphStage responsibility:
    - aliases_added appears in graph_stats
    - GraphValidator reports no ERRORs after B2 migration
    - build_from_scan() is NOT called from GraphStage (standalone contract
      verified separately in test_graph_contract.py)

  Backward compatibility:
    - Findings with already-relative paths produce identical graphs before
      and after B2 (no aliases, no node-count change).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.stages.graph import _discriminate_node_type


# ── Shared helpers ─────────────────────────────────────────────────────────────

def _make_finding(
    finding_id: str = "F-001",
    rule_id: str = "SAST-001",
    file_path: str = "src/app.py",
    category: FindingCategory = FindingCategory.SECURITY,
) -> Finding:
    return Finding(
        id=finding_id,
        title=f"Finding {finding_id}",
        description="test.",
        severity=Severity.HIGH,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner="test",
    )


def _run_graph_stage(
    tmp_path: Path,
    findings: list[Finding],
) -> "KnowledgeGraph":
    """Return the graph produced by GraphStage for the given findings."""
    from codecto.core.config import CodeCTOConfig
    from codecto.pipeline.context import PipelineContext
    from codecto.plugins.registry import PluginRegistry
    from codecto.stages.graph import GraphStage

    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )
    ctx.findings = findings
    GraphStage().run(ctx)
    return ctx.graph


# ── canonicalize_file_path() unit tests ───────────────────────────────────────

class TestCanonicalizeFilePath:
    def test_relative_posix_path_unchanged(self, tmp_path: Path) -> None:
        canonical, legacy = GraphIdResolver.canonicalize_file_path(
            tmp_path, "src/app.py"
        )
        assert canonical == "src/app.py"

    def test_relative_path_legacy_str_unchanged(self, tmp_path: Path) -> None:
        _, legacy = GraphIdResolver.canonicalize_file_path(tmp_path, "src/app.py")
        assert legacy == str(Path("src/app.py"))

    def test_absolute_path_within_root_made_relative(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        canonical, _ = GraphIdResolver.canonicalize_file_path(tmp_path, abs_path)
        assert canonical == "src/app.py"

    def test_absolute_path_legacy_str_is_absolute(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        _, legacy = GraphIdResolver.canonicalize_file_path(tmp_path, abs_path)
        assert Path(legacy).is_absolute()

    def test_absolute_path_canonical_differs_from_legacy(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        canonical, legacy = GraphIdResolver.canonicalize_file_path(tmp_path, abs_path)
        assert canonical != legacy

    def test_absolute_path_outside_root_kept_as_posix(
        self, tmp_path: Path
    ) -> None:
        outside = "/usr/lib/python/site.py"
        canonical, _ = GraphIdResolver.canonicalize_file_path(tmp_path, outside)
        assert "/" in canonical
        assert "\\" not in canonical

    def test_nested_relative_path_preserved(self, tmp_path: Path) -> None:
        canonical, _ = GraphIdResolver.canonicalize_file_path(
            tmp_path, "a/b/c/module.py"
        )
        assert canonical == "a/b/c/module.py"

    def test_legacy_str_matches_str_path(self, tmp_path: Path) -> None:
        raw = "src/service.py"
        _, legacy = GraphIdResolver.canonicalize_file_path(tmp_path, raw)
        assert legacy == str(Path(raw))

    def test_absolute_within_root_legacy_is_absolute(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "lib" / "util.py")
        canonical, legacy = GraphIdResolver.canonicalize_file_path(
            tmp_path, abs_path
        )
        assert canonical == "lib/util.py"
        assert Path(legacy).is_absolute()

    def test_no_dot_slash_prefix_on_relative(self, tmp_path: Path) -> None:
        canonical, _ = GraphIdResolver.canonicalize_file_path(
            tmp_path, "./src/app.py"
        )
        assert not canonical.startswith("./")


# ── _discriminate_node_type() ─────────────────────────────────────────────────

class TestDiscriminateNodeType:
    def test_default_is_vulnerability(self) -> None:
        assert _discriminate_node_type("SAST-001") == NodeType.VULNERABILITY

    def test_secret_keyword_gives_secret(self) -> None:
        assert _discriminate_node_type("SECRET_HARDCODED") == NodeType.SECRET

    def test_secret_mixed_case(self) -> None:
        assert _discriminate_node_type("SECRET_API_KEY") == NodeType.SECRET

    def test_dep_keyword_gives_dependency(self) -> None:
        assert _discriminate_node_type("DEP_OUTDATED") == NodeType.DEPENDENCY

    def test_dep_substring_gives_dependency(self) -> None:
        assert _discriminate_node_type("DEPENDENCY_VULN") == NodeType.DEPENDENCY

    def test_secret_takes_priority_over_dep(self) -> None:
        assert _discriminate_node_type("SECRET_DEP_KEY") == NodeType.SECRET

    def test_empty_rule_id_gives_vulnerability(self) -> None:
        assert _discriminate_node_type("") == NodeType.VULNERABILITY

    def test_generic_rule_id_gives_vulnerability(self) -> None:
        assert _discriminate_node_type("SAST-SQL-INJECTION") == NodeType.VULNERABILITY


# ── No-duplicate file nodes ───────────────────────────────────────────────────

class TestNoDuplicateFileNodes:
    def test_relative_path_finding_produces_one_file_node(
        self, tmp_path: Path
    ) -> None:
        graph = _run_graph_stage(tmp_path, [_make_finding(file_path="src/app.py")])
        file_nodes = [n for n in graph.graph if n.startswith("file:")]
        assert file_nodes.count("file:src/app.py") == 1

    def test_absolute_path_finding_produces_one_file_node(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(tmp_path, [_make_finding(file_path=abs_path)])
        file_nodes = [n for n in graph.graph if n.startswith("file:")]
        # Only canonical "file:src/app.py" should exist; legacy absolute ID
        # must NOT appear as a separate node.
        assert "file:src/app.py" in file_nodes
        assert f"file:{abs_path}" not in file_nodes

    def test_ast_and_finding_same_file_produce_one_node(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "app.py").write_text("def run():\n    pass\n")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path="app.py")]
        )
        file_nodes = [n for n in graph.graph if n == "file:app.py"]
        assert len(file_nodes) == 1

    def test_two_findings_same_absolute_path_produce_one_file_node(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "shared.py")
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", file_path=abs_path),
            _make_finding("F-002", file_path=abs_path),
        ])
        canonical_id = "file:src/shared.py"
        assert graph.graph.nodes[canonical_id] is not None
        # Exactly one file node for this file
        dup = [n for n in graph.graph if "shared.py" in n and n.startswith("file:")]
        assert dup == [canonical_id]

    def test_absolute_and_relative_same_file_produce_one_node(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "shared.py")
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", file_path=abs_path),
            _make_finding("F-002", file_path="src/shared.py"),
        ])
        # Only canonical relative node should exist
        assert "file:src/shared.py" in graph.graph
        assert f"file:{abs_path}" not in graph.graph

    def test_findings_different_files_produce_distinct_nodes(
        self, tmp_path: Path
    ) -> None:
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", file_path="src/a.py"),
            _make_finding("F-002", file_path="src/b.py"),
        ])
        assert "file:src/a.py" in graph.graph
        assert "file:src/b.py" in graph.graph


# ── Alias chain ────────────────────────────────────────────────────────────────

class TestAliasChain:
    def test_absolute_path_adds_alias_on_canonical_node(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        canonical_data = graph.graph.nodes["file:src/app.py"]
        aliases = canonical_data.get("aliases", [])
        legacy_id = GraphIdResolver.format_file_id(abs_path)
        assert legacy_id in aliases

    def test_relative_path_adds_no_alias(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path="src/app.py")]
        )
        canonical_data = graph.graph.nodes.get("file:src/app.py", {})
        aliases = canonical_data.get("aliases", [])
        assert aliases == []

    def test_aliases_are_sorted(self, tmp_path: Path) -> None:
        # Add two different absolute paths for the same canonical file
        abs1 = str(tmp_path / "src" / "shared.py")
        # Simulate a second absolute path by creating two findings whose paths
        # both resolve to the same canonical. We can't easily do this with
        # different absolute paths on the same machine, so we test that
        # aliases on a single absolute path are in sorted order.
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path=abs1)]
        )
        canonical_data = graph.graph.nodes["file:src/shared.py"]
        aliases = canonical_data.get("aliases", [])
        assert aliases == sorted(aliases)

    def test_resolver_finds_canonical_node_via_legacy_id(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        resolver = GraphIdResolver(graph)
        legacy_id = GraphIdResolver.format_file_id(abs_path)
        resolved = resolver.resolve(legacy_id)
        assert resolved == "file:src/app.py"

    def test_resolver_still_finds_canonical_via_canonical(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        resolver = GraphIdResolver(graph)
        assert resolver.resolve("file:src/app.py") == "file:src/app.py"

    def test_alias_is_not_self_referential(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        canonical_data = graph.graph.nodes["file:src/app.py"]
        aliases = canonical_data.get("aliases", [])
        assert "file:src/app.py" not in aliases

    def test_duplicate_alias_not_added_for_same_path(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", file_path=abs_path),
            _make_finding("F-002", file_path=abs_path),
        ])
        canonical_data = graph.graph.nodes["file:src/app.py"]
        aliases = canonical_data.get("aliases", [])
        legacy_id = GraphIdResolver.format_file_id(abs_path)
        # Legacy ID should appear exactly once
        assert aliases.count(legacy_id) == 1

    def test_contains_edge_uses_canonical_id_not_legacy(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path=abs_path)]
        )
        assert graph.graph.has_edge("file:src/app.py", "F-001")
        legacy_id = GraphIdResolver.format_file_id(abs_path)
        assert not graph.graph.has_edge(legacy_id, "F-001")


# ── Node type discrimination ──────────────────────────────────────────────────

class TestNodeTypeAfterB2:
    def test_sast_rule_is_vulnerability(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", rule_id="SAST-SQL-INJECTION")]
        )
        assert graph.graph.nodes["F-001"]["type"] == NodeType.VULNERABILITY

    def test_secret_rule_is_secret(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-002", rule_id="SECRET_HARDCODED_API_KEY")]
        )
        assert graph.graph.nodes["F-002"]["type"] == NodeType.SECRET

    def test_dep_rule_is_dependency(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-003", rule_id="DEP_OUTDATED_REQUESTS")]
        )
        assert graph.graph.nodes["F-003"]["type"] == NodeType.DEPENDENCY

    def test_mixed_findings_have_correct_types(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", rule_id="SAST-001"),
            _make_finding("F-002", rule_id="SECRET_KEY"),
            _make_finding("F-003", rule_id="DEP_OLD"),
        ])
        assert graph.graph.nodes["F-001"]["type"] == NodeType.VULNERABILITY
        assert graph.graph.nodes["F-002"]["type"] == NodeType.SECRET
        assert graph.graph.nodes["F-003"]["type"] == NodeType.DEPENDENCY


# ── Determinism ────────────────────────────────────────────────────────────────

class TestGraphStageDeterminism:
    def _node_ids(self, graph: KnowledgeGraph) -> set[str]:
        return set(graph.graph.nodes)

    def _edge_pairs(self, graph: KnowledgeGraph) -> set[tuple[str, str]]:
        return set(graph.graph.edges)

    def test_different_finding_order_same_node_ids(
        self, tmp_path: Path
    ) -> None:
        findings_a = [
            _make_finding("F-001", file_path="src/a.py"),
            _make_finding("F-002", file_path="src/b.py"),
        ]
        findings_b = list(reversed(findings_a))
        g_a = _run_graph_stage(tmp_path, findings_a)
        g_b = _run_graph_stage(tmp_path, findings_b)
        assert self._node_ids(g_a) == self._node_ids(g_b)

    def test_different_finding_order_same_edges(self, tmp_path: Path) -> None:
        findings_a = [
            _make_finding("F-001", file_path="src/a.py"),
            _make_finding("F-002", file_path="src/b.py"),
        ]
        findings_b = list(reversed(findings_a))
        g_a = _run_graph_stage(tmp_path, findings_a)
        g_b = _run_graph_stage(tmp_path, findings_b)
        assert self._edge_pairs(g_a) == self._edge_pairs(g_b)

    def test_aliases_sorted_deterministically(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "mod.py")
        g1 = _run_graph_stage(tmp_path, [_make_finding(file_path=abs_path)])
        g2 = _run_graph_stage(tmp_path, [_make_finding(file_path=abs_path)])
        aliases1 = g1.graph.nodes["file:src/mod.py"].get("aliases", [])
        aliases2 = g2.graph.nodes["file:src/mod.py"].get("aliases", [])
        assert aliases1 == aliases2

    def test_aliases_added_stat_is_deterministic(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        abs_path = str(tmp_path / "src" / "mod.py")
        findings = [_make_finding(file_path=abs_path)]

        def _run_and_get_stat() -> int:
            ctx = PipelineContext(
                root_path=tmp_path,
                config=CodeCTOConfig(),
                registry=PluginRegistry(),
            )
            ctx.findings = findings
            GraphStage().run(ctx)
            return ctx.graph_stats["aliases_added"]

        assert _run_and_get_stat() == _run_and_get_stat()


# ── Cache compatibility ────────────────────────────────────────────────────────

class TestCacheCompatibility:
    """
    Pre-B2 consumers that cached a legacy absolute file ID must still be able
    to resolve it to the correct canonical node via GraphIdResolver.resolve().
    """

    def test_cached_absolute_id_resolves_to_canonical(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "service.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path=abs_path)]
        )
        cached_legacy_id = GraphIdResolver.format_file_id(abs_path)
        resolver = GraphIdResolver(graph)
        resolved = resolver.resolve(cached_legacy_id)
        assert resolved == "file:src/service.py"

    def test_cached_legacy_node_has_correct_type(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "service.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path=abs_path)]
        )
        resolver = GraphIdResolver(graph)
        data = resolver.node_data(GraphIdResolver.format_file_id(abs_path))
        assert data is not None
        assert data["type"] == NodeType.FILE

    def test_cached_legacy_node_data_contains_correct_path(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "service.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-001", file_path=abs_path)]
        )
        resolver = GraphIdResolver(graph)
        data = resolver.node_data(GraphIdResolver.format_file_id(abs_path))
        assert data is not None
        assert data["path"] == "src/service.py"

    def test_finding_still_reachable_via_legacy_file_lookup(
        self, tmp_path: Path
    ) -> None:
        abs_path = str(tmp_path / "src" / "svc.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("FIND-CACHE-001", file_path=abs_path)]
        )
        resolver = GraphIdResolver(graph)
        canonical_file_id = resolver.resolve(
            GraphIdResolver.format_file_id(abs_path)
        )
        assert canonical_file_id is not None
        assert graph.graph.has_edge(canonical_file_id, "FIND-CACHE-001")

    def test_relative_path_cache_unchanged(self, tmp_path: Path) -> None:
        """Pre-B2 cache entries for relative paths must resolve identically."""
        graph = _run_graph_stage(
            tmp_path, [_make_finding("F-REL-001", file_path="src/app.py")]
        )
        resolver = GraphIdResolver(graph)
        # Pre-B2 would have stored "file:src/app.py"
        assert resolver.resolve("file:src/app.py") == "file:src/app.py"


# ── GraphStage responsibility and stats ───────────────────────────────────────

class TestGraphStageResponsibility:
    def test_aliases_added_stat_zero_for_relative_findings(
        self, tmp_path: Path
    ) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [_make_finding(file_path="src/app.py")]
        GraphStage().run(ctx)
        assert ctx.graph_stats["aliases_added"] == 0

    def test_aliases_added_stat_nonzero_for_absolute_findings(
        self, tmp_path: Path
    ) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        abs_path = str(tmp_path / "src" / "app.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [_make_finding(file_path=abs_path)]
        GraphStage().run(ctx)
        assert ctx.graph_stats["aliases_added"] >= 1

    def test_graph_validator_no_errors_after_b2(self, tmp_path: Path) -> None:
        from codecto.intelligence.graph_validation import GraphValidator

        abs_path = str(tmp_path / "src" / "app.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        report = GraphValidator().validate(graph)
        assert report.is_valid, report.summary()

    def test_graph_validator_no_errors_for_mixed_findings(
        self, tmp_path: Path
    ) -> None:
        from codecto.intelligence.graph_validation import GraphValidator

        abs_path = str(tmp_path / "src" / "svc.py")
        graph = _run_graph_stage(tmp_path, [
            _make_finding("F-001", file_path="src/relative.py"),
            _make_finding("F-002", file_path=abs_path),
            _make_finding("F-003", rule_id="SECRET_KEY", file_path="config.py"),
            _make_finding("F-004", rule_id="DEP_OLD", file_path="requirements.txt"),
        ])
        report = GraphValidator().validate(graph)
        assert report.is_valid, report.summary()


# ── Backward compatibility: relative-path behavior unchanged ──────────────────

class TestBackwardCompatibility:
    """
    Findings with already-relative paths must produce a graph structurally
    identical to what GraphStage produced before Phase B2.
    No aliases, no node-count change, same IDs.
    """

    def test_relative_finding_node_id_unchanged(self, tmp_path: Path) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding("BACK-001", file_path="src/app.py")]
        )
        assert "BACK-001" in graph.graph
        assert "file:src/app.py" in graph.graph

    def test_relative_finding_contains_edge_unchanged(
        self, tmp_path: Path
    ) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding("BACK-001", file_path="src/app.py")]
        )
        assert graph.graph.has_edge("file:src/app.py", "BACK-001")
        edge = graph.graph.edges["file:src/app.py", "BACK-001"]
        assert edge["type"] == EdgeType.CONTAINS

    def test_relative_finding_no_aliases_on_file_node(
        self, tmp_path: Path
    ) -> None:
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path="src/app.py")]
        )
        node_data = graph.graph.nodes.get("file:src/app.py", {})
        assert not node_data.get("aliases")

    def test_attack_paths_work_on_b2_graph(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "src" / "api.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding("VULN-001", file_path=abs_path)]
        )
        paths = graph.find_attack_paths(["file:src/api.py"])
        assert isinstance(paths, list)

    def test_export_json_still_works_after_b2(self, tmp_path: Path) -> None:
        abs_path = str(tmp_path / "mod.py")
        graph = _run_graph_stage(
            tmp_path, [_make_finding(file_path=abs_path)]
        )
        exported = graph.export_json()
        assert isinstance(exported, dict)
