"""Semgrep OSS runner."""

from __future__ import annotations

from pathlib import Path

from .base import OSSRunner


class SemgrepRunner(OSSRunner):
    name = "semgrep"
    binary = "semgrep"
    report_filename = "semgrep.json"

    def build_command(self, root: Path, report_path: Path) -> list[str]:
        return [
            self.binary,
            "scan",
            "--json",
            "--output",
            str(report_path),
            str(root),
        ]
