"""Container signing digest → scan correlation (Wave D)."""
from __future__ import annotations

from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate
from venruk.integrations.runtime.snapshot_map import resolve_scan_for_commit


class ContainerSigningCorrelator:
    """Link signed container digests to scan snapshots."""

    def verify_container(
        self, digest: str, metadata: dict[str, Any]
    ) -> GovernanceContextUpdate | None:
        return self.correlate(
            digest=digest,
            metadata=metadata,
            project_root=metadata.get("project_root"),
        )

    def correlate(
        self,
        *,
        digest: str,
        metadata: dict[str, Any],
        project_root: str | None = None,
    ) -> GovernanceContextUpdate | None:
        commit = metadata.get("git_commit") or metadata.get("commit_sha") or metadata.get("revision")
        scan_hint: dict[str, Any] = {}
        if project_root and commit:
            scan_hint = resolve_scan_for_commit(project_root, str(commit))
        return GovernanceContextUpdate(
            event_id=f"container-{digest[:16]}",
            source="container_signing",
            annotations={
                "container.digest": digest,
                "container.image": str(metadata.get("image", "")),
                "container.scan_id": str(scan_hint.get("scan_id", "")),
                "container.git_commit": str(commit or ""),
            },
            severity_override=None,
        )
