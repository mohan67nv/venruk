"""INTEL Bucket 2 schema helpers (P-06 Wave 5).

Optional fields only — old records load unchanged.
Authority: docs/PRODUCTION_READINESS/INTEL_B2_SCHEMA_SPEC.md
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

ATTRIBUTION_SCHEMA = "attribution/1.0"
RISK_DELTA_SCHEMA = "risk-delta/1.0"
INCIDENT_REF_SCHEMA = "incident-ref/1.0"
EXTERNAL_REF_SCHEMA = "external-ref/1.0"

ActorType = Literal["human", "agent", "system"]
TriggerType = Literal["manual", "auto_apply", "pr_webhook", "ci_gate", "copilot"]
SeverityShift = Literal["up", "down", "neutral"]
IncidentSource = Literal["pagerduty", "manual", "ci", "postmortem"]
IncidentSeverity = Literal["critical", "high", "medium", "low"]
FeedbackChannel = Literal["execution", "pr", "dashboard", "ci"]
ExternalSystem = Literal["github_issues", "linear", "jira"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def new_agent_run_id() -> str:
    return str(uuid.uuid4())


def new_intent_id() -> str:
    return f"venruk:intent:{uuid.uuid4()}"


def build_attribution_envelope(
    *,
    actor_type: ActorType = "system",
    actor_id: str = "system:venruk",
    actor_display: str = "",
    model_id: str = "",
    model_provider: str = "",
    task_ref: str = "",
    agent_run_id: str = "",
    parent_run_id: str | None = None,
    trigger: TriggerType = "manual",
    policy_verdict_id: str | None = None,
    tenant_id: str = "",
    repo_id: str = "",
    recorded_at: str = "",
    extensions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build attribution/1.0 envelope (INTEL-B2-1)."""
    envelope: dict[str, Any] = {
        "schema": ATTRIBUTION_SCHEMA,
        "actor_type": actor_type,
        "actor_id": actor_id,
        "task_ref": task_ref,
        "agent_run_id": agent_run_id or new_agent_run_id(),
        "parent_run_id": parent_run_id,
        "trigger": trigger,
        "policy_verdict_id": policy_verdict_id,
        "tenant_id": tenant_id,
        "repo_id": repo_id,
        "recorded_at": recorded_at or _now_iso(),
        "extensions": dict(extensions or {}),
    }
    if actor_display:
        envelope["actor_display"] = actor_display
    if model_id:
        envelope["model_id"] = model_id
    if model_provider:
        envelope["model_provider"] = model_provider
    return envelope


def attach_attribution(
    metadata: dict[str, Any],
    attribution: dict[str, Any],
) -> dict[str, Any]:
    """Attach attribution envelope under metadata['attribution']."""
    merged = dict(metadata)
    merged["attribution"] = attribution
    return merged


def build_risk_delta(
    *,
    severity_shift: SeverityShift = "neutral",
    score_before: float = 0.0,
    score_after: float = 0.0,
    paths: list[str] | tuple[str, ...] | None = None,
    rule_ids: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Build risk-delta/1.0 block for learning_metadata (INTEL-B2-2)."""
    return {
        "schema": RISK_DELTA_SCHEMA,
        "severity_shift": severity_shift,
        "score_before": score_before,
        "score_after": score_after,
        "paths": list(paths or ()),
        "rule_ids": list(rule_ids or ()),
    }


def build_incident_ref(
    *,
    incident_id: str,
    source: IncidentSource = "manual",
    occurred_at: str = "",
    severity: IncidentSeverity = "medium",
) -> dict[str, Any]:
    """Build incident-ref/1.0 block for learning_metadata (INTEL-B2-2)."""
    return {
        "schema": INCIDENT_REF_SCHEMA,
        "incident_id": incident_id,
        "source": source,
        "occurred_at": occurred_at or _now_iso(),
        "severity": severity,
    }


def merge_learning_metadata_extensions(
    base: dict[str, Any],
    *,
    risk_delta: dict[str, Any] | None = None,
    incident_ref: dict[str, Any] | None = None,
    paths: list[str] | tuple[str, ...] | None = None,
    feedback_channel: FeedbackChannel | None = None,
    attribution_run_id: str = "",
) -> dict[str, Any]:
    """Extend learning_metadata without breaking existing keys (INTEL-B2-2)."""
    merged = dict(base)
    if risk_delta is not None:
        merged["risk_delta"] = risk_delta
    if incident_ref is not None:
        merged["incident_ref"] = incident_ref
    if paths is not None:
        merged["paths"] = list(paths)
    if feedback_channel is not None:
        merged["feedback_channel"] = feedback_channel
    if attribution_run_id:
        merged["attribution_run_id"] = attribution_run_id
    return merged


def build_external_ref(
    *,
    system: ExternalSystem,
    url: str,
    key: str = "",
    title: str = "",
    linked_at: str = "",
) -> dict[str, Any]:
    """Build external-ref/1.0 block (INTEL-B2-8)."""
    ref: dict[str, Any] = {
        "schema": EXTERNAL_REF_SCHEMA,
        "system": system,
        "url": url,
        "linked_at": linked_at or _now_iso(),
    }
    if key:
        ref["key"] = key
    if title:
        ref["title"] = title
    return ref


def attribution_from_payload(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Extract attribution envelope from event or metadata payload."""
    direct = payload.get("attribution")
    if isinstance(direct, dict) and direct.get("schema") == ATTRIBUTION_SCHEMA:
        return direct
    meta = payload.get("metadata")
    if isinstance(meta, dict):
        nested = meta.get("attribution")
        if isinstance(nested, dict) and nested.get("schema") == ATTRIBUTION_SCHEMA:
            return nested
    return None
