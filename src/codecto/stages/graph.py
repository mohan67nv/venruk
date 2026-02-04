"""
GraphStage — KnowledgeGraph construction, AST parsing, and finding injection.

Responsibility boundary (Phase B2)
------------------------------------
This stage is the SOLE OWNER of file-node identity in the KnowledgeGraph.
No other stage, module, or helper may create ``file:`` nodes outside of this
stage's finding-injection step.

PipelineContext fields owned:
  - graph
  - graph_stats

Input  : context with findings (canonical post-correlation list) and
         root_path set by upstream stages.
Output : context with a fully-built KnowledgeGraph in context.graph and
         diagnostic counters in context.graph_stats.

Steps (in order):

  1. Create a fresh KnowledgeGraph.

  2. Parse all Python source files under root_path using PythonGraphBuilder.
     Produces: FILE, CLASS, FUNCTION, API nodes and CALLS/CONTAINS edges.
     File node IDs from AST always use repo-relative POSIX paths.

  3. Inject each correlated finding as a graph node.
     For each finding:
       a. Determine node_type via rule_id discrimination (VULNERABILITY /
          SECRET / DEPENDENCY).  This replaces the former build_from_scan()
          second-pass that performed the same discrimination.
       b. Canonicalize the finding's file_path via
          GraphIdResolver.canonicalize_file_path() to a repo-relative POSIX
          path.  This ensures one logical file always produces one file node
          regardless of whether the scanner reported an absolute or relative
          path.
       c. Create (or reuse) the canonical file node.
       d. If the legacy file ID (pre-B2 format) differs from the canonical ID,
          record it in the node's ``aliases`` list so pre-B2 consumers that
          cached the old ID can still resolve it via GraphIdResolver.resolve().
       e. Add a CONTAINS edge from the canonical file node to the finding node.

  4. Record diagnostic counters in graph_stats.

What this stage does NOT do:
  - Tech-debt prediction      (future EnrichmentStage)
  - Ownership enrichment      (future EnrichmentStage)
  - Risk attribution          (future RiskStage)
  - Reachability / attack paths (future RiskStage)
  - Scoring                   (future ReportingStage)
  - AI validation             (future EnrichmentStage)

Node-ID contract (builders via GraphIdResolver):
  File nodes:       GraphIdResolver.format_file_id(canonical_rel_posix)
                    → "file:<canonical-rel-posix>"
  Finding nodes:    finding.id   (UUID set by the scanner; no prefix)
  Function nodes:   GraphIdResolver.format_func_id(path, name)
                    → "func:<rel-path>:<name>"
  Class nodes:      GraphIdResolver.format_class_id(path, name)
                    → "class:<rel-path>:<name>"
  API route nodes:  GraphIdResolver.format_func_id(path, name) (node_type=API)

Alias contract for file nodes (Phase B2):
  When a finding's file_path is absolute and differs from the canonical
  relative path, the legacy ID is stored in the file node's ``aliases``
  list.  GraphIdResolver.resolve(legacy_id) will find the canonical node
  via alias lookup.  Aliases are sorted for deterministic output.

Why build_from_scan() was removed from this stage (Phase B2):
  KnowledgeGraph.build_from_scan() creates file nodes using
  finding.location.file_path verbatim, which may be absolute.  When AST
  builder has already created a relative-path file node, this produces a
  second, duplicate file node for the same file.  Phase B2 inlines
  build_from_scan()'s rule_id discrimination directly into Step 3 and
  manages file nodes canonically, eliminating the duplication risk.
  KnowledgeGraph.build_from_scan() still exists and is used by standalone
  callers (e.g. cli/commands/graph.py) — this change only affects GraphStage.
"""

from __future__ import annotations

from pathlib import Path

from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.pipeline.context import PipelineContext
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


def _discriminate_node_type(rule_id: str) -> "NodeType":
    """
    Map a scanner rule_id to the appropriate NodeType.

    This is the same discriminator that ``KnowledgeGraph.build_from_scan()``
    applies, inlined here so ``GraphStage`` no longer depends on a second
    ``build_from_scan()`` pass.

    Priority:
      "SECRET" in rule_id → NodeType.SECRET
      "DEP"    in rule_id → NodeType.DEPENDENCY
      otherwise           → NodeType.VULNERABILITY
    """
    from codecto.intelligence.graph import NodeType

    if "SECRET" in rule_id:
        return NodeType.SECRET
    if "DEP" in rule_id:
        return NodeType.DEPENDENCY
    return NodeType.VULNERABILITY


