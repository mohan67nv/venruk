"""G-25 Diagram Generator — canonical DiagramSpec from scan artifacts (P-05 Wave 2)."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from venruk.core.discovery import discover_project
from venruk.scanners.architecture.import_graph import ImportGraph, build_import_graph

DIAGRAM_SPEC_SCHEMA = "diagram-spec/1.0"
PHASE1_DIAGRAM_KINDS = ("architecture", "dependency", "security")
_MAX_NODES = 24
_MAX_EDGES = 40


class DiagramKind(str, Enum):
    ARCHITECTURE = "architecture"
    DEPENDENCY = "dependency"
    SECURITY = "security"


@dataclass(frozen=True)
class DiagramSpec:
    kind: str
    title: str
    snapshot_id: str
    nodes: tuple[dict[str, Any], ...]
    edges: tuple[dict[str, Any], ...]
    mermaid: str
    metadata: dict[str, Any] = field(default_factory=dict)
    schema: str = DIAGRAM_SPEC_SCHEMA

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "kind": self.kind,
            "title": self.title,
            "snapshot_id": self.snapshot_id,
            "nodes": list(self.nodes),
            "edges": list(self.edges),
            "mermaid": self.mermaid,
            "metadata": dict(self.metadata),
        }


def _mermaid_id(raw: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_]", "_", raw)
    return safe[:48] or "node"


def _severity_rank(severity: str) -> int:
    order = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
    return order.get(str(severity).lower(), 0)


def infer_project_root_from_workspace(workspace: Any) -> Path | None:
    """Best-effort project root from workspace finding paths."""
    paths: list[Path] = []
    for finding in getattr(workspace, "findings", []) or []:
        location = getattr(finding, "location", None)
        file_path = getattr(location, "file_path", None) if location else None
        if file_path:
            paths.append(Path(str(file_path)).resolve())
    if not paths:
        return None
    if len(paths) == 1:
        return paths[0].parent
    common = Path(os.path.commonpath([str(p) for p in paths]))
    return common if common.is_dir() else common.parent


def discover_python_files(project_root: Path) -> list[str]:
    root = project_root.resolve()
    manifest = discover_project(root)
    files: list[str] = []
    for fp in manifest.source_files:
        if not fp.endswith(".py"):
            continue
        path = Path(fp)
        files.append(str(path if path.is_absolute() else (root / path).resolve()))
    return files


class DiagramGenerator:
    """Build customer-facing diagrams from ImportGraph + workspace findings."""

    def build_import_graph(self, project_root: Path) -> ImportGraph:
        root = project_root.resolve()
        python_files = discover_python_files(root)
        if len(python_files) < 2:
            return ImportGraph()
        return build_import_graph(python_files, str(root))

    def generate(
        self,
        kind: str | DiagramKind,
        *,
        project_root: Path,
        workspace: Any | None = None,
        snapshot_id: str = "",
        import_graph: ImportGraph | None = None,
    ) -> DiagramSpec:
        normalized = kind.value if isinstance(kind, DiagramKind) else str(kind).strip().lower()
        if normalized not in PHASE1_DIAGRAM_KINDS:
            raise ValueError(f"Unknown diagram kind: {kind}. Supported: {', '.join(PHASE1_DIAGRAM_KINDS)}")

        graph = import_graph or self.build_import_graph(project_root)
        sid = snapshot_id or getattr(workspace, "snapshot_id", "") or "unknown"

        if normalized == DiagramKind.ARCHITECTURE.value:
            return self._architecture_spec(graph, snapshot_id=sid)
        if normalized == DiagramKind.DEPENDENCY.value:
            return self._dependency_spec(graph, snapshot_id=sid)
        return self._security_spec(graph, workspace=workspace, snapshot_id=sid)

    def generate_lenses(
        self,
        *,
        project_root: Path,
        workspace: Any | None = None,
        snapshot_id: str = "",
    ) -> dict[str, DiagramSpec]:
        graph = self.build_import_graph(project_root)
        sid = snapshot_id or getattr(workspace, "snapshot_id", "") or "unknown"
        return {
            kind: self.generate(
                kind,
                project_root=project_root,
                workspace=workspace,
                snapshot_id=sid,
                import_graph=graph,
            )
            for kind in PHASE1_DIAGRAM_KINDS
        }

    def _architecture_spec(self, graph: ImportGraph, *, snapshot_id: str) -> DiagramSpec:
        ranked = sorted(
            graph.nodes.values(),
            key=lambda node: node.afferent_coupling + node.efferent_coupling,
            reverse=True,
        )[:_MAX_NODES]
        node_ids = {node.name for node in ranked}
        nodes: list[dict[str, Any]] = []
        for node in ranked:
            nodes.append(
                {
                    "id": node.name,
                    "label": node.name.split(".")[-1],
                    "module": node.name,
                    "file_path": node.file_path,
                    "ca": node.afferent_coupling,
                    "ce": node.efferent_coupling,
                    "instability": round(node.instability, 3),
                }
            )
        edges = self._module_edges(graph, node_ids)
        cycles = graph.find_cycles()
        metadata = {
            "module_count": len(graph.nodes),
            "edge_count": len(edges),
            "cycle_count": len(cycles),
            "cycles": cycles[:5],
        }
        mermaid = self._mermaid_graph(
            nodes,
            edges,
            direction="TD",
            node_fmt=lambda n: f"{_mermaid_id(n['id'])}[\"{n['label']}<br/>I={n['instability']}\"]",
        )
        return DiagramSpec(
            kind=DiagramKind.ARCHITECTURE.value,
            title="Architecture Structure",
            snapshot_id=snapshot_id,
            nodes=tuple(nodes),
            edges=tuple(edges),
            mermaid=mermaid,
            metadata=metadata,
        )

    def _dependency_spec(self, graph: ImportGraph, *, snapshot_id: str) -> DiagramSpec:
        ranked = sorted(
            graph.nodes.values(),
            key=lambda node: node.efferent_coupling,
            reverse=True,
        )[:_MAX_NODES]
        node_ids = {node.name for node in ranked}
        nodes = [
            {
                "id": node.name,
                "label": node.name.split(".")[-1],
                "module": node.name,
                "file_path": node.file_path,
                "imports": node.efferent_coupling,
                "imported_by": node.afferent_coupling,
            }
            for node in ranked
        ]
        edges = self._module_edges(graph, node_ids)
        cycles = graph.find_cycles()
        metadata = {
            "module_count": len(graph.nodes),
            "edge_count": len(edges),
            "cycle_count": len(cycles),
            "cycles": cycles[:5],
        }
        mermaid = self._mermaid_graph(nodes, edges, direction="LR")
        return DiagramSpec(
            kind=DiagramKind.DEPENDENCY.value,
            title="Module Dependencies",
            snapshot_id=snapshot_id,
            nodes=tuple(nodes),
            edges=tuple(edges),
            mermaid=mermaid,
            metadata=metadata,
        )

    def _security_spec(
        self,
        graph: ImportGraph,
        *,
        workspace: Any | None,
        snapshot_id: str,
    ) -> DiagramSpec:
        finding_by_file: dict[str, dict[str, Any]] = {}
        for finding in getattr(workspace, "findings", []) or [] if workspace else []:
            location = getattr(finding, "location", None)
            file_path = getattr(location, "file_path", None) if location else None
            if not file_path:
                continue
            path = str(file_path)
            severity = str(getattr(getattr(finding, "severity", None), "value", getattr(finding, "severity", "medium")))
            entry = finding_by_file.setdefault(
                path,
                {"findings": 0, "max_severity": "info", "finding_ids": []},
            )
            entry["findings"] += 1
            if _severity_rank(severity) >= _severity_rank(entry["max_severity"]):
                entry["max_severity"] = severity
            fid = getattr(finding, "id", None)
            if fid and len(entry["finding_ids"]) < 5:
                entry["finding_ids"].append(str(fid))

        if not finding_by_file:
            return DiagramSpec(
                kind=DiagramKind.SECURITY.value,
                title="Security Paths",
                snapshot_id=snapshot_id,
                nodes=(),
                edges=(),
                mermaid="graph LR\n  empty[No security findings]",
                metadata={"finding_linked_files": 0, "edge_count": 0},
            )

        ranked_files = sorted(
            finding_by_file.items(),
            key=lambda item: (_severity_rank(item[1]["max_severity"]), item[1]["findings"]),
            reverse=True,
        )[:_MAX_NODES]
        file_set = {path for path, _ in ranked_files}
        nodes: list[dict[str, Any]] = []
        path_to_module: dict[str, str] = {}
        for module_name, node in graph.nodes.items():
            path_to_module[node.file_path] = module_name

        for path, stats in ranked_files:
            module = path_to_module.get(path, Path(path).stem)
            nodes.append(
                {
                    "id": path,
                    "label": Path(path).name,
                    "file_path": path,
                    "module": module,
                    "findings": stats["findings"],
                    "max_severity": stats["max_severity"],
                    "finding_ids": stats["finding_ids"],
                }
            )

        edges: list[dict[str, Any]] = []
        for module_name, node in graph.nodes.items():
            if node.file_path not in file_set:
                continue
            for target in node.imports:
                target_path = graph.nodes.get(target)
                if target_path is None or target_path.file_path not in file_set:
                    continue
                edges.append(
                    {
                        "source": node.file_path,
                        "target": target_path.file_path,
                        "kind": "import",
                    }
                )
                if len(edges) >= _MAX_EDGES:
                    break
            if len(edges) >= _MAX_EDGES:
                break

        metadata = {
            "finding_linked_files": len(nodes),
            "edge_count": len(edges),
            "critical_files": sum(1 for _, s in ranked_files if s["max_severity"] == "critical"),
        }
        mermaid = self._mermaid_graph(
            nodes,
            edges,
            direction="LR",
            node_fmt=lambda n: (
                f"{_mermaid_id(n['id'])}[\"{n['label']}<br/>{n['max_severity']}:{n['findings']}\"]"
            ),
        )
        return DiagramSpec(
            kind=DiagramKind.SECURITY.value,
            title="Security Paths",
            snapshot_id=snapshot_id,
            nodes=tuple(nodes),
            edges=tuple(edges),
            mermaid=mermaid,
            metadata=metadata,
        )

    @staticmethod
    def _module_edges(graph: ImportGraph, node_ids: set[str]) -> list[dict[str, Any]]:
        edges: list[dict[str, Any]] = []
        for module_name, node in graph.nodes.items():
            if module_name not in node_ids:
                continue
            for target in sorted(node.imports):
                if target not in node_ids:
                    continue
                edges.append({"source": module_name, "target": target, "kind": "import"})
                if len(edges) >= _MAX_EDGES:
                    return edges
        return edges

    @staticmethod
    def _mermaid_graph(
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
        *,
        direction: str = "TD",
        node_fmt: Any | None = None,
    ) -> str:
        if not nodes:
            return f"graph {direction}\n  empty[No graph data]"
        lines = [f"graph {direction}"]
        fmt = node_fmt or (lambda n: f"{_mermaid_id(n['id'])}[\"{n['label']}\"]")
        for node in nodes:
            lines.append(f"  {fmt(node)}")
        for edge in edges:
            lines.append(f"  {_mermaid_id(str(edge['source']))} --> {_mermaid_id(str(edge['target']))}")
        return "\n".join(lines)


def dependency_graph_dto(
    projection: Any,
    *,
    project_root: Path | None = None,
    active_lens: str = "dependency",
) -> dict[str, Any]:
    """Build M004 DependencyGraphWidget payload with lens DiagramSpecs."""
    root = project_root
    if root is None and projection.source_workspace is not None:
        root = infer_project_root_from_workspace(projection.source_workspace)
    if root is None:
        root = Path.cwd()

    generator = DiagramGenerator()
    lenses = generator.generate_lenses(
        project_root=root,
        workspace=projection.source_workspace,
        snapshot_id=projection.snapshot_id,
    )
    lens_payload = [
        {
            "id": kind,
            "label": {"architecture": "Structure", "dependency": "Dependencies", "security": "Security"}[kind],
            "diagram": spec.to_dict(),
        }
        for kind, spec in lenses.items()
    ]
    active = lenses.get(active_lens) or lenses["dependency"]
    return {
        "dto_type": "DependencyGraphDTO",
        "active_lens": active.kind,
        "lenses": lens_payload,
        "nodes": list(active.nodes),
        "edges": list(active.edges),
        "edge_count": len(active.edges),
        "mermaid": active.mermaid,
        "metadata": active.metadata,
        "schema": DIAGRAM_SPEC_SCHEMA,
    }
