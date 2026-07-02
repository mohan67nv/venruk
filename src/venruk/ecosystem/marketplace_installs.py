"""P6-8 — marketplace install/enable state."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class MarketplaceInstallStore:
    """Tracks enabled marketplace connectors per project."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "marketplace" / "installs.json"

    def _load(self) -> dict[str, Any]:
        if not self._path.exists():
            return {"enabled": []}
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _save(self, payload: dict[str, Any]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_enabled(self) -> set[str]:
        return set(self._load().get("enabled", []))

    def is_enabled(self, plugin_id: str) -> bool:
        return plugin_id in self.list_enabled()

    def enable(self, plugin_id: str) -> None:
        enabled = self.list_enabled()
        enabled.add(plugin_id)
        self._save({"enabled": sorted(enabled)})

    def disable(self, plugin_id: str) -> None:
        enabled = self.list_enabled()
        enabled.discard(plugin_id)
        self._save({"enabled": sorted(enabled)})
