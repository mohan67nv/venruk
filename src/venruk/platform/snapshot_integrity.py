"""FND1 — snapshot content_hash verification and integrity reporting."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
from venruk.platform import generate_id
from venruk.platform.observability import record_snapshot_integrity_result
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class SnapshotIntegrityReport:
    checked: int
    passed: int
    failed_snapshot_ids: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.failed_snapshot_ids


def expected_content_hash(snapshot: IntelligenceSnapshot) -> str:
    """Recompute workspace content_hash from persisted workspace payload."""
    workspace = snapshot.workspace
    workspace_id = str(workspace.get("workspace_id", snapshot.workspace_id))
    findings = workspace.get("findings") or []
    recommendations = workspace.get("recommendations") or []
    return generate_id(
        "workspace-content",
        workspace_id,
        str(len(findings)),
        str(len(recommendations)),
    )


def verify_snapshot_content_hash(snapshot: IntelligenceSnapshot) -> bool:
    return snapshot.content_hash == expected_content_hash(snapshot)


def run_snapshot_integrity_check(
    project_root: Path | str,
    *,
    limit: int = 20,
) -> SnapshotIntegrityReport:
    """Verify recent snapshots; update OTel integrity gauge and log mismatches."""
    store = SnapshotStore(project_root)
    snapshots = store.list_recent(limit=limit)
    failed: list[str] = []
    passed = 0

    for snapshot in snapshots:
        if verify_snapshot_content_hash(snapshot):
            passed += 1
        else:
            failed.append(snapshot.snapshot_id)
            logger.critical(
                "snapshot_content_hash_mismatch",
                snapshot_id=snapshot.snapshot_id,
                repo_id=snapshot.repo_id,
                stored=snapshot.content_hash,
                expected=expected_content_hash(snapshot),
            )

    checked = len(snapshots)
    record_snapshot_integrity_result(checked=checked, passed=passed)
    return SnapshotIntegrityReport(
        checked=checked,
        passed=passed,
        failed_snapshot_ids=tuple(failed),
    )
