"""Hot findings sidecar index — P6-2 store read path optimization."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from venruk.core.models import Finding, ScanResult, Severity
from venruk.store._versions import STORE_DIR_NAME, VENRUK_DIR_NAME
from venruk.store.indexes import FindingIndexEntry

_SEVERITY_WEIGHT: dict[Severity, int] = {
    Severity.CRITICAL: 4,
    Severity.HIGH: 3,
    Severity.MEDIUM: 2,
    Severity.LOW: 1,
    Severity.INFO: 0,
}


def _hot_dir(project_root: Path) -> Path:
    return project_root / VENRUK_DIR_NAME / STORE_DIR_NAME / "hot"


def _hot_path(project_root: Path, scan_id: str) -> Path:
    return _hot_dir(project_root) / f"{scan_id}.json"


def build_hot_findings_index(result: ScanResult) -> list[FindingIndexEntry]:
    """Rank findings by severity weight; prefer dense hotspot files."""
    scored: list[tuple[int, Finding]] = []
    for finding in result.findings:
        weight = _SEVERITY_WEIGHT.get(finding.severity, 0)
        if weight <= 0:
            continue
        scored.append((weight, finding))
    scored.sort(key=lambda item: (-item[0], item[1].location.file_path))
    entries: list[FindingIndexEntry] = []
    for _, finding in scored[:50]:
        entries.append(
            FindingIndexEntry(
                finding_id=finding.id,
                scan_id=result.scan_id,
                rule_id=finding.rule_id,
                severity=finding.severity.value,
                file_path=finding.location.file_path,
            )
        )
    return entries


def write_hot_findings_index(project_root: Path, result: ScanResult) -> Path:
    entries = build_hot_findings_index(result)
    out = _hot_path(project_root, result.scan_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "schema": "hot_findings/1.0",
        "scan_id": result.scan_id,
        "entries": [entry.__dict__ for entry in entries],
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def read_hot_findings_index(project_root: Path, scan_id: str, *, limit: int = 20) -> list[FindingIndexEntry]:
    path = _hot_path(project_root, scan_id)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    out: list[FindingIndexEntry] = []
    for raw in data.get("entries", [])[:limit]:
        out.append(
            FindingIndexEntry(
                finding_id=str(raw.get("finding_id", "")),
                scan_id=str(raw.get("scan_id", scan_id)),
                rule_id=str(raw.get("rule_id", "")),
                severity=str(raw.get("severity", "")),
                file_path=str(raw.get("file_path", "")),
            )
        )
    return out
