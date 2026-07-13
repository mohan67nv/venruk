"""P6-7 — marketplace connector registry."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.ecosystem.manifest import ConnectorManifest


@dataclass
class MarketplaceRegistry:
    """Filesystem-backed registry of connector manifests."""

    def __init__(self, root: Path | str) -> None:
        self._root = Path(root)
        self._path = self._root / "marketplace" / "registry.json"

    def _load(self) -> list[ConnectorManifest]:
        if not self._path.exists():
            return []
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        return [ConnectorManifest.from_dict(item) for item in raw.get("connectors", [])]

    def _save(self, manifests: list[ConnectorManifest]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "marketplace_registry.v1",
            "connectors": [m.to_dict() for m in manifests],
        }
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_connectors(self, *, certified_only: bool = False) -> list[ConnectorManifest]:
        items = self._load()
        if certified_only:
            return [m for m in items if m.certified]
        return items

    def get(self, plugin_id: str) -> ConnectorManifest | None:
        for manifest in self._load():
            if manifest.plugin_id == plugin_id:
                return manifest
        return None

    def register(self, manifest: ConnectorManifest) -> ConnectorManifest:
        items = [m for m in self._load() if m.plugin_id != manifest.plugin_id]
        items.append(manifest)
        self._save(items)
        return manifest

    def mark_certified(self, plugin_id: str, *, certified_at: str) -> ConnectorManifest | None:
        items = self._load()
        updated: list[ConnectorManifest] = []
        found: ConnectorManifest | None = None
        for manifest in items:
            if manifest.plugin_id == plugin_id:
                found = ConnectorManifest(
                    plugin_id=manifest.plugin_id,
                    name=manifest.name,
                    vendor=manifest.vendor,
                    version=manifest.version,
                    category=manifest.category,
                    capabilities=manifest.capabilities,
                    schema_version=manifest.schema_version,
                    signature=manifest.signature,
                    certified=True,
                    certified_at=certified_at,
                )
                updated.append(found)
            else:
                updated.append(manifest)
        if found is None:
            return None
        self._save(updated)
        return found


def default_connector_catalog() -> tuple[ConnectorManifest, ...]:
    """Baseline P6-7 connectors pending platform signing."""
    return (
        ConnectorManifest(
            plugin_id="backstage",
            name="Backstage Capabilities",
            vendor="venruk",
            version="1.0.0",
            category="portal",
            capabilities=("catalog.sync", "scorecard.export"),
        ),
        ConnectorManifest(
            plugin_id="jira",
            name="Jira Outcomes",
            vendor="venruk",
            version="1.0.0",
            category="workflow",
            capabilities=("finding.export", "outcome.sync"),
        ),
        ConnectorManifest(
            plugin_id="pagerduty",
            name="PagerDuty Incidents",
            vendor="venruk",
            version="1.0.0",
            category="incident",
            capabilities=("incident.trigger", "severity.route"),
        ),
        ConnectorManifest(
            plugin_id="slack",
            name="Slack Notifications",
            vendor="venruk",
            version="1.0.0",
            category="messaging",
            capabilities=("outcome.notify", "fleet.alert"),
        ),
    )


def build_marketplace_report(
    *,
    certification_results: tuple[Any, ...],
) -> dict[str, Any]:
    from datetime import UTC, datetime

    passed = sum(1 for r in certification_results if r.passed)
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-7",
        "connector_count": len(certification_results),
        "certified_count": passed,
        "results": [r.to_dict() for r in certification_results],
        "status": "passed" if passed == len(certification_results) else "failed",
    }
