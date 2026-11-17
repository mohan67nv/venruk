"""Finding suppression rules — org/repo scoped store (P-06 H-06 / G-19)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.governance.domain_policy import PolicyDomainScope


@dataclass(frozen=True)
class SuppressionRule:
    suppression_id: str
    scope: PolicyDomainScope
    rule_id: str
    reason: str
    created_by: str
    expires_at: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "suppression_id": self.suppression_id,
            "scope": self.scope.to_dict(),
            "rule_id": self.rule_id,
            "reason": self.reason,
            "created_by": self.created_by,
            "expires_at": self.expires_at,
            "created_at": self.created_at,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> SuppressionRule:
        scope_payload = payload.get("scope") or {}
        return cls(
            suppression_id=str(payload.get("suppression_id", "")),
            scope=PolicyDomainScope(
                org_id=str(scope_payload.get("org_id", "default")),
                repo_id=scope_payload.get("repo_id"),
            ),
            rule_id=str(payload.get("rule_id", "")),
            reason=str(payload.get("reason", "")),
            created_by=str(payload.get("created_by", "system")),
            expires_at=payload.get("expires_at"),
            created_at=str(payload.get("created_at", datetime.now(UTC).isoformat())),
            active=bool(payload.get("active", True)),
        )


class SuppressionStore:
    """JSONL persistence for suppression rules."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root) / ".venruk" / "store" / "suppressions.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def list_for_org(self, org_id: str, *, repo_id: str | None = None) -> list[SuppressionRule]:
        scope = PolicyDomainScope(org_id=org_id, repo_id=repo_id)
        records = self._load_latest()
        return [
            record
            for record in records.values()
            if record.active and record.scope.org_id == org_id and record.scope.matches(scope)
        ]

    def get(self, suppression_id: str, org_id: str) -> SuppressionRule | None:
        record = self._load_latest().get(suppression_id)
        if record is None or record.scope.org_id != org_id:
            return None
        return record

    def create(
        self,
        *,
        org_id: str,
        repo_id: str | None,
        rule_id: str,
        reason: str,
        created_by: str,
        expires_at: str | None = None,
    ) -> SuppressionRule:
        record = SuppressionRule(
            suppression_id=f"sup-{uuid.uuid4().hex[:12]}",
            scope=PolicyDomainScope(org_id=org_id, repo_id=repo_id),
            rule_id=rule_id,
            reason=reason,
            created_by=created_by,
            expires_at=expires_at,
        )
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.to_dict()) + "\n")
        return record

    def deactivate(self, suppression_id: str, org_id: str) -> SuppressionRule | None:
        existing = self.get(suppression_id, org_id)
        if existing is None:
            return None
        updated = SuppressionRule(
            suppression_id=existing.suppression_id,
            scope=existing.scope,
            rule_id=existing.rule_id,
            reason=existing.reason,
            created_by=existing.created_by,
            expires_at=existing.expires_at,
            created_at=existing.created_at,
            active=False,
        )
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(updated.to_dict()) + "\n")
        return updated

    def _load_latest(self) -> dict[str, SuppressionRule]:
        if not self._path.exists():
            return {}
        latest: dict[str, SuppressionRule] = {}
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = SuppressionRule.from_dict(json.loads(line))
                except (json.JSONDecodeError, TypeError, ValueError):
                    continue
                if record.suppression_id:
                    latest[record.suppression_id] = record
        return latest
