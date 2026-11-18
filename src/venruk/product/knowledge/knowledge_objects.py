"""Knowledge Object Generator (K1) — composes ENG-0100 IntelligenceBundle outputs.

Deterministic, evidence-grounded objects only (§10, DDE §66). No LLM path in
K1 — enrichment routes through ModelRouter in later phases when needed.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from venruk.product.knowledge.models import KnowledgeObject

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
)


def _guard_body(body: dict[str, Any]) -> dict[str, Any]:
    """Reject secrets in object bodies (§20 guardrail scan)."""
    text = str(body)
    for pattern in _SECRET_PATTERNS:
        if pattern.search(text):
            raise ValueError("Knowledge object body contains suspected secret material")
    return body


class KnowledgeObjectGenerator:
    """Emit typed Knowledge Objects from workspace + IntelligenceBundle."""

    def generate(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
    ) -> list[KnowledgeObject]:
        snapshot_id = workspace.snapshot_id
        repo = workspace.repository_summary
        engineering = intelligence.engineering
        risk = intelligence.risk
        delivery = intelligence.delivery
        evidence_base = (
            f"repo={workspace.repo_id}",
            f"scan={workspace.scan_id}",
            f"snapshot={snapshot_id}",
        )

        objects: list[KnowledgeObject] = []

        # Metric — repository health
        objects.append(
            KnowledgeObject.build(
                type="metric",
                title="Repository Health Score",
                body=_guard_body(
                    {
                        "metric": "health_score",
                        "value": float(getattr(repo, "overall_score", 0.0)),
                        "grade": str(getattr(repo, "grade", "n/a")),
                        "finding_count": int(getattr(repo, "finding_count", 0)),
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + (f"grade={getattr(repo, 'grade', 'n/a')}",),
                confidence=1.0,
            )
        )

        # Component — topology from ImportGraph when project root is available
        from venruk.product.knowledge.diagram_generator import (
            DiagramGenerator,
            infer_project_root_from_workspace,
        )

        root = infer_project_root_from_workspace(workspace)
        if root is not None:
            try:
                spec = DiagramGenerator().generate(
                    "dependency",
                    project_root=root,
                    workspace=workspace,
                    snapshot_id=snapshot_id,
                )
                topology = {
                    "nodes": list(spec.nodes),
                    "edges": list(spec.edges),
                    "node_count": len(spec.nodes),
                    "edge_count": len(spec.edges),
                    "cycle_count": spec.metadata.get("cycle_count", 0),
                    "schema": "import_topology/1.0",
                }
                topo_refs = evidence_base + ("source=import_graph",)
            except Exception:
                topology = (
                    dict(engineering.engineering_topology)
                    if isinstance(engineering.engineering_topology, dict)
                    else {}
                )
                topo_refs = evidence_base + ("source=engineering_topology",)
        else:
            topology = (
                dict(engineering.engineering_topology)
                if isinstance(engineering.engineering_topology, dict)
                else {}
            )
            topo_refs = evidence_base + ("source=engineering_topology",)
        objects.append(
            KnowledgeObject.build(
                type="component",
                title="Engineering Topology",
                body=_guard_body(
                    {
                        "nodes": topology.get("nodes", []),
                        "edges": topology.get("edges", []),
                        "node_count": topology.get("node_count", len(topology.get("nodes", []))),
                        "cycle_count": topology.get("cycle_count", 0),
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=topo_refs,
                confidence=0.95 if topology.get("edges") else 0.85,
            )
        )

        # Capability — DNA traits
        dna = dict(engineering.engineering_dna) if isinstance(engineering.engineering_dna, dict) else {}
        objects.append(
            KnowledgeObject.build(
                type="capability",
                title="Engineering DNA",
                body=_guard_body(
                    {
                        "traits": dna.get("traits", []),
                        "maturity": dna.get("maturity", {}),
                        "signature": dna.get("signature", ""),
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + ("source=repository_dna",),
                confidence=0.9,
            )
        )

        # Risk — top risks from intelligence
        top_risks = risk.top_risks if isinstance(risk.top_risks, dict) else {}
        objects.append(
            KnowledgeObject.build(
                type="risk",
                title="Top Engineering Risks",
                body=_guard_body(
                    {
                        "critical": top_risks.get("critical", 0),
                        "high": top_risks.get("high", 0),
                        "items": top_risks.get("items", []),
                        "classification": workspace.health.risk_classification,
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base
                + (f"critical={top_risks.get('critical', 0)}", f"high={top_risks.get('high', 0)}"),
                confidence=1.0,
            )
        )

        # Debt — technical debt summary
        debt = (
            dict(engineering.technical_debt_summary)
            if isinstance(engineering.technical_debt_summary, dict)
            else {}
        )
        objects.append(
            KnowledgeObject.build(
                type="debt",
                title="Technical Debt Summary",
                body=_guard_body(
                    {
                        "by_severity": debt.get("by_severity", {}),
                        "total_items": debt.get("total_items", 0),
                        "health_status": workspace.health.status,
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + ("source=technical_debt_summary",),
                confidence=1.0,
            )
        )

        # Ownership — delivery intelligence placeholder
        objects.append(
            KnowledgeObject.build(
                type="ownership",
                title="Delivery Ownership",
                body=_guard_body(
                    {
                        "pipeline_status": delivery.to_dict() if hasattr(delivery, "to_dict") else {},
                        "repo_id": workspace.repo_id,
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + ("source=delivery_intelligence",),
                confidence=0.8,
            )
        )

        # Timeline entry — scan milestone
        objects.append(
            KnowledgeObject.build(
                type="timeline_entry",
                title="Latest Scan",
                body=_guard_body(
                    {
                        "event": "scan.completed",
                        "scan_id": workspace.scan_id,
                        "health_status": workspace.health.status,
                        "score": float(getattr(repo, "overall_score", 0.0)),
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base,
                confidence=1.0,
            )
        )

        # Decision — review status
        review_status = workspace.review.status.value if workspace.review else "none"
        objects.append(
            KnowledgeObject.build(
                type="decision",
                title="Review Gate Status",
                body=_guard_body(
                    {
                        "review_status": review_status,
                        "grade": str(getattr(repo, "grade", "n/a")),
                        "recommendation": "proceed" if review_status == "passed" else "review",
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + (f"review={review_status}",),
                confidence=0.85,
            )
        )

        # Evidence — knowledge graph summary
        graph = intelligence.knowledge_graph or {}
        objects.append(
            KnowledgeObject.build(
                type="evidence",
                title="Knowledge Graph Summary",
                body=_guard_body(
                    {
                        "node_count": graph.get("node_count", 0),
                        "edge_count": graph.get("edge_count", 0),
                        "kind": graph.get("kind", "summary"),
                    }
                ),
                source_snapshot_id=snapshot_id,
                evidence_refs=evidence_base + ("source=knowledge_graph",),
                confidence=0.9,
            )
        )

        return objects


def link_knowledge_intent(
    obj: KnowledgeObject,
    *,
    intent_id: str = "",
    external_ref: dict[str, Any] | None = None,
) -> KnowledgeObject:
    """Attach INTEL-B2-8 intent reference to a knowledge object."""
    from dataclasses import replace

    from venruk.platform.intel_b2 import new_intent_id

    return replace(
        obj,
        intent_id=intent_id or new_intent_id(),
        external_ref=dict(external_ref) if external_ref else obj.external_ref,
    )
