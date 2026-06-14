"""
Y33 — PersonalizationEngine.

Stores per-user layout preferences: pinned widgets, dismissed widgets, mode
overrides, density preference. Filesystem-backed JSONL (no DB required).

Gen7 upgrade: migrate to user-profile store with cross-device sync.

Privacy model:
- actor is always a hashed/opaque string — never a real name or email
- preferences stored per {tenant_id, actor_hash}
- no cross-user data sharing
"""
from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _hash_actor(actor: str) -> str:
    return hashlib.sha256(actor.encode("utf-8")).hexdigest()[:16]


@dataclass
class UserPreferences:
    actor_hash: str
    tenant_id: str
    pinned_widgets: list[str] = field(default_factory=list)
    dismissed_widgets: list[str] = field(default_factory=list)
    preferred_mode: str | None = None
    preferred_density: str | None = None
    updated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor_hash": self.actor_hash,
            "tenant_id": self.tenant_id,
            "pinned_widgets": self.pinned_widgets,
            "dismissed_widgets": self.dismissed_widgets,
            "preferred_mode": self.preferred_mode,
            "preferred_density": self.preferred_density,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserPreferences:
        return cls(
            actor_hash=str(data.get("actor_hash", "")),
            tenant_id=str(data.get("tenant_id", "default")),
            pinned_widgets=list(data.get("pinned_widgets", [])),
            dismissed_widgets=list(data.get("dismissed_widgets", [])),
            preferred_mode=data.get("preferred_mode"),
            preferred_density=data.get("preferred_density"),
            updated_at=str(data.get("updated_at", "")),
        )

    def effective_boost(self) -> list[str]:
        """Pinned widgets bubble to the top of any composition."""
        return list(self.pinned_widgets)

    def effective_suppress(self) -> list[str]:
        """Dismissed widgets are removed from composition output."""
        return list(self.dismissed_widgets)


_DEFAULT_PREFS = UserPreferences(actor_hash="anonymous", tenant_id="default")


class PersonalizationEngine:
    """
    User preference persistence for adaptive composition.

    Operations:
    - pin_widget / unpin_widget
    - dismiss_widget / undismiss_widget
    - set_preferred_mode / set_preferred_density
    - get / reset
    """

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "personalization.jsonl"
        self._lock = threading.Lock()

    def get(self, actor: str, tenant_id: str = "default") -> UserPreferences:
        actor_hash = _hash_actor(actor)
        for record in reversed(self._load_all()):
            if record.actor_hash == actor_hash and record.tenant_id == tenant_id:
                return record
        return UserPreferences(actor_hash=actor_hash, tenant_id=tenant_id)

    def pin_widget(self, actor: str, widget_id: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        pinned = list(prefs.pinned_widgets)
        if widget_id not in pinned:
            pinned.append(widget_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=pinned,
            dismissed_widgets=[w for w in prefs.dismissed_widgets if w != widget_id],
            preferred_mode=prefs.preferred_mode,
            preferred_density=prefs.preferred_density,
        )
        self._save(updated)
        return updated

    def unpin_widget(self, actor: str, widget_id: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=[w for w in prefs.pinned_widgets if w != widget_id],
            dismissed_widgets=prefs.dismissed_widgets,
            preferred_mode=prefs.preferred_mode,
            preferred_density=prefs.preferred_density,
        )
        self._save(updated)
        return updated

    def dismiss_widget(self, actor: str, widget_id: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        dismissed = list(prefs.dismissed_widgets)
        if widget_id not in dismissed:
            dismissed.append(widget_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=[w for w in prefs.pinned_widgets if w != widget_id],
            dismissed_widgets=dismissed,
            preferred_mode=prefs.preferred_mode,
            preferred_density=prefs.preferred_density,
        )
        self._save(updated)
        return updated

    def undismiss_widget(self, actor: str, widget_id: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=prefs.pinned_widgets,
            dismissed_widgets=[w for w in prefs.dismissed_widgets if w != widget_id],
            preferred_mode=prefs.preferred_mode,
            preferred_density=prefs.preferred_density,
        )
        self._save(updated)
        return updated

    def set_preferred_mode(self, actor: str, mode: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=prefs.pinned_widgets,
            dismissed_widgets=prefs.dismissed_widgets,
            preferred_mode=mode,
            preferred_density=prefs.preferred_density,
        )
        self._save(updated)
        return updated

    def set_preferred_density(self, actor: str, density: str, tenant_id: str = "default") -> UserPreferences:
        prefs = self.get(actor, tenant_id)
        updated = UserPreferences(
            actor_hash=prefs.actor_hash,
            tenant_id=tenant_id,
            pinned_widgets=prefs.pinned_widgets,
            dismissed_widgets=prefs.dismissed_widgets,
            preferred_mode=prefs.preferred_mode,
            preferred_density=density,
        )
        self._save(updated)
        return updated

    def reset(self, actor: str, tenant_id: str = "default") -> UserPreferences:
        actor_hash = _hash_actor(actor)
        fresh = UserPreferences(actor_hash=actor_hash, tenant_id=tenant_id)
        self._save(fresh)
        return fresh

    def _save(self, prefs: UserPreferences) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(prefs.to_dict()) + "\n")

    def _load_all(self) -> list[UserPreferences]:
        if not self._path.exists():
            return []
        records: list[UserPreferences] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(UserPreferences.from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError):
                continue
        return records
