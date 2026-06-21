"""Advisory feed enrichment — MRP-10 / ENT ES6."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AdvisoryRecord:
    advisory_id: str
    package: str
    version: str
    severity: str
    source: str
    summary: str
    references: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "advisory_id": self.advisory_id,
            "package": self.package,
            "version": self.version,
            "severity": self.severity,
            "source": self.source,
            "summary": self.summary,
            "references": list(self.references),
        }


class AdvisoryEnricher:
    """Merge OSV records with optional GitHub Advisory metadata (composed mode)."""

    def __init__(self, *, github_advisories: dict[str, dict[str, Any]] | None = None) -> None:
        self._github = github_advisories or {}

    def enrich_osv(self, osv_record: dict[str, Any]) -> AdvisoryRecord:
        advisory_id = str(osv_record.get("id", "unknown"))
        package = ""
        version = ""
        for affected in osv_record.get("affected", []):
            pkg = affected.get("package", {})
            package = str(pkg.get("name", package))
            ranges = affected.get("ranges", [])
            if ranges:
                version = str(ranges[0].get("events", [{}])[0].get("introduced", version))
        github = self._github.get(advisory_id, {})
        source = "osv+github" if github else "osv"
        summary = str(github.get("summary") or osv_record.get("summary", ""))
        refs = tuple(str(u) for u in osv_record.get("references", []) if isinstance(u, dict) and u.get("url"))
        return AdvisoryRecord(
            advisory_id=advisory_id,
            package=package,
            version=version,
            severity=str(github.get("severity", "unknown")),
            source=source,
            summary=summary,
            references=refs,
        )

    def enrich_batch(self, osv_records: list[dict[str, Any]]) -> list[AdvisoryRecord]:
        return [self.enrich_osv(record) for record in osv_records]
