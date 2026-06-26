"""Outcome webhook emitter tests (W-E4)."""
from __future__ import annotations

from venruk.integrations.outcomes import OutcomeEvent, OutcomeWebhookEmitter, OutcomeWebhookConfig


def test_emit_delivers_to_configured_targets() -> None:
    posts: list[str] = []

    def fake_post(url: str, body: bytes, headers: dict) -> None:
        posts.append(url)

    emitter = OutcomeWebhookEmitter(
        OutcomeWebhookConfig(slack_url="https://hooks.slack.test/x", generic_urls=("https://example.com/hook",)),
        http_post=fake_post,
    )
    delivered = emitter.emit(
        OutcomeEvent(event_type="action.executed", action_id="a1", payload={"ok": True})
    )
    assert len(posts) == 2
    assert any("slack" in d for d in delivered)


def test_emit_from_audit_record() -> None:
    posts: list[str] = []

    def fake_post(url: str, body: bytes, headers: dict) -> None:
        posts.append(url)

    emitter = OutcomeWebhookEmitter(
        OutcomeWebhookConfig(pagerduty_url="https://events.pagerduty.test"),
        http_post=fake_post,
    )
    emitter.emit_from_audit_record(
        {"event_type": "action.executed", "resource_id": "act-1", "tenant_id": "t1"}
    )
    assert posts
