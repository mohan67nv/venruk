"""OSS scanner runners — Option 2 compose mode (MRP-04 / ES4)."""

from __future__ import annotations

from pathlib import Path

from venruk.utils.logger import get_logger

from .base import OSSRunner, RunnerResult
from .gitleaks import GitleaksRunner
from .semgrep import SemgrepRunner
from .trivy import TrivyRunner

logger = get_logger(__name__)

RUNNER_REGISTRY: dict[str, OSSRunner] = {
    "semgrep": SemgrepRunner(),
    "trivy": TrivyRunner(),
    "gitleaks": GitleaksRunner(),
}

__all__ = [
    "GitleaksRunner",
    "OSSRunner",
    "RUNNER_REGISTRY",
    "RunnerResult",
    "SemgrepRunner",
    "TrivyRunner",
    "run_oss_runners",
]


def run_oss_runners(names: list[str], root: Path) -> list[str]:
    """
    Execute requested OSS runners before native scan.

    Returns diagnostic messages (skipped/unavailable/failed). Non-fatal per ADR-011.
    """
    reports_dir = root / ".venruk-reports"
    messages: list[str] = []

    for raw in names:
        name = raw.strip().lower()
        if not name:
            continue
        runner = RUNNER_REGISTRY.get(name)
        if runner is None:
            msg = f"oss_runner_unknown:{name}"
            logger.warning("oss_runner_unknown", runner=name)
            messages.append(msg)
            continue
        if not runner.available():
            msg = f"oss_runner_skipped:{name}:not_installed"
            logger.info("oss_runner_skipped", runner=name, reason="not_installed")
            messages.append(msg)
            continue
        result = runner.run(root, reports_dir)
        if result.ok:
            logger.info("oss_runner_complete", runner=name, report=result.report_path)
        else:
            msg = f"oss_runner_failed:{name}:{result.message}"
            logger.warning("oss_runner_failed", runner=name, error=result.message)
            messages.append(msg)

    return messages
