"""OSS runner protocol — compose mode (ES4)."""

from __future__ import annotations

import shutil
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunnerResult:
    ok: bool
    report_path: str | None = None
    message: str = ""


class OSSRunner(ABC):
    """Runs an external CLI tool and writes JSON to ``.venruk-reports/``."""

    name: str
    binary: str
    report_filename: str
    timeout_seconds: int = 600

    def available(self) -> bool:
        return shutil.which(self.binary) is not None

    @abstractmethod
    def build_command(self, root: Path, report_path: Path) -> list[str]:
        """Return argv for the external tool."""

    def run(self, root: Path, reports_dir: Path) -> RunnerResult:
        reports_dir.mkdir(parents=True, exist_ok=True)
        report_path = reports_dir / self.report_filename
        cmd = self.build_command(root, report_path)
        try:
            proc = subprocess.run(
                cmd,
                cwd=root,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return RunnerResult(ok=False, message="timeout")
        except OSError as exc:
            return RunnerResult(ok=False, message=str(exc))

        # Many security tools exit 1 when findings exist — treat as success if report exists.
        if proc.returncode not in (0, 1):
            stderr = (proc.stderr or proc.stdout or "").strip()
            return RunnerResult(
                ok=False,
                message=stderr[:500] or f"exit_code={proc.returncode}",
            )
        if not report_path.exists():
            return RunnerResult(ok=False, message="report_not_created")
        return RunnerResult(ok=True, report_path=str(report_path))
