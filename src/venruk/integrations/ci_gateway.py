"""FND3 — fail-open CI gate integration."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Callable, Coroutine


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reason: str
    exit_code: int
    blocking_findings: int = 0
    bypassed: bool = False
    bypass_reason: str | None = None


FetchGateStatus = Callable[[str, str], Coroutine[Any, Any, GateResult]]


class CIGateway:
    """
    Fail-open: Venruk unreachable → CI gate exits 0 (pass).
    Fail-closed: Venruk reachable AND finds blocker → CI gate exits 1 (fail).
    """

    def __init__(
        self,
        fetcher: FetchGateStatus | None = None,
        *,
        timeout_s: float = 30.0,
    ) -> None:
        self._fetcher = fetcher
        self._timeout_s = timeout_s

    async def evaluate_gate(self, repo_id: str, profile: str) -> GateResult:
        if self._fetcher is None:
            return GateResult(
                passed=True,
                reason="No gate fetcher configured — bypassed",
                exit_code=0,
                bypassed=True,
                bypass_reason="fetcher_not_configured",
            )
        try:
            return await asyncio.wait_for(
                self._fetcher(repo_id, profile),
                timeout=self._timeout_s,
            )
        except (asyncio.TimeoutError, ConnectionError, OSError) as exc:
            return GateResult(
                passed=True,
                reason="Venruk unreachable — gate bypassed",
                exit_code=0,
                blocking_findings=0,
                bypassed=True,
                bypass_reason=str(exc),
            )

    def evaluate_gate_sync(self, repo_id: str, profile: str) -> GateResult:
        return asyncio.run(self.evaluate_gate(repo_id, profile))
