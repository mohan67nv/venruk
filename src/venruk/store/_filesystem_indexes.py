"""Filesystem-backed store indexes over existing manifests (MRP-07 / AR AS8)."""
from __future__ import annotations

from pathlib import Path

from venruk.store._reader import StoreReader
from venruk.store._versions import STORE_INDEX_FILENAME, VENRUK_DIR_NAME, STORE_DIR_NAME
from venruk.store._hot_findings import build_hot_findings_index, read_hot_findings_index
from venruk.store.indexes import FindingIndex, FindingIndexEntry, ScanSnapshotIndex, ScanSnapshotIndexEntry


class FilesystemFindingIndex(FindingIndex):
    def __init__(self, project_root: Path) -> None:
        self._root = project_root
        self._store_root = project_root / VENRUK_DIR_NAME / STORE_DIR_NAME

    def list_by_scan(self, scan_id: str, *, limit: int = 100) -> list[FindingIndexEntry]:
        from venruk.store import StoreFactory

        try:
            store = StoreFactory.resolve(self._root)
            scan = store.load_scan(scan_id)
        except Exception:
            return []
        entries: list[FindingIndexEntry] = []
        for finding in scan.findings[:limit]:
            fd = finding.to_dict() if hasattr(finding, "to_dict") else {}
            loc = fd.get("location") or {}
            entries.append(
                FindingIndexEntry(
                    finding_id=str(fd.get("id") or fd.get("finding_id") or ""),
                    scan_id=scan_id,
                    rule_id=str(fd.get("rule_id") or ""),
                    severity=str(fd.get("severity") or ""),
                    file_path=str(loc.get("file_path") or fd.get("file_path") or ""),
                )
            )
        return entries

    def search(self, query: str, *, limit: int = 25) -> list[FindingIndexEntry]:
        needle = query.lower()
        index_path = self._store_root / STORE_INDEX_FILENAME
        if not index_path.exists():
            return []
        index = StoreReader.read_store_index(index_path)
        hits: list[FindingIndexEntry] = []
        for manifest in index.entries:
            if len(hits) >= limit:
                break
            for entry in self.list_by_scan(manifest.scan_id, limit=limit):
                hay = f"{entry.rule_id} {entry.file_path} {entry.severity}".lower()
                if needle in hay:
                    hits.append(entry)
                    if len(hits) >= limit:
                        break
        return hits

    def list_hot_findings(self, scan_id: str, *, limit: int = 20) -> list[FindingIndexEntry]:
        sidecar = read_hot_findings_index(self._root, scan_id, limit=limit)
        if sidecar:
            return sidecar
        from venruk.store import StoreFactory

        try:
            store = StoreFactory.resolve(self._root)
            scan = store.load_scan(scan_id)
        except Exception:
            return []
        return build_hot_findings_index(scan)[:limit]


class FilesystemScanSnapshotIndex(ScanSnapshotIndex):
    def __init__(self, project_root: Path) -> None:
        self._root = project_root
        self._index_path = project_root / VENRUK_DIR_NAME / STORE_DIR_NAME / STORE_INDEX_FILENAME

    def list_recent(self, *, limit: int = 20) -> list[ScanSnapshotIndexEntry]:
        if not self._index_path.exists():
            return []
        index = StoreReader.read_store_index(self._index_path)
        out: list[ScanSnapshotIndexEntry] = []
        for manifest in index.entries[:limit]:
            out.append(
                ScanSnapshotIndexEntry(
                    scan_id=manifest.scan_id,
                    repo_id=manifest.project_name or "",
                    created_at=str(manifest.timestamp or ""),
                    finding_count=int(manifest.findings_count or 0),
                )
            )
        return out
