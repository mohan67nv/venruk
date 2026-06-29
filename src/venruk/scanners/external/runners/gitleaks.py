"""Gitleaks OSS runner."""

from __future__ import annotations

from pathlib import Path

from .base import OSSRunner


class GitleaksRunner(OSSRunner):
    name = "gitleaks"
    binary = "gitleaks"
    report_filename = "gitleaks.json"

    def build_command(self, root: Path, report_path: Path) -> list[str]:
        return [
            self.binary,
            "detect",
            "--source",
            str(root),
            "--report-format",
            "json",
            "--report-path",
            str(report_path),
            "--no-git",
        ]
