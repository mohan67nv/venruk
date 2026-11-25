"""EKPP DTOs — Engineering Knowledge Publishing Program primitives (§15).

Product Primitive vocabulary from ``08_PRODUCT_PRIMITIVES.md``: Knowledge Object,
Blueprint, Engineering Report, Engineering Passport, Publication Manifest.

Versioned schemas follow the product route convention
(``{"status": "ok", "schema": "<dto>/1.0", ...}``).
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

KNOWLEDGE_OBJECT_VERSION = "knowledge-object/1.0"
BLUEPRINT_VERSION = "blueprint/1.0"
ENGINEERING_REPORT_VERSION = "engineering-report/1.0"
ENGINEERING_PASSPORT_VERSION = "engineering-passport/1.0"
PUBLICATION_MANIFEST_VERSION = "publication-manifest/1.0"

OBJECT_TYPES: tuple[str, ...] = (
    "component",
    "capability",
    "decision",
    "risk",
    "debt",
    "ownership",
    "timeline_entry",
    "metric",
    "evidence",
)

OBJECT_STATES: tuple[str, ...] = ("fresh", "stale", "refreshed", "retired")

BLUEPRINT_KINDS: tuple[str, ...] = (
    "architecture",
    "security",
    "dependency",
    "deployment",
    "migration",
)

REPORT_KINDS: tuple[str, ...] = (
    "engineering",
    "cto",
    "executive",
    "technical_debt",
    "due_diligence",
)

REPORT_AUDIENCES: tuple[str, ...] = (
    "engineering",
    "cto",
    "executive",
    "investor",
)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _det_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]
    return f"{prefix}.{digest}"


def content_hash(body: dict[str, Any]) -> str:
    """Stable SHA-256 over canonical JSON body (§15 content_hash)."""
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


@dataclass(frozen=True)
class KnowledgeObject:
    """Versioned, evidence-grounded knowledge artifact (§15)."""

    object_id: str
    type: str
    title: str
    body: dict[str, Any]
    evidence_refs: tuple[str, ...]
    confidence: float
    version: int
    source_snapshot_id: str
    content_hash: str
    created_at: str = field(default_factory=_now_iso)
    stale: bool = False
    schema_version: str = KNOWLEDGE_OBJECT_VERSION
    intent_id: str = ""
    external_ref: dict[str, Any] | None = None

    @classmethod
    def build(
        cls,
        *,
        type: str,
        title: str,
        body: dict[str, Any],
        source_snapshot_id: str,
        evidence_refs: tuple[str, ...] = (),
        confidence: float = 1.0,
        version: int = 1,
        object_id: str = "",
        intent_id: str = "",
        external_ref: dict[str, Any] | None = None,
    ) -> KnowledgeObject:
        if type not in OBJECT_TYPES:
            raise ValueError(f"Unknown knowledge object type: {type}")
        oid = object_id or _det_id("kobj", type, source_snapshot_id, title)
        chash = content_hash(body)
        return cls(
            object_id=oid,
            type=type,
            title=title,
            body=body,
            evidence_refs=evidence_refs,
            confidence=confidence,
            version=version,
            source_snapshot_id=source_snapshot_id,
            content_hash=chash,
            intent_id=intent_id,
            external_ref=dict(external_ref) if external_ref else None,
        )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "object_id": self.object_id,
            "type": self.type,
            "title": self.title,
            "body": dict(self.body),
            "evidence_refs": list(self.evidence_refs),
            "confidence": self.confidence,
            "version": self.version,
            "source_snapshot_id": self.source_snapshot_id,
            "content_hash": self.content_hash,
            "created_at": self.created_at,
            "stale": self.stale,
            "version_schema": self.schema_version,
        }
        if self.intent_id:
            payload["intent_id"] = self.intent_id
        if self.external_ref is not None:
            payload["external_ref"] = dict(self.external_ref)
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> KnowledgeObject:
        external = data.get("external_ref")
        return cls(
            object_id=str(data["object_id"]),
            type=str(data["type"]),
            title=str(data.get("title", "")),
            body=dict(data.get("body", {})),
            evidence_refs=tuple(data.get("evidence_refs", ())),
            confidence=float(data.get("confidence", 1.0)),
            version=int(data.get("version", 1)),
            source_snapshot_id=str(data.get("source_snapshot_id", "")),
            content_hash=str(data.get("content_hash", "")),
            created_at=str(data.get("created_at", "")),
            stale=bool(data.get("stale", False)),
            schema_version=str(data.get("version_schema", KNOWLEDGE_OBJECT_VERSION)),
            intent_id=str(data.get("intent_id", "")),
            external_ref=dict(external) if isinstance(external, dict) else None,
        )

    def with_version_bump(self, *, body: dict[str, Any] | None = None) -> KnowledgeObject:
        """Produce refreshed object when content drifts (§16)."""
        new_body = body if body is not None else self.body
        return KnowledgeObject.build(
            type=self.type,
            title=self.title,
            body=new_body,
            source_snapshot_id=self.source_snapshot_id,
            evidence_refs=self.evidence_refs,
            confidence=self.confidence,
            version=self.version + 1,
            object_id=self.object_id,
        )


@dataclass(frozen=True)
class Blueprint:
    """Composed blueprint from Knowledge Objects (§15 — K2)."""

    blueprint_id: str
    kind: str
    title: str
    object_ids: tuple[str, ...]
    source_snapshot_id: str = ""
    sections: tuple[dict[str, Any], ...] = ()
    diagrams: tuple[dict[str, Any], ...] = ()
    version: int = 1
    content_hash: str = ""
    generated_at: str = field(default_factory=_now_iso)
    schema_version: str = BLUEPRINT_VERSION

    @classmethod
    def build(
        cls,
        *,
        kind: str,
        title: str,
        object_ids: tuple[str, ...],
        source_snapshot_id: str,
        sections: tuple[dict[str, Any], ...] = (),
        diagrams: tuple[dict[str, Any], ...] = (),
        version: int = 1,
        blueprint_id: str = "",
    ) -> Blueprint:
        if kind not in BLUEPRINT_KINDS:
            raise ValueError(f"Unknown blueprint kind: {kind}")
        bid = blueprint_id or _det_id("bp", kind, source_snapshot_id)
        body = {
            "kind": kind,
            "object_ids": list(object_ids),
            "sections": [dict(s) for s in sections],
            "diagrams": [dict(d) for d in diagrams],
        }
        chash = content_hash(body)
        return cls(
            blueprint_id=bid,
            kind=kind,
            title=title,
            object_ids=object_ids,
            source_snapshot_id=source_snapshot_id,
            sections=sections,
            diagrams=diagrams,
            version=version,
            content_hash=chash,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "blueprint_id": self.blueprint_id,
            "kind": self.kind,
            "title": self.title,
            "object_ids": list(self.object_ids),
            "source_snapshot_id": self.source_snapshot_id,
            "sections": [dict(s) for s in self.sections],
            "diagrams": [dict(d) for d in self.diagrams],
            "version": self.version,
            "content_hash": self.content_hash,
            "generated_at": self.generated_at,
            "version_schema": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Blueprint:
        return cls(
            blueprint_id=str(data["blueprint_id"]),
            kind=str(data["kind"]),
            title=str(data.get("title", "")),
            object_ids=tuple(data.get("object_ids", ())),
            source_snapshot_id=str(data.get("source_snapshot_id", "")),
            sections=tuple(dict(s) for s in data.get("sections", ())),
            diagrams=tuple(dict(d) for d in data.get("diagrams", ())),
            version=int(data.get("version", 1)),
            content_hash=str(data.get("content_hash", "")),
            generated_at=str(data.get("generated_at", "")),
            schema_version=str(data.get("version_schema", BLUEPRINT_VERSION)),
        )

    def manifest(self) -> dict[str, Any]:
        """Publication manifest summary for API consumers."""
        return {
            "artifact_id": self.blueprint_id,
            "artifact_kind": "blueprint",
            "kind": self.kind,
            "content_hash": self.content_hash,
            "object_count": len(self.object_ids),
            "section_count": len(self.sections),
            "diagram_count": len(self.diagrams),
            "version": self.version,
            "generated_at": self.generated_at,
        }


@dataclass(frozen=True)
class EngineeringReport:
    """Audience-specific engineering report (§15 — K3)."""

    report_id: str
    kind: str
    audience: str
    source_snapshot_id: str = ""
    sections: tuple[dict[str, Any], ...] = ()
    narrative_refs: tuple[str, ...] = ()
    metrics: dict[str, Any] = field(default_factory=dict)
    version: int = 1
    generated_at: str = field(default_factory=_now_iso)
    schema_version: str = ENGINEERING_REPORT_VERSION

    @classmethod
    def build(
        cls,
        *,
        kind: str,
        audience: str,
        source_snapshot_id: str,
        sections: tuple[dict[str, Any], ...] = (),
        narrative_refs: tuple[str, ...] = (),
        metrics: dict[str, Any] | None = None,
        version: int = 1,
        report_id: str = "",
    ) -> EngineeringReport:
        if kind not in REPORT_KINDS:
            raise ValueError(f"Unknown report kind: {kind}")
        if audience not in REPORT_AUDIENCES:
            raise ValueError(f"Unknown report audience: {audience}")
        rid = report_id or _det_id("rpt", kind, audience, source_snapshot_id)
        return cls(
            report_id=rid,
            kind=kind,
            audience=audience,
            source_snapshot_id=source_snapshot_id,
            sections=sections,
            narrative_refs=narrative_refs,
            metrics=dict(metrics or {}),
            version=version,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "kind": self.kind,
            "audience": self.audience,
            "source_snapshot_id": self.source_snapshot_id,
            "sections": [dict(s) for s in self.sections],
            "narrative_refs": list(self.narrative_refs),
            "metrics": dict(self.metrics),
            "version": self.version,
            "generated_at": self.generated_at,
            "version_schema": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EngineeringReport:
        return cls(
            report_id=str(data["report_id"]),
            kind=str(data["kind"]),
            audience=str(data["audience"]),
            source_snapshot_id=str(data.get("source_snapshot_id", "")),
            sections=tuple(dict(s) for s in data.get("sections", ())),
            narrative_refs=tuple(data.get("narrative_refs", ())),
            metrics=dict(data.get("metrics", {})),
            version=int(data.get("version", 1)),
            generated_at=str(data.get("generated_at", "")),
            schema_version=str(data.get("version_schema", ENGINEERING_REPORT_VERSION)),
        )

    def manifest(self) -> dict[str, Any]:
        return {
            "artifact_id": self.report_id,
            "artifact_kind": "report",
            "kind": self.kind,
            "audience": self.audience,
            "section_count": len(self.sections),
            "narrative_refs": list(self.narrative_refs),
            "version": self.version,
            "generated_at": self.generated_at,
        }


@dataclass(frozen=True)
class EngineeringPassport:
    """Repository passport — PC-01 identity embedded (§15 — K4)."""

    repo_id: str
    identity: dict[str, Any]
    source_snapshot_id: str = ""
    dna: dict[str, Any] = field(default_factory=dict)
    stack: tuple[str, ...] = ()
    architecture: dict[str, Any] = field(default_factory=dict)
    capabilities: tuple[dict[str, Any], ...] = ()
    timeline: tuple[dict[str, Any], ...] = ()
    ownership: dict[str, Any] = field(default_factory=dict)
    health: dict[str, Any] = field(default_factory=dict)
    risk: dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""
    attribution: dict[str, Any] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)
    policy_evidence: tuple[dict[str, Any], ...] = ()
    version: int = 1
    generated_at: str = field(default_factory=_now_iso)
    schema_version: str = ENGINEERING_PASSPORT_VERSION

    @classmethod
    def build(
        cls,
        *,
        repo_id: str,
        identity: dict[str, Any],
        source_snapshot_id: str,
        dna: dict[str, Any] | None = None,
        stack: tuple[str, ...] = (),
        architecture: dict[str, Any] | None = None,
        capabilities: tuple[dict[str, Any], ...] = (),
        timeline: tuple[dict[str, Any], ...] = (),
        ownership: dict[str, Any] | None = None,
        health: dict[str, Any] | None = None,
        risk: dict[str, Any] | None = None,
        content_hash: str = "",
        attribution: dict[str, Any] | None = None,
        provenance: dict[str, Any] | None = None,
        policy_evidence: tuple[dict[str, Any], ...] = (),
        version: int = 1,
    ) -> EngineeringPassport:
        return cls(
            repo_id=repo_id,
            identity=dict(identity),
            source_snapshot_id=source_snapshot_id,
            dna=dict(dna or {}),
            stack=stack,
            architecture=dict(architecture or {}),
            capabilities=capabilities,
            timeline=timeline,
            ownership=dict(ownership or {}),
            health=dict(health or {}),
            risk=dict(risk or {}),
            content_hash=content_hash,
            attribution=dict(attribution or {}),
            provenance=dict(provenance or {}),
            policy_evidence=policy_evidence,
            version=version,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_id": self.repo_id,
            "identity": dict(self.identity),
            "source_snapshot_id": self.source_snapshot_id,
            "dna": dict(self.dna),
            "stack": list(self.stack),
            "architecture": dict(self.architecture),
            "capabilities": [dict(c) for c in self.capabilities],
            "timeline": [dict(t) for t in self.timeline],
            "ownership": dict(self.ownership),
            "health": dict(self.health),
            "risk": dict(self.risk),
            "content_hash": self.content_hash,
            "attribution": dict(self.attribution),
            "provenance": dict(self.provenance),
            "policy_evidence": [dict(item) for item in self.policy_evidence],
            "version": self.version,
            "generated_at": self.generated_at,
            "version_schema": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EngineeringPassport:
        return cls(
            repo_id=str(data["repo_id"]),
            identity=dict(data.get("identity", {})),
            source_snapshot_id=str(data.get("source_snapshot_id", "")),
            dna=dict(data.get("dna", {})),
            stack=tuple(data.get("stack", ())),
            architecture=dict(data.get("architecture", {})),
            capabilities=tuple(dict(c) for c in data.get("capabilities", ())),
            timeline=tuple(dict(t) for t in data.get("timeline", ())),
            ownership=dict(data.get("ownership", {})),
            health=dict(data.get("health", {})),
            risk=dict(data.get("risk", {})),
            content_hash=str(data.get("content_hash", "")),
            attribution=dict(data.get("attribution", {})),
            provenance=dict(data.get("provenance", {})),
            policy_evidence=tuple(dict(item) for item in data.get("policy_evidence", ())),
            version=int(data.get("version", 1)),
            generated_at=str(data.get("generated_at", "")),
            schema_version=str(data.get("version_schema", ENGINEERING_PASSPORT_VERSION)),
        )


@dataclass(frozen=True)
class PublicationManifest:
    """Immutable publication record (§15 — K5)."""

    artifact_id: str
    artifact_kind: str
    targets: tuple[str, ...]
    formats: tuple[str, ...]
    content_hash: str
    manifest_id: str = ""
    exports: dict[str, str] = field(default_factory=dict)
    failed_targets: tuple[str, ...] = ()
    published_at: str = field(default_factory=_now_iso)
    publisher: str = "system"
    schema_version: str = PUBLICATION_MANIFEST_VERSION

    @classmethod
    def build(
        cls,
        *,
        artifact_id: str,
        artifact_kind: str,
        targets: tuple[str, ...],
        formats: tuple[str, ...],
        content_hash: str,
        exports: dict[str, str] | None = None,
        failed_targets: tuple[str, ...] = (),
        publisher: str = "system",
        manifest_id: str = "",
    ) -> PublicationManifest:
        return cls(
            manifest_id=manifest_id or new_manifest_id(),
            artifact_id=artifact_id,
            artifact_kind=artifact_kind,
            targets=targets,
            formats=formats,
            content_hash=content_hash,
            exports=dict(exports or {}),
            failed_targets=failed_targets,
            publisher=publisher,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest_id": self.manifest_id,
            "artifact_id": self.artifact_id,
            "artifact_kind": self.artifact_kind,
            "targets": list(self.targets),
            "formats": list(self.formats),
            "content_hash": self.content_hash,
            "exports": dict(self.exports),
            "failed_targets": list(self.failed_targets),
            "published_at": self.published_at,
            "publisher": self.publisher,
            "version_schema": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PublicationManifest:
        return cls(
            manifest_id=str(data.get("manifest_id", "")),
            artifact_id=str(data["artifact_id"]),
            artifact_kind=str(data["artifact_kind"]),
            targets=tuple(data.get("targets", ())),
            formats=tuple(data.get("formats", ())),
            content_hash=str(data.get("content_hash", "")),
            exports=dict(data.get("exports", {})),
            failed_targets=tuple(data.get("failed_targets", ())),
            published_at=str(data.get("published_at", "")),
            publisher=str(data.get("publisher", "system")),
            schema_version=str(data.get("version_schema", PUBLICATION_MANIFEST_VERSION)),
        )


def new_manifest_id() -> str:
    return f"pub.{uuid.uuid4().hex[:12]}"
