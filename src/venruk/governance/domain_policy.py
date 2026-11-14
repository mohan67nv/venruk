"""Domain-scoped CI policy engine — org/repo isolation (P-06 H-05 / G-03)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.governance.ci_policy import (
    CIPolicyEngine,
    CIPolicyEvaluation,
    CIPolicyRule,
    CIPolicyVerdict,
)


@dataclass(frozen=True)
class PolicyDomainScope:
    """Tenant isolation boundary for governance rules."""

    org_id: str
    repo_id: str | None = None

    def matches(self, other: PolicyDomainScope) -> bool:
        if self.org_id != other.org_id:
            return False
        if self.repo_id is None or other.repo_id is None:
            return True
        return self.repo_id == other.repo_id

    def to_dict(self) -> dict[str, Any]:
        return {"org_id": self.org_id, "repo_id": self.repo_id}


@dataclass(frozen=True)
class DomainPolicyRecord:
    policy_id: str
    scope: PolicyDomainScope
    rule: CIPolicyRule
    enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "scope": self.scope.to_dict(),
            "rule": {
                "rule_id": self.rule.rule_id,
                "description": self.rule.description,
                "block_reachable_critical": self.rule.block_reachable_critical,
                "max_stale_days": self.rule.max_stale_days,
            },
            "enabled": self.enabled,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> DomainPolicyRecord:
        scope_payload = payload.get("scope") or {}
        rule_payload = payload.get("rule") or {}
        return cls(
            policy_id=str(payload.get("policy_id", "")),
            scope=PolicyDomainScope(
                org_id=str(scope_payload.get("org_id", "default")),
                repo_id=scope_payload.get("repo_id"),
            ),
            rule=CIPolicyRule(
                rule_id=str(rule_payload.get("rule_id", "custom-rule")),
                description=str(rule_payload.get("description", "")),
                block_reachable_critical=bool(rule_payload.get("block_reachable_critical", False)),
                max_stale_days=rule_payload.get("max_stale_days"),
            ),
            enabled=bool(payload.get("enabled", True)),
            created_at=str(payload.get("created_at", datetime.now(UTC).isoformat())),
            updated_at=str(payload.get("updated_at", datetime.now(UTC).isoformat())),
        )


class DomainPolicyStore:
    """JSONL store for org/repo scoped CI policy rules."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root) / ".venruk" / "store" / "domain_policies.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def list_for_scope(self, scope: PolicyDomainScope) -> list[DomainPolicyRecord]:
        records = self._load_latest()
        return [
            record for record in records.values() if record.enabled and record.scope.matches(scope)
        ]

    def list_all(self, org_id: str) -> list[DomainPolicyRecord]:
        records = self._load_latest()
        return [record for record in records.values() if record.scope.org_id == org_id]

    def upsert(self, record: DomainPolicyRecord) -> DomainPolicyRecord:
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.to_dict()) + "\n")
        return record

    def create(
        self,
        *,
        scope: PolicyDomainScope,
        rule: CIPolicyRule,
        enabled: bool = True,
    ) -> DomainPolicyRecord:
        now = datetime.now(UTC).isoformat()
        record = DomainPolicyRecord(
            policy_id=f"dpol-{uuid.uuid4().hex[:12]}",
            scope=scope,
            rule=rule,
            enabled=enabled,
            created_at=now,
            updated_at=now,
        )
        return self.upsert(record)

    def _load_latest(self) -> dict[str, DomainPolicyRecord]:
        if not self._path.exists():
            return {}
        latest: dict[str, DomainPolicyRecord] = {}
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = DomainPolicyRecord.from_dict(json.loads(line))
                except (json.JSONDecodeError, TypeError, ValueError):
                    continue
                if record.policy_id:
                    latest[record.policy_id] = record
        return latest


class DomainPolicyEngine:
    """Evaluate CI policies within org/repo scope boundaries."""

    def __init__(self, project_root: Path | str) -> None:
        self._store = DomainPolicyStore(project_root)

    def list_policies(self, org_id: str, *, repo_id: str | None = None) -> list[DomainPolicyRecord]:
        scope = PolicyDomainScope(org_id=org_id, repo_id=repo_id)
        scoped = self._store.list_for_scope(scope)
        if scoped:
            return scoped
        return self._default_policies(org_id, repo_id)

    def create_policy(
        self,
        *,
        org_id: str,
        repo_id: str | None,
        rule_id: str,
        description: str,
        block_reachable_critical: bool = False,
        max_stale_days: int | None = None,
        enabled: bool = True,
    ) -> DomainPolicyRecord:
        scope = PolicyDomainScope(org_id=org_id, repo_id=repo_id)
        rule = CIPolicyRule(
            rule_id=rule_id,
            description=description,
            block_reachable_critical=block_reachable_critical,
            max_stale_days=max_stale_days,
        )
        return self._store.create(scope=scope, rule=rule, enabled=enabled)

    def evaluate_scan(
        self,
        *,
        org_id: str,
        repo_id: str | None,
        scan_result: Any,
        last_scan: datetime | None = None,
    ) -> list[CIPolicyEvaluation]:
        scope = PolicyDomainScope(org_id=org_id, repo_id=repo_id)
        records = self._store.list_for_scope(scope) or self._default_policies(org_id, repo_id)
        rules = [record.rule for record in records]
        engine = CIPolicyEngine(rules=rules)
        evaluations = engine.evaluate_scan(scan_result)
        if last_scan is not None:
            evaluations.append(engine.evaluate_staleness(last_scan))
        return evaluations

    def evaluate_isolated(
        self,
        *,
        requesting_org_id: str,
        policy_org_id: str,
        repo_id: str | None,
        scan_result: Any,
    ) -> list[CIPolicyEvaluation]:
        """Reject cross-org evaluation — returns empty when org mismatch."""
        if requesting_org_id != policy_org_id:
            return []
        return self.evaluate_scan(
            org_id=policy_org_id,
            repo_id=repo_id,
            scan_result=scan_result,
        )

    def overall_verdict(self, evaluations: list[CIPolicyEvaluation]) -> CIPolicyVerdict:
        if any(item.verdict == CIPolicyVerdict.BLOCK for item in evaluations):
            return CIPolicyVerdict.BLOCK
        if any(item.verdict == CIPolicyVerdict.WARN for item in evaluations):
            return CIPolicyVerdict.WARN
        return CIPolicyVerdict.ALLOW

    def _default_policies(self, org_id: str, repo_id: str | None) -> list[DomainPolicyRecord]:
        now = datetime.now(UTC).isoformat()
        scope = PolicyDomainScope(org_id=org_id, repo_id=repo_id)
        defaults = CIPolicyEngine().rules
        return [
            DomainPolicyRecord(
                policy_id=f"default-{rule.rule_id}",
                scope=scope,
                rule=rule,
                enabled=True,
                created_at=now,
                updated_at=now,
            )
            for rule in defaults
        ]
