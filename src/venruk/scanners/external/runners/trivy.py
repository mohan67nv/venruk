"""Trivy OSS runner."""

from __future__ import annotations

from pathlib import Path

from .base import OSSRunner


class TrivyRunner(OSSRunner):
    name = "trivy"
    binary = "trivy"
    report_filename = "trivy.json"

    def build_command(self, root: Path, report_path: Path) -> list[str]:
        return [
            self.binary,
            "fs",
            "--format",
            "json",
            "--output",
            str(report_path),
            str(root),
        ]
