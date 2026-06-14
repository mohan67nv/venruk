"""FND5 — HMAC-SHA256 signed webhook registry with retry and delivery log."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

WEBHOOK_RETRY_DELAYS = (1.0, 10.0, 60.0)
DELIVERY_LOG_RETENTION_DAYS = 30


@dataclass
class WebhookRegistration:
    webhook_id: str
    tenant_id: str
    url: str
    secret_hash: str
    triggers: tuple[str, ...]
    created_at: str
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "webhook_id": self.webhook_id,
            "tenant_id": self.tenant_id,
            "url": self.url,
            "triggers": list(self.triggers),
            "created_at": self.created_at,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WebhookRegistration:
        return cls(
            webhook_id=str(data["webhook_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            url=str(data["url"]),
            secret_hash=str(data.get("secret_hash", "")),
            triggers=tuple(str(t) for t in data.get("triggers", [])),
            created_at=str(data.get("created_at", "")),
            active=bool(data.get("active", True)),
        )


@dataclass
class WebhookDelivery:
    delivery_id: str
    webhook_id: str
    event_type: str
    status: str
    attempt: int
    delivered_at: str
    status_code: int | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "delivery_id": self.delivery_id,
            "webhook_id": self.webhook_id,
            "event_type": self.event_type,
            "status": self.status,
            "attempt": self.attempt,
            "delivered_at": self.delivered_at,
            "status_code": self.status_code,
            "error": self.error,
        }


def _sign_payload(payload: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _hash_secret(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


class WebhookRegistry:
    """Filesystem-backed webhook registration and delivery log."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._reg_path = self._root / ".venruk" / "store" / "webhooks.json"
        self._log_path = self._root / ".venruk" / "store" / "webhook_deliveries.jsonl"
        self._secrets: dict[str, str] = {}
        self._lock = threading.Lock()

    def register(
        self,
        *,
        tenant_id: str,
        url: str,
        triggers: list[str],
    ) -> tuple[WebhookRegistration, str]:
        import uuid

        secret = secrets.token_hex(32)
        webhook_id = f"wh-{uuid.uuid4().hex[:12]}"
        reg = WebhookRegistration(
            webhook_id=webhook_id,
            tenant_id=tenant_id,
            url=url,
            secret_hash=_hash_secret(secret),
            triggers=tuple(triggers),
            created_at=datetime.now(UTC).isoformat(),
        )
        self._secrets[webhook_id] = secret
        regs = self._load_registrations()
        regs[webhook_id] = reg
        self._save_registrations(regs)
        return reg, secret

    def unregister(self, webhook_id: str) -> bool:
        regs = self._load_registrations()
        if webhook_id not in regs:
            return False
        del regs[webhook_id]
        self._secrets.pop(webhook_id, None)
        self._save_registrations(regs)
        return True

    def list_webhooks(self, tenant_id: str) -> list[WebhookRegistration]:
        return [r for r in self._load_registrations().values() if r.tenant_id == tenant_id and r.active]

    def delivery_logs(self, webhook_id: str, *, limit: int = 50) -> list[WebhookDelivery]:
        if not self._log_path.exists():
            return []
        rows: list[WebhookDelivery] = []
        for line in self._log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if data.get("webhook_id") == webhook_id:
                rows.append(
                    WebhookDelivery(
                        delivery_id=str(data.get("delivery_id", "")),
                        webhook_id=webhook_id,
                        event_type=str(data.get("event_type", "")),
                        status=str(data.get("status", "")),
                        attempt=int(data.get("attempt", 0)),
                        delivered_at=str(data.get("delivered_at", "")),
                        status_code=data.get("status_code"),
                        error=data.get("error"),
                    )
                )
        return list(reversed(rows))[-limit:]

    def deliver(
        self,
        *,
        event_type: str,
        payload: dict[str, Any],
        tenant_id: str | None = None,
    ) -> list[WebhookDelivery]:
        regs = [
            r
            for r in self._load_registrations().values()
            if r.active
            and (tenant_id is None or r.tenant_id == tenant_id)
            and (not r.triggers or event_type in r.triggers)
        ]
        deliveries: list[WebhookDelivery] = []
        for reg in regs:
            secret = self._secrets.get(reg.webhook_id, "")
            delivery = self._deliver_with_retry(reg, payload=payload, event_type=event_type, secret=secret)
            deliveries.append(delivery)
            self._log_delivery(delivery)
        return deliveries

    def _deliver_with_retry(
        self,
        reg: WebhookRegistration,
        *,
        payload: dict[str, Any],
        event_type: str,
        secret: str,
    ) -> WebhookDelivery:
        import uuid

        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        delivery_id = f"dlv-{uuid.uuid4().hex[:12]}"
        last_error: str | None = None
        last_status: int | None = None

        for attempt, delay in enumerate(WEBHOOK_RETRY_DELAYS):
            signature = _sign_payload(body, secret) if secret else "sha256=unsigned"
            try:
                req = urllib.request.Request(
                    reg.url,
                    data=body,
                    headers={
                        "Content-Type": "application/json",
                        "X-Venruk-Signature": signature,
                        "X-Venruk-Event": event_type,
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    last_status = resp.status
                    if 200 <= resp.status < 300:
                        return WebhookDelivery(
                            delivery_id=delivery_id,
                            webhook_id=reg.webhook_id,
                            event_type=event_type,
                            status="delivered",
                            attempt=attempt + 1,
                            delivered_at=datetime.now(UTC).isoformat(),
                            status_code=last_status,
                        )
                    last_error = f"HTTP {resp.status}"
            except Exception as exc:
                last_error = str(exc)[:500]

            if attempt < len(WEBHOOK_RETRY_DELAYS) - 1:
                time.sleep(delay)

        return WebhookDelivery(
            delivery_id=delivery_id,
            webhook_id=reg.webhook_id,
            event_type=event_type,
            status="failed",
            attempt=len(WEBHOOK_RETRY_DELAYS),
            delivered_at=datetime.now(UTC).isoformat(),
            status_code=last_status,
            error=last_error,
        )

    def _log_delivery(self, delivery: WebhookDelivery) -> None:
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(delivery.to_dict()) + "\n")

    def _load_registrations(self) -> dict[str, WebhookRegistration]:
        if not self._reg_path.exists():
            return {}
        try:
            data = json.loads(self._reg_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        return {
            wid: WebhookRegistration.from_dict(payload)
            for wid, payload in data.get("webhooks", {}).items()
        }

    def _save_registrations(self, regs: dict[str, WebhookRegistration]) -> None:
        self._reg_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = {}
        for wid, reg in regs.items():
            entry = reg.to_dict()
            entry["secret_hash"] = reg.secret_hash
            serialized[wid] = entry
        with self._lock:
            self._reg_path.write_text(
                json.dumps({"version": "webhooks.v1", "webhooks": serialized}, indent=2),
                encoding="utf-8",
            )
