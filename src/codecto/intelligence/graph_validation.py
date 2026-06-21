"""
GraphValidator — reports schema violations without failing scans.

Phase A  — required/optional property checks, schema version, isolated nodes.
Phase C2.6 — callable identity metadata checks (INFO level) for FUNCTION/API nodes.

Purpose
-------
``GraphValidator`` inspects a ``KnowledgeGraph`` and produces a
``GraphValidationReport`` describing any schema violations.

Phase A scope
-------------
- Advisory only: no exception is raised, no scan is aborted.
- Checks are run after ``GraphStage`` completes (or on-demand).
- Results are available via ``context.graph_stats["validation"]`` if the
  stage opts in, or via direct ``GraphValidator().validate(graph)`` calls.
- Reports are structured (not raw strings) so consumers can filter by
  severity, category, or node.

Issue severities
----------------
  ERROR   — A required property is missing.  The graph is technically
            malformed; downstream consumers may fail or produce wrong output.
            Example: node missing the ``type`` property.

  WARNING — The graph is usable, but something is suspicious.
            Example: an edge whose source or target is not in the node set
            (dangling edge — should not occur with networkx but can happen
            if the graph is mutated externally).

  INFO    — An optional property is missing, or a structural observation
            is worth noting.
            Example: node missing ``source`` or ``confidence`` metadata;
            isolated nodes with no edges;
            FUNCTION/API node missing Phase C2.6 callable identity fields.

Future checks (deferred to Phase B+)
--------------------------------------
- Invalid edge semantics (e.g. CALLS between FILE and VULNERABILITY).
- Function/class ID collisions.
- Canonical ID missing alongside legacy alias.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from codecto.intelligence.graph_schema import (
    CALLABLE_COLLISION_KEY,
    CALLABLE_ID_PREFIX,
    CALLABLE_METADATA_PROPERTIES,
    OPTIONAL_EDGE_PROPERTIES,
    OPTIONAL_NODE_PROPERTIES,
    REQUIRED_EDGE_PROPERTIES,
    REQUIRED_NODE_PROPERTIES,
)

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph, NodeType


# ── Issue data model ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ValidationIssue:
    """
    A single schema violation found during graph validation.

    Attributes:
        severity:   "ERROR", "WARNING", or "INFO".
        category:   Machine-readable category key.
        message:    Human-readable description.
        node_id:    Relevant node ID, or ``None`` for graph-level issues.
        edge:       Relevant ``(source_id, target_id)`` pair, or ``None``.
    """

    severity: str
    category: str
    message: str
    node_id: str | None = None
    edge: tuple[str, str] | None = None


# ── Report ────────────────────────────────────────────────────────────────────

@dataclass
class GraphValidationReport:
    """
    Aggregated result of a graph validation run.

    Attributes:
        issues:  All issues found, in order of discovery.
    """

    issues: list[ValidationIssue] = field(default_factory=list)

    # ── Filtered views ────────────────────────────────────────────────────────

    @property
    def errors(self) -> list[ValidationIssue]:
        """Issues with severity "ERROR"."""
        return [i for i in self.issues if i.severity == "ERROR"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        """Issues with severity "WARNING"."""
        return [i for i in self.issues if i.severity == "WARNING"]

    @property
    def infos(self) -> list[ValidationIssue]:
        """Issues with severity "INFO"."""
        return [i for i in self.issues if i.severity == "INFO"]

    @property
    def by_node(self) -> dict[str, list[ValidationIssue]]:
        """Group issues by node ID (excludes graph-level issues where node_id is None)."""
        result: dict[str, list[ValidationIssue]] = {}
        for issue in self.issues:
            if issue.node_id is not None:
                result.setdefault(issue.node_id, []).append(issue)
        return result

    # ── Predicates ────────────────────────────────────────────────────────────

    @property
    def is_valid(self) -> bool:
        """``True`` when there are zero ERRORs (warnings and infos are allowed)."""
        return not self.errors

    @property
    def has_warnings(self) -> bool:
        """``True`` when there is at least one WARNING."""
        return bool(self.warnings)

    # ── Diagnostics ───────────────────────────────────────────────────────────

    def summary(self) -> str:
        """
        One-line summary string suitable for logging.

        Example: ``"valid=True  errors=0  warnings=2  infos=14  total=16"``
        """
        return (
            f"valid={self.is_valid}  "
            f"errors={len(self.errors)}  "
            f"warnings={len(self.warnings)}  "
            f"infos={len(self.infos)}  "
            f"total={len(self.issues)}"
        )

    def counts_by_category(self) -> dict[str, int]:
        """Return a mapping of category → issue count."""
        result: dict[str, int] = {}
        for issue in self.issues:
            result[issue.category] = result.get(issue.category, 0) + 1
        return result


# ── Validator ─────────────────────────────────────────────────────────────────

class GraphValidator:
    """
    Validates a KnowledgeGraph against the Phase A schema contracts.

    Usage::

        report = GraphValidator().validate(my_graph)
        if not report.is_valid:
            logger.warning("graph_invalid", summary=report.summary())
        for issue in report.errors:
            logger.error("graph_schema_error", **vars(issue))

    This class is stateless; a single instance can validate multiple graphs.
    """

    def validate(self, graph: "KnowledgeGraph") -> GraphValidationReport:
        """
        Run all schema checks against ``graph``.

        Checks:
          - Phase A: required/optional node and edge properties, isolated nodes,
            schema version.
          - Phase C2.6: callable identity metadata on FUNCTION and API nodes.

        Returns:
            A ``GraphValidationReport`` containing all discovered issues.
            Never raises; validation errors are reported, not thrown.
        """
        report = GraphValidationReport()

        self._check_nodes(graph, report)
        self._check_edges(graph, report)
        self._check_isolated_nodes(graph, report)
        self._check_schema_version(graph, report)
        self._check_callable_metadata(graph, report)
        self._check_callable_collisions(graph, report)
        self._check_canonical_alias_uniqueness(graph, report)
        return report

    # ── Node checks ───────────────────────────────────────────────────────────

    def _check_nodes(
        self, graph: "KnowledgeGraph", report: GraphValidationReport
    ) -> None:
        for node_id, data in graph.graph.nodes(data=True):
            self._check_required_node_properties(node_id, data, report)
            self._check_optional_node_properties(node_id, data, report)

    def _check_required_node_properties(
        self,
        node_id: str,
        data: dict,
        report: GraphValidationReport,
    ) -> None:
        for prop in REQUIRED_NODE_PROPERTIES:
            if prop not in data:
                report.issues.append(ValidationIssue(
                    severity="ERROR",
                    category="missing_required_node_property",
                    message=f"Node missing required property '{prop}'.",
                    node_id=node_id,
                ))

    def _check_optional_node_properties(
        self,
        node_id: str,
        data: dict,
        report: GraphValidationReport,
    ) -> None:
        # Report INFO for missing optional properties (not schema errors).
        # "aliases" and "schema_version" are intentionally excluded from INFO
        # reports — they are purely migration aids and most existing nodes
        # won't have them.
        for prop in ("source", "confidence", "label"):
            if prop not in data:
                report.issues.append(ValidationIssue(
                    severity="INFO",
                    category="missing_optional_node_property",
                    message=f"Node missing optional property '{prop}' (set for richer metadata).",
                    node_id=node_id,
                ))

    # ── Edge checks ───────────────────────────────────────────────────────────

    def _check_edges(
        self, graph: "KnowledgeGraph", report: GraphValidationReport
    ) -> None:
        node_set = set(graph.graph.nodes)

        for u, v, data in graph.graph.edges(data=True):
            self._check_required_edge_properties(u, v, data, report)
            self._check_dangling_edge(u, v, node_set, report)

    def _check_required_edge_properties(
        self,
        u: str,
        v: str,
        data: dict,
        report: GraphValidationReport,
    ) -> None:
        for prop in REQUIRED_EDGE_PROPERTIES:
            if prop not in data:
                report.issues.append(ValidationIssue(
                    severity="ERROR",
                    category="missing_required_edge_property",
                    message=f"Edge missing required property '{prop}'.",
                    edge=(u, v),
                ))

    def _check_dangling_edge(
        self,
        u: str,
        v: str,
        node_set: set[str],
        report: GraphValidationReport,
    ) -> None:
        # In networkx, adding an edge auto-creates its endpoint nodes, so
        # dangling edges should not occur under normal usage.  This check
        # guards against manual graph mutation that bypasses add_node().
        if u not in node_set:
            report.issues.append(ValidationIssue(
                severity="WARNING",
                category="dangling_edge_source",
                message=(
                    f"Edge source '{u}' is not in the node set. "
                    "The edge endpoint was not created via add_node()."
                ),
                edge=(u, v),
            ))
        if v not in node_set:
            report.issues.append(ValidationIssue(
                severity="WARNING",
                category="dangling_edge_target",
                message=(
                    f"Edge target '{v}' is not in the node set. "
                    "The edge endpoint was not created via add_node()."
                ),
                edge=(u, v),
            ))

    # ── Graph-level checks ────────────────────────────────────────────────────

    def _check_isolated_nodes(
        self, graph: "KnowledgeGraph", report: GraphValidationReport
    ) -> None:
        """Report INFO when nodes have no edges at all (in- or out-degree 0)."""
        isolated = [
            n for n in graph.graph.nodes
            if graph.graph.degree(n) == 0
        ]
        if isolated:
            report.issues.append(ValidationIssue(
                severity="INFO",
                category="isolated_nodes",
                message=(
                    f"{len(isolated)} node(s) have no edges. "
                    "They will not participate in reachability or attack-path analysis."
                ),
            ))

    def _check_schema_version(
        self, graph: "KnowledgeGraph", report: GraphValidationReport
    ) -> None:
        """
        Warn if the graph does not carry a ``schema_version`` attribute.

        Pre-Phase-A graphs serialized from disk will not have this attribute.
        """
        if not hasattr(graph, "schema_version") or not graph.schema_version:
            report.issues.append(ValidationIssue(
                severity="WARNING",
                category="missing_schema_version",
                message=(
                    "KnowledgeGraph has no schema_version attribute. "
                    "This graph may have been deserialized from a pre-Phase-A snapshot."
                ),
            ))

    # ── Phase C2.6: callable identity metadata checks ────────────────────────

    def _check_callable_metadata(
        self, graph: "KnowledgeGraph", report: GraphValidationReport
    ) -> None:
        """
        Report INFO for FUNCTION and API nodes that are missing Phase C2.6
        callable identity metadata.

        Advisory only — missing fields do not invalidate the graph.  They
        indicate the node was created before callable identity hardening
        (Phase C2.6) and should be updated to include:
          ``language``, ``qualified_name``, ``callable_kind``,
          ``start_line``, ``end_line``.

        These checks ONLY apply to FUNCTION and API node types.  All other
        node types are silently skipped.
        """
        from codecto.intelligence.graph import NodeType  # avoid circular import at module level

        for node_id, data in graph.graph.nodes(data=True):
            node_type = data.get("type")
            if node_type not in (NodeType.FUNCTION, NodeType.API):
                continue
            for prop in CALLABLE_METADATA_PROPERTIES:
                if prop not in data:
                    report.issues.append(ValidationIssue(
                        severity="INFO",
                        category="missing_callable_metadata",
                        message=(
                            f"Callable node missing '{prop}' (Phase C2.6 identity field). "
                            "Update the producer to emit canonical callable metadata."
                        ),
                        node_id=node_id,
                    ))

    def _check_callable_collisions(self, graph: "KnowledgeGraph", report: GraphValidationReport) -> None:
        """WARNING: node absorbed 2+ distinct callables due to legacy func-ID collision."""
        from codecto.intelligence.graph import NodeType
        callable_types = (NodeType.FUNCTION, NodeType.API)
        for node_id, data in graph.graph.nodes(data=True):
            if data.get("type") not in callable_types:
                continue
            collisions: list[dict] = data.get(CALLABLE_COLLISION_KEY, [])
            if not collisions:
                continue
            qualified_names = [c.get("qualified_name", "?") for c in collisions]
            spans = [f"{c.get('start_line','?')}-{c.get('end_line','?')}" for c in collisions]
            report.issues.append(ValidationIssue(
                severity="WARNING",
                category="callable_node_collision",
                message=(
                    f"Node '{node_id}' absorbed {len(collisions)} distinct callable(s) "
                    f"due to legacy func-ID collision: "
                    f"{', '.join(f'{qn} (lines {sp})' for qn, sp in zip(qualified_names, spans))}. "
                    "Canonical aliases are preserved in 'aliases'. "
                    "Promote canonical callable IDs to primary to resolve ambiguity."
                ),
                node_id=node_id,
            ))

    def _check_canonical_alias_uniqueness(self, graph: "KnowledgeGraph", report: GraphValidationReport) -> None:
        """ERROR: same canonical callable alias on more than one graph node."""
        alias_to_node_ids: dict[str, list[str]] = {}
        for node_id, data in graph.graph.nodes(data=True):
            for alias in data.get("aliases", []):
                if alias.startswith(CALLABLE_ID_PREFIX + ":"):
                    alias_to_node_ids.setdefault(alias, []).append(node_id)
        for alias, node_ids in alias_to_node_ids.items():
            if len(node_ids) > 1:
                report.issues.append(ValidationIssue(
                    severity="ERROR",
                    category="duplicate_canonical_callable_alias",
                    message=(
                        f"Canonical callable alias '{alias}' appears on {len(node_ids)} "
                        f"nodes: {node_ids}. "
                        "Canonical aliases must be unique per node."
                    ),
                ))
