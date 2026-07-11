"""Blueprint Engine (K2) — composes Knowledge Objects into Blueprints.

Only uses objects already generated — never invents facts (§10, DDE §66).
"""
from __future__ import annotations

from typing import Any

from venruk.product.knowledge.models import Blueprint, KnowledgeObject
from venruk.product.knowledge.templates import BLUEPRINT_TEMPLATES


def _objects_by_type(objects: list[KnowledgeObject]) -> dict[str, KnowledgeObject]:
    by_type: dict[str, KnowledgeObject] = {}
    for obj in objects:
        if obj.type not in by_type or not obj.stale:
            by_type[obj.type] = obj
    return by_type


def _topology_mermaid(body: dict[str, Any]) -> str:
    """Minimal mermaid diagram per DIAGRAM_STANDARDS topology conventions."""
    nodes = body.get("nodes", [])
    edges = body.get("edges", [])
    lines = ["graph TD"]
    for idx, node in enumerate(nodes[:12]):
        label = str(node.get("id", node.get("name", f"n{idx}")))
        lines.append(f"  {label}[{label}]")
    for edge in edges[:20]:
        src = str(edge.get("from", edge.get("source", "")))
        dst = str(edge.get("to", edge.get("target", "")))
        if src and dst:
            lines.append(f"  {src} --> {dst}")
    if len(lines) == 1:
        lines.append("  root[Repository]")
    return "\n".join(lines)


def _build_diagram(kind: str, objects: dict[str, KnowledgeObject]) -> dict[str, Any]:
    component = objects.get("component")
    body = component.body if component else {}
    if kind == "architecture_topology":
        return {
            "kind": "mermaid",
            "title": "Architecture Topology",
            "source": "component",
            "content": _topology_mermaid(body),
            "standard": "DIAGRAM_STANDARDS.md",
        }
    if kind == "security_posture":
        risk = objects.get("risk")
        risk_body = risk.body if risk else {}
        return {
            "kind": "mermaid",
            "title": "Security Posture",
            "source": "risk",
            "content": (
                "graph LR\n"
                f"  critical[{risk_body.get('critical', 0)} critical]\n"
                f"  high[{risk_body.get('high', 0)} high]\n"
                "  critical --> high"
            ),
            "standard": "DIAGRAM_STANDARDS.md",
        }
    if kind == "dependency_graph":
        return {
            "kind": "mermaid",
            "title": "Dependency Graph",
            "source": "component",
            "content": _topology_mermaid(body),
            "standard": "DIAGRAM_STANDARDS.md",
        }
    return {"kind": "mermaid", "title": kind, "content": "graph TD\n  repo[Repository]"}


class BlueprintEngine:
    """Compose blueprint templates from Knowledge Objects only."""

    def compose(
        self,
        kind: str,
        objects: list[KnowledgeObject],
        *,
        source_snapshot_id: str,
    ) -> Blueprint:
        if kind not in BLUEPRINT_TEMPLATES:
            raise ValueError(f"Unknown blueprint kind: {kind}")

        template = BLUEPRINT_TEMPLATES[kind]
        by_type = _objects_by_type(objects)
        sections: list[dict[str, Any]] = []
        used_ids: list[str] = []

        for spec in template["sections"]:
            obj = by_type.get(spec["object_type"])
            if obj is None:
                continue
            used_ids.append(obj.object_id)
            sections.append(
                {
                    "id": spec["id"],
                    "title": spec["title"],
                    "object_id": obj.object_id,
                    "object_type": obj.type,
                    "body": dict(obj.body),
                    "evidence_refs": list(obj.evidence_refs),
                    "confidence": obj.confidence,
                }
            )

        if not sections:
            raise ValueError(f"No knowledge objects available for blueprint kind: {kind}")

        diagram = _build_diagram(template["diagram_kind"], by_type)
        diagrams = (diagram,)

        return Blueprint.build(
            kind=kind,
            title=str(template["title"]),
            object_ids=tuple(used_ids),
            source_snapshot_id=source_snapshot_id,
            sections=tuple(sections),
            diagrams=diagrams,
        )

    def golden_shape(self, blueprint: Blueprint) -> dict[str, Any]:
        """Stable subset for golden-file comparison (excludes timestamps/ids)."""
        return {
            "kind": blueprint.kind,
            "title": blueprint.title,
            "section_ids": [s["id"] for s in blueprint.sections],
            "section_titles": [s["title"] for s in blueprint.sections],
            "object_types": [s["object_type"] for s in blueprint.sections],
            "diagram_kinds": [d.get("kind") for d in blueprint.diagrams],
            "diagram_titles": [d.get("title") for d in blueprint.diagrams],
            "content_hash_present": bool(blueprint.content_hash),
        }
