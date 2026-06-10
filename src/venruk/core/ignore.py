"""
Ignore and Allowlist System.

Supports file-level ignores via `.venrukignore` (using pathspec)
and inline ignores via `# venruk:ignore RULE_ID`, `# nosec` (Python/shell),
or `// venruk:ignore RULE_ID`, `// nosec` (JavaScript/TypeScript).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pathspec

from venruk.core.models import Finding
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

IGNORE_FILE_NAME = ".venrukignore"

# Matches `# venruk:ignore` or `# nosec` (Python/shell) and
# `// venruk:ignore` or `// nosec` (JS/TS/MJS) with optional rule IDs
IGNORE_PATTERN = re.compile(
    r"(?:#|//)\s*(?:venruk:ignore|nosec)(?:\s+(.*))?$", re.IGNORECASE
)


class IgnoreManager:
    """
    Manages exclusion rules for files and specific findings.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self._spec: pathspec.PathSpec | None = None
        self._file_cache: dict[str, list[str]] = {}
        self._load_ignore_file()

    def _load_ignore_file(self) -> None:
        """Load .venrukignore and compile pathspec."""
        ignore_path = self.root_path / IGNORE_FILE_NAME
        patterns: list[str] = [
            ".git/",
            ".venv/",
            "venv/",
            "__pycache__/",
            ".venruk/",
        ]  # Always ignore these
        
        if ignore_path.exists():
            try:
                content = ignore_path.read_text(encoding="utf-8")
                patterns.extend(content.splitlines())
            except OSError as e:
                logger.warning("ignore_file_read_failed", error=str(e))

        self._spec = pathspec.PathSpec.from_lines(
            pathspec.patterns.GitWildMatchPattern, patterns
        )

    def is_file_ignored(self, file_path: str) -> bool:
        """Check if a file path matches the ignore spec."""
        if not self._spec:
            return False
        return self._spec.match_file(file_path)

    def is_finding_ignored(self, finding: Finding) -> bool:
        """
        Check if a finding is ignored via inline comments.
        Looks at the line of the finding and the line immediately preceding it.
        """
        if not finding.location or not finding.location.file_path:
            return False

        fp = finding.location.file_path
        full_path = self.root_path / fp

        if not full_path.exists():
            return False

        lines = self._get_file_lines(fp, full_path)
        if not lines:
            return False

        # 1-indexed to 0-indexed
        line_idx = finding.location.start_line - 1
        
        # Check current line
        if self._line_has_ignore(lines, line_idx, finding.rule_id):
            return True
            
        # Check previous line
        if line_idx > 0 and self._line_has_ignore(lines, line_idx - 1, finding.rule_id):
            return True
            
        return False

    def _get_file_lines(self, rel_path: str, full_path: Path) -> list[str]:
        """Get cached file lines to avoid re-reading disk constantly."""
        if rel_path not in self._file_cache:
            try:
                self._file_cache[rel_path] = full_path.read_text(encoding="utf-8").splitlines()
            except OSError:
                self._file_cache[rel_path] = []
        return self._file_cache[rel_path]

    def _line_has_ignore(self, lines: list[str], idx: int, rule_id: str) -> bool:
        """Check if the given line contains an ignore directive for the rule."""
        if idx < 0 or idx >= len(lines):
            return False
            
        line = lines[idx]
        match = IGNORE_PATTERN.search(line)
        if not match:
            return False
            
        # If no specific rule IDs are listed, it ignores ALL rules on this line.
        # e.g., `# nosec` or `# venruk:ignore`
        rules_str = match.group(1)
        if not rules_str:
            return True
            
        # If rules are listed, check if our rule_id is among them.
        # e.g., `# venruk:ignore SAST-SQLI-001, QUAL-002`
        ignored_rules = [r.strip().upper() for r in rules_str.replace(",", " ").split()]
        return rule_id.upper() in ignored_rules
