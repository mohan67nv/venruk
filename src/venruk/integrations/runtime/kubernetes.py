"""Kubernetes inventory enrichment for reachability (Wave D / MRP-07 IR S6)."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate
from venruk.integrations.runtime.models import RuntimeSignal, RuntimeSignalKind, ServiceIdentity


class KubernetesInventoryEnricher:
    """Ingest k8s inventory feeds to enrich runtime context."""

    def ingest(self, payload: dict[str, Any]) -> GovernanceContextUpdate | None:
        cluster = payload.get("cluster") or payload.get("cluster_name", "unknown")
        namespaces = payload.get("namespaces") or []
        workloads = payload.get("workloads") or payload.get("deployments") or []
        needles = _extract_workload_needles(workloads)
        signal = RuntimeSignal(
            signal_id=str(payload.get("id") or f"k8s-{cluster}"),
            kind=RuntimeSignalKind.INVENTORY,
            source="kubernetes_inventory",
            title=str(payload.get("title") or cluster),
            service=ServiceIdentity(
                name=str(needles[0]) if needles else cluster,
                namespace=str(namespaces[0]) if namespaces else "",
                cluster=str(cluster),
            ),
            annotations={
                "k8s.cluster": str(cluster),
                "k8s.namespace_count": str(len(namespaces)),
                "k8s.workload_count": str(len(workloads)),
                **{f"k8s.needle.{i}": needle for i, needle in enumerate(needles[:5])},
            },
        )
        return GovernanceContextUpdate(
            event_id=signal.signal_id,
            source=signal.source,
            annotations={
                **signal.annotations,
                "runtime.signal": signal.kind.value,
            },
        )


def _extract_workload_needles(workloads: list[Any]) -> list[str]:
    needles: list[str] = []
    for item in workloads:
        if isinstance(item, str):
            needles.append(item.lower())
            continue
        if not isinstance(item, dict):
            continue
        for key in ("name", "service", "deployment", "workload"):
            val = item.get(key)
            if val:
                needles.append(str(val).lower())
        for container in item.get("containers") or []:
            if isinstance(container, dict):
                image = container.get("image")
                if image:
                    needles.append(str(image).split("/")[-1].split(":")[0].lower())
    return list(dict.fromkeys(needles))
