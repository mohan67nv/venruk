"""Declarative blueprint templates (EKPP K2).

Templates supply structure only — section bodies come from Knowledge Objects.
Diagram stubs follow ``docs/Venruk_VPAS/DIAGRAM_STANDARDS.md`` mermaid conventions.
"""
from __future__ import annotations

from typing import Any

# kind → template spec
BLUEPRINT_TEMPLATES: dict[str, dict[str, Any]] = {
    "architecture": {
        "title": "Architecture Blueprint",
        "sections": (
            {"id": "overview", "title": "Repository Overview", "object_type": "metric"},
            {"id": "topology", "title": "Component Topology", "object_type": "component"},
            {"id": "capabilities", "title": "Engineering Capabilities", "object_type": "capability"},
            {"id": "evidence", "title": "Knowledge Graph Evidence", "object_type": "evidence"},
        ),
        "diagram_kind": "architecture_topology",
    },
    "security": {
        "title": "Security Blueprint",
        "sections": (
            {"id": "risk_posture", "title": "Risk Posture", "object_type": "risk"},
            {"id": "decisions", "title": "Review Decisions", "object_type": "decision"},
            {"id": "topology", "title": "Attack Surface Topology", "object_type": "component"},
            {"id": "metrics", "title": "Security Metrics", "object_type": "metric"},
        ),
        "diagram_kind": "security_posture",
    },
    "dependency": {
        "title": "Dependency Blueprint",
        "sections": (
            {"id": "components", "title": "Component Dependencies", "object_type": "component"},
            {"id": "debt", "title": "Dependency Debt", "object_type": "debt"},
            {"id": "ownership", "title": "Ownership", "object_type": "ownership"},
            {"id": "timeline", "title": "Change Timeline", "object_type": "timeline_entry"},
        ),
        "diagram_kind": "dependency_graph",
    },
}


def template_kinds() -> tuple[str, ...]:
    return tuple(BLUEPRINT_TEMPLATES.keys())
