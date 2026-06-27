"""Outcome webhooks — Gen5 audit + Gen3 outcomes to external systems (W-E4)."""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class OutcomeWebhookConfig:
    """Webhook targets from deployment config."""

    slack_url: str = ""
    pagerduty_url: str = ""
    generic_urls: tuple[str, ...] = ()


@dataclass
class OutcomeEvent:
    event_type: str
    action_id: str = ""
    tenant_id: str = "default"
    payload: dict[str, Any] = field(default_factory=dict)


class OutcomeWebhookEmitter:
    """Emit outcome events to configured webhooks (composition only)."""

    def __init__(
        self,
        config: OutcomeWebhookConfig | None = None,
        *,
        http_post: Callable[[str, bytes, dict[str, str]], None] | None = None,
    ) -> None:
        self._config = config or OutcomeWebhookConfig()
        self._http_post = http_post or self._default_post

    def emit(self, event: OutcomeEvent) -> list[str]:
        """Deliver event to all configured targets. Returns delivery log."""
        body = json.dumps(
            {
                "event_type": event.event_type,
                "action_id": event.action_id,
                "tenant_id": event.tenant_id,
                "payload": event.payload,
            }
        ).encode()
        headers = {"Content-Type": "application/json"}
        delivered: list[str] = []

        if self._config.slack_url:
            self._safe_post(self._config.slack_url, body, headers, delivered, "slack")

        if self._config.pagerduty_url:
            self._safe_post(
                self._config.pagerduty_url, body, headers, delivered, "pagerduty"
            )

        for url in self._config.generic_urls:
            self._safe_post(url, body, headers, delivered, "generic")

        return delivered

    def emit_from_audit_record(self, record: dict[str, Any]) -> list[str]:
        """Emit from AutonomousEngine audit JSONL tail record."""
        return self.emit(
            OutcomeEvent(
                event_type=str(record.get("event_type", "action.executed")),
                action_id=str(record.get("resource_id", "")),
                tenant_id=str(record.get("tenant_id", "default")),
                payload=record,
            )
        )

    def _safe_post(
        self,
        url: str,
        body: bytes,
        headers: dict[str, str],
        delivered: list[str],
        label: str,
    ) -> None:
        try:
            self._http_post(url, body, headers)
            delivered.append(f"{label}:ok")
        except Exception as exc:
            delivered.append(f"{label}:error:{exc}")

    @staticmethod
    def _default_post(url: str, body: bytes, headers: dict[str, str]) -> None:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=10):
            pass


def load_webhook_config_from_deployment(deployment: Any) -> OutcomeWebhookConfig:
    """Build webhook config from DeploymentConfig.outcomes_webhooks."""
    hooks = getattr(deployment, "outcomes_webhooks", None) or {}
    if hasattr(hooks, "model_dump"):
        hooks = hooks.model_dump()
    generic = hooks.get("generic_urls") or hooks.get("urls") or []
    return OutcomeWebhookConfig(
        slack_url=str(hooks.get("slack_url", "") or ""),
        pagerduty_url=str(hooks.get("pagerduty_url", "") or ""),
        generic_urls=tuple(str(u) for u in generic if u),
    )
