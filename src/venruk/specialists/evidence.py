"""Evidence collection for specialist analysis."""
from __future__ import annotations

import os

from venruk.core.models import Finding, ScanContext
from venruk.specialists.models import EvidenceItem, RecommendationEvidence


_EXT_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".go": "go",
    ".java": "java",
    ".tf": "terraform",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".md": "markdown",
}


class EvidenceCollector:
    """Collect structured evidence required by specialists."""

    def collect(
        self,
        finding: Finding,
        context: ScanContext | None = None,
    ) -> RecommendationEvidence:
        file_path = finding.location.file_path
        language = self._infer_language(file_path)
        items: list[EvidenceItem] = [
            EvidenceItem(
                kind="finding",
                ref=finding.id,
                detail=finding.title,
            ),
            EvidenceItem(
                kind="rule",
                ref=finding.rule_id,
                detail=finding.scanner,
            ),
            EvidenceItem(
                kind="file",
                ref=file_path,
                detail=finding.location.short,
            ),
        ]

        snippet = finding.location.snippet
        if not snippet and context is not None:
            snippet = self._read_snippet(context, file_path, finding.location.start_line)

        if snippet:
            items.append(
                EvidenceItem(
                    kind="snippet",
                    ref=f"{file_path}:{finding.location.start_line}",
                    detail=snippet[:500],
                )
            )

        if finding.cwe_id:
            items.append(EvidenceItem(kind="cwe", ref=finding.cwe_id, detail=""))
        if finding.owasp_id:
            items.append(EvidenceItem(kind="owasp", ref=finding.owasp_id, detail=""))

        confidence = self._confidence_score(finding)
        explanation = (
            f"Finding '{finding.title}' triggered by rule {finding.rule_id} "
            f"in {finding.location.short} (scanner: {finding.scanner})."
        )
        impact = self._default_impact(finding)
        remediation = finding.fix_suggestion or self._default_remediation(finding)

        return RecommendationEvidence(
            items=tuple(items),
            confidence=confidence,
            files=(file_path,),
            rules=(finding.rule_id,),
            explanation=explanation,
            impact=impact,
            remediation=remediation,
        )

    def _infer_language(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        return _EXT_LANG.get(ext, "unknown")

    def _read_snippet(
        self,
        context: ScanContext,
        file_path: str,
        line: int,
        window: int = 2,
    ) -> str | None:
        full = os.path.join(context.manifest.root_path, file_path)
        try:
            lines = open(full, encoding="utf-8").read().splitlines()
        except OSError:
            return None
        start = max(0, line - 1 - window)
        end = min(len(lines), line + window)
        return "\n".join(lines[start:end])

    def _confidence_score(self, finding: Finding) -> float:
        mapping = {"high": 0.9, "medium": 0.75, "low": 0.6}
        return mapping.get(finding.confidence.value, 0.7)

    def _default_impact(self, finding: Finding) -> str:
        sev = finding.severity.value
        return (
            f"{sev.upper()} severity {finding.category.value} issue "
            f"may affect application security or reliability."
        )

    def _default_remediation(self, finding: Finding) -> str:
        return (
            f"Review and remediate {finding.rule_id} at {finding.location.short}. "
            f"Apply secure coding practices for {finding.category.value} findings."
        )
