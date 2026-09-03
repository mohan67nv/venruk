"""Knowledge Repository — versioned artifact store (EKPP §11, K1).

Persists Knowledge Objects to ``.venruk/knowledge/knowledge_objects.jsonl``
(additive, latest record per object_id wins). Events append to
``.venruk/knowledge/knowledge_events.jsonl``.
"""
from __future__ import annotations

import json
import threading
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.product.knowledge.models import Blueprint, EngineeringPassport, EngineeringReport, KnowledgeObject, PublicationManifest

OBJECTS_FILENAME = "knowledge_objects.jsonl"
BLUEPRINTS_FILENAME = "blueprints.jsonl"
REPORTS_FILENAME = "reports.jsonl"
PASSPORTS_FILENAME = "passports.jsonl"
MANIFESTS_FILENAME = "publication_manifests.jsonl"
EVENTS_FILENAME = "knowledge_events.jsonl"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class KnowledgeRepository:
    """Append-friendly JSONL store for Knowledge Objects."""

    def __init__(self, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()
        self._knowledge_dir = self._root / ".venruk" / "knowledge"
        self._objects_path = self._knowledge_dir / OBJECTS_FILENAME
        self._blueprints_path = self._knowledge_dir / BLUEPRINTS_FILENAME
        self._reports_path = self._knowledge_dir / REPORTS_FILENAME
        self._passports_path = self._knowledge_dir / PASSPORTS_FILENAME
        self._manifests_path = self._knowledge_dir / MANIFESTS_FILENAME
        self._events_path = self._knowledge_dir / EVENTS_FILENAME
        self._lock = threading.Lock()

    @property
    def knowledge_dir(self) -> Path:
        return self._knowledge_dir

    @property
    def objects_path(self) -> Path:
        return self._objects_path

    @property
    def blueprints_path(self) -> Path:
        return self._blueprints_path

    @property
    def reports_path(self) -> Path:
        return self._reports_path

    @property
    def passports_path(self) -> Path:
        return self._passports_path

    @property
    def manifests_path(self) -> Path:
        return self._manifests_path

    @property
    def events_path(self) -> Path:
        return self._events_path

    def save(self, obj: KnowledgeObject) -> None:
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._objects_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(obj.to_dict(), default=str) + "\n")

    def get(self, object_id: str) -> KnowledgeObject | None:
        latest: dict[str, Any] | None = None
        if not self._objects_path.exists():
            return None
        with self._objects_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("object_id") == object_id:
                    latest = record
        return KnowledgeObject.from_dict(latest) if latest else None

    def list_all(self) -> list[KnowledgeObject]:
        latest_by_id: dict[str, dict[str, Any]] = {}
        if not self._objects_path.exists():
            return []
        with self._objects_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                oid = record.get("object_id")
                if oid:
                    latest_by_id[str(oid)] = record
        return [KnowledgeObject.from_dict(r) for r in latest_by_id.values()]

    def query(
        self,
        *,
        type: str | None = None,
        snapshot_id: str | None = None,
        include_stale: bool = True,
    ) -> list[KnowledgeObject]:
        objects = self.list_all()
        result: list[KnowledgeObject] = []
        for obj in objects:
            if type is not None and obj.type != type:
                continue
            if snapshot_id is not None and obj.source_snapshot_id != snapshot_id:
                continue
            if not include_stale and obj.stale:
                continue
            result.append(obj)
        return sorted(result, key=lambda o: (o.type, o.title))

    def stale_objects(self) -> list[KnowledgeObject]:
        return [obj for obj in self.list_all() if obj.stale]

    def mark_object_stale(self, object_id: str, *, reason: str) -> bool:
        obj = self.get(object_id)
        if obj is None or obj.stale:
            return False
        stale = replace(obj, stale=True)
        self.save(stale)
        self.emit_event(
            "knowledge.object.stale",
            {"object_id": object_id, "reason": reason},
        )
        return True

    def mark_stale_for_snapshot_drift(self, current_snapshot_id: str) -> int:
        """Mark active objects from an older snapshot as stale (hash-diff proxy)."""
        marked = 0
        for obj in self.list_all():
            if obj.stale:
                continue
            if obj.source_snapshot_id and obj.source_snapshot_id != current_snapshot_id:
                self.mark_object_stale(obj.object_id, reason="snapshot_drift")
                marked += 1
        return marked

    def upsert_fresh(self, obj: KnowledgeObject) -> tuple[KnowledgeObject, str]:
        """Save object; mark prior version stale when content_hash drifts."""
        existing = self.get(obj.object_id)
        event_type = "knowledge.object.created"
        to_save = obj
        if existing is not None:
            if existing.content_hash == obj.content_hash and not existing.stale:
                return existing, "unchanged"
            if not existing.stale:
                stale = replace(existing, stale=True)
                self.save(stale)
                self.emit_event(
                    "knowledge.object.stale",
                    {"object_id": existing.object_id, "reason": "hash_drift"},
                )
            to_save = obj if obj.version > existing.version else obj.with_version_bump()
            if existing.stale and existing.content_hash == obj.content_hash:
                to_save = replace(existing, stale=False)
            event_type = "knowledge.object.refreshed"
        self.save(to_save)
        self.emit_event(
            event_type,
            {
                "object_id": to_save.object_id,
                "type": to_save.type,
                "version": to_save.version,
                "snapshot_id": to_save.source_snapshot_id,
            },
        )
        return to_save, event_type

    def emit_event(self, event_type: str, payload: dict[str, Any]) -> None:
        record = {
            "event_type": event_type,
            "timestamp": _now_iso(),
            "payload": payload,
        }
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._events_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")

    def coverage(self) -> dict[str, Any]:
        objects = self.list_all()
        active = [o for o in objects if not o.stale]
        by_type: dict[str, int] = {}
        for obj in active:
            by_type[obj.type] = by_type.get(obj.type, 0) + 1
        fresh_n = len([o for o in active if not o.stale])
        stale_n = len([o for o in objects if o.stale])
        total = len(active)
        freshness_pct = round((fresh_n / total * 100), 1) if total else 100.0
        return {
            "object_count": total,
            "stale_count": stale_n,
            "by_type": by_type,
            "freshness_pct": freshness_pct,
            "types_covered": len(by_type),
            "types_expected": 9,
        }

    # ── Blueprints (K2) ───────────────────────────────────────────────────────

    def save_blueprint(self, blueprint: Blueprint) -> None:
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._blueprints_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(blueprint.to_dict(), default=str) + "\n")

    def get_blueprint(self, blueprint_id: str) -> Blueprint | None:
        latest: dict[str, Any] | None = None
        if not self._blueprints_path.exists():
            return None
        with self._blueprints_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("blueprint_id") == blueprint_id:
                    latest = record
        return Blueprint.from_dict(latest) if latest else None

    def list_blueprints(self, *, kind: str | None = None) -> list[Blueprint]:
        latest_by_id: dict[str, dict[str, Any]] = {}
        if not self._blueprints_path.exists():
            return []
        with self._blueprints_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                bid = record.get("blueprint_id")
                if bid:
                    latest_by_id[str(bid)] = record
        blueprints = [Blueprint.from_dict(r) for r in latest_by_id.values()]
        if kind is not None:
            blueprints = [b for b in blueprints if b.kind == kind]
        return sorted(blueprints, key=lambda b: (b.kind, b.generated_at))

    def publish_blueprint(self, blueprint: Blueprint) -> Blueprint:
        """Persist blueprint and emit publication event."""
        self.save_blueprint(blueprint)
        self.emit_event(
            "knowledge.blueprint.published",
            {
                "blueprint_id": blueprint.blueprint_id,
                "kind": blueprint.kind,
                "targets": ["markdown", "html"],
                "content_hash": blueprint.content_hash,
            },
        )
        return blueprint

    # ── Reports (K3) ──────────────────────────────────────────────────────────

    def save_report(self, report: EngineeringReport) -> None:
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._reports_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(report.to_dict(), default=str) + "\n")

    def get_report(self, report_id: str) -> EngineeringReport | None:
        latest: dict[str, Any] | None = None
        if not self._reports_path.exists():
            return None
        with self._reports_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("report_id") == report_id:
                    latest = record
        return EngineeringReport.from_dict(latest) if latest else None

    def list_reports(self, *, kind: str | None = None) -> list[EngineeringReport]:
        latest_by_id: dict[str, dict[str, Any]] = {}
        if not self._reports_path.exists():
            return []
        with self._reports_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                rid = record.get("report_id")
                if rid:
                    latest_by_id[str(rid)] = record
        reports = [EngineeringReport.from_dict(r) for r in latest_by_id.values()]
        if kind is not None:
            reports = [r for r in reports if r.kind == kind]
        return sorted(reports, key=lambda r: (r.kind, r.generated_at))

    def publish_report(self, report: EngineeringReport) -> EngineeringReport:
        self.save_report(report)
        self.emit_event(
            "knowledge.report.published",
            {
                "report_id": report.report_id,
                "kind": report.kind,
                "audience": report.audience,
                "targets": ["markdown", "html"],
            },
        )
        return report

    # ── Passports (K4) ────────────────────────────────────────────────────────

    def save_passport(self, passport: EngineeringPassport) -> None:
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._passports_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(passport.to_dict(), default=str) + "\n")

    def get_passport(self, repo_id: str) -> EngineeringPassport | None:
        latest: dict[str, Any] | None = None
        if not self._passports_path.exists():
            return None
        with self._passports_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("repo_id") == repo_id:
                    latest = record
        return EngineeringPassport.from_dict(latest) if latest else None

    def publish_passport(self, passport: EngineeringPassport) -> EngineeringPassport:
        existing = self.get_passport(passport.repo_id)
        version = (existing.version + 1) if existing else 1
        to_save = EngineeringPassport.build(
            repo_id=passport.repo_id,
            identity=passport.identity,
            source_snapshot_id=passport.source_snapshot_id,
            dna=passport.dna,
            stack=passport.stack,
            architecture=passport.architecture,
            capabilities=passport.capabilities,
            timeline=passport.timeline,
            ownership=passport.ownership,
            health=passport.health,
            risk=passport.risk,
            version=version,
        )
        self.save_passport(to_save)
        self.emit_event(
            "knowledge.passport.updated",
            {"repo_id": to_save.repo_id, "version": to_save.version},
        )
        return to_save

    # ── Publication manifests (K5) ────────────────────────────────────────────

    def save_manifest(self, manifest: PublicationManifest) -> None:
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._manifests_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(manifest.to_dict(), default=str) + "\n")

    def get_manifest(self, manifest_id: str) -> PublicationManifest | None:
        latest: dict[str, Any] | None = None
        if not self._manifests_path.exists():
            return None
        with self._manifests_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("manifest_id") == manifest_id:
                    latest = record
        return PublicationManifest.from_dict(latest) if latest else None

    def list_manifests(
        self, *, artifact_id: str | None = None, artifact_kind: str | None = None
    ) -> list[PublicationManifest]:
        latest_by_id: dict[str, dict[str, Any]] = {}
        if not self._manifests_path.exists():
            return []
        with self._manifests_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                mid = record.get("manifest_id")
                if mid:
                    latest_by_id[str(mid)] = record
        manifests = [PublicationManifest.from_dict(r) for r in latest_by_id.values()]
        if artifact_id is not None:
            manifests = [m for m in manifests if m.artifact_id == artifact_id]
        if artifact_kind is not None:
            manifests = [m for m in manifests if m.artifact_kind == artifact_kind]
        return sorted(manifests, key=lambda m: m.published_at)

    def publish_manifest(self, manifest: PublicationManifest) -> PublicationManifest:
        """Atomically persist manifest after export files are written."""
        with self._lock:
            self._knowledge_dir.mkdir(parents=True, exist_ok=True)
            with self._manifests_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(manifest.to_dict(), default=str) + "\n")
        self.emit_event(
            "knowledge.publication.completed",
            {
                "manifest_id": manifest.manifest_id,
                "artifact_id": manifest.artifact_id,
                "artifact_kind": manifest.artifact_kind,
                "targets": list(manifest.targets),
                "failed_targets": list(manifest.failed_targets),
            },
        )
        return manifest
