"""Workspace scan history BFF — M016 list + compare."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

from venruk.platform.scan_manager import ScanManager


def _resolve_project_root(
    default_root: Path,
    *,
    project_root: str | None,
    repo_id: str | None,
) -> Path:
    if project_root:
        return Path(project_root).resolve()
    if repo_id:
        try:
            from venruk.fleet.persistence import default_registry_path, load_fleet_registry

            registry_path = default_registry_path(default_root)
            if registry_path.exists():
                fabric = load_fleet_registry(registry_path)
                for desc in fabric.repositories():
                    if desc.repo_id == repo_id and desc.repo_path:
                        return Path(desc.repo_path).resolve()
        except Exception:
            pass
        if repo_id in {default_root.name, "venruk"}:
            return default_root
    return default_root


def _manifest_rows(root: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    try:
        from venruk.store import open_store

        store = open_store(root)
        for manifest in store.list_scans():
            payload = manifest.to_dict()
            payload["status"] = "completed"
            payload["updated_at"] = payload.get("timestamp", "")
            rows[str(manifest.scan_id)] = payload
    except Exception:
        pass
    return rows


def _collect_scan_rows(root: Path, repo_id: str | None) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = _manifest_rows(root)

    jobs, _ = ScanManager(root).list_scans(limit=100)
    for job in jobs:
        if repo_id and job.repo_id and job.repo_id != repo_id:
            continue
        job_row = job.to_dict()
        existing = merged.get(job.scan_id, {})
        merged[job.scan_id] = {**existing, **job_row}

    if repo_id:
        filtered = [
            row
            for row in merged.values()
            if not row.get("repo_id") or row.get("repo_id") == repo_id
        ]
    else:
        filtered = list(merged.values())

    filtered.sort(
        key=lambda row: str(row.get("updated_at") or row.get("timestamp") or row.get("created_at") or ""),
        reverse=True,
    )
    return filtered


def register_workspace_scans_routes(app: FastAPI, root: Path) -> None:
    @app.get("/v1/api/workspace/scans")
    def list_workspace_scans_v1(
        repo_id: str | None = None,
        project_root: str | None = None,
        limit: int = 50,
        status: str | None = None,
    ) -> dict[str, Any]:
        view_root = _resolve_project_root(root, project_root=project_root, repo_id=repo_id)
        rows = _collect_scan_rows(view_root, repo_id)
        if status:
            normalized = status.strip().lower()
            rows = [row for row in rows if str(row.get("status", "")).lower() == normalized]
        capped = rows[: min(max(limit, 1), 100)]
        return {"status": "ok", "scans": capped, "repo_id": repo_id}

    @app.get("/v1/api/workspace/scans/compare")
    def compare_workspace_scans_v1(
        scan_a: str,
        scan_b: str,
        repo_id: str | None = None,
        project_root: str | None = None,
    ) -> dict[str, Any]:
        if not scan_a.strip() or not scan_b.strip():
            raise HTTPException(status_code=400, detail="scan_a and scan_b are required")
        if scan_a == scan_b:
            raise HTTPException(status_code=400, detail="Select two different scans to compare")

        view_root = _resolve_project_root(root, project_root=project_root, repo_id=repo_id)
        rows = {row["scan_id"]: row for row in _collect_scan_rows(view_root, repo_id) if row.get("scan_id")}
        left = rows.get(scan_a)
        right = rows.get(scan_b)
        if left is None or right is None:
            raise HTTPException(status_code=404, detail="One or both scans were not found for this project")

        def _num(row: dict[str, Any], key: str) -> int:
            value = row.get(key)
            return int(value) if isinstance(value, (int, float)) else 0

        findings_a = _num(left, "findings_count")
        findings_b = _num(right, "findings_count")
        critical_a = _num(left, "critical_count")
        critical_b = _num(right, "critical_count")
        high_a = _num(left, "high_count")
        high_b = _num(right, "high_count")

        return {
            "status": "ok",
            "scan_a": left,
            "scan_b": right,
            "delta": {
                "findings_count": findings_b - findings_a,
                "critical_count": critical_b - critical_a,
                "high_count": high_b - high_a,
                "grade_from": left.get("grade"),
                "grade_to": right.get("grade"),
            },
        }
