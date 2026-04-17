"""Deployment SHA → scan snapshot mapping (Wave D)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.store import StoreFactory


def resolve_scan_for_commit(project_root: Path | str, commit_sha: str) -> dict[str, Any]:
    """Map a git commit SHA to the nearest Intelligence Store scan snapshot."""
    root = Path(project_root).resolve()
    sha = commit_sha.strip().lower()
    if not sha:
        return {"found": False, "error": "empty commit sha"}
    try:
        store = StoreFactory.resolve(root)
    except Exception as exc:
        return {"found": False, "error": str(exc)}
    for manifest in store.list_scans():
        git_commit = (manifest.git_commit or "").lower()
        if git_commit and (git_commit == sha or git_commit.startswith(sha) or sha.startswith(git_commit)):
            return {
                "found": True,
                "scan_id": manifest.scan_id,
                "git_commit": manifest.git_commit,
                "project_name": manifest.project_name,
                "created_at": str(manifest.created_at),
            }
    latest = store.latest_scan()
    if latest:
        return {
            "found": False,
            "fallback_scan_id": latest.scan_id,
            "message": f"No scan matched commit {commit_sha}; latest available",
        }
    return {"found": False, "message": "No scans in store"}
