"""Execute registered rule packs against scan context."""
from __future__ import annotations

import os

from venruk.core.models import Finding, ScanContext
from venruk.scanners.rulepack.loader import RulePackLoader
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

_EXT_LANG = {
    ".py": "python",
    ".pyw": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".java": "java",
    ".tf": "terraform",
    ".hcl": "terraform",
}


class RulePackExecutor:
    """Runs rule pack executors for files in a scan context."""

    def __init__(self, loader: RulePackLoader | None = None) -> None:
        self._loader = loader or RulePackLoader()

    def execute(self, context: ScanContext, scanner_name: str = "sast") -> list[Finding]:
        self._loader.discover_and_load()
        findings: list[Finding] = []
        root = context.manifest.root_path

        for file_path in context.manifest.source_files:
            ext = os.path.splitext(str(file_path))[1].lower()
            language = _EXT_LANG.get(ext)
            if not language:
                continue
            rules = self._loader.rules_for_language(language)
            if not rules:
                continue
            full_path = os.path.join(root, file_path)
            try:
                content = open(full_path, encoding="utf-8").read()
            except OSError:
                continue
            for rule in rules:
                if not rule.metadata.enabled:
                    continue
                try:
                    hits = rule.execute(context, str(file_path), content)
                    for f in hits:
                        if f.scanner != scanner_name:
                            f.scanner = scanner_name
                    findings.extend(hits)
                except Exception as exc:
                    logger.warning(
                        "rulepack_rule_error",
                        rule_id=rule.rule_id,
                        file=str(file_path),
                        error=str(exc),
                    )
        logger.debug("rulepack_execute_complete", findings=len(findings))
        return findings
