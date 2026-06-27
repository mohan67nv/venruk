"""Kubernetes inventory enrichment for reachability (Wave D)."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate


class KubernetesInventoryEnricher:
    """Ingest k8s inventory feeds to enrich runtime context."""

    def ingest(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None:
        cluster = payload.get("cluster") or payload.get("cluster_name", "unknown")
        namespaces = payload.get("namespaces") or []
        workloads = payload.get("workloads") or payload.get("deployments") or []
        return GovernanceContextUpdate(
            event_id=str(payload.get("id") or f"k8s-{cluster}"),
            source="kubernetes_inventory",
            annotations={
                "k8s.cluster": str(cluster),
                "k8s.namespace_count": str(len(namespaces)),
                "k8s.workload_count": str(len(workloads)),
            },
        )
