"""P6-13 — marketplace plugin revocation and signing-key rotation."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RevocationRecord:
    plugin_id: str
    reason: str
    revoked_at: str
    signing_key_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "plugin_id": self.plugin_id,
            "reason": self.reason,
            "revoked_at": self.revoked_at,
            "signing_key_id": self.signing_key_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RevocationRecord:
        return cls(
            plugin_id=str(data["plugin_id"]),
            reason=str(data.get("reason", "")),
            revoked_at=str(data.get("revoked_at", "")),
            signing_key_id=str(data.get("signing_key_id", "")),
        )


class RevocationStore:
    """Filesystem-backed revocation list for compromised marketplace plugins."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / "marketplace" / "revocations.json"

    def _load(self) -> dict[str, Any]:
        if not self._path.exists():
            return {"schema_version": "marketplace_revocations.v1", "revoked": []}
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _save(self, payload: dict[str, Any]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_revoked(self) -> list[RevocationRecord]:
        raw = self._load().get("revoked", [])
        return [RevocationRecord.from_dict(item) for item in raw]

    def is_revoked(self, plugin_id: str) -> bool:
        return any(record.plugin_id == plugin_id for record in self.list_revoked())

    def revoke(
        self,
        plugin_id: str,
        *,
        reason: str,
        signing_key_id: str = "",
    ) -> RevocationRecord:
        records = [r for r in self.list_revoked() if r.plugin_id != plugin_id]
        record = RevocationRecord(
            plugin_id=plugin_id,
            reason=reason,
            revoked_at=datetime.now(UTC).isoformat(),
            signing_key_id=signing_key_id,
        )
        records.append(record)
        self._save(
            {
                "schema_version": "marketplace_revocations.v1",
                "revoked": [item.to_dict() for item in records],
            }
        )
        return record

    def rotate_signing_key(
        self,
        *,
        old_key_id: str,
        new_key_id: str,
        compromised_plugins: tuple[str, ...],
        reason: str = "signing_key_compromise",
    ) -> dict[str, Any]:
        revoked: list[dict[str, Any]] = []
        for plugin_id in compromised_plugins:
            record = self.revoke(plugin_id, reason=reason, signing_key_id=old_key_id)
            revoked.append(record.to_dict())
        return {
            "old_key_id": old_key_id,
            "new_key_id": new_key_id,
            "revoked_count": len(revoked),
            "revoked_plugins": revoked,
            "rotated_at": datetime.now(UTC).isoformat(),
        }
