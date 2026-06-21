"""JetBrains IDE integration — MRP-10 / ES9 MVP."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.intelligence.context import IntelligenceContextProvider
from venruk.store import StoreFactory


@dataclass(frozen=True)
class IDEFinding:
    finding_id: str
    title: str
    severity: str
    file_path: str
    line: int | None
    rule_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "title": self.title,
            "severity": self.severity,
            "file_path": self.file_path,
            "line": self.line,
            "rule_id": self.rule_id,
        }


class JetBrainsFindingsClient:
    """Load latest scan findings for IntelliJ plugin surfaces (beta)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def load_findings(self, *, limit: int = 100) -> list[IDEFinding]:
        from venruk.store.exceptions import StoreNotInitializedError

        try:
            store = StoreFactory.resolve(self._root)
        except StoreNotInitializedError:
            return []
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            return []
        findings: list[IDEFinding] = []
        for item in load.context.scan_result.findings[:limit]:
            location = getattr(item, "location", None)
            file_path = str(getattr(location, "file_path", "")) if location else ""
            line = getattr(location, "line", None) if location else None
            severity = getattr(item.severity, "value", item.severity) if hasattr(item, "severity") else "info"
            findings.append(
                IDEFinding(
                    finding_id=str(getattr(item, "id", "")),
                    title=str(getattr(item, "title", "Finding")),
                    severity=str(severity),
                    file_path=file_path,
                    line=line,
                    rule_id=str(getattr(item, "rule_id", "")),
                )
            )
        return findings

    def summary(self) -> dict[str, Any]:
        findings = self.load_findings()
        by_severity: dict[str, int] = {}
        for finding in findings:
            by_severity[finding.severity] = by_severity.get(finding.severity, 0) + 1
        return {
            "project_root": str(self._root),
            "finding_count": len(findings),
            "by_severity": by_severity,
            "findings": [f.to_dict() for f in findings[:20]],
        }
