"""
Threat Intelligence — Team+ tier, 60-second SLO.

Subscribes to NVD, GitHub Advisory, OSV feeds.
SLO: CVE published → workspace alert < 60 seconds. Measured and logged.
Cross-references dependency graph in current snapshot.
Broadcasts CVEAlert via SSE on match.

Today: stub that defines the contract + filesystem alert log.
Gen5 upgrade: wire real NVD/OSV feed polling + dependency graph cross-reference.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CVEAlert:
    cve_id: str
    published_at: str
    alert_delivered_at: str
    latency_seconds: float
    cvss_score: float
    affected_packages: list[str]
    affected_findings: list[str]
    reachable_findings: list[str]
    mitigation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "cve_id": self.cve_id,
            "published_at": self.published_at,
            "alert_delivered_at": self.alert_delivered_at,
            "latency_seconds": self.latency_seconds,
            "cvss_score": self.cvss_score,
            "affected_packages": self.affected_packages,
            "affected_findings": self.affected_findings,
            "reachable_findings": self.reachable_findings,
            "mitigation": self.mitigation,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CVEAlert:
        return cls(
            cve_id=str(data["cve_id"]),
            published_at=str(data.get("published_at", "")),
            alert_delivered_at=str(data.get("alert_delivered_at", "")),
            latency_seconds=float(data.get("latency_seconds", 0.0)),
            cvss_score=float(data.get("cvss_score", 0.0)),
            affected_packages=list(data.get("affected_packages", [])),
            affected_findings=list(data.get("affected_findings", [])),
            reachable_findings=list(data.get("reachable_findings", [])),
            mitigation=data.get("mitigation"),
        )


class CVEAlertStore:
    """
    Filesystem-backed append-only CVE alert log.

    Gen5: replace with pub/sub store feeding SSE broadcaster.
    """

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "cve_alerts.jsonl"
        self._lock = threading.Lock()

    def append(self, alert: CVEAlert) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(alert.to_dict()) + "\n")

    def list_recent(
        self, *, limit: int = 20, cursor: str | None = None
    ) -> tuple[list[CVEAlert], str | None]:
        all_alerts = self._load_all()
        if cursor:
            try:
                start = int(cursor)
            except ValueError:
                start = 0
        else:
            start = max(0, len(all_alerts) - limit)
        page = all_alerts[start: start + limit]
        next_cursor = str(start + limit) if start + limit < len(all_alerts) else None
        return page, next_cursor

    def _load_all(self) -> list[CVEAlert]:
        if not self._path.exists():
            return []
        records: list[CVEAlert] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(CVEAlert.from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError):
                continue
        return records


class ThreatIntelligenceMonitor:
    """
    Threat intelligence monitor.

    Gen5 upgrade: implement NVD, GitHub Advisory, OSV feed subscription
    with < 60s SLO from CVE publication to workspace SSE broadcast.
    """

    THREAT_ALERT_SLO_SECONDS = 60.0

    def __init__(self, project_root: Path | str | None = None, *, tenant_id: str = "default") -> None:
        self._store = CVEAlertStore(project_root) if project_root else None
        self._tenant_id = tenant_id

    async def start_monitoring(self) -> None:
        pass  # Gen5: start background polling loop for CVE feeds

    async def ingest_cve(self, cve_data: dict[str, Any], feed: str) -> CVEAlert | None:
        """Ingest CVE feed item, measure alert latency, persist, and broadcast SSE."""
        cve_id = str(cve_data.get("cve_id", "")).strip()
        if not cve_id:
            return None

        published_raw = cve_data.get("published_at")
        if isinstance(published_raw, str) and published_raw:
            published_at = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
        else:
            published_at = datetime.now(UTC)

        delivered_at = datetime.now(UTC)
        latency_seconds = max(0.0, (delivered_at - published_at).total_seconds())

        alert = CVEAlert(
            cve_id=cve_id,
            published_at=published_at.isoformat(),
            alert_delivered_at=delivered_at.isoformat(),
            latency_seconds=round(latency_seconds, 3),
            cvss_score=float(cve_data.get("cvss_score", 0.0)),
            affected_packages=list(cve_data.get("affected_packages", [])),
            affected_findings=list(cve_data.get("affected_findings", [])),
            reachable_findings=list(cve_data.get("reachable_findings", [])),
            mitigation=cve_data.get("mitigation"),
        )

        if self._store is not None:
            self._store.append(alert)

        try:
            from venruk.platform.sse import publish_workspace_patch

            publish_workspace_patch(
                self._tenant_id,
                {
                    "event_type": "threat.cve_alert",
                    "feed": feed,
                    **alert.to_dict(),
                },
            )
        except Exception:
            pass

        return alert

    async def list_alerts(
        self, *, limit: int = 20, cursor: str | None = None
    ) -> tuple[list[CVEAlert], str | None]:
        if self._store is None:
            return [], None
        return self._store.list_recent(limit=limit, cursor=cursor)