class GraphStage:
    """
    Builds the KnowledgeGraph from correlated findings and source-code AST.

    GraphStage is the sole owner of file-node identity.  All ``file:`` nodes
    in the graph are created here with canonical, repo-relative POSIX IDs.
    Legacy absolute-path IDs are stored as ``aliases`` so pre-B2 consumers
    can still resolve them through ``GraphIdResolver``.
    """

    name = "graph"

    def run(self, context: PipelineContext) -> PipelineContext:
        from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
        from codecto.intelligence.ast_builder import PythonGraphBuilder

        logger.info("building_knowledge_graph")

        graph = KnowledgeGraph()

        # ── Step 1: AST pass — parse Python sources into graph ────────────────
        # P0.7: scope AST parsing to the manifest file list so that vendor/,
        # build/, dist/, .tox/, and generated Python files are excluded.
        # Prefer original_source_files (full pre-cache list) so that
        # reachability retains whole-project call graph during incremental scans
        # where manifest.source_files is narrowed to only changed files.
        # Falls back to manifest.source_files when original_source_files is empty.
        # When neither is populated (standalone / test callers), None is passed
        # and PythonGraphBuilder falls back to its legacy os.walk() behavior.
        raw_scope: list[str] = context.original_source_files or (
            context.manifest.source_files if context.manifest else []  # type: ignore[union-attr]
        )
        py_source_files: list[str] | None = (
            [f for f in raw_scope if f.endswith(".py")] if raw_scope else None
        )

        logger.info("parsing_source_ast")
        ast_builder = PythonGraphBuilder(graph, context.root_path)
        ast_builder.build(source_files=py_source_files)
        ast_nodes_after = graph.graph.number_of_nodes()

        # ── Step 2: Inject correlated findings as graph nodes ─────────────────
        findings_injected = 0
        aliases_added = 0

        for finding in context.findings:
            # 2a. Determine node type from rule_id (inlined from build_from_scan)
            node_type = _discriminate_node_type(finding.rule_id)

            graph.add_node(finding.id, node_type, {
                "title": finding.title,
                "severity": finding.severity.value,
                "rule_id": finding.rule_id,
            })

            # 2b. Canonicalize file path to repo-relative POSIX
            canonical_rel, legacy_str = GraphIdResolver.canonicalize_file_path(
                context.root_path,
                finding.location.file_path,
            )
            canonical_file_id = GraphIdResolver.format_file_id(canonical_rel)
            legacy_file_id = GraphIdResolver.format_file_id(legacy_str)

            # 2c. Create canonical file node (idempotent — AST may have already done it)
            if canonical_file_id not in graph.graph:
                graph.add_node(canonical_file_id, NodeType.FILE, {"path": canonical_rel})

            # 2d. Merge legacy alias when it differs from canonical
            if legacy_file_id != canonical_file_id:
                existing_aliases: list[str] = list(
                    graph.graph.nodes[canonical_file_id].get("aliases") or []
                )
                if legacy_file_id not in existing_aliases:
                    existing_aliases.append(legacy_file_id)
                    existing_aliases.sort()
                    graph.graph.nodes[canonical_file_id]["aliases"] = existing_aliases
                    aliases_added += 1

            # 2e. CONTAINS edge: canonical file → finding
            graph.add_edge(canonical_file_id, finding.id, EdgeType.CONTAINS)
            findings_injected += 1

        # ── Step 3: record stats, surface graph and call-site report ─────────
        context.graph = graph
        # Expose CallSiteReport for RiskStage (read-only downstream consumer).
        context.call_site_report = ast_builder.call_site_report
        context.graph_stats = {
            "nodes": graph.graph.number_of_nodes(),
            "edges": graph.graph.number_of_edges(),
            "ast_files_parsed": ast_nodes_after,
            "findings_injected": findings_injected,
            "aliases_added": aliases_added,
        }

        logger.info(
            "graph_stage_complete",
            nodes=context.graph_stats["nodes"],
            edges=context.graph_stats["edges"],
            findings_injected=findings_injected,
            aliases_added=aliases_added,
        )
        return context
