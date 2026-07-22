"""P-06 Wave 5 — INTEL Bucket 2 schema wiring (B2-1, B2-2, B2-8)."""

from __future__ import annotations

import json
from dataclasses import dataclass

from venruk.fixes.autonomous import AutonomousRemediationEngine
from venruk.platform.intel_b2 import (
    ATTRIBUTION_SCHEMA,
    EXTERNAL_REF_SCHEMA,
    build_attribution_envelope,
    build_external_ref,
    build_incident_ref,
    build_risk_delta,
    merge_learning_metadata_extensions,
    new_intent_id,
)
from venruk.product.execution.session import SessionRuntime, SessionStore
from venruk.product.knowledge.knowledge_objects import link_knowledge_intent
from venruk.product.knowledge.models import KnowledgeObject
from venruk.product.learning.models import OutcomeRecord
from venruk.product.learning.store import LearningRepository
from venruk.trust.audit import (
    AuditEmitter,
    AuditEvent,
    FilesystemAuditSink,
    audit_event_with_attribution,
)


def test_attribution_envelope_round_trip_on_audit_emit(tmp_path) -> None:
    log_path = tmp_path / "audit.jsonl"
    emitter = AuditEmitter(FilesystemAuditSink(log_path))
    event = audit_event_with_attribution(
        AuditEvent(
            event_type="scan.created",
            actor="user:alice",
            resource_type="scan",
            resource_id="scan-1",
            tenant_id="org-a",
        ),
        actor_type="human",
        actor_id="user:alice",
        task_ref="scan-1",
        trigger="manual",
        tenant_id="org-a",
        repo_id="repo-a",
    )
    emitter.emit(event)
    row = json.loads(log_path.read_text(encoding="utf-8").strip())
    attribution = row["metadata"]["attribution"]
    assert attribution["schema"] == ATTRIBUTION_SCHEMA
    assert attribution["actor_id"] == "user:alice"
    assert attribution["tenant_id"] == "org-a"


def test_execution_session_event_carries_attribution(tmp_path) -> None:
    store = SessionStore(tmp_path)
    runtime = SessionRuntime(store)
    runtime.open(
        repository="org/repo",
        organization="org-a",
        user="alice",
        trigger="manual",
    )
    line = store.events_path.read_text(encoding="utf-8").strip()
    record = json.loads(line)
    attribution = record["payload"]["attribution"]
    assert attribution["schema"] == ATTRIBUTION_SCHEMA
    assert attribution["actor_type"] == "human"
    assert attribution["repo_id"] == "org/repo"


def test_remediation_record_carries_attribution(tmp_path) -> None:
    @dataclass
    class _Finding:
        id: str = "find-1"
        title: str = "SQL injection"
        severity: str = "high"
        effort_band: str = "s"
        confidence: str = "high"
        file_path: str = "src/db/query.py"

    import asyncio

    engine = AutonomousRemediationEngine(tmp_path)
    record = asyncio.run(engine.remediate(_Finding()))
    assert record.attribution is not None
    assert record.attribution["schema"] == ATTRIBUTION_SCHEMA
    assert record.attribution["actor_type"] == "agent"
    saved = json.loads(
        (tmp_path / ".venruk" / "store" / "remediations.jsonl")
        .read_text(encoding="utf-8")
        .strip()
    )
    assert saved["attribution"]["trigger"] == "auto_apply"


def test_outcome_learning_metadata_b2_extensions_round_trip(tmp_path) -> None:
    repo = LearningRepository(tmp_path)
    metadata = merge_learning_metadata_extensions(
        {"event_source": "execution.outcome.recorded", "session_id": "sess-1"},
        risk_delta=build_risk_delta(
            severity_shift="down",
            score_before=0.8,
            score_after=0.3,
            paths=["src/pkg/module.py"],
            rule_ids=["CC-SEC-001"],
        ),
        incident_ref=build_incident_ref(
            incident_id="inc-123",
            source="ci",
            severity="high",
        ),
        paths=["src/pkg/module.py"],
        feedback_channel="execution",
        attribution_run_id="run-abc",
    )
    record = OutcomeRecord.build(
        source="execution",
        organization="org-a",
        execution_ref="sess-1",
        learning_metadata=metadata,
    )
    repo.append_outcome(record)
    loaded = repo.get(record.outcome_id)
    assert loaded is not None
    assert loaded.learning_metadata["risk_delta"]["schema"] == "risk-delta/1.0"
    assert loaded.learning_metadata["incident_ref"]["incident_id"] == "inc-123"
    assert loaded.learning_metadata["feedback_channel"] == "execution"
    assert loaded.learning_metadata["attribution_run_id"] == "run-abc"


def test_outcome_from_execution_event_extracts_attribution() -> None:
    attribution = build_attribution_envelope(
        actor_type="human",
        actor_id="user:bob",
        task_ref="sess-99",
        agent_run_id="run-xyz",
        trigger="manual",
    )
    record = OutcomeRecord.from_execution_event(
        organization_id="org-a",
        metadata={
            "session_id": "sess-99",
            "organization": "org-a",
            "attribution": attribution,
        },
    )
    assert record.learning_metadata["feedback_channel"] == "execution"
    assert record.learning_metadata["attribution_run_id"] == "run-xyz"


def test_knowledge_object_intent_ref_round_trip() -> None:
    external_ref = build_external_ref(
        system="github_issues",
        url="https://github.com/org/repo/issues/123",
        key="123",
        title="Fix auth regression",
    )
    obj = KnowledgeObject.build(
        type="risk",
        title="Auth regression",
        body={"severity": "high"},
        source_snapshot_id="snap-1",
        intent_id=new_intent_id(),
        external_ref=external_ref,
    )
    restored = KnowledgeObject.from_dict(obj.to_dict())
    assert restored.intent_id.startswith("venruk:intent:")
    assert restored.external_ref is not None
    assert restored.external_ref["schema"] == EXTERNAL_REF_SCHEMA
    assert restored.external_ref["system"] == "github_issues"


def test_link_knowledge_intent_assigns_id_when_missing() -> None:
    obj = KnowledgeObject.build(
        type="metric",
        title="Health",
        body={"value": 1.0},
        source_snapshot_id="snap-2",
    )
    linked = link_knowledge_intent(
        obj,
        external_ref=build_external_ref(
            system="linear",
            url="https://linear.app/team/issue/ENG-42",
            key="ENG-42",
        ),
    )
    assert linked.intent_id.startswith("venruk:intent:")
    assert linked.external_ref is not None
    assert linked.external_ref["key"] == "ENG-42"


def test_old_outcome_record_loads_without_b2_fields() -> None:
    legacy = {
        "outcome_id": "out.legacy123",
        "source": "api",
        "execution_ref": "",
        "repository": "",
        "commit": "",
        "branch": "",
        "engineer": "system",
        "organization": "default",
        "issue_type": "",
        "root_cause_ref": "",
        "fix_strategy": "",
        "validation_results": {},
        "confidence_predicted": 0.0,
        "final_outcome": "",
        "learning_metadata": {"legacy": True},
        "recorded_at": "2026-01-01T00:00:00+00:00",
        "state": "ingested",
        "schema_version": "outcome-record/1.0",
    }
    record = OutcomeRecord.from_dict(legacy)
    assert record.intent_id == ""
    assert record.external_ref is None
    assert record.learning_metadata["legacy"] is True
